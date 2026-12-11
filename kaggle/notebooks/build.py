"""Build the two public Kaggle notebooks from the code in kaggle/src/ and src/train/ (so the notebooks never drift):

  python kaggle/notebooks/build.py
    -> kaggle/notebooks/cs682_eval_bfcl_w70.ipynb   evaluate base model or any LoRA adapter on the frozen 1,003-item test set
    -> kaggle/notebooks/cs682_train_qlora.ipynb     QLoRA-train Gemma 4 E2B on a training set, publish the adapter as a Kaggle Model
"""
import json, pathlib

ROOT = pathlib.Path(__file__).resolve().parents[2]
NB = ROOT / "kaggle" / "notebooks"
read = lambda p: (ROOT / p).read_text()

# Runs with Internet OFF: packages come from the dataset langzhelu/cs682-offline-packages, the base model from the Kaggle
# Model langzhelu/gemma-4-e2b-it-unsloth-bnb-4bit. Without them attached (and Internet on) it falls back to PyPI / Hugging Face.
PACKAGES_DS = "langzhelu/cs682-offline-packages"
BASE_MODEL_KAGGLE = "langzhelu/gemma-4-e2b-it-unsloth-bnb-4bit/transformers/default/1"
SETUP = r"""
import glob, json, os, subprocess, sys
HF_BASE = "unsloth/gemma-4-E2B-it-unsloth-bnb-4bit"
pk = sorted(glob.glob("/kaggle/input/**/python311.tgz", recursive=True))
PKG = os.path.dirname(pk[0]) if pk else None          # offline packages dataset attached?
def pip(*args):
    src = ["--no-index", "--find-links", f"{PKG}/unsloth"] if PKG else []
    r = subprocess.run([sys.executable, "-m", "pip", "install", "-q", *src, *args], capture_output=True, text=True)
    assert r.returncode == 0, r.stdout[-3000:] + r.stderr[-3000:]
pip("unsloth")                                        # same pins as the baseline notebook
pip("--no-deps", "transformers==5.10.1", "tokenizers>=0.22.0,<=0.23.0")
pip("huggingface_hub>=1.5.0,<2.0")
pip("--no-deps", "--upgrade", "timm")
print("packages:", PKG or "PyPI (internet)")

def find_base():
    for c in sorted(glob.glob("/kaggle/input/**/config.json", recursive=True)):
        d = os.path.dirname(c)
        if not os.path.exists(f"{d}/adapter_config.json") and glob.glob(f"{d}/*.safetensors") and "gemma" in open(c).read().lower():
            return d
    return HF_BASE
if MODEL_ID == "auto": MODEL_ID = find_base()
assert os.path.isdir(MODEL_ID) or not PKG, "offline run but no base model attached: Add Input -> Models -> langzhelu/gemma-4-e2b-it-unsloth-bnb-4bit"
if os.path.isdir(MODEL_ID): os.environ.update(HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1")
print("base model:", MODEL_ID)
"""


def md(s): return {"cell_type": "markdown", "metadata": {}, "source": s.strip("\n")}
def code(s): return {"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [], "source": s.strip("\n")}
def writefile(path, src): return code(f"%%writefile {path}\n{src}")


def save(name, cells):
    nb = {"cells": cells, "nbformat": 4, "nbformat_minor": 5,
          "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
                       "language_info": {"name": "python"}}}
    (NB / name).write_text(json.dumps(nb, indent=1) + "\n"); print("wrote", NB / name)


