# Improving a 2B Model's Tool Calling: Which Training Data Helps?

*A study of building training data for small-model tool calling.*
Xiaofan Lu, Shashank Bhatt, Zavier Morales · CS682, UMass Amherst, Fall 2026 ·
[poster](poster/poster_a1.pdf) · [report](report/main.pdf)

Small models like **Gemma 4 E2B** (2B) can run on a phone, but they are weak at tool calling. On the BFCL V4
benchmark the model gets most single function calls right (about 80%), but only 31% of multi-step app tasks and 10%
of questions that need facts from earlier chats.

We fine-tune it on a stronger model's (DeepSeek's) verified tool calls and test which training data helps:
- **What works:** data written for the model's *own* mistakes fixes 6.3 points more held-out failures than a
  fine-tuning baseline trained on ordinary chat (the "placebo"), without breaking extra answers.
- **What doesn't:** the gain does not carry over to new kinds of tasks.

## Notebooks (Kaggle, run on free T4 GPUs)

```text
kaggle/notebooks/cs682_train_twins_deepseek_med_think.ipynb   # fine-tune Gemma 4 E2B (QLoRA) on the main 280-row set
kaggle/notebooks/cs682_train_twins512_deepseek_med_think.ipynb # same, on the 512-row set
kaggle/notebooks/cs682_train_placebo_think.ipynb              # the placebo: same recipe on 200 chat rows, no tool calls
kaggle/notebooks/cs682_eval_dev_v1_think.ipynb                # evaluate any adapter on the 181-item dev set (~1 h)
kaggle/notebooks/cs682_eval_eval_set_v1_think.ipynb           # evaluate on the frozen 613-item held-out set (3-4 h)
kaggle/notebooks/cs682_eval_transfer_v1_think.ipynb           # transfer test: BFCL sets no training touched (~2 h)
```

- **Running on Kaggle:** open a notebook, attach the training dataset, the `langzhelu/cs682-offline-packages`
  dataset and the `langzhelu/gemma-4-e2b-it-unsloth-bnb-4bit` model, then run all.
- **Links:** every Kaggle dataset and run we used is listed in
  [docs/experiments.md → Datasets and notebooks](docs/experiments.md#datasets-and-notebooks).
- **Training sets in this repo:** `data/train/sft_twins280_deepseek_med/` and `data/train/sft_twins512_deepseek_med/`.

## Build your own training data

The idea: for each benchmark item the model gets wrong, write a *twin* (a new task with the same trap and new
names). The model tries the twin twice:
- if it fails, the teacher's checked answer becomes the training row;
- if it passes, its own answer is kept as an *anchor*, so it does not forget what it already does right.

```bash
uv sync                                                          # Python 3.11; put OPENROUTER_API_KEY in .env
uv run python -m src.traingen.twins parents --capability memory  # which training items the model fails
#   write twins as Python files in src/traingen/twins_v1/ (guide: docs/methodology/twin_writer_brief.md), then:
uv run python -m src.traingen.twins check --module <file name>   # schema, gold answer, leak check against BFCL
uv run python -m src.traingen.twins pipeline                     # model tries each twin, teacher answers the misses
uv run python -m src.traingen.package_twins --teachers deepseek_med --kaggle-user <you>   # SFT rows + Kaggle dataset
uv run python -m src.scripts.score_eval_run <per_case.jsonl> --set eval_set_v1 --placebo <placebo per_case.jsonl>
```

- **Base check:** it needs the local copy of the model running: `.venv-bnb/bin/python src/llm/mac_server.py 8202 none 10240 1`.
- **Rules:** see [CLAUDE.md](CLAUDE.md). Training tasks come only from the training split, the held-out set is never
  used for choices, and every twin passes a leak check.

## More detail

- [docs/methodology/](docs/methodology/README.md): how and why the data and the evaluation are built.
- [docs/experiments.md](docs/experiments.md): every run, with its result.
