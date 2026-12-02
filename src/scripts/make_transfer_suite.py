"""Build the T0 transfer suite (2026-12-01): BFCL V4 sets that no training data or design choice has used.

    uv run python -m src.scripts.make_transfer_suite            # -> data/eval/transfer_v1.json

Each block is one step away from the training data (docs/plan/2026-12-01_final_training_plan.md, "Status after the self-check"):
  memory_vector, memory_rec_sum  the held-out memory scenarios (finance, healthcare) on two other memory backends: a new memory API
  simple_java, simple_javascript new type systems (all items)
  multi_turn_miss_param/func     "ask when something is missing"; conversations of the 18 train_source parents are excluded
Labels are "unknown": the base model's run on this suite supplies them (score with src/scripts/score_transfer.py).
"""
import json, random
from pathlib import Path

from bfcl_eval.utils import load_dataset_entry

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "data/eval/transfer_v1.json"
MEM_SCENARIOS = ("finance", "healthcare")      # eval_set_v1's memory families; training used customer + student
N_MISS, SEED = 30, 682


def first_user(e):
    for turn in e["question"]:
        for m in turn:
            if m.get("role") == "user":
                return m["content"].strip()
    return ""


def main():
    A = json.loads((ROOT / "data/eval/assignment_v1.json").read_text())["assigned_to"]
    parents = [i for i, v in A.items() if v == "train_source" and i.startswith("multi_turn_base")]
    base = {e["id"]: e for e in load_dataset_entry("multi_turn_base")}
    parent_idx = {i.rsplit("_", 1)[1] for i in parents}
    parent_first = {first_user(base[i]) for i in parents}

    ids = {}
    for cat in ("memory_vector", "memory_rec_sum"):
        ids[cat] = [e["id"] for e in load_dataset_entry(cat)
                    if "prereq" not in e["id"] and e["id"].split("-")[1] in MEM_SCENARIOS]
    for cat in ("simple_java", "simple_javascript"):
        ids[cat] = [e["id"] for e in load_dataset_entry(cat)]
    rng = random.Random(SEED)
    for cat in ("multi_turn_miss_param", "multi_turn_miss_func"):
        pool = [e["id"] for e in load_dataset_entry(cat)
                if e["id"].rsplit("_", 1)[1] not in parent_idx and first_user(e) not in parent_first]
        ids[cat] = sorted(rng.sample(pool, N_MISS), key=lambda i: int(i.rsplit("_", 1)[1]))

    suite = {"name": "transfer_v1", "frozen": "2026-12-01",
             "use": "T0 transfer suite: never used for training or choices. Base run supplies the labels.",
             "n": sum(map(len, ids.values())),
             "per_capability_stratum": {c: len(v) for c, v in ids.items()},
             "excluded": {"multi_turn parents (train_source)": len(parents)},
             "ids": {c: [{"bfcl_id": i, "label": "unknown"} for i in v] for c, v in ids.items()}}
    OUT.write_text(json.dumps(suite, indent=1))
    print(OUT, suite["n"], suite["per_capability_stratum"])


if __name__ == "__main__":
    main()
