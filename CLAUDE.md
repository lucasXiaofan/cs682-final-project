# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project

CS682 final project: distil verified tool-use trajectories from cheap frontier teachers (DeepSeek V4.1 Flash first, Kimi K3.1 Pro as a one-shot fallback, both via OpenRouter) into the student **Gemma 4 E2B** (`unsloth/gemma-4-E2B-it-unsloth-bnb-4bit`, thinking on) with QLoRA, evaluated on **BFCL V4** (`bfcl-eval==2026.3.23`). The work is research, so the design rationale lives in `docs/methodology/` (01 = eval set, 02 = training data). Read those before changing how data is built or scored. Each methodology choice there names its source and the run it came from.

## hand off
Agents write one with ticket-relay handoff <project> --state … --next … --blocked … [--ticket t], and read it with ticket-relay handoff <project>.
when a important feature is done, ask if user need hand off, and do the hand off with ticket-relay if it is available, if not write hand off doc in docs folder with today's date, be concise and mention the important relevant files directory, and current machine name.

## Setup and commands

- Python 3.11 only: `bfcl-eval` pins numpy 1.26. Install with `uv sync` and run everything with `uv run ...`. Code runs as modules from the repo root (`python -m src....`). There is no package install (`[tool.uv] package = false`).
- `.venv-bnb/` is a separate venv with torch, transformers 5.23.0 and bitsandbytes 0.50.2. It runs `src/llm/mac_server.py`, the local MPS copy of the Kaggle student server.
- Secrets are in `.env`: `KAGGLE_API_TOKEN`, `OPENROUTER_API_KEY` and `UNSLOTH_TOKEN`. In zsh, `source .env` breaks on one line, so export only the variables you need.
- The repo has no unit-test suite. Correctness checks are the offline gates: `src/traingen/validate_tasks.py` (schema, gold self-check, env gold paths, leak check) and `src/traingen/leakcheck.py`, plus the BFCL checkers run on every trajectory.

```bash
# current training-data pipeline (twins); TWINS_SET=v1 is the default
uv run python -m src.traingen.twins export          # src/traingen/twins_v1/*.py -> data/train/twins_v1/tasks.json
uv run python -m src.traingen.twins run --workers 2 [--ids a,b]   # base samples, then teacher; resumable (append-only jsonl)
uv run python -m src.traingen.twins table           # data/train/twins.{csv,json} from every data/train/twins_v*

# local student server the twin run samples from (STUDENT_URL defaults to http://127.0.0.1:8202/v1)
.venv-bnb/bin/python src/llm/mac_server.py 8202 none <MAX_SEQ> 1      # args: PORT ADAPTER(none) MAX_SEQ THINK(0|1)
# teacher behind the same BFCL loop
uv run python -m src.llm.teacher_proxy <port> <openrouter model> [temperature]

# score a Kaggle eval run (never report raw accuracy on these sets)
uv run python -m src.scripts.score_eval_run results/kaggle/<run>/per_case.jsonl --set eval_set_v1 --placebo <placebo per_case.jsonl>

# older generic runners
uv run python -m src.cli {models,single,finalize,report,select}
src/scripts/run_v4_local.sh -h                      # official multi-turn + memory on a registry model

# Kaggle notebooks: edit kaggle/src/* or src/train/sft_qlora.py, regenerate, then push
python kaggle/notebooks/build.py
kaggle/run.sh run <notebook.ipynb> <slug> --dataset ... --model ... [--public] [--no-wait]

# proposal (LaTeX)
cd proposal && tectonic main.tex
```

## Architecture

- **`src/llm/`** covers how to talk to a model. `LLM.chat(messages, tools) -> LLMResponse`. `registry.get_llm(name)` reads `configs/models.json`. To add an OpenAI-compatible backend, add an entry there; never hard-code a provider in a benchmark.
- **`src/bench/`** covers what to ask and how to grade. It takes an `LLM` and returns `list[CaseResult]` (`types.py`). Single-turn uses its own AST-scoring runner. Multi-turn and memory use the official `bfcl-eval` (`bfcl_official.py`). `src/experiment.py` writes one folder per experiment under `results/` (`summary.json`, `cases.jsonl`, `report.md`). `results/` is gitignored.
- **Same prompt everywhere.** The student is labelled and evaluated in BFCL *prompt mode* through `kaggle/src/server.py` (Kaggle T4) and its local copy `src/llm/mac_server.py`. The local copy dequantizes NF4 to fp16 so that it matches the T4. Both servers render with `configs/gemma4_chat_template.jinja`. The teacher sees the identical prompt: `teacher_proxy.py` and `traingen/bfcl_bridge.py` reuse the student server's `to_gemma` message conversion, and they resample replies that use native tool syntax. Changing prompt rendering in one place breaks comparability, so keep the copies in sync.
- **`src/traingen/`** is the training-data factory. Its versions are kept side by side because old reports still import them:
  - `tasks_v2`, `tasks_v3` and `tasks_v4` hold earlier hand-written task sets.
  - `twins_v0` and `twins_v1` hold the current approach.
  - A twin is a new task (types A call, B abstain, C multi-turn on the custom envs in `envs/`, D memory persona) written for one base-wrong parent.
  - Generation and checking live in `gen_single`, `gen_multiturn`, `gen_memory` and `memory_env`.
  - `render.py` emits Gemma 4 SFT rows. A `think` row holds the thought plus the calls. A `call` row holds the same calls with the thought removed, never a second generation.
  - `common.py` holds the model ids, costs, `chat()` (OpenRouter, or the student when `model == STUDENT_MODEL`) and the output root `data/train/`.
