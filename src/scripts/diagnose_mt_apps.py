"""E9 diagnosis (why M4 failed even on its trained apps): aggregate stats only, no ids printed or written.

    PYTHONPATH=. uv run python -m src.scripts.diagnose_mt_apps <out.json>

Reports: training-row structure and thought lengths (M4, E6 multi-turn, E6 memory); test structure per group; coverage of
the trained-group gold functions by M4's training calls; per eval run (M4 merged, placebo, E6) the steps that hit the
2,048-token cap with no output, renamed-name leakage, the share of turns passed before the first failing turn (BFCL's
multi_turn_checker re-run on growing prefixes), and what went wrong at that turn.
"""
import ast, collections, contextlib, glob, io, json, re, statistics as st, sys
from pathlib import Path

OUT = Path(sys.argv[1] if len(sys.argv) > 1 else "/dev/stdout")
K = "data/results/kaggle/"
RUNS = {"m4": ["cs682-eval-mtapps-m4-mt-apps-v1", "cs682-eval-mtapps-m4-mt-apps-v1-rest"],
        "placebo": ["cs682-eval-placebo200-eval-set-v1", "cs682-eval-placebo200-dev-v1"],
        "e6": ["cs682-eval-twins512-deepseek-med-eval-set-v1", "cs682-eval-twins512-deepseek-med-dev-v1"]}
# more runs: RUNS_EXTRA="e10=<data/results/kaggle dir>[+<dir>],e11=..."; TRAIN_EXTRA="e10=<sft_think.jsonl>,..."
import os
RUNS.update({k: v.split("+") for k, v in (x.split("=", 1) for x in filter(None, os.environ.get("RUNS_EXTRA", "").split(",")))})
TRAIN_EXTRA = dict(x.split("=", 1) for x in filter(None, os.environ.get("TRAIN_EXTRA", "").split(",")))
from src.traingen.bfcl_apps_renamed import APPS
NEW2OLD = {new: old for _, (_, _, _, _, fns) in APPS.items() for old, (new, _) in fns.items()}
OLD_PARAMS = {old: {np_: op for op, np_ in pm.items()} for _, (_, _, _, _, fns) in APPS.items() for old, (new, pm) in fns.items()}
TRAINED_CLS = {v[0] for v in APPS.values()}

S = json.load(open("data/eval/mt_apps_v1.json"))
items = {x["bfcl_id"]: x for x in S["ids"]["multi_turn_base"]}
BF = ".venv/lib/python3.11/site-packages/bfcl_eval/data/"
gt = {e["id"]: e["ground_truth"] for e in map(json.loads, open(BF + "possible_answer/BFCL_v4_multi_turn_base.json")) if e["id"] in items}
tests = {e["id"]: e for e in map(json.loads, open(BF + "BFCL_v4_multi_turn_base.json")) if e["id"] in items}
fname = lambda c: re.match(r"\s*([\w.]+)\(", c).group(1) if re.match(r"\s*([\w.]+)\(", c) else None
med = lambda xs: round(st.median(xs), 1) if xs else None
mean = lambda xs: round(st.mean(xs), 2) if xs else None
R = {}

# ---------------- training rows (M4, and E6 by capability) -----------------------------------------------------------
def steps_of(text):
    out = []
    for seg in text.split("<|turn>model\n")[1:]:
        seg = seg.split("<turn|>")[0]
        th = ""
        if "<|channel>thought\n" in seg:
            th, seg = seg.split("<|channel>thought\n", 1)[1].split("<channel|>", 1) if "<channel|>" in seg else (seg, "")
        o = seg.strip()
        kind = "empty" if not o else ("calls" if o.startswith("[") and "(" in o else "text")
        out.append((len(th), kind, o))
    return out

def user_turns(text):
    us = [u.split("<turn|>")[0] for u in text.split("<|turn>user\n")[1:]]
    return sum(not u.lstrip().startswith("[{'role': 'tool'") for u in us)

