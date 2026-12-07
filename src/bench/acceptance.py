"""Base-model acceptance: audit a labelling run from the RAW BFCL files and build / check the 70/30 test set.

Stdlib only (no bfcl_eval import), so it runs with any Python 3.

Contract (docs/notes/agent_task_template.md has the reusable version):
  * model      : the model in <run>/run_config.json (unsloth/gemma-4-E2B-it-qat-GGUF, UD-Q4_K_XL, greedy, thinking off)
  * candidates : every id in data/kaggle_test_candidates/out (1,868 single-turn + 100 multi_turn_base + 155 memory_kv
                 = 2,123). The 37 memory prerequisite sessions are replayed but are NOT questions and are not counted.
  * verdict    : official bfcl-eval checker. An id is WRONG iff it appears in its category's *_score.json failure list.
                 Unparseable model output (decoder_failed etc.) is a model mistake -> wrong.
  * inference failure : result contains "Error during inference" (server/harness failed, not the model).
                 Missing = candidate id with no result line or no score file. Both must be 0 for "run complete".
  * accuracy   : right / 2,123 (all candidates; nothing is dropped from the denominator).
  * test set   : TOTAL items, round(WRONG_FRAC * TOTAL) base-wrong, rest base-right, labels from THIS run only.
"""
import hashlib, json, pathlib, random
from collections import Counter

ORDER = ["simple_python", "multiple", "parallel", "parallel_multiple", "irrelevance",
         "live_simple", "live_multiple", "live_parallel", "live_parallel_multiple", "live_irrelevance", "live_relevance",
         "multi_turn_base", "memory_kv"]
BFCL_NAME = "cs682-e2b-q4-prompt"
INFER_ERR = "Error during inference"


def jl(p):
    return [json.loads(l) for l in open(p) if l.strip()]


def sha256(p):
    return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()


def bfcl_to_set_id(i):
    """labels/BFCL use memory_kv_<x>; the dataset manifest and the eval id files use memory_<x>."""
    return i.replace("memory_kv_", "memory_", 1) if i.startswith("memory_kv_") else i


def candidates(data):
    """{category: [bfcl ids]} for the full candidate pool (the denominator)."""
    data = pathlib.Path(data)
    cand = json.load(open(data / "test_candidates_single_turn.json"))
    fixed = json.load(open(data / "manifest.json"))["fixed_test_ids"]
    out = {c: [e["id"] for e in cand[c]] for c in ORDER if c in cand}
    out["multi_turn_base"] = list(fixed["multi_turn_base"])
    out["memory_kv"] = [i.replace("memory_", "memory_kv_", 1) for i in fixed["memory_kv"]]
    return out


def _find(root, pattern):
    hits = sorted(pathlib.Path(root).glob(pattern))
    return hits[0] if hits else None


