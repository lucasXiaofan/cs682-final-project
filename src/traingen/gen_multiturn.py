"""Type C (executed, changes state): multi_turn_base twins on OUR envs (src/traingen/envs), never BFCL's classes.

write (teacher, JSON): initial_config + 3-4 user turns + gold call path per turn
validate: gold path runs on a fresh env with no error result, every turn non-empty, >= 2 turns change state,
          and BFCL's multi_turn_checker accepts the gold path against itself
rollout: BFCL's inference_multi_turn_prompting with the teacher (results go back as BFCL's tool-result user message)
verify: BFCL multi_turn_checker (state + execution results per turn) + one-list rule + every turn ends with text
"""
import copy, json

from .common import chat, extract_json
from .envs import ENV_MODULES, env_class, func_docs

CONFIG_FORMAT = {
    "NotebookAPI": '{"notebooks": {<notebook>: {<folder>: {<title>: {"body": str, "tags": [str], "pinned": bool}}}}, "open_book": null|<notebook>}',
    "AgendaAPI": '{"owner": str, "events": {"ev1": {"title": str, "date": "YYYY-MM-DD", "start": "HH:MM", "end": "HH:MM", "location": str, "attendees": [str], "reminder_min": null|int}}}',
    "PantryShopAPI": '{"catalog": {<sku like "D104">: {"name": str, "aisle": str, "price": float, "stock": int}}, "accounts": {<user>: "<4-digit pin>"}, "coupons": {<CODE>: <percent off int>}, "shopper": null, "cart": {}, "orders": {"o1001": {"items": {sku: qty}, "total": float, "slot": str, "status": "placed"|"delivered"}}}',
    "HomeHubAPI": '{"devices": {<id like "lt_kitchen_1">: {"kind": "light"|"plug"|"thermostat"|"lock", "room": str, "name": str, "on": bool, "level": int (lights), "target_c": float (thermostats), "locked": bool (locks)}}, "routines": {}, "away_mode": false}',
}
COMBOS = [["NotebookAPI"], ["AgendaAPI"], ["PantryShopAPI"], ["HomeHubAPI"], ["NotebookAPI", "AgendaAPI"], ["PantryShopAPI", "NotebookAPI"],
          ["HomeHubAPI", "AgendaAPI"], ["PantryShopAPI", "AgendaAPI"], ["HomeHubAPI", "NotebookAPI"]]

WRITER = """You design a multi-turn tool-use task for training an assistant. The assistant will see the tool docs below (not the state) and must
act through tools, turn by turn. Write the hidden initial state, the user turns, and the exact gold tool-call path per turn.

Tools (name(params): description):
{tools}

State format per class:
{formats}

Requirements:
- {n_turns} user turns. Each turn is a natural request that needs 1-4 calls; at least one turn must need a LOOKUP first
  (e.g. find an id / sku / title / device id before acting), because the state is hidden from the assistant.
- Later turns may refer back to earlier ones ("that note", "the same day").
- If a step needs credentials or exact names the assistant cannot discover with a tool, put them in the user text.
- The gold path must be the shortest correct sequence; every call must succeed on the state (no errors).
- Every action the user asks for needs its own call: never ask for something that another requested call already does as a
  side effect (read the tool descriptions), and never ask for an action whose result is already true in the state.
- Each turn's request must determine the gold calls exactly (exact titles / values / names, no 'some' or 'a few').
- At least two turns must CHANGE state. Use realistic, specific values. Theme: {theme}.
- Gold calls are Python call strings with keyword arguments, e.g. "basket_add(sku='D104', quantity=2)".
Return JSON: {{"initial_config": {{<ClassName>: <state>}}, "turns": [<user text>, ...], "gold": [[<call>, ...], ...]}}"""


def tool_listing(classes):
    out = []
    for c in classes:
        for d in func_docs(env_class(c)):
            ps = ", ".join(f"{k}{'' if k in d['parameters']['required'] else '=' + json.dumps(v.get('default'))}" for k, v in d["parameters"]["properties"].items())
            out.append(f"- {d['name']}({ps}): {d['description'].split('Tool description: ')[1]}")
    return "\n".join(out)


