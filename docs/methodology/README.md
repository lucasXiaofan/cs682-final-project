# Methodology: distilling tool use into Gemma 4 E2B

The poster (`docs/poster/poster_a1.tex`, A1 landscape; the portrait version is `poster_a1_portrait.tex`) and the report (`report/main.tex`) are the high-level story. These files hold the details behind it, and an agent improving the poster or report should read them in this order.

| poster panel / report section | detail file |
|---|---|
| Introduction, research questions, main question | [07 §0](07_experiments_and_transfer.md) |
| Framework: splits, twins, anchors, training | [02 Training data](02_training_data.md) (pipeline, design choices) and [twin_writer_brief](twin_writer_brief.md) |
| Measuring fixes and breaks: placebo, f / b / d, eval and dev sets | [01 Evaluation data](01_test_set.md) |
| Experiments table (E1–E8, T0) | [07 §1–2](07_experiments_and_transfer.md); run ledger with Kaggle links in `docs/experiments.md` |
| Result on held-out data (E5, E6) | [07 §1](07_experiments_and_transfer.md) |
| Self-check: skills or the test? | [07 §3](07_experiments_and_transfer.md) |
| What transfers, what does not; the transfer test | [07 §4](07_experiments_and_transfer.md) |
| Which teacher (E3) | [07 §2](07_experiments_and_transfer.md); full search in `docs/report/teacher_search.md` |
| Multi-turn: learnability or transfer (E9, running) | [07 §5](07_experiments_and_transfer.md); execution plan `docs/plan/2026-12-02_multiturn_app_split_plan.md` |
| How much data? (training-set size vs prior pipelines), background on prior pipelines, small students | `report/main.tex` §2 and §6 ("Training-set size") |
| Limitations, related work | [07 §6–7](07_experiments_and_transfer.md), [references](references.md) |

**Current files**
- [01 — Evaluation data](01_test_set.md): eval_set_v1 (613) and dev_v1 (181), families, the placebo noise floor and the scoring rules.
- [02 — Training data](02_training_data.md): the twin pipeline from train_source, roles (targeted / anchor), checks before publishing. Its first-200-row recipe is history; see the status note at its top.
- [07 — Experiments, self-check and transfer](07_experiments_and_transfer.md): held-out results, ablations, the self-check, the transfer suite (T0) and the running multi-turn experiment (E9).
- [twin_writer_brief](twin_writer_brief.md): the brief the twin writers follow.
- [References](references.md).

**History (superseded, kept because older reports cite them):** [01b failure analysis](01b_test_set_failure_analysis.md), [03 evaluation protocol](03_evaluation_protocol.md), [04 recommendations](04_recommended_changes.md), [05 updated design](05_updated_design.md), [06 training recipe after pilot-200](06_training_data_from_failures.md).

**Other analysis:**
- `docs/report/twin_analysis.md`: why memory improved and multi-turn and single-turn did not.
- `docs/report/teacher_search.md`: teacher choice and every dev run, §6–6h.
- `docs/report/poster_elevator_pitch.md`: 1-minute poster pitch, Q&A, the accuracy vs fix/break table, the main arguments and their sources.
- Published pages: `docs/visualization_index.md`.