# ----------------------------------------------------------------------------------------------------------- eval
EVAL = [
md("""
# CS682 eval: Gemma 4 E2B (+ optional LoRA) on the frozen BFCL V4 test set (1,003 items)
**Test set:** Kaggle dataset [`langzhelu/cs682-bfcl-v4-test-w70-1003`](https://www.kaggle.com/datasets/langzhelu/cs682-bfcl-v4-test-w70-1003),
file `eval_ids_v4_1003_w70.json`: 1,003 BFCL V4 ids in 13 categories (single-turn, `multi_turn_base` 100, `memory_kv` 155),
**70% items the 4-bit base model gets wrong, 30% it gets right**, so the base model scores about **30%**.
**Harness:** the official `bfcl-eval` 2026.3.23 (generation + checkers), **prompt mode** (tool docs in the system prompt,
the model writes `[func(a=1), ...]`), greedy. One model server per T4.

**How to use** (Kaggle UI): *Copy & Edit* → **Add Input**: the test dataset above, plus (optional) your trained model from
`<you>/cs682-gemma4-e2b-distill` → Settings: **GPU T4 x2**, Internet can stay **off** → set the parameters below → **Save Version → Save & Run All**.
The copy already has the offline inputs attached: dataset `langzhelu/cs682-offline-packages` (packages) and model
`langzhelu/gemma-4-e2b-it-unsloth-bnb-4bit` (base model). Keep them.
- no model attached → evaluates the **base** model
- `THINKING`: `False` for a `call` adapter, `True` for a `think` adapter (you can also evaluate a model both ways)
- runtime: about 3 h with thinking off, longer with it on; `TIME_BUDGET_H` stops generation in time, unfinished items count as wrong

**Output** (`/kaggle/working/`): `summary.json` (overall accuracy, accuracy on base-wrong / base-right items, per category),
`per_case.jsonl`, `bfcl/` (BFCL result + score files), `logs/`.
"""),
code("""
# ---- parameters ----
MODEL_ID = "auto"       # "auto": the attached base model (langzhelu/gemma-4-e2b-it-unsloth-bnb-4bit), else unsloth/... from Hugging Face
ADAPTER = "auto"        # "auto": the LoRA adapter attached under /kaggle/input (none attached -> base model); None: force base; or a path
THINKING = False        # True: Gemma thinking on, the thought channel is stripped before BFCL scores the answer
TEST_FILE = "eval_ids_v4_1003_w70.json"   # test-id file: a path, or a file name searched under /kaggle/input
RUN_NAME = ""           # free label stored in summary.json (default: adapter folder name or "base")
SMOKE = 0               # >0: only this many items per category (memory: one small scenario), for a quick pipeline check
MAX_NEW_TOKENS = 2048 if THINKING else 1024
MAX_SEQ_LEN = 32768
TIME_BUDGET_H = 10.5    # generation stops after this; unfinished items count as wrong
BFCL_VERSION = "2026.3.23"
"""),
md("## 1. Install: Unsloth in the kernel's Python, `bfcl-eval` in its own Python 3.11 venv (it pins numpy 1.26)"),
code(SETUP),
code("""
sh = lambda c: subprocess.run(c, shell=True, capture_output=True, text=True)
if PKG:   # offline: bundled CPython 3.11 + the exact wheel set
    os.makedirs("/kaggle/tmp", exist_ok=True); assert sh(f"tar -xzf {PKG}/python311.tgz -C /kaggle/tmp").returncode == 0
    py311 = glob.glob("/kaggle/tmp/cpython-3.11*/bin/python3.11")[0]
    r = sh(f"uv venv /kaggle/tmp/bfcl --python {py311} -q && uv pip install -q --offline --no-index --no-deps --find-links {PKG}/bfcl "
           f"--python /kaggle/tmp/bfcl/bin/python -r {PKG}/bfcl/requirements.txt")
else:
    r = sh(f"pip install -q uv && uv venv /kaggle/tmp/bfcl --python 3.11 -q && "
           f"uv pip install -q --python /kaggle/tmp/bfcl/bin/python bfcl-eval=={BFCL_VERSION} soundfile")
print(r.stdout[-2000:], r.stderr[-2000:]); assert r.returncode == 0
print(sh("/kaggle/tmp/bfcl/bin/python -c 'import bfcl_eval; print(\\"bfcl-eval ok\\")'").stdout)
print(sh("nvidia-smi -L").stdout)
"""),
md("## 2. Test ids and the model to evaluate"),
code("""
import glob, json, os, pathlib
W = "/kaggle/working"
TEST = json.load(open(TEST_FILE if os.path.isfile(TEST_FILE) else sorted(glob.glob(f"/kaggle/input/**/{TEST_FILE}", recursive=True))[0]))
LABEL = {x["bfcl_id"]: x.get("label", "unknown") for v in TEST["ids"].values() for x in v}
PLAN = {c: [x["bfcl_id"] for x in v] for c, v in TEST["ids"].items()}
if SMOKE:
    PLAN = {c: ([i for i in v if "notetaker" in i] if c == "memory_kv" else v)[:SMOKE] for c, v in PLAN.items()}
print(TEST["name"], {c: len(v) for c, v in PLAN.items()}, "total", sum(map(len, PLAN.values())))

if ADAPTER == "auto":
    found = sorted(glob.glob("/kaggle/input/**/adapter_config.json", recursive=True))
    assert len(found) <= 1, f"several adapters attached, set ADAPTER to one of: {found}"
    ADAPTER = os.path.dirname(found[0]) if found else None
ADAPTER_LOAD = None
if ADAPTER:   # copy and point the adapter at the base model in use (the attached Kaggle copy when offline)
    import shutil
    ADAPTER_LOAD = "/kaggle/tmp/adapter"; shutil.rmtree(ADAPTER_LOAD, ignore_errors=True); shutil.copytree(ADAPTER, ADAPTER_LOAD)
    cfg = json.load(open(f"{ADAPTER_LOAD}/adapter_config.json")); print("adapter:", ADAPTER, "| trained on", cfg.get("base_model_name_or_path"))
    cfg["base_model_name_or_path"] = MODEL_ID; json.dump(cfg, open(f"{ADAPTER_LOAD}/adapter_config.json", "w"), indent=1)
else: print("no adapter: evaluating the base model", MODEL_ID)
RUN_NAME = RUN_NAME or (pathlib.Path(ADAPTER).parent.name if ADAPTER and pathlib.Path(ADAPTER).name.isdigit() else
                        pathlib.Path(ADAPTER).name if ADAPTER else "base") + ("-think" if THINKING else "-nothink")
print("run:", RUN_NAME)
"""),
md("## 3. One OpenAI-compatible server per GPU"),
writefile("/kaggle/working/server.py", read("kaggle/src/server.py")),
code("""
import time, urllib.request
os.makedirs(f"{W}/logs", exist_ok=True)
N_GPU = max(1, len(subprocess.run(["nvidia-smi", "-L"], capture_output=True, text=True).stdout.strip().splitlines()))
servers = []
for g in range(N_GPU):
    env = dict(os.environ, CUDA_VISIBLE_DEVICES=str(g))
    servers.append(subprocess.Popen(["python", f"{W}/server.py", str(8000 + g), MODEL_ID, ADAPTER_LOAD or "none", str(MAX_SEQ_LEN), str(int(THINKING))],
                                    env=env, stdout=open(f"{W}/logs/server{g}.log", "w"), stderr=subprocess.STDOUT))
for g in range(N_GPU):
    for _ in range(180):
        try: urllib.request.urlopen(f"http://127.0.0.1:{8000+g}/v1/models", timeout=5); break
        except Exception:
            assert servers[g].poll() is None, open(f"{W}/logs/server{g}.log").read()[-3000:]
            time.sleep(10)
    print("server", g, "up")
req = urllib.request.Request("http://127.0.0.1:8000/v1/chat/completions", headers={"Content-Type": "application/json"},
    data=json.dumps({"max_tokens": MAX_NEW_TOKENS, "messages": [
        {"role": "system", "content": "You can call get_weather(city: str). Reply ONLY with a python list of calls, e.g. [f(a=1)]."},
        {"role": "user", "content": "Weather in Paris?"}]}).encode())
print("smoke:", json.loads(urllib.request.urlopen(req, timeout=900).read())["choices"][0]["message"]["content"])
"""),
md("## 4. BFCL generation (categories spread over the GPUs), then official scoring"),
writefile("/kaggle/working/bfcl_run.py", read("kaggle/src/bfcl_run.py")),
code("""
import threading
PY = "/kaggle/tmp/bfcl/bin/python"; deadline = time.time() + TIME_BUDGET_H * 3600
SEC = {"multi_turn_base": 45, "memory_kv": 55, "memory_vector": 55, "memory_rec_sum": 55, "multi_turn_miss_param": 45, "multi_turn_miss_func": 45}            # rough seconds per item on a T4 (memory includes its replay sessions)
cost = {c: SEC.get(c, 4) * len(v) for c, v in PLAN.items() if v}
todo, lock = sorted(cost, key=cost.get, reverse=True), threading.Lock()   # one shared queue, longest first: each GPU takes
print("queue:", todo, "| estimated hours if split evenly:", round(sum(cost.values()) / 3600 / N_GPU, 1))  # the next category when free
# (a fixed split from these guesses left one GPU 10 h and the other 2.3 h when an adapter wrote much longer replies, 2026-12-01)
timing = {}
def run(cat, port, step, timeout):
    root = f"{W}/bfcl/{cat}"; os.makedirs(root, exist_ok=True)
    json.dump(PLAN[cat], open(f"{root}/want.json", "w"))
    env = dict(os.environ, BFCL_PROJECT_ROOT=root, MAX_NEW_TOKENS=str(MAX_NEW_TOKENS), PYTHONPATH=W)
    with open(f"{W}/logs/{step}_{cat}.log", "w") as log:
        try: return subprocess.run([PY, f"{W}/bfcl_run.py", step, cat, f"{root}/want.json", str(port)], env=env, cwd=W,
                                   stdout=log, stderr=subprocess.STDOUT, timeout=max(60, timeout)).returncode
        except subprocess.TimeoutExpired: return "timeout"
def worker(g):
    while True:
        with lock:
            if not todo: return
            cat = todo.pop(0)
        t0 = time.time(); rc = run(cat, 8000 + g, "generate", deadline - time.time())
        timing[cat] = {"gpu": g, "generate_s": round(time.time() - t0), "rc": rc}; print(cat, timing[cat], flush=True)
ts = [threading.Thread(target=worker, args=(g,)) for g in range(N_GPU)]
[t.start() for t in ts]; [t.join() for t in ts]
for p in servers: p.terminate()
for cat in cost:
    t0 = time.time(); timing[cat]["evaluate_rc"] = run(cat, 0, "evaluate", 3600); timing[cat]["evaluate_s"] = round(time.time() - t0)
"""),
md("## 5. Summary: accuracy over all planned items (missing = wrong), and on base-wrong vs base-right items"),
code("""
jl = lambda p: [json.loads(l) for l in open(p) if l.strip()]
cases = []
for cat, want in PLAN.items():
    root = pathlib.Path(f"{W}/bfcl/{cat}")
    done = {r["id"] for p in root.glob("result/**/*_result.json") for r in jl(p)}
    sf = next(root.glob(f"score/**/*{cat}_score.json"), None)
    failed = {r["id"] for r in jl(sf)[1:]} if sf else set()
    for i in want:
        gen = i in done and sf is not None
        cases.append({"id": i, "category": cat, "base_label": LABEL[i], "generated": gen, "correct": gen and i not in failed})
acc = lambda xs: round(sum(c["correct"] for c in xs) / max(1, len(xs)), 4)
summ = {"run": RUN_NAME, "model": MODEL_ID, "adapter": ADAPTER, "thinking": THINKING, "test_set": TEST["name"], "smoke": SMOKE,
        "items": len(cases), "generated": sum(c["generated"] for c in cases), "accuracy": acc(cases),
        "accuracy_on_base_wrong": acc([c for c in cases if c["base_label"] == "wrong"]),
        "accuracy_on_base_right": acc([c for c in cases if c["base_label"] == "right"]),
        "per_category": {cat: {"n": len(xs), "generated": sum(c["generated"] for c in xs), "accuracy": acc(xs)}
                         for cat in PLAN for xs in [[c for c in cases if c["category"] == cat]]},
        "fix_rate": acc([c for c in cases if c["base_label"] == "wrong"]),            # base-wrong items now right
        "break_rate": round(1 - acc([c for c in cases if c["base_label"] == "right"]), 4) if any(c["base_label"] == "right" for c in cases) else None,
        "mode": "BFCL prompt mode, greedy", "max_new_tokens": MAX_NEW_TOKENS, "bfcl_eval": BFCL_VERSION, "timing": timing}
# natural accuracy: the 70/30 set oversamples base-wrong items; reweight each (category, label) stratum to its BFCL V4 share
WTS = TEST.get("weights")
if WTS:
    nat, wsum = 0.0, 0.0
    for cat, wl in WTS.items():
        for lab, w in wl.items():
            xs = [c for c in cases if c["category"] == cat and c["base_label"] == lab]
            if xs and w > 0: nat += w * acc(xs); wsum += w
    summ["natural_accuracy"] = round(nat / wsum, 4) if wsum else None
    summ["headline"] = "natural_accuracy (reweighted); 'accuracy' is the unweighted 70/30 test-set score"
json.dump(summ, open(f"{W}/summary.json", "w"), indent=1)
with open(f"{W}/per_case.jsonl", "w") as f:
    for c in cases: f.write(json.dumps(c) + "\\n")
if summ.get("natural_accuracy") is not None: print(f"{RUN_NAME}: NATURAL accuracy {summ['natural_accuracy']:.1%} (headline) | fix rate {summ['fix_rate']:.1%} | break rate {summ['break_rate']:.1%}")
print(f"{RUN_NAME}: accuracy {summ['accuracy']:.1%} on {summ['items']} items ({summ['generated']} generated) | "
      f"base-wrong items {summ['accuracy_on_base_wrong']:.1%} | base-right items {summ['accuracy_on_base_right']:.1%}")
for cat, s in summ["per_category"].items(): print(f"  {cat:24s} n={s['n']:4d}  acc={s['accuracy']:.1%}")
"""),
]

