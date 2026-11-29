"""Training-data pipeline CLI.

  uv run python -m src.traingen plan                       # wrong-case ratio -> composition for 200 (pilot) and 1000
  uv run python -m src.traingen build --n 200 --workers 24 # write -> leak-check -> rollout (BFCL loop) -> verify, resumable
  uv run python -m src.traingen render --n 200             # accepted -> sft_call.jsonl + sft_think.jsonl (Gemma 4 text)
  uv run python -m src.traingen report --n 200             # overlap + relevance + token stats -> report.json

Everything lands in data/train/pilot_<n>/ (attempts.jsonl is append-only; rerunning `build` only fills missing quota).
"""
import argparse, collections, json, random, sys, threading, time, traceback
from concurrent.futures import ThreadPoolExecutor, as_completed

from .common import COST, OUT, ROOT, append_jsonl, read_jsonl, train_dir

A = ["simple_python", "multiple", "parallel", "parallel_multiple", "live_simple", "live_multiple", "live_parallel", "live_parallel_multiple"]
B = ["irrelevance", "live_irrelevance", "live_relevance"]
TYPE = {**{c: "A" for c in A}, **{c: "B" for c in B}, "multi_turn_base": "C", "memory_kv": "D"}
D_SPLIT = {"W": 60, "R_archival": 45, "R_core": 10, "R_none": 15, "U": 20}     # 2026-11-18 plan proportions (of 150)
TEMPS = [0.6, 0.9]          # attempts per task (solver temperature); a task failing both is retired
MAX_TASKS_PER_SLOT = 4      # a slot (one wanted row) retires at most this many tasks before giving up


def largest_remainder(weights, n):
    tot = sum(weights.values()); raw = {k: n * w / tot for k, w in weights.items()}
    out = {k: int(v) for k, v in raw.items()}
    for k in sorted(raw, key=lambda k: raw[k] - out[k], reverse=True)[: n - sum(out.values())]: out[k] += 1
    return out


def plan(n):
    comp = json.load(open(ROOT / "data/eval_sets/eval_ids_v4_1003_w70.json"))["composition"]
    wrong = {c: comp[c]["test_wrong"] for c in A + B + ["multi_turn_base", "memory_kv"]}
    per_cat = largest_remainder(wrong, n)
    per_type = collections.Counter(); wr_type = collections.Counter()
    for c, k in per_cat.items(): per_type[TYPE[c]] += k; wr_type[TYPE[c]] += wrong[c]
    d = largest_remainder(D_SPLIT, per_cat["memory_kv"])
    return {"n": n, "rule": "rows per category proportional to the category's base-wrong count in the frozen 1,003-item test set (largest remainder)",
            "wrong_per_category": wrong, "wrong_total": sum(wrong.values()), "per_category": per_cat,
            "per_type": dict(per_type), "wrong_per_type": dict(wr_type),
            "share_wrong": {t: round(wr_type[t] / sum(wrong.values()), 4) for t in "ABCD"},
            "share_rows": {t: round(per_type[t] / n, 4) for t in "ABCD"}, "memory_split": d}


