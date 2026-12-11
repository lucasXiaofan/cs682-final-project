"""E13 (2026-12-10): one training row per task from a cascade: the base's own pass, else its pass with a DeepSeek hint, else
DeepSeek's own verified trajectory. Same 280 Claude-written twin tasks as E5 (sft_twins280_manifest.json); memory twins run on
the renamed memory API (memory_renamed.py, as E8); multi-turn twins are on our own apps (Pantry, Notebook, Agenda, HomeHub).

Cascade per task (first stage with a clean row wins; a row with a thought over 6,000 chars or over the token limit falls through):
  anchor       E5 anchor (base passed twice)                  -> the base's own trace (memory: E8's renamed-API base pass)
  own_unaided  targeted, the base's own unaided pass           non-memory: its twins base sample; memory: one renamed-API try here
  own_hinted   the base's pass with a DeepSeek hint opening      non-memory: E12 run 2 (DeepSeek arm); memory: renamed-API rollouts
               its thought (prefill)                            here, hints written for the renamed interface
  teacher      DeepSeek V4.1 Flash (medium) passing trajectory   non-memory: the E5 row; memory: the E8 row (renamed API)

  uv run python -m src.traingen.cascade tasks                 # cascade_v1/tasks.json: E5's targeted memory twins, renamed, no hint yet
  TWINHINT_SET=cascade_v1 ... twinhints student --arm none     # Kaggle: one unaided try each (cs682_cascade_rollouts_p*.ipynb)
  uv run python -m src.traingen.cascade hints [--workers 8]   # DeepSeek hints from a renamed-API card for the tasks that failed
  TWINHINT_SET=cascade_v1 ... twinhints student --arm deepseek --tries 3
  uv run python -m src.traingen.cascade package [--kaggle-user zavcodes]
  uv run python -m src.traingen.cascade stats
"""
import argparse, collections, json, statistics, sys, time
from concurrent.futures import ThreadPoolExecutor

from .common import OUT, ROOT, COST, REASONING, append_jsonl, chat, extract_json, read_jsonl
from . import twinhints as TH

DIR = OUT / "cascade_v1"
E5 = "sft_twins280_deepseek_med"
E8 = "sft_twins277_deepseek_med_memrenamed"
E12 = OUT / "twinhints_v1"
STAGES = ("anchor", "own_unaided", "own_hinted", "teacher")


def e5_manifest(): return json.loads((OUT / "sft_twins280_manifest.json").read_text())


def rows(name):
    """{id: (call_row, think_row)} of a packaged set."""
    d = {v: {r["id"]: r for r in read_jsonl(OUT / name / f"sft_{v}.jsonl")} for v in ("call", "think")}
    return {i: (d["call"][i], d["think"][i]) for i in d["think"]}


def mem_targeted():
    """E5's memory twins that need renamed-API rollouts: every targeted one, plus anchors E8's base never passed on the renamed API."""
    R, R8 = rows(E5), rows(E8)
    return sorted(i for i, (_, th) in R.items() if th["capability"] == "memory" and (th["role"] == "targeted" or i not in R8))


def cmd_tasks(_):
    J = TH.items(); T = {}
    for tid in mem_targeted():
        t = dict(J[tid]["task"], interface="renamed")
        T[tid] = {"task": t, "capability": "memory", "hints": {"none": []}}
    old = json.loads((DIR / "tasks.json").read_text()) if (DIR / "tasks.json").exists() else {}
    for tid in T:   # keep hints already written
        if "deepseek" in old.get(tid, {}).get("hints", {}): T[tid]["hints"]["deepseek"] = old[tid]["hints"]["deepseek"]
    DIR.mkdir(parents=True, exist_ok=True); (DIR / "tasks.json").write_text(json.dumps(T, ensure_ascii=False))
    print(f"{len(T)} renamed-API memory tasks -> {DIR / 'tasks.json'}")


