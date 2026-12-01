# Methodology: distilling tool use into Gemma 4 E2B

- [01 — Evaluation data](01_test_set.md): the pilot result, the final eval set `eval_set_v1` (613), the quick dev set `dev_v1` (181), the placebo noise floor and the scoring rules, as a ranked design table.
- [02 — Training data for distillation](02_training_data.md): the twin pipeline from `train_source`, the 200-row recipe (140 teacher-targeted, 60 self anchors) and its design choices, as a ranked design table.
- [06 — Training recipe after pilot-200](06_training_data_from_failures.md) defines the 200-row mix of verified teacher targets and student anchors, the qualification rules and the development gate.
- [01b — Exploratory failure analysis](01b_test_set_failure_analysis.md) records base-model failures and pilot regressions used to design the next round.
- [03 — Evaluation protocol](03_evaluation_protocol.md), [04 — Recommendations](04_recommended_changes.md), and [05 — Updated design](05_updated_design.md) document earlier iterations.
- [References](references.md) collects the papers.
