"""Label the BFCL V4 test candidates with the 4-bit base model, then freeze the test set.

    uv run python -m src.scripts.build_test_set probe                 # ~3 cases per category -> time estimate
    uv run python -m src.scripts.build_test_set run                   # label everything (resumable, shows ETA)
    uv run python -m src.scripts.build_test_set select                # OLD rule (<=80% wrong per category) -> eval_ids_v4_1003.json
    uv run python -m src.scripts.build_test_set select-ratio          # CURRENT rule: 70% base-wrong / 30% base-right overall
                                                                      #   -> data/eval_sets/eval_ids_v4_1003_w70.json
    uv run python -m src.scripts.build_test_set examples              # one example per category for the HTML page

Data: Kaggle dataset `langzhelu/cs682-bfcl-v4-test-candidates` (`--download`) or its local build
`data/kaggle_test_candidates/out/` (default; same files). Ids are run through the OFFICIAL bfcl-eval 2026.3.23
generation + checker, BFCL prompt mode, greedy, thinking off, the same harness as the Kaggle baseline.

Phases
  single  1,868 single-turn candidates (5 non-live + 6 live categories)  -> labels used by `select`
  fixed   multi_turn_base 100 + memory_kv 155 (+37 prereq sessions)     -> re-labels the FIXED ids on this
          model (selection does not change; we report agreement with the Kaggle bnb-4bit labels)
  seeds   1,623 live training-seed items (train_seed_pool.json), run ALONE into its own folder:
            uv run python -m src.scripts.build_test_set run --phases seeds --out data/results/seed_labels_e2b_q4
          -> base right/wrong + failure type per seed = input to the structure cards

Context / memory management (long runs on a 32 GB Mac, llama-server with 4 slots sharing one 64K KV cache)
  * every test case is a NEW conversation: the entry is deep-copied, BFCL builds a fresh message list, nothing is
    carried across cases. Multi-turn cases grow only their own history.
  * the BFCL executable API instances (kept in module globals per test id) are deleted after each case + gc.
  * prompt-prefix caching (`cache_prompt`) stays on: it makes step k+1 of a multi-turn case reuse step k's KV.
    A new case overwrites its slot, so the cache never accumulates across cases.
  * concurrency is capped per phase (single 4 = number of slots, fixed 2 so two long histories fit in the
    shared 64K KV); a request whose prompt would not fit is failed early instead of crashing the server.
  * a watchdog samples free RAM, swap and the llama-server RSS every 5 s. Below --min-free-gb it stops
    dispatching new cases until memory recovers; if the server stops answering it waits for it and retries.
Outputs (one folder, resumable: rerunning skips finished ids)
  <out>/raw/result|score/...   BFCL files     <out>/status.json   live progress (watch it)
  <out>/progress.log           progress lines <out>/labels.jsonl  id, category, phase, correct, latency, tokens
"""
import argparse, copy, gc, heapq, json, os, pathlib, queue, random, re, subprocess, sys, threading, time
from collections import Counter, defaultdict
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait

ROOT = pathlib.Path(__file__).resolve().parents[2]
LOCAL_DATA = ROOT / "data/kaggle_test_candidates/out"
KAGGLE_SLUG = "langzhelu/cs682-bfcl-v4-test-candidates"
NONLIVE = ["simple_python", "multiple", "parallel", "parallel_multiple", "irrelevance"]
LIVE = ["live_simple", "live_multiple", "live_parallel", "live_parallel_multiple", "live_irrelevance", "live_relevance"]
MODEL_KEY = "unsloth-studio-gemma-4-e2b-q4"   # entry in src/configs/models.json
BFCL_NAME = "cs682-e2b-q4-prompt"             # name the model is registered under inside BFCL
PRIOR_SEC = {"multi_turn_base": 60.0, "memory_kv": 25.0}   # ETA prior before the first case of a category finishes


def load_dotenv():
    f = ROOT / ".env"
    if f.exists():
        for l in f.read_text().splitlines():
            if "=" in l and not l.lstrip().startswith("#"):
                k, v = l.split("=", 1); os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


def fmt_t(s):
    s = int(max(s, 0)); return f"{s // 3600}:{s % 3600 // 60:02d}:{s % 60:02d}"


# ------------------------------------------------------------------------------------------------ data
def dataset_dir(download):
    if not download: return LOCAL_DATA
    d = ROOT / "data/kaggle_test_candidates/downloaded"
    if not (d / "manifest.json").exists():
        d.mkdir(parents=True, exist_ok=True)
        subprocess.run(["kaggle", "datasets", "download", KAGGLE_SLUG, "-p", str(d), "--unzip"], check=True)
    return d


