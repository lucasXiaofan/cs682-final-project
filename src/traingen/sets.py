"""Which hand-written task set the v2 pipeline (validate_tasks, run_v2, render) works on. Pick with TRAINGEN_SET:

  v2 (default)  tasks_v2 -> data/train/tasks_v2 -> data/train/pilot_200_v2   200 rows = plan(200)
  v3            tasks_v3 -> data/train/tasks_v3 -> data/train/train_800_v3   800 rows = plan(1000) - plan(200)

v3 adds to v2 so that pilot_200_v2 + train_800_v3 has exactly plan(1000)'s composition, with no task shared between them.
"""
import importlib, os

from .common import OUT

SETS = {"v2": {"pkg": "tasks_v2", "out": "pilot_200_v2", "n": 200, "minus": 0},
        "v3": {"pkg": "tasks_v3", "out": "train_800_v3", "n": 1000, "minus": 200}}
NAME = os.environ.get("TRAINGEN_SET", "v2")
CFG = SETS[NAME]
OUT_DIR = OUT / CFG["out"]
TASK_DIR = OUT / CFG["pkg"]


def tasks():
    return importlib.import_module(f".{CFG['pkg']}", __package__)


def plan_set():
    """Composition this set must have: plan(n), minus plan(minus) for an add-on set."""
    from .__main__ import plan
    p = plan(CFG["n"])
    if not CFG["minus"]: return p
    q = plan(CFG["minus"])
    sub = lambda a, b: {k: a[k] - b.get(k, 0) for k in a}
    return {**p, "n": p["n"] - q["n"], "per_category": sub(p["per_category"], q["per_category"]),
            "per_type": sub(p["per_type"], q["per_type"]), "memory_split": sub(p["memory_split"], q["memory_split"]),
            "rule": p["rule"] + f"; this set = plan({CFG['n']}) - plan({CFG['minus']})"}