# ---------------------------------------------------------------------------------------------------------- train
TRAIN = [
md("""
# CS682 train: QLoRA Gemma 4 E2B on BFCL-style trajectories → public Kaggle Model
**Base:** `unsloth/gemma-4-E2B-it-unsloth-bnb-4bit` (4-bit), LoRA r16 on attention + MLP, loss on model turns only. One notebook, every run:

| `TRAIN_SIZE` | rows | data |
|---|---|---|
| `200` | 200 | [`langzhelu/cs682-train-200-v4`](https://www.kaggle.com/datasets/langzhelu/cs682-train-200-v4) |
| `500` | 500 | the 200 + the 300 rows of the 800 set marked `in500` (nested: 200 ⊂ 500 ⊂ 1000) |
| `1000` | 1,000 | [`langzhelu/cs682-train-200-v4`](https://www.kaggle.com/datasets/langzhelu/cs682-train-200-v4) + [`langzhelu/cs682-train-800-v4`](https://www.kaggle.com/datasets/langzhelu/cs682-train-800-v4) |

All three have the same mix (70% rows aimed at the base model's failures, 30% anchor rows for skills it already has; 800 = 4x 200 per cell).
- `VARIANT="think"`: teacher reasoning in Gemma's thought channel → evaluate with `THINKING=True`
- `VARIANT="call"`: answers only → evaluate with `THINKING=False`
- `SEED`: 3407 is the default; one repeat with `SEED=1` measures seed variance
- `PLACEBO=True`: train on [`langzhelu/cs682-train-placebo-200`](https://www.kaggle.com/datasets/langzhelu/cs682-train-placebo-200) (200 general-chat rows, no tool use) instead: the noise-floor control

**How to use** (Kaggle UI): *Copy & Edit* (keeps the inputs: the three datasets above, `langzhelu/cs682-offline-packages`,
the model `langzhelu/gemma-4-e2b-it-unsloth-bnb-4bit`) → Settings: **GPU T4 x2**, Internet **off** → set the parameters → **Save Version → Save & Run All**.
Time on one T4: 200 rows ≈ 35 min, 500 ≈ 1.5 h, 1,000 ≈ 3 h.

**Output:** the adapter in `/kaggle/working/adapter/`; publish it with the CPU notebook *cs682-publish-adapter* (or here with Internet on +
a `KAGGLE_API_TOKEN` secret) as `<you>/cs682-gemma4-e2b-distill/transformers/<VARIATION>`; evaluate with *cs682-eval-bfcl-w70*.

**Naming:** `VARIATION = train<TRAIN_SIZE>v4-<VARIANT>-qlora-r<rank>-ep<epochs>[-s<SEED>][-<TAG>]`, placebo: `placebo200-<VARIANT>-...`.
"""),
code("""
# ---- parameters ----
TRAIN_SIZE = 200        # 200 | 500 | 1000  (nested subsets with the same mix)
VARIANT = "think"       # "think" (thought channel, evaluate with thinking on) | "call" (answers only, evaluate with thinking off)
SEED = 3407             # 3407 = default; use another value (e.g. 1) for the seed-variance repeat
PLACEBO = False         # True: 200 general-chat rows instead (noise-floor control); TRAIN_SIZE is ignored
MAX_LEN = 8192
EPOCHS, LR, RANK = 2, 1e-4, 16
TAG = ""                # optional suffix for anything else you changed, e.g. "lr2e-4"
PILOT_STEPS = 0         # >0: VRAM check on the longest rows only (no adapter saved, nothing published)
PUBLISH = True          # upload the adapter as a public Kaggle Model (only with Internet on + KAGGLE_API_TOKEN secret)
MODEL_ID = "auto"       # "auto": the attached base model, else unsloth/gemma-4-E2B-it-unsloth-bnb-4bit from Hugging Face
MODEL_OWNER = None      # None = your own Kaggle account
MODEL_SLUG = "cs682-gemma4-e2b-distill"

assert TRAIN_SIZE in (200, 500, 1000) and VARIANT in ("think", "call")
DATA = "placebo200" if PLACEBO else f"train{TRAIN_SIZE}v4"
TYPES = "P" if PLACEBO else "ABCD"
VARIATION = f"{DATA}-{VARIANT}-qlora-r{RANK}-ep{EPOCHS:g}" + (f"-s{SEED}" if SEED != 3407 else "") + (f"-{TAG}" if TAG else "")
print("variation:", VARIATION)
"""),
code(SETUP),
writefile("/kaggle/working/sft_qlora.py", read("src/train/sft_qlora.py")),
code("""
import glob, subprocess
import json
import random
def load(slug):
    found = sorted(glob.glob(f"/kaggle/input/**/{slug}/**/sft_{VARIANT}.jsonl", recursive=True))
    assert len(found) == 1, f"needs the dataset langzhelu/{slug} attached (Add Input); found {found}"
    print("reading", found[0]); return [json.loads(l) for l in open(found[0]) if l.strip()]
if PLACEBO:
    rows = load("cs682-train-placebo-200")
else:
    rows = load("cs682-train-200-v4")
    if TRAIN_SIZE > 200:
        more = load("cs682-train-800-v4")
        rows += [r for r in more if r["in500"]] if TRAIN_SIZE == 500 else more
n_expected = 200 if PLACEBO else TRAIN_SIZE
assert len(rows) == n_expected and len({r["id"] for r in rows}) == len(rows), (len(rows), n_expected)
random.Random(SEED).shuffle(rows)
print("rows by origin:", {o: sum(r.get("origin", "") == o for r in rows) for o in sorted({r.get("origin", "") for r in rows})},
      "| by role:", {o: sum(r.get("role", "") == o for r in rows) for o in sorted({r.get("role", "") for r in rows})})
found = [DATA]
DATA_FILE = "/kaggle/working/train_rows.jsonl"
with open(DATA_FILE, "w") as f:
    for r in rows: f.write(json.dumps(r, ensure_ascii=False) + "\\n")
print("training files:", found, "->", len(rows), "rows")
print(subprocess.run(["nvidia-smi", "-L"], capture_output=True, text=True).stdout)
"""),
code("""
!python /kaggle/working/sft_qlora.py --data {DATA_FILE} --out /kaggle/working/adapter --max-len {MAX_LEN} --types {TYPES} \\
    --epochs {EPOCHS} --lr {LR} --rank {RANK} --pilot-steps {PILOT_STEPS} --model {MODEL_ID} --seed {SEED}
"""),
code("""
import json, os
info = json.load(open("/kaggle/working/adapter/train_info.json")); info["variation"] = VARIATION; info["data_file"] = DATA_FILE
json.dump(info, open("/kaggle/working/adapter/train_info.json", "w"), indent=1); print(json.dumps(info, indent=1))
ac = "/kaggle/working/adapter/adapter_config.json"   # record the public base name, not the local /kaggle/input path
if os.path.exists(ac): c = json.load(open(ac)); c["base_model_name_or_path"] = HF_BASE; json.dump(c, open(ac, "w"), indent=1)
"""),
md("## Publish the adapter as a Kaggle Model variation"),
writefile("/kaggle/working/publish_model.py", read("kaggle/src/publish_model.py")),
code("""
import urllib.request
def online():
    try: urllib.request.urlopen("https://www.kaggle.com", timeout=5); return True
    except Exception: return False
if not PILOT_STEPS and PUBLISH and not online():
    PUBLISH = False
    print("Internet is off: not publishing here. Publish with the CPU notebook cs682-publish-adapter (Add Input -> this "
          f"notebook's output), variation {VARIATION}")
if PILOT_STEPS or not PUBLISH:
    print("not publishing (pilot run or PUBLISH=False); the adapter is in /kaggle/working/adapter")
else:
    from kaggle_secrets import UserSecretsClient
    s = UserSecretsClient()
    for k in ["KAGGLE_API_TOKEN", "KAGGLE_USERNAME", "KAGGLE_KEY"]:
        try: os.environ[k] = s.get_secret(k)
        except Exception: pass
if not PILOT_STEPS and PUBLISH and not (os.environ.get("KAGGLE_API_TOKEN") or os.environ.get("KAGGLE_KEY")):
    print("NOT PUBLISHED: no KAGGLE_API_TOKEN secret (Add-ons -> Secrets). The adapter is in /kaggle/working/adapter;\\n"
          "publish it later from a laptop: python kaggle/src/publish_model.py <downloaded adapter dir> " + VARIATION)
elif not PILOT_STEPS and PUBLISH:
    subprocess.run(["pip", "install", "-q", "-U", "kaggle"], check=True)
    owner = ["--owner", MODEL_OWNER] if MODEL_OWNER else []
    r = subprocess.run(["python", "/kaggle/working/publish_model.py", "/kaggle/working/adapter", VARIATION, "--model", MODEL_SLUG,
                        "--notes", f"{DATA} {info['rows']} rows, loss {info['train_loss']:.4f}", *owner], capture_output=True, text=True)
    print(r.stdout[-3000:], r.stderr[-3000:])
"""),
]

