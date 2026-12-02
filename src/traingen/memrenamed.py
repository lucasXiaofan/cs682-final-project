"""Renamed-memory-API set (2026-12-01): the 280-row DeepSeek set with every memory row re-solved on src/traingen/memory_renamed.py.

  uv run python -m src.traingen.memrenamed teach [--workers 4]   # targeted memory twins: DeepSeek medium, T 0.6/0.9/1.0 until a pass
  uv run python -m src.traingen.memrenamed base                  # anchor memory twins: the base (mac_server on :8202), T 0.7, up to 3
  uv run python -m src.traingen.memrenamed package [--kaggle-user U]
      -> data/train/sft_twins<N>_deepseek_med_memrenamed/ + its manifest (kaggle/notebooks/build.py:twin_train shape)

Only the memory interface changes: same twins, same roles as in sft_twins280_deepseek_med (targeted -> teacher row, anchor ->
the base's own passing trace), same checks. Non-memory rows are copied byte for byte. A twin nobody solves on the renamed API is
left out and listed in the manifest. Attempts are append-only in data/train/twins_v1_memrenamed/*.jsonl, so every step resumes.
"""
import argparse, collections, json, sys, time
from concurrent.futures import ThreadPoolExecutor

from . import common
from .common import COST, OUT, STUDENT_MODEL, TEACHER_MODEL, append_jsonl, read_jsonl
from .memory_renamed import solve_and_verify
from .render import rows_for
from .twins import _per_turn, _thoughts

SRC = "sft_twins280_deepseek_med"
DIR = OUT / "twins_v1_memrenamed"
TEMPS = {"teach": [0.6, 0.9, 1.0], "base": [0.7, 0.7, 0.7]}
MODEL = {"teach": TEACHER_MODEL, "base": STUDENT_MODEL}


def memory_rows():
    return [json.loads(l) for l in open(OUT / SRC / "sft_think.jsonl") if l.strip() and json.loads(l)["capability"] == "memory"]


def run(stage, ids, workers):
    items = json.loads((OUT / "twins.json").read_text())["items"]
    want = "targeted" if stage == "teach" else "anchor"
    todo = [r["id"] for r in memory_rows() if r["role"] == want and (not ids or r["id"] in ids)]
    out = DIR / f"{stage}.jsonl"; DIR.mkdir(parents=True, exist_ok=True)
    done = collections.defaultdict(list)
    for x in read_jsonl(out): done[x["train_id"]].append(x)
    jobs = [(t, len(done[t])) for t in todo if not any(x["valid"] for x in done[t]) and len(done[t]) < len(TEMPS[stage])]
    if stage == "teach": common.REASONING[TEACHER_MODEL] = {"effort": "medium"}
    print(f"[memrenamed:{stage}] {len(jobs)} of {len(todo)} {want} memory twins to run ({MODEL[stage]})", file=sys.stderr)

    def one(job):
        tid, k0 = job; task = items[tid]["task"]
        for k in range(k0, len(TEMPS[stage])):
            t0 = time.time()
            try: v, _r, conv = solve_and_verify(task["persona"], task["episode"], f"notes_{tid}a{300 + k}", TEMPS[stage][k], model=MODEL[stage])
            except Exception as e: v, conv = {"valid": False, "why": f"rollout error {type(e).__name__}: {str(e)[:300]}"}, []
            if v["why"].startswith("rollout error") and stage == "base":
                raise RuntimeError(f"{tid}: {v['why'][:200]}")   # server down: not an answer; retried next run
            append_jsonl(out, {"train_id": tid, "stage": stage, "model": MODEL[stage], "attempt": k, "temp": TEMPS[stage][k],
                               "valid": v["valid"], "why": v["why"], "seconds": round(time.time() - t0, 1),
                               "thought_per_turn": _per_turn(conv), "thoughts": _thoughts(conv),
                               "conversation": conv if v["valid"] else None})
            if v["valid"]: return f"pass@{k + 1}"
        return "fail"
    res = collections.Counter(); t0 = time.time()
    with ThreadPoolExecutor(workers) as ex:
        for i, r in enumerate(ex.map(one, jobs), 1):
            res[r] += 1
            if i % 10 == 0 or i == len(jobs):
                print(f"[memrenamed:{stage}] {i}/{len(jobs)} {dict(res)} cost=${COST['usd']:.3f} {time.time() - t0:.0f}s", file=sys.stderr)
    append_jsonl(DIR / "costs.jsonl", {"stage": stage, "usd": round(COST["usd"], 4), "calls": COST["calls"], "seconds": round(time.time() - t0)})