def train_stats(path, cap=None):
    rows = [json.loads(l) for l in open(path)]
    if cap: rows = [r for r in rows if r["capability"] == cap]
    th_call, th_end, end_kind, calls_per_row, turns, ntok, long_end, fn = [], [], collections.Counter(), [], [], [], 0, collections.Counter()
    end_th_share = []
    for r in rows:
        ss = steps_of(r["text"]); nc = 0
        for i, (t, k, o) in enumerate(ss):
            if k == "calls":
                th_call.append(t)
                cs = [c for c in re.findall(r"([A-Za-z_][\w.]*)\(", o)]
                nc += len(cs); fn.update(NEW2OLD.get(c, c) for c in cs)
            else:
                th_end.append(t); end_kind[k] += 1; long_end += t > 4000
        tot = sum(t for t, _, _ in ss) or 1
        end_th_share.append(sum(t for t, k, _ in ss if k != "calls") / tot)
        calls_per_row.append(nc); turns.append(user_turns(r["text"])); ntok.append(int(r["n_tokens"]))
    return dict(rows=len(rows), turns_med=med(turns), calls_med=med(calls_per_row), calls_mean=mean(calls_per_row),
                tokens_med=med(ntok), thought_chars_call_step_med=med(th_call), thought_chars_end_step_med=med(th_end),
                thought_chars_call_step_p90=sorted(th_call)[int(.9 * len(th_call))] if th_call else None,
                thought_chars_end_step_p90=sorted(th_end)[int(.9 * len(th_end))] if th_end else None,
                end_steps=sum(end_kind.values()), end_step_kind=dict(end_kind), end_steps_over_4000_chars=long_end,
                end_share_of_thought_med=med([round(x, 3) for x in end_th_share])), fn

R["train_m4"], train_fn = train_stats("data/train/sft_mtapps105_deepseek_med/sft_think.jsonl")
R["train_e6_multi_turn"], _ = train_stats("data/train/sft_twins512_deepseek_med/sft_think.jsonl", "multi_turn")
R["train_e6_memory"], _ = train_stats("data/train/sft_twins512_deepseek_med/sft_think.jsonl", "memory")
for k, p in TRAIN_EXTRA.items(): R[f"train_{k}"], _ = train_stats(p)

# ---------------- test structure and function coverage (trained group) -----------------------------------------------
def group_ids(g): return [i for i in items if items[i]["group"] == g]
struct = {}
for g in ("trained", "held_out", "mixed"):
    ids = group_ids(g)
    struct[g] = dict(n=len(ids), base_right=sum(items[i]["label"] == "right" for i in ids),
                     turns_med=med([len(gt[i]) for i in ids]), calls_med=med([sum(map(len, gt[i])) for i in ids]),
                     calls_mean=mean([sum(map(len, gt[i])) for i in ids]),
                     apps_mean=mean([len(tests[i]["involved_classes"]) for i in ids]))
R["test_structure"] = struct
def tr_user_lens():
    out = []
    for l in open("data/train/sft_mtapps105_deepseek_med/sft_think.jsonl"):
        t = json.loads(l)["text"]
        out += [len(u.split("<turn|>")[0]) for u in t.split("<|turn>user\n")[1:] if not u.lstrip().startswith("[{'role': 'tool'")]
    return out
te_user = [len(m["content"]) for i in group_ids("trained") for turn in tests[i]["question"] for m in turn if m["role"] == "user"]
R["user_msg_chars"] = dict(train_med=med(tr_user_lens()), test_trained_med=med(te_user))
gold_fn = collections.Counter(fname(c) for i in group_ids("trained") for t in gt[i] for c in t)
cov = {"gold_calls": sum(gold_fn.values()),
       "gold_calls_fn_in_train": sum(v for f, v in gold_fn.items() if train_fn[f] > 0),
       "gold_calls_fn_in_train_ge5": sum(v for f, v in gold_fn.items() if train_fn[f] >= 5),
       "per_fn": sorted([[f, v, train_fn[f]] for f, v in gold_fn.items()], key=lambda x: -x[1])}
