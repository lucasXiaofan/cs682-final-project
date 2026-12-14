"""Run the base model (unsloth/gemma-4-E2B-it-unsloth-bnb-4bit) on BFCL ids locally: same steps as the Kaggle eval notebook
(sections 3-5 of kaggle/notebooks/build.py EVAL), with src/llm/mac_server.py instead of the CUDA server.

  uv run python -m src.scripts.label_local --ids data/eval_sets/label_think_candidates.json --out data/results/local/label-think-candidates \
      --server-python <venv with torch + transformers 5.23 + bitsandbytes 0.50.2>/bin/python [--servers 2] [--think 1] [--sample N]

--sample N: a stratified random N of the ids (seed 0), for the local-vs-Kaggle agreement check.
--teacher <openrouter model>: label with a TEACHER instead of the base (src/llm/teacher_proxy.py behind the same BFCL loop;
  --server-python is then not needed). Non-memory categories run with --threads BFCL threads each, all categories at once.
Output (resumable: categories with a finished score file are skipped): <out>/per_case.jsonl, summary.json, bfcl/, logs/.
"""
import argparse, json, os, pathlib, random, subprocess, sys, threading, time, urllib.request

ROOT = pathlib.Path(__file__).resolve().parents[2]
jl = lambda p: [json.loads(l) for l in open(p) if l.strip()]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ids", required=True); ap.add_argument("--out", required=True)
    ap.add_argument("--server-python", default=""); ap.add_argument("--servers", type=int, default=1)
    ap.add_argument("--think", type=int, default=1); ap.add_argument("--max-new", type=int, default=0)
    ap.add_argument("--max-seq", type=int, default=32768); ap.add_argument("--port", type=int, default=8100)
    ap.add_argument("--sample", type=int, default=0); ap.add_argument("--categories", default="")
    ap.add_argument("--teacher", default=""); ap.add_argument("--temperature", default="0.6"); ap.add_argument("--threads", type=int, default=6)
    a = ap.parse_args()
    max_new = a.max_new or (2048 if a.think else 1024)
    out = pathlib.Path(a.out).resolve(); (out / "logs").mkdir(parents=True, exist_ok=True)
    T = json.load(open(a.ids))
    plan = {c: [x["bfcl_id"] for x in v] for c, v in T["ids"].items()}
    label = {x["bfcl_id"]: x.get("label", "unknown") for v in T["ids"].values() for x in v}
    if a.categories: plan = {c: v for c, v in plan.items() if c in a.categories.split(",")}
    if a.sample:
        tot = sum(map(len, plan.values())); rng = random.Random(0)
        plan = {c: sorted(rng.sample(v, max(1, round(a.sample * len(v) / tot)))) for c, v in plan.items()}
    json.dump({"ids_file": a.ids, "think": a.think, "max_new_tokens": max_new, "plan": {c: len(v) for c, v in plan.items()}},
              open(out / "run_config.json", "w"), indent=1)
    print("plan:", {c: len(v) for c, v in plan.items()}, "total", sum(map(len, plan.values())), flush=True)

    assert a.teacher or a.server_python, "--server-python is required for the base model"
    if a.teacher: a.servers = 1
    servers = []
    for g in range(a.servers):
        cmd = ([sys.executable, "-m", "src.llm.teacher_proxy", str(a.port + g), a.teacher, a.temperature] if a.teacher else
               [a.server_python, "-I", str(ROOT / "src/llm/mac_server.py"), str(a.port + g), "none", str(a.max_seq), str(a.think)])
        servers.append(subprocess.Popen(cmd, cwd=str(ROOT),
                                        stdout=open(out / f"logs/server{g}.log", "a"), stderr=subprocess.STDOUT,
                                        env=dict(os.environ, TORCHDYNAMO_DISABLE="1", PYTORCH_ENABLE_MPS_FALLBACK="0")))
    try:
        for g in range(a.servers):
            for _ in range(120):
                try: urllib.request.urlopen(f"http://127.0.0.1:{a.port + g}/v1/models", timeout=5); break
                except Exception:
                    assert servers[g].poll() is None, open(out / f"logs/server{g}.log").read()[-3000:]; time.sleep(5)
            print("server", g, "up", flush=True)

        def run(cat, port, step):
            root = out / "bfcl" / cat; root.mkdir(parents=True, exist_ok=True)
            json.dump(plan[cat], open(root / "want.json", "w"))
            env = dict(os.environ, BFCL_PROJECT_ROOT=str(root), MAX_NEW_TOKENS=str(max_new),
                       BFCL_THREADS=str(a.threads if a.teacher and cat != "memory_kv" else 1))
            with open(out / f"logs/{step}_{cat}.log", "a") as log:
                return subprocess.run([sys.executable, str(ROOT / "kaggle/src/bfcl_run.py"), step, cat, str(root / "want.json"), str(port)],
                                      env=env, cwd=str(root), stdout=log, stderr=subprocess.STDOUT).returncode
        done_cats = {c for c in plan if next((out / "bfcl" / c).glob(f"score/**/*{c}_score.json"), None)}
        todo = sorted((c for c in plan if c not in done_cats), key=lambda c: -len(plan[c]))
        timing, lock = {}, threading.Lock()
        def worker(g):
            while True:
                with lock:
                    if not todo: return
                    cat = todo.pop(0)
                t0 = time.time(); rc = run(cat, a.port + g, "generate")
                rc2 = run(cat, 0, "evaluate")
                timing[cat] = {"server": g, "generate_s": round(time.time() - t0), "rc": rc, "evaluate_rc": rc2}
                print(cat, timing[cat], flush=True)
        ts = [threading.Thread(target=worker, args=(0 if a.teacher else g,)) for g in range(len(todo) if a.teacher else a.servers)]
        [t.start() for t in ts]; [t.join() for t in ts]
    finally:
        for p in servers: p.terminate()

    cases = []
    for cat, want in plan.items():
        root = out / "bfcl" / cat
        done = {r["id"] for p in root.glob("result/**/*_result.json") for r in jl(p)}
        sf = next(root.glob(f"score/**/*{cat}_score.json"), None)
        failed = {r["id"] for r in jl(sf)[1:]} if sf else set()
        for i in want:
            gen = i in done and sf is not None
            cases.append({"id": i, "category": cat, "base_label": label[i], "generated": gen, "correct": gen and i not in failed})
    with open(out / "per_case.jsonl", "w") as f:
        for c in cases: f.write(json.dumps(c) + "\n")
    acc = sum(c["correct"] for c in cases) / max(1, len(cases))
    json.dump({"run": out.name, "model": a.teacher or "unsloth/gemma-4-E2B-it-unsloth-bnb-4bit (NF4 -> fp16 dequant, MPS)", "thinking": bool(a.think),
               "temperature": float(a.temperature) if a.teacher else 0.0,
               "items": len(cases), "generated": sum(c["generated"] for c in cases), "accuracy": round(acc, 4),
               "max_new_tokens": max_new, "bfcl_eval": "2026.3.23", "timing": timing}, open(out / "summary.json", "w"), indent=1)
    print(f"{out.name}: accuracy {acc:.1%} on {len(cases)} items ({sum(c['generated'] for c in cases)} generated)")


if __name__ == "__main__":
    main()
