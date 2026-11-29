"""Pilot-200 v2: hand-written tasks (data/train/tasks_v2, by Claude Code) -> teacher trajectories -> code grading.

  uv run python -m src.traingen.run_v2 run [--only A,B,C,D] [--ids x,y] [--force-kimi id,..] [--workers 24]
  uv run python -m src.traingen.run_v2 render
  uv run python -m src.traingen.run_v2 status
  TRAINGEN_SET=v3 uv run python -m src.traingen.run_v2 run    # the 800-row add-on set (see sets.py)

Per task: DeepSeek V4.1 Flash up to 3 attempts (temperature 0.6 / 0.9 / 1.0); if none passes, Kimi K3.1 Pro up to 3 attempts.
A trajectory is accepted only if it passes BFCL's own checker + our stricter rules (bfcl_bridge / gen_memory verifiers).
No model writes or changes a task or a gold answer. Tasks failing all 6 attempts are listed as hard_unsolved in status.json
for a human (Claude Code) to inspect: fix a wrong gold or rewrite an unclear request in tasks_v2/*.py, then rerun (resumable).
Output: data/train/pilot_200_v2/{accepted,attempts,costs}.jsonl, status.json, sft_call.jsonl, sft_think.jsonl.
"""
import argparse, collections, json, sys, threading, time, traceback
from concurrent.futures import ThreadPoolExecutor, as_completed

from .common import COST, COST_BY_MODEL, FALLBACK_MODEL, OUT, STUDENT_MODEL, TEACHER_MODEL, append_jsonl, read_jsonl

from .sets import NAME as SET, OUT_DIR as DIR, TASK_DIR, tasks as _tasks
SCHEDULE = [(TEACHER_MODEL, 0.6), (TEACHER_MODEL, 0.9), (TEACHER_MODEL, 1.0),
            (FALLBACK_MODEL, 0.6)]   # Kimi: one try only (cost, 2026-11-28)
SHORT = {TEACHER_MODEL: "deepseek", FALLBACK_MODEL: "kimi", STUDENT_MODEL: "student"}
# v4: the student (local bnb base, thinking on) first: 3 samples at T 0.7 (memory: 1, the base solves ~10% of memory items),
# stop at the first that passes; then the teachers as before. Needs src/llm/mac_server.py on STUDENT_URL.
STUDENT_TRIES = {"A": 3, "B": 3, "C": 3, "D": 1}


def schedule(j):
    if SET != "v4": return SCHEDULE
    return [(STUDENT_MODEL, 0.7)] * STUDENT_TRIES[j["type"]] + SCHEDULE
_lock = threading.Lock()


def jobs():
    """Every task as one job dict {id, type, category, slot, task, solve(attempt, temp, model)}."""
    from . import gen_single, gen_multiturn, gen_memory
    from .validate_tasks import d_pick
    T = _tasks().load(); out = []
    for typ in "AB":
        for t in T[typ]:
            t = dict(t, task_id=f"{t['category']}_{t['task_id']}", slot=t["category"])
            out.append({"id": t["task_id"], "type": typ, "category": t["category"], "slot": t["category"], "task": t,
                        "solve": (lambda t: lambda k, temp, m: gen_single.solve_and_verify(t, k, temp, model=m)[::2])(t)})
    for t in T["C"]:
        t = dict(t, task_id=f"multi_turn_base_{t['task_id']}", slot="multi_turn_base")
        out.append({"id": t["task_id"], "type": "C", "category": "multi_turn_base", "slot": "multi_turn_base", "task": t,
                    "solve": (lambda t: lambda k, temp, m: gen_multiturn.solve_and_verify(t, k, temp, model=m)[::2])(t)})
    for x in d_pick(T["D"]):
        p, ep = x["persona"], x["episode"]
        tid = f"memory_kv_{x['pid']}{x['slot'].replace('_', '').lower()}{x['j']}"
        task = {"task_id": tid, "type": "D", "category": "memory_kv", "slot": f"memory_kv:{x['slot']}", "persona": p["pid"],
                "scenario": p["scenario"], "episode": ep}
        out.append({"id": tid, "type": "D", "category": "memory_kv", "slot": f"memory_kv:{x['slot']}", "task": task,
                    "solve": (lambda p, ep, tid: lambda k, temp, m: gen_memory.solve_and_verify(p, ep, f"{tid}a{k}", temp, model=m)[::2])(p, ep, tid)})
    return out


def run_one(j, force_kimi=False):
    sched = [s for s in SCHEDULE if s[0] == FALLBACK_MODEL] if force_kimi else schedule(j)
    last = ""
    for k, (model, temp) in enumerate(sched):
        t0 = time.time()
        try: v, conv = j["solve"](k, temp, model)
        except Exception as e:
            v, conv = {"valid": False, "why": f"rollout error {type(e).__name__}: {str(e)[:300]}"}, []
        append_jsonl(DIR / "attempts.jsonl", {"task_id": j["id"], "slot": j["slot"], "type": j["type"], "attempt": k,
                                               "teacher": SHORT[model], "temp": temp, "valid": v["valid"], "why": v["why"],
                                               "seconds": round(time.time() - t0, 1),
                                               "last_reply": (conv[-1]["content"][:1500] if conv else "")})
        if v["valid"]:
            rec = {"id": j["id"], "slot": j["slot"], "type": j["type"], "category": j["category"], "attempt": k,
                   "teacher": SHORT[model], "teacher_model": model, "temp": temp, "task": j["task"], "conversation": conv}
            append_jsonl(DIR / "accepted.jsonl", rec)
            return SHORT[model]
        last = v["why"]
    return "hard_unsolved"