def ids_to_run(data, phases, per_cat_limit=None, seed=0):
    """{bfcl category: [ids]}; memory ids get their prerequisite sessions added (BFCL needs them)."""
    out = {}
    if "single" in phases:
        cand = json.load(open(data / "test_candidates_single_turn.json"))
        for c in NONLIVE + LIVE:
            ids = [e["id"] for e in cand[c]]
            if per_cat_limit: ids = random.Random(seed).sample(ids, min(per_cat_limit, len(ids)))
            out[c] = ids
    if "seeds" in phases:   # training-seed pool: base labels decide which structure cards the teacher gets
        pool = json.load(open(data / "train_seed_pool.json"))
        for c in LIVE:
            ids = [e["id"] for e in pool[c]]
            if per_cat_limit: ids = random.Random(seed).sample(ids, min(per_cat_limit, len(ids)))
            out[c] = ids
    if "fixed" in phases:
        fixed = json.load(open(data / "manifest.json"))["fixed_test_ids"]
        mt = fixed["multi_turn_base"]; mem = [i.replace("memory_", "memory_kv_", 1) for i in fixed["memory_kv"]]
        if per_cat_limit:
            mt = random.Random(seed).sample(mt, min(per_cat_limit, len(mt)))
            mem = [i for i in mem if "notetaker" in i][:per_cat_limit]   # smallest scenario: 5 prereq sessions
        out["multi_turn_base"] = mt
        from bfcl_eval.utils import load_dataset_entry
        byid = {e["id"]: e for e in load_dataset_entry("memory_kv")}
        need = set(mem)
        for i in mem: need.update(byid[i].get("depends_on", []))
        out["memory_kv"] = [i for i in byid if i in need]
    return out


# ------------------------------------------------------------------------------------------------ model
def register_model(max_tokens):
    """Register the Studio-hosted model in BFCL as a PROMPT-mode model (same mode as the Kaggle baseline)."""
    from bfcl_eval.constants import model_config as mc
    from bfcl_eval.model_handler.api_inference.openai_completion import OpenAICompletionsHandler
    from src.llm.registry import load_config
    cfg = load_config()[MODEL_KEY]
    key = os.environ.get(cfg.get("api_key_env", ""), cfg.get("api_key", "none"))
    if cfg.get("api_key_env") and not key: sys.exit(f"set {cfg['api_key_env']} in .env (Unsloth Studio -> API keys)")
    try: model_id = cfg["model"] if cfg["model"] != "auto" else discover_model(cfg["base_url"], key)
    except Exception as e: sys.exit(f"cannot list models at {cfg['base_url']} ({e}); is Studio running and {cfg.get('api_key_env')} valid?")
    max_prompt_chars = int(cfg.get("max_prompt_tokens", 28000) * 3.2)   # guard: chars ~ 3.2 x tokens (conservative)

    def to_gemma(messages):
        """Prompt-mode messages -> system/user/assistant turns; tool results become user text (Kaggle harness)."""
        out = []
        for m in messages:
            m = m if isinstance(m, dict) else {"role": m.role, "content": m.content}
            role = {"tool": "user"}.get(m.get("role"), m.get("role")); c = m.get("content") or ""
            if isinstance(c, list): c = "\n".join(x.get("text", "") for x in c if isinstance(x, dict))
            if out and out[-1]["role"] == role: out[-1]["content"] += "\n\n" + c
            else: out.append({"role": role, "content": c})
        return out

    class Handler(OpenAICompletionsHandler):
        def _build_client_kwargs(self): return {"base_url": cfg["base_url"], "api_key": key, "timeout": 900, "max_retries": 0}
        def _query_prompting(self, d):
            d["inference_input_log"] = {"message": repr(d["message"])}
            msgs = to_gemma(d["message"])
            n = sum(len(m["content"]) for m in msgs)
            if n > max_prompt_chars: raise RuntimeError(f"prompt too long for the KV budget ({n} chars); skipped to protect the server")
            return self.generate_with_backoff(messages=msgs, model=model_id, temperature=0.0, max_tokens=max_tokens,
                                              extra_body=cfg.get("extra_body", {}))

    mc.MODEL_CONFIG_MAPPING[BFCL_NAME] = mc.ModelConfig(
        model_name=BFCL_NAME, display_name=BFCL_NAME, url=cfg["base_url"], org="cs682", license="apache-2.0",
        model_handler=Handler, input_price=None, output_price=None, is_fc_model=False, underscore_to_dot=False)
    return cfg, key, model_id


def discover_model(base_url, key):
    import urllib.request
    r = json.load(urllib.request.urlopen(urllib.request.Request(base_url + "/models", headers={"Authorization": f"Bearer {key}"}), timeout=10))
    return r["data"][0]["id"]


