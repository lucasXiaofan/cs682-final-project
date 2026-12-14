"""Write a BFCL id list (eval-notebook format) for labelling the bnb-4bit base model with thinking on.

  python3 src/scripts/make_label_ids.py candidates   # the 2,123 test candidates not yet run with thinking on
  python3 src/scripts/make_label_ids.py seeds        # the 1,623 live seed-pool items (only if candidates give < 700 wrong)

Already-labelled ids come from data/results/kaggle/cs682-eval-base-think/per_case.jsonl (2026-11-27, greedy, same notebook).
Output: data/eval_sets/label_think_<pool>.json with {"name", "ids": {category: [{"id", "bfcl_id", "label": "unknown"}]}}.
"""
import json, pathlib, sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
OUT = ROOT / "data/kaggle_test_candidates/out"
DONE = ROOT / "data/results/kaggle/cs682-eval-base-think/per_case.jsonl"


def pool(name):
    if name == "candidates":
        single = json.load(open(OUT / "test_candidates_single_turn.json"))
        fixed = json.load(open(OUT / "manifest.json"))["fixed_test_ids"]
        ids = {c: [x["id"] for x in v] for c, v in single.items() if isinstance(v, list)}
        for c, v in fixed.items():   # manifest writes memory ids as memory_N-..., the eval runs as memory_kv_N-...
            ids.setdefault(c, []).extend("memory_kv_" + i[len("memory_"):] if c == "memory_kv" and not i.startswith("memory_kv_") else i for i in v)
        return ids
    if name == "seeds":
        seeds = json.load(open(OUT / "train_seed_pool.json"))
        return {c: [x["id"] for x in v] for c, v in seeds.items() if isinstance(v, list)}
    sys.exit(f"unknown pool {name!r}: use candidates | seeds")


def main(name):
    done = {json.loads(l)["id"] for l in open(DONE) if l.strip()}
    ids = pool(name)
    total = sum(map(len, ids.values()))
    todo = {c: [i for i in v if i not in done] for c, v in ids.items()}
    todo = {c: v for c, v in todo.items() if v}
    n = sum(map(len, todo.values()))
    assert not any(c in ("multi_turn_base", "memory_kv") for c in todo), "multi-turn/memory ids need their own id mapping"
    out = {"name": f"label_think_{name}_{n}", "pool": name, "pool_size": total, "already_labelled": total - n,
           "ids": {c: [{"id": i, "bfcl_id": i, "label": "unknown"} for i in v] for c, v in todo.items()}}
    path = ROOT / f"data/eval_sets/label_think_{name}.json"
    path.write_text(json.dumps(out, indent=1))
    print(path.relative_to(ROOT), f"pool {total}, already labelled {total - n}, to run {n}:", {c: len(v) for c, v in todo.items()})


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "candidates")
