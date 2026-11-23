# kaggle/: run notebooks on Kaggle GPUs from your laptop

```
kaggle/
  README.md                                  # this file
  run.sh                                     # upload data / push a notebook / wait / download results
  src/                                       # code embedded into the public notebooks (server, BFCL runner, model upload)
  offline/build_wheels.py                    # rebuilds the offline-packages dataset (Kaggle CPU kernel, internet on)
  notebooks/
    build.py                                 # regenerates the public notebooks below from kaggle/src + src/train
    cs682_eval_bfcl_w70.ipynb                # PUBLIC: evaluate base or any LoRA adapter on the frozen 1,003-item test set
    cs682_train_qlora.ipynb                  # PUBLIC: QLoRA-train on a training set (internet off)
    cs682_publish_adapter.ipynb              # PUBLIC: CPU, internet on: publish a training run's adapter as a Kaggle Model
    gemma4_e2b_bfcl_v4_baseline.ipynb        # older baseline: QLoRA base model on BFCL V4 multi_turn_base + memory_kv
```
`tutorial/` keeps the teaching notebooks (incl. the first V3 single-turn Kaggle run); notebooks that produce
experiment results live here. Data published to Kaggle is built in `data/kaggle_dataset/`.

## Team workflow (public, Kaggle UI only, no repo needed)
Everything lives in the Kaggle collection **cs682-final-project-bfcl-distillation**.

| what | Kaggle ref |
|---|---|
| test set (1,003 ids, 70% base-wrong / 30% base-right) | dataset `langzhelu/cs682-bfcl-v4-test-w70-1003` |
| training set, 200 trajectories (`sft_call.jsonl`, `sft_think.jsonl`) | dataset `langzhelu/cs682-train-pilot-200-v2` |
| training set, 800 new trajectories (no overlap; attach both for 1,000) | dataset `langzhelu/cs682-train-800-v3` |
| training set, all 1,000 (the 200 + the 800) | dataset `langzhelu/cs682-train-1000` |
| offline packages (Unsloth + bfcl-eval wheels, Python 3.11) | dataset `langzhelu/cs682-offline-packages` |
| base model (copy of `unsloth/gemma-4-E2B-it-unsloth-bnb-4bit`) | model `langzhelu/gemma-4-e2b-it-unsloth-bnb-4bit` |
| training code | notebook `langzhelu/cs682-train-qlora` |
| publish code | notebook `langzhelu/cs682-publish-adapter` |
| evaluation code | notebook `langzhelu/cs682-eval-bfcl-w70` |
| trained adapters | model `<owner>/cs682-gemma4-e2b-distill`, one variation per run |

**Internet stays off** for the GPU notebooks: packages and the base model are Kaggle inputs (already attached in the
public notebooks, so *Copy & Edit* keeps them). GPU sessions with internet on can sit in Kaggle's queue for hours.

1. **Train:** open `cs682-train-qlora` → *Copy & Edit* → GPU T4 x2 (Internet off) → set `DATA` / `VARIANT` (`call` / `think`)
   → Save & Run All. All training sets are attached; `DATA` picks one: `pilot200v2` (200), `train1000` (1,000), `train800v3` (800).
2. **Publish:** open `cs682-publish-adapter` → *Copy & Edit* → Add Input: your training run's output → Accelerator None,
   Internet on → Add-ons → Secrets: `KAGGLE_API_TOKEN` → Save & Run All. Creates `<you>/cs682-gemma4-e2b-distill/transformers/<VARIATION>`.