# -------------------------------------------------------------------------------------------------------- publish
PUBLISH_NB = [
md("""
# CS682 publish: training-notebook output → public Kaggle Model variation
The training notebook runs with Internet off, so it cannot upload. This small **CPU** notebook (Internet on; CPU sessions
start right away) publishes its adapter as `<you>/cs682-gemma4-e2b-distill/transformers/<VARIATION>`, the name recorded in
`train_info.json` by the training run.

**How to use:** *Copy & Edit* → **Add Input → Your Work / Notebooks**: your *cs682-train-qlora* run (its output) → Settings:
Accelerator **None**, **Internet on** → **Add-ons → Secrets**: `KAGGLE_API_TOKEN` (Kaggle → Settings → API → Create New
Token), attach it to this notebook → **Save & Run All**.
"""),
code("""
MODEL_SLUG = "cs682-gemma4-e2b-distill"
MODEL_OWNER = None      # None = your own account
VARIATION = "auto"      # "auto": the name in train_info.json
"""),
writefile("/kaggle/working/publish_model.py", read("kaggle/src/publish_model.py")),
code("""
import glob, json, os, shutil, subprocess
found = sorted(glob.glob("/kaggle/input/**/adapter/adapter_config.json", recursive=True))
assert len(found) == 1, f"attach exactly one training-notebook output with an adapter/ folder, found: {found}"
src = os.path.dirname(found[0]); dst = "/kaggle/working/adapter"
shutil.rmtree(dst, ignore_errors=True); shutil.copytree(src, dst)   # /kaggle/input is read-only
info = json.load(open(f"{dst}/train_info.json"))
VARIATION = info["variation"] if VARIATION == "auto" else VARIATION
print("adapter:", src, "| variation:", VARIATION, "| rows", info.get("rows"), "loss", info.get("train_loss"))
from kaggle_secrets import UserSecretsClient
s = UserSecretsClient()
for k in ["KAGGLE_API_TOKEN", "KAGGLE_USERNAME", "KAGGLE_KEY"]:
    try: os.environ[k] = s.get_secret(k)
    except Exception: pass
assert os.environ.get("KAGGLE_API_TOKEN") or os.environ.get("KAGGLE_KEY"), "add the KAGGLE_API_TOKEN secret (Add-ons -> Secrets)"
subprocess.run(["pip", "install", "-q", "-U", "kaggle"], check=True)
owner = ["--owner", MODEL_OWNER] if MODEL_OWNER else []
r = subprocess.run(["python", "/kaggle/working/publish_model.py", dst, VARIATION, "--model", MODEL_SLUG,
                    "--notes", f"{info.get('rows')} rows, loss {info.get('train_loss')}", *owner], capture_output=True, text=True)
print(r.stdout[-3000:], r.stderr[-3000:])
"""),
]

