"""Training twins (docs/methodology/02_training_data.md) and the twin table data/train/twins.{csv,json}.

  TWINS_SET=v1 (default) uv run python -m src.traingen.twins export   # src/traingen/twins_v1/*.py -> data/train/twins_v1/tasks.json
  uv run python -m src.traingen.twins check --module single3a          # validate ONE module (writers; writes nothing)
  uv run python -m src.traingen.twins run [--workers 2] [--ids a,b]    # base check, <= 2 samples (resumable)
  uv run python -m src.traingen.twins teach --teacher deepseek_med|gemma31b   # up to 3 tries per targeted twin
  uv run python -m src.traingen.twins table                            # data/train/twins.{csv,json}: every data/train/twins_v*
  uv run python -m src.traingen.twins pipeline                         # loop: export -> run -> teach x2 -> table (stop: touch DIR/STOP)

Types: A call, B abstain (gen_single), C multi-turn on src/traingen/envs (gen_multiturn), D memory: a persona + one of its
episodes, selected by {"kind": "R", "fact": "f3"} / {"kind": "W", "session": 2} / {"kind": "R", "never": 0} (gen_memory).

A twin is a NEW task written by Claude Code for one base-wrong train_source item (`twin_of`; data/eval/assignment_v1.json).
It keeps the parent's failure mechanism and difficulty in a new domain, with new names and values, and must pass the BFCL
leak check (src/traingen/leakcheck.py: names, parameter sets, 8-grams, TF-IDF < 0.6). The parent's label is the greedy
thinking-on base run (Kaggle cs682-eval-base-think); the twin itself is measured here:
  base    sequential, at most 2 samples of the bnb base (thinking on, T 0.7) through the same BFCL prompt-mode loop
          (2026-11-30 rule): sample 1 fails -> targeted, stop | pass then fail -> targeted | pass, pass -> anchor
  teacher targeted twins only: `teach` (DeepSeek medium and Gemma 4 31B, up to 3 tries each). Kimi is held back.
Role: targeted (target: a teacher's verified trajectory), anchor (target: the base's own passing trace), nothing is dropped.
Twins run before 2026-11-30 have 3-4 base samples; the rule reads the first 1-2 and keeps the rest as base_extra.
"""
import argparse, collections, copy, csv, importlib, json, os, pkgutil, sys, time, traceback
from concurrent.futures import ThreadPoolExecutor, as_completed

from .common import COST, FALLBACK_MODEL, OUT, ROOT, STUDENT_MODEL, TEACHER_MODEL, append_jsonl, read_jsonl

SET = os.environ.get("TWINS_SET", "v1")
DIR = OUT / f"twins_{SET}"
PREFIX = f"tw{SET[1:]}"
SHORT = {TEACHER_MODEL: "deepseek", FALLBACK_MODEL: "kimi", STUDENT_MODEL: "base"}
BASE_SAMPLES = 2          # at most; sample 1 failing ends the check (see base_role)
# Teacher schedule (docs/report/teacher_search.md, 2026-11-29): Kimi K3.1 Pro, ONE call per twin, no retry; if it fails the
# twin is too hard. The old schedule (DeepSeek x3, then Kimi once) produced batch-1's rows: TWINS_TEACHER=deepseek_then_kimi.
SCHEDULES = {"none": [],   # base difficulty check only; teachers run separately with `twins teach`
             "kimi_once": [(FALLBACK_MODEL, 0.6)],
             "deepseek_then_kimi": [(TEACHER_MODEL, 0.6), (TEACHER_MODEL, 0.9), (TEACHER_MODEL, 1.0), (FALLBACK_MODEL, 0.6)]}
TEACHER = SCHEDULES[os.environ.get("TWINS_TEACHER", "none")]
EVAL_CSV = ROOT / "data/eval/pool_v0.csv"


def _episode(t):
    """D twins: resolve the selected episode of the persona (gen_memory.episodes), so every attempt sees the same one."""
    from .gen_memory import episodes
    sel = t["select"]; eps = episodes(t["persona"])
    if sel["kind"] == "W": hit = [e for e in eps if e["kind"] == "W" and e["session"] == sel["session"]]
    elif "never" in sel: hit = [e for e in eps if e["kind"] == "R" and e["fact"] is None][sel["never"]:sel["never"] + 1]
    else: hit = [e for e in eps if e["kind"] == "R" and e["fact"] and e["fact"]["id"] == sel["fact"]]
    assert len(hit) == 1, f"{t['task_id']}: episode {sel} not found (superseded fact?)"
    return hit[0]


