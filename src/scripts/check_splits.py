"""Audit the published E5/E6 data without network access or model inference."""
import json
from pathlib import Path

DATA = Path(__file__).resolve().parents[2] / "data"


def load(path):
    return json.loads((DATA / path).read_text())


def check_package(manifest, size, twins, assignment):
    roles = {tid: "targeted" for tid in manifest["targeted_shared"]}
    roles.update(dict.fromkeys(manifest["anchors"], "anchor"))
    if len(roles) != size or len(manifest["targeted_shared"]) + len(manifest["anchors"]) != size:
        raise ValueError(f"Expected {size} distinct tasks in manifest")
    for tid, role in roles.items():
        item = twins[tid]
        parents = item["task"]["twin_of"]
        if not parents or any(assignment[p] != "train_source" for p in parents):
            raise ValueError(f"{tid} has missing or ineligible parents")
        if item["row"]["role"] != role:
            raise ValueError(f"{tid} role disagrees with the twin table")
    folder = DATA / "train" / f"sft_twins{size}_deepseek_med"
    for variant in ("call", "think"):
        path = folder / f"sft_{variant}.jsonl"
        seen = set()
        with path.open() as rows:
            for line in rows:
                row = json.loads(line)
                tid = row["id"]
                if tid in seen or row["role"] != roles.get(tid) or row["variant"] != variant:
                    raise ValueError(f"Unexpected or duplicate row {tid} in {path}")
                seen.add(tid)
        if seen != set(roles):
            raise ValueError(f"Task IDs in {path} disagree with manifest")
    print(f"{folder.name} verified {size} tasks in both variants")


def main():
    assignment = load("eval/assignment_v1.json")["assigned_to"]
    for split, count in (("dev_v1", 181), ("eval_set_v1", 613)):
        ids = set(load(f"eval/{split}.json")["items"])
        if len(ids) != count or ids != {i for i, name in assignment.items() if name == split}:
            raise ValueError(f"{split} disagrees with frozen assignment or size")
        print(f"{split} verified {count} items")
    twins = load("train/twins.json")["items"]
    for size, suffix in ((280, ""), (512, "_deepseek_med")):
        manifest = load(f"train/sft_twins{size}{suffix}_manifest.json")
        check_package(manifest, size, twins, assignment)


if __name__ == "__main__":
    main()
