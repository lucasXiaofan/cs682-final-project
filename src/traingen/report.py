"""report.json for a built set: composition vs plan, overlap (must be zero), relevance (shape vs test), Gemma token stats, cost."""
import collections, json, statistics as st

from .common import OUT, ROOT, read_jsonl, words
from . import leakcheck


def _pct(xs, q):
    xs = sorted(xs); return xs[min(len(xs) - 1, int(q * len(xs)))] if xs else 0


def _user_text(conv):
    """User-authored text only (no system prompt, no tool-result messages)."""
    return " ".join(m["content"] for m in conv if m["role"] == "user" and not m["content"].startswith("[{'role': 'tool'"))


def report(n, d=None):
    from tokenizers import Tokenizer
    from .__main__ import plan
    d = d or OUT / (f"pilot_{n}" if n < 1000 else f"full_{n}")
    acc = read_jsonl(d / "accepted.jsonl"); P = plan(n)
    tok = Tokenizer.from_pretrained("unsloth/gemma-4-E2B-it")
    rows = {v: {r["id"]: r for r in read_jsonl(d / f"sft_{v}.jsonl")} for v in ("call", "think")}

    # ---------------- overlap (recomputed from the final rows, not trusted from build time)
    ov = collections.Counter(); sims = []; worst = []
    test_ids = json.load(open(ROOT / "data/eval_sets/eval_ids_v4_1003_w70.json"))["ids"]
    from .gen_memory import memory_docs
    mem_names = {f["name"] for f in memory_docs()}
    for a in acc:
        t = a["task"]; text = _user_text(a["conversation"])
        funcs = t.get("functions") or []
        if a["type"] == "C":
            from .envs import env_class, func_docs
            funcs = [f for c in t["classes"] for f in func_docs(env_class(c))]
        answers = [x for x in (t.get("episode", {}).get("aliases") or []) if x != "I do not know"] if a["type"] == "D" else []
        ok, why, sim = leakcheck.check(funcs, text, answers=answers, memory_names=mem_names)
        for w in why: ov[w.split(":")[0]] += 1
        sims.append(sim); worst.append((sim, a["id"], text[:160], leakcheck.max_tfidf(text)[1][:160] if text.strip() else ""))
    worst.sort(reverse=True)
    bins = collections.Counter(min(9, int(s * 10)) for s in sims)

    # ---------------- relevance: shape of single-turn rows vs the test set
    shape_tbl = {}; nn = collections.Counter()
    test_by_cat = collections.defaultdict(list)
    for cat, s in leakcheck.test_shapes(): test_by_cat[cat].append(s)
    for a in acc:
        if a["type"] not in "AB": continue
        t = a["task"]; ab = a["type"] == "B" and a["category"] != "live_relevance"
        s = leakcheck.shape(t["functions"], len(t.get("gold") or []) or 1, t["query"], ab)
        shape_tbl.setdefault(a["category"], []).append(s)
        ncat, ntype = leakcheck.nearest_test(s)
        nn["type_same" if ntype == a["type"] else "type_diff"] += 1
        nn["cat_same" if ncat == a["category"] else "cat_diff"] += 1
    def med(lst, k): return round(st.median([x[k] for x in lst]), 1) if lst else None
    relevance = {c: {"train_n": len(v), "test_n": len(test_by_cat.get(c, [])),
                     **{f"{k}_train": med(v, k) for k in ("n_funcs", "n_calls", "params_per_func", "words")},
                     **{f"{k}_test": med(test_by_cat.get(c, []), k) for k in ("n_funcs", "n_calls", "params_per_func", "words")}}
                 for c, v in sorted(shape_tbl.items())}
    # multi-turn and memory shape
    from bfcl_eval.utils import load_ground_truth_entry
    mt_ids = {x["bfcl_id"] for x in test_ids["multi_turn_base"]}
    gt = [g["ground_truth"] for g in load_ground_truth_entry("multi_turn_base") if g["id"] in mt_ids]
    C = [a for a in acc if a["type"] == "C"]
    def steps_per_turn(conv):
        out, cur = [], 0
        for m in conv[1:]:
            if m["role"] == "assistant": cur += 1
            elif not m["content"].startswith("[{'role': 'tool'") and cur: out.append(cur); cur = 0
        return out + ([cur] if cur else [])
    mt = {"train_tasks": len(C), "test_items": len(gt),
          "turns_train_median": st.median([len(a["task"]["turns"]) for a in C]) if C else None, "turns_test_median": st.median(len(g) for g in gt),
          "gold_calls_per_turn_train_median": st.median([len(t) for a in C for t in a["task"]["gold"]]) if C else None,
          "gold_calls_per_turn_test_median": st.median(len(t) for g in gt for t in g),
          "model_steps_per_turn_train_median": st.median([s for a in C for s in steps_per_turn(a["conversation"])]) if C else None,
          "env_combos": dict(collections.Counter("+".join(a["task"]["classes"]) for a in C))}
    D = [a for a in acc if a["type"] == "D"]
    mem = {"rows": len(D), "by_slot": dict(collections.Counter(a["slot"].split(":")[1] for a in D)),
           "scenarios": dict(collections.Counter(a["task"]["scenario"] for a in D)),
           "personas": len({a["task"]["persona"] for a in D}),
           "read_rows_with_tool_call_before_answer": sum(1 for a in D if a["slot"].startswith("memory_kv:R") and sum(m["role"] == "assistant" for m in a["conversation"]) > 1),
           "read_rows": sum(1 for a in D if a["slot"].startswith("memory_kv:R"))}

    # ---------------- tokens
    toks = {}
    for v in ("call", "think"):
        per = collections.defaultdict(list)
        for r in rows[v].values(): per[r["type"]].append(len(tok.encode(r["text"], add_special_tokens=False).ids) + 1)
        toks[v] = {t: {"rows": len(x), "p50": _pct(x, .5), "p95": _pct(x, .95), "max": max(x), "sum": sum(x)} for t, x in sorted(per.items())}
    thought = [len(words(m.get("reasoning_short") or m.get("reasoning") or "")) for r in rows["think"].values() for m in r["messages"] if m["role"] == "assistant"]

    status = json.load(open(d / "status.json")) if (d / "status.json").exists() else {}
    att = read_jsonl(d / "attempts.jsonl")
    tasks = read_jsonl(d / "tasks.jsonl")
    v2 = not tasks   # v2: tasks are hand-written (data/train/tasks_v2), attempts carry the teacher
    if v2:
        from .run_v2 import SCHEDULE
        tried = collections.defaultdict(list)
        for x in att: tried[x["task_id"]].append(x)
        acc_ids = {a["id"] for a in acc}
        teachers = {"tasks_written_by": "Claude Code (hand-written, src/traingen/tasks_v2)", "trajectory_teachers": {"deepseek": "deepseek/deepseek-v4.1-flash-1017", "kimi": "moonshotai/kimi-k3.1-pro"},
                    "accepted_by_teacher": dict(collections.Counter(a["teacher"] for a in acc)),
                    "accepted_by_type_teacher": {t: dict(collections.Counter(a["teacher"] for a in acc if a["type"] == t)) for t in "ABCD"},
                    "accepted_attempt_index": dict(collections.Counter(a["attempt"] for a in acc)),
                    "rollouts_by_teacher": {m: {"rollouts": sum(1 for x in att if x["teacher"] == m), "passed": sum(1 for x in att if x["teacher"] == m and x["valid"])} for m in ("deepseek", "kimi")},
                    "pass_rate_by_type_teacher": {t: {m: round(sum(1 for x in att if x["type"] == t and x["teacher"] == m and x["valid"]) / max(1, sum(1 for x in att if x["type"] == t and x["teacher"] == m)), 3) for m in ("deepseek", "kimi")} for t in "ABCD"},
                    "needed_kimi": sorted(a["id"] for a in acc if a["teacher"] == "kimi"),
                    "hard_unsolved": sorted(i for i in tried if i not in acc_ids),
                    "deepseek_failure_reasons_on_kimi_tasks": {a["id"]: [x["why"][:160] for x in tried[a["id"]] if x["teacher"] == "deepseek"] for a in acc if a["teacher"] == "kimi"}}
    out = {
        "n_target": n, "accepted": len(acc),
        "composition": {"plan_per_type": P["per_type"], "actual_per_type": dict(collections.Counter(a["type"] for a in acc)),
                        "plan_per_category": P["per_category"], "actual_per_category": dict(collections.Counter(a["category"] for a in acc)),
                        "plan_memory": P["memory_split"], "actual_memory": mem["by_slot"]},
        **({"teachers": teachers} if v2 else {}),
        "funnel": {"tasks_written": len(tasks) or len(acc), "by_status": dict(collections.Counter(t["status"] for t in tasks)),
                   "rollouts": sum(1 for x in att if "valid" in x), "rollouts_passed": sum(1 for x in att if x.get("valid")),
                   "pass_rate_by_type": {t: round(sum(1 for x in att if x.get("valid") and _type(x["slot"]) == t) / max(1, sum(1 for x in att if "valid" in x and _type(x["slot"]) == t)), 3) for t in "ABCD"},
                   "first_attempt_accepts": sum(1 for a in acc if a["attempt"] == 0)},
        "overlap": {"rules_fired_on_accepted": dict(ov), "rows_checked": len(acc), "tfidf_max": round(max(sims), 3) if sims else 0,
                    "tfidf_p50": round(_pct(sims, .5), 3), "tfidf_hist_0.1_bins": {f"{k / 10:.1f}": bins[k] for k in sorted(bins)},
                    "most_similar_pairs": [{"sim": round(s, 3), "id": i, "train": tr, "nearest_bfcl": bf} for s, i, tr, bf in worst[:6]],
                    "dropped_as_leak_at_build": sum(1 for t in tasks if t["status"] == "leak"),
                    "leak_reasons_at_build": dict(collections.Counter(w.split(":")[0] for t in tasks if t["status"] == "leak" for w in t["why"]))},
        "relevance": {"single_turn_shape": relevance, "single_turn_nearest_test_item": dict(nn), "multi_turn": mt, "memory": mem},
        "tokens": toks, "thought_words": {"p50": _pct(thought, .5), "p95": _pct(thought, .95), "max": max(thought) if thought else 0},
        "cost": {"build_usd": round(sum(c["usd"] for c in read_jsonl(d / "costs.jsonl")), 3), "calls": sum(c["calls"] for c in read_jsonl(d / "costs.jsonl")),
                 "build_seconds": sum(c.get("seconds", 0) for c in read_jsonl(d / "costs.jsonl")), "by_stage": read_jsonl(d / "costs.jsonl")},
    }
    json.dump(out, open(d / "report.json", "w"), indent=1)
    print(json.dumps(out, indent=1)[:6000])
    return out


def _type(slot):
    if slot.startswith("memory_kv"): return "D"
    if slot == "multi_turn_base": return "C"
    return "B" if slot in ("irrelevance", "live_irrelevance", "live_relevance") else "A"
