"""App-split experiment (2026-12-02): multi-turn training tasks on renamed copies of 4 BFCL apps (src/traingen/bfcl_apps_renamed.py).
Plan: docs/plan/2026-12-02_multiturn_app_split_plan.md ("Fast version"), ticket #136.

  uv run python -m src.traingen.mtapps write --n 140 [--workers 6]   # DeepSeek writes tasks; gold must run cleanly; leak check
  uv run python -m src.traingen.mtapps teach [--workers 4]            # DeepSeek medium solves each task, T 0.6/0.9/1.0 until a pass
  uv run python -m src.traingen.mtapps package [--kaggle-user U]      # -> data/train/sft_mtapps<N>_deepseek_med/ + manifest
  uv run python -m src.traingen.mtapps suite                          # -> data/eval/mt_apps_v1.json (82 eval+dev multi-turn items, grouped)

Every row is a teacher row (no base check, no anchors) in this fast version. Parents: the 5 base-wrong train_source multi-turn
items that use only trained apps; their failure types steer which traps the writer is asked for. Nothing is written from an
eval, dev or unassigned item. Append-only jsonl in data/train/mtapps_v1/, so every step resumes.
"""
import argparse, collections, copy, functools, json, random, re, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from . import common
from .common import COST, OUT, TEACHER_MODEL, append_jsonl, chat, extract_json, read_jsonl
from . import bfcl_apps_renamed as R

ROOT = Path(__file__).resolve().parents[2]
DIR = OUT / "mtapps_v1"
TRAINED = list(R.APPS)                                  # ChatLinkAPI, HelpdeskAPI, BrokerageAPI, TripDeskAPI
COMBOS = [[c] for c in TRAINED] + [[a, b] for i, a in enumerate(TRAINED) for b in TRAINED[i + 1:]]
PARENTS = {"multi_turn_base_121": "asked the user for something a tool could look up (empty turn)",
           "multi_turn_base_158": "emitted a malformed call, so the turn was empty",
           "multi_turn_base_155": "skipped a call whose result the user needed (missing execution result)",
           "multi_turn_base_111": "final state wrong: an argument not taken exactly from the request or an earlier result",
           "multi_turn_base_137": "final state wrong: an action done on the wrong item or with a wrong value"}
EXAMPLE_PARENT = {"BrokerageAPI": ("multi_turn_base_121", "TradingBot"), "TripDeskAPI": ("multi_turn_base_158", "TravelAPI"),
                  "ChatLinkAPI": ("multi_turn_base_111", "MessageAPI"), "HelpdeskAPI": (None, None)}
TRAPS = ["an id, symbol, airport code, member id or case number the user does not give: it must be looked up with a tool first "
         "(the assistant must never ask the user for something a tool can find)",
         "an action needs a sign-in or authorization first; the user gives the credentials in their text",
         "a value returned earlier (an id, token, price, order or reservation number) must be reused exactly in a later call",
         "the user asks to check something first, and what to do next depends on what the check returns",
         "one turn needs 2-4 calls in a row, each with exact arguments taken from the request",
         "a later turn refers back to an earlier one ('that order', 'the same flight', 'the case you just opened')",
         "the user asks a question whose answer must come from a tool result (read it, then answer with the value)"]
THEMES = ["a freelance photographer", "a small bakery owner", "a hospital night-shift nurse", "a university robotics club", "a retired teacher",
          "a startup's office manager", "a marathon runner", "a wedding planner", "a museum curator", "an indie game studio",
          "a vineyard in autumn", "a high-school debate coach", "a ferry company dispatcher", "a family moving abroad", "a podcast host",
          "a community garden", "a bike-repair shop", "a climate researcher", "a jazz trio on tour", "a veterinary clinic"]