- **Twin roles** are assigned in `twins.py`. Its docstring is authoritative where it differs from `docs/methodology/02`:
  - The base is sampled at most 2× at T 0.7 (2026-11-30): sample 1 fails → **targeted** (stop); pass then fail → targeted; pass, pass → **anchor** (the base's own trace becomes the row). Nothing is dropped.
  - Targeted twins go to `twins teach`: DeepSeek (medium effort) and Gemma 4 31B, up to 3 tries each. Kimi is held back.
  - New twins: Sonnet writers follow `docs/methodology/twin_writer_brief.md` (own module files, `twins check --module`), and `twins pipeline` exports, base-checks, teaches and rebuilds the table in rounds.
  - `src/llm/mac_server.py` serves one request at a time; batching was tried and dropped (memory 14 → 28 GB, empty replies).
- **`src/train/sft_qlora.py`** is standalone Unsloth QLoRA. The recipe is fixed so that runs differ only in data: r16, lr 1e-4, 2 epochs, grad-accum 8, max length 8192, seed 3407. `kaggle/notebooks/build.py` embeds this file and `kaggle/src/*` into the public notebooks, so edit the sources and never the `.ipynb` files.
- **`src/report/`** holds generators for the HTML pages in `docs/`. Each page names its rebuild command. `src/kaggle_tools/` and `kaggle/run.sh` handle push, wait and download for Kaggle kernels.

## Data rules (enforced in code; don't break them)

- `data/eval/eval_set_v1` (613 items) and `dev_v1` (181 items) were frozen on 2026-11-29. `build_final_eval` and `build_test_set select*` refuse to overwrite them. Don't inspect individual eval_set_v1 items, and don't quote their ids in `docs/` or `src/`: a quoted id marks the item as "inspected" and excludes its family from the eval set.
- Training tasks may be written **only** from pool items that `data/eval/assignment_v1.json` assigns to `train_source`. `twins.py` rejects any other parent. Every twin must pass the leak check against all of BFCL V4.
- Report the per-capability fix rate `f`, break rate `b`, natural-weighted change `d` and the gaps to the placebo adapter, never raw accuracy.
- Kimi costs about 100× more than DeepSeek. Keep it at one call per step, with no retries or resamples (`common.chat`, `bfcl_bridge`, `teacher_proxy`).
- Never compress or edit teacher thoughts. Thought length is checked against the base's own thought length.
- Run outputs (`attempts.jsonl`, `accepted.jsonl`, `costs.jsonl`) are append-only and make runs resumable.
- Superseded data goes to `data/archive/`, and code that still reads it looks there. `data/README.md` describes the current files. The twin table `data/train/twins.{csv,json}` has replaced `train_set_v0`.

### Check the experiment spec before running

For a new or changed training-data experiment, record the research question, task and gold-answer author, source of training traces, exact train and eval APIs, and applicable data checks in the run plan. Include one synthetic example that shows the train and eval tool names and arguments.

If an existing rule or check would change the requested design, show the rule and its scope, the exact change it would force, and the effect on what the run can answer. Ask the user to resolve that design choice before bulk generation or training. For example, reusing an original BFCL schema for fresh tasks and reusing a held-out task are distinct choices. The twins checker can reject the former when supplied with function schemas. Renaming the API adds transfer across tool names to an app-learning experiment. See Ticket Relay #167.

## Kaggle

- GPU notebooks run with internet off. The offline-packages dataset and the base model are attached as inputs. Use T4 GPUs, because the CUDA 13 image dropped the P100.
- The Kaggle CLI is in the venv (`.venv/bin/kaggle`). Notebooks created in the web UI are invisible to the API token, so push runs from the CLI with `kaggle/run.sh run ... --no-wait`.
- Adapter variation names follow the pattern `<data>-<variant>-<method>-r<rank>-ep<epochs>[-<types>][-<tag>]`. `kaggle/README.md` describes it in full.
