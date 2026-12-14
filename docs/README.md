# Experiment results and analysis

See the [reproduction and training guide](workflow.md) for commands and the [experiment index](experiments.md) for settings, run links and outcomes. Download the repository and open the HTML pages in a browser to view these analyses without a Claude account.

| Analysis | Local visualization |
|---|---|
| Which failures did training fix, and which correct answers broke? | [Fixes and breaks by failure type](pages/2026-12-08_failure_type_fixes.html) |
| Where did multi-turn calls go wrong? | [E9 diagnosis](pages/2026-12-08_e9_why_multiturn_fails.html) |
| Does training on the student's own traces help? | [E10 and E11](pages/2026-12-09_e10_e11_own_voice.html) |
| What happens when the student receives a hint? | [E12 hint distillation](pages/2026-12-10_e12_hint_distillation.html) |

[BFCL tutorials](tutorial/) and the [original proposal](proposal/) provide historical context.

Never quote eval_set_v1 item ids anywhere in `docs/`.

## Where to start

| if you want… | read |
|---|---|
| the story in two minutes, or to present the poster | [`report/poster_elevator_pitch.md`](report/poster_elevator_pitch.md) |
| why the data and the evaluation are built this way | [`methodology/README.md`](methodology/README.md), then 01 → 02 → 07 |
| every training or eval run, with its Kaggle kernel and result | [`experiments.md`](experiments.md) |
| the published claude.ai pages | [`visualization_index.md`](visualization_index.md) |

## Folders

| folder | what it holds | status |
|---|---|---|
| [`methodology/`](methodology/README.md) | **Why.** The design of the eval set (01), the training data (02) and the experiments and transfer test (07), each choice with its source and the run it came from. Also the twin writers' brief and the references. Files 01b and 03–06 are superseded and kept because older docs cite them. | current, authoritative |
| [`report/`](report/) | **What we found.** Write-ups that answer one question each, plus the presentation material. | current |
| [`plan/`](plan/) | **What we meant to do next.** Dated execution plans, one per decision point. A plan is history once its run is in `experiments.md`. | history; the newest two are the latest thinking |
| [`pages/`](pages/) | **Pages to open in a browser.** Local HTML copies of published pages (most built by `src/report/*.py`), plus the base-model acceptance JSON those scripts read. | mostly history (before 2026-11-30) |
| [`notes/`](notes/) | **Working notes.** Dated session notes from the first weeks, to-do lists and the agent task template. | history |

Top-level files:
- [`experiments.md`](experiments.md): the run ledger (E0–E9, T0): question, conclusion, data, notebook, kernel, result. Update it when a run is pushed or scored.
- [`visualization_index.md`](visualization_index.md): every published claude.ai artifact, with its link, source and rebuild command.

## `report/`

- `poster_elevator_pitch.md`: the 1-minute poster pitch, likely questions with short answers, the main arguments (accuracy vs fixes and breaks, noise in finding what to teach, noise in training, what transfers), and where each number comes from.
- `twin_analysis.md`: why memory improved and single-turn and multi-turn did not (E5), with recommendations.
- `teacher_search.md`: how the teacher was chosen (7 models probed), and every dev comparison from E3 to E8 (§6–6h).

## `plan/`

| file | what it planned |
|---|---|
| `2026-11-28_bnb_relabel_test_and_train_v4_plan.md` | relabel the pool on the bnb-4bit model with thinking on; build train v4 |
| `2026-11-28_train_v4_build_plan.md` | building the v4 training set |
| `2026-12-01_final_training_plan.md` | final run F1 from E0–E8 (on hold after the self-check) |
| `2026-12-01_next_plan.md` | P1–P5 after E5: multi-turn twins, habit twins, memory, fewer breaks, DPO |
| `2026-12-02_contrastive_skill_plan.md` | the last experiment: skill-first tasks and contrastive pairs (action + condition) |
| `2026-12-02_multiturn_app_split_plan.md` | E9: is multi-turn limited by learnability or by transfer across apps? |

## `pages/`

Open in a browser. "Rebuild" names the script that writes the page; pages without one were hand-built.

| file | what it shows | rebuild |
|---|---|---|
| `base_model_acceptance.html` / `.json` | acceptance check of the base-model run and the old 70/30 test set (the JSON is read by `src/report/*`) | `python -m src.report.acceptance_page` |
| `failure_taxonomy_and_strategies.html` | 761 base-wrong cases in 22 failure types, with a strategy per type | `uv run python src/report/failure_taxonomy.py` |
| `2026-11-15_training_data_and_test_plan.html` | first plan: 1,000 distilled trajectories, test-set selection | – |
| `2026-11-15_training_trajectories.html` | how many trajectories, and avoiding overfitting to BFCL schemas | – |
| `2026-11-15_test_data.html` | the first frozen 705-item test set (superseded) | – |
| `2026-11-16_test_set_walkthrough.html` | the labelling run on the Mac 4-bit model, with one example per category | `src/report/testset_page.py` |
| `2026-11-18_bfcl_case_atlas.html` | one right and one wrong base case per BFCL category, and how each checker grades | `src/report/case_atlas_page.py` |
| `2026-11-22_pilot_training_set.html`, `2026-11-22_pilot_v2_training_set.html` | the pilot-200 training sets | `src/report/pilot_page.py`, `pilot_v2_page.py` |
| `2026-11-28_error_types.html` | the base model's 26 error types, with examples and twins | `uv run python -m src.report.error_types_page` |
| `2026-11-28_pilot200v2_regression.html` | why the pilot broke as much as it fixed; the reason for f / b / d and the placebo | – |
| `2026-11-30_poster_plan.html` | poster layout and content plan | – |
| `2026-12-01_poster_draft_heldout_panel.png` | screenshot of an earlier draft of the poster's held-out panel | – |

## `notes/`

| file | what it is |
|---|---|
| `2026-11-02_e2b_baseline_and_eval_design.md` | first Gemma 4 E2B baseline on BFCL, error breakdown, eval-set design |
| `2026-11-03_kaggle_dataset_qlora_base_v4_baseline.md` | the public Kaggle dataset, the QLoRA base model choice, the Kaggle V4 baseline |
| `2026-11-16_test-data-creation.md` | the prompt used to start the test-data labelling script |
| `2026-11-18_case-atlas-and-training-factory.md` | the case atlas and the first training-data factory (twins, verifier, call/think rows) |
| `todo-2026-11-23.md`, `todo-2026-11-28.md` | to-do lists of those sessions |
| `agent_task_template.md` | a reusable task and acceptance template for agents (used by `src/bench/acceptance.py`) |

## Conventions

- **New analysis** that answers a question goes in `report/`. **New design rationale** goes in `methodology/` (and its README table). **A plan for the next run** goes in `plan/` with the date in the name.
- **A new run** gets a row in `experiments.md`. **A new published page** gets an entry in `visualization_index.md`.
- Scripts in `src/report/` write their pages to `docs/pages/`. When you move a file, update its path in `src/` as well.
- Numbers are gaps to the placebo (fix gap, break gap, d), never raw accuracy.
