"""Base-model multi-turn failures on train_source + dev_v1 items only (never eval_set_v1): the first failing request of each,
with the user text, correct calls, the model's calls, missed functions and any text reply. Input to the E9 explainer page.

    uv run python -m src.report.e9_base_mt_failures <out_dir> [run]      # writes <out_dir>/anatomy_<run>.json
"""
import ast, collections, contextlib, glob, io, json, re, sys
A = json.load(open("data/eval/assignment_v1.json"))["assigned_to"]
BF = ".venv/lib/python3.11/site-packages/bfcl_eval/data/"
tests = {e["id"]: e for e in map(json.loads, open(BF + "BFCL_v4_multi_turn_base.json")) if A.get(e["id"]) in ("train_source", "dev_v1")}
gt = {e["id"]: e["ground_truth"] for e in map(json.loads, open(BF + "possible_answer/BFCL_v4_multi_turn_base.json")) if e["id"] in tests}
from bfcl_eval.eval_checker.multi_turn_eval.multi_turn_checker import multi_turn_checker
OUTD = sys.argv[1]
RUN = sys.argv[2] if len(sys.argv) > 2 else "cs682-eval-base-think"
res, sco, corr = {}, {}, {}
for f in glob.glob(f"data/results/kaggle/{RUN}/bfcl/multi_turn_base/result/*/multi_turn/*_result.json"):
    for l in open(f):
        e = json.loads(l)
        if e["id"] in tests: res[e["id"]] = e
for f in glob.glob(f"data/results/kaggle/{RUN}/bfcl/multi_turn_base/score/*/multi_turn/*_score.json"):
    for l in list(open(f))[1:]:
        e = json.loads(l)
        if e["id"] in tests: sco[e["id"]] = e
for x in map(json.loads, open(f"data/results/kaggle/{RUN}/per_case.jsonl")):
    if x["id"] in tests: corr[x["id"]] = x["correct"]
fname = lambda c: (re.match(r"\s*([\w.]+)\(", c) or [None, None])[1]
def decode(o):
    o = o.strip() if isinstance(o, str) else ""
    if not o.startswith("["): return []
    try: return [ast.unparse(x) for x in ast.parse(o, mode="eval").body.elts]
    except Exception: return []
def first_fail(i, dec):
    T = len(gt[i])
    for k in range(1, T + 1):
        te = dict(tests[i]); te["question"] = tests[i]["question"][:k]
        with contextlib.redirect_stdout(io.StringIO()):
            try: r = multi_turn_checker(dec[:k], gt[i][:k], te, "multi_turn_base", f"an_{k}")
            except Exception: return k - 1
        if not r["valid"]: return k - 1
    return T
out = []
for i in sorted(tests, key=lambda x: int(x.split("_")[-1])):
    if i not in corr or corr[i] or i not in res: continue
    raw = res[i]["result"]
    toks = res[i]["output_token_count"]
    dec = [[c for o in (outs if isinstance(outs, list) else [outs]) for c in decode(o)] for outs in raw]
    dec = [[[c] for c in t] for t in dec]   # checker wants steps: one call per step is fine
    dec += [[] for _ in range(len(gt[i]) - len(dec))]
    ft = first_fail(i, dec[:len(gt[i])])
    if ft >= len(gt[i]): ft = len(gt[i]) - 1
    mc = [c for s in dec[ft] for c in s]; gc = gt[i][ft]
    texts = [o for o in (raw[ft] if ft < len(raw) and isinstance(raw[ft], list) else []) if isinstance(o, str) and o.strip() and not o.strip().startswith("[")]
    capped = any(isinstance(n, int) and n >= 2048 for n in (toks[ft] if ft < len(toks) and isinstance(toks[ft], list) else []))
    steps = len(raw[ft]) if ft < len(raw) and isinstance(raw[ft], list) else 0
    mf, gf = collections.Counter(map(fname, mc)), collections.Counter(map(fname, gc))
    missed = [f for f, v in gf.items() if mf[f] < v]
    out.append({"id": i, "split": A[i], "apps": tests[i]["involved_classes"], "turn": ft, "n_turns": len(gt[i]),
                "user": " ".join(m["content"] for m in tests[i]["question"][ft] if m["role"] == "user"),
                "gold": gc, "model": mc, "missed": missed, "texts": texts, "capped": capped, "steps": steps,
                "err": (sco.get(i) or {}).get("error", {}).get("error_type")})
json.dump(out, open(f"{OUTD}/anatomy_{RUN}.json", "w"), indent=1)
print(len(out))
