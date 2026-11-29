"""Training twins of base-wrong eval items (docs/methodology/06_training_data_from_failures.md), and the train table.

  uv run python -m src.traingen.twins export          # twins_v0/*.py -> data/train/twins_v0/tasks.json (+ validation, leak check)
  uv run python -m src.traingen.twins run [--workers 3] [--ids a,b]   # base x4, then DeepSeek x3 -> Kimi x3 (resumable)
  uv run python -m src.traingen.twins teacher-v4      # one DeepSeek run on the v4 tasks the student solved (record only)
  uv run python -m src.traingen.twins table           # data/train/train_set_v0.{json,csv}

A twin is a NEW task written by Claude Code for one eval item (`twin_of`): it carries the same failure mechanism (the trap of
the item's failure type, e.g. "the schema says 'City, State' and the user gives the city only") in a new domain, with new
function and parameter names, and must pass the BFCL leak check (src/traingen/leakcheck.py: names, parameter sets, 8-grams,
TF-IDF < 0.6). The eval item is only read for its mechanism; nothing of its wording, schema or values is reused.

Per twin, measured (nothing estimated):
  base    4 samples of the bnb base (thinking on, T 0.7) through the same BFCL prompt-mode loop; pass count of 4
  teacher DeepSeek V4.1 Flash at T 0.6 / 0.9 / 1.0, then Kimi K3.1 Pro at T 0.6 / 0.9 / 1.0, stop at the first pass
Role (06 rule 4): targeted = base <= 2/4 and a teacher passes (the target is the teacher's verified trajectory);
  anchor_candidate = base 4/4; too_easy = base 3/4; unsolved = no teacher passes (the task or its gold is checked by hand).
"""
import argparse, collections, copy, csv, importlib, json, os, pkgutil, sys, time, traceback
from concurrent.futures import ThreadPoolExecutor, as_completed

from .common import COST, FALLBACK_MODEL, OUT, ROOT, STUDENT_MODEL, TEACHER_MODEL, append_jsonl, read_jsonl

DIR = OUT / "twins_v0"
SHORT = {TEACHER_MODEL: "deepseek", FALLBACK_MODEL: "kimi", STUDENT_MODEL: "base"}
BASE_SAMPLES = 4
TEACHER = [(TEACHER_MODEL, 0.6), (TEACHER_MODEL, 0.9), (TEACHER_MODEL, 1.0),
           (FALLBACK_MODEL, 0.6)]   # Kimi: one try only (2026-11-28: $78 of Kimi for 63 solved eval items)
EVAL_CSV = ROOT / "data/eval/pool_v0.csv"


def authored():
    from . import twins_v0
    out = []
    for m in pkgutil.iter_modules(twins_v0.__path__):
        for t in copy.deepcopy(importlib.import_module(f".twins_v0.{m.name}", __package__).TASKS):
            t["train_id"] = f"tw0_{t['task_id']}"; t["task_id"] = f"{t['category']}_tw0{t['task_id']}"; t["_module"] = m.name
            out.append(t)
    return out


def cmd_export(_):
    from .validate_tasks import check_A, check_B
    from . import leakcheck
    ev = {r["id"]: r for r in csv.DictReader(open(EVAL_CSV))}
    asg = ROOT / "data/eval/assignment_v1.json"   # docs/methodology/01_test_set.md rule 1: twins only from train_source
    use = json.load(open(asg))["assigned_to"] if asg.exists() else {}
    T, report = authored(), {}
    ids = collections.Counter(t["train_id"] for t in T)
    for t in T:
        errs = [f"duplicate id {t['train_id']}"] if ids[t["train_id"]] > 1 else []
        errs += check_A(t) if t["type"] == "A" else check_B(t)
        for i in t["twin_of"]:
            if i not in ev: errs.append(f"twin_of {i} is not in the eval set")
            elif ev[i]["base_think"] == "right": errs.append(f"twin_of {i} is base-right")
            elif use and use.get(i) != "train_source": errs.append(f"twin_of {i} is in {use.get(i)}, not train_source")
        ok, why, sim = leakcheck.check(t["functions"], t["query"])
        if not ok: errs.append(f"leak: {why}")
        t["max_tfidf"] = round(sim, 3)
        report[t["train_id"]] = errs
    bad = {k: v for k, v in report.items() if v}
    DIR.mkdir(parents=True, exist_ok=True)
    json.dump(T, open(DIR / "tasks.json", "w"), indent=1, ensure_ascii=False)
    json.dump({"ok": not bad, "tasks": len(T), "errors": bad}, open(DIR / "validation.json", "w"), indent=1)
    print(f"[twins] {len(T)} tasks, {len(bad)} with errors -> {DIR.relative_to(ROOT)}")
    for k, v in bad.items(): print(" ", k, v)
    return not bad


