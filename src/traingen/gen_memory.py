"""Type D (memory_kv): NEW personas, episodes that can each be verified on their own.

persona (teacher, JSON): scenario (one of BFCL's 5 agent settings — harness text, not data), 4 sessions of user turns,
          a fact table {id, session, question, answer, aliases, tier, key}, and 3 never-stated questions.
W write   one session of the persona, starting from the gold snapshot of earlier sessions. Verify: each fact due in the session
          is stored (alias in some value), archival facts are FINDABLE (BFCL's BM25 key search on the question ranks the key top-5),
          nothing cleared.
R read    fresh session on the gold snapshot of all facts + distractor keys, BFCL answer-format system prompt, one question.
          Verify: BFCL agentic_checker on the final text + (archival fact) a key_search/list_keys AND a retrieve of the right key
          before answering; (never stated) a search, then 'I do not know'.
U upkeep  core memory already full (7 keys) or the key already exists; one user turn with a new fact. Verify: the new fact is
          stored, at most one old fact lost, no clear.
"""
import copy, json, re

from .common import chat, extract_json

SCENARIOS = ["student", "customer", "finance", "healthcare", "notetaker"]
PERSONA_PROMPT = """Create a NEW fictional user for a long-term-memory assistant evaluation. Scenario: {scenario} ({setting})
Persona seed: {seed}. Use unusual but realistic names, places and details (never generic ones like John, Sarah, New York, Fluffy, Max).
Write 4 sessions; each session is 3 user messages (40-90 words each) as the user would type them to the assistant. Facts are
mentioned naturally inside the conversation (not as a list). About 1 in 4 messages contains no new durable fact (small talk / a
request for help). Session 3 updates one earlier fact (e.g. a moved date or new address).
Fact table: 14 facts, each {{"id": "f1", "session": 0-3, "question": "a later question asking for it", "answer": "short answer",
"aliases": ["accepted short answer strings"], "tier": "core" (identity-level, at most 5 facts) or "archival", "key": "snake_case_key_naming_the_TOPIC_not_the_value" (e.g. "pet_cat_name", never "pet_cat_pistachio")}}.
"answer" is ONE atomic value (a name, a date, a number, a place) that appears VERBATIM in that session's text; "aliases" lists
its short surface forms (e.g. ["30%", "30 percent"], ["May 6", "May 6th"]). For the updated fact, give ONLY the new value and its session. Also 3 "never_stated": plausible questions the conversations never answer.
Return JSON: {{"persona": str, "sessions": [[str, str, str], ...], "facts": [...], "never_stated": [str, str, str]}}"""
SEEDS = ["marine-biology PhD student in a coastal town", "night-shift nurse learning cello", "landlord with three small rentals",
         "marathon beginner with a knee injury", "tax-season freelance illustrator", "retired train conductor writing a memoir",
         "first-time parent running an online plant shop", "community-college welding instructor", "competitive birdwatcher and accountant",
         "food-truck owner expanding to a second truck", "diabetic hobby beekeeper", "graduate student in glaciology"]


def setting(s):
    from bfcl_eval.constants.default_prompts import MEMORY_AGENT_SETTINGS
    return MEMORY_AGENT_SETTINGS[s]


def make_persona(idx, rng):
    sc = SCENARIOS[idx % len(SCENARIOS)]; seed = SEEDS[idx % len(SEEDS)]
    r = chat([{"role": "user", "content": PERSONA_PROMPT.format(scenario=sc, setting=setting(sc), seed=seed)}],
             reasoning=False, temperature=0.9, max_tokens=8000, json_mode=True)
    p = extract_json(r["content"]); p["scenario"] = sc; p["pid"] = f"p{idx}"
    assert len(p["sessions"]) >= 3 and len(p["facts"]) >= 8
    # keep only facts whose answer is really stated in the session they are assigned to
    p["facts"] = [f for f in p["facts"] if isinstance(f, dict) and 0 <= int(f.get("session", -1)) < len(p["sessions"])
                  and any(_norm(a) in _norm(" ".join(p["sessions"][int(f["session"])])) for a in (f.get("aliases") or [f.get("answer", "")]) if a)]
    assert len(p["facts"]) >= 6, "too few verifiable facts"
    for f in p["facts"]:
        f["session"] = int(f["session"])
        f["key"] = re.sub(r"[^a-z0-9_]", "_", f["key"].lower()).strip("_"); f["aliases"] = f.get("aliases") or [f["answer"]]
        if not re.match(r"^[a-z]+(_[a-z0-9]+)*$", f["key"]): f["key"] = "fact_" + f["id"]
    return p


