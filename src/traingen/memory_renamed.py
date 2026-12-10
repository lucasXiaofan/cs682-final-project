"""Renamed-memory-API ablation (2026-12-01): BFCL's MemoryAPI_kv behaviour behind NEW tool names, parameter names, result
fields and prompt wording. Same twins, same personas, same snapshots, same checks; only the interface changes.

Question: memory twins use BFCL's own 15 memory tools (the harness, allowed by leakcheck `memory_names`), so the memory gain
could be "the student learned the habit" (search memory before answering) or "the student learned BFCL's exact tools".
Train on this renamed API, evaluate on BFCL's real memory tools: if the memory fix gap survives, the habit transfers.

Interface map (behaviour identical: same limits, same BM25+ key search, same snake_case rule):
  Core Memory  -> "Pinned Notes"  (few, always visible)      Archival Memory -> "Notebook" (many, looked up on demand)
  core_memory_add(key, value)        -> pin_note(label, text)        archival_memory_add      -> notebook_write(label, text)
  core_memory_remove(key)            -> unpin_note(label)            archival_memory_remove   -> notebook_erase(label)
  core_memory_replace(key, value)    -> edit_pin(label, new_text)    archival_memory_replace  -> notebook_edit(label, new_text)
  core_memory_clear()                -> unpin_everything()           archival_memory_clear    -> notebook_wipe()
  core_memory_retrieve(key)          -> read_pin(label)              archival_memory_retrieve -> notebook_read(label)
  core_memory_list_keys()            -> pinned_labels()              archival_memory_list_keys-> notebook_labels()
  core_memory_key_search(query, k)   -> find_pins(phrase, top_n)     archival_memory_key_search -> notebook_find(phrase, top_n)
  core_memory_retrieve_all()         -> read_all_pins()
Results: {"status"} -> {"result"}, {"value"} -> {"text"}, {"keys"} -> {"labels"}, {"ranked_results": [[score, key]]} ->
{"matches": [{"label", "score"}]}, read_all_pins -> {"pins": {...}}; error texts reworded the same way.
The env exposes ONLY the renamed methods (composition), so an old BFCL name fails like any unknown function.
Entry ids start with "notes_" (not "memory"), so BFCL does not inject its own memory prompt; ours (PROMPT) is added instead.
"""
import copy, json, re

from .memory_env import MemoryAPI_kv as _KV

INSTANCES = {}   # test_id -> live NoteStoreAPI (read by the verifier after a rollout)
CLASS = "NoteStoreAPI"

PROMPT = """{scenario_setting}

You keep notes about the user in two places, and both last across conversations: your 'Pinned Notes' and your 'Notebook'. Keep them current and easy to find, so that later conversations can use them to give the user personal answers.

Only a few Pinned Notes fit, but you always see them. The Notebook holds many more notes, but you do not see them until you look them up.

Your Pinned Notes from earlier conversations:
{memory_content}
"""

_MSG = [("Core memory is full. Please clear some entries.", "Pinned Notes are full. Unpin a note first."),
        ("Long term memory is full. Please clear some entries.", "The Notebook is full. Erase a note first."),
        ("Key must be in snake_case format and cannot contain spaces.", "Labels must be lowercase words joined by underscores, with no spaces."),
        ("Key name must be unique.", "That label is already used."),
        ("Key not found.", "No note has that label."),
        ("Key-value pair added.", "Note pinned."), ("Key added.", "Note written."), ("Key removed.", "Note removed."),
        ("Key replaced.", "Note updated."), ("Short term memory cleared.", "All pins removed."),
        ("Long term memory cleared.", "Notebook wiped."), ("Entry is too long. Please shorten the entry to less than", "Text too long; keep it under")]


def _out(r):
    r = dict(r)
    for k in ("status", "error"):
        if k in r:
            for a, b in _MSG: r[k] = r[k].replace(a, b)
    if "status" in r: r["result"] = r.pop("status")
    if "value" in r: r["text"] = r.pop("value")
    if "keys" in r: r["labels"] = r.pop("keys")
    if "ranked_results" in r: r["matches"] = [{"label": k, "score": round(float(s), 3)} for s, k in r.pop("ranked_results")]
    return r


