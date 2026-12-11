"""E12 (2026-12-09): the base student solves Claude-written twin tasks with a coach's hint; the hint comes from DeepSeek or Claude.

The question: E11 showed that rows in the student's own voice help where teacher rows hurt. Here the teacher's knowledge reaches
the student only as a short hint during generation; the training row is the student's own passing trajectory with the hint
removed. Two arms differ only in who wrote the hint:
  deepseek  DeepSeek V4.1 Flash (medium effort), one call per task (`hints-deepseek`)
  claude    Claude Code (Sonnet subagents), the same brief and the same task cards (`cards` -> subagents -> `import-claude`)
Both writers see the same card: the task, its tools, the gold behaviour (written by Claude with the twin) and the base's failed
attempt. Hints are GUIDANCE (what to check, where a value comes from, the step it missed), never a written-out call.

Tasks (all Claude-written twins, data/train/twins.json; every parent is train_source):
  hint tasks   targeted twins the base failed on its first sample: every memory and multi-turn one (the whole twin pool), and the
               relevance and single-turn ones of E5's 280 set
  shared rows  the base's own unaided passes, identical in both arms: anchors (pass, pass) and pass-then-fail targeted twins
               (memory and multi-turn: all; relevance and single-turn: capped, from the 280 set first)

  uv run python -m src.traingen.twinhints pool
  uv run python -m src.traingen.twinhints hints-deepseek --workers 8
  uv run python -m src.traingen.twinhints cards --batches 10        # -> data/train/twinhints_v1/claude/{brief.md,cards_k.json}
  uv run python -m src.traingen.twinhints import-claude             # claude/hints_k.json -> hints_claude.jsonl (checked)
  uv run python -m src.traingen.twinhints export                    # tasks + both arms' hints for the Kaggle rollouts
  uv run python -m src.traingen.twinhints student --arm deepseek --shard 0/6 --tries 3 --out ...   # needs STUDENT_URL
  uv run python -m src.traingen.twinhints package [--kaggle-user langzhelu]
"""
import argparse, collections, functools, hashlib, json, os, re, statistics, sys, time
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor

from .common import OUT, ROOT, STUDENT_MODEL, COST, REASONING, append_jsonl, chat, extract_json, read_jsonl
from .bfcl_bridge import HINT_MODE

DIR = OUT / os.environ.get("TWINHINT_SET", "twinhints_v1")   # E13 (2026-12-10) rolls out from cascade_v1 with the same code
ARMS = ("deepseek", "claude")
STUDENT_ARMS = ARMS + ("none",)                              # "none": no hint (E13 unaided first sample)
HINT_MODEL = "deepseek/deepseek-v4.1-flash-1017"
CAPS = ("memory", "multi_turn", "relevance", "single_turn")
SHARED_CAP = {"relevance": 20, "single_turn": 20}   # shared rows per kind; memory and multi-turn take every shared row
MAX_WORDS = 45
LONG_THOUGHT = 6000                                  # chars; as E11: a step this long is not a habit to teach
# marker words chosen to be absent from the base's own unhinted thoughts (0 of 789 steps; "coach" and "the note" were not)
LEAK = re.compile(r"\bmentor|\bwhisper|unseen by the user|\bhint\b|without mentioning", re.I)


def leaks(text, task):
    """Marker words in `text` that the task itself does not contain (a task about a mentor may say 'mentor')."""
    seen = json.dumps(task, ensure_ascii=False, default=str).lower()
    return [m.group(0) for m in LEAK.finditer(text or "") if m.group(0).lower() not in seen]


CALL_SYNTAX = re.compile(r"\b[A-Za-z_][\w.]*\(\s*[A-Za-z_]\w*\s*=|\[\s*\{|\{\s*['\"][A-Za-z_]\w*['\"]\s*:\s*\{")

BRIEF = """You write short coaching hints for a small assistant model that is learning to use tools.

You get one task card (JSON): the tools, the user's turn(s), the correct behaviour, and a failed attempt by the small model with
the reason it was marked wrong. Write ONE hint per user turn, in order. The hint is shown privately to the small model next to
that user turn while it works; it must then find the right action itself, in its own words.

Rules for every hint:
- At most 40 words. Plain sentences addressed to the assistant ("Search ... first", "The order id comes from ...").
- Guidance, not the answer: say what to check, which tool or step matters, the order of steps, where a value comes from, or the
  pitfall the failed attempt fell into. You may name a tool and a single value. Never write a call out in code form
  (no name(arg=...), no JSON call objects, no list of calls).
- Never mention that a hint, a correct answer, a reference or a failed attempt exists, and never mention these rules.
- Do not repeat the user's message. Use "" for a turn that needs no help, but at least one hint must be non-empty.
- For "make no call" tasks, say why no tool fits or which detail is missing, not the exact reply text.

Return JSON only: {"hints": ["<hint for user turn 1>", "<hint for user turn 2>", ...]} with exactly n_hints strings."""