def server_ok(base_url, key):
    import urllib.request
    try:
        urllib.request.urlopen(urllib.request.Request(base_url + "/models", headers={"Authorization": f"Bearer {key}"}), timeout=10); return True
    except Exception: return False


# ------------------------------------------------------------------------------------------------ monitoring
class Watchdog(threading.Thread):
    """Samples memory every 5 s; clears `go` (pauses dispatch) when free RAM is low or the server is down."""
    def __init__(self, min_free_gb, base_url, key):
        super().__init__(daemon=True); import psutil
        self.ps, self.min_free, self.base_url, self.key = psutil, min_free_gb, base_url, key
        self.go = threading.Event(); self.go.set(); self.stop = threading.Event()
        self.sample = {}; self.peak_server_gb = 0.0; self.server_down = False; self.pauses = 0

    def server_rss_gb(self):
        tot = 0
        for p in self.ps.process_iter(["name", "cmdline"]):
            try:
                if "llama-server" in (p.info["name"] or "") or any("llama-server" in a for a in (p.info["cmdline"] or [])[:1]):
                    tot += p.memory_info().rss
            except Exception: pass
        return tot / 2**30

    def run(self):
        while not self.stop.is_set():
            vm, sw = self.ps.virtual_memory(), self.ps.swap_memory()
            srv = self.server_rss_gb(); self.peak_server_gb = max(self.peak_server_gb, srv)
            self.sample = {"free_gb": round(vm.available / 2**30, 1), "swap_gb": round(sw.used / 2**30, 1), "server_rss_gb": round(srv, 2)}
            low = vm.available / 2**30 < self.min_free
            if low or self.server_down:
                if self.go.is_set():
                    self.pauses += 1
                    print(f"\n!! pausing dispatch ({'low memory ' + str(self.sample) if low else 'server not answering'})", flush=True)
                self.go.clear()
                if self.server_down and server_ok(self.base_url, self.key): self.server_down = False
            elif not self.go.is_set():
                print("\n.. resuming dispatch", flush=True); self.go.set()
            self.stop.wait(5)


class Progress:
    """Per-phase progress with an ETA that knows categories differ in cost.
    ETA = sum_c remaining_c x mean_latency_c / effective_concurrency, effective_concurrency measured from the run."""
    def __init__(self, phase, cases, out, wd, overall_remaining_fn=None):
        self.phase, self.out, self.wd = phase, out, wd
        self.total = Counter(extract_cat(c["id"]) for c in cases); self.done = Counter(); self.lat = defaultdict(float)
        self.errors = 0; self.correct_hint = 0; self.t0 = time.time(); self.busy = 0.0; self.last = 0
        self.lock = threading.Lock(); self.log = open(out / "progress.log", "a")

    def add(self, cat, latency, error):
        with self.lock:
            self.done[cat] += 1; self.lat[cat] += latency; self.busy += latency; self.errors += bool(error)
        if time.time() - self.last > 10 or sum(self.done.values()) == sum(self.total.values()): self.report()

    def eta(self):
        known = {c: self.lat[c] / self.done[c] for c in self.done if self.done[c]}
        default = sum(known.values()) / len(known) if known else 5.0
        rem = sum((self.total[c] - self.done[c]) * known.get(c, PRIOR_SEC.get(c, default)) for c in self.total)
        wall = time.time() - self.t0
        conc = max(1.0, self.busy / wall) if wall > 30 and self.busy else 1.0
        return rem / conc, conc

    def report(self):
        self.last = time.time(); n, N = sum(self.done.values()), sum(self.total.values())
        eta, conc = self.eta(); el = time.time() - self.t0
        line = (f"[{self.phase}] {n}/{N} {100 * n / max(N, 1):5.1f}% | elapsed {fmt_t(el)} | ETA {fmt_t(eta)} "
                f"(done ~{time.strftime('%H:%M', time.localtime(time.time() + eta))}) | x{conc:.1f} parallel | err {self.errors} | "
                f"free {self.wd.sample.get('free_gb', '?')}G swap {self.wd.sample.get('swap_gb', '?')}G server {self.wd.sample.get('server_rss_gb', '?')}G")
        print(line, flush=True); self.log.write(line + "\n"); self.log.flush()
        st = {"phase": self.phase, "done": n, "total": N, "elapsed_s": round(el), "eta_s": round(eta), "finish_at": time.strftime("%Y-%m-%d %H:%M", time.localtime(time.time() + eta)),
              "effective_parallel": round(conc, 2), "errors": self.errors, "pauses": self.wd.pauses, "memory": self.wd.sample,
              "peak_server_rss_gb": round(self.wd.peak_server_gb, 2),
              "per_category": {c: {"done": self.done[c], "total": self.total[c], "sec_per_case": round(self.lat[c] / self.done[c], 2) if self.done[c] else None} for c in sorted(self.total)}}
        (self.out / "status.json").write_text(json.dumps(st, indent=1))


