"""Failure taxonomy of the base run (Gemma 4 E2B Q4 GGUF, prompt mode, greedy) over ALL wrong cases,
plus the strategy map that links each failure type to a training-trajectory strategy.

Usage (repo root):
  uv run python src/report/failure_taxonomy.py          # writes the JSON and the HTML page
  uv run python src/report/failure_taxonomy.py --no-page

Reads only:
  data/results/testset_labels_e2b_q4/labels.jsonl                      (which ids are wrong; 2123 rows)
  data/results/testset_labels_e2b_q4/raw/score/**/*_score.json         (checker verdict per wrong case)
  data/results/testset_labels_e2b_q4/raw/result/**/*_result.json       (multi-turn steps, memory final session)
  .../agentic/memory/kv/memory_snapshot/<scenario>_final.json      (what memory the final question sees)
  data/eval_sets/eval_ids_v4_1003_w70.json                        (frozen 70/30 test set, read-only)
  docs/pages/base_model_acceptance.json                                 (per-category totals, cross-check)
Writes:
  data/results/testset_labels_e2b_q4/failure_taxonomy.json
  docs/pages/failure_taxonomy_and_strategies.html

Every wrong case gets exactly ONE failure type, decided by the first matching rule in RULES order
(the rule text is stored in the JSON). Cases that match no rule go to 'other'.
"""
import argparse, collections, datetime, html, json, pathlib, re, subprocess, sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
RUN = ROOT / "data/results/testset_labels_e2b_q4"
SCORE = RUN / "raw/score/cs682-e2b-q4-prompt"
RESULT = RUN / "raw/result/cs682-e2b-q4-prompt"
MEM = RESULT / "agentic/memory/kv"
OUT_JSON = RUN / "failure_taxonomy.json"
OUT_HTML = ROOT / "docs/pages/failure_taxonomy_and_strategies.html"
TESTSET = ROOT / "data/eval_sets/eval_ids_v4_1003_w70.json"
ACC = ROOT / "docs/pages/base_model_acceptance.json"

CATS = ["simple_python", "multiple", "parallel", "parallel_multiple", "irrelevance", "live_simple",
        "live_multiple", "live_parallel", "live_parallel_multiple", "live_irrelevance", "live_relevance",
        "multi_turn_base", "memory_kv"]

# ---------------------------------------------------------------- failure types (order = display order)
# group, label, checker error_type(s) it refines, and the rule that assigns it.
TYPES = {
    # --- output format
    "multi_list_format": ("format", "Several [..] lists instead of one",
        "ast_decoder:decoder_failed",
        "Decoder failed AND the raw output has a call list closed by ')]' followed by another call "
        "(next line or ', ['), i.e. one [..] list per call instead of one list for all calls."),
    "malformed_call_syntax": ("format", "Malformed call syntax",
        "ast_decoder:decoder_failed",
        "Decoder failed, output starts with a call but is not valid Python call syntax "
        "(mismatched brackets, quoted kwarg names, reserved word 'from=', lambda, raw \\u escapes, '<<function>>' prefix)."),
    "prose_instead_of_call": ("relevance", "Prose instead of a needed call",
        "ast_decoder:decoder_failed, relevance_error:decoder_failed",
        "Decoder failed and the output does not start with '[': the model answered in text "
        "(refusal / clarification question) although a tool fits."),
    "forced_call_irrelevance": ("relevance", "Forced call when no tool fits",
        "irrelevance_error:decoder_success",
        "Irrelevance item and the output decodes to a call: the model called the nearest tool."),
    # --- function choice / call count
    "wrong_function": ("selection", "Wrong function chosen",
        "simple_function_checker:wrong_func_name (also as parallel sub-error)",
        "Checker says the gold function name is not in the output."),
    "too_few_calls": ("selection", "Too few calls (merged or dropped)",
        "parallel_function_checker_no_order:wrong_count",
        "Decoded call count < gold call count (values packed into one call, or a requested call dropped)."),
    "too_many_calls": ("selection", "Too many calls",
        "parallel_function_checker_no_order:wrong_count",
        "Decoded call count > gold call count."),
    # --- arguments
    "missing_param": ("arguments", "Missing parameter",
        "simple_function_checker:missing_optional/missing_required, value_error:dict_key",
        "A parameter (or dict key) the gold requires is absent."),
    "unrequested_param": ("arguments", "Extra/unrequested parameter value",
        "value_error:string/others",
        "The gold accepts only an empty/default value ('', None, 'N/A') but the model filled the parameter "
        "with a value the user never gave."),
    "type_slip": ("arguments", "Type slip ('true' string, int for float, None)",
        "type_error:*, value_error:others",
        "Checker type error, or a value error where the model value equals the gold after str() "
        "(e.g. 'True' vs True, '2' vs 2)."),
    "date_year_slip": ("arguments", "Date with wrong year",
        "value_error:string",
        "Model and gold are both YYYY-MM-DD dates with the same month and day but a different year "
        "(the model guesses the current year)."),
    "value_surface_form": ("arguments", "Value surface-form slip (same entity)",
        "value_error:string, value_error:list/tuple",
        "String/list value wrong, but model and gold share a word token or one contains the other after "
        "lower-casing and stripping punctuation ('human cell' vs 'human', 'London, England' vs 'London, UK')."),
    "value_wrong": ("arguments", "Wrong value (different entity/number)",
        "value_error:*",
        "Any remaining value error: different entity, number, date, unit or percent scale (7.0 vs 0.07)."),
    # --- memory
    "mem_no_search_fact_in_archival": ("memory", "No archival search; fact WAS stored",
        "agentic:answer_not_found",
        "Final session made no tool call, and an accepted answer string occurs in the scenario's final "
        "ARCHIVAL memory (so one key search would have found it)."),
    "mem_core_misread": ("memory", "Fact in core memory, still wrong",
        "agentic:answer_not_found",
        "No search, the accepted answer occurs in CORE memory (pasted in the prompt), and the answer is still wrong."),
    "mem_fact_never_stored": ("memory", "Fact never stored (store sessions failed)",
        "agentic:answer_not_found",
        "No accepted answer string occurs anywhere in the final memory snapshot: the earlier sessions never "
        "saved it, so no search could help."),
    "mem_searched_still_wrong": ("memory", "Searched, still wrong",
        "agentic:answer_not_found",
        "The final session did call a memory tool but the answer is wrong."),
    # --- multi-turn
    "mt_empty_turn_multi_list": ("multi_turn", "Empty turn: one-list-per-line output",
        "multi_turn:empty_turn_model_response",
        "The empty turn's first step is a multi-list output ([a()]\\n[b()]) that failed to decode, so the turn ended with no calls."),
    "mt_empty_turn_asks_user": ("multi_turn", "Empty turn: asks user / refuses instead of looking up",
        "multi_turn:empty_turn_model_response",
        "The empty turn's first step is prose (asks for an ID/price/date the tools could fetch, or refuses)."),
    "mt_empty_turn_malformed": ("multi_turn", "Empty turn: malformed call",
        "multi_turn:empty_turn_model_response",
        "The empty turn's first step starts with '[' but is not decodable (prose+call mix, broken syntax)."),
    "mt_step_limit_loop": ("multi_turn", "Hit 20-step limit (repeat loop)",
        "multi_turn:force_terminated",
        "Force-terminated at the step limit; the JSON records how often the most-repeated call was repeated."),
    "mt_state_mismatch": ("multi_turn", "Final env state differs from gold",
        "multi_turn:instance_state_mismatch",
        "All turns produced calls but the executed environment state differs from the gold run."),
    "mt_exec_response_mismatch": ("multi_turn", "Missing/wrong execution results",
        "multi_turn:execution_response_mismatch",
        "Env state OK but a gold call's execution result is missing from the model's results (skipped or wrong read call)."),
    "other": ("other", "Other / unclassified", "-", "No rule matched."),
}
GROUPS = ["format", "relevance", "selection", "arguments", "memory", "multi_turn", "other"]