WRITER = """You design one multi-turn tool-use task for training an assistant. The assistant sees only the tool docs below (not the
state) and must act through tools, turn by turn. Write the hidden initial state, the user turns, and the exact gold call path per turn.

Tools (name(params): description):
{tools}

State per class. Format = the class's default state below; any key you leave out keeps its default value.
{formats}

Requirements:
- {n_turns} user turns, chatty and natural like a real user. Each turn needs 1-4 calls. The task must exercise these two traps:
  1. {trap1}
  2. {trap2}
- If a step needs credentials or names the assistant cannot discover with a tool, put them in the user text.
- The gold path must be the shortest correct sequence and every call must succeed on the state (no error results).
- Each turn's request must determine the gold calls exactly (exact values, no 'some' or 'a few').
- At least two turns must CHANGE state. Use realistic, specific, NEW values (names, amounts, dates); theme: {theme}.
- Every name, id, symbol or code a gold call uses must exist in the initial state you write, or be created by an earlier gold call.
- Use each parameter's exact type from the docs (an integer id is written without quotes). Actions that need a sign-in fail
  unless the state starts signed in or an earlier gold call signs in.
- TripDeskAPI flights: use ONLY a route from the TripDeskAPI route list below (direction matters); others error.
- Gold calls are Python call strings with keyword arguments, e.g. "post_message(recipient_id='USR003', text='Running late')".
- Some returned values are random and cannot be known in advance (an access token, a new message or booking id). Where a gold
  call needs one, write <<key>> in place of the value, e.g. "reserve_flight(token=<<access_token>>, ...)": it is filled with the
  most recent value of that key returned by an earlier call. The assistant will read the real value from the tool result.
Return JSON: {{"initial_config": {{<ClassName>: <state>}}, "turns": [<user text>, ...], "gold": [[<call>, ...], ...]}}"""


def tool_listing(classes):
    """Same docs the teacher sees, compacted: param types, nested dict keys, short param notes, returned keys (for <<key>>)."""
    def ptype(v):
        t = v.get("type", "?")
        if t == "dict" and v.get("properties"): t += "{" + ", ".join(v["properties"]) + "}"
        if t == "array" and v.get("items", {}).get("type"): t += f"[{v['items']['type']}]"
        return t
    out = []
    for c in classes:
        for d in R.docs(c):
            req = d["parameters"].get("required", [])
            props = d["parameters"]["properties"]
            ps = ", ".join(f"{k}: {ptype(v)}" + ("" if k in req else "=" + json.dumps(v.get("default"))) for k, v in props.items())
            notes = "; ".join(f"{k}: {v['description'][:90]}" for k, v in props.items() if v.get("description"))
            rets = ", ".join(d.get("response", {}).get("properties", {}))
            out.append(f"- {d['name']}({ps}): {d['description'].split('Tool description: ')[-1][:300]}"
                       + (f" | params: {notes}" if notes else "") + (f" | returns: {rets}" if rets else ""))
    return "\n".join(out)


HIDDEN = {"ChatLinkAPI": ("generated_ids",)}     # set-typed internal state: never shown to or set by the writer


@functools.lru_cache(None)
def routes():
    """TravelAPI only prices the routes in its fixed table; anything else errors, so the writer must see them."""
    from bfcl_eval.eval_checker.multi_turn_eval.func_source_code.travel_booking import TravelAPI
    t = TravelAPI(); t._load_scenario({}); ap = t.list_all_airports(); out = []
    for a in ap:
        for b in ap:
            try: t.get_flight_cost(a, b, "2026-01-01", "economy"); out.append(f"{a}->{b}")
            except Exception: pass
    return ", ".join(out)


def formats(classes):
    pool = json.loads((ROOT / "data/eval/pool_v0.json").read_text())["items"]
    out = []
    for c in classes:
        st = {k: v for k, v in R.default_state(c).items() if k not in HIDDEN.get(c, ())}
        s = f"{c} default: {json.dumps(st, default=list)}"
        if c == "TripDeskAPI":
            s += (f"\nTripDeskAPI flights exist ONLY on these routes (origin->destination): {routes()}. "
                  "Airport codes are only these; nearest_airport by city knows only a few cities.")
        pid, orig = EXAMPLE_PARENT[c]
        if pid: s += f"\n{c} example of a non-default start state: {json.dumps(pool[pid]['entry']['initial_config'][orig])[:1500]}"
        out.append(s)
    return "\n".join(out)


