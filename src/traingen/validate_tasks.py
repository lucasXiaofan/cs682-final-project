"""Static gate for the hand-written v2 tasks (no network). The v2 run refuses to start unless every task passes.

  uv run python -m src.traingen.validate_tasks            # export tasks_v2/*.py -> data/train/tasks_v2/*.json, then check

A  schema well-formed; gold params exist, types and enums match, required never ""; gold rendered as one call list passes
   BFCL's ast_checker against itself (same path as trajectory grading).
B  >= 1 function, request <= 20 words, why_no_tool given.
C  gen_multiturn.validate(): gold path runs cleanly on our env, >= 2 turns change state, BFCL multi-turn self-check.
D  every fact alias appears in its session; keys name the topic; archival facts findable by BFCL's key search on the gold
   snapshot; the episode pick matches the plan's memory split.
All  leak check against all of BFCL V4 = 0; composition = plan(200).
"""
import collections, json, re, sys

from .common import OUT

TYPES = {"string": str, "integer": int, "float": (float, int), "boolean": bool, "array": list, "dict": dict}


def _type_ok(v, spec):
    t = spec["type"]
    if t == "integer" and isinstance(v, bool): return False
    if t == "float" and isinstance(v, bool): return False
    if not isinstance(v, TYPES[t]): return False
    if t == "array" and "items" in spec:
        return all(_type_ok(x, spec["items"]) for x in v)
    return True


def _render_call(name, params):
    args = []
    for k, acc in params.items():
        vals = [a for a in acc if a != ""]
        if not vals: continue
        v = vals[0]
        if isinstance(v, dict): v = {kk: vv[0] for kk, vv in v.items()}
        args.append(f"{k}={v!r}")
    return f"{name}({', '.join(args)})"


def check_A(t):
    errs = []
    fns = {f["name"]: f for f in t["functions"]}
    for f in t["functions"]:
        p = f.get("parameters", {})
        if p.get("type") != "dict": errs.append(f"{f['name']}: parameters.type must be dict")
        if not set(p.get("required", [])) <= set(p.get("properties", {})): errs.append(f"{f['name']}: required not in properties")
        for k, s in p.get("properties", {}).items():
            if s.get("type") not in TYPES: errs.append(f"{f['name']}.{k}: bad type {s.get('type')}")
            if "default" in s and not _type_ok(s["default"], s): errs.append(f"{f['name']}.{k}: default has wrong type")
    for g in t["gold"]:
        (name, params), = g.items()
        if name not in fns: errs.append(f"gold calls unknown function {name}"); continue
        props = fns[name]["parameters"]["properties"]; req = set(fns[name]["parameters"]["required"])
        for k, acc in params.items():
            if k not in props: errs.append(f"{name}.{k}: not a parameter"); continue
            if k in req and "" in acc: errs.append(f"{name}.{k}: required but may be omitted")
            for v in acc:
                if v == "": continue
                if props[k]["type"] == "dict":
                    if not (isinstance(v, dict) and all(isinstance(x, list) for x in v.values())): errs.append(f"{name}.{k}: dict gold format")
                    elif any(isinstance(y, list) for x in v.values() for y in x):   # G() already wraps dict values: pass plain values
                        errs.append(f"{name}.{k}: dict gold values wrapped twice (pass plain values to G)")
                    continue
                if not _type_ok(v, props[k]): errs.append(f"{name}.{k}: {v!r} is not {props[k]['type']}")
                if "enum" in props[k] and v not in props[k]["enum"]: errs.append(f"{name}.{k}: {v!r} not in enum")
    n_calls = len(t["gold"]); cat = t["category"]
    if cat.startswith(("parallel", "live_parallel")) and n_calls < 2: errs.append("parallel task with < 2 calls")
    if "multiple" in cat and cat.startswith(("parallel_multiple", "live_parallel_multiple")) and len({list(g)[0] for g in t["gold"]}) < 2:
        errs.append("parallel_multiple task uses < 2 functions")
    if not errs:
        from .bfcl_bridge import prep_functions, verify_ast
        reply = "[" + ", ".join(_render_call(*list(g.items())[0]) for g in t["gold"]) + "]"
        v = verify_ast(reply, prep_functions(t["functions"], cat), t["gold"], cat)
        if not v["valid"]: errs.append(f"gold self-check failed: {v['why'][:200]} :: {reply[:200]}")
    return errs