def solve(t, k, temp, model):
    from .gen_single import solve_and_verify
    try: v, _reply, conv = solve_and_verify(t, k, temp, model=model)
    except Exception as e: v, conv = {"valid": False, "why": f"rollout error {type(e).__name__}: {str(e)[:300]}"}, []
    return v, conv


def run_one(t, have):
    """Base samples not yet taken, then the teacher schedule until a pass. Every attempt goes to attempts.jsonl."""
    done = [a for a in have if a["train_id"] == t["train_id"]]
    nb = sum(a["who"] == "base" for a in done)
    for k in range(nb, BASE_SAMPLES):
        t0 = time.time(); v, conv = solve(t, 100 + k, 0.7, STUDENT_MODEL)
        append_jsonl(DIR / "attempts.jsonl", {"train_id": t["train_id"], "who": "base", "model": STUDENT_MODEL, "attempt": k, "temp": 0.7,
                                              "valid": v["valid"], "why": v["why"], "seconds": round(time.time() - t0, 1),
                                              "reply": conv[-1]["content"][:1500] if conv else "",
                                              "thought_chars": len(conv[-1].get("reasoning", "")) if conv else 0})
    if any(a["who"] != "base" and a["valid"] for a in done): return "teacher_done"
    nt = sum(a["who"] != "base" for a in done)
    for k in range(nt, len(TEACHER)):
        model, temp = TEACHER[k]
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


def cmd_teacher_v4(a):
    """One DeepSeek attempt (T 0.6) on every v4 task whose accepted target came from the student: records whether the teacher
    can do it too (the train table's teacher column). Accepted rows are NOT changed."""
    os.environ["TRAINGEN_SET"] = "v4"
    from . import run_v2
    V4 = OUT / "train_200_v4"
    acc = {r["id"]: r for r in read_jsonl(V4 / "accepted.jsonl")}
    done = {r["task_id"] for r in read_jsonl(V4 / "teacher_check.jsonl")}
    J = [j for j in run_v2.jobs() if j["id"] in acc and acc[j["id"]]["teacher"] == "student" and j["id"] not in done]
    print(f"[teacher-v4] {len(J)} tasks", file=sys.stderr)
    def one(j):
        t0 = time.time()
        try: v, _ = j["solve"](50, 0.6, TEACHER_MODEL)
        except Exception as e: v = {"valid": False, "why": f"rollout error {type(e).__name__}: {str(e)[:200]}"}
        append_jsonl(V4 / "teacher_check.jsonl", {"task_id": j["id"], "model": TEACHER_MODEL, "temp": 0.6, "valid": v["valid"],
                                                  "why": v["why"], "seconds": round(time.time() - t0, 1)})
        return v["valid"]
    with ThreadPoolExecutor(a.workers) as ex: r = collections.Counter(ex.map(one, J))
    print(f"[teacher-v4] {dict(r)} cost=${COST['usd']:.3f}", file=sys.stderr)


def role(base_pass, teacher):
    if teacher in ("", "unsolved"): return "unsolved"
    if base_pass is None: return ""
    return "targeted" if base_pass <= 2 else "anchor_candidate" if base_pass == BASE_SAMPLES else "too_easy"


