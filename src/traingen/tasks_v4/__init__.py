"""train_200_v4 tasks = reused tasks_v2/v3 tasks picked by src.traingen.select_v4 (data/train/tasks_v4/plan.json)
+ new tasks written by Claude Code in new_*.py (ask rows, near misses + contrastive siblings, value-dependent chains).

`export()` writes the merged set to data/train/tasks_v4/*.json (each task keeps `_origin` = reused:tasks_v2 | reused:tasks_v3 | new:v4);
`TRAINGEN_SET=v4 ... run_v2 run` reads those files. New task ids / persona ids start with "v4".
Memory (D): all v2 + v3 personas; validate_tasks.d_pick takes the plan's memory split from them.
"""
import copy, importlib, json

from ..common import OUT, train_dir

DIR = OUT / "tasks_v4"
FILES = {"A": "A_single.json", "B": "B_single.json", "C": "C_multiturn.json", "D": "D_personas.json"}
NEW = {"A": ["new_a"], "B": ["new_b"], "C": ["new_c"]}


def reused():
    plan = json.load(open(DIR / "plan.json"))
    want = {i for v in plan["reused"].values() for i in v}; kind = plan.get("reused_kind", {})
    out = {}
    for s in ("tasks_v2", "tasks_v3"):
        for typ, f in FILES.items():
            for t in json.load(open(train_dir(s) / f)):
                if typ == "D" or t["task_id"] in want:
                    t = dict(t, _origin=f"reused:{s}")
                    if typ != "D" and t["task_id"] in kind: t["kind"] = kind[t["task_id"]]
                    out.setdefault(typ, []).append(t)
    return out


def new():
    out = {}
    for typ, mods in NEW.items():
        for m in mods:
            try: mod = importlib.import_module(f".{m}", __package__)
            except ImportError: continue
            for t in copy.deepcopy(mod.TASKS):
                if not t["task_id"].startswith("v4"): t["task_id"] = "v4" + t["task_id"]
                out.setdefault(typ, []).append(dict(t, _origin="new:v4"))
    return out


def build_all():
    out = reused()
    for typ, rows in new().items(): out.setdefault(typ, []).extend(rows)
    return out


def export():
    DIR.mkdir(parents=True, exist_ok=True)
    for t, tasks in build_all().items():
        json.dump(tasks, open(DIR / FILES[t], "w"), indent=1, ensure_ascii=False)
    return DIR


def load():
    return {t: json.load(open(DIR / f)) for t, f in FILES.items() if (DIR / f).exists()}
