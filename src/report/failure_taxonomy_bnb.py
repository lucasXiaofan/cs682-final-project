"""Failure taxonomy of the bnb-4bit base model, thinking ON, greedy (the labels of the current test set), over every
labelled wrong item, with label stability per failure type and short examples.

  uv run python -m src.report.failure_taxonomy_bnb

Same 22 failure types and the same first-match rules as src/report/failure_taxonomy.py (QAT, 2026-11-18); only the
inputs change. Reads (raw bfcl-eval score/result files of each labelling run, plus their per_case.jsonl):
  data/results/kaggle/cs682-eval-base-think/        1,003 items, all 13 categories
  data/results/kaggle/cs682-label-think-candidates/ 1,120 single-turn items
  data/results/kaggle/cs682-label-think-seeds/      1,623 live items (used when present)
Stability (only the 1,003 items that have it): the same item under bnb thinking OFF (cs682-eval-base-nothink). A base-wrong
item that is right with thinking off is a 'boundary' item (its label depends on the decoding mode). Separately, 'pilot_fixed'
counts the items the pilot adapter (cs682-eval-pilot200v2-think) gets right (docs/methodology/01b_test_set_failure_analysis.md).
Writes data/results/analysis/failure_taxonomy_bnb_think.json.
"""
import collections, json, pathlib, re

from src.report import failure_taxonomy as ft

ROOT = pathlib.Path(__file__).resolve().parents[2]
RUNS = ["data/results/kaggle/cs682-eval-base-think", "data/results/kaggle/cs682-label-think-candidates",
        "data/results/kaggle/cs682-label-think-seeds"]
OTHER = {"nothink": "data/results/kaggle/cs682-eval-base-nothink/per_case.jsonl",
         "pilot": "data/results/kaggle/cs682-eval-pilot200v2-think/per_case.jsonl"}
OUT = ROOT / "data/results/analysis/failure_taxonomy_bnb_think.json"


# three types the thinking-on run adds to the QAT taxonomy (the QAT rules sent them to 'other')
ft.TYPES.update({
    "empty_after_thinking": ("format", "Thought, then an empty answer",
        "simple/multiple_function_checker:wrong_count with an empty output",
        "The answer after the thought is empty although a call is needed (not the token cap: 3-1,524 output tokens of 2,048)."),
    "hallucinated_param": ("arguments", "Parameter the schema does not have",
        "*_checker:unexpected_param (also as parallel sub-error)",
        "The call carries a parameter name that is not in the function schema ('_class', 'statement', 'unit')."),
    "extra_calls_single": ("selection", "Extra calls where one call is needed",
        "simple/multiple_function_checker:wrong_count with a non-empty output",
        "Single-call item, the model splits the request into two or more calls."),
})


def refine_other(rec, ev):
    raw = str(rec.get("model_result_raw", rec.get("model_result", ""))).strip()
    if "unexpected_param" in ev["checker_error_type"] or "Unexpected parameter" in ev.get("error", ""): return "hallucinated_param"
    if ev["checker_error_type"].endswith("wrong_count"): return "extra_calls_single" if raw else "empty_after_thinking"
    return "other"


def load_run(run):
    d = ROOT / run
    if not (d / "per_case.jsonl").exists(): return None
    lab = {r["id"]: r for r in ft.jl(d / "per_case.jsonl")}
    scores, results = {}, {}
    for p in (d / "bfcl").rglob("*_score.json"):
        for r in ft.jl(p)[1:]: scores[r["id"]] = r
    for p in (d / "bfcl").rglob("*_result.json"):
        if "prereq" in p.name: continue
        for r in ft.jl(p): results[r["id"]] = r
    mem = next((p.parent for p in (d / "bfcl").rglob("BFCL_v4_memory_kv_result.json")), None)
    return lab, scores, results, mem


