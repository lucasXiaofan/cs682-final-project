# Local data generation and evaluation

Start with the [training workflow](../docs/workflow.md#generate-training-data). The main training and evaluation notebooks live in [Kaggle](../kaggle/).

| Stage | Source |
|---|---|
| Select eligible BFCL failures, validate twins and run the student and teachers | [traingen/twins.py](traingen/twins.py), [task modules](traingen/twins_v1/), [overlap checks](traingen/leakcheck.py) |
| Connect to the local Gemma server and OpenRouter | [llm/mac_server.py](llm/mac_server.py), [traingen/common.py](traingen/common.py) |
| Render conversations and package SFT rows | [traingen/render.py](traingen/render.py), [traingen/package_twins.py](traingen/package_twins.py) |
| Check published splits and score Kaggle outputs | [scripts/check_splits.py](scripts/check_splits.py), [scripts/score_eval_run.py](scripts/score_eval_run.py), [scripts/score_transfer.py](scripts/score_transfer.py) |
| Run benchmarks and build analysis pages | [bench](bench/), [report](report/) |
| Upload and download Kaggle runs | [kaggle_tools](kaggle_tools/) |

## Earlier baseline and pilot tools

These recipes include older test sets and local model backends. Use the frozen splits linked in [data](../data/) for E5 and E6.

Setup: `uv sync` (dependencies live in `pyproject.toml` + `uv.lock`; Python 3.11 because bfcl-eval pins numpy 1.26). Run everything with `uv run ...`. LM Studio: `lms server start`, load the model.

### Local recipes
```bash
# list / add models: edit src/configs/models.json, then
uv run python -m src.cli models

# single-turn (own runner), any model from the registry, optional fixed id subset
uv run python -m src.cli single --model lmstudio-gemma-4-e2b --ids-file data/eval_sets/eval_ids_single_turn_500.json --workers 2
# -> data/results/<timestamp>_<model>_single_turn/{summary.json,cases.jsonl,report.md}

# official V4 multi-turn + memory; first try = 20 + 20, thinking off (see `-h` for all options and examples)
src/scripts/run_v4_local.sh
src/scripts/run_v4_local.sh -m lmstudio-gemma-4-e2b -n 20 -k 20      # thinking on

# freeze the test set: label candidates on the Mac-hosted 4-bit model (Unsloth Studio, key UNSLOTH_TOKEN in .env)
uv run python -m src.scripts.build_test_set probe     # ~3 items per category -> projection.json
uv run python -m src.scripts.build_test_set run       # all candidates + fixed ids; progress/ETA in data/results/testset_labels_e2b_q4/status.json
uv run python -m src.scripts.build_test_set select    # OLD rule -> data/eval_sets/eval_ids_v4_<N>.json (refuses to overwrite)
python3 -m src.scripts.build_test_set select-ratio    # CURRENT: 702 wrong + 301 right -> eval_ids_v4_1003_w70.json (refuses to overwrite)
python3 -m src.report.acceptance_page                 # recompute from raw files, check the set -> docs/pages/base_model_acceptance.html

# compare a fine-tuned model: add it to src/configs/models.json (e.g. lmstudio-finetuned), rerun the same commands
```
Adding a backend = one entry in `src/configs/models.json` (OpenAI-compatible) or a new `LLM` subclass + a branch in `registry.get_llm`. Adding a benchmark = a module that takes an `LLM` and returns `list[CaseResult]`; reports and selection work unchanged.

### Kaggle GPU recipe
Shell version for teammates (no venv needed): see `kaggle/README.md`. Python version:
```bash
uv run python -m src.kaggle_tools upload-data data/bfcl_v3_single_turn
uv run python -m src.kaggle_tools push docs/tutorial/kaggle_gemma4_e2b_bfcl_baseline.ipynb gemma4-e2b-bfcl-baseline \
    --dataset langzhelu/bfcl-v3-python-cs682 --model google/gemma-4/transformers/gemma-4-e2b-it/1
uv run python -m src.kaggle_tools wait langzhelu/gemma4-e2b-bfcl-baseline
uv run python -m src.kaggle_tools output langzhelu/gemma4-e2b-bfcl-baseline data/results/<run>/raw
uv run python -m src.kaggle_tools.import_results data/results/<run>/raw/bfcl_results.json data/results/<run>   # -> summary.json/cases.jsonl/report.md
```
Credentials come from `KAGGLE_API_TOKEN` (environment or `.env`).