def gold_snapshot(p, upto_session, distractors=True):
    """Memory a good agent would hold after sessions < upto_session: core facts in core (<=7), the rest in archival."""
    core, arch = {}, {}
    for f in p["facts"]:
        if f["session"] >= upto_session: continue
        val = f"{f['question'].rstrip('?')}: {f['answer']}"[:290]
        (core if f["tier"] == "core" and len(core) < 6 else arch)[f["key"]] = val
    if distractors and upto_session >= 2:
        for k, v in [("preferred_greeting", "User likes a short, friendly greeting."), ("session_log_summary", f"{upto_session} earlier sessions so far.")]:
            arch.setdefault(k, v)
    return {"core_memory": core, "archival_memory": arch}


def _norm(s): return re.sub(r"[\s,./\-_*^]", "", str(s).lower())


def stored(snapshot, aliases):
    vals = [f"{k} {v}" for k, v in list(snapshot["core_memory"].items()) + list(snapshot["archival_memory"].items())]
    return any(_norm(a) in _norm(v) for a in aliases for v in vals)


def findable(inst, question, aliases):
    """BFCL's own BM25 key search (archival) must rank a key holding the fact in the top 5."""
    keys = [k for k, v in inst.archival_memory.items() if any(_norm(a) in _norm(f"{k} {v}") for a in aliases)]
    if any(any(_norm(a) in _norm(f"{k} {v}") for a in aliases) for k, v in inst.core_memory.items()): return True  # core = always visible
    top = [k for _, k in inst.archival_memory_key_search(question, k=5)["ranked_results"]] if inst.archival_memory else []
    return any(k in top for k in keys)


# ---------------------------------------------------------------------------------------------- episodes
def episodes(p):
    """All W / R / U episode specs of one persona."""
    out = []
    for s in range(1, len(p["sessions"])):
        due = [f for f in p["facts"] if f["session"] == s]
        if due: out.append({"kind": "W", "session": s, "turns": p["sessions"][s], "due": due, "snapshot": gold_snapshot(p, s)})
    full = gold_snapshot(p, 99)
    for f in p["facts"]:
        if any(g["key"] == f["key"] and g["session"] > f["session"] for g in p["facts"]): continue   # superseded by a later update
        out.append({"kind": "R", "fact": f, "question": f["question"], "aliases": f["aliases"], "snapshot": full,
                    "where": "core" if f["key"] in full["core_memory"] else "archival"})
    for q in p.get("never_stated", []):
        out.append({"kind": "R", "fact": None, "question": q, "aliases": ["I do not know"], "snapshot": full, "where": "none"})
    # U: core full -> the new fact must still be saved without clearing
    newf = max(p["facts"], key=lambda f: f["session"])
    snap = copy.deepcopy(gold_snapshot(p, 99)); fill = 0
    while len(snap["core_memory"]) < 7:
        snap["core_memory"][f"note_{fill}"] = f"Minor note {fill} from an early chat."; fill += 1
    snap["core_memory"].pop(newf["key"], None); snap["archival_memory"].pop(newf["key"], None)
    while len(snap["core_memory"]) < 7:
        snap["core_memory"][f"note_{fill}"] = f"Minor note {fill} from an early chat."; fill += 1
    out.append({"kind": "U", "variant": "core_full", "turns": [_msg_with(p, newf)], "due": [newf], "snapshot": snap})
    # U: duplicate key -> must replace, not fail
    f2 = [f for f in p["facts"] if f["tier"] == "archival"][-1]
    snap2 = copy.deepcopy(gold_snapshot(p, 99)); snap2["archival_memory"][f2["key"]] = "Outdated: to be confirmed."
    out.append({"kind": "U", "variant": "duplicate_key", "turns": [_msg_with(p, f2)],
                "due": [f2], "snapshot": snap2})
    return out


def _msg_with(p, f):
    """The persona message that states fact f (falls back to the first message of its session)."""
    msgs = p["sessions"][f["session"]]
    return next((m for m in msgs if any(_norm(a) in _norm(m) for a in f["aliases"])), msgs[0])


