"""Type A (call is the answer) and type B (no call) twin tasks: write -> leak-check -> solve in BFCL prompt mode -> verify.

Writer (teacher, thinking off, JSON) gets: the category's shape (functions offered / gold calls, sampled from the real BFCL
category distribution — counts only), a NEW domain, and a parameter-shape card from the live seed pool (types / enum /
required pattern only — the writer never sees seed text). Solver = a separate teacher call through BFCL's handler that never
sees the gold. A task is accepted only if the solver's reply passes BFCL's checker on the writer's gold (+ one-list rule).
"""
import functools, json, random

from .common import DOMAINS, ROOT, chat, extract_json, STUDENT_MODEL

SPEC = {
    "simple_python": "ONE function is offered; the user request needs exactly ONE call of it. Short, clear request (8-25 words), textbook/utility style.",
    "multiple": "2-4 functions are offered, in the same broad domain (distractors are plausible); the request needs exactly ONE call of the right one.",
    "parallel": "ONE function is offered; the request needs SEVERAL calls of it (count given below) with different arguments, all in one reply.",
    "parallel_multiple": "2-4 functions are offered; the request needs SEVERAL calls (count given below) spread over AT LEAST TWO different functions, all in one reply. Longer request (40-90 words).",
    "live_simple": "Real-user style (casual, maybe a typo or extra context, sometimes not English-perfect). ONE function offered, exactly ONE call.",
    "live_multiple": "Real-user style. SEVERAL functions offered (count given below), realistic API-like names, possibly long descriptions and enums; exactly ONE call of the right one.",
    "live_parallel": "Real-user style. 1-2 functions offered; the request needs SEVERAL calls (count given below) in one reply.",
    "live_parallel_multiple": "Real-user style. SEVERAL functions offered; the request needs SEVERAL calls (count given below) over at least two functions, in one reply.",
    "irrelevance": "Short request (5-20 words). Functions offered (count below) are from a NEARBY domain, but the request asks for something none of them can do (different capability, different entity, history vs live, write vs read, or a plain calculation/fact the tools don't cover). NO call is correct.",
    "live_irrelevance": "Real-user style, short (3-20 words). Functions offered (count below); the user message is something none of them can serve: chit-chat, a general-knowledge question, a request just outside the tools' capability, or a request about a different service. NO call is correct.",
    "live_relevance": "Real-user style. SEVERAL functions offered; the request clearly needs a call of one of them (arguments may be partly guessable).",
}
SEED_CAT = {"simple_python": "live_simple", "multiple": "live_multiple", "parallel": "live_parallel", "parallel_multiple": "live_parallel_multiple",
            "irrelevance": "live_irrelevance"}


@functools.lru_cache(maxsize=1)
def distributions():
    """Per category: list of (n_funcs, n_calls) pairs of ALL BFCL items (counts only, used to sample task shapes)."""
    from bfcl_eval.utils import load_dataset_entry, load_ground_truth_entry
    out = {}
    for cat in SPEC:
        E = load_dataset_entry(cat, include_language_specific_hint=False)
        try: G = {g["id"]: len(g["ground_truth"]) for g in load_ground_truth_entry(cat)}
        except Exception: G = {}
        out[cat] = [(len(e["function"]), G.get(e["id"], 0)) for e in E]
    return out


@functools.lru_cache(maxsize=1)
def seed_cards():
    """Parameter-shape cards from the live seed pool: per function, types/enum/required flags only (no names, no text)."""
    pool = json.load(open(ROOT / "data/kaggle_test_candidates/out/train_seed_pool.json"))
    held = set()     # seed items moved into the bnb test / dev set (2026-11-28) may not be used as seeds
    for f in ("eval_ids_v4_bnb_w70.json", "eval_ids_v4_bnb_dev.json"):
        if (ROOT / "data/eval_sets" / f).exists():
            held |= {x["bfcl_id"] for v in json.load(open(ROOT / "data/eval_sets" / f))["ids"].values() for x in v}
    pool = {c: ([it for it in v if it["id"] not in held] if isinstance(v, list) else v) for c, v in pool.items()}
    cards = {}
    for cat, items in pool.items():
        if not isinstance(items, list): continue
        cards[cat] = []
        for it in items:
            fs = []
            for f in it["function"]:
                props = f.get("parameters", {}).get("properties", {}); req = set(f.get("parameters", {}).get("required", []))
                fs.append([{"type": v.get("type", "string"), "required": k in req, "enum": "enum" in v,
                            "default": "default" in v, "items": (v.get("items") or {}).get("type")} for k, v in props.items()])
            cards[cat].append(fs)
    return cards


def card_text(card):
    lines = []
    for i, f in enumerate(card[:6]):
        ps = ", ".join(f"{p['type']}{'*' if p['required'] else ''}{'(enum)' if p['enum'] else ''}{'(default)' if p['default'] else ''}"
                       + (f"[{p['items']}]" if p["items"] else "") for p in f[:8])
        lines.append(f"  function {i + 1}: {len(f)} params -> {ps or 'none'}")
    return "\n".join(lines)


WRITER_SYS = """You write NEW evaluation-style tasks for training a small function-calling model. Output ONE JSON object only.
Function schema format (BFCL): {"name": str, "description": str, "parameters": {"type": "dict", "required": [..], "properties": {pname: {"type": one of string|integer|float|boolean|array|dict, "description": str, optional "enum": [...], optional "default": value, for arrays "items": {"type": ...}}}}}
Rules:
- Invent fresh function names (snake_case or dotted like service.action), fresh parameter names, fresh wording. Never copy well-known benchmark tasks (no triangle areas, BMI, weather in Boston, Spotify, Uber, stock prices of Apple, etc.).
- Values in the request must be concrete (names, numbers, dates, units) so the right arguments are unambiguous.
- Use only Python literals in gold values (strings, ints, floats, booleans, lists, dicts)."""

