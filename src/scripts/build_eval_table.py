"""Eval-set table: every labelled BFCL item with the base label, the failure type, the teacher result and its training twins.

  uv run python -m src.scripts.build_eval_table [--tag base-wrong-v0]

Writes (a draft that grows; rows already in it stay valid when more labels / teacher runs / twins are added):
  data/eval/pool_v0.json   every item in full: BFCL entry (question, functions, multi-turn config, memory scenario),
                               ground truth, base answer, labels, failure type + evidence, teacher result + answer, train ids.
                               Memory prerequisite sessions are stored once under "memory_prereqs".
  data/eval/pool_v0.csv    one row per item, keyed by `id` (= BFCL id = the key in the JSON's "items"), 7 columns:
                               id, base_think, base_nothink (right/wrong; blank = no thinking-off label),
                               error_type (wrong items), teacher (not_run | deepseek | kimi | failed | kimi_skipped), train_twin_ids
                               (-> data/train/train_set_v0.json items[train_id]). Wrong items first, by error type, common to rare.

Sources (each column comes from one measured run, nothing is estimated):
  base_think_correct    bnb-4bit base, thinking on, greedy, bfcl-eval 2026.3.23 (data/results/kaggle/cs682-eval-base-think +
                        cs682-label-think-candidates [+ cs682-label-think-seeds when downloaded])
  base_nothink_correct  same model, thinking off (cs682-eval-base-nothink; the 1,003-item subset only)
  stability             base-wrong: 'boundary' if right with thinking off, base-right: 'think_only' if wrong with thinking off;
                        'stable' otherwise; '' where no thinking-off label exists
  failure_*             src/report/failure_taxonomy_bnb.py (data/results/analysis/failure_taxonomy_bnb_think.json), wrong items only
  teacher_*             DeepSeek V4.1 Flash, one run (T 0.6, thinking on) through the same BFCL loop; Kimi K3.1 Pro on the
                        items DeepSeek got wrong (src/scripts/run_teacher_on_wrong.sh). 'not_run' = no teacher run on that item
                        (base-right items: not needed for the fix rate).
  train_ids             training twins written for this item (data/train/twins_v0/tasks.json, field twin_of)
"""
import argparse, collections, csv, json, pathlib

from src.bench.natural import BFCL_N

ROOT = pathlib.Path(__file__).resolve().parents[2]
RUNS = ["data/results/kaggle/cs682-eval-base-think", "data/results/kaggle/cs682-label-think-candidates", "data/results/kaggle/cs682-label-think-seeds"]
NOTHINK = "data/results/kaggle/cs682-eval-base-nothink"
TAXONOMY = "data/results/analysis/failure_taxonomy_bnb_think.json"
TWINS = "data/train/twins_v0/tasks.json"
OUT = ROOT / "data/eval"
GROUP = {**{c: "single_call" for c in ["simple_python", "multiple", "parallel", "parallel_multiple", "live_simple",
                                       "live_multiple", "live_parallel", "live_parallel_multiple", "live_relevance"]},
         "irrelevance": "abstain", "live_irrelevance": "abstain", "multi_turn_base": "multi_turn", "memory_kv": "memory"}
jl = lambda p: [json.loads(l) for l in open(p) if l.strip()]


def results_of(run):
    """{id: model_result} from the raw bfcl-eval result files of one run (prereq sessions separately)."""
    out, pre = {}, {}
    for p in (ROOT / run).rglob("*_result.json"):
        for r in jl(p): (pre if "prereq" in r["id"] else out)[r["id"]] = r.get("result")
    return out, pre