def extract_cat(i):
    from bfcl_eval.utils import extract_test_category_from_id
    return re.sub(r"_prereq$", "", extract_test_category_from_id(i))


def free_case_state(test_id):
    """BFCL keeps one executable API instance per (model, test id, class) in module globals -> drop ours."""
    from bfcl_eval.eval_checker.multi_turn_eval import multi_turn_utils as mtu
    tag = re.sub(r"[-./:]", "_", test_id)
    for k in [k for k in list(vars(mtu)) if k.endswith("_instance") and tag in k]: del vars(mtu)[k]
    gc.collect()


# ------------------------------------------------------------------------------------------------ generation
def generate(phase, ids, out, threads, wd, base_url, key):
    from bfcl_eval import _llm_response_generation as gen
    from bfcl_eval.constants.eval_config import RESULT_PATH, TEST_IDS_TO_GENERATE_PATH
    from bfcl_eval.utils import sort_key
    TEST_IDS_TO_GENERATE_PATH.write_text(json.dumps(ids, indent=1))
    cats, entries = gen.load_test_entries_from_id_file(TEST_IDS_TO_GENERATE_PATH)
    args = argparse.Namespace(result_dir=RESULT_PATH, allow_overwrite=False, run_ids=True)
    cases = gen.collect_test_cases(args, BFCL_NAME, cats, entries)       # skips ids already generated (resume)
    print(f"\n=== phase {phase}: {len(cases)} cases to generate ({sum(map(len, ids.values()))} requested), {threads} parallel")
    if not cases: return
    handler = gen.build_handler(BFCL_NAME, 0.001)
    prog = Progress(phase, cases, out, wd)
    labels = open(out / "labels_raw.jsonl", "a")
    wq = queue.Queue()
    def writer():
        while (item := wq.get()) is not None: handler.write(item, result_dir=RESULT_PATH, update_mode=True)
    wt = threading.Thread(target=writer, daemon=True); wt.start()

    def one(case):
        for attempt in range(3):
            wd.go.wait()                                     # paused on low memory / server down
            entry = copy.deepcopy(case); t = time.time()     # fresh copy = fresh context window
            r = gen.multi_threaded_inference(handler, entry, True, False)
            lat = time.time() - t
            err = isinstance(r["result"], str) and r["result"].startswith("Error during inference")
            if err and ("Connection" in r["result"] or "timed out" in r["result"] or "502" in r["result"] or "503" in r["result"]):
                wd.server_down = True; print(f"\n!! {case['id']}: server error, waiting and retrying ({attempt + 1}/3)", flush=True)
                time.sleep(10); wd.go.wait(); continue
            break
        free_case_state(case["id"])
        return r, lat, err

    # interleave categories so the ETA sees every category early; memory chains keep their dependency order
    rank = {}
    for c, lst in defaultdict(list, {k: [x for x in cases if extract_cat(x["id"]) == k] for k in {extract_cat(x["id"]) for x in cases}}).items():
        for j, x in enumerate(sorted(lst, key=sort_key)): rank[x["id"]] = (j, c)
    deps = {c["id"]: set(c.get("depends_on", [])) for c in cases}; kids = defaultdict(list)
    for c in cases:
        for d in c.get("depends_on", []): kids[d].append(c["id"])
    byid = {c["id"]: c for c in cases}
    ready = [(rank[i], i) for i, d in deps.items() if not d]; heapq.heapify(ready); inflight = {}
    with ThreadPoolExecutor(threads) as pool:
        def fill():
            while ready and len(inflight) < threads:
                _, i = heapq.heappop(ready); inflight[pool.submit(one, byid[i])] = i
        fill()
        while inflight:
            done, _ = wait(inflight, return_when=FIRST_COMPLETED)
            for f in done:
                i = inflight.pop(f); r, lat, err = f.result(); wq.put(r)
                labels.write(json.dumps({"id": i, "phase": phase, "latency_s": round(lat, 2), "error": err,
                                         "input_tokens": r.get("input_token_count"), "output_tokens": r.get("output_token_count")}) + "\n"); labels.flush()
                prog.add(extract_cat(i), lat, err)
                for k in kids[i]:
                    deps[k].discard(i)
                    if not deps[k]: heapq.heappush(ready, (rank[k], k))
            fill()
    wq.put(None); wt.join()