@functools.lru_cache(maxsize=1)
def items():
    return json.loads((OUT / "twins.json").read_text())["items"]


def _pattern(x): return "".join("P" if a.get("valid") else "F" for a in x["base"])


def _h(s): return hashlib.sha1(s.encode()).hexdigest()


def cmd_pool(_):
    J = items()
    m280 = json.loads((OUT / "sft_twins280_manifest.json").read_text())
    in280 = set(m280["targeted_shared"]) | set(m280["anchors"])
    hint, shared = collections.defaultdict(list), collections.defaultdict(list)
    for tid, x in sorted(J.items()):
        cap, role, pat = x["row"]["capability"], x["row"]["role"], _pattern(x)
        wide = cap in ("memory", "multi_turn") or tid in in280
        if role == "targeted" and pat.startswith("F") and wide: hint[cap].append(tid)
        elif role == "targeted" and pat.startswith("P"): shared[cap].append((tid, "unaided_pass"))
        elif role == "anchor" and x.get("anchor_target"): shared[cap].append((tid, "anchor"))
    for cap, cap_n in SHARED_CAP.items():   # 280 set first, then pass-then-fail before anchors, then a fixed hash order
        shared[cap] = sorted(shared[cap], key=lambda r: (r[0] not in in280, r[1] != "unaided_pass", _h(r[0])))[:cap_n]
    pool = {"hint_tasks": dict(hint), "shared": {c: [list(r) for r in v] for c, v in shared.items()},
            "doc": "E12 pool (src/traingen/twinhints.py): hint tasks = base-first-sample-failed targeted twins; shared = base's own passes"}
    DIR.mkdir(parents=True, exist_ok=True); (DIR / "pool.json").write_text(json.dumps(pool, indent=1))
    for c in CAPS: print(f"{c:12s} hint tasks {len(hint[c]):4d}   shared rows {len(shared[c]):3d} {dict(collections.Counter(s for _, s in shared[c]))}")


def pool(): return json.loads((DIR / "pool.json").read_text())


def hint_ids(): return [t for c in CAPS for t in pool()["hint_tasks"].get(c, [])]


def n_turns(t):
    if t["type"] == "C": return len(t["turns"])
    if t["type"] == "D": return len(t["episode"]["turns"]) if t["episode"]["kind"] != "R" else 1
    return 1


def _fn_line(f):
    ps = f.get("parameters", {}).get("properties", {}); req = set(f.get("parameters", {}).get("required", []))
    args = ", ".join(k + ("" if k in req else "?") for k in ps)
    return f"- {f['name']}({args}): {f.get('description', '')[:220]}"


def card(tid, x):
    t = x["task"]; b = x["base"][0]
    c = {"id": tid, "n_hints": n_turns(t)}
    if t["type"] == "C":
        from .gen_multiturn import tool_listing
        c.update(kind="multi-turn: several user turns against stateful apps; each turn may need several calls",
                 tools=tool_listing(t["classes"]), initial_state=t["initial_config"], user_turns=t["turns"],
                 correct_behaviour={"calls_per_turn": t["gold"],
                                    "note": "BFCL checks the final app state and that these calls were made; extra read-only calls are fine"})
    elif t["type"] == "D":
        from .gen_memory import memory_docs
        ep = t["episode"]
        c["tools"] = "\n".join(f"- {d['name']}({', '.join(d['parameters']['properties'])})" for d in memory_docs())
        if ep["kind"] == "R":
            c.update(kind="memory recall: answer a question about the user from memory saved in earlier chats",
                     user_turns=[ep["question"]], memory_at_start=ep["snapshot"],
                     correct_behaviour={"stored_in": ep["where"], "key": (ep.get("fact") or {}).get("key"), "accepted_answers": ep["aliases"],
                                        "rules": "final reply is {'answer': ..., 'context': ...}; for archival facts search or list the "
                                                 "archival keys, then retrieve the key; if nothing is stored, search before answering "
                                                 "'I do not know'"})
        else:
            c.update(kind="memory write: the user shares personal details; save what a later chat will need",
                     user_turns=ep["turns"], memory_at_start=ep["snapshot"],
                     correct_behaviour={"must_be_saved": [{"key": f["key"], "tier": f["tier"], "value": f["answer"]} for f in ep["due"]],
                                        "rules": "save so a key search finds it later; never clear memory or lose existing entries; "
                                                 "replace an outdated value; end each turn with a short plain-text reply, not a call"})
    else:
        c.update(kind="single request", tools="\n".join(_fn_line(f) for f in t["functions"]), user_turns=[t["query"]])
        if t.get("kind") == "ask":
            c["correct_behaviour"] = f"make no call; ask the user for the missing {t.get('missing')} in one short question"
        elif t["type"] == "B" and not t.get("gold"):
            c["correct_behaviour"] = "make no call; reply in one or two short sentences that none of the tools can do this"
        else:
            c["correct_behaviour"] = {"calls": t["gold"], "format": "any value listed for an argument is accepted"}
    c["failed_attempt"] = {"final_reply": (b.get("reply") or "")[:1200], "marked_wrong_because": (b.get("why") or "")[:400]}
    return c