# ------------------------------------------------------------------------------------------- base-model eval, think vs not
# Same code as EVAL, but pinned to the bnb-4bit base model (no adapter), one notebook per thinking mode (both together do
# not fit in one 12 h Kaggle session). Answers: what does the *bnb* base score on the 1,003 test items with / without thinking
# (the test set's 70/30 labels came from a different, QAT, base run).
BASE_PATH = "/kaggle/input/gemma-4-e2b-it-unsloth-bnb-4bit/transformers/default/1"
def base_eval(thinking, test_file="eval_ids_v4_1003_w70.json", run_name=None):
    mode = "think" if thinking else "nothink"
    run_name = run_name or f"base-bnb-{mode}"
    cells = [dict(c) for c in EVAL]
    cells[0] = md(f"""
# CS682 baseline: bnb-4bit Gemma 4 E2B base model, thinking **{"ON" if thinking else "OFF"}**, frozen BFCL V4 test set (1,003 items)
Model: `FastModel.from_pretrained("{BASE_PATH}", load_in_4bit=True)`, **no adapter**, greedy (`do_sample=False`),
BFCL prompt mode, official `bfcl-eval` scoring. Twin notebook: `cs682-eval-base-{"nothink" if thinking else "think"}`.
Inputs: `langzhelu/cs682-bfcl-v4-test-w70-1003`, `langzhelu/cs682-offline-packages`, model `{BASE_MODEL_KAGGLE}`. GPU T4 x2, Internet off.
Output: `summary.json` (`run` = `base-bnb-{mode}`), `per_case.jsonl`, `bfcl/`, `logs/` (server logs show `thought_chars` per call,
so you can check that thinking is really {"on" if thinking else "off"}).
""")
    cells[1] = code(f"""
# ---- parameters (pinned: base model, no adapter) ----
MODEL_ID = "{BASE_PATH}"
import glob, os
if not os.path.isdir(MODEL_ID):   # Kaggle sometimes mounts models under /kaggle/input/models/<owner>/...
    hits = sorted(glob.glob("/kaggle/input/**/gemma-4-e2b-it-unsloth-bnb-4bit/transformers/default/1", recursive=True))
    MODEL_ID = hits[0] if hits else "auto"
ADAPTER = None          # base model only
assert not glob.glob("/kaggle/input/**/adapter_config.json", recursive=True), "an adapter is attached; this notebook is base-only"
THINKING = {thinking}
TEST_FILE = "{test_file}"
RUN_NAME = "{run_name}"
SMOKE = 0
MAX_NEW_TOKENS = 2048 if THINKING else 1024
MAX_SEQ_LEN = 32768
TIME_BUDGET_H = 10.5    # generation stops after this; unfinished items count as wrong
BFCL_VERSION = "2026.3.23"
print("model:", MODEL_ID, "| thinking:", THINKING)
""")
    return cells


# ------------------------------------------------------------------- thinking-on labels for new test-set candidates
# base_eval(True) on an id list written into the notebook itself (no dataset upload). Lists: src/scripts/make_label_ids.py.
def label_think(pool):
    ids = (ROOT / f"data/eval_sets/label_think_{pool}.json").read_text()
    n = sum(map(len, json.loads(ids)["ids"].values()))
    cells = base_eval(True, test_file="/kaggle/working/label_ids.json", run_name=f"label-bnb-think-{pool}")
    cells[0] = md(f"""
# CS682 labelling: bnb-4bit Gemma 4 E2B base, thinking **ON**, greedy, {n} BFCL V4 `{pool}` items not yet labelled
Same code and settings as `cs682-eval-base-think` (2026-11-27). Its `per_case.jsonl` gives the thinking-on label
(right / wrong) for each item; the new test set is built from these labels (`docs/plan/2026-11-28_bnb_relabel_test_and_train_v4_plan.md`).
Inputs: `langzhelu/cs682-offline-packages`, model `{BASE_MODEL_KAGGLE}`. GPU T4 x2, Internet off.
""")
    return cells[:2] + [writefile("/kaggle/working/label_ids.json", ids)] + cells[2:]


# ------------------------------------------------------------- placebo adapter (noise floor, docs/methodology/01_test_set.md)
# TRAIN with PLACEBO=True, VARIANT="think", default seed and recipe: the same QLoRA update size as a 200-row tool-use run, on
# 200 Dolly-15k chat rows with no tool use. Evaluate it with cs682_eval_{dev_v1,eval_set_v1}_think (attach this output).
def placebo_train(epochs=2, lr=1e-4, tag=""):
    cells = [dict(c) for c in TRAIN]
    cells[0] = md("""
# CS682 placebo adapter: QLoRA Gemma 4 E2B on 200 general-chat rows (no tool use), thinking variant
The noise-floor control of `docs/methodology/01_test_set.md` (rule 4): the same recipe as every tool-use run (LoRA r16, 2 epochs,
lr 1e-4, batch 1 x grad-accum 8, max length 8,192, seed 3407), trained on `langzhelu/cs682-train-placebo-200`
(`sft_think.jsonl`: 200 rows of databricks-dolly-15k, CC BY-SA 3.0, each with a short thought). Whatever it fixes or breaks
on BFCL is churn from a LoRA update, not learned tool use.
Inputs: `langzhelu/cs682-train-placebo-200`, `langzhelu/cs682-offline-packages`, model `langzhelu/gemma-4-e2b-it-unsloth-bnb-4bit`.
GPU T4 x2, Internet off. Output: `/kaggle/working/adapter/` (variation `placebo200-think-qlora-r16-ep2`); not published.
""")
    src = cells[1]["source"]
    assert "PLACEBO = False" in src and "PUBLISH = True" in src and 'VARIANT = "think"' in src
    src = src.replace("PLACEBO = False", "PLACEBO = True").replace("PUBLISH = True", "PUBLISH = False")
    if (epochs, lr, tag) != (2, 1e-4, ""):   # recipe test: the placebo gets the same recipe as the run it controls
        assert "EPOCHS, LR, RANK = 2, 1e-4, 16" in src and 'TAG = ""' in src
        src = src.replace("EPOCHS, LR, RANK = 2, 1e-4, 16", f"EPOCHS, LR, RANK = {epochs:g}, {lr:g}, 16").replace('TAG = ""', f'TAG = "{tag}"', 1)
        cells[0] = md(cells[0]["source"] + f"\n**Recipe test:** {epochs:g} epochs, lr {lr:g} (tag `{tag}`), the same recipe as the twin run it controls.\n")
    cells[1] = code(src)
    return cells


# ------------------------------------------------- two-teacher comparison (docs/report/teacher_search.md, data/train/README.md)
# The same recipe on data/train/sft_twins<N>_<teacher>/ (src/traingen/package_twins.py): the same twins solved by both teachers
# + the same base anchors; only the teacher of the targeted rows differs. MAX_LEN 10,240 (rows up to 9,780 tokens; at 8,192
# the run would drop 12 Gemma rows and 4 DeepSeek rows). Evaluate each adapter with cs682_eval_dev_v1_think.
HINT_ARMS = {"cascade": "a cascade: the base's own pass, else its pass with a DeepSeek hint, else DeepSeek V4.1 Flash itself (E13)"}
HINT_ARMS |= {a: f"the base student itself, solving with a hint written by {w} (hint removed from the row)" for a, w in (("deepseek", "DeepSeek"), ("claude", "Claude Code"))}
TWIN_TEACHERS = {"deepseek_med": "DeepSeek V4.1 Flash, reasoning effort medium", "gemma31b": "Gemma 4 31B, reasoning on"}


