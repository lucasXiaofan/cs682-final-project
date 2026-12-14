# Reproduce an experiment or generate training data

Run commands from the repository root using Python 3.11. To check a published result, start with the saved data. To create new examples, jump to [Generate training data](#generate-training-data).

## Main Kaggle code

The links below pair hosted runs with local notebook copies. Some Kaggle runs require permission. The [experiment index](experiments.md) lists the remaining runs, datasets, settings and results.

| Experiment | Kaggle run | Local notebook |
|---|---|---|
| Base model, thinking enabled | [Baseline](https://www.kaggle.com/code/langzhelu/cs682-eval-base-think) | [Base evaluation](../kaggle/notebooks/cs682_eval_base_think.ipynb) |
| Chat control, 200 rows | [Train control](https://www.kaggle.com/code/langzhelu/cs682-train-placebo200-think) | [Control training](../kaggle/notebooks/cs682_train_placebo_think.ipynb) |
| E5, 179 teacher traces and 101 anchors | [Train 280](https://www.kaggle.com/code/langzhelu/cs682-train-twins280-deepseek-med-think) | [E5 training](../kaggle/notebooks/cs682_train_twins_deepseek_med_think.ipynb) |
| E6, 332 teacher traces and 180 anchors | [Train 512](https://www.kaggle.com/code/shashankbhatt/cs682-train-twins512-deepseek-med-think) | [E6 training](../kaggle/notebooks/cs682_train_twins512_deepseek_med_think.ipynb) |
| Development, 181 items | [280-row adapter](https://www.kaggle.com/code/langzhelu/cs682-eval-twins280-deepseek-med-dev-v1) | [Dev evaluation](../kaggle/notebooks/cs682_eval_dev_v1_think.ipynb) |
| Held-out evaluation, 613 items | [E5](https://www.kaggle.com/code/shashankbhatt/cs682-eval-twins280-deepseek-med-eval-set-v1) · [E6](https://www.kaggle.com/code/zavcodes/cs682-eval-twins512-deepseek-med-eval-set-v1) | [Final evaluation](../kaggle/notebooks/cs682_eval_eval_set_v1_think.ipynb) |
| Transfer to new tasks | [E5](https://www.kaggle.com/code/shashankbhatt/cs682-eval-transfer-v1-e5) · [E6](https://www.kaggle.com/code/shashankbhatt/cs682-eval-transfer-v1-e6) | [Transfer evaluation](../kaggle/notebooks/cs682_eval_transfer_v1_think.ipynb) |

## Reproduce a run from saved data

1. Choose the [280-row](../data/train/sft_twins280_deepseek_med/) or [512-row](../data/train/sft_twins512_deepseek_med/) package. Each includes the Kaggle dataset ID in `dataset-metadata.json`. The main experiments use `sft_think.jsonl`. Check the frozen split membership, parent eligibility, row IDs, roles and variants locally with `python3 -m src.scripts.check_splits` from the repository root.
2. Copy the matching training notebook to Kaggle. Attach its dataset, `langzhelu/cs682-offline-packages` and `langzhelu/gemma-4-e2b-it-unsloth-bnb-4bit`. Run all cells on T4 GPUs with internet off. E5 and E6 use QLoRA rank 16, learning rate 0.0001, two epochs, gradient accumulation 8, seed 3407 and a 10,240-token limit.
3. Attach the training output as the adapter input to the evaluation notebook with the base model and offline packages. Use dev for decisions and reserve the frozen evaluation set for final comparisons. Run the chat control on the same split.
4. Save each run’s outputs separately. For example, put the E5 and control evaluation files under `data/results/e5/` and `data/results/control/`. Compare fixes and newly broken answers with the command below. Record the notebook version, data manifest, settings, output location and scores in the [experiment index](experiments.md). Raw local results are Git-ignored.

```bash
uv sync --frozen
uv run python -m src.scripts.score_eval_run data/results/e5/per_case.jsonl \
  --set eval_set_v1 --placebo data/results/control/per_case.jsonl --json data/results/e5/scores.json
```

## Generate training data

Use this workflow to create new examples. For exact historical runs, use the saved packages above. The current task pool includes later batches, and sampled model responses can vary. Work in a separate checkout because export, table generation and packaging write under `data/train/`.

**1. Select a training failure.** Use Python 3.11 and run these commands from the repository root. Only base-model failures assigned to `train_source` can be parents. Dev and final evaluation items are excluded.

```bash
uv sync --frozen
uv run python -m src.traingen.twins parents --capability memory
```

**2. Write and validate a twin.** A twin is a new task that preserves the reason the model failed while changing names, values and context. Follow the [writer guide](methodology/twin_writer_brief.md) and add a Python module under [twins_v1](../src/traingen/twins_v1/). The example checks the existing memory module. Substitute your module name without the file extension. Check the gold solution and BFCL overlap before exporting the task pool.

```bash
uv run python -m src.traingen.twins check --module memory
uv run python -m src.traingen.twins export
```

**3. Start the base model.** The [Apple Silicon server](../src/llm/mac_server.py) loads the Unsloth bitsandbytes 4-bit checkpoint and dequantizes its weights to FP16 for MPS. Set `BNB_SNAPSHOT` to the downloaded checkpoint directory if it is outside the default Hugging Face cache. Run this in a separate terminal.

```bash
uv venv --python 3.11 .venv-bnb
uv pip install --python .venv-bnb/bin/python torch accelerate transformers==5.23.0 bitsandbytes==0.50.2
.venv-bnb/bin/python src/llm/mac_server.py 8202 none 10240 1
```

Alternatively, set `STUDENT_URL` to a compatible Gemma endpoint with thinking enabled. The default is `http://127.0.0.1:8202/v1`.

**4. Verify and teach.** Set `OPENROUTER_API_KEY` in the ignored root `.env` file. Teacher requests use a paid external API. The student attempts each new twin at temperature 0.7. A failure on either of up to two attempts sends the task to the teacher. Two passes make it an anchor, retaining the student’s own successful conversation. The teacher gets up to three attempts. Only verified teacher trajectories qualify for packaging.

```bash
uv run python -m src.traingen.twins run --workers 2
uv run python -m src.traingen.twins teach --teacher deepseek_med
uv run python -m src.traingen.twins table
uv run python -m src.traingen.package_twins --teachers deepseek_med --kaggle-user YOUR_KAGGLE_USERNAME
```

These individual stages resume from [saved attempts](../data/train/twins_v1/). The optional continuous `pipeline` command stops when it sees the checked-in `data/train/twins_v1/STOP` marker. Inspect [twins.csv](../data/train/twins.csv) for roles and outcomes and [twins.json](../data/train/twins.json) for full traces. Packaging writes call-only and thinking JSONL files, Kaggle metadata and a manifest listing selected tasks and length exclusions. It does not upload data.

E5 used the [intersection of tasks solved by DeepSeek and Gemma 4 31B](../data/train/sft_twins280_manifest.json) in an earlier batch. E6 used [DeepSeek alone](../data/train/sft_twins512_deepseek_med_manifest.json) on the expanded pool. To compare both teachers on a new batch, also run `teach --teacher gemma31b` before rebuilding the table and package with `--teachers deepseek_med,gemma31b`.

## Attribution and AI assistance

| Third-party input | How our team used or adapted it |
|---|---|
| Berkeley Function Calling Leaderboard V4, [dataset](../data/bfcl_v4/) and official `bfcl-eval==2026.3.23` checkers | We assigned splits, classified failures, wrote new tasks and tool environments, checked overlap and measured fixes and regressions. |
| Google Gemma 4 E2B IT, quantized by Unsloth as `unsloth/gemma-4-E2B-it-unsloth-bnb-4bit` | We built the local verification server and Kaggle inference workflow, formatted conversations and trained QLoRA adapters using Unsloth and Transformers. |
| DeepSeek V4.1 Flash with medium reasoning via OpenRouter and Gemma 4 31B | We implemented teacher retries, verified tool trajectories and compared teachers on shared tasks. See [model settings](../src/traingen/common.py) and [selection rules](../src/traingen/twins.py). |

We used **Claude Code** mainly to help generate training data, analyze experiment results and draft documentation. Function calling can involve long trajectories of tool calls, observations and corrections. Claude Code helped us write new tasks around those failure patterns, inspect traces and prepare visualizations. The pipeline checks proposed tasks and model answers before they enter training. See the [methodology](methodology/) for the evaluation protocol and limitations.