def cmd_table(_):
    """data/train/train_set_v0.{json,csv}: the twins + the train_200_v4 rows, each with what the base and the teachers did."""
    ev = {r["id"]: r for r in csv.DictReader(open(EVAL_CSV))} if EVAL_CSV.exists() else {}
    rows, items = [], {}
    # --- twins
    if (DIR / "tasks.json").exists():
        val = json.load(open(DIR / "validation.json"))
        att = collections.defaultdict(list)
        for x in read_jsonl(DIR / "attempts.jsonl"): att[x["train_id"]].append(x)
        acc = {r["train_id"]: r for r in read_jsonl(DIR / "accepted.jsonl")}
        for t in json.load(open(DIR / "tasks.json")):
            A = att[t["train_id"]]
            if t["train_id"] in val["errors"] or not A: continue
            b = [x for x in A if x["who"] == "base"]
            if len(b) < BASE_SAMPLES and t["train_id"] not in acc and not any(x["who"] == "kimi" for x in A): continue   # still running
            bp = sum(x["valid"] for x in b) if len(b) == BASE_SAMPLES else None
            ds = [x for x in A if x["who"] == "deepseek"]; km = [x for x in A if x["who"] == "kimi"]
            tch = acc[t["train_id"]]["teacher"] if t["train_id"] in acc else ("unsolved" if len(ds) + len(km) == len(TEACHER) else "")
            r = role(bp, tch)
            fts = sorted({ev[i]["error_type"] for i in t["twin_of"] if i in ev})
            rows.append({"train_id": t["train_id"], "source": "twins_v0", "task_id": t["task_id"], "category": t["category"],
                         "kind": t.get("kind", "abstain" if t["type"] == "B" else "call"), "twin_of": ";".join(t["twin_of"]),
                         "target_failure_type": ";".join(fts), "trap": t.get("trap", ""),
                         "base_samples": len(b), "base_passes": "" if bp is None else bp,
                         "teacher_deepseek": "right" if any(x["valid"] for x in ds) else "wrong" if ds else "not_run",
                         "deepseek_attempts": len(ds),
                         "teacher_kimi": "right" if any(x["valid"] for x in km) else "wrong" if km else "not_run",
                         "kimi_attempts": len(km), "target_source": tch if tch not in ("unsolved", "") else "",
                         "role": r, "max_tfidf": t.get("max_tfidf", ""), "query": t["query"]})
            items[t["train_id"]] = {"train_id": t["train_id"], "source": "twins_v0", "task": t, "role": r,
                                    "base": [{k: x[k] for k in ("attempt", "temp", "valid", "why", "reply")} for x in b],
                                    "teacher_attempts": [{k: x[k] for k in ("who", "model", "attempt", "temp", "valid", "why", "reply")}
                                                         for x in A if x["who"] != "base"],
                                    "target": acc[t["train_id"]]["conversation"] if t["train_id"] in acc else None}
    # --- train_200_v4
    V4 = OUT / "train_200_v4"
    if (V4 / "accepted.jsonl").exists():
        acc = {r["id"]: r for r in read_jsonl(V4 / "accepted.jsonl")}
        att = collections.defaultdict(list)
        for x in read_jsonl(V4 / "attempts.jsonl"): att[x["task_id"]].append(x)
        chk = {r["task_id"]: r for r in read_jsonl(V4 / "teacher_check.jsonl")}
        for tid in sorted(set(acc) | set(att)):
            A = att[tid]; a = acc.get(tid)
            st = [x for x in A if x["teacher"] == "student"]
            ds = [x for x in A if x["teacher"] == "deepseek"]; km = [x for x in A if x["teacher"] == "kimi"]
            if tid in chk: ds = ds + [{"valid": chk[tid]["valid"]}]
            task = a["task"] if a else None
            rows.append({"train_id": tid, "source": "train_200_v4", "task_id": tid, "category": a["category"] if a else A[0]["slot"],
                         "kind": (task or {}).get("kind") or "", "twin_of": "", "target_failure_type": "", "trap": "",
                         "base_samples": len(st), "base_passes": sum(x["valid"] for x in st),
                         "teacher_deepseek": "right" if any(x["valid"] for x in ds) else "wrong" if ds else "not_run",
                         "deepseek_attempts": len(ds),
                         "teacher_kimi": "right" if any(x["valid"] for x in km) else "wrong" if km else "not_run",
                         "kimi_attempts": len(km), "target_source": a["teacher"].replace("student", "base") if a else "",
                         "role": ("self_distill" if a["teacher"] == "student" else "teacher_target") if a else "unsolved",
                         "max_tfidf": "", "query": ((task or {}).get("query") or "")[:200]})
            items[tid] = {"train_id": tid, "source": "train_200_v4", "task": task, "attempts": A,
                          "teacher_check": chk.get(tid), "target": a["conversation"] if a else None}
    meta = {"name": "train_set_v0", "status": "draft: rows stay valid, more are added (docs/methodology/06_training_data_from_failures.md)",
            "base": "unsloth/gemma-4-E2B-it-unsloth-bnb-4bit, thinking on, T 0.7, BFCL prompt mode (src/llm/mac_server.py)",
            "teachers": [TEACHER_MODEL, FALLBACK_MODEL],
            "notes": {"twins_v0": "base: 4 samples always; teacher: up to 3 DeepSeek then 1 Kimi, stop at first pass",
                      "train_200_v4": "base: up to 3 samples, stopped at the first pass (memory: 1); teacher only after the base failed, "
                                      "plus one DeepSeek check (T 0.6) on base-solved tasks (teacher_check.jsonl)"},
            "roles": __doc__.split("Role (06 rule 4): ")[1].strip()}
    json.dump({"meta": meta, "items": items}, open(OUT / "train_set_v0.json", "w"), ensure_ascii=False, indent=1)
    with open(OUT / "train_set_v0.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    print(f"[table] {len(rows)} rows: {dict(collections.Counter((r['source'], r['role']) for r in rows))}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    sp.add_parser("export"); r = sp.add_parser("run"); r.add_argument("--workers", type=int, default=3); r.add_argument("--ids", default="")
    t = sp.add_parser("teacher-v4"); t.add_argument("--workers", type=int, default=8); sp.add_parser("table")
    a = ap.parse_args()
    {"export": cmd_export, "run": cmd_run, "teacher-v4": cmd_teacher_v4, "table": cmd_table}[a.cmd](a)


if __name__ == "__main__":
    main()