3. **Evaluate:** open `cs682-eval-bfcl-w70` → *Copy & Edit* → Add Input: your model variation (or the training run's output)
   → `THINKING = True` for a `think` adapter, `False` for `call` → GPU T4 x2 → Save & Run All. `summary.json` has the accuracy.
   No adapter attached = base model (about 30% by construction).

**Model naming** (variation slug): `<data>-<variant>-<method>-r<rank>-ep<epochs>[-<types>][-<tag>]`
- data: `pilot200v2` (200 rows), `train800v3` (800 rows), `train1000` (both attached; the notebook combines them)
- variant: `call` (thinking off) / `think` (thought channel); method: `qlora`
- types: only when not all of ABCD, e.g. `-abd`; tag: anything else you changed, e.g. `-lr2e-4`, `-seed2`
- example: `pilot200v2-think-qlora-r16-ep2`. The notebook builds the name from its parameters.

Maintainers: edit `kaggle/src/*` or `src/train/sft_qlora.py`, run `python kaggle/notebooks/build.py`, then push the notebooks:
`kaggle/run.sh run kaggle/notebooks/cs682_eval_bfcl_w70.ipynb cs682-eval-bfcl-w70 --dataset langzhelu/cs682-bfcl-v4-test-w70-1003 --dataset langzhelu/cs682-offline-packages --model langzhelu/gemma-4-e2b-it-unsloth-bnb-4bit/transformers/default/1 --public --no-wait`
(train: same with `cs682_train_qlora.ipynb` / `cs682-train-qlora` and the two training datasets instead of the test set;
publish: `cs682_publish_adapter.ipynb` / `cs682-publish-adapter --gpu none --internet --public`).

## One-time setup
1. `pip install kaggle` (CLI >= 2.x).
2. Kaggle -> Settings -> API -> **Create New Token**. Put it in `.env` at the repo root (git-ignored):
   ```
   KAGGLE_API_TOKEN=KGAT_xxxxxxxx
   ```
3. Verify: `set -a; source .env; set +a; kaggle config view` shows your username.
4. Kaggle -> Settings: **phone-verify** your account, otherwise GPUs and internet are unavailable.
   GPU quota is weekly (~30 h); the CLI cannot show it, check Settings -> Account.

## Run a notebook
```bash
kaggle/run.sh run kaggle/notebooks/gemma4_e2b_bfcl_v4_baseline.ipynb gemma4-e2b-bfcl-v4-baseline \
  --dataset langzhelu/cs682-bfcl-v3-v4 --internet
```
What happens: the script copies your notebook to a temp folder, generates `kernel-metadata.json`
(owner = *your* username, GPU T4 x2, private), runs `kaggle kernels push` (**this is the step that
uploads the notebook and starts it**), polls status every 60 s, then downloads everything the notebook wrote
to `/kaggle/working/` plus the log into `results/kaggle/<slug>/`.

Options: `--dataset u/name` and `--model owner/model/framework/variation/version` (repeatable), `--internet`,
`--gpu none` (CPU), `--out DIR`, `--no-wait` (return right after push).
Later: `kaggle/run.sh status <you>/<slug>` and `kaggle/run.sh output <you>/<slug> DIR`.
On error: `kaggle kernels logs <you>/<slug>` (or open the URL the script prints).

## Data / models
- Our data: **public** dataset [`langzhelu/cs682-bfcl-v3-v4`](https://www.kaggle.com/datasets/langzhelu/cs682-bfcl-v3-v4),
  one file `cs682_bfcl_v3_v4.json` = `data/kaggle_dataset/cs682_bfcl_v3_v4.json` (everyone can attach it).
- Update it: `python data/kaggle_dataset/build.py`, then `kaggle/run.sh upload-data data/kaggle_dataset`
  (only the dataset owner; it adds a new version). A new dataset: `kaggle/run.sh upload-data DIR --public`.
- Internet is **off** unless you pass `--internet` (needs a phone-verified account). The cs682 notebooks do not need it
  when `langzhelu/cs682-offline-packages` and the base model are attached (without them they fall back to PyPI / Hugging Face).
- Kaggle's GPU image (Nov 2026) is Python 3.13 + torch 2.11 **cu130**: CUDA 13 dropped the P100, use T4.
- Inside the notebook, inputs appear under `/kaggle/input/...` (find files with `glob`), outputs go to `/kaggle/working/`.

## Command reference (what the script wraps)
| step | raw CLI |
|---|---|
| upload data | `kaggle datasets create -p DIR [--public]` / `kaggle datasets version -p DIR -m msg` |
| **submit notebook + run** | `kaggle kernels push -p FOLDER --accelerator NvidiaTeslaT4` (FOLDER = notebook + `kernel-metadata.json`) |
| check progress | `kaggle kernels status <user>/<slug>` (read-only) |
| logs / results | `kaggle kernels logs ...` / `kaggle kernels output ... -p DIR` |

Each `run` with the same slug creates a new version of the same kernel.