def authored(only=None, skip_broken=False):
    """Every twin of every module (or of `only`). skip_broken: a module that fails to import (a writer is mid-edit) is skipped."""
    pkg = importlib.import_module(f".twins_{SET}", __package__)
    out = []
    for m in pkgutil.iter_modules(pkg.__path__):
        if only and m.name != only: continue
        try: tasks = copy.deepcopy(importlib.import_module(f".twins_{SET}.{m.name}", __package__).TASKS)
        except Exception as e:
            if not skip_broken: raise
            print(f"[twins] skip module {m.name}: {type(e).__name__}: {str(e)[:200]}", file=sys.stderr); continue
        for t in tasks:
            t["train_id"] = f"{PREFIX}_{t['task_id']}"; t["task_id"] = f"{t['category']}_{PREFIX}{t['task_id']}"; t["_module"] = m.name
            if t["type"] == "C": t.setdefault("query", t["turns"][0])
            if t["type"] == "D":
                t["episode"] = _episode(t)
                t.setdefault("query", t["episode"].get("question") or t["episode"]["turns"][0])
            out.append(t)
    return out


def leak(t):
    from . import leakcheck
    if t["type"] in "AB": return leakcheck.check(t["functions"], t["query"])
    if t["type"] == "C": return leakcheck.check([], " ".join(t["turns"]))
    p = t["persona"]; return leakcheck.check([], " ".join(m for s in p["sessions"] for m in s) + " " + t["query"])


def _words(t):
    """Request words; for memory twins the persona's sessions (twins of one persona share them and are not compared)."""
    txt = (" ".join(t["turns"]) if t["type"] == "C" else " ".join(m for se in t["persona"]["sessions"] for m in se)
           if t["type"] == "D" else str(t["query"]))
    return set(w for w in "".join(c.lower() if c.isalnum() else " " for c in txt).split() if len(w) > 2)


def near_duplicates(T, against):
    """Twins whose request (memory: persona) shares >= 80% of its words (Jaccard) with another twin's: writers copying each other."""
    out = collections.defaultdict(list)
    W = {t["train_id"]: _words(t) for t in against}
    for t in T:
        a = W.get(t["train_id"]) or _words(t)
        for o in against:
            if o["train_id"] == t["train_id"] or not a: continue
            if t["type"] == "D" and o["type"] == "D" and t["persona"]["pid"] == o["persona"]["pid"]: continue
            b = W[o["train_id"]]
            if b and len(a & b) / len(a | b) >= 0.8: out[t["train_id"]].append(o["train_id"])
    return out


def validate(T, everyone):
    """{train_id: [errors]} for the twins T; ids and near-duplicates are checked against `everyone` (all modules)."""
    from .validate_tasks import check_A, check_B, check_C, check_D, findable_on_gold
    ev = {r["id"]: r for r in csv.DictReader(open(EVAL_CSV))}
    asg = ROOT / "data/eval/assignment_v1.json"   # docs/methodology/01_test_set.md rule 1: twins only from train_source
    use = json.load(open(asg))["assigned_to"] if asg.exists() else {}
    report = {}
    ids = collections.Counter(t["train_id"] for t in everyone)
    dup = near_duplicates(T, everyone)
    for t in T:
        errs = [f"duplicate id {t['train_id']}"] if ids[t["train_id"]] > 1 else []
        if dup.get(t["train_id"]): errs.append(f"near-duplicate request of {dup[t['train_id']][:3]}")
        try: errs += {"A": check_A, "B": check_B, "C": check_C, "D": lambda t: check_D(t["persona"]) + findable_on_gold(t["persona"])}[t["type"]](t)
        except Exception as e: errs.append(f"checker crashed: {type(e).__name__}: {str(e)[:200]}")
        for i in t["twin_of"]:
            if i not in ev: errs.append(f"twin_of {i} is not in the eval set")
            elif ev[i]["base_think"] == "right": errs.append(f"twin_of {i} is base-right")
            elif use and use.get(i) != "train_source": errs.append(f"twin_of {i} is in {use.get(i)}, not train_source")
        ok, why, sim = leak(t)
        if not ok: errs.append(f"leak: {why}")
        t["max_tfidf"] = round(sim, 3)
        report[t["train_id"]] = errs
    return report