def attempts(arm):
    return [x for p in sorted(DIR.glob("student*.jsonl")) for x in read_jsonl(p) if x["arm"] == arm and x.get("hint_mode") == "prefill"]


def card(tid, x, fail):
    """twinhints.card for a memory twin, on the renamed interface; the failed attempt is the base's unaided renamed-API try."""
    from .memory_renamed import DOCS
    ep = x["task"]["episode"]
    c = {"id": tid, "n_hints": TH.n_turns(x["task"]),
         "tools": "\n".join(f"- {d['name']}({', '.join(d['parameters']['properties'])}): {d['description'].split('. ', 1)[1][:160]}" for d in DOCS)}
    if ep["kind"] == "R":
        c.update(kind="memory recall: answer a question about the user from notes saved in earlier chats",
                 user_turns=[ep["question"]], notes_at_start={"pinned_notes": ep["snapshot"].get("core_memory"), "notebook": ep["snapshot"].get("archival_memory")},
                 correct_behaviour={"stored_in": {"core": "pinned notes", "archival": "notebook", "none": "nowhere"}.get(ep["where"], ep["where"]),
                                    "label": (ep.get("fact") or {}).get("key"), "accepted_answers": ep["aliases"],
                                    "rules": "final reply is {'answer': ..., 'context': ...}; for Notebook facts find or list the Notebook "
                                             "labels, then read that label; if nothing is stored, search before answering 'I do not know'"})
    else:
        c.update(kind="memory write: the user shares personal details; save what a later chat will need",
                 user_turns=ep["turns"], notes_at_start={"pinned_notes": ep["snapshot"].get("core_memory"), "notebook": ep["snapshot"].get("archival_memory")},
                 correct_behaviour={"must_be_saved": [{"label": f["key"], "where": {"core": "pinned notes", "archival": "notebook"}.get(f["tier"], f["tier"]),
                                                       "value": f["answer"]} for f in ep["due"]],
                                    "rules": "save so a label search finds it later; never wipe or lose existing notes; edit an outdated "
                                             "note; end each turn with a short plain-text reply, not a call"})
    conv = fail.get("conversation") or []
    last = next((m["content"] for m in reversed(conv) if m["role"] == "assistant" and m["content"].strip()), "")
    c["failed_attempt"] = {"final_reply": last[:1200], "marked_wrong_because": (fail.get("why") or "")[:400]}
    return c


def cmd_hints(a):
    T = json.loads((DIR / "tasks.json").read_text()); out = DIR / "hints_deepseek.jsonl"
    first = {}
    for x in attempts("none"): first.setdefault(x["train_id"], x)
    passed = {x["train_id"] for x in attempts("none") if x["valid"]}
    have = {x["train_id"] for x in read_jsonl(out) if x["ok"]}; tries = collections.Counter(x["train_id"] for x in read_jsonl(out))
    todo = [t for t in T if t in first and t not in passed and t not in have and tries[t] < 3]
    REASONING[TH.HINT_MODEL] = {"effort": "medium"}
    print(f"[cascade] {len(first)} tried unaided, {len(passed)} passed; DeepSeek hints for {len(todo)}", file=sys.stderr)

    def one(tid):
        c = card(tid, T[tid], first[tid]); t0 = time.time()
        for _ in range(3 - tries[tid]):
            try:
                r = chat([{"role": "system", "content": TH.BRIEF}, {"role": "user", "content": json.dumps(c, ensure_ascii=False, default=str)}],
                         reasoning=True, temperature=0.7, max_tokens=6000, json_mode=True, model=TH.HINT_MODEL)
                h = extract_json(r["content"]).get("hints"); why = TH.check_hints(h, c["n_hints"], T[tid]["task"])
            except Exception as e: h, why = None, f"{type(e).__name__}: {str(e)[:200]}"
            append_jsonl(out, {"train_id": tid, "writer": TH.HINT_MODEL, "interface": "renamed", "hints": h, "ok": not why, "why": why,
                               "seconds": round(time.time() - t0, 1)})
            if not why: return True
        return False
    with ThreadPoolExecutor(a.workers) as ex: ok = sum(ex.map(one, todo))
    H = {x["train_id"]: x["hints"] for x in read_jsonl(out) if x["ok"]}
    for tid in T:
        if tid in H: T[tid]["hints"]["deepseek"] = H[tid]
    (DIR / "tasks.json").write_text(json.dumps(T, ensure_ascii=False))
    print(f"[cascade] {ok}/{len(todo)} new hints ok; {sum('deepseek' in v['hints'] for v in T.values())} tasks carry a hint; "
          f"cost ${COST['usd']:.3f}", file=sys.stderr)


