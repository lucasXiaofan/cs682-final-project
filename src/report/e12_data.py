"""Data for the E12 page (docs/pages/2026-12-10_e12_hint_distillation.html): hint yields, training-set make-up, dev_v1
scores against the placebo and E5, the paired writer gap, failure types of fixes and breaks, and the thinking-cap rate.
Writes docs/pages/2026-12-10_e12_data.json and copies it into the page's <script id="data"> block.

    uv run python -m src.report.e12_data

A run whose data/results/kaggle folder is missing is left out, and the page shows it as pending.
dev_v1 only; aggregates only (no item id is written).
"""
import collections, glob, json, os, re, subprocess, sys
from pathlib import Path

if __name__ != "__main__": raise ImportError("run as a script: uv run python -m src.report.e12_data")

ROOT = Path(__file__).resolve().parents[2]
K = ROOT / "data/results/kaggle"
PAGE = ROOT / "docs/pages/2026-12-10_e12_hint_distillation.html"
OUT = ROOT / "docs/pages/2026-12-10_e12_data.json"
TMP = Path(os.environ.get("TMPDIR", "/tmp"))
DH = ROOT / "data/train/twinhints_v1"
PLACEBO = "cs682-eval-placebo200-dev-v1"
RUNS = [("placebo", "Placebo (200 chat rows)", PLACEBO),
        ("e5", "E5: DeepSeek's own rows, 280", "cs682-eval-twins280-deepseek-med-dev-v1"),
        ("e12d", "E12-D: student rows, DeepSeek hint", "cs682-eval-twinhint-deepseek-dev-v1"),
        ("e12c", "E12-C: student rows, Claude hint", "cs682-eval-twinhint-claude-dev-v1")]
have = [r for r in RUNS if (K / r[2] / "per_case.jsonl").exists()]
print("runs with results:", [r[0] for r in have], file=sys.stderr)
CAPS = ("memory", "multi_turn", "relevance", "single_turn")


def score(model, placebo):
    j = TMP / f"e12_{model}_{placebo}.json"
    subprocess.run([sys.executable, "-m", "src.scripts.score_eval_run", str(K / model / "per_case.jsonl"), "--set", "dev_v1",
                    "--placebo", str(K / placebo / "per_case.jsonl"), "--json", str(j)], cwd=ROOT, check=True, stdout=subprocess.DEVNULL)
    return json.loads(j.read_text())


out = {"runs": [{"key": k, "label": lab, "run": d} for k, lab, d in RUNS], "have": [r[0] for r in have]}

# ---- scores: each run vs the placebo; the two E12 arms against each other --------------------------------------------
out["scores"] = {}
for k, _, d in have:
    if k == "placebo": continue
    s = score(d, PLACEBO)
    out["scores"][k] = {"model": s["runs"]["model"], "gap": s["gap"]}
    out["scores"]["placebo"] = s["runs"]["placebo"]
    out["n"] = s["n"]
if {"e12d", "e12c"} <= set(out["have"]):
    s = score(RUNS[3][2], RUNS[2][2])
    out["writer_gap"] = s["gap"]   # Claude-hint arm minus DeepSeek-hint arm, paired by item

# ---- fixes and breaks by failure type (same rules as the failure-type page) -------------------------------------------
from src.report import failure_type_fixes_data as ftf
tax = {c["id"]: c["failure_type"] for c in json.load(open(ftf.TAX))["cases"]}
base = ftf.per_case(PLACEBO)
base_right = {i for i, r in base.items() if r["base_label"] == "right"}
base_wrong = {i for i in base if i not in base_right}
out["base"] = {"wrong_by_skill": dict(collections.Counter(ftf.skill(base[i]["category"]) for i in base_wrong)),
               "right_by_skill": dict(collections.Counter(ftf.skill(base[i]["category"]) for i in base_right))}
out["types"] = {t: lab for t, (g, lab, *_) in ftf.ft.TYPES.items()}
out["fixbreak"] = {}
for k, _, d in have:
    pc = ftf.per_case(d)
    ok = {i: bool(pc[i]["correct"]) and pc[i].get("generated", True) for i in base if i in pc}
    broken = {i: base[i]["category"] for i in base_right if not ok.get(i)}
    out["fixbreak"][k] = {
        "fixed": sum(1 for i in base_wrong if ok.get(i)), "broken": len(broken),
        "fixed_by_skill": dict(collections.Counter(ftf.skill(base[i]["category"]) for i in base_wrong if ok.get(i))),
        "broken_by_skill": dict(collections.Counter(ftf.skill(c) for c in broken.values())),
        "fixed_by_type": dict(collections.Counter(tax[i] for i in base_wrong if ok.get(i))),
        "broken_by_type": dict(collections.Counter(ftf.classify_wrong(d, broken).values()))}