def evaluate(cats):
    from bfcl_eval.constants.eval_config import RESULT_PATH, SCORE_PATH
    from bfcl_eval.eval_checker import eval_runner
    print(f"=== scoring with the official bfcl-eval checker: {', '.join(cats)}")
    eval_runner.main([BFCL_NAME], cats, RESULT_PATH, SCORE_PATH, partial_eval=True)


def collect_labels(out, ids):
    """-> labels.jsonl: one row per requested (non-prereq) id with the official verdict."""
    from bfcl_eval.constants.eval_config import RESULT_PATH, SCORE_PATH
    meta = {}
    for l in open(out / "labels_raw.jsonl"):
        d = json.loads(l); meta[d["id"]] = d
    rows = []
    for cat, lst in ids.items():
        rf = next(RESULT_PATH.glob(f"{BFCL_NAME}/**/BFCL_v4_{cat}_result.json"), None)
        sf = next(SCORE_PATH.glob(f"{BFCL_NAME}/**/BFCL_v4_{cat}_score.json"), None)
        generated = {json.loads(l)["id"] for l in open(rf)} if rf else set()
        fails = {}
        if sf:
            for l in list(open(sf))[1:]:
                d = json.loads(l); fails[d["id"]] = d
        for i in lst:
            if "prereq" in i: continue
            f = fails.get(i)
            et = (f.get("error_type") or (f.get("error") or {}).get("error_type") if isinstance(f.get("error"), dict) else f.get("error_type")) if f else None
            rows.append({"id": i, "category": cat, "correct": (i in generated and sf is not None and f is None),
                         "scored": i in generated and sf is not None, "error_type": et,
                         **{k: meta.get(i, {}).get(k) for k in ("latency_s", "input_tokens", "output_tokens", "error")}})
    with open(out / "labels.jsonl", "w") as fh:
        for r in rows: fh.write(json.dumps(r) + "\n")
    by = defaultdict(list)
    for r in rows: by[r["category"]].append(r)
    summ = {c: {"n": len(v), "right": sum(r["correct"] for r in v), "wrong": sum(not r["correct"] for r in v),
                "sec_per_case": round(sum(r["latency_s"] or 0 for r in v) / max(len(v), 1), 2)} for c, v in by.items()}
    (out / "labels_summary.json").write_text(json.dumps(summ, indent=1))
    print("\ncategory                  n   right  wrong  s/case")
    for c, s in summ.items(): print(f"{c:24} {s['n']:4} {s['right']:6} {s['wrong']:6} {s['sec_per_case']:7}")
    return rows


# ------------------------------------------------------------------------------------------------ commands
def cmd_run(a, probe=False):
    out = pathlib.Path(a.out).resolve(); (out / "raw").mkdir(parents=True, exist_ok=True)
    os.environ["BFCL_PROJECT_ROOT"] = str(out / "raw")     # must be set before bfcl_eval is imported
    load_dotenv(); sys.path.insert(0, str(ROOT))
    cfg, key, model_id = register_model(a.max_tokens)
    if not server_ok(cfg["base_url"], key): sys.exit(f"model server not answering at {cfg['base_url']} (check Studio + UNSLOTH_TOKEN)")
    data = dataset_dir(a.download); phases = a.phases.split(",")
    if "seeds" in phases and len(phases) > 1: sys.exit("run the seeds phase alone, into its own --out (BFCL keeps one result file per category)")
    wd = Watchdog(a.min_free_gb, cfg["base_url"], key); wd.start()
    json.dump({"model_key": MODEL_KEY, "model_id": model_id, "base_url": cfg["base_url"], "mode": "BFCL prompt mode, greedy, thinking off",
               "max_tokens": a.max_tokens, "bfcl_eval": "2026.3.23", "data": str(data), "phases": phases, "probe": probe,
               "threads": {"single": a.threads, "fixed": a.fixed_threads}, "started": time.strftime("%Y-%m-%d %H:%M")},
              open(out / "run_config.json", "w"), indent=1)
    all_ids = {}
    for ph in phases:
        ids = ids_to_run(data, [ph], a.per_category if probe else a.limit)
        all_ids.update(ids)
        generate(ph, ids, out, a.threads if ph == "single" else a.fixed_threads, wd, cfg["base_url"], key)
        evaluate(list(ids))
    wd.stop.set()
    rows = collect_labels(out, all_ids)
    if probe: project(out, data)
    print(f"\nlabels -> {out}/labels.jsonl   status -> {out}/status.json")