def check_hints(h, n, task=None):
    if not isinstance(h, list) or len(h) != n: return f"needs {n} hints, got {len(h) if isinstance(h, list) else type(h).__name__}"
    if not any(str(s).strip() for s in h): return "all hints empty"
    for s in h:
        s = str(s)
        if len(s.split()) > MAX_WORDS: return f"hint over {MAX_WORDS} words"
        if CALL_SYNTAX.search(s): return f"hint writes a call: {s[:80]!r}"
        if (leaks(s, task) if task is not None else LEAK.search(s)) or re.search(r"\b(?:failed attempt|correct answer|reference|answer key)\b", s, re.I): return f"hint mentions the setup: {s[:80]!r}"
    return ""


def cmd_hints_deepseek(a):
    J = items(); out = DIR / "hints_deepseek.jsonl"
    have = {x["train_id"] for x in read_jsonl(out) if x["ok"]}
    tries = collections.Counter(x["train_id"] for x in read_jsonl(out))
    todo = [t for t in hint_ids() if t not in have and tries[t] < 3]
    REASONING[HINT_MODEL] = {"effort": "medium"}
    print(f"[twinhints] DeepSeek hints for {len(todo)} tasks", file=sys.stderr)

    def one(tid):
        c = card(tid, J[tid]); t0 = time.time()
        for k in range(3 - tries[tid]):
            try:
                r = chat([{"role": "system", "content": BRIEF}, {"role": "user", "content": json.dumps(c, ensure_ascii=False, default=str)}],
                         reasoning=True, temperature=0.7, max_tokens=6000, json_mode=True, model=HINT_MODEL)
                h = extract_json(r["content"]).get("hints"); why = check_hints(h, c["n_hints"], J[tid]["task"])
            except Exception as e: h, why = None, f"{type(e).__name__}: {str(e)[:200]}"
            append_jsonl(out, {"train_id": tid, "writer": HINT_MODEL, "hints": h, "ok": not why, "why": why, "seconds": round(time.time() - t0, 1)})
            if not why: return True
        return False
    with ThreadPoolExecutor(a.workers) as ex: ok = sum(ex.map(one, todo))
    print(f"[twinhints] {ok}/{len(todo)} ok, cost ${COST['usd']:.3f}", file=sys.stderr)


def cmd_cards(a):
    J = items(); d = DIR / "claude"; d.mkdir(parents=True, exist_ok=True)
    (d / "brief.md").write_text(BRIEF + "\n")
    ids = hint_ids(); k = a.batches
    for j in range(k):
        (d / f"cards_{j}.json").write_text(json.dumps([card(t, J[t]) for t in ids[j::k]], indent=1, ensure_ascii=False, default=str))
    print(f"{len(ids)} cards in {k} batches -> {d}")


def cmd_import_claude(_):
    d = DIR / "claude"; J = items(); out = DIR / "hints_claude.jsonl"
    ids = set(hint_ids()); have = {x["train_id"] for x in read_jsonl(out) if x["ok"]}; bad = []
    for f in sorted(d.glob("hints_*.json")):
        for tid, h in json.loads(f.read_text()).items():
            if tid not in ids or tid in have: continue
            why = check_hints(h, n_turns(J[tid]["task"]), J[tid]["task"])
            append_jsonl(out, {"train_id": tid, "writer": "claude-code (sonnet subagent)", "file": f.name, "hints": h, "ok": not why, "why": why})
            if why: bad.append((tid, why))
            else: have.add(tid)
    print(f"{len(have)}/{len(ids)} tasks have a checked Claude hint; {len(bad)} rejected", *bad[:20], sep="\n")


