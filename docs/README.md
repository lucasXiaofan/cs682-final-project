# docs/ (paper-writing and progress notes, kept in git)
One dated note per work session; each states what was run, the numbers, and caveats so it can be pasted into the paper.
- `2026-11-02_e2b_baseline_and_eval_design.md`: Gemma 4 E2B baseline on BFCL, error breakdown, evaluation-set design.
- `2026-11-03_kaggle_dataset_qlora_base_v4_baseline.md`: public Kaggle dataset (V3 + V4 multi-turn/memory), QLoRA base model choice, Kaggle V4 baseline notebook and results.
- `2026-11-15_training_data_and_test_plan.html`: plan for the 1,000 distilled trajectories (size x thought ablation), test-set selection (fix/regression rates, reweighting), Kaggle T4 + thinking feasibility, BFCL V4 categories incl. memory, example trajectories per category.
- `2026-11-15_training_trajectories.html`: how many trajectories (<=1,000, with citations), anti-overfitting to BFCL schemas, live-split seed run -> structure cards -> teacher synthesis, composition of the 1,000.
- `2026-11-15_test_data.html`: frozen 705-item V4 test set (450 single-turn, 100 multi-turn, 155 memory_kv), selection process, reasons for each number, reweighted reporting. Supersedes the test part of the plan above.