# ---- thinking cap: server steps that hit the 2,048-token budget with no answer ----------------------------------------
out["cap"] = {}
for k, _, d in have:
    n = c = 0
    for f in glob.glob(str(K / d / "logs" / "server*.log")):
        for line in open(f, errors="replace"):
            if not line.startswith('{"t"'): continue
            r = json.loads(line); n += 1; c += r["out"] >= 2048 and not r["text"].strip()
    out["cap"][k] = {"steps": n, "capped": c}

# ---- hint yields: run 1 (whisper in the prompt) and run 2 (hint opens the thought) ------------------------------------
T = json.loads((DH / "tasks.json").read_text())
out["tasks_by_skill"] = dict(collections.Counter(t["capability"] for t in T.values()))
def yields(files, mode):
    rows = [json.loads(l) for f in files for l in open(f)]
    rows = [r for r in rows if r.get("hint_mode", "whisper") == mode]
    Y = {}
    for arm in ("deepseek", "claude"):
        R = [r for r in rows if r["arm"] == arm]
        clean = {r["train_id"] for r in R if r["valid"]}
        solved = clean | {r["train_id"] for r in R if r.get("conversation")}   # leak rows keep their (correct) conversation
        Y[arm] = {"attempts": len(R), "leak_rejected": sum(r["why"].startswith("thought mentions the hint") for r in R),
                  "clean": dict(collections.Counter(T[i]["capability"] for i in clean)),
                  "solved": dict(collections.Counter(T[i]["capability"] for i in solved))}
    return Y
out["yield"] = {"whisper": yields(sorted(glob.glob(str(DH / "whisper" / "student*.jsonl"))), "whisper"),
                "prefill": yields(sorted(glob.glob(str(DH / "student*.jsonl"))), "prefill")}
hints = {arm: [json.loads(l) for l in open(DH / f"hints_{arm}.jsonl")] for arm in ("deepseek", "claude")}
def words(arm):
    w = sorted(len(h.split()) for x in hints[arm] if x.get("ok", True) for h in x["hints"] if h)
    return {"median": w[len(w) // 2], "n": len(w)}
out["hint_words"] = {arm: words(arm) for arm in hints}

# ---- training sets --------------------------------------------------------------------------------------------------
out["train"] = {}
for arm in ("deepseek", "claude"):
    m = sorted(glob.glob(str(ROOT / f"data/train/sft_twinhint*_{arm}_manifest.json")))[-1]
    man = json.loads(open(m).read()); s = man["sets"][arm]
    out["train"][arm] = {"rows": s["rows"], "slug": s["slug"], "by": s["by_capability_role"], "match": man["match"], "left_out": man["left_out"]}

# ---- one training example in both arms: a memory twin both arms kept (shortest), as rows show it ---------------------
def rows(arm):
    m = json.loads(open(sorted(glob.glob(str(ROOT / f"data/train/sft_twinhint*_{arm}_manifest.json")))[-1]).read())
    return {json.loads(l)["id"]: json.loads(l) for l in open(ROOT / m["sets"][arm]["dir"] / "sft_think.jsonl")}
RD, RC = rows("deepseek"), rows("claude")
common = [i for i in RD if i in RC and RD[i]["role"] == "own_hinted" and RD[i]["capability"] == "memory"]
ex = min(common, key=lambda i: len(RD[i]["text"]) + len(RC[i]["text"]))
def steps(conv):
    out = []
    for m in conv:
        if m["role"] == "assistant": out.append({"thought": m.get("reasoning") or "", "reply": m["content"]})
        elif m["role"] == "user" and out: out[-1]["result"] = m["content"][:400]
    return out
Sx = {arm: next(json.loads(l) for f in glob.glob(str(DH / "student_kaggle_prefill_*.jsonl")) for l in open(f)
                if json.loads(l)["train_id"] == ex and json.loads(l)["arm"] == arm and json.loads(l)["valid"]) for arm in ("deepseek", "claude")}
q = T[ex]["task"]
conv0 = Sx["deepseek"]["conversation"]
out["example"] = {"id": ex, "persona": q.get("persona", {}).get("persona"), "question": q.get("query"),
                  "first_user": next(m["content"] for m in conv0 if m["role"] == "user")[-600:],
                  "hints": {arm: T[ex]["hints"][arm] for arm in ("deepseek", "claude")},
                  "steps": {arm: steps(Sx[arm]["conversation"]) for arm in ("deepseek", "claude")}}

OUT.write_text(json.dumps(out, indent=1))
print("wrote", OUT.relative_to(ROOT), file=sys.stderr)
if PAGE.exists():
    p = PAGE.read_text()
    p = re.sub(r'(<script id="data" type="application/json">).*?(</script>)',
               lambda m: m.group(1) + json.dumps(out, separators=(",", ":")) + m.group(2), p, flags=re.S)
    PAGE.write_text(p); print("updated", PAGE.relative_to(ROOT), file=sys.stderr)