def cmd_check_file(a):
    """For the Claude hint writers: check one hints_k.json against its cards before import."""
    from pathlib import Path
    f = Path(a.file); cards = json.loads((f.parent / f.name.replace("hints_", "cards_")).read_text())
    H = json.loads(f.read_text()); bad = []
    for c in cards:
        why = "missing" if c["id"] not in H else check_hints(H[c["id"]], c["n_hints"], items()[c["id"]]["task"])
        if why: bad.append(f"{c['id']}: {why}")
    print(f"{len(cards) - len(bad)}/{len(cards)} ok", *bad, sep="\n")


def hints(arm):
    return {x["train_id"]: x["hints"] for x in read_jsonl(DIR / f"hints_{arm}.jsonl") if x["ok"]}


def cmd_export(_):
    J = items(); H = {arm: hints(arm) for arm in ARMS}
    ids = [t for t in hint_ids() if all(t in H[arm] for arm in ARMS)]
    tasks = {t: {"task": J[t]["task"], "capability": J[t]["row"]["capability"], "hints": {arm: H[arm][t] for arm in ARMS}} for t in ids}
    (DIR / "tasks.json").write_text(json.dumps(tasks, ensure_ascii=False))
    print(f"{len(tasks)} tasks with both hints (of {len(hint_ids())}) -> {DIR / 'tasks.json'}",
          dict(collections.Counter(v["capability"] for v in tasks.values())))


def solve(t, attempt, hint_list, temp=0.7):
    from . import gen_memory, gen_multiturn, gen_single
    if t.get("interface") == "renamed":   # E13: memory twin on the renamed memory API (memory_renamed.py); eid must start "notes_"
        from .memory_renamed import solve_and_verify
        v, _r, conv = solve_and_verify(t["persona"], t["episode"], f"notes_{t['task_id']}h{attempt}", temp, model=STUDENT_MODEL, hints=hint_list)
    elif t["type"] == "C": v, _r, conv = gen_multiturn.solve_and_verify(t, attempt, temp, model=STUDENT_MODEL, hints=hint_list)
    elif t["type"] == "D": v, _r, conv = gen_memory.solve_and_verify(t["persona"], t["episode"], f"{t['task_id']}h{attempt}", temp,
                                                                     model=STUDENT_MODEL, hints=hint_list)
    else: v, _r, conv = gen_single.solve_and_verify(t, attempt, temp, model=STUDENT_MODEL, hints=hint_list)
    return v, conv


def student_one(tid, x, arm, attempt, temp=0.7):
    t0 = time.time()
    try: v, conv = solve(x["task"], 600 + attempt, x["hints"][arm], temp)
    except Exception as e:
        if "student server failed" in str(e): raise
        v, conv = {"valid": False, "why": f"rollout error {type(e).__name__}: {str(e)[:300]}"}, []
    asst = [m for m in conv if m["role"] == "assistant"]
    leaked = [m["reasoning"][:200] for m in asst if leaks(m.get("reasoning"), x["task"])]
    left = [m["content"][:120] for m in conv if m["role"] == "user" and "Mentor's whisper" in m["content"]]
    keep = v["valid"] or arm == "none"   # unaided failures keep their conversation: the hint card shows the failed reply
    if v["valid"] and (leaked or left): v = {"valid": False, "why": f"thought mentions the hint: {(leaked or left)[0]!r}"}
    return {"train_id": tid, "arm": arm, "hint_mode": HINT_MODE, "attempt": attempt, "temp": temp, "valid": v["valid"], "why": v["why"],
            "seconds": round(time.time() - t0, 1), "steps": len(asst), "empty_steps": sum(1 for m in asst if not m["content"].strip()),
            "thoughts": [len(m.get("reasoning") or "") for m in asst], "conversation": conv if keep else None}