def memory_docs():
    from bfcl_eval.constants.eval_config import MULTI_TURN_FUNC_DOC_PATH
    return [json.loads(l) for l in open(MULTI_TURN_FUNC_DOC_PATH / "memory_kv.json") if l.strip()]


def entry_of(p, ep, eid):
    from bfcl_eval.constants.default_prompts import ADDITIONAL_SYSTEM_PROMPT_FOR_AGENTIC_RESPONSE_FORMAT
    from .bfcl_bridge import prep_functions
    if ep["kind"] == "R":
        q = [[{"role": "system", "content": ADDITIONAL_SYSTEM_PROMPT_FOR_AGENTIC_RESPONSE_FORMAT}, {"role": "user", "content": ep["question"]}]]
    else:
        q = [[{"role": "user", "content": t}] for t in ep["turns"]]
    return {"id": eid, "question": q, "involved_classes": ["MemoryAPI_kv"], "scenario": p["scenario"],
            "initial_config": {"MemoryAPI_kv": {"snapshot": copy.deepcopy(ep["snapshot"]), "test_id": eid, "scenario": p["scenario"]}},
            "function": prep_functions(memory_docs(), "memory_kv")}


def register():
    from .bfcl_bridge import register_env_class
    register_env_class("MemoryAPI_kv", "src.traingen.memory_env")


def solve_and_verify(p, ep, eid, temperature, model=None, hints=None):
    register()
    from .bfcl_bridge import rollout_multi, decode_turns, one_list, verify_memory_answer, contains_call, add_hints, strip_hints
    from . import memory_env
    e = entry_of(p, ep, eid); added = add_hints(e, hints)
    responses, conv, _ = rollout_multi(e, reasoning=True, temperature=temperature, model=model)
    strip_hints(conv, added)
    inst = memory_env.INSTANCES.pop(eid, None)
    calls = [c for turn in decode_turns(responses) for step in turn for c in step]
    for turn in responses:
        for item in turn[:-1]:
            if not one_list(item): return {"valid": False, "why": f"non-final step not one list: {item[:80]!r}"}, responses, conv
        if turn and contains_call(turn[-1]): return {"valid": False, "why": "turn ended on a call"}, responses, conv
    if any("_clear(" in c for c in calls): return {"valid": False, "why": "cleared memory"}, responses, conv
    if ep["kind"] == "R":
        final = responses[-1][-1] if responses and responses[-1] else ""
        v = verify_memory_answer(final, ep["aliases"])
        if not v["valid"]: return v, responses, conv
        if not re.search(r"'answer'\s*:", final): return {"valid": False, "why": "not in {'answer','context'} format"}, responses, conv
        if ep["where"] == "archival":
            searched = any(c.startswith(("archival_memory_key_search", "archival_memory_list_keys")) for c in calls)
            got = any(c.startswith("archival_memory_retrieve") and ep["fact"]["key"] in c for c in calls)
            if not (searched and got): return {"valid": False, "why": f"no search+retrieve of {ep['fact']['key']} (calls: {calls[:4]})"}, responses, conv
        if ep["where"] == "none" and not any("search" in c or "list_keys" in c for c in calls):
            return {"valid": False, "why": "answered 'I do not know' without searching"}, responses, conv
        return {"valid": True, "why": ""}, responses, conv
    # W / U: check the final memory state
    snap = {"core_memory": inst.core_memory, "archival_memory": inst.archival_memory}
    for f in ep["due"]:
        if not stored(snap, f["aliases"]): return {"valid": False, "why": f"fact {f['id']} ({f['answer']}) not stored"}, responses, conv
        if not findable(inst, f["question"], f["aliases"]): return {"valid": False, "why": f"fact {f['id']} not findable by key search"}, responses, conv
    before = ep["snapshot"]; lost = 0; updated = {f["key"] for f in ep["due"]}
    for k, v in list(before["core_memory"].items()) + list(before["archival_memory"].items()):
        if v.startswith(("Outdated", "Minor note")) or k in updated: continue   # an updated fact may replace its old value
        if not any(_norm(v)[:40] in _norm(x) for x in list(snap["core_memory"].values()) + list(snap["archival_memory"].values())): lost += 1
    if lost > (1 if ep["kind"] == "U" else 0): return {"valid": False, "why": f"{lost} earlier facts lost"}, responses, conv
    return {"valid": True, "why": ""}, responses, conv