R["coverage_trained_group"] = cov

# ---------------- eval runs: per-step behaviour, name leakage, first failing turn, failure anatomy -------------------
from bfcl_eval.eval_checker.multi_turn_eval.multi_turn_checker import multi_turn_checker

def norm(c):
    try:
        n = ast.parse(c.strip(), mode="eval").body
        return (ast.unparse(n.func), tuple(sorted((k.arg, ast.unparse(k.value)) for k in n.keywords)))
    except Exception: return (c,)

def load_run(dirs):
    res, sco = {}, {}
    for d in dirs:
        for f in glob.glob(f"{K}{d}/bfcl/multi_turn_base*/result/*/multi_turn/BFCL_v4_multi_turn_base_result.json"):
            for l in open(f):
                e = json.loads(l)
                if e["id"] in items: res[e["id"]] = e
        for f in glob.glob(f"{K}{d}/bfcl/multi_turn_base*/score/*/multi_turn/BFCL_v4_multi_turn_base_score.json"):
            for l in list(open(f))[1:]:
                e = json.loads(l)
                if e["id"] in items: sco[e["id"]] = e
        # a later run (rest) overrides: drop stale failures for ids regenerated there
        if d.endswith("-rest"):
            pass
    return res, sco

def decode_step(o):
    o = o.strip() if isinstance(o, str) else ""
    if not o.startswith("["): return []
    try: return [ast.unparse(x) for x in ast.parse(o, mode="eval").body.elts]
    except Exception: return []

def first_fail_turn(i, decoded, name):
    T = len(gt[i])
    for k in range(1, T + 1):
        te = dict(tests[i]); te["question"] = tests[i]["question"][:k]
        with contextlib.redirect_stdout(io.StringIO()):
            try: r = multi_turn_checker(decoded[:k], gt[i][:k], te, "multi_turn_base", f"ana_{name}_{k}")
            except Exception: return k - 1
        if not r["valid"]: return k - 1
    return T

