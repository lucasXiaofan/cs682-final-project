# docs/ (paper-writing and progress notes, kept in git)
One dated note per work session; each states what was run, the numbers, and caveats so it can be pasted into the paper.

**Start here:** `base_model_acceptance.html` (+ `.json`): stable, undated acceptance page for the base-model run and the 70/30 test set (`eval_ids_v4_1003_w70.json`). Built by `python3 -m src.report.acceptance_page` from the raw BFCL files. `agent_task_template.md`: reusable task/acceptance template for agents.

**Plan:** `plan/2026-12-01_final_training_plan.md` (final run F1, from E0–E8). Runs, datasets and Kaggle links: `experiments.md`.

**Artifacts:** `visualization_index.md`: every published claude.ai artifact for the project, with its link and what it shows.

**Experiments:** `experiments.md`: every training/eval run (E0–E8) with its question, data, notebook, Kaggle kernel, output folder and result. Update it when a run is pushed or scored.

**Methodology:** `methodology/`: why the test set and training data are built this way (literature + our own runs), the evaluation protocol, and recommended changes. Current run plan: `2026-11-28_bnb_relabel_test_and_train_v4_plan.md`.

**Failure analysis:** `failure_taxonomy_and_strategies.html`: every one of the 761 base-wrong cases classified into 22 failure types (category x type tables, 702-item test-set view, one real example per type, strategy map with verifier rules and row quotas, plan gaps). Built by `uv run python src/report/failure_taxonomy.py`, which also writes `results/testset_labels_e2b_q4/failure_taxonomy.json` (per-case id, type, evidence).

- `2026-11-02_e2b_baseline_and_eval_design.md`: Gemma 4 E2B baseline on BFCL, error breakdown, evaluation-set design.
- `2026-11-03_kaggle_dataset_qlora_base_v4_baseline.md`: public Kaggle dataset (V3 + V4 multi-turn/memory), QLoRA base model choice, Kaggle V4 baseline notebook and results.
- `2026-11-15_training_data_and_test_plan.html`: plan for the 1,000 distilled trajectories (size x thought ablation), test-set selection (fix/regression rates, reweighting), Kaggle T4 + thinking feasibility, BFCL V4 categories incl. memory, example trajectories per category.
- `2026-11-15_training_trajectories.html`: how many trajectories (<=1,000, with citations), anti-overfitting to BFCL schemas, live-split seed run -> structure cards -> teacher synthesis, composition of the 1,000.
- `2026-11-15_test_data.html`: frozen 705-item V4 test set (450 single-turn, 100 multi-turn, 155 memory_kv), selection process, reasons for each number, reweighted reporting. Supersedes the test part of the plan above.
- `2026-11-16_test_set_walkthrough.html`: labelling run on the Mac 4-bit model (timing, monitoring), the frozen test set, one example per category (input, output, checker), and the next step for training data. Built by `src/report/testset_page.py`. Its 1,003 set (`eval_ids_v4_1003.json`, <=80% wrong per category) is superseded by `eval_ids_v4_1003_w70.json`.