def audit_run(run, data):
    """Recompute everything from <run>/raw/result + <run>/raw/score. Returns a dict with per-item verdicts."""
    run = pathlib.Path(run); raw = run / "raw"
    cand = candidates(data); per_cat, items, problems = {}, [], []
    for c in ORDER:
        ids = cand[c]
        rf = _find(raw / "result", f"{BFCL_NAME}/**/BFCL_v4_{c}_result.json")
        sf = _find(raw / "score", f"{BFCL_NAME}/**/BFCL_v4_{c}_score.json")
        res = jl(rf) if rf else []
        rid = [r["id"] for r in res]
        fails, header = set(), {}
        if sf:
            sc = jl(sf); header = sc[0]; fails = {s["id"] for s in sc[1:]}
        dup = [i for i, n in Counter(rid).items() if n > 1]
        missing = sorted(set(ids) - set(rid)) if sf else sorted(ids)
        infer = sorted({r["id"] for r in res if INFER_ERR in json.dumps(r.get("result"), ensure_ascii=False)} & set(ids))
        extra_fail = sorted(fails - set(ids))
        if dup: problems.append(f"{c}: duplicate result ids {dup[:5]}")
        if len(set(ids)) != len(ids): problems.append(f"{c}: duplicate candidate ids")
        if extra_fail: problems.append(f"{c}: score lists ids outside the candidate pool {extra_fail[:5]}")
        if header and header.get("total_count") != len(ids): problems.append(f"{c}: score header total_count {header.get('total_count')} != {len(ids)}")
        done = set(ids) - set(missing)
        wrong = sorted(fails & done); right = sorted(done - fails)
        for i in ids:
            if i in done: items.append({"id": i, "category": c, "correct": i not in fails, "inference_error": i in infer})
        per_cat[c] = {"n": len(ids), "done": len(done), "right": len(right), "wrong": len(wrong), "missing": len(missing),
                      "inference_errors": len(infer), "checker_accuracy": header.get("accuracy"),
                      "result_file": str(rf.relative_to(run.parent.parent)) if rf else None,
                      "score_file": str(sf.relative_to(run.parent.parent)) if sf else None}
    prereq_f = _find(raw / "result", f"{BFCL_NAME}/**/BFCL_v4_memory_kv_prereq_result.json")
    prereq = jl(prereq_f) if prereq_f else []
    prereq_err = sum(INFER_ERR in json.dumps(r.get("result"), ensure_ascii=False) for r in prereq)
    n = sum(v["n"] for v in per_cat.values()); right = sum(v["right"] for v in per_cat.values())
    wrong = sum(v["wrong"] for v in per_cat.values())
    tot = {"candidates": n, "done": sum(v["done"] for v in per_cat.values()), "right": right, "wrong": wrong,
           "missing": sum(v["missing"] for v in per_cat.values()),
           "inference_errors": sum(v["inference_errors"] for v in per_cat.values()),
           "accuracy": right / n if n else None,
           "prereq_sessions": len(prereq), "prereq_inference_errors": prereq_err}
    # cross-check against the run's own labels.jsonl (written by build_test_set collect_labels)
    lab_path = run / "labels.jsonl"
    if lab_path.exists():
        lab = {r["id"]: r["correct"] for r in jl(lab_path)}
        mism = [it["id"] for it in items if lab.get(it["id"]) != it["correct"]]
        tot["labels_jsonl_rows"] = len(lab); tot["labels_jsonl_mismatches"] = len(mism)
        if mism: problems.append(f"labels.jsonl disagrees with raw score files on {len(mism)} ids, e.g. {mism[:5]}")
    tot["run_complete"] = tot["done"] == n and tot["missing"] == 0 and tot["inference_errors"] == 0 and prereq_err == 0 and not problems
    return {"run": str(run), "run_config": json.load(open(run / "run_config.json")), "per_category": per_cat,
            "total": tot, "items": items, "problems": problems,
            "prereq_result_file": str(prereq_f.relative_to(run.parent.parent)) if prereq_f else None}


def _largest_remainder(need, pools):
    """Split `need` across categories proportionally to pool sizes; ties -> ORDER position. Never exceeds a pool."""
    total = sum(pools.values())
    if need > total: raise ValueError(f"need {need} items but only {total} available")
    if need <= 0 or total == 0: return {c: 0 for c in pools}
    exact = {c: need * n / total for c, n in pools.items()}
    alloc = {c: int(x) for c, x in exact.items()}
    rest = need - sum(alloc.values())
    for c in sorted(pools, key=lambda c: (-(exact[c] - alloc[c]), ORDER.index(c)))[:rest]: alloc[c] += 1
    return alloc


