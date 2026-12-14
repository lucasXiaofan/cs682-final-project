# Which training data improves tool calling in Gemma 4 E2B?

Xiaofan Lu, Shashank Bhatt and Zavier Morales · CS682, UMass Amherst · Fall 2026

[Report](report/main.pdf) · [Poster](docs/poster/poster_a1.pdf) · [Results](docs/experiments.md) · [Visualizations](docs/README.md)

We trained Gemma on new tasks that reproduce its function-calling mistakes. On 613 held-out BFCL V4 items, the 280-row adapter fixed **6.3 percentage points more of the base model’s failures** than a chat-only control. The gain did not carry over to new task families.

## Main Kaggle code

Most of our training and evaluation code runs on Kaggle. [Local notebook copies](docs/workflow.md#main-kaggle-code) are available for runs that require access.

| Stage | Kaggle notebooks |
|---|---|
| Baselines | [Base Gemma](https://www.kaggle.com/code/langzhelu/cs682-eval-base-think) · [Chat control](https://www.kaggle.com/code/langzhelu/cs682-train-placebo200-think) |
| QLoRA training | [E5 · 280 rows](https://www.kaggle.com/code/langzhelu/cs682-train-twins280-deepseek-med-think) · [E6 · 512 rows](https://www.kaggle.com/code/shashankbhatt/cs682-train-twins512-deepseek-med-think) |
| Evaluation | [Dev](https://www.kaggle.com/code/langzhelu/cs682-eval-twins280-deepseek-med-dev-v1) · [E5 held-out](https://www.kaggle.com/code/shashankbhatt/cs682-eval-twins280-deepseek-med-eval-set-v1) · [E6 held-out](https://www.kaggle.com/code/zavcodes/cs682-eval-twins512-deepseek-med-eval-set-v1) |
| Transfer | [E5](https://www.kaggle.com/code/shashankbhatt/cs682-eval-transfer-v1-e5) · [E6](https://www.kaggle.com/code/shashankbhatt/cs682-eval-transfer-v1-e6) |

## Generate training data

1. Select a BFCL training failure and write a new task with the same difficulty and different names and values.
2. Check for overlap with BFCL. Run Unsloth’s 4-bit Gemma 4 E2B on the task up to twice.
3. Keep the student’s trace after two passes. Otherwise, use a verified DeepSeek teacher trace.

[Step-by-step commands and settings](docs/workflow.md) · [Third-party inputs and our modifications](docs/workflow.md#attribution-and-ai-assistance)

We used **Claude Code** mainly to help generate tasks, inspect long function-calling trajectories, analyze results and draft documentation.

## Repository

| Folder | Contents |
|---|---|
| [kaggle](kaggle/) | Notebooks, trainer and evaluation runner |
| [src](src/) | Data generation, model configuration and scoring |
| [data](data/) | [Training](data/train/), [dev](data/eval/dev_v1.csv) and [held-out evaluation](data/eval/eval_set_v1.csv) |
| [docs](docs/) | Experiment settings, visualizations, analysis and poster |
| [report](report/) | Final paper and LaTeX sources |

Run `python3 -m src.scripts.check_splits` from the project root to verify split membership and training manifests offline.