def project(out, data):
    """Turn probe latencies into a time estimate for the full labelling run and for one model on the frozen set."""
    rows = [json.loads(l) for l in open(out / "labels.jsonl")]
    st = json.load(open(out / "status.json"))
    sec = defaultdict(list)
    for r in rows: sec[r["category"]].append(r["latency_s"] or 0)
    sec = {c: sum(v) / len(v) for c, v in sec.items()}
    cand = json.load(open(data / "test_candidates_single_turn.json"))
    n_full = {c: len(cand[c]) for c in NONLIVE + LIVE}; n_full.update({"multi_turn_base": 100, "memory_kv": 155})
    frozen = {c: 90 for c in NONLIVE}; frozen.update({"live_simple": 90, "live_multiple": 90, "live_irrelevance": 90, "live_parallel": 8,
                                                      "live_parallel_multiple": 12, "live_relevance": 8, "multi_turn_base": 100, "memory_kv": 155})
    mem_q = [r for r in rows if r["category"] == "memory_kv"]
    # memory: the probe ran notetaker (5 prereq sessions for its questions); the full run replays 37 sessions in total
    prereq = [json.loads(l) for l in open(out / "labels_raw.jsonl") if "prereq" in json.loads(l)["id"]]
    prereq_s = sum(p["latency_s"] for p in prereq) / max(len(prereq), 1)
    def total(counts, par_single, par_fixed):
        s = sum(counts[c] * sec.get(c, 0) for c in counts if c not in ("multi_turn_base", "memory_kv")) / par_single
        f = (counts["multi_turn_base"] * sec.get("multi_turn_base", 0) + counts["memory_kv"] * sec.get("memory_kv", 0) + 37 * prereq_s) / par_fixed
        return s, f
    proj = {"sec_per_case": {c: round(v, 2) for c, v in sec.items()}, "prereq_session_sec": round(prereq_s, 1),
            "measured_parallel": st.get("effective_parallel"), "assumed_parallel": {"single": 3.0, "fixed": 1.7}}
    for name, counts in (("full_labelling_run", n_full), ("one_model_on_frozen_set", frozen)):
        s, f = total(counts, 3.0, 1.7)
        proj[name] = {"single_turn_h": round(s / 3600, 2), "fixed_h": round(f / 3600, 2), "total_h": round((s + f) / 3600, 2)}
    (out / "projection.json").write_text(json.dumps(proj, indent=1)); print("\nprojection:", json.dumps(proj, indent=1))


def cmd_select(a):
    """Selection rule (docs/pages/2026-11-15_test_data.html): per single-turn category take min(round(wrong_frac*N), #wrong)
    base-wrong items, fill up to N with base-right, top up with wrong if right runs out. Seed 0. Fixed ids unchanged."""
    out = pathlib.Path(a.out).resolve(); data = dataset_dir(a.download)
    rows = [json.loads(l) for l in open(out / "labels.jsonl")]
    by = defaultdict(lambda: {"w": [], "r": []}); n_cat = Counter()
    for r in rows:
        n_cat[r["category"]] += 1; by[r["category"]]["r" if r["correct"] else "w"].append(r["id"])
    manifest = json.load(open(data / "manifest.json"))
    cats = [c for c in NONLIVE + (LIVE if a.include_live else []) if c in by]
    missing = [c for c in NONLIVE + (LIVE if a.include_live else []) if n_cat[c] != len(json.load(open(data / "test_candidates_single_turn.json"))[c])]
    if missing and not a.allow_partial: sys.exit(f"labels incomplete for {missing}; finish `run` or pass --allow-partial")
    rng = random.Random(0); sel, comp = {}, {}
    for c in cats:
        w, r = sorted(by[c]["w"]), sorted(by[c]["r"]); rng.shuffle(w); rng.shuffle(r)
        N = min(a.per_category, len(w) + len(r)); nw = min(len(w), round(a.wrong_frac * N)); nr = min(len(r), N - nw); nw = min(len(w), N - nr)
        sel[c] = [{"id": i, "label": "wrong"} for i in w[:nw]] + [{"id": i, "label": "right"} for i in r[:nr]]
        comp[c] = {"pool": len(w) + len(r), "pool_wrong": len(w), "w_c": round(len(w) / (len(w) + len(r)), 4), "test_wrong": nw, "test_right": nr}
    mac = {r["id"]: r["correct"] for r in rows if r["category"] in ("multi_turn_base", "memory_kv")}
    fixed_cmp = {}
    for c, key_fn in (("multi_turn_base", lambda i: i), ("memory_kv", lambda i: i.replace("memory_", "memory_kv_", 1))):
        lab = manifest["fixed_test_ids"][c]; sel[c] = []
        k = json.load(open(data / "test_fixed_multi_turn_memory.json"))[c]; kag = {e["id"]: e["label_4bit_official"] for e in k}
        agree = n = 0
        for i in lab:
            m = mac.get(key_fn(i)); sel[c].append({"id": i, "label": kag[i], "label_mac_q4": None if m is None else ("right" if m else "wrong")})
            if m is not None: n += 1; agree += (("right" if m else "wrong") == kag[i])
        comp[c] = {"pool": len(lab), "test_wrong": sum(e["label"] == "wrong" for e in sel[c]), "test_right": sum(e["label"] == "right" for e in sel[c]),
                   "label_source": "Kaggle bnb-4bit run (fixed)", "mac_q4_relabelled": n, "mac_q4_agreement": round(agree / n, 3) if n else None}
    total = sum(len(v) for v in sel.values())
    doc = {"name": f"eval_ids_v4_{total}", "frozen": time.strftime("%Y-%m-%d"), "seed": 0,
           "rule": f"single-turn: per category N={a.per_category}, up to {int(a.wrong_frac * 100)}% base-wrong, rest base-right; fixed multi-turn/memory ids unchanged",
           "label_model": json.load(open(out / "run_config.json")), "composition": comp, "ids": sel}
    dst = ROOT / f"data/eval_sets/eval_ids_v4_{total}.json"
    if dst.exists() and not a.force: sys.exit(f"{dst} exists and is frozen; pass --force only if you really mean to rebuild it")
    dst.write_text(json.dumps(doc, indent=1))
    import hashlib; print(json.dumps(comp, indent=1)); print(f"\n{total} ids -> {dst}\nsha256 {hashlib.sha256(dst.read_bytes()).hexdigest()}")