def cmd_student(a):
    from pathlib import Path
    T = json.loads((DIR / "tasks.json").read_text())
    ids = sorted(T, key=_h)[int(a.shard.split("/")[0])::int(a.shard.split("/")[1])]   # hash order mixes the four kinds
    if a.ids: ids = [i for i in a.ids.split(",") if i in T]
    ids = [i for i in ids if a.arm in T[i]["hints"]]   # E13: only tasks that carry this arm's hint
    out = Path(a.out) if a.out else DIR / f"student_{a.arm}.jsonl"
    prev = attempts(a.arm, extra=[out])
    done = collections.Counter(x["train_id"] for x in prev); ok = {x["train_id"] for x in prev if x["valid"]}
    print(f"[twinhints:student] arm {a.arm}, {len(ids)} tasks (shard {a.shard}), {len(ok & set(ids))} already pass -> {out}", file=sys.stderr)
    res = collections.Counter(); t0 = time.time()
    for k in range(a.tries):   # tries outer: a timeout leaves every task with the same number of attempts
        for i in ids:
            if i in ok or done[i] != k: continue
            r = student_one(i, T[i], a.arm, k)
            append_jsonl(out, r); done[i] += 1
            if r["valid"]: ok.add(i)
            res[(k, r["valid"])] += 1
            print(f"[twinhints:student] try {k} {i} {T[i]['capability']} {'PASS' if r['valid'] else 'fail'} {r['seconds']}s "
                  f"{time.time() - t0:.0f}s | {r['why'][:90]}", file=sys.stderr, flush=True)
    print(f"[twinhints:student] done {dict(res)}", file=sys.stderr)


def attempts(arm, extra=()):
    """This hint mode's attempts for one arm. Rows without hint_mode are the v1 whisper run (kept in DIR/whisper/)."""
    files = sorted(set(DIR.glob("student*.jsonl")) | {Path(p) for p in extra if Path(p).exists()})
    return [x for p in files for x in read_jsonl(p) if x["arm"] == arm and x.get("hint_mode", "whisper") == HINT_MODE]


def student_rows(arm):
    best = {}
    for x in attempts(arm):
        if x["valid"] and x.get("conversation") and x["train_id"] not in best: best[x["train_id"]] = x
    return best


def cmd_stats(_):
    T = json.loads((DIR / "tasks.json").read_text())
    for arm in ARMS:
        att = attempts(arm)
        P = student_rows(arm); tried = {x["train_id"] for x in att}
        by = collections.Counter(); tot = collections.Counter()
        for i in tried: tot[T[i]["capability"]] += 1; by[T[i]["capability"]] += i in P
        leak = sum(x["why"].startswith("thought mentions the hint") for x in att)
        print(f"{arm:8s} attempts {len(att)}, tasks tried {len(tried)}, passed {len(P)}, leak-rejected {leak}",
              {c: f"{by[c]}/{tot[c]}" for c in CAPS})


OWNERS = {"deepseek": "langzhelu", "claude": "shashankbhatt"}   # one Kaggle account per arm, so both train at once