def twin_train(teacher, epochs=2, lr=1e-4, tag="", manifest="sft_twins280_manifest.json", owner="langzhelu", data="twins"):
    man = json.loads((ROOT / "data/train" / manifest).read_text())
    s = man["sets"][teacher]; slug, n = s["slug"], s["rows"]
    both = "solved by both teachers" if len(man["teachers"]) > 1 else "solved by this teacher"
    mix = ", ".join(f"{k} {v}" for k, v in s["by_capability_role"].items())
    cells = [dict(c) for c in TRAIN]
    cells[0] = md(f"""
# CS682 {"two-teacher comparison" if len(man["teachers"]) > 1 else "twin set"}: QLoRA Gemma 4 E2B on {n} twin rows, targeted rows by {TWIN_TEACHERS.get(teacher, HINT_ARMS.get(teacher, "the base student itself, its own thinking toward teacher-verified calls"))}
Recipe: LoRA r16, **{epochs:g} epochs, lr {lr:g}**, batch 1 x grad-accum 8, seed 3407, loss on model turns only{f" (recipe test `{tag}`)" if tag else ""},
**max length 10,240**. Data `{owner}/{slug}` (`sft_think.jsonl`): {len(man["targeted_shared"])} targeted twins
{both} (this teacher's passing trajectory, native reasoning unedited) + {len(man["anchors"])} anchors (the base's
own passing traces). Mix: {mix}.
Inputs: `{owner}/{slug}`, `langzhelu/cs682-offline-packages`, model `{BASE_MODEL_KAGGLE}`. GPU T4 x2, Internet off.
Output: `/kaggle/working/adapter/`; evaluate with `cs682_eval_dev_v1_think` (attach this notebook's output).
""")
    cells[1] = code(f"""
# ---- parameters ----
VARIANT = "think"
SEED = 3407
MAX_LEN = 10240
EPOCHS, LR, RANK = {epochs:g}, {lr:g}, 16
PILOT_STEPS = 0         # >0: VRAM check on the longest rows only (no adapter saved)
PUBLISH = False         # Internet is off; the adapter stays in this notebook's output
MODEL_ID = "auto"
MODEL_OWNER = None
MODEL_SLUG = "cs682-gemma4-e2b-distill"
TAG = "{tag}"
DATA_SLUG = "{slug}"
N_ROWS = {n}
TYPES = "ABCD"
VARIATION = f"{data}{{N_ROWS}}-{teacher.replace('_', '')}-{{VARIANT}}-qlora-r{{RANK}}-ep{{EPOCHS:g}}" + (f"-{{TAG}}" if TAG else "")
print("variation:", VARIATION)
""")
    src = cells[4]["source"]
    assert "if PLACEBO:" in src and "n_expected = 200 if PLACEBO else TRAIN_SIZE" in src
    cells[4] = code("""
import glob, subprocess, json, random
found = sorted(glob.glob(f"/kaggle/input/**/{DATA_SLUG}/**/sft_{VARIANT}.jsonl", recursive=True))
assert len(found) == 1, f"needs the dataset {DATA_SLUG} attached (Add Input); found {found}"
rows = [json.loads(l) for l in open(found[0]) if l.strip()]
assert len(rows) == N_ROWS and len({r["id"] for r in rows}) == len(rows), (len(rows), N_ROWS)
random.Random(SEED).shuffle(rows)
print("rows by capability/role:", dict(sorted(__import__("collections").Counter(f"{r['capability']}/{r['role']}" for r in rows).items())),
      "| teacher:", {r["teacher"] for r in rows}, "| max tokens:", max(r["n_tokens"] for r in rows))
DATA_FILE = "/kaggle/working/train_rows.jsonl"
with open(DATA_FILE, "w") as f:
    for r in rows: f.write(json.dumps(r, ensure_ascii=False) + "\\n")
print(subprocess.run(["nvidia-smi", "-L"], capture_output=True, text=True).stdout)
""")
    return cells


# ----------------------------------------------------------- final eval set / quick dev set (ids embedded, no dataset upload)
# EVAL on data/eval/eval_set_v1.json or dev_v1.json (docs/methodology/01_test_set.md), thinking on. Attach the adapter to test
# (none = base). Score the downloaded per_case.jsonl with src/scripts/score_eval_run.py.
def eval_split(split):
    S = json.loads((ROOT / f"data/eval/{split}.json").read_text())
    ids = json.dumps({"name": S["name"], "frozen": S["frozen"], "ids": S["ids"]})
    hours = {"eval_set_v1": "3-4 h", "dev_v1": "about 1 h", "transfer_v1": "about 2 h", "mt_apps_v1": "about 2.5 h", "mt_apps_v1_rest": "3-6 h"}[split]
    cells = [dict(c) for c in EVAL]
    cells[0] = md(f"""
# CS682 eval on `{split}` ({S["n"]} BFCL V4 items, {S["frozen"]}): Gemma 4 E2B bnb-4bit + optional LoRA, thinking **ON**
{S["use"]}
Strata: {", ".join(f"{k} {v}" for k, v in S["per_capability_stratum"].items())}. Design: `docs/methodology/01_test_set.md`.
**How to use:** Copy & Edit → Add Input: your adapter (none = base model) → GPU T4 x2, Internet off → Save & Run All.
Runtime {hours} on 2x T4. Then download `per_case.jsonl` and run
`uv run python -m src.scripts.score_eval_run per_case.jsonl --set {split} [--placebo <placebo per_case.jsonl>]`.
Inputs: `langzhelu/cs682-offline-packages`, model `{BASE_MODEL_KAGGLE}`.
""")
    src = cells[1]["source"]
    assert 'THINKING = False' in src and 'TEST_FILE = "eval_ids_v4_1003_w70.json"' in src
    cells[1] = code(src.replace('THINKING = False', 'THINKING = True').replace(
        'TEST_FILE = "eval_ids_v4_1003_w70.json"', 'TEST_FILE = "/kaggle/working/test_ids.json"'))
    if split == "transfer_v1":   # T0: cap GPU time; the suite needs about 2 h on 2x T4
        assert 'TIME_BUDGET_H = 10.5' in cells[1]["source"]
        cells[1] = code(cells[1]["source"].replace('TIME_BUDGET_H = 10.5', 'TIME_BUDGET_H = 3.0'))
    if split == "mt_apps_v1":    # E9: 82 multi-turn items, about 2.5 h on 2x T4
        assert 'TIME_BUDGET_H = 10.5' in cells[1]["source"]
        cells[1] = code(cells[1]["source"].replace('TIME_BUDGET_H = 10.5', 'TIME_BUDGET_H = 3.5'))
    if split == "mt_apps_v1_rest":   # E9 resume: M4 hit its thinking cap on 17% of calls and reached 46/82 in 3.5 h on one GPU
        assert 'TIME_BUDGET_H = 10.5' in cells[1]["source"]
        cells[1] = code(cells[1]["source"].replace('TIME_BUDGET_H = 10.5', 'TIME_BUDGET_H = 8.0'))
    if split.startswith("mt_apps_v1"):   # E10/E11 (2026-12-08): one category, so split its items over both GPUs; optional sampling
        cells[1] = code(cells[1]["source"].replace('TIME_BUDGET_H = 3.5 ', 'TIME_BUDGET_H = 8.0 ') + "\nCHUNKS = 2            # split one category's items over the GPUs"
                        "\nTEMPERATURE = 0.0     # 0 = greedy (BFCL default); > 0 = sampling (decoding test)")
        g = cells[6]["source"]; assert "PLAN = {c: [x[\"bfcl_id\"] for x in v] for c, v in TEST[\"ids\"].items()}" in g
        cells[6] = code(g.replace("PLAN = {c: [x[\"bfcl_id\"] for x in v] for c, v in TEST[\"ids\"].items()}",
            "PLAN = {c: [x[\"bfcl_id\"] for x in v] for c, v in TEST[\"ids\"].items()}\n"
            "if len(PLAN) == 1 and CHUNKS > 1:   # key 'multi_turn_base__k' = chunk k; the BFCL category is the part before '__'\n"
            "    (c, v), = PLAN.items(); PLAN = {f\"{c}__{k}\": v[k::CHUNKS] for k in range(CHUNKS)}"))
        g = cells[12]["source"]
        for x, y in [('SEC.get(c, 4)', 'SEC.get(c.split("__")[0], 4)'),
                     ('MAX_NEW_TOKENS=str(MAX_NEW_TOKENS), PYTHONPATH=W)', 'MAX_NEW_TOKENS=str(MAX_NEW_TOKENS), PYTHONPATH=W, TEMPERATURE=str(TEMPERATURE))'),
                     ('[PY, f"{W}/bfcl_run.py", step, cat, f"{root}/want.json", str(port)]', '[PY, f"{W}/bfcl_run.py", step, cat.split("__")[0], f"{root}/want.json", str(port)]')]:
            assert g.count(x) == 1, x; g = g.replace(x, y)
        cells[12] = code(g)
        g = cells[14]["source"]
        for x, y in [('sf = next(root.glob(f"score/**/*{cat}_score.json"), None)', 'sf = next(root.glob(f"score/**/*{cat.split(\'__\')[0]}_score.json"), None)'),
                     ('"mode": "BFCL prompt mode, greedy"', '"mode": f"BFCL prompt mode, temperature {TEMPERATURE}"')]:
            assert g.count(x) == 1, x; g = g.replace(x, y)
        cells[14] = code(g)
    return cells[:2] + [writefile("/kaggle/working/test_ids.json", ids)] + cells[2:]


