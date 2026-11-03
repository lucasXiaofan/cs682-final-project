# kaggle/: run notebooks on Kaggle GPUs from your laptop

```
kaggle/
  README.md                                  # this file
  run.sh                                     # upload data / push a notebook / wait / download results
  notebooks/
    gemma4_e2b_bfcl_v4_baseline.ipynb        # baseline: QLoRA base model on BFCL V4 multi_turn_base + memory_kv
```
`tutorial/` keeps the teaching notebooks (incl. the first V3 single-turn Kaggle run); notebooks that produce
experiment results live here. Data published to Kaggle is built in `data/kaggle_dataset/`.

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
- Internet is **off** unless you pass `--internet` (needs a phone-verified account). Our notebooks need it for
  `pip install unsloth bfcl-eval` and the Hugging Face model download.
- Inside the notebook, inputs appear under `/kaggle/input/...` (find files with `glob`), outputs go to `/kaggle/working/`.

## Command reference (what the script wraps)
| step | raw CLI |
|---|---|
| upload data | `kaggle datasets create -p DIR [--public]` / `kaggle datasets version -p DIR -m msg` |
| **submit notebook + run** | `kaggle kernels push -p FOLDER --accelerator NvidiaTeslaT4` (FOLDER = notebook + `kernel-metadata.json`) |
| check progress | `kaggle kernels status <user>/<slug>` (read-only) |
| logs / results | `kaggle kernels logs ...` / `kaggle kernels output ... -p DIR` |

Each `run` with the same slug creates a new version of the same kernel.
