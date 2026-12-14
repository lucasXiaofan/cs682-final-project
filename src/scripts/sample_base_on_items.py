"""Sample the base model k times on real BFCL single-turn items (the same conditions as the twin difficulty filter:
bnb-4bit, thinking on, T 0.7, BFCL prompt mode via src/llm/mac_server.py) and score each sample with BFCL's own checker.

  uv run python -m src.scripts.sample_base_on_items --ids a,b,... [--k 4] [--out data/results/analysis/base_samples_twin_parents.jsonl]
  uv run python -m src.scripts.sample_base_on_items --twin-parents   # the eval items that have a twin

Why: a greedy-wrong item whose sampled pass rate is high is a boundary item (its label is unstable), so a twin that the
base passes 4/4 may simply match its parent. Resumable (one line per sample).
"""
import argparse, collections, json, pathlib, sys
from concurrent.futures import ThreadPoolExecutor

from bfcl_eval.constants.enums import Language, ReturnFormat
from bfcl_eval.eval_checker.ast_eval.ast_checker import ast_checker
from bfcl_eval.utils import is_function_calling_format_output

from src.traingen.bfcl_bridge import MODEL_NAME, contains_call, decoder, rollout_single
from src.traingen.common import STUDENT_MODEL, append_jsonl, read_jsonl

ROOT = pathlib.Path(__file__).resolve().parents[2]


def score(item, reply):
    c = item["category"]
    if c in ("irrelevance", "live_irrelevance"): return not contains_call(reply)
    if c == "live_relevance": return contains_call(reply)
    try: dec = decoder().decode_ast(reply, ReturnFormat.PYTHON, False)
    except Exception: return False
    if not is_function_calling_format_output(dec): return False
    return bool(ast_checker(item["entry"]["function"], dec, item["ground_truth"]["ground_truth"], Language.PYTHON, c, MODEL_NAME)["valid"])


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--ids", default=""); ap.add_argument("--twin-parents", action="store_true")
    ap.add_argument("--k", type=int, default=4); ap.add_argument("--workers", type=int, default=3)
    ap.add_argument("--out", default="data/results/analysis/base_samples_twin_parents.jsonl")
    a = ap.parse_args()
    items = json.load(open(ROOT / "data/eval/pool_v0.json"))["items"]
    ids = a.ids.split(",") if a.ids else []
    if a.twin_parents:
        ids = sorted({i for t in json.load(open(ROOT / "data/train/twins_v0/tasks.json")) for i in t["twin_of"]})
    out = ROOT / a.out
    have = collections.Counter(r["id"] for r in read_jsonl(out))
    jobs = [(i, k) for i in ids for k in range(have[i], a.k)]
    print(f"{len(ids)} items, {len(jobs)} samples to take", file=sys.stderr)

    def one(job):
        i, k = job; it = items[i]
        e = {"id": f"{i}_s{k}", "question": it["entry"]["question"], "function": it["entry"]["function"]}
        try: reply, conv = rollout_single(e, reasoning=True, temperature=0.7, model=STUDENT_MODEL); ok = score(it, reply)
        except Exception as ex: reply, conv, ok = f"error {type(ex).__name__}: {ex}", [], False
        append_jsonl(out, {"id": i, "sample": k, "temp": 0.7, "correct": ok, "reply": reply[:1500],
                           "thought_chars": len(conv[-1].get("reasoning", "")) if conv else 0})
        return ok
    with ThreadPoolExecutor(a.workers) as ex: list(ex.map(one, jobs))
    R = read_jsonl(out); by = collections.defaultdict(list)
    for r in R: by[r["id"]].append(r["correct"])
    print(json.dumps({i: f"{sum(v)}/{len(v)}" for i, v in sorted(by.items())}, indent=0))


if __name__ == "__main__":
    main()