# ----------------------------------------------------- E10/E11 student rollouts on the renamed BFCL apps (2026-12-08)
# The base student (no adapter, thinking on, T 0.7) solves mtapps tasks: unaided passes become anchor rows, hinted passes
# own-voice rows (src/traingen/mtapps.py `student`). Same server as the evals; sampling only because these requests ask for it.
def student_rollouts():
    cells = [md(f"""
# CS682 E10/E11: the base student's own trajectories on the renamed BFCL apps (no adapter, thinking on, T 0.7)
Runs `python -m src.traingen.mtapps student` (code + tasks from the `cs682-mtapps-code` dataset) against one server per T4.
Jobs share a queue: `base` = unaided (a pass is an anchor row), `hint` = the gold calls as a hidden reference in each user turn
(a pass is an own-voice row). Output: `/kaggle/working/student_*.jsonl`, merged into `data/train/mtapps_v1/student.jsonl`.
Inputs: `langzhelu/cs682-mtapps-code`, `langzhelu/cs682-offline-packages`, model `{BASE_MODEL_KAGGLE}`. GPU T4 x2, Internet off.
"""), code("""
# ---- parameters ----
MODEL_ID = "auto"
THINKING = True
MAX_NEW_TOKENS = 2048
MAX_SEQ_LEN = 32768
TIME_BUDGET_H = 5.0
TRIES = 3                # attempts per (task, mode) counting earlier runs packed in repo.tgz; attempt k samples with seed 500+k
# round 1 (2026-12-08): ("base","rest","1/2"), ("hint","teacher105","0/2"|"1/2"), ("base","teacher105","0/2"|"1/2")
# round 2 (2026-12-09): hinted retries on the teacher tasks with no usable student pass yet
JOBS = [("hint", "uncovered", "0/2"), ("hint", "uncovered", "1/2")]
W = "/kaggle/working"; ADAPTER_LOAD = None
""")]
    cells += [dict(c) for c in EVAL[2:5]] + [EVAL[7], EVAL[8], EVAL[9]]
    cells += [md("## 4. Rollouts: each GPU takes the next job from the queue"), code("""
import threading
tgz = sorted(glob.glob("/kaggle/input/**/repo.tgz", recursive=True))
REPO = f"{W}/repo"; os.makedirs(REPO, exist_ok=True)
if tgz: assert sh(f"tar -xzf {tgz[0]} -C {REPO}").returncode == 0
else: sh(f"cp -r {sorted(glob.glob('/kaggle/input/**/src/traingen/..', recursive=True))[0]}/.. {REPO}")
assert os.path.exists(f"{REPO}/src/traingen/mtapps.py"), "attach langzhelu/cs682-mtapps-code"
PY = "/kaggle/tmp/bfcl/bin/python"; deadline = time.time() + TIME_BUDGET_H * 3600
todo, lock = list(JOBS), threading.Lock()
def worker(g):
    while time.time() < deadline - 300:
        with lock:
            if not todo: return
            mode, sset, shard = todo.pop(0)
        out = f"{W}/student_{mode}_{sset}_{shard.replace('/', 'of')}.jsonl"
        env = dict(os.environ, STUDENT_URL=f"http://127.0.0.1:{8000 + g}/v1", PYTHONPATH=REPO)
        t0 = time.time()
        with open(f"{W}/logs/student_{mode}_{sset}_{shard.replace('/', 'of')}.log", "w") as log:
            try: rc = subprocess.run([PY, "-m", "src.traingen.mtapps", "student", "--mode", mode, "--set", sset, "--shard", shard, "--tries", str(TRIES), "--out", out],
                                     cwd=REPO, env=env, stdout=log, stderr=subprocess.STDOUT, timeout=max(60, deadline - time.time())).returncode
            except subprocess.TimeoutExpired: rc = "timeout"
        print(g, mode, sset, shard, rc, round((time.time() - t0) / 60), "min", flush=True)
ts = [threading.Thread(target=worker, args=(g,)) for g in range(N_GPU)]
[t.start() for t in ts]; [t.join() for t in ts]
for p in sorted(glob.glob(f"{W}/student_*.jsonl")):
    rows = [json.loads(l) for l in open(p)]
    print(os.path.basename(p), len(rows), "rows,", sum(r["valid"] for r in rows), "pass")
[s.terminate() for s in servers]
""")]
    return cells


def twinhint_rollouts(part, parts=3, shards_per_part=2, budget_h=8.0, tries=3):
    """E12 (2026-12-09): hinted rollouts on the twin tasks. Kernel `part` of `parts` takes shards part*S .. part*S+S-1 of
    parts*S for BOTH arms; jobs alternate arms, so a timeout leaves the two arms evenly covered."""
    n = parts * shards_per_part
    jobs = [(arm, f"{part * shards_per_part + j}/{n}") for j in range(shards_per_part) for arm in ("deepseek", "claude")]
    cells = student_rollouts()
    cells[0] = md(f"""
# CS682 E12: the base student solves Claude-written twin tasks with a hint (DeepSeek or Claude), part {part + 1} of {parts}
Runs `python -m src.traingen.twinhints student` (code + tasks from the `cs682-twinhints-code` dataset) against one server per T4.
The hint is appended to each user turn while the base generates; a pass, with the hint removed and no thought naming it, is a
training row in the student's own voice. Output: `/kaggle/working/student_*.jsonl`, copied into `data/train/twinhints_v1/`.
Inputs: `langzhelu/cs682-twinhints-code`, `langzhelu/cs682-offline-packages`, model `{BASE_MODEL_KAGGLE}`. GPU T4 x2, Internet off.
""")
    cells[1] = code(f"""
# ---- parameters ----
MODEL_ID = "auto"
THINKING = True
MAX_NEW_TOKENS = 2048
MAX_SEQ_LEN = 32768
TIME_BUDGET_H = {budget_h}
TRIES = {tries}                # attempts per (task, arm), counting earlier runs packed in repo.tgz; attempt k samples with seed 600+k
JOBS = {jobs!r}
W = "/kaggle/working"; ADAPTER_LOAD = None
""")
    src = cells[-1]["source"]
    for a, b in [('assert os.path.exists(f"{REPO}/src/traingen/mtapps.py"), "attach langzhelu/cs682-mtapps-code"',
                  'assert os.path.exists(f"{REPO}/src/traingen/twinhints.py"), "attach langzhelu/cs682-twinhints-code"'),
                 ("mode, sset, shard = todo.pop(0)", "arm, shard = todo.pop(0)"),
                 ('out = f"{W}/student_{mode}_{sset}_{shard.replace(\'/\', \'of\')}.jsonl"', 'out = f"{W}/student_{arm}_{shard.replace(\'/\', \'of\')}.jsonl"'),
                 ('with open(f"{W}/logs/student_{mode}_{sset}_{shard.replace(\'/\', \'of\')}.log", "w") as log:',
                  'with open(f"{W}/logs/student_{arm}_{shard.replace(\'/\', \'of\')}.log", "w") as log:'),
                 ('[PY, "-m", "src.traingen.mtapps", "student", "--mode", mode, "--set", sset, "--shard", shard, "--tries", str(TRIES), "--out", out]',
                  '[PY, "-m", "src.traingen.twinhints", "student", "--arm", arm, "--shard", shard, "--tries", str(TRIES), "--out", out]'),
                 ("print(g, mode, sset, shard, rc,", "print(g, arm, shard, rc,")]:
        assert a in src, a
        src = src.replace(a, b)
    cells[-1] = code(src)
    return cells