def gold_ok(task):
    """Gold runs turn by turn on the renamed apps with no error result; >= 2 turns change state; BFCL's checker accepts gold vs gold."""
    R.register()
    from bfcl_eval.eval_checker.multi_turn_eval.multi_turn_utils import execute_multi_turn_func_call
    from .bfcl_bridge import MODEL_NAME, multi_turn_checker, quiet
    tid = f"{task['task_id']}val{random.randrange(1 << 20)}"; changed = 0
    snap = lambda inst: json.dumps({k: {a: v for a, v in vars(i).items() if not a.startswith("_")} for k, i in inst.items()}, sort_keys=True, default=str)
    fresh = {}
    for c in task["classes"]:
        i = getattr(R, c)(); i._load_scenario(copy.deepcopy(task["initial_config"].get(c, {}))); fresh[c] = i
    prev = snap(fresh)
    if not all(task["gold"]): return False, "empty gold turn"
    # every (key, value) known so far, oldest first: the start state, then each result; gold with <<key>> filled in
    returned, resolved = list(_items(copy.deepcopy(task["initial_config"]))), []
    for t, calls in enumerate(task["gold"]):
        resolved.append([])
        for call in calls:
            call = fill_refs(call, returned)
            res, inst = execute_multi_turn_func_call([call], task["initial_config"], task["classes"], "valgold", tid)
            bad = [r for r in res if r.startswith("Error during execution") or '"error"' in r[:40]]
            if bad: return False, f"turn {t}: {bad[0][:160]}"
            resolved[-1].append(call); returned += list(_items(_parse(res[0])))
        s = snap(inst)
        changed += s != prev; prev = s
    task["gold_raw"], task["gold"] = task["gold"], resolved
    if changed < 2: return False, f"only {changed} turns change state"
    e = entry_of(task, "chk")
    with quiet(): r = multi_turn_checker([[g] for g in task["gold"]], task["gold"], e, "multi_turn_base", MODEL_NAME + "_self")
    return bool(r["valid"]), "" if r["valid"] else f"self-check: {r.get('error_type')}"


def _parse(r):
    try: return json.loads(r)
    except Exception:
        try:
            import ast; return ast.literal_eval(r)
        except Exception: return r


def _items(x):
    if isinstance(x, dict):
        for k, v in x.items():
            yield k, v
            yield from _items(v)
    elif isinstance(x, list):
        for v in x: yield from _items(v)


def fill_refs(call, returned):
    """Replace <<key>> (quoted or not) with repr of the most recent returned value of key; KeyError if none was returned."""
    def sub(m):
        k = m.group(1) or m.group(2) or m.group(3)
        alias = {new: old for spec in R.APPS.values() for _, pm in spec[4].values() for old, new in pm.items()}
        vals = [v for kk, v in returned if kk == k] or [v for kk, v in returned if kk == alias.get(k)]
        if not vals: raise KeyError(f"<<{k}>> before any call returned it")
        return repr(vals[-1])
    return re.sub(r"'<<(\w+)>>'|\"<<(\w+)>>\"|<<(\w+)>>", sub, call)


def entry_of(task, attempt):
    from .bfcl_bridge import prep_functions
    docs = [d for c in task["classes"] for d in R.docs(c)]
    return {"id": f"{task['task_id']}a{attempt}", "question": [[{"role": "user", "content": t}] for t in task["turns"]],
            "initial_config": copy.deepcopy(task["initial_config"]), "involved_classes": list(task["classes"]),
            "function": prep_functions(docs, "multi_turn_base")}


def write_one(idx, seed, combos=COMBOS):
    rng = random.Random(seed)
    classes = rng.choice(combos); n_turns = rng.choice([3, 3, 4, 4]); t1, t2 = rng.sample(TRAPS, 2)
    parent = rng.choice([p for p in PARENTS])
    prompt = WRITER.format(tools=tool_listing(classes), formats=formats(classes), n_turns=n_turns, trap1=t1, trap2=t2,
                           theme=rng.choice(THEMES))
    r = chat([{"role": "user", "content": prompt}], reasoning=False, temperature=0.9, max_tokens=6000, json_mode=True)
    spec = extract_json(r["content"])
    assert set(spec["initial_config"]) <= set(classes) and len(spec["turns"]) == len(spec["gold"]), "bad shape"
    for c, keys in HIDDEN.items():
        for k in keys: spec["initial_config"].get(c, {}).pop(k, None)
    return {"task_id": f"multi_turn_base_ma{idx}", "type": "C", "category": "multi_turn_base", "classes": classes,
            "initial_config": spec["initial_config"], "turns": spec["turns"], "gold": spec["gold"],
            "twin_of": [parent], "parent_failure": PARENTS[parent], "traps": [t1, t2]}


