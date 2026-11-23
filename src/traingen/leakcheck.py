"""No-overlap + relevance checks of training tasks against ALL of BFCL V4 (every category, test and non-test alike).

Overlap (a task is DROPPED if any rule fires):
  name     a function name equals a BFCL function name (case-insensitive, '.' == '_')
  params   its parameter-name set (>= 2 params) equals the set of some BFCL function
  ngram    its user text shares an 8-word n-gram with any BFCL question / memory conversation
  tfidf    cosine(word 1-2gram TF-IDF) to the nearest BFCL question >= 0.6
  answer   (memory) a fact answer equals a BFCL memory answer string (len >= 4)
Relevance (reported, not a filter): per category, the task shape (functions offered, gold calls, params, words) vs the test
set's shape, and the share of tasks whose structural nearest neighbour among the 1,003 test items has the same task type.
"""
import functools, json, math, re

from .common import ROOT, ngrams, words

TFIDF_MAX = 0.6
SINGLE = ["simple_python", "multiple", "parallel", "parallel_multiple", "irrelevance", "live_simple", "live_multiple",
          "live_parallel", "live_parallel_multiple", "live_irrelevance", "live_relevance"]
TYPE_OF = {**{c: "A" for c in ["simple_python", "multiple", "parallel", "parallel_multiple", "live_simple", "live_multiple",
                               "live_parallel", "live_parallel_multiple"]},
           **{c: "B" for c in ["irrelevance", "live_irrelevance", "live_relevance"]},
           "multi_turn_base": "C", "memory_kv": "D"}


def _norm(n): return n.lower().replace(".", "_")


def _user_text(entry):
    return " ".join(m.get("content", "") for t in entry.get("question", []) for m in (t if isinstance(t, list) else [t])
                    if isinstance(m, dict) and m.get("role") == "user")


@functools.lru_cache(maxsize=1)
def bfcl_index():
    from bfcl_eval.utils import load_dataset_entry, load_ground_truth_entry
    names, psets, grams, texts = set(), set(), set(), []
    for cat in SINGLE + ["multi_turn_base", "memory_kv"]:
        for e in load_dataset_entry(cat, include_prereq=True, include_language_specific_hint=False):
            for f in e.get("function", []):
                names.add(_norm(f["name"]))
                p = frozenset(f.get("parameters", {}).get("properties", {}).keys())
                if len(p) >= 2: psets.add(p)
            t = _user_text(e)
            if t: grams |= ngrams(t); texts.append(t)
    # multi-turn tool docs of every BFCL env class (incl. ones not in multi_turn_base)
    for fdoc in (ROOT / "data/bfcl_v4/multi_turn_func_doc").glob("*.json"):
        for line in open(fdoc):
            if line.strip():
                f = json.loads(line); names.add(_norm(f["name"]))
    answers = set()
    for g in load_ground_truth_entry("memory_kv"):
        for a in g.get("ground_truth", []):
            if isinstance(a, str) and len(a) >= 4: answers.add(a.lower().strip())
    from sklearn.feature_extraction.text import TfidfVectorizer
    vec = TfidfVectorizer(ngram_range=(1, 2), min_df=1, sublinear_tf=True)
    mat = vec.fit_transform(texts)
    return {"names": names, "psets": psets, "grams": grams, "texts": texts, "vec": vec, "mat": mat, "answers": answers}


def max_tfidf(text):
    ix = bfcl_index()
    v = ix["vec"].transform([text])
    sims = (ix["mat"] @ v.T).toarray().ravel()
    j = int(sims.argmax())
    return float(sims[j]), ix["texts"][j]


def check(functions=(), text="", answers=(), memory_names=frozenset()):
    """Returns (ok, reasons, max_tfidf). `memory_names`: the harness's own memory tool names, which are allowed."""
    ix = bfcl_index(); why = []
    for f in functions:
        if _norm(f["name"]) in ix["names"] and f["name"] not in memory_names: why.append(f"name:{f['name']}")
        p = frozenset(f.get("parameters", {}).get("properties", {}).keys())
        if len(p) >= 2 and p in ix["psets"] and f["name"] not in memory_names: why.append(f"params:{sorted(p)}")
    shared = ngrams(text) & ix["grams"]
    if shared: why.append(f"ngram:{sorted(shared)[0]}")
    sim, nn = max_tfidf(text) if text.strip() else (0.0, "")
    if sim >= TFIDF_MAX: why.append(f"tfidf:{sim:.2f}:{nn[:60]}")
    for a in answers:
        if isinstance(a, str) and a.lower().strip() in ix["answers"]: why.append(f"answer:{a}")
    return (not why), why, sim


# ------------------------------------------------------------------------------------------- relevance
def shape(functions, gold_calls, text, abstain):
    nparams = [len(f.get("parameters", {}).get("properties", {})) for f in functions] or [0]
    return {"n_funcs": len(functions), "n_calls": 0 if abstain else gold_calls, "params_per_func": sum(nparams) / len(nparams),
            "words": len(words(text)), "abstain": int(bool(abstain))}


@functools.lru_cache(maxsize=1)
def test_shapes():
    """Shape of every single-turn item of the frozen 1,003-item test set (multi-turn / memory are compared separately)."""
    from bfcl_eval.utils import load_dataset_entry, load_ground_truth_entry
    ids = json.load(open(ROOT / "data/eval_sets/eval_ids_v4_1003_w70.json"))["ids"]
    out = []
    for cat in SINGLE:
        want = {x["bfcl_id"] for x in ids.get(cat, [])}
        if not want: continue
        gts = {}
        try: gts = {g["id"]: g["ground_truth"] for g in load_ground_truth_entry(cat)}
        except Exception: pass
        for e in load_dataset_entry(cat, include_language_specific_hint=False):
            if e["id"] in want:
                ab = TYPE_OF[cat] == "B" and cat != "live_relevance"
                out.append((cat, shape(e["function"], len(gts.get(e["id"], [])) or 1, _user_text(e), ab)))
    return out


def _vec(s):
    return [math.log1p(s["n_funcs"]), math.log1p(s["n_calls"]), math.log1p(s["params_per_func"]), math.log1p(s["words"]) * .5, s["abstain"] * 2]


def nearest_test(s):
    """(category, type) of the structurally nearest test item."""
    v = _vec(s); best = None
    for cat, ts in test_shapes():
        d = sum((a - b) ** 2 for a, b in zip(v, _vec(ts)))
        if best is None or d < best[0]: best = (d, cat)
    return best[1], TYPE_OF[best[1]]
