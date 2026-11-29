"""Hand-written v2 pilot tasks (Claude Code). `export()` writes them to data/train/tasks_v2/*.json, the files the run reads."""
import copy, json

from ..common import OUT, train_dir

DIR = train_dir("tasks_v2")
FILES = {"A": "A_single.json", "B": "B_single.json", "C": "C_multiturn.json", "D": "D_personas.json"}


def build_all():
    from . import a_single, b_single
    out = {"A": copy.deepcopy(a_single.TASKS), "B": copy.deepcopy(b_single.TASKS)}
    try:
        from . import c_multiturn
        out["C"] = copy.deepcopy(c_multiturn.TASKS)
    except ImportError: pass
    try:
        from . import d_personas
        out["D"] = copy.deepcopy(d_personas.PERSONAS)
    except ImportError: pass
    return out


def export():
    DIR.mkdir(parents=True, exist_ok=True)
    for t, tasks in build_all().items():
        json.dump(tasks, open(DIR / FILES[t], "w"), indent=1, ensure_ascii=False)
    return DIR


def load():
    return {t: json.load(open(DIR / f)) for t, f in FILES.items() if (DIR / f).exists()}