def cmd_check(a):
    """Writers: validate one module (all checks of export) without writing anything. Exit 1 if any twin fails."""
    T = authored(only=a.module)
    if not T: sys.exit(f"no twins in module {a.module}")
    everyone = [t for t in authored(skip_broken=True) if t["_module"] != a.module] + T
    bad = {k: v for k, v in validate(T, everyone).items() if v}
    print(f"[check] {a.module}: {len(T)} twins, {len(bad)} with errors")
    for k, v in bad.items(): print(" ", k, v)
    sys.exit(1 if bad else 0)


def cmd_export(a=None):
    T = authored(skip_broken=bool(getattr(a, "skip_broken", False)))
    report = validate(T, T)
    bad = {k: v for k, v in report.items() if v}
    DIR.mkdir(parents=True, exist_ok=True)
    json.dump(T, open(DIR / "tasks.json", "w"), indent=1, ensure_ascii=False)
    json.dump({"ok": not bad, "tasks": len(T), "errors": bad}, open(DIR / "validation.json", "w"), indent=1)
    print(f"[twins] {len(T)} tasks, {len(bad)} with errors -> {DIR.relative_to(ROOT)}")
    for k, v in bad.items(): print(" ", k, v)
    return not bad


def solve(t, k, temp, model):
    from . import gen_memory, gen_multiturn, gen_single
    try:
        if t["type"] == "C": v, _reply, conv = gen_multiturn.solve_and_verify(t, k, temp, model=model)
        elif t["type"] == "D": v, _reply, conv = gen_memory.solve_and_verify(t["persona"], t["episode"], f"{t['task_id']}a{k}", temp, model=model)
        else: v, _reply, conv = gen_single.solve_and_verify(t, k, temp, model=model)
    except Exception as e: v, conv = {"valid": False, "why": f"rollout error {type(e).__name__}: {str(e)[:300]}"}, []
    return v, conv


def run_one(t, have):
    """Base samples not yet taken, then the teacher schedule until a pass. Every attempt goes to attempts.jsonl."""
    done = [a for a in have if a["train_id"] == t["train_id"]]
    base_done = sorted((a for a in done if a["who"] == "base"), key=lambda a: a["attempt"])
    first = base_done[0]["valid"] if base_done else None
    for k in range(len(base_done), BASE_SAMPLES):
        if k == 1 and not first: break   # sample 1 failed: targeted, no second sample
        t0 = time.time(); v, conv = solve(t, 100 + k, 0.7, STUDENT_MODEL)
        if v["why"].startswith("rollout error"):   # server down / out of memory: not a base answer; retried next run
            raise RuntimeError(f"{t['train_id']} base sample {k}: {v['why'][:200]}")
        if k == 0: first = v["valid"]
        append_jsonl(DIR / "attempts.jsonl", {"train_id": t["train_id"], "who": "base", "model": STUDENT_MODEL, "attempt": k, "temp": 0.7,
                                              "valid": v["valid"], "why": v["why"], "seconds": round(time.time() - t0, 1),
                                              "reply": conv[-1]["content"][:1500] if conv else "",
                                              "thought_chars": len(conv[-1].get("reasoning", "")) if conv else 0})
        if v["valid"] and SET != "v0":   # full passing student trajectory: the anchor row's target if the twin ends at 3/3
            append_jsonl(DIR / "base_accepted.jsonl", {"train_id": t["train_id"], "task_id": t["task_id"], "attempt": k, "temp": 0.7,
                                                       "task": t, "conversation": conv})
    if any(a["who"] != "base" and a["valid"] for a in done): return "teacher_done"
    if not TEACHER: return "base_checked"
    base = [x for x in read_jsonl(DIR / "attempts.jsonl") if x["train_id"] == t["train_id"] and x["who"] == "base"]
    if SET != "v0" and base_role(base) != "targeted": return "base_easy"
    tried = {(a["model"], float(a["temp"])) for a in done if a["who"] != "base"}
    for k, (model, temp) in enumerate(TEACHER):
        if (model, temp) in tried: continue   # resumable; a twin already given its one Kimi call is never called again
        t0 = time.time(); v, conv = solve(t, k, temp, model)
        append_jsonl(DIR / "attempts.jsonl", {"train_id": t["train_id"], "who": SHORT[model], "model": model, "attempt": k, "temp": temp,
                                              "valid": v["valid"], "why": v["why"], "seconds": round(time.time() - t0, 1),
                                              "reply": conv[-1]["content"][:1500] if conv else ""})
        if v["valid"]:
            append_jsonl(DIR / "accepted.jsonl", {"train_id": t["train_id"], "task_id": t["task_id"], "teacher": SHORT[model],
                                                  "teacher_model": model, "temp": temp, "attempt": k, "task": t, "conversation": conv})
            return SHORT[model]
    return "unsolved"