MULTI_LIST = re.compile(r"\)\]\s*(\n\s*,?\s*\[?[A-Za-z_]|,\s*\[[A-Za-z_])")


def jl(p):
    return [json.loads(l) for l in open(p) if l.strip()]


def norm(s):
    s = str(s).lower()
    s = re.sub(r"[^\w\s]", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def parse_value_error(msg):
    """'Invalid value for parameter 'x': <model>. Expected one of [<gold>]...' -> (model_repr, gold_list_repr)."""
    m = re.match(r"Invalid value for parameter '[^']*': (.*)\. Expected one of (\[.*\])\.?", msg, re.S)
    return (m.group(1), m.group(2)) if m else (None, None)


def literal(s):
    import ast
    try:
        return ast.literal_eval(s)
    except Exception:
        return s


def classify_value(sub_type, msg):
    """Refine a value_error:* / type_error:* message into one argument-level failure type."""
    if sub_type.startswith("type_error"):
        return "type_slip"
    if sub_type == "value_error:dict_key":
        return "missing_param"
    mv, gv = parse_value_error(msg)
    if mv is None:
        return "value_wrong"
    model, gold = literal(mv), literal(gv)
    gold = gold if isinstance(gold, list) else [gold]
    if all(g in ("", None, "N/A") for g in gold):
        return "unrequested_param"
    if any(str(model).strip("'\"").lower() == str(g).lower() for g in gold if g not in ("", None)):
        return "type_slip"
    ms = model if isinstance(model, str) else json.dumps(model)
    d = re.fullmatch(r"(\d{4})-(\d\d-\d\d)", str(model))
    for g in gold:
        gd = re.fullmatch(r"(\d{4})-(\d\d-\d\d)", str(g))
        if d and gd and d.group(2) == gd.group(2) and d.group(1) != gd.group(1):
            return "date_year_slip"
    if isinstance(model, (str, list)):
        mt = set(norm(ms).split())
        for g in gold:
            if g in ("", None):
                continue
            gs = norm(g if isinstance(g, str) else json.dumps(g))
            if not gs:
                continue
            if gs in norm(ms) or norm(ms) in gs or (mt & {t for t in gs.split() if len(t) > 1}):
                return "value_surface_form"
    return "value_wrong"


def classify_single(rec):
    et = rec.get("error_type", "")
    err = rec.get("error") or []
    raw = rec.get("model_result_raw", rec.get("model_result", ""))
    raw = raw if isinstance(raw, str) else json.dumps(raw)
    ev = {"checker_error_type": et, "error": str(err[0])[:300] if err else "", "model_output": raw[:400]}
    if et == "irrelevance_error:decoder_success":
        return "forced_call_irrelevance", ev
    if et in ("ast_decoder:decoder_failed", "relevance_error:decoder_failed"):
        s = raw.strip()
        if MULTI_LIST.search(s):
            return "multi_list_format", ev
        if not s.startswith("[") and not s.startswith("<<"):
            return "prose_instead_of_call", ev
        return "malformed_call_syntax", ev
    if et == "parallel_function_checker_no_order:wrong_count":
        n, g = len(rec["model_result_decoded"]), len(rec["possible_answer"])
        ev["calls_model_vs_gold"] = [n, g]
        return ("too_few_calls" if n < g else "too_many_calls"), ev
    if et == "parallel_function_checker_no_order:cannot_find_match":
        sub = next(v for v in err[1].values())
        et, err = sub["sub_error_type"], sub["sub_error"]
        ev["parallel_sub_error_type"] = et
        ev["error"] = str(err[0])[:300]
    if et == "simple_function_checker:wrong_func_name":
        return "wrong_function", ev
    if et.startswith("simple_function_checker:missing"):
        return "missing_param", ev
    if et.startswith(("value_error", "type_error")):
        return classify_value(et, str(err[0])), ev
    return "other", ev


def is_call(step):
    return isinstance(step, str) and bool(re.match(r"\s*\[\s*[A-Za-z_][\w.]*\(", step))


def classify_memory(rec, res, snaps):
    scen = re.search(r"-(\w+)-\d+$", rec["id"]).group(1)
    snap = snaps[scen]
    answers = [norm(a) for a in rec["error"]["details"]["possible_answers"]]
    core = norm(json.dumps(snap.get("core_memory", {}), ensure_ascii=False))
    arch = norm(json.dumps(snap.get("archival_memory", {}), ensure_ascii=False))
    steps = [s for t in res["result"] for s in t]
    called = [s[:120] for s in steps if is_call(s)]
    in_core = any(re.search(rf"\b{re.escape(a)}\b", core) for a in answers if a)
    in_arch = any(re.search(rf"\b{re.escape(a)}\b", arch) for a in answers if a)
    hit = [a for a in answers if a and (re.search(rf"\b{re.escape(a)}\b", core) or re.search(rf"\b{re.escape(a)}\b", arch))]
    # a hit on a short or numeric answer ('1', 'team', '30') can be a coincidence -> 'weak'
    strength = "none" if not hit else ("strong" if any(len(a) >= 5 and not a.replace(" ", "").isdigit() for a in hit) else "weak")
    ev = {"checker_error_type": rec["error"]["error_type"], "answer": rec["error"]["details"]["model_response"][:300],
          "match_strength": strength,
          "accepted": rec["error"]["details"]["possible_answers"], "final_session_calls": called,
          "answer_in_core": in_core, "answer_in_archival": in_arch,
          "snapshot": str((MEM / f"memory_snapshot/{scen}_final.json").relative_to(ROOT))}
    if called:
        return "mem_searched_still_wrong", ev
    if in_core:
        return "mem_core_misread", ev
    if in_arch:
        return "mem_no_search_fact_in_archival", ev
    return "mem_fact_never_stored", ev


def classify_multi_turn(rec, res):
    e = rec["error"]
    et, msg = e["error_type"], e["error_message"]
    turns = res["result"]
    n_ml = sum(1 for t in turns for s in t if isinstance(s, str) and MULTI_LIST.search(s))
    ev = {"checker_error_type": et, "error": str(msg)[:300], "steps_per_turn": [len(t) for t in turns],
          "multi_list_steps": n_ml}
    if et == "multi_turn:empty_turn_model_response":
        k = int(re.search(r"turn (\d+)", str(msg)).group(1))
        first = turns[k][0] if k < len(turns) and turns[k] else ""
        ev["empty_turn"], ev["empty_turn_first_step"] = k, str(first)[:400]
        if MULTI_LIST.search(str(first)):
            return "mt_empty_turn_multi_list", ev
        if not str(first).strip().startswith("["):
            return "mt_empty_turn_asks_user", ev
        return "mt_empty_turn_malformed", ev
    if et == "multi_turn:force_terminated":
        last = turns[-1]
        step, rep = collections.Counter(map(str, last)).most_common(1)[0]
        ev["last_turn_steps"], ev["most_repeated_call"], ev["repeat_count"] = len(last), step[:200], rep
        return "mt_step_limit_loop", ev
    if et == "multi_turn:instance_state_mismatch":
        return "mt_state_mismatch", ev
    if et == "multi_turn:execution_response_mismatch":
        return "mt_exec_response_mismatch", ev
    return "other", ev


def memory_detail(cases):
    """Store side (earlier sessions) and match strength for the recall bucket."""
    pre = jl(MEM / "BFCL_v4_memory_kv_prereq_result.json")
    st = collections.Counter()
    for r in pre:
        for t in r["result"]:
            for s in t:
                if not isinstance(s, str):
                    continue
                st["steps"] += 1
                n_add = len(re.findall(r"(?:archival|core)_memory_(?:add|replace)\(", s))
                if MULTI_LIST.search(s):
                    st["multi_list_steps"] += 1
                    st["memory_writes_lost_to_multi_list"] += n_add
                elif is_call(s):
                    st["memory_writes_ok"] += n_add
                else:
                    st["prose_steps"] += 1
    mem = [c for c in cases if c["category"] == "memory_kv"]
    return {"prereq_sessions": len(pre), "prereq_steps": dict(st),
            "final_session_with_any_tool_call": sum(1 for c in mem if c["evidence"]["final_session_calls"]),
            "match_strength_by_type": {t: dict(collections.Counter(c["evidence"]["match_strength"] for c in mem
                                                                   if c["failure_type"] == t))
                                       for t in sorted({c["failure_type"] for c in mem})},
            "note": "answer-in-memory is a word-boundary string match of an accepted answer in the final snapshot; "
                    "'weak' = only short/numeric answers matched (may be coincidental)."}


def score_files():
    out = {}
    for p in sorted(SCORE.rglob("*_score.json")):
        cat = re.match(r"BFCL_v4_(.+)_score\.json", p.name).group(1)
        rows = jl(p)
        for line, r in enumerate(rows[1:], 2):  # row 1 is the accuracy header
            out[r["id"]] = (cat, p, line, r)
    return out


def result_index(cat):
    acc = json.load(open(ACC))["per_category"]
    return {r["id"]: r for r in jl(ROOT / acc[cat]["result_file"])}


# ---------------------------------------------------------------- strategy map
# Linked to docs/notes/2026-11-18_case-atlas-and-training-factory.md (twins, verifier, ladder, call/think rows)
# and the 11-15 family quotas (simple 80, multiple 100, parallel 150, parallel_multiple 150,
# irrelevance 120, multi-turn 250, memory 150 = 1,000).
STRATEGIES = [
    # key, failure types covered, family (11-15 quota), strategy, verifier rule, proposed rows, in current plan?
    ("S1 single-list format", ["multi_list_format", "mt_empty_turn_multi_list"],
     "parallel + parallel_multiple twins (11-15 quota 150+150); multi-turn steps that need >1 call",
     "Every row with ≥2 calls in one step writes them in ONE list: [f(a=1), g(b=2)]. Include multi-turn steps "
     "that issue 2–3 calls at once.",
     "Reject if the assistant text, stripped, has more than one top-level [..] group or ')]' followed by another call; "
     "ast.parse of the single list must succeed.",
     230, "yes (11-18 doc: 'every training row must put all calls in one list')"),
    ("S2 near-miss irrelevance", ["forced_call_irrelevance"],
     "irrelevance twins (11-15 quota 120)",
     "Same-domain tools with the wrong capability (e.g. a BMI tool for a calorie question); target is a short "
     "no-call reason. Mix 1–8 tools.",
     "Stricter than BFCL: zero parsable calls AND a ≤1-sentence reason naming the missing capability.",
     150, "yes (near-miss tools)"),
    ("S3 search-before-answer", ["mem_no_search_fact_in_archival", "mem_core_misread", "mem_searched_still_wrong"],
     "memory recall twins (11-15 quota 90 recall)",
     "Final-session trajectory = archival_memory_key_search → (retrieve) → answer with the exact stored string; "
     "for core-memory facts, quote the core value verbatim.",
     "Executed against the persona's kv store: at least one archival search before the answer whenever the fact is "
     "not in core memory; answer must contain the planted fact string.",
     80, "yes (search-before-answer)"),
    ("S4 store-every-fact", ["mem_fact_never_stored"],
     "memory store sessions (11-15 quota 60 store)",
     "Prereq-session trajectories that save each new user fact with archival_memory_add(key, value) in one call "
     "list, using the literal value (number, name) the user said.",
     "Executed: after the session, every planted fact string is in the kv store under some key.",
     80, "partly (store sessions planned at 60; the measured store misses (85) are larger than the search misses (57))"),
    ("S5 env-state multi-turn", ["mt_state_mismatch", "mt_exec_response_mismatch"],
     "multi-turn twins on new envs (11-15 quota 250)",
     "3–4-turn tasks on Calendar/Notes/ShoppingCart/SmartHome/Bank/Email; each turn's calls complete the request, "
     "read-only calls are made when the user asks to see something.",
     "Executed: final env state equals the gold run, and every gold read-call result appears in the model's results.",
     130, "yes (executed verification)"),
    ("S6 look-up-don't-ask", ["mt_empty_turn_asks_user", "prose_instead_of_call"],
     "multi-turn twins (inside the 250) + a few single-turn relevance rows",
     "When a needed value (order id, price, airport code) is obtainable via a tool, call that tool instead of asking "
     "the user; ask only when no tool can supply it.",
     "Reject a turn whose first step is prose if a tool in the task spec can return the missing value (spec lists "
     "'fetchable_fields').",
     50, "NO - gap: plan has no rule against asking the user for fetchable info"),
    ("S7 stop-and-recover", ["mt_step_limit_loop"],
     "multi-turn twins with ~15% env errors (11-18 doc)",
     "Show the agent reading a tool error / repeated result and changing action or ending the turn; never repeat an "
     "identical call twice in a row.",
     "Reject if any identical call appears twice consecutively or the turn exceeds 8 steps.",
     70, "partly (env-error recovery planned; no loop/no-repeat rule)"),
    ("S8 exact-value grounding", ["value_surface_form", "value_wrong", "date_year_slip", "unrequested_param"],
     "simple + multiple twins (11-15 quota 80+100), also inside parallel rows",
     "Argument values copied in the form the schema asks (enum member, 'City, ST', ISO date with the year from the "
     "query/system date); leave optional params unset unless the user gave them.",
     "Gold lists every acceptable surface form; reject optional params not grounded in the query; dates must match "
     "the system-prompt date context.",
     120, "partly (gold surface forms planned; date-context and 'leave optional unset' rules missing)"),
    ("S9 typed literals", ["type_slip"],
     "simple + multiple twins (shared with S8)",
     "Booleans as True/False (never 'true'), floats where the schema says float ([12.0, 15.0]), no None for required.",
     "Schema type check stricter than BFCL: Python literal type must equal the declared type, including list items.",
     40, "NO - gap: no explicit type-literal rule in the plan"),
    ("S10 call-count = entity count", ["too_few_calls", "too_many_calls"],
     "parallel + parallel_multiple twins (shared with S1)",
     "One call per requested entity/sub-task; do not pack several entities into a list argument unless the schema "
     "takes a list.",
     "Number of calls equals the number of gold calls (11-15 rule 'call count equals entities in the query').",
     30, "yes (11-15 verifier rule)"),
    ("S11 near-miss distractors", ["wrong_function", "missing_param"],
     "multiple twins (11-15 quota 100) with plausible distractors",
     "2–8 tools with 1–2 near-miss distractors (sub vs add, FindBus vs BuyBusTicket); fill every parameter the "
     "query implies.",
     "AST check: gold function name; all gold-required and query-implied params present.",
     20, "yes (plausible distractors)"),
]


def build(args):
    acc = json.load(open(ACC))
    labels = jl(RUN / "labels.jsonl")
    wrong = [r for r in labels if not r["correct"]]
    scores = score_files()
    snaps = {p.name.split("_final")[0]: json.load(open(p)) for p in (MEM / "memory_snapshot").glob("*_final.json")}
    res_cache = {}
    ts = json.load(open(TESTSET))
    test_wrong = {i["bfcl_id"] for v in ts["ids"].values() for i in v if i["label"] == "wrong"}

    cases = []
    for r in wrong:
        cid, cat = r["id"], r["category"]
        scat, spath, sline, rec = scores[cid]
        assert scat == cat, (cid, scat, cat)
        if cat == "memory_kv" or cat == "multi_turn_base":
            res_cache.setdefault(cat, result_index(cat))
            res = res_cache[cat][cid]
            ftype, ev = (classify_memory(rec, res, snaps) if cat == "memory_kv" else classify_multi_turn(rec, res))
        else:
            ftype, ev = classify_single(rec)
        cases.append({"id": cid, "category": cat, "failure_type": ftype, "group": TYPES[ftype][0],
                      "in_testset": cid in test_wrong, "score_file": str(spath.relative_to(ROOT)), "score_line": sline,
                      "result_file": acc["per_category"][cat]["result_file"], "evidence": ev,
                      "show": f"python src/report/show_case.py {cid}"})

    # ---- tallies
    def tally(cs):
        by_cat = {c: collections.Counter(x["failure_type"] for x in cs if x["category"] == c) for c in CATS}
        by_type = collections.Counter(x["failure_type"] for x in cs)
        return by_cat, by_type
    all_cat, all_type = tally(cases)
    tcases = [c for c in cases if c["in_testset"]]
    t_cat, t_type = tally(tcases)

    # ---- checks
    checks = {}
    for c in CATS:
        want = acc["per_category"][c]["wrong"]
        got = sum(all_cat[c].values())
        checks[c] = {"acceptance_wrong": want, "taxonomy_wrong": got, "ok": want == got}
        tw = ts["composition"][c]["test_wrong"]
        checks[c].update({"testset_wrong": tw, "taxonomy_testset_wrong": sum(t_cat[c].values())})
        checks[c]["ok"] &= tw == sum(t_cat[c].values())
    assert len(cases) == acc["run"]["wrong"] == 761, len(cases)
    assert len(tcases) == len(test_wrong) == 702, (len(tcases), len(test_wrong))
    assert all(v["ok"] for v in checks.values()), checks

    n_test = sum(len(v) for v in ts["ids"].values())
    # cross-cutting: multi-list output anywhere in a wrong case (incl. multi-turn steps)
    ml_any = [c["id"] for c in cases if c["failure_type"] in ("multi_list_format", "mt_empty_turn_multi_list")
              or c["evidence"].get("multi_list_steps", 0) > 0]

    # ---- examples: first test-set case of each type (stable order), else first overall
    examples = {}
    for t in TYPES:
        pool = [c for c in cases if c["failure_type"] == t]
        if pool:
            # prefer test-set cases; for memory prefer a strong string match, for loops the longest repeat
            pool.sort(key=lambda c: (not c["in_testset"], c["evidence"].get("match_strength") == "weak",
                                     -c["evidence"].get("repeat_count", 0)))
            examples[t] = pool[0]["id"]

    # ---- strategy map with numbers
    smap = []
    for key, types, family, strat, verifier, rows, covered in STRATEGIES:
        n_all = sum(all_type[t] for t in types)
        n_test_ = sum(t_type[t] for t in types)
        smap.append({"strategy": key, "failure_types": types, "family": family, "trajectory": strat,
                     "verifier": verifier, "proposed_rows": rows, "in_current_plan": covered,
                     "wrong_all": n_all, "wrong_testset": n_test_,
                     "testset_share": round(n_test_ / n_test, 4),
                     "test_wrong_per_100_rows": round(100 * n_test_ / rows, 1)})
    assert sum(s["proposed_rows"] for s in smap) == 1000
    covered_types = {t for s in STRATEGIES for t in s[1]}
    uncovered = [t for t in TYPES if t not in covered_types and all_type[t]]
    smap_ranked = sorted(smap, key=lambda s: -s["test_wrong_per_100_rows"])

    out = {
        "generated": datetime.datetime.now().strftime("%Y-%m-%d %H:%M"),
        "command": "uv run python src/report/failure_taxonomy.py",
        "model": acc["model"],
        "headline": {k: acc["run"][k] for k in ("done", "right", "wrong", "accuracy")},
        "testset": {"file": str(TESTSET.relative_to(ROOT)), "items": n_test, "base_wrong": len(tcases),
                    "base_right": n_test - len(tcases)},
        "sources": {"labels": "data/results/testset_labels_e2b_q4/labels.jsonl",
                    "score_dir": str(SCORE.relative_to(ROOT)), "result_dir": str(RESULT.relative_to(ROOT)),
                    "memory_snapshots": str((MEM / "memory_snapshot").relative_to(ROOT))},
        "rules": {t: {"group": g, "label": l, "refines": src, "rule": rule} for t, (g, l, src, rule) in TYPES.items()},
        "rule_order": "single-turn: irrelevance -> decoder_failed{multi_list, prose, malformed} -> wrong_count{few,many} "
                      "-> (parallel cannot_find_match uses its sub-error) -> wrong_func -> missing -> value/type refinement "
                      "{type_slip, unrequested, date_year, surface_form, value_wrong}. memory: searched? -> in core? -> "
                      "in archival? -> never stored. multi-turn: checker error_type, empty turns split by first step.",
        "totals_by_type": dict(all_type.most_common()),
        "per_category": {c: dict(all_cat[c].most_common()) for c in CATS},
        "testset_totals_by_type": dict(t_type.most_common()),
        "testset_share_by_type": {t: round(n / n_test, 4) for t, n in t_type.most_common()},
        "testset_per_category": {c: dict(t_cat[c].most_common()) for c in CATS},
        "other_bucket": all_type.get("other", 0),
        "cross_cutting": {"multi_list_anywhere": len(ml_any),
                          "note": "wrong cases with a one-list-per-line output anywhere (single-turn decoder failure, "
                                  "or any multi-turn step)", "ids": ml_any},
        "memory_detail": memory_detail(cases),
        "checks": checks,
        "examples": examples,
        "strategy_map": smap_ranked,
        "uncovered_types": uncovered,
        "cases": cases,
    }
    OUT_JSON.write_text(json.dumps(out, indent=1, ensure_ascii=False))
    print(f"wrote {OUT_JSON.relative_to(ROOT)}  ({len(cases)} wrong cases, {len(tcases)} in test set)")
    return out


# ---------------------------------------------------------------- report (stdout)
def print_summary(o):
    print(f"\nheadline: done {o['headline']['done']}  right {o['headline']['right']}  wrong {o['headline']['wrong']}")
    print(f"test set: {o['testset']['items']} items, base-wrong {o['testset']['base_wrong']}")
    print("\nper-category check (acceptance wrong == taxonomy wrong; test-set wrong == taxonomy test-set wrong):")
    for c, v in o["checks"].items():
        print(f"  {c:24s} {v['acceptance_wrong']:4d} == {v['taxonomy_wrong']:4d}   "
              f"{v['testset_wrong']:4d} == {v['taxonomy_testset_wrong']:4d}   {'OK' if v['ok'] else 'MISMATCH'}")
    print("\nfailure type                         all  test  test-share")
    for t, n in o["totals_by_type"].items():
        tn = o["testset_totals_by_type"].get(t, 0)
        print(f"  {t:34s} {n:4d} {tn:5d}   {100 * tn / o['testset']['items']:5.1f}%")
    print(f"  {'TOTAL':34s} {sum(o['totals_by_type'].values()):4d} {sum(o['testset_totals_by_type'].values()):5d}")
    print(f"\nother bucket: {o['other_bucket']}   multi-list anywhere: {o['cross_cutting']['multi_list_anywhere']}")


# ---------------------------------------------------------------- HTML page
CSS = """
:root{--bg:#fbfaf7;--card:#fff;--text:#1d1d1b;--muted:#5f5d57;--border:#e2dfd7;--good:#2e7d4f;--good-soft:#e5f3ea;--bad:#b23b3b;--bad-soft:#f8e5e5;--accent:#2f6db5;--code:#f5f3ee;--heat:47,109,181}
@media (prefers-color-scheme:dark){:root{--bg:#16171a;--card:#1e2024;--text:#e7e6e3;--muted:#a3a19b;--border:#33363c;--good:#73c493;--good-soft:#1b3326;--bad:#e88b8b;--bad-soft:#3d2323;--accent:#7fb0ea;--code:#1a1c20;--heat:127,176,234;color-scheme:dark}}
body{margin:0;background:var(--bg);color:var(--text);font:16px/1.55 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,"PingFang SC",sans-serif;padding:0 16px}
main{max-width:1180px;margin:0 auto;padding:28px 0 60px}
h1{font-size:1.7rem;margin:.2em 0}h2{margin-top:2.2em;border-bottom:1px solid var(--border);padding-bottom:.2em}h3{margin-top:1.6em}
.muted{color:var(--muted)}a{color:var(--accent)}
code,pre{font:13px/1.45 ui-monospace,SFMono-Regular,Menlo,monospace;background:var(--code);border-radius:4px}
code{padding:1px 4px}pre{padding:10px 12px;overflow:auto;border:1px solid var(--border);white-space:pre-wrap;word-break:break-word}
.tiles{display:flex;gap:12px;flex-wrap:wrap;margin:16px 0}
.tile{background:var(--card);border:1px solid var(--border);border-radius:10px;padding:12px 16px;min-width:140px}
.tile b{display:block;font-size:1.6rem}.tile.bad b{color:var(--bad)}.tile.good b{color:var(--good)}
.wrap{overflow-x:auto}
table{border-collapse:collapse;background:var(--card);font-size:13.5px;margin:10px 0}
th,td{border:1px solid var(--border);padding:4px 7px;text-align:left;vertical-align:top}
th{background:var(--code);position:sticky;top:0}
td.n{text-align:right;font-variant-numeric:tabular-nums}
table.x th.rot{writing-mode:vertical-rl;transform:rotate(180deg);font-weight:500;white-space:nowrap;padding:6px 3px}
.gap{color:var(--bad);font-weight:600}.ok{color:var(--good)}
details{background:var(--card);border:1px solid var(--border);border-radius:8px;padding:8px 12px;margin:10px 0}
summary{cursor:pointer;font-weight:600}
.card{background:var(--card);border:1px solid var(--border);border-radius:10px;padding:12px 16px;margin:14px 0}
.tag{display:inline-block;font-size:12px;border:1px solid var(--border);border-radius:10px;padding:0 7px;margin-right:4px;color:var(--muted)}
"""


def e(x):
    return html.escape(str(x))


def heat(n, mx):
    if not n:
        return ' class="n muted"'
    a = 0.12 + 0.6 * (n / mx) ** 0.6
    return f' class="n" style="background:rgba(var(--heat),{a:.2f})"'


def show_case_text(cid):
    p = subprocess.run([sys.executable, str(ROOT / "src/report/show_case.py"), cid], capture_output=True, text=True,
                       cwd=ROOT)
    txt = p.stdout if p.returncode == 0 else p.stdout + p.stderr
    # drop the very long tool-schema block of the TEST ITEM to keep the page readable; paths stay
    lines = txt.splitlines()
    return "\n".join(l if len(l) <= 1200 else l[:1200] + " …" for l in lines)


def page(o):
    types = [t for t in TYPES if o["totals_by_type"].get(t)]
    n_test = o["testset"]["items"]
    H = o["headline"]
    h = [f"<!doctype html><html lang=en><head><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'>"
         f"<title>Failure taxonomy & trajectory strategies</title><style>{CSS}</style></head><body><main>"]
    h.append("<p class=muted>CS682 · base-model failure analysis · generated " + e(o["generated"]) +
             " · rebuild: <code>uv run python src/report/failure_taxonomy.py</code></p>")
    h.append("<h1>What the base model gets wrong, and which training trajectories fix it</h1>")
    h.append(f"<p>{e(o['model']['id'])} ({e(o['model']['quant'])}), {e(o['model']['mode'])}, bfcl-eval {e(o['model']['bfcl_eval'])}. "
             "Every wrong case is classified from the raw score and result files; counts add up exactly. "
             "Data: <code>data/results/testset_labels_e2b_q4/failure_taxonomy.json</code> (each case with id, failure type, evidence, "
             "score-file line and a <code>show_case.py</code> command). Related: "
             "<a href='base_model_acceptance.html'>acceptance</a> · <a href='2026-11-18_bfcl_case_atlas.html'>case atlas</a> · "
             "<code>docs/notes/2026-11-18_case-atlas-and-training-factory.md</code>.</p>")
    h.append("<div class=tiles>"
             f"<div class=tile><span class=muted>done</span><b>{H['done']}</b></div>"
             f"<div class='tile good'><span class=muted>right</span><b>{H['right']}</b></div>"
             f"<div class='tile bad'><span class=muted>wrong</span><b>{H['wrong']}</b></div>"
             f"<div class=tile><span class=muted>accuracy</span><b>{100 * H['accuracy']:.1f}%</b></div>"
             f"<div class=tile><span class=muted>test set (w70)</span><b>{n_test}</b><span class=muted>{o['testset']['base_wrong']} wrong / {o['testset']['base_right']} right</span></div>"
             f"<div class=tile><span class=muted>unclassified ('other')</span><b>{o['other_bucket']}</b></div>"
             f"<div class=tile><span class=muted>one-list-per-line anywhere</span><b>{o['cross_cutting']['multi_list_anywhere']}</b><span class=muted>of 761 wrong</span></div>"
             "</div>")

    md = o["memory_detail"]
    tt = o["totals_by_type"]
    ps = md["prereq_steps"]
    h.append("<h2>Key findings</h2><ul>"
             f"<li><b>Format is the biggest single fixable error.</b> {tt.get('multi_list_format', 0)} single-turn cases fail only because "
             f"calls are written one <code>[..]</code> list per line; counting multi-turn steps, {o['cross_cutting']['multi_list_anywhere']} of 761 "
             f"wrong cases contain this pattern. It also lost {ps.get('memory_writes_lost_to_multi_list', 0)} memory writes in the "
             f"{md['prereq_sessions']} earlier memory sessions.</li>"
             f"<li><b>Irrelevance = forced nearest call</b>: {tt.get('forced_call_irrelevance', 0)} cases (103 non-live + 97 live), "
             "26% of all wrong cases.</li>"
             f"<li><b>Memory: two different failures.</b> The final session made a tool call in {md['final_session_with_any_tool_call']} of 142 "
             f"wrong items. In {tt.get('mem_no_search_fact_in_archival', 0)} the answer string IS in archival memory (search would have found it; "
             f"{md['match_strength_by_type'].get('mem_no_search_fact_in_archival', {}).get('weak', 0)} of these are weak short/numeric matches). "
             f"In {tt.get('mem_fact_never_stored', 0)} the fact is nowhere in memory: the earlier sessions never saved it, so "
             "search-before-answer alone cannot fix them; store-session training must.</li>"
             f"<li><b>Multi-turn</b> (89 wrong): empty turns {tt.get('mt_empty_turn_multi_list', 0) + tt.get('mt_empty_turn_asks_user', 0) + tt.get('mt_empty_turn_malformed', 0)} "
             f"(multi-list {tt.get('mt_empty_turn_multi_list', 0)}, asks the user for a fetchable value {tt.get('mt_empty_turn_asks_user', 0)}), "
             f"step-limit loops {tt.get('mt_step_limit_loop', 0)}, state mismatch {tt.get('mt_state_mismatch', 0)}, "
             f"missing execution results {tt.get('mt_exec_response_mismatch', 0)}.</li>"
             f"<li><b>Argument slips</b> (single-turn): surface form {tt.get('value_surface_form', 0)}, type {tt.get('type_slip', 0)} "
             f"(mostly <code>'true'</code> strings), wrong value {tt.get('value_wrong', 0)}, wrong year in dates {tt.get('date_year_slip', 0)}.</li>"
             "</ul>")

    # top types
    h.append("<h2>1. Failure types, ranked</h2><p>Each wrong case has exactly one type (first matching rule). "
             "<em>Test share</em> = cases of this type in the frozen test set ÷ all 1,003 test items.</p>")
    h.append("<div class=wrap><table><tr><th>#</th><th>failure type</th><th>group</th><th>all 761</th><th>test 702</th><th>test share</th><th>refines checker error_type</th><th>rule</th></tr>")
    for i, (t, n) in enumerate(o["totals_by_type"].items(), 1):
        r = o["rules"][t]
        tn = o["testset_totals_by_type"].get(t, 0)
        h.append(f"<tr><td class=n>{i}</td><td><b>{e(r['label'])}</b><br><code>{e(t)}</code></td><td>{e(r['group'])}</td>"
                 f"<td class=n>{n}</td><td class=n>{tn}</td><td class=n>{100 * tn / n_test:.1f}%</td>"
                 f"<td><code>{e(r['refines'])}</code></td><td>{e(r['rule'])}</td></tr>")
    h.append(f"<tr><th></th><th>total</th><th></th><th class=n>{sum(o['totals_by_type'].values())}</th>"
             f"<th class=n>{sum(o['testset_totals_by_type'].values())}</th><th class=n>{100 * o['testset']['base_wrong'] / n_test:.1f}%</th><th colspan=2></th></tr></table></div>")

    # cross table
    def xtable(per_cat, title):
        mx = max(v for d in per_cat.values() for v in d.values())
        s = [f"<h3>{e(title)}</h3><div class=wrap><table class=x><tr><th>category</th>"]
        s += [f"<th class=rot title='{e(t)}'>{e(o['rules'][t]['label'])}</th>" for t in types]
        s.append("<th>total</th></tr>")
        for c in CATS:
            d = per_cat[c]
            s.append(f"<tr><td><code>{e(c)}</code></td>" + "".join(f"<td{heat(d.get(t, 0), mx)}>{d.get(t, 0) or '·'}</td>" for t in types)
                     + f"<td class=n><b>{sum(d.values())}</b></td></tr>")
        s.append("<tr><th>total</th>" + "".join(f"<th class=n>{sum(per_cat[c].get(t, 0) for c in CATS)}</th>" for t in types)
                 + f"<th class=n>{sum(sum(d.values()) for d in per_cat.values())}</th></tr></table></div>")
        return "".join(s)
    h.append("<h2>2. Category × failure type</h2>")
    h.append(xtable(o["per_category"], "All 761 wrong cases (base run, 2,123 items)"))
    h.append(xtable(o["testset_per_category"], "702 base-wrong items of the frozen 70/30 test set"))
    h.append("<p class=muted>Per-category totals equal <code>docs/pages/base_model_acceptance.json</code> (wrong) and "
             "<code>eval_ids_v4_1003_w70.json</code> composition (test_wrong); the script asserts both.</p>")

    # strategy map
    h.append("<h2>3. Strategy map (1,000 training rows), ranked by test-set wrong cases per 100 rows</h2>"
             "<p><em>Wrong per 100 rows</em> = test-set wrong cases of the covered types ÷ proposed rows × 100: an upper bound "
             "on cases a row can address, used only to rank. Families and quotas refer to the 2026-11-15 plan "
             "(simple 80 · multiple 100 · parallel 150 · parallel_multiple 150 · irrelevance 120 · multi-turn 250 · memory 150) "
             "and the 2026-11-18 twin / verifier / ladder / call+think design. All rows are new twins: no BFCL text or schema, "
             "and the 11-18 leak check (name, parameter-set, 8-gram, memory-fact match) runs before rollout.</p>")
    h.append("<div class=wrap><table><tr><th>rank</th><th>strategy</th><th>fixes</th><th>all</th><th>test</th><th>rows</th>"
             "<th>test wrong / 100 rows</th><th>family (existing plan)</th><th>trajectory</th><th>verifier rule</th><th>in current plan?</th></tr>")
    for i, s in enumerate(o["strategy_map"], 1):
        cov = s["in_current_plan"]
        cls = "gap" if cov.startswith(("NO", "partly")) else "ok"
        h.append(f"<tr><td class=n>{i}</td><td><b>{e(s['strategy'])}</b></td><td>" +
                 "<br>".join(f"<code>{e(t)}</code> ({o['totals_by_type'].get(t, 0)})" for t in s["failure_types"]) +
                 f"</td><td class=n>{s['wrong_all']}</td><td class=n>{s['wrong_testset']}</td><td class=n>{s['proposed_rows']}</td>"
                 f"<td class=n><b>{s['test_wrong_per_100_rows']}</b></td><td>{e(s['family'])}</td><td>{e(s['trajectory'])}</td>"
                 f"<td>{e(s['verifier'])}</td><td class={cls}>{e(cov)}</td></tr>")
    h.append(f"<tr><th colspan=5>total rows</th><th class=n>{sum(s['proposed_rows'] for s in o['strategy_map'])}</th><th colspan=5></th></tr></table></div>")
    h.append("<h3>Gaps in the current plan</h3><ul>"
             "<li><b>Look-up-don't-ask</b> (S6): no rule today stops the model asking the user for values a tool can fetch.</li>"
             "<li><b>Typed literals</b> (S9): <code>'true'</code> strings and int-for-float lists are not checked by any planned verifier rule.</li>"
             "<li><b>Date year</b> (part of S8): needs a date in the system prompt and a rule that dates follow it.</li>"
             "<li><b>Loop stop</b> (S7): env-error recovery is planned, but no rule forbids repeating an identical call.</li>"
             "<li><b>Store sessions</b> (S4): the store step is planned, but this analysis shows how many recall failures are "
             "really store failures, so the store share should follow the measured split.</li>"
             + (f"<li>Failure types without any strategy: {', '.join(o['uncovered_types'])}</li>" if o["uncovered_types"] else
                "<li>Every failure type with ≥1 case is mapped to a strategy.</li>") + "</ul>")

    # examples
    h.append("<h2>4. One real example per failure type</h2><p>Each card shows the classifier evidence, then the full "
             "<code>show_case.py</code> output (test item, ground truth, model result, checker verdict, with file paths and line numbers).</p>")
    by_id = {c["id"]: c for c in o["cases"]}
    for t in types:
        cid = o["examples"][t]
        c = by_id[cid]
        r = o["rules"][t]
        ev = {k: v for k, v in c["evidence"].items()}
        h.append(f"<div class=card id='ex-{e(t)}'><h3>{e(r['label'])} <span class=tag>{e(t)}</span><span class=tag>{o['totals_by_type'][t]} cases</span></h3>"
                 f"<p><b>{e(cid)}</b> <span class=tag>{e(c['category'])}</span>{'<span class=tag>in test set</span>' if c['in_testset'] else ''}<br>"
                 f"score: <code>{e(c['score_file'])}</code> line {c['score_line']} · result: <code>{e(c['result_file'])}</code><br>"
                 f"reproduce: <code>{e(c['show'])}</code></p>"
                 f"<pre>{e(json.dumps(ev, indent=1, ensure_ascii=False))}</pre>"
                 f"<details><summary>show_case.py {e(cid)}</summary><pre>{e(show_case_text(cid))}</pre></details></div>")
    h.append("<h2>5. How to rebuild and check</h2><pre>uv run python src/report/failure_taxonomy.py      # JSON + this page; asserts 761 / 702 and per-category totals\n"
             "python src/report/show_case.py &lt;case_id&gt;          # every raw record behind one case\n"
             "jq '.cases[] | select(.failure_type==\"multi_list_format\") | .id' data/results/testset_labels_e2b_q4/failure_taxonomy.json</pre>")
    h.append("</main></body></html>")
    OUT_HTML.write_text("\n".join(h))
    print(f"wrote {OUT_HTML.relative_to(ROOT)}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-page", action="store_true")
    a = ap.parse_args()
    o = build(a)
    print_summary(o)
    if not a.no_page:
        page(o)
