"""Data for the E10/E11 page (docs/pages/2026-12-09_e10_e11_own_voice.html): scores, thinking-loop rates, failure anatomy,
training-set make-up and student-run yields. Writes docs/pages/2026-12-09_e10_e11_data.json and copies it into the page's
<script id="data"> block, so the page stays one self-contained file.

    uv run python -m src.report.e10_e11_data

A run whose data/results/kaggle folder is missing (E10 while it is still evaluating) is left out, and the page shows it as pending.
Aggregates only: no eval item id is read into the output.
"""
import collections, glob, json, os, re, subprocess, sys
from pathlib import Path

if __name__ != "__main__": raise ImportError("run as a script: uv run python -m src.report.e10_e11_data")

ROOT = Path(__file__).resolve().parents[2]
K = ROOT / "data/results/kaggle"
PAGE = ROOT / "docs/pages/2026-12-09_e10_e11_own_voice.html"
OUT = ROOT / "docs/pages/2026-12-09_e10_e11_data.json"
TMP = Path(os.environ.get("TMPDIR", "/tmp"))
EVAL = {"m4": ["cs682-eval-mtapps-m4-mt-apps-v1", "cs682-eval-mtapps-m4-mt-apps-v1-rest"],
        "e10": ["cs682-eval-mtapps-e10-mt-apps-v1"], "e11": ["cs682-eval-mtapps-e11-mt-apps-v1"]}
have = {k: v for k, v in EVAL.items() if all((K / d / "per_case.jsonl").exists() for d in v)}
print("runs with results:", list(have), file=sys.stderr)

# ---- scores (f, b, gaps to placebo with 95% item bootstrap, BFCL error types) ----------------------------------------
sj = TMP / "e10_e11_score.json"
cmd = [sys.executable, "-m", "src.scripts.score_mt_apps", "--json", str(sj)]
for k, ds in have.items(): cmd += ["--model", f"{k}=" + ",".join(f"data/results/kaggle/{d}/per_case.jsonl" for d in ds)]
subprocess.run(cmd, cwd=ROOT, check=True, stdout=subprocess.DEVNULL)
score = json.loads(sj.read_text())

# ---- thinking loop, progress, failure anatomy (src/scripts/diagnose_mt_apps.py) -----------------------------------------
dj = TMP / "e10_e11_diag.json"
env = dict(os.environ, PYTHONPATH=str(ROOT),
           RUNS_EXTRA=",".join(f"{k}={'+'.join(v)}" for k, v in have.items() if k != "m4"),
           TRAIN_EXTRA="e10=data/train/sft_mtapps153_anchors/sft_think.jsonl,e11=data/train/sft_mtapps72_ownvoice/sft_think.jsonl")
subprocess.run([sys.executable, "-m", "src.scripts.diagnose_mt_apps", str(dj)], cwd=ROOT, env=env, check=True, stdout=subprocess.DEVNULL)
diag = json.loads(dj.read_text())
loop = {}
for k, v in diag["eval"].items():
    n = sum(s["n"] for s in v["steps"].values()); c = sum(s["capped_empty"] for s in v["steps"].values())
    loop[k] = {"steps": n, "capped": c, "by_group": v["capped_by_group"], "items_with_cap": v["items_with_cap"],
               "progress": v["progress"], "anatomy": v["anatomy"],
               "trained_broken": v["trained_broken"], "trained_broken_with_cap": v["trained_broken_with_cap"]}
train = {k.removeprefix("train_"): diag[k] for k in ("train_m4", "train_e10", "train_e11", "train_e6_multi_turn")}

# ---- student runs: how often the base solved the written tasks, alone and with the hidden reference -------------------
from src.traingen import mtapps
man = json.loads((ROOT / "data/train/sft_mtapps105_deepseek_med_manifest.json").read_text())
t105 = set(man["targeted_shared"])
rows = [json.loads(l) for f in sorted(glob.glob(str(ROOT / "data/train/mtapps_v1/student*.jsonl"))) for l in open(f)]
P = mtapps.student_rows()
def tally(mode, ids):
    tried = {r["task_id"] for r in rows if r["mode"] == mode and r["task_id"] in ids}
    passed = {i for i in tried if (i, mode) in P}
    leaked = {r["task_id"] for r in rows if r["mode"] == mode and r["task_id"] in ids and (r["task_id"], mode) not in P
              and r["why"].startswith("thought mentions the reference")}
    return {"tried": len(tried), "passed": len(passed), "leak_only": len(leaked - passed),
            "tries": sum(1 for r in rows if r["mode"] == mode and r["task_id"] in ids)}