def cmd_run(a):
    val = json.load(open(DIR / "validation.json"))
    T = [t for t in json.load(open(DIR / "tasks.json")) if t["train_id"] not in val["errors"]]
    if a.ids: T = [t for t in T if t["train_id"] in a.ids.split(",") or t["task_id"] in a.ids.split(",")]
    have = read_jsonl(DIR / "attempts.jsonl")
    if a.limit:   # only the first N twins whose base check is unfinished (the pipeline's round size)
        att = collections.defaultdict(list)
        for x in have: att[x["train_id"]].append(x)
        T = [t for t in T if base_role(_base(t["train_id"], att)[0]) is None][:a.limit]
    print(f"[twins] {len(T)} tasks", file=sys.stderr)
    res = collections.Counter(); t0 = time.time()
    with ThreadPoolExecutor(a.workers) as ex:
        futs = {ex.submit(run_one, t, have): t for t in T}
        for i, f in enumerate(as_completed(futs), 1):
            try: r = f.result()
            except Exception: r = "crash"; traceback.print_exc()
            res[r] += 1
            if i % 5 == 0 or i == len(futs):
                print(f"[twins] {i}/{len(futs)} {dict(res)} cost=${COST['usd']:.3f} {time.time() - t0:.0f}s", file=sys.stderr)
    append_jsonl(DIR / "costs.jsonl", {"stage": "run", "usd": round(COST["usd"], 4), "calls": COST["calls"], "seconds": round(time.time() - t0)})




def capability(t):
    """The eval capability the twin trains, from its parent's BFCL id (rv siblings that call are still relevance twins)."""
    p = t["twin_of"][0]
    return ("memory" if p.startswith("memory") else "multi_turn" if p.startswith("multi_turn") else
            "relevance" if "irrelevance" in p else "single_turn")


# Teachers compared on the same tasks (docs/report/teacher_search.md, 2026-11-29 plan): each gets up to 3 tries per twin the
# base fails (base <= 1/3), T 0.6 / 0.9 / 1.0, stop at the first pass. Rows: data/train/twins_v1/teach_<name>.jsonl.
TEACHERS = {"deepseek_med": (TEACHER_MODEL, {"effort": "medium"}),
            "gemma31b": ("google/gemma-4-31b-it", {"enabled": True})}
TEACH_TEMPS = [0.6, 0.9, 1.0]
LEGACY = {"deepseek": "deepseek_v0", "kimi": "kimi"}   # attempts.jsonl teacher calls made before the two-teacher plan


def _thoughts(conv):
    return [len(m.get("reasoning") or "") for m in conv or [] if m.get("role") == "assistant"]


def _per_turn(conv):
    import statistics
    th = [x for x in _thoughts(conv) if x]
    return int(statistics.median(th)) if th else 0


def _base(tid, att):
    """The samples the rule reads (1 if the first failed, else 2) and the rest (older 3-4-sample twins) as extras."""
    b = sorted((x for x in att.get(tid, []) if x["who"] == "base"), key=lambda x: x["attempt"])
    n = 1 if b and not b[0]["valid"] else BASE_SAMPLES
    return b[:n], b[n:]


def base_role(b):
    """b = the rule's samples (_base). None while the check is incomplete."""
    if b and not b[0]["valid"]: return "targeted"
    if len(b) < BASE_SAMPLES: return None
    return "anchor" if all(x["valid"] for x in b) else "targeted"


