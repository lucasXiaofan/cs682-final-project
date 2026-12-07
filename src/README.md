# src/: modular BFCL evaluation (LLM backends / benchmark / reports are independent)

```
README.md                      # project map (this section is mirrored in the root README)
configs/models.json            # THE place to add a model (LM Studio, fine-tune, OpenRouter, vLLM, HF local)
data/                          # all datasets, ground truth, eval id sets  -> data/README.md explains every file
src/
  llm/                         # "how to talk to a model"; benchmarks never import a provider
    base.py                    #   LLM.chat(messages, tools) -> LLMResponse
    openai_compat.py           #   any OpenAI-compatible endpoint (LM Studio, OpenRouter, vLLM, ...), optional top-k logprobs
    hf_local.py                #   in-process transformers model (Kaggle / merged LoRA); text only
    registry.py                #   name -> LLM, reads configs/models.json
  bench/                       # "what to ask and how to grade"; takes an LLM, returns CaseResult
    single_turn.py             #   simple_python / multiple / parallel / parallel_multiple / irrelevance: load, prompt, AST-score, run
    bfcl_official.py           #   official bfcl-eval (multi_turn_base, memory_kv|vector|rec_sum) using models from the registry
    selection.py               #   pick wrong+correct stratified subsets from a baseline run
    types.py                   #   CaseResult: the single record format all benchmarks emit
  kaggle_tools/                # Kaggle helpers: upload data, push a notebook to a GPU, wait, download output, import results
    helpers.py  __main__.py  import_results.py
  experiment.py                # one experiment = one folder: summary.json + cases.jsonl + report.md
  report/human_readable.py     # CaseResult[] -> report.md (summary, failures first with reasons)
  cli.py                       # python -m src.cli {models,single,finalize,report,select}
  scripts/run_v4_local.sh      # multi-turn + memory on a model from the registry, timed; run with -h
  scripts/build_test_set.py    # label test candidates (+ seed pool) with the base model, ETA + memory watchdog; select/freeze; examples
  report/testset_page.py       # walkthrough HTML (labels, one example per category, next step for training data)
  bench/acceptance.py          # audit a labelling run from raw BFCL files; 70/30 selection + checks (stdlib only)
  report/acceptance_page.py    # docs/pages/base_model_acceptance.html|json: the one acceptance entry
  report/failure_taxonomy.py   # 761 wrong cases -> failure types + strategy map -> failure_taxonomy.json + docs/pages/failure_taxonomy_and_strategies.html
  traingen/                    # training-data factory: python -m src.traingen {plan,build,render,report} (v1, teacher-written tasks)
  traingen/tasks_v2/           # v2: the 200 hand-written pilot tasks (A/B schemas+gold, C env tasks, D personas)
  traingen/validate_tasks.py   # v2 offline gate: schema, gold self-check, env gold paths, memory findability, leak check
  traingen/run_v2.py           # v2 run: DeepSeek trajectories, Kimi K3.1 Pro on failures, BFCL grading; render
    bfcl_bridge.py             #   teacher (OpenRouter DeepSeek) inside BFCL's prompt-mode handler; BFCL checkers + stricter rules
    gen_single.py              #   type A/B twin tasks (shape from the category, new domain, seed-pool param card)
    gen_multiturn.py envs/     #   type C on 4 NEW envs (Notebook/Agenda/PantryShop/HomeHub), gold path validated by execution
    gen_memory.py memory_env.py#   type D: new personas, W/R/U episodes on BFCL's MemoryAPI_kv (inline snapshots)
    leakcheck.py report.py     #   overlap vs ALL BFCL V4 (name/params/8-gram/TF-IDF/answer) + relevance + Gemma token stats
    render.py                  #   Gemma 4 rows: call (thinking off) + think (thought per step), official template in configs/
  train/sft_qlora.py           # Unsloth QLoRA SFT, standalone (Kaggle T4 or RunPod); kaggle/notebooks/gemma4_e2b_sft_pilot.ipynb
  report/pilot_page.py         # docs/pages/2026-11-22_pilot_training_set.html from data/train/pilot_<n>/report.json (v1)
  report/pilot_v2_page.py      # docs/pages/2026-11-22_pilot_v2_training_set.html from data/train/pilot_200_v2/ + tasks_v2
tutorial/                      # teaching notebooks (+ build_nb.py that regenerates the tutorial one)
kaggle/                        # Kaggle GPU runs: run.sh (push/wait/download), notebooks/ (experiment notebooks), README.md
results/                       # gitignored; ONE FOLDER PER EXPERIMENT: <timestamp>_<model>_<tag>/
  summary.json  cases.jsonl  report.md  raw/(official BFCL files, logs, timing.csv)
docs/                          # gitignored paper-writing notes
video/                         # explainer-video brief and artifacts
proposal/  CS682_2026_project_report_template/   # LaTeX
```
Setup: `uv sync` (dependencies live in `pyproject.toml` + `uv.lock`; Python 3.11 because bfcl-eval pins numpy 1.26). Run everything with `uv run ...`. LM Studio: `lms server start`, load the model.

