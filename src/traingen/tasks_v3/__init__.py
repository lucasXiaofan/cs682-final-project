"""Hand-written v3 tasks (Claude Code): the 800-row add-on to tasks_v2, composition plan(1000) - plan(200) (see sets.py).
`export()` writes them to data/train/tasks_v3/*.json, the files `TRAINGEN_SET=v3 ... run_v2 run` reads.
Every task id / persona id gets the prefix "v3" so pilot_200_v2 + train_800_v3 can be merged without id clashes.
"""
import copy, importlib, json

from ..common import OUT, train_dir

DIR = train_dir("tasks_v3")
FILES = {"A": "A_single.json", "B": "B_single.json", "C": "C_multiturn.json", "D": "D_personas.json"}
PARTS = {"A": ["a_single", "a_live"], "B": ["b_single"], "C": ["c_multiturn"], "D": ["d_personas"]}


def build_all():
    out = {}
    for typ, mods in PARTS.items():
        rows = []
        for m in mods:
            try: mod = importlib.import_module(f".{m}", __package__)
            except ImportError: continue
            rows += copy.deepcopy(getattr(mod, "PERSONAS" if typ == "D" else "TASKS"))
        if not rows: continue
        for r in rows:
            k = "pid" if typ == "D" else "task_id"
            if not r[k].startswith("v3"): r[k] = "v3" + r[k]
        out[typ] = rows
    return out


def export():
    DIR.mkdir(parents=True, exist_ok=True)
    for t, tasks in build_all().items():
        json.dump(tasks, open(DIR / FILES[t], "w"), indent=1, ensure_ascii=False)
    return DIR


def load():
    return {t: json.load(open(DIR / f)) for t, f in FILES.items() if (DIR / f).exists()}