def cmd_package(a):
    from transformers import AutoTokenizer
    from .package_twins import BASE_TOKENIZER, MAX_TOKENS
    from .render import rows_for
    tok = AutoTokenizer.from_pretrained(BASE_TOKENIZER); tok = getattr(tok, "tokenizer", tok)
    J = TH.items(); R5, R8 = rows(E5), rows(E8); left = collections.Counter()
    base_pass = {}
    for x in read_jsonl(OUT / "twins_v1" / "base_accepted.jsonl"): base_pass.setdefault(x["train_id"], x["conversation"])
    e12 = {}
    for p in sorted(E12.glob("student*.jsonl")):
        for x in read_jsonl(p):
            if x["arm"] == "deepseek" and x.get("hint_mode") == "prefill" and x["valid"] and x.get("conversation"): e12.setdefault(x["train_id"], x["conversation"])
    mine = {arm: {} for arm in ("none", "deepseek")}
    for arm in mine:
        for x in attempts(arm):
            if x["valid"] and x.get("conversation"): mine[arm].setdefault(x["train_id"], x["conversation"])

    def own(tid, conv, stage, cap):
        if not conv: return None
        asst = [m for m in conv if m["role"] == "assistant"]
        if any(len(m.get("reasoning") or "") > TH.LONG_THOUGHT for m in asst): left[f"{cap} {stage}: thought over {TH.LONG_THOUGHT} chars"] += 1; return None
        t = J[tid]["task"]
        call, think = rows_for({"id": tid, "type": t["type"], "category": t["category"], "conversation": conv}, filler=False)
        n = len(tok(think["text"])["input_ids"]) + 1
        if n > MAX_TOKENS: left[f"{cap} {stage}: over {MAX_TOKENS} tokens"] += 1; return None
        th = [len(m.get("reasoning") or "") for m in asst if m.get("reasoning")]
        meta = {"capability": cap, "role": stage, "teacher": "cascade",
                "thought_source": "base, opened by the deepseek hint" if stage == "own_hinted" else "base",
                "hint_source": "deepseek" if stage == "own_hinted" else "none", "n_tokens": n,
                "thought_per_turn": int(statistics.median(th)) if th else 0, **({"interface": "renamed"} if cap == "memory" else {})}
        return {**call, **meta}, {**think, **meta}

    def kept(pair, stage):
        cl, th = pair
        meta = {"role": stage, "teacher": "cascade", "source_set": th.get("interface") and E8 or E5}
        return {**cl, **meta}, {**th, **meta}

    out, stage_of, missing = [], {}, []
    for tid, (_, th) in sorted(R5.items()):
        cap, role = th["capability"], th["role"]
        mem = cap == "memory"
        src = R8.get(tid) if mem else R5[tid]
        if role == "anchor" and src:
            cands = [("anchor", lambda src=src: kept(src, "anchor"))]
        else:   # targeted, or a memory anchor with no renamed-API base pass in E8
            cands = [("own_unaided", lambda: own(tid, mine["none"].get(tid) if mem else base_pass.get(tid) if TH._pattern(J[tid]).startswith("P") else None, "own_unaided", cap)),
                     ("own_hinted", lambda: own(tid, (mine["deepseek"] if mem else e12).get(tid), "own_hinted", cap)),
                     ("teacher", lambda: (lambda src: kept(src, "teacher") if src else None)(R8.get(tid) if mem else R5[tid]))]
        for stage, f in cands:
            r = f()
            if r: out.append(r); stage_of[tid] = stage; break
        else: missing.append(tid)
    cnt = collections.Counter(f"{r[1]['capability']}/{r[1]['role']}" for r in out)
    if a.dry:
        print(len(out), "rows (dry run, nothing written)", json.dumps(dict(sorted(cnt.items())), indent=1), "\nunsolved:", missing,
              "\nfell through:", dict(left), file=sys.stderr); return
    n = len(out); name = f"cascade{n}_deepseek"; d = OUT / f"sft_{name}"; d.mkdir(parents=True, exist_ok=True)
    for k, v in enumerate(("call", "think")):
        (d / f"sft_{v}.jsonl").write_text("".join(json.dumps(r[k], ensure_ascii=False) + "\n" for r in out))
    slug = f"cs682-train-cascade{n}-deepseek"
    (d / "dataset-metadata.json").write_text(json.dumps({
        "title": slug, "id": f"{a.kaggle_user}/{slug}", "licenses": [{"name": "CC-BY-SA-4.0"}],
        "subtitle": f"E13: {n} twin rows, own pass, else hinted own pass, else DeepSeek"[:80],
        "description": "CS682 E13 (2026-12-10). E5's 280 Claude-written twin tasks (memory on a renamed memory API). One row per task, "
                       "the first that exists of: the base Gemma 4 E2B's own pass; its pass with a DeepSeek hint opening its thought; "
                       "DeepSeek V4.1 Flash's own verified trajectory. Gemma 4 chat template. Train with --types ABCD."}, indent=1))
    cnt = collections.Counter(f"{r[1]['capability']}/{r[1]['role']}" for r in out)
    man = {"targeted_shared": sorted(r[1]["id"] for r in out if r[1]["role"] != "anchor"),
           "anchors": sorted(r[1]["id"] for r in out if r[1]["role"] == "anchor"), "teachers": ["cascade"], "max_tokens": MAX_TOKENS,
           "stage_of": stage_of, "left_out_unsolved": missing, "fell_through": dict(left),
           "sets": {"cascade": {"dir": str(d.relative_to(ROOT)), "slug": slug, "rows": n, "by_capability_role": dict(sorted(cnt.items())),
                                "max_tokens": max(r[1]["n_tokens"] for r in out)}}}
    (OUT / f"sft_{name}_manifest.json").write_text(json.dumps(man, indent=1))
    print(n, "rows ->", d, "\n", json.dumps(dict(sorted(cnt.items())), indent=1), "\nunsolved:", missing, "\nfell through:", dict(left), file=sys.stderr)


def cmd_stats(_):
    T = json.loads((DIR / "tasks.json").read_text())
    for arm in ("none", "deepseek"):
        att = attempts(arm); ok = {x["train_id"] for x in att if x["valid"]}
        leak = sum(x["why"].startswith("thought mentions the hint") for x in att)
        print(f"{arm:8s} attempts {len(att)}, tasks tried {len({x['train_id'] for x in att})}, passed {len(ok)} of {len(T)}, leak-rejected {leak}")


def main():
    ap = argparse.ArgumentParser(); sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("tasks"); sub.add_parser("stats")
    p = sub.add_parser("hints"); p.add_argument("--workers", type=int, default=8)
    p = sub.add_parser("package"); p.add_argument("--kaggle-user", default="zavcodes"); p.add_argument("--dry", action="store_true")
    a = ap.parse_args()
    {"tasks": cmd_tasks, "hints": cmd_hints, "package": cmd_package, "stats": cmd_stats}[a.cmd](a)


if __name__ == "__main__":
    main()
