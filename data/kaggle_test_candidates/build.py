"""Build the public Kaggle dataset `cs682-bfcl-v4-test-candidates` (BFCL V4 split into test side / training-seed side).
    python data/kaggle_test_candidates/build.py      -> data/kaggle_test_candidates/out/*.json + README.md
Deterministic (seed 0). Inputs: data/bfcl_v4/ (copied unchanged from bfcl-eval 2026.3.23), the bf16 single-turn baseline
(results/kaggle-e2b-baseline-v3/cases.jsonl) and the 4-bit official multi-turn/memory baseline (results/kaggle/gemma4-e2b-bfcl-v4-baseline/).
"""
import hashlib, json, pathlib, random
from collections import Counter, defaultdict

ROOT = pathlib.Path(__file__).resolve().parents[2]; D = ROOT / "data/bfcl_v4"
OUT = pathlib.Path(__file__).with_name("out"); OUT.mkdir(exist_ok=True)
SEED = 0
NONLIVE = ["simple_python", "multiple", "parallel", "parallel_multiple", "irrelevance"]
# live items reserved for the TEST side (random, chosen before any label exists); the rest is the training-seed pool
LIVE_TEST_RESERVE = {"live_simple": 100, "live_multiple": 300, "live_parallel": 8, "live_parallel_multiple": 12,
                     "live_irrelevance": 200, "live_relevance": 8}
MT_N, MT_KEEP_ALL_CORRECT = 100, True
BASE4 = ROOT / "results/kaggle/gemma4-e2b-bfcl-v4-baseline/bfcl"

def jl(p): return [json.loads(l) for l in open(p) if l.strip()]
src_sha = {}
def load(rel):
    p = D / rel; src_sha[f"bfcl_v4/{rel}"] = hashlib.sha256(p.read_bytes()).hexdigest(); return jl(p)
def answers(cat):
    p = D / f"possible_answer/BFCL_v4_{cat}.json"
    return {a["id"]: a["ground_truth"] for a in load(f"possible_answer/BFCL_v4_{cat}.json")} if p.exists() else {}

def failure_type(reason):
    if not reason: return None
    if "not a valid call list" in reason or "not a parseable" in reason: return "format"
    if "although no function applies" in reason: return "call_when_none_applies"
    if reason.startswith("made "): return "wrong_call_count"
    if reason.startswith("wrong function"): return "wrong_function"
    return "wrong_or_missing_parameter"

# ---------- single-turn test candidates: all non-live + reserved live ----------
bf16 = {c["id"]: c for c in jl(ROOT / "results/kaggle-e2b-baseline-v3/cases.jsonl")}
cand, seed_pool, st_stats = {}, {}, {}
for cat in NONLIVE:
    qs, ans = load(f"BFCL_v4_{cat}.json"), answers(cat)
    recs = []
    for q in qs:
        b = bf16[q["id"]]
        recs.append({**q, "ground_truth": ans.get(q["id"], []), "label_bf16_inhouse": "right" if b["correct"] else "wrong",
                     "failure_type_bf16": failure_type(b["reason"]) if not b["correct"] else None})
    cand[cat] = recs
    w = [r for r in recs if r["label_bf16_inhouse"] == "wrong"]
    st_stats[cat] = {"items": len(recs), "bf16_wrong": len(w),
                     "bf16_wrong_excluding_format": sum(r["failure_type_bf16"] != "format" for r in w),
                     "bf16_failure_types": dict(Counter(r["failure_type_bf16"] for r in w))}
rng = random.Random(SEED)
for cat, k in LIVE_TEST_RESERVE.items():
    qs, ans = load(f"BFCL_v4_{cat}.json"), answers(cat)
    recs = [{**q, "ground_truth": ans.get(q["id"], [])} for q in qs]
    idx = list(range(len(recs))); rng.shuffle(idx); test_idx = set(idx[:k])
    cand[cat] = [r for i, r in enumerate(recs) if i in test_idx]
    seed_pool[cat] = [r for i, r in enumerate(recs) if i not in test_idx]
    st_stats[cat] = {"items_total": len(recs), "test_candidates": k, "seed_pool": len(recs) - k,
                     "note": "no base label yet; label with the 4-bit base run"}

# ---------- fixed test: multi_turn_base 100 + memory_kv 155 (4-bit official labels) ----------
mt_q, mt_a = load("BFCL_v4_multi_turn_base.json"), answers("multi_turn_base")
mt_wrong = {json.loads(l)["id"] for l in list(open(BASE4 / "multi_turn_base/score/cs682-gemma4-e2b/multi_turn/BFCL_v4_multi_turn_base_score.json"))[1:]}
right = [q for q in mt_q if q["id"] not in mt_wrong]
wrong_by = defaultdict(list)
for q in mt_q:
    if q["id"] in mt_wrong: wrong_by["+".join(q["involved_classes"])].append(q)
