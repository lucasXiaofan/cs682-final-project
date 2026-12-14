"""Which training settings fix which base failure types, and what the breaks look like (aggregates only).

  uv run python -m src.report.failure_type_fixes_data

Fixes: every base-wrong item carries one failure type from data/results/analysis/failure_taxonomy_bnb_think.json
(src/report/failure_taxonomy_bnb.py). For each eval run we count how many items of each type the adapter gets right.
Breaks: base-right items the adapter gets wrong. The adapter's own wrong answer is classified with the same first-match
rules (src/report/failure_taxonomy.py) on that run's raw bfcl score/result files.
T0 (transfer_v1): per_case has no base label, so base = cs682-eval-transfer-v1-base; memory_vector is void (excluded).

Writes docs/pages/2026-12-08_failure_type_fixes.json and refreshes the inline data of
docs/pages/2026-12-08_failure_type_fixes.html. Item ids are not written (eval_set_v1 rule in CLAUDE.md).
"""
import collections, json, pathlib, re

from src.report import failure_taxonomy as ft
from src.report import failure_taxonomy_bnb as fb   # registers the three thinking-on types in ft.TYPES

ROOT = pathlib.Path(__file__).resolve().parents[2]
K = ROOT / "data/results/kaggle"
TAX = ROOT / "data/results/analysis/failure_taxonomy_bnb_think.json"
OUT = ROOT / "docs/pages/2026-12-08_failure_type_fixes.json"
PAGE = ROOT / "docs/pages/2026-12-08_failure_type_fixes.html"

RUNS = {  # key: (set, label, run dir, short description)
    "eval": [
        ("E2", "placebo (200 chat rows)", "cs682-eval-placebo200-eval-set-v1"),
        ("E5", "DeepSeek twins, 280 rows (main)", "cs682-eval-twins280-deepseek-med-eval-set-v1"),
        ("E6", "DeepSeek twins, 512 rows", "cs682-eval-twins512-deepseek-med-eval-set-v1"),
    ],
    "dev": [
        ("E2", "placebo (200 chat rows)", "cs682-eval-placebo200-dev-v1"),
        ("E1", "generic pilot, 200 rows", "cs682-eval-pilot200v2-dev-v1"),
        ("E3a-D", "DeepSeek twins, 103 rows", "cs682-eval-twins103-deepseek-med-dev-v1"),
        ("E3a-G", "Gemma 31B twins, 103 rows", "cs682-eval-twins103-gemma31b-dev-v1"),
        ("E3b-G", "Gemma 31B twins, 280 rows", "cs682-eval-twins280-gemma31b-dev-v1"),
        ("E5", "DeepSeek twins, 280 rows (main)", "cs682-eval-twins280-deepseek-med-dev-v1"),
        ("E4", "E5 rows, 3 epochs + lr 2e-4", "cs682-eval-twins280-deepseek-med-ep3lr2e4-dev-v1"),
        ("E7", "E5 without anchors (179 rows)", "cs682-eval-twins179-noanchor-dev-v1"),
        ("E8", "E5, memory tools renamed", "cs682-eval-twins277-memrenamed-dev-v1"),
        ("E6", "DeepSeek twins, 512 rows", "cs682-eval-twins512-deepseek-med-dev-v1"),
    ],
    "transfer": [
        ("E2", "placebo (200 chat rows)", "cs682-eval-transfer-v1-placebo"),
        ("E5", "DeepSeek twins, 280 rows (main)", "cs682-eval-transfer-v1-e5"),
        ("E6", "DeepSeek twins, 512 rows", "cs682-eval-transfer-v1-e6"),
    ],
}
TRANSFER_BASE = "cs682-eval-transfer-v1-base"

SKILL = {"irrelevance": "relevance", "live_irrelevance": "relevance", "live_relevance": "relevance",
         "multi_turn_base": "multi-turn", "memory_kv": "memory"}


def skill(cat):
    if cat.startswith("memory"): return "memory"
    if cat.startswith("multi_turn"): return "multi-turn"
    return SKILL.get(cat, "single-turn")