def check_B(t):
    errs = []
    if not t["functions"]: errs.append("no functions")
    if len(t["query"].split()) > 20: errs.append("request longer than 20 words")
    if t.get("kind") == "ask":   # v4: the tool fits but a required value is missing -> the answer asks for it
        req = {k for f in t["functions"] for k in f["parameters"].get("required", [])}
        if t.get("missing") not in req: errs.append(f"ask task: missing={t.get('missing')!r} is not a required parameter")
    elif not t.get("why_no_tool"): errs.append("why_no_tool missing")
    return errs


def check_C(t):
    from .gen_multiturn import validate
    try: ok, why = validate(t)
    except Exception as e: ok, why = False, f"{type(e).__name__}: {e}"
    return [] if ok else [why]


def check_D(p):
    from .gen_memory import _norm
    errs = []
    for f in p["facts"]:
        sess = " ".join(p["sessions"][f["session"]])
        if not any(_norm(a) in _norm(sess) for a in f["aliases"]): errs.append(f"{f['id']}: alias not in session {f['session']}")
        if not re.match(r"^[a-z]+(_[a-z0-9]+)*$", f["key"]): errs.append(f"{f['id']}: bad key {f['key']}")
        if any(_norm(a) in _norm(f["key"]) for a in f["aliases"] if len(_norm(a)) >= 3): errs.append(f"{f['id']}: key holds the value")
    return errs


def findable_on_gold(p):
    """Archival facts: BFCL's BM25 key search on the question must rank the fact's key top-5 on the full gold snapshot."""
    from .gen_memory import gold_snapshot, findable
    from .memory_env import MemoryAPI_kv
    inst = MemoryAPI_kv(); inst._load_scenario({"snapshot": gold_snapshot(p, 99), "test_id": f"chk_{p['pid']}", "scenario": p["scenario"]})
    from . import memory_env; memory_env.INSTANCES.pop(f"chk_{p['pid']}", None)
    return [f"{f['id']}: not findable by key search for {f['question']!r}" for f in p["facts"]
            if f["tier"] == "archival" and not any(g["key"] == f["key"] and g["session"] > f["session"] for g in p["facts"])
            and not findable(inst, f["question"], f["aliases"])]