def make_task(idx, rng, themes):
    classes = rng.choice(COMBOS); n_turns = rng.choice([3, 3, 4, 4])
    prompt = WRITER.format(tools=tool_listing(classes), formats="\n".join(f"{c}: {CONFIG_FORMAT[c]}" for c in classes),
                           n_turns=n_turns, theme=rng.choice(themes))
    r = chat([{"role": "user", "content": prompt}], reasoning=False, temperature=0.9, max_tokens=6000, json_mode=True)
    spec = extract_json(r["content"])
    assert set(spec["initial_config"]) <= set(classes) and len(spec["turns"]) == len(spec["gold"])
    return {"task_id": f"multi_turn_base_c{idx}", "type": "C", "category": "multi_turn_base", "classes": classes,
            "initial_config": spec["initial_config"], "turns": spec["turns"], "gold": spec["gold"]}


def register_envs():
    from .bfcl_bridge import register_env_class
    for c, m in ENV_MODULES.items(): register_env_class(c, m)


def entry_of(task, attempt):
    from .bfcl_bridge import prep_functions
    docs = [d for c in task["classes"] for d in func_docs(env_class(c))]
    return {"id": f"{task['task_id']}a{attempt}", "question": [[{"role": "user", "content": t}] for t in task["turns"]],
            "initial_config": copy.deepcopy(task["initial_config"]), "involved_classes": list(task["classes"]),
            "function": prep_functions(docs, "multi_turn_base")}


def validate(task):
    """Gold path must execute cleanly and change state; BFCL's checker must accept gold vs gold."""
    register_envs()
    from bfcl_eval.eval_checker.multi_turn_eval.multi_turn_utils import execute_multi_turn_func_call
    from .bfcl_bridge import MODEL_NAME, multi_turn_checker, quiet
    tid = f"{task['task_id']}val"; changed = 0; prev = None
    if not all(task["gold"]): return False, "empty gold turn"
    for t, calls in enumerate(task["gold"]):
        res, inst = execute_multi_turn_func_call(calls, task["initial_config"], task["classes"], "valgold", tid)
        bad = [r for r in res if r.startswith("Error during execution") or '"error"' in r[:12]]
        if bad: return False, f"turn {t}: {bad[0][:160]}"
        snap = json.dumps({k: {a: v for a, v in vars(i).items() if not a.startswith("_")} for k, i in inst.items()}, sort_keys=True, default=str)
        if prev is not None and snap != prev: changed += 1
        if t == 0:
            fresh = {c: env_class(c)() for c in task["classes"]}
            for c, i in fresh.items(): i._load_scenario(copy.deepcopy(task["initial_config"].get(c, {})))
            first = json.dumps({k: {a: v for a, v in vars(i).items() if not a.startswith("_")} for k, i in fresh.items()}, sort_keys=True, default=str)
            if snap != first: changed += 1
        prev = snap
    if changed < 2: return False, f"only {changed} turns change state"
    e = entry_of(task, "v"); e["id"] = f"{task['task_id']}chk"
    with quiet(): r = multi_turn_checker([[g] for g in task["gold"]], task["gold"], e, "multi_turn_base", MODEL_NAME + "_self")
    return bool(r["valid"]), "" if r["valid"] else f"self-check: {r.get('error_type')}"


def solve_and_verify(task, attempt, temperature, model=None, hints=None):
    register_envs()
    from .bfcl_bridge import rollout_multi, verify_multi_turn, add_hints, strip_hints
    e = entry_of(task, attempt); added = add_hints(e, hints)
    responses, conv, _ = rollout_multi(e, reasoning=True, temperature=temperature, model=model)
    strip_hints(conv, added)
    v = verify_multi_turn(responses, entry_of(task, attempt), task["gold"])
    if v["valid"]:
        from .bfcl_bridge import batched_dependency
        why = batched_dependency(conv)
        if why: v = {"valid": False, "why": why}
    return v, responses, conv