def cascade_rollouts(arm, part=0, parts=1, shards_per_part=2, tries=1, budget_h=4.0):
    """E13 (2026-12-10): the same rollout code on data/train/cascade_v1 (E5's memory twins on the renamed memory API).
    arm "none" = one unaided try per task; arm "deepseek" = up to 3 tries with a DeepSeek hint opening the thought."""
    n = parts * shards_per_part
    cells = twinhint_rollouts(part, parts, shards_per_part, budget_h, tries)
    cells[0] = md(f"""
# CS682 E13: the base student on E5's memory twins, renamed memory API, {"no hint" if arm == "none" else "DeepSeek hint"}, part {part + 1} of {parts}
Runs `TWINHINT_SET=cascade_v1 python -m src.traingen.twinhints student --arm {arm}` (code + tasks from the `cs682-cascade-code`
dataset) against one student server per T4. Output: `/kaggle/working/student_*.jsonl`, copied into `data/train/cascade_v1/`.
Inputs: `<owner>/cs682-cascade-code`, `langzhelu/cs682-offline-packages`, model `{BASE_MODEL_KAGGLE}`. GPU T4 x2, Internet off.
""")
    src = cells[1]["source"]
    jobs = [(arm, f"{part * shards_per_part + j}/{n}") for j in range(shards_per_part)]
    a = [l for l in src.split("\n") if l.startswith("JOBS = ")][0]
    cells[1] = code(src.replace(a, f"JOBS = {jobs!r}\nimport os; os.environ['TWINHINT_SET'] = 'cascade_v1'"))
    return cells


if __name__ == "__main__":
    for k in range(3): save(f"cs682_twinhint_rollouts_p{k}.ipynb", twinhint_rollouts(k))
    save("cs682_cascade_rollouts_none.ipynb", cascade_rollouts("none"))
    for k in range(3): save(f"cs682_cascade_rollouts_hint_p{k}.ipynb", cascade_rollouts("deepseek", k, 3, 2, 3))
    save("cs682_mtapps_student_rollouts.ipynb", student_rollouts())
    save("cs682_train_placebo_think.ipynb", placebo_train())
    save("cs682_train_placebo_think_ep3lr2e4.ipynb", placebo_train(3, 2e-4, "lr2e-4"))
    if list((ROOT / "data/train").glob("sft_twins*_manifest.json")):
        for t in TWIN_TEACHERS: save(f"cs682_train_twins_{t}_think.ipynb", twin_train(t))
        # recipe test (2026-11-30): the winning teacher and the placebo at 3 epochs, lr 2e-4
        save("cs682_train_twins_deepseek_med_think_ep3lr2e4.ipynb", twin_train("deepseek_med", 3, 2e-4, "lr2e-4"))
    if (ROOT / "data/train/sft_twins512_deepseek_med_manifest.json").exists():   # final set (2026-12-01): all 558 twins, DeepSeek only
        save("cs682_train_twins512_deepseek_med_think.ipynb",
             twin_train("deepseek_med", manifest="sft_twins512_deepseek_med_manifest.json", owner="shashankbhatt"))
    # renamed-memory-API ablation (2026-12-01): the 280 set with memory rows re-solved on src/traingen/memory_renamed.py
    if (ROOT / "data/train/sft_twins277_deepseek_med_memrenamed_manifest.json").exists():
        save("cs682_train_twins277_memrenamed_think.ipynb",
             twin_train("deepseek_med", manifest="sft_twins277_deepseek_med_memrenamed_manifest.json", owner="shashankbhatt"))
    # anchor ablation (2026-12-01): the 280-row DeepSeek set without its 101 anchors (src/traingen/subset_twins.py)
    if (ROOT / "data/train/sft_twins179_deepseek_med_noanchor_manifest.json").exists():
        save("cs682_train_twins179_deepseek_med_noanchor_think.ipynb",
             twin_train("deepseek_med", manifest="sft_twins179_deepseek_med_noanchor_manifest.json", owner="shashankbhatt"))
    # E9 multi-turn app split (2026-12-02): multi-turn-only adapter on renamed BFCL apps (src/traingen/mtapps.py)
    for m in sorted((ROOT / "data/train").glob("sft_mtapps*_deepseek_med_manifest.json")):
        save("cs682_train_mtapps_think.ipynb", twin_train("deepseek_med", manifest=m.name, owner="zavcodes", data="mtapps"))
    # E10/E11 (2026-12-08): E9 + same-app anchors; the same tasks in the student's own voice + anchors (mtapps.py package-student)
    for m in sorted((ROOT / "data/train").glob("sft_mtapps*_anchors_manifest.json")):
        save("cs682_train_mtapps_anchors_think.ipynb", twin_train("deepseek_med", manifest=m.name, owner="langzhelu", data="mtappsanc"))
    for m in sorted((ROOT / "data/train").glob("sft_mtapps*_ownvoice_manifest.json")):
        save("cs682_train_mtapps_ownvoice_think.ipynb", twin_train("own_voice", manifest=m.name, owner="langzhelu", data="mtappsown"))
    # E12 (2026-12-09): the base's own trajectories on the twins, hint by DeepSeek or by Claude (src/traingen/twinhints.py)
    for arm, owner in (("deepseek", "langzhelu"), ("claude", "shashankbhatt")):
        for m in sorted((ROOT / "data/train").glob(f"sft_twinhint*_{arm}_manifest.json")):
            save(f"cs682_train_twinhint_{arm}_think.ipynb", twin_train(arm, manifest=m.name, owner=owner, data="twinhint"))
    # E13 (2026-12-10): one row per E5 task: own pass, else hinted own pass, else DeepSeek (src/traingen/cascade.py)
    for m in sorted((ROOT / "data/train").glob("sft_cascade*_deepseek_manifest.json")):
        save("cs682_train_cascade_think.ipynb", twin_train("cascade", manifest=m.name, owner="zavcodes", data="cascade"))
    # transfer_v1: T0 suite (src/scripts/make_transfer_suite.py); mt_apps_v1: E9 suite (src/traingen/mtapps.py suite)
    for split in ("eval_set_v1", "dev_v1", "transfer_v1", "mt_apps_v1", "mt_apps_v1_rest"):
        if (ROOT / f"data/eval/{split}.json").exists(): save(f"cs682_eval_{split}_think.ipynb", eval_split(split))
    for pool in ("candidates", "seeds"):
        if (ROOT / f"data/eval_sets/label_think_{pool}.json").exists(): save(f"cs682_label_think_{pool}.ipynb", label_think(pool))
    save("cs682_eval_base_nothink.ipynb", base_eval(False))
    save("cs682_eval_base_think.ipynb", base_eval(True))
    save("cs682_eval_bfcl_w70.ipynb", EVAL)
    save("cs682_train_qlora.ipynb", TRAIN)
    save("cs682_publish_adapter.ipynb", PUBLISH_NB)