## Recipes
```bash
# list / add models: edit configs/models.json, then
uv run python -m src.cli models

# single-turn (own runner), any model from the registry, optional fixed id subset
uv run python -m src.cli single --model lmstudio-gemma-4-e2b --ids-file data/eval_sets/eval_ids_single_turn_500.json --workers 2
# -> results/<timestamp>_<model>_single_turn/{summary.json,cases.jsonl,report.md}

# official V4 multi-turn + memory; first try = 20 + 20, thinking off (see `-h` for all options and examples)
src/scripts/run_v4_local.sh
src/scripts/run_v4_local.sh -m lmstudio-gemma-4-e2b -n 20 -k 20      # thinking on

# freeze the test set: label candidates on the Mac-hosted 4-bit model (Unsloth Studio, key UNSLOTH_TOKEN in .env)
uv run python -m src.scripts.build_test_set probe     # ~3 items per category -> projection.json
uv run python -m src.scripts.build_test_set run       # all candidates + fixed ids; progress/ETA in results/testset_labels_e2b_q4/status.json
uv run python -m src.scripts.build_test_set select    # OLD rule -> data/eval_sets/eval_ids_v4_<N>.json (refuses to overwrite)
python3 -m src.scripts.build_test_set select-ratio    # CURRENT: 702 wrong + 301 right -> eval_ids_v4_1003_w70.json (refuses to overwrite)
python3 -m src.report.acceptance_page                 # recompute from raw files, check the set -> docs/pages/base_model_acceptance.html

# compare a fine-tuned model: add it to configs/models.json (e.g. lmstudio-finetuned), rerun the same commands
```
Adding a backend = one entry in `configs/models.json` (OpenAI-compatible) or a new `LLM` subclass + a branch in `registry.get_llm`. Adding a benchmark = a module that takes an `LLM` and returns `list[CaseResult]`; reports and selection work unchanged.

## Kaggle (GPU) recipe
Shell version for teammates (no venv needed): see `kaggle/README.md`. Python version:
```bash
uv run python -m src.kaggle_tools upload-data data/bfcl_v3_single_turn
uv run python -m src.kaggle_tools push tutorial/kaggle_gemma4_e2b_bfcl_baseline.ipynb gemma4-e2b-bfcl-baseline \
    --dataset langzhelu/bfcl-v3-python-cs682 --model google/gemma-4/transformers/gemma-4-e2b-it/1
uv run python -m src.kaggle_tools wait langzhelu/gemma4-e2b-bfcl-baseline
uv run python -m src.kaggle_tools output langzhelu/gemma4-e2b-bfcl-baseline results/<run>/raw
uv run python -m src.kaggle_tools.import_results results/<run>/raw/bfcl_results.json results/<run>   # -> summary.json/cases.jsonl/report.md
```
Credentials come from `KAGGLE_API_TOKEN` (environment or `.env`).