def short(x, n=160):
    s = x if isinstance(x, str) else json.dumps(x, ensure_ascii=False)
    s = " ".join(s.split())
    return s if len(s) <= n else s[:n - 1] + "…"


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--tag", default="base-wrong-v0"); a = ap.parse_args()
    from bfcl_eval.utils import load_dataset_entry, load_ground_truth_entry

    base, base_res, run_of, cat_of = {}, {}, {}, {}
    for run in RUNS:
        if not (ROOT / run / "per_case.jsonl").exists(): continue
        res, _ = results_of(run)
        for r in jl(ROOT / run / "per_case.jsonl"):
            if r["id"] in base or not r.get("generated", True): continue
            base[r["id"]] = r["correct"]; cat_of[r["id"]] = r["category"]; run_of[r["id"]] = run.split("/")[-1]; base_res[r["id"]] = res.get(r["id"])
    nothink = {r["id"]: r["correct"] for r in jl(ROOT / NOTHINK / "per_case.jsonl")} if (ROOT / NOTHINK).exists() else {}
    tax = {c["id"]: c for c in json.load(open(ROOT / TAXONOMY))["cases"]}
    TT = json.load(open(ROOT / TAXONOMY))
    from src.report import failure_taxonomy_bnb  # noqa: F401  (registers the three added types in ft.TYPES)
    from src.report.failure_taxonomy import TYPES

    teacher = {}
    for model in ("deepseek", "kimi"):
      for d in sorted((ROOT / "data/results/teacher").glob(f"{model}-*-wrong-v0")):   # one run per pool slice (base-wrong, seeds-wrong)
        if not (d / "bfcl").exists(): continue
        for cd in (d / "bfcl").iterdir():   # per category, as soon as its score file exists (the run may still be going)
            sf = next(cd.glob("score/**/*_score.json"), None)
            if sf is None: continue
            failed = {r["id"] for r in jl(sf)[1:]}
            res, _ = results_of(cd.relative_to(ROOT))
            for i, out in res.items(): teacher.setdefault(i, {})[model] = (i not in failed, out)
    twins = collections.defaultdict(list)
    if (ROOT / TWINS).exists():
        for t in json.load(open(ROOT / TWINS)):
            for i in t.get("twin_of", []): twins[i].append(t["train_id"])

    entries, gts, prereqs = {}, {}, {}
    for c in GROUP:
        for e in load_dataset_entry(c):
            if "prereq" in e["id"]: prereqs[e["id"]] = e
            else: entries[e["id"]] = e
        try: G = load_ground_truth_entry(c)
        except FileNotFoundError: G = []   # irrelevance / live_irrelevance / live_relevance: no possible-answer file (any call / no call)
        for g in G:
            gid = g["id"] if c != "memory_kv" else g["id"].replace("memory_", "memory_kv_", 1)
            gts[gid] = g

    rows, items, need_pre = [], {}, set()
    for i, ok in sorted(base.items(), key=lambda kv: (list(GROUP).index(cat_of[kv[0]]), kv[0])):
        e = entries[i]; c = cat_of[i]
        nt = nothink.get(i)
        stab = "" if nt is None else ("boundary" if (not ok and nt) else "think_only" if (ok and not nt) else "stable")
        f = tax.get(i)
        ft_ = f["failure_type"] if f else ""
        t = teacher.get(i, {})
        ds = t.get("deepseek"); km = t.get("kimi")
        t_ds = "" if ok else ("not_run" if ds is None else "right" if ds[0] else "wrong")
        t_km = "" if ok else ("" if t_ds == "right" else "not_run" if km is None else "right" if km[0] else "wrong")
        if ok: t_ok, t_by = "not_run", ""
        elif t_ds == "not_run": t_ok, t_by = "not_run", ""
        elif t_ds == "right": t_ok, t_by = "yes", "deepseek"
        elif t_km == "right": t_ok, t_by = "yes", "kimi"
        elif t_km == "wrong": t_ok, t_by = "no", ""
        else: t_ok, t_by = "deepseek_only_wrong", ""
        q = e.get("question")
        first_user = next((m["content"] for turn in (q or []) for m in (turn if isinstance(turn, list) else [turn])
                           if isinstance(m, dict) and m.get("role") == "user"), "")
        ev = (f or {}).get("evidence", {})
        if ok or ds is None: teacher_col = "not_run"
        elif ds[0]: teacher_col = "deepseek"
        elif km is None: teacher_col = "kimi_skipped"   # DeepSeek wrong, Kimi never ran on it (stopped 2026-11-28 for cost: memory prereq replays)
        else: teacher_col = "kimi" if km[0] else "failed"
        rows.append({"id": i,
                     "base_think": "right" if ok else "wrong",
                     "base_nothink": "" if nt is None else "right" if nt else "wrong",
                     "error_type": ft_, "teacher": teacher_col, "train_twin_ids": ";".join(twins.get(i, []))})
        if c == "memory_kv": need_pre.update(json.loads(e["depends_on"]) if isinstance(e.get("depends_on"), str) else e.get("depends_on", []))
        items[i] = {"id": i, "category": c, "group": GROUP[c], "entry": e, "ground_truth": gts.get(i),
                    "labels": {"base_think_correct": ok, "base_nothink_correct": nt, "stability": stab, "label_run": run_of[i]},
                    "base_answer": base_res.get(i),
                    "failure": {"type": ft_, "group": TYPES[ft_][0], "label": TYPES[ft_][1], "evidence": ev} if f else None,
                    "teacher": {"deepseek": None if ds is None else {"correct": ds[0], "answer": ds[1]},
                                "kimi": None if km is None else {"correct": km[0], "answer": km[1]},
                                "result": teacher_col},
                    "train_ids": twins.get(i, [])}
    while True:   # prereq sessions can depend on earlier prereqs
        more = {d for p in need_pre if p in prereqs for d in (json.loads(prereqs[p]["depends_on"]) if isinstance(prereqs[p].get("depends_on"), str) else prereqs[p].get("depends_on", []))} - need_pre
        if not more: break
        need_pre |= more

    OUT.mkdir(parents=True, exist_ok=True)
    meta = {"name": "pool_v0", "status": "draft: the labelled pool; the frozen dev/test split is drawn from it (docs/methodology/01_test_set.md)",
            "base_model": "unsloth/gemma-4-E2B-it-unsloth-bnb-4bit, BFCL V4 prompt mode, thinking on, greedy, bfcl-eval 2026.3.23",
            "teacher": "deepseek/deepseek-v4.1-flash-1017 (T 0.6, thinking on), then moonshotai/kimi-k3.1-pro on DeepSeek's misses; same BFCL loop",
            "failure_taxonomy": "src/report/failure_taxonomy_bnb.py, docs/methodology/01b_test_set_failure_analysis.md",
            "label_runs": sorted(set(run_of.values())), "bfcl_category_size": BFCL_N, "columns": __doc__.split("Sources")[1]}
    json.dump({"meta": meta, "items": items, "memory_prereqs": {p: prereqs[p] for p in sorted(need_pre) if p in prereqs}},
              open(OUT / "pool_v0.json", "w"), ensure_ascii=False)
    # wrong items first, grouped by error type from common to rare (as in 01b), then the right items; ids in natural order
    freq = collections.Counter(r["error_type"] for r in rows if r["base_think"] == "wrong")
    nat = lambda i: [int(x) if x.isdigit() else x for x in __import__("re").split(r"(\d+)", i)]
    rows.sort(key=lambda r: (r["base_think"] == "right", -freq.get(r["error_type"], 0), r["error_type"], nat(r["id"])))
    with open(OUT / "pool_v0.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    n_w = sum(1 for r in rows if r["base_think"] == "wrong")
    print(f"{len(rows)} items ({n_w} base-wrong), teacher on wrong: {dict(collections.Counter(r['teacher'] for r in rows if r['base_think'] == 'wrong'))}, "
          f"with twins: {sum(1 for r in rows if r['train_twin_ids'])} -> {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