def cmd_run(a):
    import json as _j
    val = _j.load(open(TASK_DIR / "validation.json"))
    partial = SET == "v4" and not val.get("errors") and not val.get("leaks")   # v4: reused tasks may run before the new ones exist
    if not val.get("ok") and not partial: sys.exit("validate_tasks has not passed; run `python -m src.traingen.validate_tasks` first")
    if not val.get("ok"): print(f"[v4] counts not complete yet ({val.get('bad_counts')}); running the tasks that exist", file=sys.stderr)
    DIR.mkdir(parents=True, exist_ok=True)
    done = {r["id"] for r in read_jsonl(DIR / "accepted.jsonl")}
    J = [j for j in jobs() if j["id"] not in done]
    if a.only: J = [j for j in J if j["type"] in a.only.split(",")]
    if a.ids: J = [j for j in J if j["id"] in a.ids.split(",") or any(j["id"].endswith("_" + i) for i in a.ids.split(","))]
    force = set(a.force_kimi.split(",")) if a.force_kimi else set()
    print(f"[v2] {len(J)} tasks to run ({len(done)} already accepted) -> {DIR}", file=sys.stderr)
    res = collections.Counter(); t0 = time.time()
    with ThreadPoolExecutor(a.workers) as ex:
        futs = {ex.submit(run_one, j, j["id"] in force or any(j["id"].endswith("_" + i) for i in force)): j for j in J}
        for i, f in enumerate(as_completed(futs), 1):
            try: r = f.result()
            except Exception: r = "crash"; traceback.print_exc()
            res[r] += 1
            if i % 10 == 0 or i == len(futs):
                print(f"[v2] {i}/{len(futs)} {dict(res)} cost=${COST['usd']:.3f} calls={COST['calls']} {time.time() - t0:.0f}s", file=sys.stderr)
    append_jsonl(DIR / "costs.jsonl", {"stage": "run", "usd": round(COST["usd"], 4), "calls": COST["calls"], "seconds": round(time.time() - t0),
                                       "by_model": {SHORT.get(m, m): {"usd": round(v["usd"], 4), "calls": v["calls"]} for m, v in COST_BY_MODEL.items()}})
    print(json.dumps(cmd_status(None), indent=1))


def cmd_status(_):
    acc = read_jsonl(DIR / "accepted.jsonl"); att = read_jsonl(DIR / "attempts.jsonl")
    ids = {j["id"]: j for j in jobs()}
    got = {r["id"] for r in acc}
    tried = {x["task_id"] for x in att}
    hard = sorted(i for i in tried - got if i in ids and sum(1 for x in att if x["task_id"] == i) >= len(schedule(ids[i])))
    st = {"tasks": len(ids), "accepted": len(got), "by_teacher": dict(collections.Counter(r["teacher"] for r in acc)),
          "by_type": dict(collections.Counter(r["type"] for r in acc)),
          "hard_unsolved": {i: [x["why"][:200] for x in att if x["task_id"] == i][-2:] for i in hard},
          "not_yet_run": sorted(set(ids) - tried)}
    json.dump(st, open(DIR / "status.json", "w"), indent=1)
    return st


def cmd_render(_):
    from .render import rows_for, compress_thought, check_render
    check_render()
    acc = read_jsonl(DIR / "accepted.jsonl")
    order = {j["id"]: i for i, j in enumerate(jobs())}
    acc = sorted({a["id"]: a for a in acc}.values(), key=lambda a: order.get(a["id"], 10 ** 6))
    v4 = SET == "v4"   # v4: thoughts kept as generated (no compression, no filler); rows say where the thought came from
    def prep(a):
        for m in a["conversation"]:
            if m["role"] == "assistant" and m.get("reasoning") and not v4: m["reasoning_short"] = compress_thought(m["reasoning"])
        c, t = rows_for(a, filler=not v4)
        for r in (c, t):
            r["teacher"] = a["teacher"]
            if v4: r.update(origin=a["task"].get("_origin", "reused"), slot=a["slot"], kind=a["task"].get("kind"),
                            thought_source="student" if a["teacher"] == "student" else "teacher")
        return c, t
    with ThreadPoolExecutor(16) as ex: pairs = list(ex.map(prep, acc))
    for name, k in (("sft_call.jsonl", 0), ("sft_think.jsonl", 1)):
        with open(DIR / name, "w") as f:
            for p in pairs: f.write(json.dumps(p[k], ensure_ascii=False) + "\n")
    append_jsonl(DIR / "costs.jsonl", {"stage": "render", "usd": round(COST["usd"], 4), "calls": COST["calls"]})
    print(f"[render] {len(pairs)} rows x 2 -> {DIR} (thought compression cost ${COST['usd']:.3f})")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    r = sp.add_parser("run"); r.add_argument("--only", default=""); r.add_argument("--ids", default="")
    r.add_argument("--force-kimi", default=""); r.add_argument("--workers", type=int, default=24)
    sp.add_parser("render"); sp.add_parser("status")
    a = ap.parse_args()
    if a.cmd == "run": cmd_run(a)
    elif a.cmd == "render": cmd_render(a)
    else: print(json.dumps(cmd_status(a), indent=1))


if __name__ == "__main__":
    main()