def package(kaggle_user):
    from transformers import AutoTokenizer
    from .package_twins import BASE_TOKENIZER, MAX_TOKENS
    tok = AutoTokenizer.from_pretrained(BASE_TOKENIZER); tok = getattr(tok, "tokenizer", tok)
    sol = {}
    for stage in ("teach", "base"):
        for x in read_jsonl(DIR / f"{stage}.jsonl"):
            if x["valid"] and x["train_id"] not in sol: sol[x["train_id"]] = x
    src = {v: [json.loads(l) for l in open(OUT / SRC / f"sft_{v}.jsonl") if l.strip()] for v in ("call", "think")}
    new = {"call": [], "think": []}; missing, too_long = [], {}
    for r in src["think"]:
        if r["capability"] != "memory":
            for v in new: new[v].append(next(x for x in src[v] if x["id"] == r["id"]))
            continue
        x = sol.get(r["id"])
        if not x: missing.append(r["id"]); continue
        call, think = rows_for({"id": r["id"], "type": r["type"], "category": r["category"], "conversation": x["conversation"]}, filler=False)
        n = len(tok(think["text"])["input_ids"]) + 1
        if n > MAX_TOKENS: too_long[r["id"]] = n; continue
        meta = {"capability": "memory", "role": r["role"], "teacher": "deepseek_med",
                "thought_source": "deepseek_med" if r["role"] == "targeted" else "base",
                "thought_per_turn": x["thought_per_turn"], "n_tokens": n, "interface": "renamed"}
        new["call"].append({**call, **meta}); new["think"].append({**think, **meta})
    n = len(new["think"]); name = f"sft_twins{n}_deepseek_med_memrenamed"; d = OUT / name
    d.mkdir(parents=True, exist_ok=True)
    for v, rows in new.items(): (d / f"sft_{v}.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))
    slug = f"cs682-train-twins{n}-deepseek-med-memrenamed"
    (d / "dataset-metadata.json").write_text(json.dumps({
        "title": slug, "id": f"{kaggle_user}/{slug}", "licenses": [{"name": "CC-BY-SA-4.0"}],
        "subtitle": f"{n} twin rows; memory rows re-solved on a renamed memory API",
        "description": f"CS682 ablation. {SRC} with every memory row re-solved on a renamed memory API (same behaviour as BFCL's "
                       "MemoryAPI_kv, new tool names, parameters, result fields and prompt wording). Non-memory rows unchanged. "
                       "sft_think.jsonl / sft_call.jsonl, Gemma 4 chat template. Train with --types ABCD."}, indent=1))
    c = collections.Counter(f"{r['capability']}/{r['role']}" for r in new["think"])
    man = {"targeted_shared": sorted(r["id"] for r in new["think"] if r["role"] == "targeted"),
           "anchors": sorted(r["id"] for r in new["think"] if r["role"] == "anchor"), "teachers": ["deepseek_med"],
           "max_tokens": MAX_TOKENS, "left_out_too_long": too_long, "left_out_unsolved": missing, "derived_from": SRC,
           "sets": {"deepseek_med": {"dir": str(d.relative_to(OUT.parent.parent)), "slug": slug, "rows": n,
                                     "by_capability_role": dict(sorted(c.items())), "max_tokens": max(r["n_tokens"] for r in new["think"])}}}
    (OUT / f"{name}_manifest.json").write_text(json.dumps(man, indent=1))
    print(json.dumps({k: man[k] for k in ("left_out_unsolved", "left_out_too_long", "sets")}, indent=1))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=("teach", "base", "package"))
    ap.add_argument("--ids", default="")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--kaggle-user", default="shashankbhatt")
    a = ap.parse_args()
    if a.cmd == "package": package(a.kaggle_user)
    else: run(a.cmd, set(filter(None, a.ids.split(","))), a.workers if a.cmd == "teach" else 1)


if __name__ == "__main__":
    main()