def cmd_select_ratio(a):
    """Current acceptance rule (2026-11-18): TOTAL items, round(wrong_frac*TOTAL) base-wrong + the rest base-right, all
    labels from THIS run's raw score files; multi_turn_base + memory_kv kept whole. See src/bench/acceptance.py."""
    from src.bench import acceptance as acc
    out = pathlib.Path(a.out).resolve(); data = dataset_dir(a.download)
    audit = acc.audit_run(out, data)
    if not audit["total"]["run_complete"] and not a.allow_partial:
        sys.exit(f"run not complete: {json.dumps(audit['total'])} {audit['problems']}")
    keep = tuple(k for k in a.keep_whole.split(",") if k)
    sel, comp, nw, nr = acc.select_ratio(audit["items"], a.total, a.wrong_frac, keep, a.seed)
    name = f"eval_ids_v4_{a.total}_w{round(a.wrong_frac * 100)}"
    doc = {"name": name, "frozen": time.strftime("%Y-%m-%d"), "seed": a.seed, "target_total": a.total, "wrong_frac": a.wrong_frac,
           "keep_whole": list(keep),
           "rule": (f"{a.total} items = {nw} base-wrong + {nr} base-right ({nw / a.total:.2%} / {nr / a.total:.2%}, nearest integers to "
                    f"{a.wrong_frac:.0%}/{1 - a.wrong_frac:.0%}). {', '.join(keep)} kept whole; the remaining wrong/right quota is split across "
                    "single-turn categories proportionally to each category's wrong/right count (largest remainder); within a category "
                    f"ids are shuffled with random.Random('{a.seed}:<category>:<label>')."),
           "replaces": "eval_ids_v4_1003.json (<=80% wrong per single-turn category, Kaggle labels for multi-turn/memory: 648/1003 = 64.6% wrong)",
           "label_model": audit["run_config"], "labels_from": f"{out.name}/raw/score (official bfcl-eval checker)",
           "labels_sha256": acc.sha256(out / "labels.jsonl"),
           "not_counted_prerequisite_sessions": audit["total"]["prereq_sessions"],
           "composition": comp, "ids": sel}
    dst = ROOT / f"data/eval_sets/{name}.json"
    if dst.exists() and not a.force: sys.exit(f"{dst} exists and is frozen; pass --force only if you really mean to rebuild it")
    dst.write_text(json.dumps(doc, indent=1))
    for chk, ok, det in acc.validate_set(doc, audit, data): print(f"[{'PASS' if ok else 'FAIL'}] {chk}: {det}")
    print(f"\n{a.total} ids ({nw} wrong / {nr} right) -> {dst}\nsha256 {acc.sha256(dst)}")