need = MT_N - len(right); tot = sum(len(v) for v in wrong_by.values())
alloc = {k: len(v) * need // tot for k, v in wrong_by.items()}
for k in sorted(wrong_by, key=lambda k: -(len(wrong_by[k]) * need / tot - alloc[k]))[: need - sum(alloc.values())]: alloc[k] += 1
rng = random.Random(SEED); picked_wrong = []
for k in sorted(wrong_by):
    v = sorted(wrong_by[k], key=lambda q: q["id"]); rng.shuffle(v); picked_wrong += v[: alloc[k]]
mt_sel = sorted(right + picked_wrong, key=lambda q: int(q["id"].rsplit("_", 1)[1]))
mt_sel_ids = {q["id"] for q in mt_sel}
mt_recs = [{**q, "ground_truth": mt_a[q["id"]], "label_4bit_official": "wrong" if q["id"] in mt_wrong else "right"} for q in mt_sel]

mem_q, mem_a = load("BFCL_v4_memory.json"), answers("memory")
mem_wrong = {json.loads(l)["id"].replace("memory_kv_", "memory_") for l in list(open(BASE4 / "memory_kv/score/cs682-gemma4-e2b/agentic/memory/kv/BFCL_v4_memory_kv_score.json"))[1:]}
mem_recs = [{**q, "ground_truth": mem_a[q["id"]], "label_4bit_official": "wrong" if q["id"] in mem_wrong else "right"} for q in mem_q]
prereq = {p.stem: load(f"memory_prereq_conversation/{p.name}") for p in sorted((D / "memory_prereq_conversation").glob("*.json"))}
func_doc = {p.stem: load(f"multi_turn_func_doc/{p.name}") for p in sorted((D / "multi_turn_func_doc").glob("*.json")) if p.stem != "web_search"}

# ---------- write ----------
def dump(name, obj): (OUT / name).write_text(json.dumps(obj, ensure_ascii=False)); return name
files = {
  dump("test_fixed_multi_turn_memory.json", {"status": "FIXED", "multi_turn_base": mt_recs, "memory_kv": mem_recs,
       "memory_prereq_conversations": prereq, "multi_turn_func_doc": func_doc}): "fixed",
  dump("test_candidates_single_turn.json", {"status": "CANDIDATES (final selection after 4-bit base labels)", **cand}): "candidates",
  dump("train_seed_pool.json", {"status": "TRAINING-SEED POOL (structure cards only; never train on the text)", **seed_pool}): "seeds",
  dump("excluded_from_seeding.json", {
       "multi_turn_base_not_selected": sorted({q["id"] for q in mt_q} - mt_sel_ids, key=lambda s: int(s.rsplit("_", 1)[1])),
       "rule": "Remaining multi_turn_base items and all multi_turn_miss_func / miss_param / long_context items share tasks and the same 8 "
               "API classes with the test items, so they are NOT seeds. Multi-turn and memory training data use only failure types."}): "excluded",
}
fixed_ids = {"multi_turn_base": [r["id"] for r in mt_recs], "memory_kv": [r["id"] for r in mem_recs]}
manifest = {
  "name": "cs682-bfcl-v4-test-candidates", "version": 1, "seed": SEED, "source": "bfcl-eval 2026.3.23 (gorilla-llm BFCL V4, Apache 2.0)",
  "fixed_test_ids": fixed_ids,
  "fixed_test_labels": {"multi_turn_base": dict(Counter(r["label_4bit_official"] for r in mt_recs)),
                        "memory_kv": dict(Counter(r["label_4bit_official"] for r in mem_recs))},
  "single_turn_candidates": {c: len(v) for c, v in cand.items()},
  "single_turn_stats": st_stats,
  "train_seed_pool": {c: len(v) for c, v in seed_pool.items()},
  "files": files, "source_sha256": src_sha,
}
(OUT / "manifest.json").write_text(json.dumps(manifest, indent=1, ensure_ascii=False))
print(json.dumps({k: manifest[k] for k in ["fixed_test_labels", "single_turn_candidates", "train_seed_pool"]}, indent=1))
for c, s in st_stats.items(): print(c, s)
for f in sorted(OUT.iterdir()): print(f.name, f"{f.stat().st_size/1e6:.2f} MB")

# ---------- Kaggle metadata (README.md is both the repo doc and the Kaggle description) ----------
readme = pathlib.Path(__file__).with_name("README.md").read_text()
(OUT / "README.md").write_text(readme)
(OUT / "dataset-metadata.json").write_text(json.dumps({
    "title": "CS682 BFCL V4 test candidates and seed pool", "id": "langzhelu/cs682-bfcl-v4-test-candidates",
    "subtitle": "BFCL V4: fixed multi-turn+memory test, single-turn candidates, training seeds",
    "description": readme, "licenses": [{"name": "Apache 2.0"}], "keywords": ["nlp"]}, indent=1))