def cmd_teach(a):
    from . import common
    name = a.teacher; model, body = TEACHERS[name]; common.REASONING[model] = body
    out = DIR / f"teach_{name}.jsonl"
    val = json.load(open(DIR / "validation.json"))
    att = collections.defaultdict(list)
    for x in read_jsonl(DIR / "attempts.jsonl"): att[x["train_id"]].append(x)
    done = collections.defaultdict(list)
    for x in read_jsonl(out): done[x["train_id"]].append(x)
    T = []
    for t in json.load(open(DIR / "tasks.json")):
        b, _ = _base(t["train_id"], att)
        if t["train_id"] in val["errors"] or base_role(b) != "targeted": continue
        if a.ids and t["train_id"] not in a.ids.split(","): continue
        D_ = done[t["train_id"]]
        if any(x["valid"] for x in D_) or len(D_) >= len(TEACH_TEMPS): continue
        T.append((t, len(D_)))
    print(f"[teach:{name}] {len(T)} twins to teach ({model}, reasoning={body})", file=sys.stderr)

    def one(job):
        t, k0 = job
        for k in range(k0, len(TEACH_TEMPS)):
            t0 = time.time(); v, conv = solve(t, 200 + k, TEACH_TEMPS[k], model)
            append_jsonl(out, {"train_id": t["train_id"], "teacher": name, "model": model, "reasoning": body, "attempt": k,
                               "temp": TEACH_TEMPS[k], "valid": v["valid"], "why": v["why"], "seconds": round(time.time() - t0, 1),
                               "thought_per_turn": _per_turn(conv), "thoughts": _thoughts(conv),
                               "reply": conv[-1]["content"][:1500] if conv else "", "conversation": conv if v["valid"] else None})
            if v["valid"]: return f"pass@{k + 1}"
        return "fail"
    res = collections.Counter(); t0 = time.time()
    with ThreadPoolExecutor(a.workers) as ex:
        for i, r in enumerate(ex.map(one, T), 1):
            res[r] += 1
            if i % 10 == 0 or i == len(T): print(f"[teach:{name}] {i}/{len(T)} {dict(res)} cost=${COST['usd']:.3f} {time.time() - t0:.0f}s", file=sys.stderr)
    append_jsonl(DIR / "costs.jsonl", {"stage": f"teach_{name}", "usd": round(COST["usd"], 4), "calls": COST["calls"], "seconds": round(time.time() - t0)})


def role(b):
    return base_role(b) or "running"


def _cell(xs):
    """One teacher's outcome on one twin: 'pass@2 · 340' (try, thought chars per model turn), 'fail x3', or ''."""
    if not xs: return ""
    xs = sorted(xs, key=lambda x: x["attempt"])
    ok = [x for x in xs if x["valid"]]
    if ok: return f"pass@{xs.index(ok[0]) + 1} · {ok[0].get('thought_per_turn') or _per_turn(ok[0].get('conversation'))}"
    return f"fail x{len(xs)}"