GOLD_RULES = """"gold" is a list with one object per expected call: {function_name: {param: [accepted values]}}.
- List EVERY parameter the call could carry. For an optional parameter the user did not mention, use ["", <default>] ("" = may be omitted).
- For strings give every reasonable surface form (e.g. ["New York", "New York City", "NYC"]); numbers exact (int vs float as in the schema).
- A required parameter never has "" in its list. Array values are lists inside the list, e.g. "ids": [[3, 7]].
- A dict-typed parameter's value is a list holding ONE dict whose keys map to lists of accepted values,
  e.g. "files": [{"cover": ["a.pdf"], "back": ["b.pdf"]}]."""


def writer_prompt(cat, n_funcs, n_calls, domain, card):
    shape = f"Functions offered: {n_funcs}." + (f" Calls needed: {n_calls}." if n_calls else "")
    abstain = cat in ("irrelevance", "live_irrelevance")
    out = ('{"functions": [...], "query": "<the user message>", "why_no_tool": "<one sentence: why no function fits>"}' if abstain
           else '{"functions": [...], "query": "<the user message>", "gold": [...]}')
    return [{"role": "system", "content": WRITER_SYS},
            {"role": "user", "content": f"""Category: {cat}
What this category tests: {SPEC[cat]}
{shape}
Domain to use: {domain}
Parameter-shape hint (types per function; * = required; reuse loosely):
{card_text(card)}
{'' if abstain else GOLD_RULES}
Return: {out}"""}]


def make_task(cat, idx, rng):
    n_funcs, n_calls = rng.choice(distributions()[cat])
    if cat in ("parallel", "live_parallel", "parallel_multiple", "live_parallel_multiple"): n_calls = max(2, n_calls)
    if cat == "live_relevance": n_calls = 1
    n_funcs = max(1, min(n_funcs, 8))
    card = rng.choice(seed_cards()[SEED_CAT.get(cat, cat)])
    domain = rng.choice(DOMAINS)
    r = chat(writer_prompt(cat, n_funcs, n_calls, domain, card), reasoning=False, temperature=0.9, max_tokens=5000, json_mode=True)
    spec = extract_json(r["content"])
    assert isinstance(spec.get("functions"), list) and spec["functions"] and isinstance(spec.get("query"), str)
    assert all(isinstance(f, dict) and isinstance(f.get("name"), str) and isinstance(f.get("parameters", {}), dict) for f in spec["functions"])
    if spec.get("gold") is not None: assert isinstance(spec["gold"], list) and all(isinstance(g, dict) for g in spec["gold"])
    # keep the task on the sampled shape (the pilot showed the writer adds functions and words to abstain tasks)
    assert len(spec["functions"]) == n_funcs, f"writer offered {len(spec['functions'])} functions, shape asks {n_funcs}"
    if cat in ("irrelevance", "live_irrelevance"): assert len(spec["query"].split()) <= 20, "abstain request longer than 20 words"
    for f in spec["functions"]:
        f.setdefault("parameters", {"type": "dict", "properties": {}, "required": []})
        f["parameters"]["type"] = "dict"; f["parameters"].setdefault("required", [])
    return {"task_id": f"{cat}_tr{idx}", "type": "B" if cat in ("irrelevance", "live_irrelevance") else "A", "category": cat,
            "domain": domain, "shape": {"n_funcs": n_funcs, "n_calls": n_calls},
            "functions": spec["functions"], "query": spec["query"].strip(), "gold": spec.get("gold"),
            "why_no_tool": spec.get("why_no_tool")}


def entry_of(task, attempt):
    from .bfcl_bridge import prep_functions
    cat = task["category"]
    return {"id": f"{task['task_id']}a{attempt}".replace(f"{cat}_", f"{cat}_", 1),
            "question": [[{"role": "user", "content": task["query"]}]], "function": prep_functions(task["functions"], cat)}


def solve_and_verify(task, attempt, temperature, model=None, hints=None):
    from .bfcl_bridge import rollout_single, verify_ast, verify_abstain, add_hints, strip_hints
    e = entry_of(task, attempt); added = add_hints(e, hints)
    reply, conv = rollout_single(e, reasoning=True, temperature=temperature, model=model)
    strip_hints(conv, added)
    if task.get("kind") == "ask":
        from .bfcl_bridge import verify_ask
        v = verify_ask(reply, task["ask_terms"])
    elif task["type"] == "B" and task["category"] != "live_relevance" and not reply.strip() and model == STUDENT_MODEL:
        v = {"valid": True, "why": ""}   # v4: the base abstains with an empty reply (BFCL: correct); keep its own thought
    elif task["type"] == "B" and task["category"] != "live_relevance":
        v = verify_abstain(reply)
        first = reply.strip().split("\n\n")[0].strip()
        if not v["valid"] and v["why"].startswith("length") and first != reply.strip() and verify_abstain(first)["valid"]:
            reply = first; conv[-1]["content"] = first; v = verify_abstain(first)   # keep the refusal, drop the extra chat
    elif task["category"] == "live_relevance":
        from .bfcl_bridge import one_list
        v = {"valid": one_list(reply), "why": "" if one_list(reply) else "no call list"}
        if v["valid"] and task.get("gold"): v = verify_ast(reply, e["function"], task["gold"], "live_multiple")
    else: v = verify_ast(reply, e["function"], task["gold"], task["category"])
    return v, reply, conv