def cmd_write(a):
    from .leakcheck import check
    DIR.mkdir(parents=True, exist_ok=True); out = DIR / "tasks.jsonl"
    have = read_jsonl(out); start = len(have)
    # --classes: rebalance one app combination (TripDesk pairs exceed the 10,240-token row limit, so TripDesk needs solo tasks)
    ok_now = sum(x["valid"] and (not a.classes or x["classes"] == a.classes.split(",")) for x in have)
    need = max(0, a.n - ok_now)
    print(f"[mtapps:write] {ok_now} valid so far; writing about {need} more (attempts budget {int(need * 1.6) + 2})", file=sys.stderr)

    def one(i):
        t0 = time.time()
        try:
            t = write_one(i, 682_000 + i, [a.classes.split(",")] if a.classes else COMBOS)
            ok, why = gold_ok(t)
            if ok:
                clean, reasons, sim = check([], " ".join(t["turns"]))
                t["max_tfidf"] = round(sim, 3)
                if not clean: ok, why = False, f"leak: {reasons[:2]}"
        except Exception as e:
            t, ok, why = {"task_id": f"multi_turn_base_ma{i}"}, False, f"{type(e).__name__}: {str(e)[:200]}"
        append_jsonl(out, {**t, "valid": ok, "why": why, "seconds": round(time.time() - t0, 1)})
        return ok
    good = 0
    with ThreadPoolExecutor(a.workers) as ex:
        for k, ok in enumerate(ex.map(one, range(start, start + int(need * 1.6) + 2)), 1):
            good += ok
            if k % 10 == 0: print(f"[mtapps:write] {k} written, {good} valid, cost=${COST['usd']:.3f}", file=sys.stderr)
    print(f"[mtapps:write] done: {ok_now + good} valid tasks", file=sys.stderr)


def tasks():
    seen, out = set(), []
    for x in read_jsonl(DIR / "tasks.jsonl"):
        if x["valid"] and x["task_id"] not in seen: seen.add(x["task_id"]); out.append(x)
    return out


def cmd_teach(a):
    from .bfcl_bridge import rollout_multi, verify_multi_turn, batched_dependency
    from .twins import _per_turn, _thoughts
    R.register()
    common.REASONING[TEACHER_MODEL] = {"effort": "medium"}
    temps = [0.6, 0.9, 1.0]; out = DIR / "teach.jsonl"
    done = collections.defaultdict(list)
    for x in read_jsonl(out): done[x["task_id"]].append(x)
    only = set(filter(None, a.ids.split(",")))
    jobs = [(t, len(done[t["task_id"]])) for t in tasks() if (not only or t["task_id"] in only)
            and not any(x["valid"] for x in done[t["task_id"]]) and len(done[t["task_id"]]) < len(temps)]
    print(f"[mtapps:teach] {len(jobs)} tasks to solve", file=sys.stderr)

    def one(job):
        t, k0 = job
        for k in range(k0, len(temps)):
            t0 = time.time()
            try:
                responses, conv, _ = rollout_multi(entry_of(t, 300 + k), reasoning=True, temperature=temps[k])
                v = verify_multi_turn(responses, entry_of(t, 300 + k), t["gold"])
                if v["valid"]:
                    why = batched_dependency(conv)
                    if why: v = {"valid": False, "why": why}
            except Exception as e:
                v, conv = {"valid": False, "why": f"rollout error {type(e).__name__}: {str(e)[:300]}"}, []
            append_jsonl(out, {"task_id": t["task_id"], "attempt": k, "temp": temps[k], "valid": v["valid"], "why": v["why"],
                               "seconds": round(time.time() - t0, 1), "thought_per_turn": _per_turn(conv), "thoughts": _thoughts(conv),
                               "conversation": conv if v["valid"] else None})
            if v["valid"]: return f"pass@{k + 1}"
        return "fail"
    res = collections.Counter(); t0 = time.time()
    with ThreadPoolExecutor(a.workers) as ex:
        for i, r in enumerate(ex.map(one, jobs), 1):
            res[r] += 1
            if i % 5 == 0 or i == len(jobs):
                print(f"[mtapps:teach] {i}/{len(jobs)} {dict(res)} cost=${COST['usd']:.3f} {time.time() - t0:.0f}s", file=sys.stderr)
    append_jsonl(DIR / "costs.jsonl", {"stage": "teach", "usd": round(COST["usd"], 4), "calls": COST["calls"], "seconds": round(time.time() - t0)})