def cmd_table(_):
    """data/train/twins.csv (one short row per twin) + data/train/twins.json (everything per twin)."""
    ev = {r["id"]: r for r in csv.DictReader(open(EVAL_CSV))}
    rows, items = [], {}
    for D_ in sorted(d for d in OUT.glob("twins_v*") if (d / "tasks.json").exists()):
        val = json.load(open(D_ / "validation.json"))
        att = collections.defaultdict(list)
        for x in read_jsonl(D_ / "attempts.jsonl"): att[x["train_id"]].append(x)
        acc = {r["train_id"]: r for r in read_jsonl(D_ / "accepted.jsonl")}
        anc = collections.defaultdict(list)
        for r in read_jsonl(D_ / "base_accepted.jsonl"): anc[r["train_id"]].append(r)
        teach = {n: collections.defaultdict(list) for n in TEACHERS}
        for n in TEACHERS:
            for x in read_jsonl(D_ / f"teach_{n}.jsonl"): teach[n][x["train_id"]].append(x)
        for t in json.load(open(D_ / "tasks.json")):
            tid = t["train_id"]
            if tid in val["errors"] or not att[tid]: continue
            b, extra = _base(tid, att)
            r = role(b)
            bp = sum(x["valid"] for x in b) if r != "running" else None
            legacy = collections.defaultdict(list)
            for x in att[tid]:
                if x["who"] in LEGACY: legacy[LEGACY[x["who"]]].append(dict(x, thought_per_turn=_per_turn(acc[tid]["conversation"])
                                                                            if x["valid"] and tid in acc else 0))
            par = ev.get(t["twin_of"][0], {})
            anchor = next((x["conversation"] for x in anc[tid] if x["attempt"] < BASE_SAMPLES), None) if r == "anchor" else None
            rows.append({
                "train_id": tid, "capability": capability(t),
                "parent": f"{t['twin_of'][0]} · {par.get('error_type', '')}", "trap": t.get("trap", ""),
                "base": ("".join("✓" if x["valid"] else "✗" for x in b) + f" {bp}/{len(b)}") if bp is not None else "running",
                "role": r,
                **{n: _cell(teach[n][tid]) for n in TEACHERS},
                "other_teachers": " | ".join(f"{n} {_cell(xs)}" for n, xs in sorted(legacy.items())),
                "anchor_thought": _per_turn(anchor) if anchor else "",
                "query": " ".join(str(t["query"]).split())[:90]})
            keep = ("attempt", "temp", "valid", "why", "seconds", "reply")
            par_row = {"id": t["twin_of"][0], "error_type": par.get("error_type", ""), "base_greedy": par.get("base_think", ""),
                       "teacher_on_parent": par.get("teacher", "")}
            items[tid] = {"row": rows[-1], "parent": par_row, "bfcl_category": t["category"], "max_tfidf": t.get("max_tfidf"),
                          "task": {k: v for k, v in t.items() if k != "_module"},
                          "base": [{k: x.get(k) for k in keep + ("thought_chars",)} for x in b],
                          "base_extra": [{k: x.get(k) for k in keep} for x in extra],
                          "anchor_target": anchor,
                          "teachers": {n: [{k: x.get(k) for k in keep + ("model", "reasoning", "thought_per_turn", "thoughts", "conversation")}
                                           for x in sorted(teach[n][tid], key=lambda x: x["attempt"])] for n in TEACHERS},
                          "legacy_teachers": {n: {"attempts": [{k: x.get(k) for k in keep + ("model",)} for x in xs],
                                                  "target": acc[tid]["conversation"] if tid in acc and acc[tid]["teacher"] in
                                                  [k for k, v in LEGACY.items() if v == n] else None}
                                              for n, xs in legacy.items()}}
    order = ["memory", "multi_turn", "single_turn", "relevance"]
    rows.sort(key=lambda r: (order.index(r["capability"]), r["train_id"]))
    cnt = collections.Counter((r["capability"], r["role"]) for r in rows)
    meta = {"name": "twins", "updated": time.strftime("%Y-%m-%d"), "doc": "data/train/README.md",
            "base": "unsloth/gemma-4-E2B-it-unsloth-bnb-4bit (same files as Kaggle langzhelu/gemma-4-e2b-it-unsloth-bnb-4bit), "
                    "thinking on, T 0.7, BFCL prompt mode (src/llm/mac_server.py)",
            "teachers": {n: {"model": m, "reasoning": b, "temps": TEACH_TEMPS} for n, (m, b) in TEACHERS.items()},
            "legacy_teachers": {"deepseek_v0": f"{TEACHER_MODEL}, reasoning enabled, T 0.6/0.9/1.0 (batch 1)",
                                "kimi": f"{FALLBACK_MODEL}, one call (batch 1 too-hard twins; 8 batch-2 memory twins)"},
            "roles": "base check, at most 2 samples: targeted = sample 1 fails, or pass then fail (a teacher row if that teacher "
                     "passes); anchor = pass, pass (the base's own trace); nothing dropped (2026-11-30; before: 3 samples, 2/3 dropped)",
            "counts": {f"{c}/{r}": n for (c, r), n in sorted(cnt.items())}}
    json.dump({"meta": meta, "items": {r["train_id"]: items[r["train_id"]] for r in rows}},
              open(OUT / "twins.json", "w"), ensure_ascii=False, indent=1)
    with open(OUT / "twins.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    print(f"[table] {len(rows)} twins -> data/train/twins.{{csv,json}}")
    for c in order:
        line = {r: n for (cc, r), n in sorted(cnt.items()) if cc == c}
        solved = {n: sum(1 for r in rows if r["capability"] == c and r["role"] == "targeted" and r[n].startswith("pass")) for n in TEACHERS}
        print(f"  {c:12} {line}  teacher passes on targeted: {solved}")


def _parents():
    """train_source items the base got wrong (greedy thinking-on): the only allowed parents (CLAUDE.md data rules)."""
    ev = {r["id"]: r for r in csv.DictReader(open(EVAL_CSV))}
    use = json.load(open(ROOT / "data/eval/assignment_v1.json"))["assigned_to"]
    return {i: r for i, r in ev.items() if use.get(i) == "train_source" and r["base_think"] != "right"}


def cmd_parents(a):
    """Writers: the allowed parents of one capability, with failure type and how many twins already copy each."""
    P = _parents()
    used = collections.Counter(t["twin_of"][0] for t in authored(skip_broken=True))
    rows = sorted((i for i in P if capability({"twin_of": [i]}) == a.capability), key=lambda i: (used[i], P[i]["error_type"], i))
    for i in rows: print(f"{i}\t{P[i]['error_type']}\ttwins={used[i]}")
    print(f"[parents] {len(rows)} {a.capability} parents", file=sys.stderr)


def cmd_parent(a):
    """Writers: one parent's BFCL entry (question, functions, initial state) and ground truth. train_source only."""
    P = _parents()
    if a.id not in P: sys.exit(f"{a.id} is not an allowed parent (train_source and base-wrong only)")
    from bfcl_eval.utils import load_dataset_entry, load_ground_truth_entry
    cat = a.id.rsplit("_", 1)[0]
    e = next(x for x in load_dataset_entry(cat, include_language_specific_hint=False) if x["id"] == a.id)
    try: g = next((x for x in load_ground_truth_entry(cat) if x["id"] == a.id), None)
    except Exception: g = None
    print(json.dumps({"id": a.id, "error_type": P[a.id]["error_type"], "entry": e, "ground_truth": g}, indent=1, default=str)[:a.max_chars])


def cmd_pipeline(a):
    """Simple pipeline: every round, export what the writers have finished, base-check the new twins, run both teachers on
    the new targeted ones, rebuild the table. Every step is resumable, so a round only does new work. Stop: touch DIR/STOP."""
    import subprocess
    py = [sys.executable, "-m", "src.traingen.twins"]
    env = dict(os.environ, TWINS_SET=SET, TWINS_TEACHER="none")
    rnd = 0
    while not (DIR / "STOP").exists():
        rnd += 1; t0 = time.time()
        print(f"[pipeline] round {rnd} {time.strftime('%H:%M')}", file=sys.stderr, flush=True)
        steps = [["export", "--skip-broken"], ["run", "--workers", str(a.workers), "--limit", str(a.limit)]]
        steps += [["teach", "--teacher", n] for n in (a.teachers.split(",") if a.teachers else TEACHERS)] + [["table"]]
        for st in steps:
            r = subprocess.run(py + st, env=env, cwd=ROOT)
            if r.returncode and st[0] != "export": print(f"[pipeline] {st[0]} exited {r.returncode}", file=sys.stderr)
        if time.time() - t0 < a.every * 60 and not (DIR / "STOP").exists(): time.sleep(a.every * 60 - (time.time() - t0))
    print("[pipeline] STOP file found, done", file=sys.stderr)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    ex = sp.add_parser("export"); ex.add_argument("--skip-broken", action="store_true")
    ck = sp.add_parser("check"); ck.add_argument("--module", required=True)
    pl = sp.add_parser("pipeline"); pl.add_argument("--workers", type=int, default=2); pl.add_argument("--every", type=float, default=10,
                                                                                                   help="minutes between round starts")
    pl.add_argument("--teachers", default="", help="comma list of teachers to run (default: all in TEACHERS); deepseek_med since 2026-11-30")
    pl.add_argument("--limit", type=int, default=20, help="twins base-checked per round, so teachers and the table update often")
    ps = sp.add_parser("parents"); ps.add_argument("--capability", required=True, choices=["single_turn", "relevance", "multi_turn", "memory"])
    pa = sp.add_parser("parent"); pa.add_argument("id"); pa.add_argument("--max-chars", type=int, default=12000)
    r = sp.add_parser("run"); r.add_argument("--workers", type=int, default=3); r.add_argument("--ids", default="")
    r.add_argument("--limit", type=int, default=0, help="base-check at most N unfinished twins (0 = all)")
    sp.add_parser("table")
    te = sp.add_parser("teach"); te.add_argument("--teacher", required=True, choices=sorted(TEACHERS))
    te.add_argument("--workers", type=int, default=6); te.add_argument("--ids", default="")
    a = ap.parse_args()
    {"export": cmd_export, "check": cmd_check, "parents": cmd_parents, "parent": cmd_parent, "pipeline": cmd_pipeline, "run": cmd_run, "table": cmd_table, "teach": cmd_teach}[a.cmd](a)


if __name__ == "__main__":
    main()
