# Local Terminal Agents (CS682 Final Project)

**Base-model run + 70/30 test set — acceptance status: [`docs/base_model_acceptance.html`](docs/base_model_acceptance.html)** (rebuild: `python3 -m src.report.acceptance_page`; task/acceptance template: [`docs/agent_task_template.md`](docs/agent_task_template.md)).

**What the base model gets wrong → training strategies: [`docs/failure_taxonomy_and_strategies.html`](docs/failure_taxonomy_and_strategies.html)** (all 761 wrong cases by failure type, 702 in the test set, strategy map for the 1,000 rows; rebuild: `uv run python src/report/failure_taxonomy.py`).

**Pilot training set v2 (200 hand-written tasks × call/think, in the ratio of the 702 wrong cases; DeepSeek trajectories, Kimi on failures): [`docs/2026-11-22_pilot_v2_training_set.html`](docs/2026-11-22_pilot_v2_training_set.html)** (tasks in `data/train/tasks_v2/`, rows in `data/train/pilot_200_v2/`; run: `uv run python -m src.traingen.run_v2 --help`). The first, teacher-written pilot (`data/train/pilot_200/`) is superseded. All published pages: [`docs/visualization_index.md`](docs/visualization_index.md).

Distill judge-filtered trajectories from cheap frontier models (GPT-5.6 Luna, DeepSeek-V4-Flash)
into Gemma 4 E2B (`unsloth/gemma-4-E2B-it`) with LoRA, so terminal agents can run on a laptop.

- `proposal/`: project proposal (LaTeX, course CVPR template). Build with `cd proposal && tectonic main.tex`.
- `CS682_2026_project_report_template/`: original course template.

Benchmark: [TerminalWorld](https://github.com/EuniAI/TerminalWorld). The Verified-200 split is held out for evaluation.

## Repository layout
- `data/`: all datasets and ground truth (`data/README.md`); `configs/`: model registry; `src/`: code (`src/README.md`);
  `tutorial/`: teaching notebooks; `kaggle/`: Kaggle GPU runs (`run.sh`, experiment notebooks, README); `docs/`: paper and progress notes; `results/` (gitignored): experiment folders; `video/`: explainer video.
