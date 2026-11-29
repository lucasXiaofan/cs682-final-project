"""Which hand-written task set the v2 pipeline (validate_tasks, run_v2, render) works on. Pick with TRAINGEN_SET:

  v2 (default)  tasks_v2 -> data/train/tasks_v2 -> data/train/pilot_200_v2   200 rows = plan(200)
  v3            tasks_v3 -> data/train/tasks_v3 -> data/train/train_800_v3   800 rows = plan(1000) - plan(200)

  v4            tasks_v4 -> data/train/tasks_v4 -> data/train/train_200_v4   200 rows = data/train/tasks_v4/plan.json (src.traingen.select_v4):
                reused v2/v3 TASKS + new tasks, every task solved again by the student first (local bnb, up to 3 samples),
                teacher only for failures (docs/plan/2026-11-28_train_v4_build_plan.md). Replaces the row-reuse design of plan_v4.

v3 adds to v2 so that pilot_200_v2 + train_800_v3 has exactly plan(1000)'s composition, with no task shared between them.
"""
import importlib, os

from .common import OUT, train_dir

SETS = {"v2": {"pkg": "tasks_v2", "out": "pilot_200_v2", "n": 200, "minus": 0},
        "v3": {"pkg": "tasks_v3", "out": "train_800_v3", "n": 1000, "minus": 200},
        "v4": {"pkg": "tasks_v4", "out": "train_200_v4", "n": 200, "minus": 0}}   # plan: data/train/tasks_v4/plan.json
NAME = os.environ.get("TRAINGEN_SET", "v2")
CFG = SETS[NAME]
OUT_DIR = train_dir(CFG["out"])
TASK_DIR = train_dir(CFG["pkg"])


def tasks():
    return importlib.import_module(f".{CFG['pkg']}", __package__)


def plan_set():
    """Composition this set must have: plan(n), minus plan(minus) for an add-on set."""
    if NAME == "v4": return plan_v4_gaps()
    from .__main__ import plan
    p = plan(CFG["n"])
    if not CFG["minus"]: return p
    q = plan(CFG["minus"])
    sub = lambda a, b: {k: a[k] - b.get(k, 0) for k in a}
    return {**p, "n": p["n"] - q["n"], "per_category": sub(p["per_category"], q["per_category"]),
            "per_type": sub(p["per_type"], q["per_type"]), "memory_split": sub(p["memory_split"], q["memory_split"]),
            "rule": p["rule"] + f"; this set = plan({CFG['n']}) - plan({CFG['minus']})"}


def plan_v4_gaps():
    """Composition of train_200_v4 from data/train/tasks_v4/plan.json (src.traingen.select_v4)."""
    import collections, json
    P = json.load(open(OUT / "tasks_v4" / "plan.json"))
    from .__main__ import TYPE
    per_cat = {c: q["n"] for c, q in P["quota"].items()}
    per_type = collections.Counter()
    for c, n in per_cat.items(): per_type[TYPE[c]] += n
    return {"n": sum(per_cat.values()), "rule": P["rule"], "per_category": per_cat,
            "per_type": dict(per_type), "memory_split": P["memory_split"]}