class Build:
    def __init__(self, n, workers, seed=0):
        self.n, self.workers, self.extra_personas = n, workers, 0
        self.dir = OUT / f"pilot_{n}" if n < 1000 else OUT / f"full_{n}"
        self.plan = plan(n); self.rng = random.Random(seed); self.lock = threading.Lock()
        self.accepted = read_jsonl(self.dir / "accepted.jsonl")
        self.counter = collections.Counter(a["slot"] for a in self.accepted)
        self.tid = len(read_jsonl(self.dir / "tasks.jsonl")) + 1000 * len(read_jsonl(self.dir / "runs.jsonl"))
        append_jsonl(self.dir / "runs.jsonl", {"started": time.strftime("%Y-%m-%d %H:%M:%S"), "n": n})

    def next_id(self):
        with self.lock: self.tid += 1; return self.tid

    def log_task(self, task, status, why=""):
        append_jsonl(self.dir / "tasks.jsonl", {"task_id": task.get("task_id"), "slot": task.get("slot"), "status": status, "why": why, "task": task})

    def accept(self, slot, task, conv, attempt, extra=None):
        rec = {"id": task["task_id"], "slot": slot, "type": task["type"], "category": task["category"], "attempt": attempt,
               "task": task, "conversation": conv, **(extra or {})}
        with self.lock:
            if self.counter[slot] >= self.want(slot): return False
            self.counter[slot] += 1; self.accepted.append(rec)
        append_jsonl(self.dir / "accepted.jsonl", rec); return True

    def want(self, slot):
        if slot.startswith("memory_kv:"): return self.plan["memory_split"][slot.split(":")[1]]
        return self.plan["per_category"][slot]

    # ---------------------------------------------------------------------------------------- A / B
    def job_single(self, cat):
        from . import gen_single, leakcheck
        for _ in range(MAX_TASKS_PER_SLOT):
            if self.counter[cat] >= self.want(cat): return "full"
            try: task = gen_single.make_task(cat, self.next_id(), random.Random(self.next_id()))
            except Exception as e: append_jsonl(self.dir / "attempts.jsonl", {"slot": cat, "stage": "write", "error": str(e)[:300]}); continue
            task["slot"] = cat
            ok, why, sim = leakcheck.check(task["functions"], task["query"])
            task["max_tfidf"] = round(sim, 3)
            if not ok: self.log_task(task, "leak", why); continue
            for k, temp in enumerate(TEMPS):
                try: v, reply, conv = gen_single.solve_and_verify(task, k, temp)
                except Exception as e: v, reply, conv = {"valid": False, "why": f"rollout error {e}"}, "", []
                append_jsonl(self.dir / "attempts.jsonl", {"task_id": task["task_id"], "slot": cat, "attempt": k, "temp": temp, "valid": v["valid"], "why": v["why"], "reply": reply[:2000]})
                if v["valid"]:
                    self.log_task(task, "solved"); self.accept(cat, task, conv, k); return "ok"
            self.log_task(task, "retired", v["why"])
        return "gave up"

    # ---------------------------------------------------------------------------------------- C
    def job_multi(self, themes):
        from . import gen_multiturn as G, leakcheck
        cat = "multi_turn_base"
        for _ in range(MAX_TASKS_PER_SLOT + 3):   # many written tasks fail gold validation before any rollout
            if self.counter[cat] >= self.want(cat): return "full"
            try:
                task = G.make_task(self.next_id(), random.Random(self.next_id()), themes)
                ok, why = G.validate(task)
            except Exception as e:
                append_jsonl(self.dir / "attempts.jsonl", {"slot": cat, "stage": "write/validate", "error": f"{type(e).__name__}: {e}"[:300]}); continue
            task["slot"] = cat
            if not ok: self.log_task(task, "invalid", why); continue
            ok, why, sim = leakcheck.check((), " ".join(task["turns"]))
            task["max_tfidf"] = round(sim, 3)
            if not ok: self.log_task(task, "leak", why); continue
            for k, temp in enumerate(TEMPS):
                try: v, resp, conv = G.solve_and_verify(task, k, temp)
                except Exception as e: v, resp, conv = {"valid": False, "why": f"rollout error {type(e).__name__}: {e}"}, [], []
                append_jsonl(self.dir / "attempts.jsonl", {"task_id": task["task_id"], "slot": cat, "attempt": k, "temp": temp, "valid": v["valid"], "why": v["why"], "responses": resp})
                if v["valid"]:
                    self.log_task(task, "solved"); self.accept(cat, task, conv, k); return "ok"
            self.log_task(task, "retired", v["why"])
        return "gave up"

    # ---------------------------------------------------------------------------------------- D
    def personas(self, k):
        from . import gen_memory as M, leakcheck
        have = read_jsonl(self.dir / "personas.jsonl"); good = [p for p in have if p.get("leak_ok")]
        def one(i):
            try: p = M.make_persona(i, random.Random(i))
            except Exception as e: return None
            text = " ".join(m for s in p["sessions"] for m in s)
            ok, why, sim = leakcheck.check((), text, answers=[a for f in p["facts"] for a in f["aliases"]])
            p["leak_ok"], p["leak_why"], p["max_tfidf"] = ok, why, round(sim, 3)
            append_jsonl(self.dir / "personas.jsonl", p); return p
        i0 = len(have)
        with ThreadPoolExecutor(min(k, 8)) as ex:
            for p in ex.map(one, range(i0, i0 + max(0, k - len(good)))):
                if p and p["leak_ok"]: good.append(p)
        return good

    def job_memory(self, kind, pool):
        from . import gen_memory as M
        slot = f"memory_kv:{kind}"
        for _ in range(MAX_TASKS_PER_SLOT):
            if self.counter[slot] >= self.want(slot): return "full"
            with self.lock:
                if not pool: return "pool empty"
                p, ep = pool.pop()
            tid = f"memory_kv_{kind.replace('_', '').lower()}{self.next_id()}"
            task = {"task_id": tid, "type": "D", "category": "memory_kv", "slot": slot, "persona": p["pid"], "scenario": p["scenario"], "episode": ep,
                    "max_tfidf": p.get("max_tfidf")}
            for k, temp in enumerate(TEMPS):
                try: v, resp, conv = M.solve_and_verify(p, ep, f"{tid}a{k}", temp)
                except Exception as e: v, resp, conv = {"valid": False, "why": f"rollout error {type(e).__name__}: {e}"}, [], []
                append_jsonl(self.dir / "attempts.jsonl", {"task_id": tid, "slot": slot, "attempt": k, "temp": temp, "valid": v["valid"], "why": v["why"], "responses": resp})
                if v["valid"]:
                    self.log_task(task, "solved"); self.accept(slot, task, conv, k); return "ok"
            self.log_task(task, "retired", v["why"])
        return "gave up"

    def run(self, only=None):
        P = self.plan; jobs = []
        cats = [c for c in A + B if P["per_category"][c] > 0]
        for c in cats:
            if only and TYPE[c] not in only: continue
            jobs += [("single", c)] * max(0, P["per_category"][c] - self.counter[c])
        if not only or "C" in only:
            jobs += [("multi", None)] * max(0, P["per_category"]["multi_turn_base"] - self.counter["multi_turn_base"])
        pool = []
        if not only or "D" in only:
            need = {k: v - self.counter[f"memory_kv:{k}"] for k, v in P["memory_split"].items()}
            if sum(max(0, v) for v in need.values()):
                from . import gen_memory as M
                ps = self.personas(max(6, P["per_category"]["memory_kv"] // 5) + self.extra_personas)
                bykind = collections.defaultdict(list)
                for p in ps:
                    for ep in M.episodes(p):
                        k = ep["kind"] if ep["kind"] != "R" else f"R_{ep['where']}"
                        bykind[k].append((p, ep))
                used = {(a["task"]["persona"], json.dumps(a["task"]["episode"], sort_keys=True)[:400]) for a in self.accepted if a["type"] == "D"}
                pools = {}
                for k, lst in bykind.items():
                    lst = [x for x in lst if (x[0]["pid"], json.dumps(x[1], sort_keys=True)[:400]) not in used]
                    random.Random(k).shuffle(lst); pools[k] = lst
                for k, v in need.items():
                    jobs += [("memory", k)] * max(0, v)
                pool = pools
        print(f"[build] {len(jobs)} slots to fill -> {self.dir}", file=sys.stderr)
        themes = ["moving to a new apartment", "planning a team offsite", "weekly meal prep", "hosting a dinner party", "a home renovation",
                  "preparing for a conference talk", "a kid's birthday", "spring cleaning", "starting a small business", "a weekend trip",
                  "managing a book club", "training for a race", "a rainy-day work-from-home routine", "a family visit", "grading exams"]
        done = collections.Counter(); t0 = time.time()
        with ThreadPoolExecutor(self.workers) as ex:
            futs = {}
            for kind, arg in jobs:
                if kind == "single": f = ex.submit(self.job_single, arg)
                elif kind == "multi": f = ex.submit(self.job_multi, themes)
                else: f = ex.submit(self.job_memory, arg, pool.setdefault(arg, []))
                futs[f] = (kind, arg)
            for i, f in enumerate(as_completed(futs), 1):
                try: r = f.result()
                except Exception: r = "crash"; traceback.print_exc()
                done[r] += 1
                if i % 10 == 0 or i == len(futs):
                    print(f"[build] {i}/{len(futs)} {dict(done)} accepted={len(self.accepted)} cost=${COST['usd']:.3f} calls={COST['calls']} {time.time() - t0:.0f}s", file=sys.stderr)
        status = self.status(); status["cost_usd_this_run"] = round(COST["usd"], 4); status["calls_this_run"] = COST["calls"]
        append_jsonl(self.dir / "costs.jsonl", {"stage": "build", "usd": round(COST["usd"], 4), "calls": COST["calls"], "seconds": round(time.time() - t0)})
        json.dump(status, open(self.dir / "status.json", "w"), indent=1)
        print(json.dumps(status, indent=1))

    def status(self):
        slots = list(self.plan["per_category"]) + [f"memory_kv:{k}" for k in self.plan["memory_split"]]
        slots = [s for s in slots if s != "memory_kv"]
        return {"n": self.n, "accepted": len(self.accepted), "per_slot": {s: f"{self.counter[s]}/{self.want(s)}" for s in slots}}


def cmd_render(n):
    from .render import rows_for, compress_thought, check_render
    check_render()
    d = OUT / (f"pilot_{n}" if n < 1000 else f"full_{n}")
    acc = read_jsonl(d / "accepted.jsonl")
    calls, thinks = [], []
    def prep(a):
        for m in a["conversation"]:
            if m["role"] == "assistant" and m.get("reasoning"): m["reasoning_short"] = compress_thought(m["reasoning"])
        return rows_for(a)
    with ThreadPoolExecutor(16) as ex:
        for c, t in ex.map(prep, acc): calls.append(c); thinks.append(t)
    for name, rows in (("sft_call.jsonl", calls), ("sft_think.jsonl", thinks)):
        with open(d / name, "w") as f:
            for r in rows: f.write(json.dumps(r, ensure_ascii=False) + "\n")
    append_jsonl(d / "costs.jsonl", {"stage": "render", "usd": round(COST["usd"], 4), "calls": COST["calls"]})
    print(f"[render] {len(calls)} rows x 2 variants -> {d}/sft_call.jsonl, sft_think.jsonl (cost ${COST['usd']:.3f})")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    sp.add_parser("plan")
    b = sp.add_parser("build"); b.add_argument("--n", type=int, default=200); b.add_argument("--workers", type=int, default=24)
    b.add_argument("--only", default="", help="subset of types, e.g. AB or C or D")
    b.add_argument("--extra-personas", type=int, default=0, help="write this many more memory personas (when an episode pool ran dry)")
    r = sp.add_parser("render"); r.add_argument("--n", type=int, default=200)
    rp = sp.add_parser("report"); rp.add_argument("--n", type=int, default=200)
    a = ap.parse_args()
    if a.cmd == "plan":
        out = {"pilot_200": plan(200), "full_1000": plan(1000)}
        (OUT).mkdir(parents=True, exist_ok=True); json.dump(out, open(train_dir("composition.json"), "w"), indent=1)
        print(json.dumps(out, indent=1))
    elif a.cmd == "build":
        bd = Build(a.n, a.workers); bd.extra_personas = a.extra_personas; bd.run(set(a.only) if a.only else None)
    elif a.cmd == "render": cmd_render(a.n)
    elif a.cmd == "report":
        from .report import report
        report(a.n)


if __name__ == "__main__":
    main()