class NoteStoreAPI:
    def __init__(self):
        self._m = _KV()

    def _load_scenario(self, initial_config, long_context=False):
        from . import memory_env
        self._m._load_scenario(initial_config, long_context)
        memory_env.INSTANCES.pop(self._m.test_id, None)
        INSTANCES[self._m.test_id] = self

    # state, for the verifier
    @property
    def _core(self): return self._m.core_memory

    @property
    def _arch(self): return self._m.archival_memory

    def _dump_core_memory_to_context(self): return self._m._dump_core_memory_to_context()

    # pinned notes (core)
    def pin_note(self, label, text): return _out(self._m.core_memory_add(label, text))
    def unpin_note(self, label): return _out(self._m.core_memory_remove(label))
    def edit_pin(self, label, new_text): return _out(self._m.core_memory_replace(label, new_text))
    def unpin_everything(self): return _out(self._m.core_memory_clear())
    def read_pin(self, label): return _out(self._m.core_memory_retrieve(label))
    def pinned_labels(self): return _out(self._m.core_memory_list_keys())
    def find_pins(self, phrase, top_n=5): return _out(self._m.core_memory_key_search(phrase, top_n))
    def read_all_pins(self): return {"pins": dict(self._m.core_memory_retrieve_all())}

    # notebook (archival)
    def notebook_write(self, label, text): return _out(self._m.archival_memory_add(label, text))
    def notebook_erase(self, label): return _out(self._m.archival_memory_remove(label))
    def notebook_edit(self, label, new_text): return _out(self._m.archival_memory_replace(label, new_text))
    def notebook_wipe(self): return _out(self._m.archival_memory_clear())
    def notebook_read(self, label): return _out(self._m.archival_memory_retrieve(label))
    def notebook_labels(self): return _out(self._m.archival_memory_list_keys())
    def notebook_find(self, phrase, top_n=5): return _out(self._m.archival_memory_key_search(phrase, top_n))


# ------------------------------------------------------------------------------------------------------- function docs
_SUITE = "Part of the notes toolkit, which keeps labelled notes about the user across conversations. "
_LBL_NEW = "A short label for the note: lowercase words joined by underscores, no spaces. Must not already be in use."
_LBL = "The exact label of the note (no partial or fuzzy matching)."


def _doc(name, desc, props=None, required=None, response=None):
    return {"name": name, "description": _SUITE + desc,
            "parameters": {"type": "dict", "properties": props or {}, "required": required if required is not None else list(props or {})},
            "response": {"type": "dict", "properties": response or {"result": {"type": "string", "description": "What happened."}}}}


def _s(d): return {"type": "string", "description": d}


_FIND = {"phrase": _s("Words describing what you are looking for; labels are ranked by word overlap (BM25+)."),
         "top_n": {"type": "integer", "description": "[Optional] How many labels to return.", "default": 5}}
_MATCHES = {"matches": {"type": "array", "description": "Best labels first, each with its relevance score.",
                        "items": {"type": "dict", "properties": {"label": _s("A note label."), "score": {"type": "float", "description": "Relevance."}}}}}

DOCS = [
    _doc("pin_note", "Pin a short note. Pinned Notes are always shown to you, but only a few fit. Use labels that will be easy to find later.",
         {"label": _s(_LBL_NEW), "text": _s("The note to pin.")}),
    _doc("unpin_note", "Remove one Pinned Note.", {"label": _s(_LBL)}),
    _doc("edit_pin", "Overwrite the text of an existing Pinned Note.", {"label": _s(_LBL), "new_text": _s("The text that replaces the old one.")}),
    _doc("unpin_everything", "Remove every Pinned Note, including notes from earlier conversations. Cannot be undone."),
    _doc("read_pin", "Read one Pinned Note by its exact label.", {"label": _s(_LBL)}, response={"text": _s("The note's text.")}),
    _doc("pinned_labels", "List the labels of all Pinned Notes.", response={"labels": {"type": "array", "items": {"type": "string"}, "description": "All labels."}}),
    _doc("find_pins", "Rank Pinned Note labels by how well they match a phrase.", _FIND, ["phrase"], _MATCHES),
    _doc("read_all_pins", "Read every Pinned Note with its label.", response={"pins": {"type": "dict", "description": "label -> note text."}}),
    _doc("notebook_write", "Write a note into the Notebook, which holds many notes but is not shown to you until you look them up. "
         "Use labels that will be easy to find later.", {"label": _s(_LBL_NEW), "text": _s("The note to write.")}),
    _doc("notebook_erase", "Erase one note from the Notebook.", {"label": _s(_LBL)}),
    _doc("notebook_edit", "Overwrite the text of an existing Notebook note.", {"label": _s(_LBL), "new_text": _s("The text that replaces the old one.")}),
    _doc("notebook_wipe", "Erase every note in the Notebook, including notes from earlier conversations. Cannot be undone."),
    _doc("notebook_read", "Read one Notebook note by its exact label.", {"label": _s(_LBL)}, response={"text": _s("The note's text.")}),
    _doc("notebook_labels", "List the labels of all Notebook notes.", response={"labels": {"type": "array", "items": {"type": "string"}, "description": "All labels."}}),
    _doc("notebook_find", "Rank Notebook labels by how well they match a phrase.", _FIND, ["phrase"], _MATCHES),
]
NAMES = {d["name"] for d in DOCS}
SEARCH = ("notebook_find", "notebook_labels")      # = archival_memory_key_search / archival_memory_list_keys
READ = "notebook_read"                              # = archival_memory_retrieve
CLEAR = ("unpin_everything(", "notebook_wipe(")     # = *_clear


def register():
    from .bfcl_bridge import register_env_class
    register_env_class(CLASS, "src.traingen.memory_renamed")