def classify_wrong(run_dir, ids):
    """failure type of the run's own answer for each id in ids (wrong items only)."""
    d = K / run_dir
    scores, results = {}, {}
    for p in (d / "bfcl").rglob("*_score.json"):
        for r in ft.jl(p)[1:]: scores[r["id"]] = r
    for p in (d / "bfcl").rglob("*_result.json"):
        if "prereq" in p.name: continue
        for r in ft.jl(p): results[r["id"]] = r
    snaps = {}
    mem = next((p.parent for p in (d / "bfcl").rglob("BFCL_v4_memory_kv_result.json")), None)
    if mem:
        ft.MEM = mem
        snaps = {p.name.split("_final")[0]: json.load(open(p)) for p in (mem / "memory_snapshot").glob("*_final.json")}
    out = {}
    for i, cat in ids.items():
        rec = scores.get(i)
        try:
            if rec is None: t = "not_generated"
            elif cat == "memory_kv" and "details" not in rec["error"]:
                t = "mem_searched_still_wrong" if any(ft.is_call(s) for tt in results[i]["result"] for s in tt) else "other"
            elif cat == "memory_kv": t = ft.classify_memory(rec, results[i], snaps)[0]
            elif cat.startswith("memory"): t = "mem_other_backend"
            elif cat.startswith("multi_turn"): t = ft.classify_multi_turn(rec, results[i])[0]
            else:
                t, ev = ft.classify_single(rec)
                if t == "other": t = fb.refine_other(rec, ev)
        except Exception:
            t = "other"
        out[i] = t
    return out


def per_case(run_dir):
    return {r["id"]: r for r in ft.jl(K / run_dir / "per_case.jsonl")}


def main():
    tax = {c["id"]: c["failure_type"] for c in json.load(open(TAX))["cases"]}
    out = {"types": {t: {"group": g, "label": lab} for t, (g, lab, *_ ) in ft.TYPES.items()}, "sets": {}}
    out["types"]["not_generated"] = {"group": "other", "label": "Not generated (run timed out)"}
    out["types"]["mem_other_backend"] = {"group": "memory", "label": "Memory (summary backend), wrong answer"}
    for s, runs in RUNS.items():
        if s == "transfer":
            base = {i: r for i, r in per_case(TRANSFER_BASE).items() if r["category"] != "memory_vector"}
            base_right = {i for i, r in base.items() if r["correct"]}
        else:
            first = per_case(runs[0][2])
            base = first
            base_right = {i for i, r in first.items() if r["base_label"] == "right"}
        base_wrong = {i for i in base if i not in base_right}
        # base-wrong per type (transfer: classify the base's own answers)
        if s == "transfer":
            btype = classify_wrong(TRANSFER_BASE, {i: base[i]["category"] for i in base_wrong})
        else:
            btype = {i: tax[i] for i in base_wrong}
        S = {"n_items": len(base), "n_base_wrong": len(base_wrong), "n_base_right": len(base_right),
             "base_wrong_by_type": dict(collections.Counter(btype.values())),
             "base_right_by_skill": dict(collections.Counter(skill(base[i]["category"]) for i in base_right)),
             "base_wrong_by_skill": dict(collections.Counter(skill(base[i]["category"]) for i in base_wrong)),
             "runs": []}
        for key, label, rd in runs:
            pc = per_case(rd)
            ok = {i: bool(pc[i]["correct"]) and pc[i].get("generated", True) for i in base if i in pc}
            fixed = collections.Counter(btype[i] for i in base_wrong if ok.get(i))
            fixed_skill = collections.Counter(skill(base[i]["category"]) for i in base_wrong if ok.get(i))
            broken = {i: base[i]["category"] for i in base_right if not ok.get(i)}
            btypes = classify_wrong(rd, broken)
            S["runs"].append({
                "key": key, "label": label, "run": rd,
                "fixed": sum(fixed.values()), "broken": len(broken),
                "fixed_by_type": dict(fixed), "fixed_by_skill": dict(fixed_skill),
                "broken_by_skill": dict(collections.Counter(skill(c) for c in broken.values())),
                "broken_by_type": dict(collections.Counter(btypes.values())),
                "broken_by_skill_type": dict(collections.Counter(f"{skill(broken[i])}|{t}" for i, t in btypes.items())),
            })
        out["sets"][s] = S
        print(s, S["n_base_wrong"], S["n_base_right"],
              [(r["key"], r["fixed"], r["broken"]) for r in S["runs"]])
    json.dump(out, open(OUT, "w"), indent=1)
    print("wrote", OUT.relative_to(ROOT))
    if PAGE.exists():   # refresh the data the page carries inline
        s = PAGE.read_text()
        s = re.sub(r'(<script id="data" type="application/json">).*?(</script>)',
                   lambda m: m.group(1) + json.dumps(out, separators=(",", ":")) + m.group(2), s, flags=re.S)
        PAGE.write_text(s)
        print("updated", PAGE.relative_to(ROOT))


if __name__ == "__main__":
    main()