def main():
    from . import leakcheck, sets
    tm = sets.tasks(); tm.export(); T = tm.load()
    P = sets.plan_set(); report = {"errors": {}, "leaks": {}, "counts": {}}
    ids = collections.Counter()
    for typ, check in (("A", check_A), ("B", check_B), ("C", check_C)):
        for t in T.get(typ, []):
            ids[t["task_id"]] += 1
            e = check(t)
            text = t["query"] if typ in "AB" else " ".join(t["turns"])
            funcs = t["functions"] if typ in "AB" else []
            ok, why, sim = leakcheck.check(funcs, text)
            t["_max_tfidf"] = round(sim, 3)
            if e: report["errors"][t["task_id"]] = e
            if not ok: report["leaks"][t["task_id"]] = why
    from .gen_memory import memory_docs
    for p in T.get("D", []):
        e = check_D(p) + findable_on_gold(p)
        text = " ".join(m for s in p["sessions"] for m in s)
        ok, why, sim = leakcheck.check((), text, answers=[a for f in p["facts"] for a in f["aliases"]],
                                       memory_names={f["name"] for f in memory_docs()})
        # every question is a user message of its own in a read episode -> check each one alone too
        for q in [f["question"] for f in p["facts"]] + p["never_stated"]:
            okq, whyq, _ = leakcheck.check((), q)
            if not okq: ok = False; why = why + [f"question {q!r}: {w}" for w in whyq]
        if e: report["errors"][p["pid"]] = e
        if not ok: report["leaks"][p["pid"]] = why
    dup = [k for k, v in ids.items() if v > 1]
    if dup: report["errors"]["_duplicate_ids"] = dup
    cnt = collections.Counter(t["category"] for typ in "ABC" for t in T.get(typ, []))
    want = {c: n for c, n in P["per_category"].items() if n and c != "memory_kv"}
    report["counts"] = {c: f"{cnt.get(c, 0)}/{n}" for c, n in want.items()}
    bad_counts = {c: v for c, v in report["counts"].items() if v.split("/")[0] != v.split("/")[1]}
    if "D" in T:
        from .gen_memory import episodes
        pick = collections.Counter(e["slot"] for e in d_pick(T["D"]))
        report["counts"]["memory_kv"] = {k: f"{pick.get(k, 0)}/{n}" for k, n in P["memory_split"].items()}
        if any(pick.get(k, 0) != n for k, n in P["memory_split"].items()): bad_counts["memory_kv"] = report["counts"]["memory_kv"]
    report["ok"] = not report["errors"] and not report["leaks"] and not bad_counts
    report["bad_counts"] = bad_counts
    if sets.NAME != "v2":   # an add-on set must not repeat any text of the earlier sets
        report["overlap_with_v2"] = overlap_with_v2(T)
        if report["overlap_with_v2"]: report["errors"]["_overlap_with_v2"] = report["overlap_with_v2"]
        report["ok"] = report["ok"] and not report["overlap_with_v2"]
    json.dump(report, open(sets.TASK_DIR / "validation.json", "w"), indent=1)
    print(json.dumps(report, indent=1)[:8000])
    return report["ok"]


def _texts(T, new_only=False):
    """new_only: skip tasks reused on purpose (v4 `_origin` = reused:...)."""
    keep = lambda t: not (new_only and str(t.get("_origin", "")).startswith("reused"))
    out = {}
    for typ in "AB":
        for t in T.get(typ, []):
            if keep(t): out[t["task_id"]] = t["query"]
    for t in T.get("C", []):
        if keep(t): out[t["task_id"]] = " ".join(t["turns"])
    for p in T.get("D", []):
        if keep(p): out[p["pid"]] = " ".join(m for s in p["sessions"] for m in s)
    return out


def overlap_with_v2(T):
    """Task ids whose text shares an 8-word n-gram with any v2 task (or that reuse a v2 id)."""
    from . import tasks_v2
    from .common import ngrams
    from .sets import NAME
    old = _texts(tasks_v2.load())
    if NAME == "v4":   # v4 reuses v2/v3 tasks on purpose; its NEW tasks must not overlap either set
        from . import tasks_v3; old.update(_texts(tasks_v3.load()))
    grams = set().union(*(ngrams(x, 8) for x in old.values()))
    return {i: "id reused" if i in old else "8-gram shared with a v2/v3 task" for i, x in _texts(T, new_only=NAME == "v4").items()
            if i in old or ngrams(x, 8) & grams}


def d_pick(personas):
    """Deterministic episode pick from the hand-written personas: exactly plan(200)'s memory split, spread over personas."""
    from .gen_memory import episodes
    from .__main__ import plan
    from .sets import plan_set
    split = plan_set()["memory_split"]; by = collections.defaultdict(list)
    for p in personas:
        for j, ep in enumerate(episodes(p)):
            k = ep["kind"] if ep["kind"] != "R" else f"R_{ep['where']}"
            by[k].append({"pid": p["pid"], "j": j, "slot": k, "persona": p, "episode": ep})
    out = []
    for k, n in split.items():
        lst = by.get(k, [])
        # round-robin over personas so every persona contributes
        per = collections.defaultdict(list)
        for x in lst: per[x["pid"]].append(x)
        order = []
        while any(per.values()):
            for pid in sorted(per):
                if per[pid]: order.append(per[pid].pop(0))
        out += order[:n]
    return out


if __name__ == "__main__":
    sys.exit(0 if main() else 1)