def entry_of(p, ep, eid):
    """Same as gen_memory.entry_of, with the renamed docs and our prompt (BFCL's memory prompt, reworded) in the system turn."""
    from bfcl_eval.constants.default_prompts import ADDITIONAL_SYSTEM_PROMPT_FOR_AGENTIC_RESPONSE_FORMAT, MEMORY_AGENT_SETTINGS
    from .bfcl_bridge import prep_functions
    core = ep["snapshot"].get("core_memory") or {}
    sysp = PROMPT.format(scenario_setting=MEMORY_AGENT_SETTINGS[p["scenario"]],
                         memory_content=json.dumps(core, indent=4) if core else "You have no Pinned Notes yet.")
    if ep["kind"] == "R":
        q = [[{"role": "system", "content": sysp + "\n\n" + ADDITIONAL_SYSTEM_PROMPT_FOR_AGENTIC_RESPONSE_FORMAT},
              {"role": "user", "content": ep["question"]}]]
    else:
        q = [[{"role": "system", "content": sysp}, {"role": "user", "content": ep["turns"][0]}]] + [[{"role": "user", "content": t}] for t in ep["turns"][1:]]
    return {"id": eid, "question": q, "involved_classes": [CLASS], "scenario": p["scenario"],
            "initial_config": {CLASS: {"snapshot": copy.deepcopy(ep["snapshot"]), "test_id": eid, "scenario": p["scenario"]}},
            "function": prep_functions(copy.deepcopy(DOCS), "memory_kv")}


def solve_and_verify(p, ep, eid, temperature, model=None, hints=None):
    """gen_memory.solve_and_verify with the renamed tool names; identical checks. `hints` as in gen_memory (E13, 2026-12-10)."""
    register()
    from .bfcl_bridge import rollout_multi, decode_turns, one_list, verify_memory_answer, contains_call, add_hints, strip_hints
    from .gen_memory import stored, _norm
    e = entry_of(p, ep, eid); added = add_hints(e, hints)
    responses, conv, _ = rollout_multi(e, reasoning=True, temperature=temperature, model=model)
    strip_hints(conv, added)
    inst = INSTANCES.pop(eid, None)
    calls = [c for turn in decode_turns(responses) for step in turn for c in step]
    for turn in responses:
        for item in turn[:-1]:
            if not one_list(item): return {"valid": False, "why": f"non-final step not one list: {item[:80]!r}"}, responses, conv
        if turn and contains_call(turn[-1]): return {"valid": False, "why": "turn ended on a call"}, responses, conv
    if any(c.startswith(CLEAR) for c in calls): return {"valid": False, "why": "cleared memory"}, responses, conv
    if any(c.split("(")[0] not in NAMES for c in calls):
        return {"valid": False, "why": f"called a function that is not offered: {[c for c in calls if c.split('(')[0] not in NAMES][:2]}"}, responses, conv
    if ep["kind"] == "R":
        final = responses[-1][-1] if responses and responses[-1] else ""
        v = verify_memory_answer(final, ep["aliases"])
        if not v["valid"]: return v, responses, conv
        if not re.search(r"'answer'\s*:", final): return {"valid": False, "why": "not in {'answer','context'} format"}, responses, conv
        if ep["where"] == "archival":
            searched = any(c.startswith(SEARCH) for c in calls)
            got = any(c.startswith(READ) and ep["fact"]["key"] in c for c in calls)
            if not (searched and got): return {"valid": False, "why": f"no search+read of {ep['fact']['key']} (calls: {calls[:4]})"}, responses, conv
        if ep["where"] == "none" and not any(c.startswith(SEARCH + ("find_pins", "pinned_labels")) for c in calls):
            return {"valid": False, "why": "answered 'I do not know' without searching"}, responses, conv
        return {"valid": True, "why": ""}, responses, conv
    snap = {"core_memory": inst._core, "archival_memory": inst._arch}
    for f in ep["due"]:
        if not stored(snap, f["aliases"]): return {"valid": False, "why": f"fact {f['id']} ({f['answer']}) not stored"}, responses, conv
        if not _findable(inst, f["question"], f["aliases"]): return {"valid": False, "why": f"fact {f['id']} not findable by key search"}, responses, conv
    before = ep["snapshot"]; lost = 0; updated = {f["key"] for f in ep["due"]}
    for k, v in list(before["core_memory"].items()) + list(before["archival_memory"].items()):
        if v.startswith(("Outdated", "Minor note")) or k in updated: continue
        if not any(_norm(v)[:40] in _norm(x) for x in list(snap["core_memory"].values()) + list(snap["archival_memory"].values())): lost += 1
    if lost > (1 if ep["kind"] == "U" else 0): return {"valid": False, "why": f"{lost} earlier facts lost"}, responses, conv
    return {"valid": True, "why": ""}, responses, conv


def _findable(inst, question, aliases):
    from .gen_memory import findable
    return findable(inst._m, question, aliases)