def main():
    cases, labelled = [], {}
    for run in RUNS:
        x = load_run(run)
        if x is None: continue
        lab, scores, results, mem = x
        snaps = {}
        if mem:
            ft.MEM = mem   # classify_memory writes the snapshot path relative to ft.MEM
            snaps = {p.name.split("_final")[0]: json.load(open(p)) for p in (mem / "memory_snapshot").glob("*_final.json")}
        for i, r in lab.items():
            if i in labelled: continue
            labelled[i] = (r["category"], r["correct"])
            if r["correct"]: continue
            cat = r["category"]
            rec = scores.get(i)
            if rec is None:   # not generated / no score row
                cases.append({"id": i, "category": cat, "run": run, "failure_type": "other", "evidence": {"note": "no score row"}}); continue
            if cat == "memory_kv" and "details" not in rec["error"]:   # empty final answer (agentic:no_last_message)
                t, ev = "mem_searched_still_wrong" if any(ft.is_call(s) for tt in results[i]["result"] for s in tt) else "other", \
                    {"checker_error_type": rec["error"]["error_type"], "answer": ""}
            elif cat == "memory_kv": t, ev = ft.classify_memory(rec, results[i], snaps)
            elif cat == "multi_turn_base": t, ev = ft.classify_multi_turn(rec, results[i])
            else:
                t, ev = ft.classify_single(rec)
                if t == "other": t = refine_other(rec, ev)
            if cat not in ("memory_kv", "multi_turn_base"):
                q = re.search(r"'content': ['\"](.*?)['\"]\}\]\]", str(rec.get("prompt", "")), re.S)
                ev["query"] = (q.group(1) if q else "")[:240]
                ev["gold"] = str(rec.get("possible_answer", ""))[:240]
            cases.append({"id": i, "category": cat, "run": run, "failure_type": t, "evidence": ev})

    other = {k: {r["id"]: r["correct"] for r in ft.jl(ROOT / p)} for k, p in OTHER.items() if (ROOT / p).exists()}
    by = collections.defaultdict(list)
    for c in cases: by[c["failure_type"]].append(c)
    W = len(cases)
    summary = []
    for t, cs in sorted(by.items(), key=lambda kv: -len(kv[1])):
        both = [c for c in cs if c["id"] in other.get("nothink", {}) and c["id"] in other.get("pilot", {})]
        flip = [c for c in both if other["nothink"][c["id"]]]
        fixed = [c for c in both if other["pilot"][c["id"]]]
        fixed_b = [c for c in flip if other["pilot"][c["id"]]]
        summary.append({"type": t, "group": ft.TYPES[t][0], "label": ft.TYPES[t][1], "n": len(cs), "share": round(len(cs) / W, 4),
                        "by_category": dict(collections.Counter(c["category"] for c in cs).most_common()),
                        "stability_n": len(both), "boundary_n": len(flip),
                        "boundary_share": round(len(flip) / len(both), 3) if both else None,
                        "pilot_fixed": len(fixed), "pilot_fixed_boundary": len(fixed_b),
                        "examples": [c["id"] for c in cs[:5]]})
    cats = collections.Counter(c for c, _ in labelled.values())
    wrong = collections.Counter(c for c, ok in labelled.values() if not ok)
    out = {"model": "unsloth/gemma-4-E2B-it-unsloth-bnb-4bit, BFCL prompt mode, greedy, thinking ON",
           "runs": [r for r in RUNS if (ROOT / r / "per_case.jsonl").exists()], "labelled": len(labelled), "wrong": W,
           "per_category": {c: {"labelled": cats[c], "wrong": wrong[c]} for c in cats},
           "boundary_rule": "base-think wrong AND right under bnb thinking-off (1,003-item subset only)",
           "rules": {t: ft.TYPES[t][3] for t in by}, "summary": summary, "cases": cases}
    OUT.parent.mkdir(parents=True, exist_ok=True)
    json.dump(out, open(OUT, "w"), indent=1, ensure_ascii=False)
    print(f"labelled {len(labelled)}  wrong {W}")
    print(f"{'type':34s} {'n':>4} {'share':>6} {'bound':>9} {'pfix':>6} {'pfix_b':>6}  top categories")
    for s in summary:
        b = f"{s['boundary_n']}/{s['stability_n']}" if s["stability_n"] else "-"
        print(f"{s['type']:34s} {s['n']:4d} {s['share']:6.1%} {b:>9} {s.get('pilot_fixed', 0):6d} {s.get('pilot_fixed_boundary', 0):6d}  {list(s['by_category'].items())[:3]}")
    print("wrote", OUT.relative_to(ROOT))


if __name__ == "__main__":
    main()