runs = {}
for name, dirs in RUNS.items():
    res, sco = load_run(dirs)
    # per_case correctness (later per_case overrides)
    corr = {}
    for d in dirs:
        for x in map(json.loads, open(f"{K}{d}/per_case.jsonl")):
            if x["id"] in items: corr[x["id"]] = bool(x["correct"])
    # stale failure entries from the first M4 run for ids that the rest run regenerated
    if name == "m4":
        rest = {x["id"] for x in map(json.loads, open(f"{K}{dirs[1]}/per_case.jsonl"))}
        sco = {}
        for d in dirs:
            for f in glob.glob(f"{K}{d}/bfcl/multi_turn_base*/score/*/multi_turn/BFCL_v4_multi_turn_base_score.json"):
                for l in list(open(f))[1:]:
                    e = json.loads(l)
                    if e["id"] in items and (d.endswith("-rest") or e["id"] not in rest): sco[e["id"]] = e
    missed_fn = collections.Counter(); item_capped = collections.Counter()
    step = collections.Counter(); leak_fn = leak_param = calls_total = 0
    per_group = {g: collections.Counter() for g in ("trained", "held_out", "mixed")}
    progress = {g: [] for g in per_group}; anat = {g: collections.Counter() for g in per_group}
    for i in items:
        g = items[i]["group"]; e = res.get(i)
        if e:
            for t, (outs, toks) in enumerate(zip(e["result"], e["output_token_count"])):
                outs = outs if isinstance(outs, list) else [outs]; toks = toks if isinstance(toks, list) else [toks]
                for s, (o, n) in enumerate(zip(outs, toks)):
                    o = o if isinstance(o, str) else json.dumps(o)
                    pos = "first" if s == 0 else "after_tool"
                    capped = n >= 2048; empty = not o.strip()
                    step[(pos, "n")] += 1; step[(pos, "capped_empty")] += capped and empty; item_capped[i] += capped and empty
                    per_group[g]["steps"] += 1; per_group[g]["capped_empty"] += capped and empty
                    if o.strip().startswith("["):
                        for c in re.findall(r"([A-Za-z_][\w.]*)\(([^()]*)\)", o):
                            calls_total += 1
                            if c[0] in NEW2OLD and c[0] not in OLD_PARAMS: leak_fn += 1
                            pm = OLD_PARAMS.get(c[0], {})
                            if any(re.search(rf"\b{p}\s*=", c[1]) for p in pm): leak_param += 1
        T = len(gt[i])
        if corr[i]: progress[g].append(1.0); continue
        en = sco.get(i)
        if not en: progress[g].append(0.0); anat[g]["not_generated"] += 1; continue
        dec = en.get("model_result_decoded")
        if dec is None:   # force-terminated: decode the raw steps ourselves
            anat[g]["force_terminated"] += 1
            raw = res[i]["result"] if i in res else []
            dec = [[decode_step(o) for o in (outs if isinstance(outs, list) else [outs]) if decode_step(o)] for outs in raw]
            dec = dec + [[] for _ in range(len(gt[i]) - len(dec))]
            progress[g].append(first_fail_turn(i, dec[:len(gt[i])], name) / T); continue
        dec = ast.literal_eval(dec) if isinstance(dec, str) else dec
        ft = first_fail_turn(i, dec, name)
        progress[g].append(ft / T)
        # anatomy at the failing turn
        mt = [c for step_ in (dec[ft] if ft < len(dec) else []) for c in step_]
        gt_t = gt[i][ft] if ft < T else []
        if not mt and gt_t: anat[g]["no_calls_in_turn"] += 1
        else:
            mf = collections.Counter(fname(c) for c in mt); gf = collections.Counter(fname(c) for c in gt_t)
            if any(mf[f] < v for f, v in gf.items()):
                anat[g]["missed_a_needed_function"] += 1
                if g == "trained": missed_fn.update(f for f, v in gf.items() if mf[f] < v)
            else:
                mn = collections.Counter(map(norm, mt)); gn = collections.Counter(map(norm, gt_t))
                if any(mn[c] < v for c, v in gn.items()): anat[g]["right_functions_wrong_args"] += 1
                else: anat[g]["extra_or_misordered_calls"] += 1
    runs[name] = dict(
        steps={pos: dict(n=step[(pos, "n")], capped_empty=step[(pos, "capped_empty")]) for pos in ("first", "after_tool")},
        capped_by_group={g: dict(per_group[g]) for g in per_group},
        name_leak=dict(calls=calls_total, renamed_function=leak_fn, renamed_param=leak_param),
        progress={g: dict(n=len(v), mean_turn_share_passed=mean(v), fully_correct=sum(x == 1.0 for x in v),
                          failed_first_turn=sum(x == 0.0 for x in v)) for g, v in progress.items()},
        anatomy={g: dict(c) for g, c in anat.items()}, missed_fn_trained=missed_fn.most_common(),
        trained_broken=sum(1 for i in group_ids("trained") if items[i]["label"] == "right" and not corr[i]),
        trained_broken_with_cap=sum(1 for i in group_ids("trained") if items[i]["label"] == "right" and not corr[i] and item_capped[i]),
        items_with_cap={g: sum(1 for i in group_ids(g) if item_capped[i]) for g in per_group})
R["eval"] = runs
OUT.write_text(json.dumps(R, indent=1))
print(json.dumps({k: v for k, v in R.items() if k != "coverage_trained_group"}, indent=1))
print("coverage", {k: v for k, v in cov.items() if k != "per_fn"})
for f, v, t in cov["per_fn"]: print(f"  {f:28s} gold {v:3d}  train {t:3d}")