def select_ratio(items, total, wrong_frac, keep_whole=("multi_turn_base", "memory_kv"), seed=0):
    """Deterministic 70/30-style pick.
    1. categories in keep_whole are taken completely (with THIS run's labels);
    2. the remaining wrong / right quota is split across the other categories proportionally to how many
       wrong / right items each has (largest remainder);
    3. inside a category, ids are sorted then shuffled with random.Random(f"{seed}:{category}:{label}")."""
    n_wrong = round(wrong_frac * total); n_right = total - n_wrong
    by = {c: {"wrong": sorted(i["id"] for i in items if i["category"] == c and not i["correct"]),
              "right": sorted(i["id"] for i in items if i["category"] == c and i["correct"])} for c in ORDER}
    kept = [c for c in ORDER if c in keep_whole]
    kw = sum(len(by[c]["wrong"]) for c in kept); kr = sum(len(by[c]["right"]) for c in kept)
    if kw > n_wrong or kr > n_right: raise ValueError("keep_whole categories alone exceed the wrong/right quota")
    rest = [c for c in ORDER if c not in keep_whole]
    aw = _largest_remainder(n_wrong - kw, {c: len(by[c]["wrong"]) for c in rest})
    ar = _largest_remainder(n_right - kr, {c: len(by[c]["right"]) for c in rest})
    sel, comp = {}, {}
    for c in ORDER:
        take = {"wrong": len(by[c]["wrong"]), "right": len(by[c]["right"])} if c in keep_whole else {"wrong": aw[c], "right": ar[c]}
        sel[c] = []
        for lab in ("wrong", "right"):
            ids = list(by[c][lab]); random.Random(f"{seed}:{c}:{lab}").shuffle(ids)
            sel[c] += [{"id": bfcl_to_set_id(i), "bfcl_id": i, "label": lab} for i in sorted(ids[:take[lab]])]
        comp[c] = {"pool": len(by[c]["wrong"]) + len(by[c]["right"]), "pool_wrong": len(by[c]["wrong"]),
                   "pool_right": len(by[c]["right"]), "test_wrong": take["wrong"], "test_right": take["right"],
                   "rule": "all items kept" if c in keep_whole else "proportional share of the remaining quota"}
    return sel, comp, n_wrong, n_right


def seed_side_ids(data):
    """Ids that must never be in the test set: training-seed pool + multi_turn_base ids excluded from seeding."""
    data = pathlib.Path(data); out = set()
    pool = json.load(open(data / "train_seed_pool.json"))
    for c, v in pool.items():
        if isinstance(v, list): out.update(e["id"] for e in v)
    out.update(json.load(open(data / "excluded_from_seeding.json")).get("multi_turn_base_not_selected", []))
    return out


def validate_set(doc, audit, data):
    """List of (check, ok, detail) for an id file produced by select_ratio."""
    flat = [e for c in ORDER for e in doc["ids"].get(c, [])]
    verdict = {it["id"]: it for it in audit["items"]}
    n = len(flat); w = sum(e["label"] == "wrong" for e in flat); r = n - w
    exp_w = round(doc["wrong_frac"] * doc["target_total"])
    ids = [e["bfcl_id"] for e in flat]
    not_in_pool = [i for i in ids if i not in verdict]
    label_mismatch = [e["bfcl_id"] for e in flat if e["bfcl_id"] in verdict and (e["label"] == "right") != verdict[e["bfcl_id"]]["correct"]]
    overlap = sorted(set(ids) & seed_side_ids(data))
    prereq = [i for i in ids if "prereq" in i]
    sel2, _, _, _ = select_ratio(audit["items"], doc["target_total"], doc["wrong_frac"], tuple(doc["keep_whole"]), doc["seed"])
    same = sel2 == doc["ids"]
    return [
        ("总数 = 目标规模", n == doc["target_total"], f"{n} / {doc['target_total']}"),
        ("错题数 = round(70% × 总数)", w == exp_w, f"错 {w}，对 {r}（目标 错 {exp_w}，对 {doc['target_total'] - exp_w}）"),
        ("ID 唯一", len(set(ids)) == n, f"{len(set(ids))} 个唯一 ID"),
        ("全部来自本次判分的候选池", not not_in_pool, f"池外 {len(not_in_pool)}"),
        ("对/错标签与原始判分文件一致", not label_mismatch, f"不一致 {len(label_mismatch)}"),
        ("不含 memory prerequisite session", not prereq, f"{len(prereq)}"),
        ("与训练 seed pool 无重叠", not overlap, f"重叠 {len(overlap)}"),
        ("固定种子可复现（重跑抽样得到同一份 ID）", same, f"seed={doc['seed']}"),
    ]