def cmd_package(a):
    from transformers import AutoTokenizer
    from .package_twins import BASE_TOKENIZER, MAX_TOKENS
    from .render import rows_for
    tok = AutoTokenizer.from_pretrained(BASE_TOKENIZER); tok = getattr(tok, "tokenizer", tok)
    J = items(); PO = pool(); T = json.loads((DIR / "tasks.json").read_text())
    base_pass = {}
    for x in read_jsonl(OUT / "twins_v1" / "base_accepted.jsonl"): base_pass.setdefault(x["train_id"], x["conversation"])
    left = collections.Counter()

    def row(tid, conv, role, source, arm):
        asst = [m for m in conv if m["role"] == "assistant"]
        if any(len(m.get("reasoning") or "") > LONG_THOUGHT for m in asst): left[f"{role}: thought over {LONG_THOUGHT} chars"] += 1; return None
        t = J[tid]["task"]
        call, think = rows_for({"id": tid, "type": t["type"], "category": t["category"], "conversation": conv}, filler=False)
        n = len(tok(think["text"])["input_ids"]) + 1
        if n > MAX_TOKENS: left[f"{role}: over {MAX_TOKENS} tokens"] += 1; return None
        th = [len(m.get("reasoning") or "") for m in asst if m.get("reasoning")]
        meta = {"capability": J[tid]["row"]["capability"], "role": role, "teacher": arm, "thought_source": "base" if role != "own_hinted" else f"base, opened by the {arm} hint" if HINT_MODE == "prefill" else "base", "hint_source": source,
                "n_tokens": n, "thought_per_turn": int(statistics.median(th)) if th else 0}
        return {**call, **meta}, {**think, **meta}

    shared = []
    for c in CAPS:
        for tid, src in PO["shared"].get(c, []):
            conv = J[tid]["anchor_target"] if src == "anchor" else base_pass.get(tid)
            r = row(tid, conv, "anchor" if src == "anchor" else "own_unaided", "none", "shared") if conv else None
            if r: shared.append(r)
    P = {arm: student_rows(arm) for arm in ARMS}
    picked = {arm: [] for arm in ARMS}; match = {}
    for c in CAPS:
        ids = [i for i in T if T[i]["capability"] == c]
        ok = {arm: [i for i in ids if i in P[arm] and row(i, P[arm][i]["conversation"], "own_hinted", arm, arm)] for arm in ARMS}
        n = min(len(v) for v in ok.values()); both = sorted(set(ok["deepseek"]) & set(ok["claude"]), key=_h)
        for arm in ARMS:
            own = sorted(set(ok[arm]) - set(both), key=_h)
            picked[arm] += (both + own)[:n]
        match[c] = {"deepseek_pass": len(ok["deepseek"]), "claude_pass": len(ok["claude"]), "both": len(both), "kept_each": n}
    man_all = {}
    for arm in ARMS:
        rows = [(dict(cl, teacher=arm), dict(th, teacher=arm)) for cl, th in shared] + \
               [row(i, P[arm][i]["conversation"], "own_hinted", arm, arm) for i in picked[arm]]
        n = len(rows); name = f"twinhint{n}_{arm}"; d = OUT / f"sft_{name}"; d.mkdir(parents=True, exist_ok=True)
        for k, v in enumerate(("call", "think")):
            (d / f"sft_{v}.jsonl").write_text("".join(json.dumps(r[k], ensure_ascii=False) + "\n" for r in rows))
        slug = f"cs682-train-twinhint{n}-{arm}"
        (d / "dataset-metadata.json").write_text(json.dumps({
            "title": slug, "id": f"{OWNERS.get(arm, a.kaggle_user)}/{slug}", "licenses": [{"name": "CC-BY-SA-4.0"}],
            "subtitle": f"E12: {n} twin rows in the base student's own voice, hints by {arm}"[:80],
            "description": f"CS682 E12 (2026-12-09). Claude-written twin tasks; every row is the base Gemma 4 E2B's own passing trajectory "
                           f"(anchors, unaided passes, and passes made with a hint written by {arm}; "
                           + ("the hint opens the first thought of each hinted turn, the rest of the thought is the base's own). "
                              if HINT_MODE == "prefill" else "the hint is removed from the row). ")
                           + "Gemma 4 chat template. Train with --types ABCD."}, indent=1))
        cnt = collections.Counter(f"{r[1]['capability']}/{r[1]['role']}" for r in rows)
        man = {"targeted_shared": sorted(r[1]["id"] for r in rows if r[1]["role"] == "own_hinted"),
               "anchors": sorted(r[1]["id"] for r in rows if r[1]["role"] != "own_hinted"), "teachers": [arm], "max_tokens": MAX_TOKENS,
               "match": match, "left_out": dict(left),
               "sets": {arm: {"dir": str(d.relative_to(ROOT)), "slug": slug, "rows": n, "by_capability_role": dict(sorted(cnt.items())),
                              "max_tokens": max(r[1]["n_tokens"] for r in rows)}}}
        (OUT / f"sft_{name}_manifest.json").write_text(json.dumps(man, indent=1)); man_all[arm] = n
        print(arm, n, dict(sorted(cnt.items())), "->", d, file=sys.stderr)
    print("match:", json.dumps(match), "\nleft out:", dict(left), file=sys.stderr)


def main():
    ap = argparse.ArgumentParser(); sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("pool"); sub.add_parser("import-claude"); sub.add_parser("export"); sub.add_parser("stats")
    p = sub.add_parser("hints-deepseek"); p.add_argument("--workers", type=int, default=8)
    p = sub.add_parser("cards"); p.add_argument("--batches", type=int, default=10)
    p = sub.add_parser("check-file"); p.add_argument("file")
    p = sub.add_parser("student"); p.add_argument("--arm", choices=STUDENT_ARMS, required=True); p.add_argument("--shard", default="0/1")
    p.add_argument("--tries", type=int, default=3); p.add_argument("--out", default=""); p.add_argument("--ids", default="")
    p = sub.add_parser("package"); p.add_argument("--kaggle-user", default="langzhelu")
    a = ap.parse_args()
    {"pool": cmd_pool, "hints-deepseek": cmd_hints_deepseek, "cards": cmd_cards, "import-claude": cmd_import_claude,
     "export": cmd_export, "check-file": cmd_check_file, "student": cmd_student, "stats": cmd_stats, "package": cmd_package}[a.cmd](a)


if __name__ == "__main__":
    main()