def cmd_examples(a):
    """One base-wrong example per category (falls back to base-right): input, model output, checker verdict, ground truth."""
    out = pathlib.Path(a.out).resolve(); os.environ["BFCL_PROJECT_ROOT"] = str(out / "raw"); sys.path.insert(0, str(ROOT))
    from bfcl_eval.constants.eval_config import RESULT_PATH, SCORE_PATH
    from bfcl_eval.utils import load_dataset_entry, load_ground_truth_entry
    rows = [json.loads(l) for l in open(out / "labels.jsonl")]; ex = {}
    for cat in NONLIVE + LIVE + ["multi_turn_base", "memory_kv"]:
        rs = [r for r in rows if r["category"] == cat]
        if not rs: continue
        prefer = a.prefer_error_types.split(",")
        pick = next((r for p in prefer for r in rs if not r["correct"] and r["error_type"] and p in r["error_type"]), None) \
            or next((r for r in rs if not r["correct"]), rs[0])
        rf = next(RESULT_PATH.glob(f"{BFCL_NAME}/**/BFCL_v4_{cat}_result.json")); sf = next(SCORE_PATH.glob(f"{BFCL_NAME}/**/BFCL_v4_{cat}_score.json"))
        res = next(json.loads(l) for l in open(rf) if json.loads(l)["id"] == pick["id"])
        score = next((json.loads(l) for l in list(open(sf))[1:] if json.loads(l)["id"] == pick["id"]), None)
        entry = next(e for e in load_dataset_entry(cat) if e["id"] == pick["id"])
        try: gt = next(g for g in load_ground_truth_entry(cat) if g["id"] == re.sub(r"^memory_kv_", "memory_", pick["id"]))
        except Exception: gt = None
        ex[cat] = {"id": pick["id"], "correct": pick["correct"], "question": entry["question"], "functions": [f["name"] for f in entry.get("function", [])][:12],
                   "function_schemas": entry.get("function", [])[:8], "error_counts": dict(Counter(r["error_type"] for r in rs if not r["correct"])),
                   "n_scored": len(rs), "n_right": sum(r["correct"] for r in rs),
                   "n_functions": len(entry.get("function", [])), "involved_classes": entry.get("involved_classes"),
                   "model_output": res["result"], "input_tokens": res.get("input_token_count"), "output_tokens": res.get("output_token_count"),
                   "latency_s": pick["latency_s"], "ground_truth": (gt or {}).get("ground_truth"),
                   "checker": None if score is None else {k: score.get(k) for k in ("valid", "error", "error_type")}}
    dst = out / "examples.json"; dst.write_text(json.dumps(ex, indent=1, ensure_ascii=False, default=str)); print(f"{len(ex)} categories -> {dst}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    def common(p, default_out):
        p.add_argument("--out", default=str(ROOT / default_out)); p.add_argument("--download", action="store_true", help=f"fetch {KAGGLE_SLUG} with the kaggle CLI")
    for name, out in (("run", "data/results/testset_labels_e2b_q4"), ("probe", "data/results/testset_probe_e2b_q4")):
        p = sp.add_parser(name); common(p, out)
        p.add_argument("--phases", default="single,fixed"); p.add_argument("--threads", type=int, default=4, help="single-turn parallel requests (= server slots)")
        p.add_argument("--fixed-threads", type=int, default=2, help="multi-turn/memory parallel requests (long histories share one KV cache)")
        p.add_argument("--max-tokens", type=int, default=1024); p.add_argument("--min-free-gb", type=float, default=2.5)
        p.add_argument("--limit", type=int, help="random N ids per category (smoke test)"); p.add_argument("--per-category", type=int, default=3)
    s = sp.add_parser("select"); common(s, "data/results/testset_labels_e2b_q4")
    s.add_argument("--per-category", type=int, default=90); s.add_argument("--wrong-frac", type=float, default=0.8)
    s.add_argument("--include-live", action=argparse.BooleanOptionalAction, default=True); s.add_argument("--allow-partial", action="store_true"); s.add_argument("--force", action="store_true")
    s2 = sp.add_parser("select-ratio", help="70%% wrong / 30%% right test set from this run's labels"); common(s2, "data/results/testset_labels_e2b_q4")
    s2.add_argument("--total", type=int, default=1003); s2.add_argument("--wrong-frac", type=float, default=0.7); s2.add_argument("--seed", type=int, default=0)
    s2.add_argument("--keep-whole", default="multi_turn_base,memory_kv", help="categories taken completely (comma list, empty = none)")
    s2.add_argument("--allow-partial", action="store_true"); s2.add_argument("--force", action="store_true")
    e = sp.add_parser("examples"); common(e, "data/results/testset_labels_e2b_q4")
    e.add_argument("--prefer-error-types", default="multi_turn:instance_state_mismatch,value_error,type_error,simple_function_checker,irrelevance")
    a = ap.parse_args()
    {"run": cmd_run, "probe": lambda a: cmd_run(a, probe=True), "select": cmd_select, "select-ratio": cmd_select_ratio, "examples": cmd_examples}[a.cmd](a)


if __name__ == "__main__":
    main()
