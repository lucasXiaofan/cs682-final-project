"""One experiment = one folder:
  data/results/<timestamp>_<model>_<tag>/
    summary.json   headline metrics first: accuracy, time, per-category, failure types, config
    cases.jsonl    one line per case: id, category, question, expected, model_output, correct, reason, latency_s
    report.md      human-readable (failures first)
    raw/           (only for official BFCL runs) BFCL's own result/score files + logs + timing.csv
"""
import collections, csv, datetime, json, pathlib
from src.report import human_readable as hr

ROOT = pathlib.Path(__file__).resolve().parents[1]

def new_dir(model: str, tag: str = "") -> pathlib.Path:
    d = ROOT / "data" / "results" / (f"{datetime.datetime.now():%Y%m%d-%H%M}_{model}" + (f"_{tag}" if tag else ""))
    d.mkdir(parents=True, exist_ok=True); return d

def read_timing(path) -> dict:
    """raw/timing.csv (step,category,cases,seconds,...) -> {"inference": {cat: s}, "scoring": {cat: s}}"""
    t = {"inference": {}, "scoring": {}}
    if pathlib.Path(path).exists():
        for r in csv.DictReader(open(path)): t[r["step"]][r["category"]] = float(r["seconds"])
    return t

def summarize(results, timing=None, meta=None, name=""):
    n = len(results); k = sum(r.correct for r in results)
    by = collections.defaultdict(list)
    for r in results: by[r.category].append(r)
    timing = timing or {"inference": {}, "scoring": {}}
    inf = sum(timing["inference"].values()) or sum(r.latency_s for r in results)
    why = collections.Counter((r.reason.split(":")[0].split("'")[0].strip() or "unknown")[:80] for r in results if not r.correct)
    return {
        "experiment": name, "model": results[0].model if results else "",
        "accuracy": round(k / max(n, 1), 4), "correct": k, "total": n,
        "time": {"inference_seconds": round(inf, 1), "sec_per_case": round(inf / max(n, 1), 2),
                 "scoring_seconds": round(sum(timing["scoring"].values()), 1),
                 "inference_seconds_by_category": timing["inference"],
                 "avg_model_latency_s": round(sum(r.latency_s for r in results) / max(n, 1), 2)},
        "per_category": {c: {"n": len(v), "correct": sum(x.correct for x in v), "accuracy": round(sum(x.correct for x in v) / len(v), 4),
                             "avg_latency_s": round(sum(x.latency_s for x in v) / len(v), 2)} for c, v in sorted(by.items())},
        "failure_types": dict(why.most_common(10)),
        "config": meta or {}}

def write(exp_dir, results, timing=None, meta=None):
    exp_dir = pathlib.Path(exp_dir); exp_dir.mkdir(parents=True, exist_ok=True)
    s = summarize(results, timing, meta, exp_dir.name)
    json.dump(s, open(exp_dir / "summary.json", "w"), indent=2)
    with open(exp_dir / "cases.jsonl", "w") as f:
        for r in results:
            f.write(json.dumps({"id": r.id, "category": r.category, "question": r.question, "expected": r.expected,
                                "model_output": r.output, "correct": r.correct, "reason": r.reason, "latency_s": round(r.latency_s, 2)}) + "\n")
    (exp_dir / "report.md").write_text(hr.to_markdown(results, exp_dir.name))
    print(f"\n{exp_dir.name}: {s['correct']}/{s['total']} = {100*s['accuracy']:.1f}%  | inference {s['time']['inference_seconds']}s ({s['time']['sec_per_case']}s/case)")
    for c, v in s["per_category"].items(): print(f"  {c:20} {v['correct']}/{v['n']} = {100*v['accuracy']:.1f}%")
    print(f"  -> {exp_dir}/summary.json"); return s