def cmd_package(a):
    from transformers import AutoTokenizer
    from .package_twins import BASE_TOKENIZER, MAX_TOKENS
    from .render import rows_for
    tok = AutoTokenizer.from_pretrained(BASE_TOKENIZER); tok = getattr(tok, "tokenizer", tok)
    T = {t["task_id"]: t for t in tasks()}
    sol = {}
    for x in read_jsonl(DIR / "teach.jsonl"):
        if x["valid"] and x["task_id"] not in sol and x["task_id"] in T: sol[x["task_id"]] = x
    new = {"call": [], "think": []}; too_long = {}; over_cap = []
    for tid in sorted(sol, key=lambda i: int(i.rsplit("ma", 1)[1])):     # write order
        x = sol[tid]; t = T[tid]
        call, think = rows_for({"id": tid, "type": "C", "category": "multi_turn_base", "conversation": x["conversation"]}, filler=False)
        n = len(tok(think["text"])["input_ids"]) + 1
        if n > MAX_TOKENS: too_long[tid] = n; continue
        meta = {"capability": "multi_turn", "role": "targeted", "teacher": "deepseek_med", "thought_source": "deepseek_med",
                "thought_per_turn": x["thought_per_turn"], "n_tokens": n, "apps": t["classes"], "twin_of": t["twin_of"]}
        new["call"].append({**call, **meta}); new["think"].append({**think, **meta})
    # cap: until max_rows remain, drop the row whose least-covered app is best covered (latest first on ties), so per-app
    # coverage evens out (TripDesk pairs are all too long, so TripDesk rows are the scarce ones)
    while a.max_rows and len(new["think"]) > a.max_rows:
        per_app = collections.Counter(c for r in new["think"] for c in r["apps"])
        k = max(range(len(new["think"])), key=lambda i: (min(per_app[c] for c in new["think"][i]["apps"]), i))
        over_cap.append(new["think"][k]["id"]); del new["think"][k]; del new["call"][k]
    n = len(new["think"]); name = f"sft_mtapps{n}_deepseek_med"; d = OUT / name
    d.mkdir(parents=True, exist_ok=True)
    for v, rows in new.items(): (d / f"sft_{v}.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))
    slug = f"cs682-train-mtapps{n}-deepseek-med"
    (d / "dataset-metadata.json").write_text(json.dumps({
        "title": slug, "id": f"{a.kaggle_user}/{slug}", "licenses": [{"name": "CC-BY-SA-4.0"}],
        "subtitle": f"{n} multi-turn rows on renamed copies of 4 BFCL apps",
        "description": "CS682 app-split experiment. Multi-turn tasks on renamed copies of BFCL's MessageAPI, TicketAPI, TradingBot and "
                       "TravelAPI (same behaviour, new tool and parameter names), solved by DeepSeek V4.1 Flash (medium). "
                       "sft_think.jsonl / sft_call.jsonl, Gemma 4 chat template. Train with --types ABCD."}, indent=1))
    c = collections.Counter(f"{r['capability']}/{r['role']}" for r in new["think"])
    man = {"targeted_shared": sorted(r["id"] for r in new["think"]), "anchors": [], "teachers": ["deepseek_med"],
           "max_tokens": MAX_TOKENS, "left_out_too_long": too_long, "left_out_unsolved": sorted(set(T) - set(sol)),
           "left_out_over_cap": over_cap, "max_rows": a.max_rows,
           "apps_trained": TRAINED, "apps_held_out": list(R.HELD_OUT),
           "sets": {"deepseek_med": {"dir": str(d.relative_to(ROOT)), "slug": slug, "rows": n,
                                     "by_capability_role": dict(sorted(c.items())), "max_tokens": max(r["n_tokens"] for r in new["think"])}}}
    (OUT / f"{name}_manifest.json").write_text(json.dumps(man, indent=1))
    print(json.dumps({k: man[k] for k in ("left_out_too_long", "sets")}, indent=1), "\nunsolved:", len(man["left_out_unsolved"]))


def cmd_suite(_):
    """The 82 eval_set_v1 + dev_v1 multi_turn_base items (already run for base and placebo), grouped by their apps. Ids are
    written to data/eval only (never printed or quoted in docs)."""
    from bfcl_eval.utils import load_dataset_entry
    A = json.loads((ROOT / "data/eval/assignment_v1.json").read_text())["assigned_to"]
    P = json.loads((ROOT / "data/eval/pool_v0.json").read_text())["items"]
    orig_trained = {R.ORIGINAL[c] for c in TRAINED}
    ids, groups = {"multi_turn_base": []}, {}
    for e in load_dataset_entry("multi_turn_base"):
        if A.get(e["id"]) not in ("eval_set_v1", "dev_v1"): continue
        s = set(e["involved_classes"])
        g = "trained" if s <= orig_trained else ("held_out" if not s & orig_trained else "mixed")
        ids["multi_turn_base"].append({"bfcl_id": e["id"], "label": "right" if P[e["id"]]["labels"]["base_think_correct"] else "wrong",
                                         "group": g, "split": A[e["id"]]})
        groups[e["id"]] = g
    suite = {"name": "mt_apps_v1", "frozen": "2026-12-02", "n": len(groups),
             "use": "App-split experiment: eval_set_v1 + dev_v1 multi_turn_base items grouped by trained / held-out / mixed apps. "
                    "Counts as a further eval_set_v1 look (multi-turn only).",
             "per_capability_stratum": {"multi_turn_base": len(groups)}, "groups": dict(collections.Counter(groups.values())),
             "apps_trained": sorted(orig_trained), "ids": ids}
    (ROOT / "data/eval/mt_apps_v1.json").write_text(json.dumps(suite, indent=1))
    print("data/eval/mt_apps_v1.json", suite["n"], suite["groups"])


# ----------------------------------------------------------------------------- E10/E11 (2026-12-08): the student's own rows
# `student --mode base`: the base student solves a task unaided (T 0.7). A pass is an ANCHOR row (its own thinking and calls).
# `student --mode hint`: each user turn carries the gold calls as a hidden reference; the student thinks in its own words toward
# them. A pass, with the reference removed from the row and no thought mentioning it, is an OWN-VOICE row: teacher-verified
# calls, student thinking. Output: data/train/mtapps_v1/student.jsonl (append-only, resumable per task and mode).
HINT = ("\n\n[Reference for this request, hidden from the user: the correct calls, in order, are {calls}. A value written <<key>> "
        "is the one an earlier tool result returned under that key; read it from that result. Think it through in your own words "
        "and never mention this reference.]")
LEAK = re.compile(r"\breference\b(?!\s*(?:id|number|code|no\.?)\b)|\bhint\b|hidden from the user|correct calls|one step at a time|returned under that key", re.I)


def student_sets():
    man = json.loads((OUT / "sft_mtapps105_deepseek_med_manifest.json").read_text())
    t105 = set(man["targeted_shared"])
    return {"teacher105": sorted(t105), "rest": sorted(t["task_id"] for t in tasks() if t["task_id"] not in t105),
            "all": sorted(t["task_id"] for t in tasks()),
            # E11 retry (2026-12-09): teacher tasks with no usable student pass yet, base or hinted
            "uncovered": sorted(i for i in t105 if not ({(i, "base"), (i, "hint")} & set(student_rows())))}


def student_one(t, mode, attempt, temp):
    from .bfcl_bridge import rollout_multi, verify_multi_turn, batched_dependency
    e = entry_of(t, 500 + attempt)
    hints = []
    if mode == "hint":
        for i, calls in enumerate(t.get("gold_raw") or t["gold"]):
            h = HINT.format(calls="; ".join(calls)); hints.append(h)
            e["question"][i][0]["content"] += h
    t0 = time.time()
    try:
        responses, conv, _ = rollout_multi(e, reasoning=True, temperature=temp, model=common.STUDENT_MODEL)
        v = verify_multi_turn(responses, e, t["gold"])
        if v["valid"]:
            why = batched_dependency(conv)
            if why: v = {"valid": False, "why": why}
    except Exception as ex:
        if "student server failed" in str(ex): raise
        v, conv = {"valid": False, "why": f"rollout error {type(ex).__name__}: {str(ex)[:300]}"}, []
    for m in conv:
        for h in hints:
            if m["role"] == "user" and h in m["content"]: m["content"] = m["content"].replace(h, "")
    leaked = [m["reasoning"][:200] for m in conv if m["role"] == "assistant" and LEAK.search(m.get("reasoning") or "")]
    keep = v["valid"]
    if v["valid"] and leaked and mode == "hint": v = {"valid": False, "why": f"thought mentions the reference: {leaked[0]!r}"}
    asst = [m for m in conv if m["role"] == "assistant"]
    return {"task_id": t["task_id"], "mode": mode, "attempt": attempt, "temp": temp, "valid": v["valid"], "why": v["why"],
            "seconds": round(time.time() - t0, 1), "steps": len(asst),
            "empty_steps": sum(1 for m in asst if not m["content"].strip()),
            "thoughts": [len(m.get("reasoning") or "") for m in asst], "conversation": conv if keep else None}


def cmd_student(a):
    R.register()
    out = Path(a.out) if a.out else DIR / "student.jsonl"
    T = {t["task_id"]: t for t in tasks()}
    ids = list(filter(None, a.ids.split(","))) or student_sets()[a.set]
    k, n = map(int, a.shard.split("/"))
    ids = ids[k::n]
    files = sorted(set(DIR.glob("student*.jsonl")) | ({out} if out.exists() else set()))
    done = collections.Counter((x["task_id"], x["mode"]) for p in files for x in read_jsonl(p))   # attempt k uses seed 500+k
    ok = set(student_rows()) | {(x["task_id"], x["mode"]) for x in (read_jsonl(out) if out.exists() else []) if x["valid"]}
    jobs = [i for i in ids if (i, a.mode) not in ok and done[(i, a.mode)] < a.tries]
    print(f"[mtapps:student] {a.mode} on {len(jobs)} of {len(ids)} tasks ({a.set}, shard {a.shard}) -> {out}", file=sys.stderr)
    res = collections.Counter(); t0 = time.time()
    for j, i in enumerate(jobs, 1):
        while done[(i, a.mode)] < a.tries:
            r = student_one(T[i], a.mode, done[(i, a.mode)], a.temp)
            append_jsonl(out, r); done[(i, a.mode)] += 1
            if r["valid"]: break
        res["pass" if r["valid"] else "fail"] += 1
        print(f"[mtapps:student] {j}/{len(jobs)} {i} {'PASS' if r['valid'] else 'fail'} {r['seconds']}s {dict(res)} "
              f"{time.time() - t0:.0f}s | {r['why'][:90]}", file=sys.stderr, flush=True)


LONG_THOUGHT = 6000   # chars; a step this long (or a thought that never closed) is not a habit to teach


def student_rows():
    """Passing student rollouts by (task_id, mode), first pass per pair, from student.jsonl and any downloaded Kaggle shards."""
    best = {}
    for p in sorted(DIR.glob("student*.jsonl")):
        for x in read_jsonl(p):
            # an unhinted run has nothing to leak: the first runs rejected base passes whose thought merely said "reference"
            # hinted runs: re-check with the current LEAK ("reference ID 12446" in a task is not a leak)
            leak_only = x["why"].startswith("thought mentions the reference") and x.get("conversation")
            ok = x["valid"] or (leak_only and (x["mode"] == "base" or not any(
                LEAK.search(m.get("reasoning") or "") for m in x["conversation"] if m["role"] == "assistant")))
            if ok and x.get("conversation") and (x["task_id"], x["mode"]) not in best: best[(x["task_id"], x["mode"])] = x
    return best


def cmd_package_student(a):
    """E10 = E9's 105 teacher rows + anchors (the base's own unaided passes on the OTHER written tasks).
    E11 = the same 105 tasks in the student's own voice (an unaided pass, else a hinted pass; tasks with neither are left out)
          + the same anchors. No teacher thinking in E11."""
    from transformers import AutoTokenizer
    from .package_twins import BASE_TOKENIZER, MAX_TOKENS
    from .render import rows_for
    tok = AutoTokenizer.from_pretrained(BASE_TOKENIZER); tok = getattr(tok, "tokenizer", tok)
    T = {t["task_id"]: t for t in tasks()}; S = student_sets(); P = student_rows()
    teacher = {json.loads(l)["id"]: json.loads(l) for l in open(OUT / "sft_mtapps105_deepseek_med/sft_think.jsonl")}
    teacher_call = {json.loads(l)["id"]: json.loads(l) for l in open(OUT / "sft_mtapps105_deepseek_med/sft_call.jsonl")}
    left = collections.Counter()

    def row(x, role, source):
        asst = [m for m in x["conversation"] if m["role"] == "assistant"]
        if any(len(m.get("reasoning") or "") > LONG_THOUGHT for m in asst): left[f"{role}: thought over {LONG_THOUGHT} chars"] += 1; return None
        call, think = rows_for({"id": x["task_id"], "type": "C", "category": "multi_turn_base", "conversation": x["conversation"]}, filler=False)
        n = len(tok(think["text"])["input_ids"]) + 1
        if n > MAX_TOKENS: left[f"{role}: over {MAX_TOKENS} tokens"] += 1; return None
        th = [len(m.get("reasoning") or "") for m in asst if m.get("reasoning")]
        meta = {"capability": "multi_turn", "role": role, "teacher": source, "thought_source": "base", "n_tokens": n,
                "thought_per_turn": int(__import__("statistics").median(th)) if th else 0, "apps": T[x["task_id"]]["classes"],
                "twin_of": T[x["task_id"]]["twin_of"], "student_mode": x["mode"], "student_temp": x["temp"]}
        return {**call, **meta}, {**think, **meta}

    anchors = [r for i in S["rest"] if (i, "base") in P for r in [row(P[(i, "base")], "anchor", "base")] if r]
    own = []
    for i in S["teacher105"]:
        x = P.get((i, "base")) or P.get((i, "hint"))
        r = row(x, "own_voice", "base" if x["mode"] == "base" else "base_hint") if x else None
        if r: own.append(r)
        elif not x: left["own_voice: no student pass"] += 1
    # E10's anchor dose: the rest set alone gave 11 rows that fit (2026-12-09), against 105 teacher rows. The base's unaided
    # passes on the teacher's own tasks are anchors too (E6 twins also pair a parent with its base trace), so E10 takes both.
    # E11 already holds those passes as own-voice rows, so it takes only the rest-set anchors (no row twice).
    t105_anchors = [tuple({**d, "id": d["id"] + "__base"} for d in r)   # same task as a teacher row: keep ids unique
                    for i in S["teacher105"] if (i, "base") in P for r in [row(P[(i, "base")], "anchor", "base")] if r]
    sets = {"anchors": [(teacher_call[i], teacher[i]) for i in S["teacher105"]] + anchors + t105_anchors, "ownvoice": own + anchors}
    for name, rows in sets.items():
        n = len(rows); d = OUT / f"sft_mtapps{n}_{name}"; d.mkdir(parents=True, exist_ok=True)
        for k, v in enumerate(("call", "think")):
            (d / f"sft_{v}.jsonl").write_text("".join(json.dumps(r[k], ensure_ascii=False) + "\n" for r in rows))
        slug = f"cs682-train-mtapps{n}-{name}"
        (d / "dataset-metadata.json").write_text(json.dumps({
            "title": slug, "id": f"{a.kaggle_user}/{slug}", "licenses": [{"name": "CC-BY-SA-4.0"}],
            "subtitle": f"{n} multi-turn rows on renamed BFCL apps ({name})",
            "description": "CS682 E10/E11 (2026-12-08). Multi-turn rows on renamed copies of BFCL's MessageAPI, TicketAPI, TradingBot and "
                           "TravelAPI. anchors = E9's 105 DeepSeek rows + the base student's own passing trajectories on other tasks; "
                           "ownvoice = the same tasks with the student's own thinking (unaided or toward the teacher-verified calls) + the "
                           "same anchors. Gemma 4 chat template."}, indent=1))
        c = collections.Counter(f"{r[1]['capability']}/{r[1]['role']}" for r in rows)
        key = "deepseek_med" if name == "anchors" else "own_voice"
        man = {"targeted_shared": sorted(r[1]["id"] for r in rows if r[1]["role"] != "anchor"),
               "anchors": sorted(r[1]["id"] for r in rows if r[1]["role"] == "anchor"), "teachers": [key], "max_tokens": MAX_TOKENS,
               "left_out": dict(left), "apps_trained": TRAINED, "apps_held_out": list(R.HELD_OUT),
               "sets": {key: {"dir": str(d.relative_to(ROOT)), "slug": slug, "rows": n, "by_capability_role": dict(sorted(c.items())),
                              "max_tokens": max(r[1]["n_tokens"] for r in rows)}}}
        (OUT / f"sft_mtapps{n}_{name}_manifest.json").write_text(json.dumps(man, indent=1))
        print(name, n, dict(c), "->", d, file=sys.stderr)
    print("left out:", dict(left), file=sys.stderr)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=("write", "teach", "package", "suite", "student", "package-student"))
    ap.add_argument("--mode", choices=("base", "hint"), default="base", help="student: unaided (anchor) or with the gold calls as a reference")
    ap.add_argument("--set", choices=("teacher105", "rest", "all", "uncovered"), default="rest", help="student: which tasks")
    ap.add_argument("--shard", default="0/1", help="student: k/n, every n-th task from k (parallel servers)")
    ap.add_argument("--temp", type=float, default=0.7)
    ap.add_argument("--tries", type=int, default=1)
    ap.add_argument("--out", default="", help="student: output jsonl (default data/train/mtapps_v1/student.jsonl)")
    ap.add_argument("--n", type=int, default=140)
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--kaggle-user", default="zavcodes", help="package-student: pass langzhelu")
    ap.add_argument("--max-rows", type=int, default=105, help="package: cap rows (105 = E6's multi-turn block); 0 = no cap")
    ap.add_argument("--classes", default="", help="write: only this app combination, e.g. TripDeskAPI")
    ap.add_argument("--ids", default="", help="teach: only these task ids (comma-separated), for a smoke test")
    a = ap.parse_args()
    {"write": cmd_write, "teach": cmd_teach, "package": cmd_package, "suite": cmd_suite, "student": cmd_student,
     "package-student": cmd_package_student}[a.cmd](a)


if __name__ == "__main__":
    main()