all_ids = {r["task_id"] for r in rows}
students = {"rest_base": tally("base", all_ids - t105), "teacher_base": tally("base", t105), "teacher_hint": tally("hint", t105),
            "teacher_covered": sum(1 for i in t105 if (i, "base") in P or (i, "hint") in P), "teacher_tasks": len(t105),
            "rest_tasks": len(all_ids - t105)}

# ---- training sets ----------------------------------------------------------------------------------------------------
def mix(path):
    c = collections.Counter()
    for l in open(ROOT / path):
        r = json.loads(l); c[r.get("role", "?") + "/" + str(r.get("teacher", "?"))] += 1
    return dict(c)
sets = {"m4": mix("data/train/sft_mtapps105_deepseek_med/sft_think.jsonl"),
        "e10": mix("data/train/sft_mtapps153_anchors/sft_think.jsonl"),
        "e11": mix("data/train/sft_mtapps72_ownvoice/sft_think.jsonl")}
left = {k: json.loads((ROOT / f"data/train/sft_mtapps{n}_manifest.json").read_text())["left_out"] for k, n in
        (("e10", "153_anchors"), ("e11", "72_ownvoice"))}
loss = {}
for k, d in (("e10", "cs682-train-mtapps-anchors-think"), ("e11", "cs682-train-mtapps-ownvoice-think"),
             ("m4", "cs682-train-mtapps105-deepseek-med-think")):
    f = K / d / "adapter/train_info.json"
    if f.exists(): loss[k] = json.loads(f.read_text()).get("train_loss")

# ---- one hinted own-voice row in full (a training task written from a train_source parent; no eval item) ---------------
from src.traingen import bfcl_apps_renamed as RN
EX = "multi_turn_base_ma165"
T = {t["task_id"]: t for t in mtapps.tasks()}[EX]
row = next(json.loads(l) for l in open(ROOT / "data/train/sft_mtapps72_ownvoice/sft_think.jsonl") if json.loads(l)["id"] == EX)
runs_ex = [r for r in rows if r["task_id"] == EX]
hint_run = next(r for r in runs_ex if r["mode"] == "hint" and (EX, "hint") in P and r.get("conversation"))
teacher_row = next((json.loads(l) for l in open(ROOT / "data/train/sft_mtapps105_deepseek_med/sft_think.jsonl") if json.loads(l)["id"] == EX), None)
def doc(d):
    req = d["parameters"].get("required", [])
    return {"name": d["name"], "desc": d["description"].split("Tool description: ")[-1],
            "params": [{"name": k, "type": v.get("type"), "req": k in req, "desc": v.get("description", "")}
                       for k, v in d["parameters"]["properties"].items()],
            "returns": list(d.get("response", {}).get("properties", {}))}
example = {"task_id": EX, "apps": T["classes"], "parent": T["twin_of"], "parent_failure": T.get("parent_failure"), "traps": T.get("traps"),
           "app_intro": RN.docs(T["classes"][0])[0]["description"].split(" Tool description:")[0],
           "docs": [doc(d) for c in T["classes"] for d in RN.docs(c)], "state": T["initial_config"], "turns": T["turns"],
           "gold_raw": T["gold_raw"], "hints": [mtapps.HINT.format(calls="; ".join(c)) for c in T["gold_raw"]],
           "attempts": [{"mode": r["mode"], "attempt": r["attempt"], "valid": r is hint_run or r["valid"],
                         "why": r["why"][:160], "thoughts": r["thoughts"]} for r in runs_ex],
           "conversation": [m for m in hint_run["conversation"] if m["role"] != "system"], "row_text": row["text"], "row_tokens": row["n_tokens"],
           "row_has_hint": any(w in row["text"] for w in ("Reference for this request", "hidden from the user")),
           "teacher_thoughts": [len(m) for m in re.findall(r"<\|channel>thought\n(.*?)<channel\|>", teacher_row["text"], re.S)] if teacher_row else None}

D = {"made": "2026-12-09", "example": example, "pending": [k for k in EVAL if k not in have], "score": score, "loop": loop, "train": train,
     "students": students, "sets": sets, "left_out": left, "train_loss": loss}
OUT.write_text(json.dumps(D, indent=1))
html = PAGE.read_text()
html = re.sub(r'(<script id="data" type="application/json">).*?(</script>)', lambda m: m.group(1) + json.dumps(D) + m.group(2), html, flags=re.S)
PAGE.write_text(html)
print("wrote", OUT, "and", PAGE, file=sys.stderr)
