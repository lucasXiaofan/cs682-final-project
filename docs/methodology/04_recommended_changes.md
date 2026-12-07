# 04. Changes to the current plan (2026-11-28)

Historical design for the outcome-enriched evaluation. See [the current test and scoring protocol](01_test_set.md) and [the current training recipe](06_training_data_from_failures.md).

The current plan is `docs/plan/2026-11-28_bnb_relabel_test_and_train_v4_plan.md`. The labelling run already started
(https://www.kaggle.com/code/langzhelu/cs682-label-think-candidates) is needed under every option below.

**Adopted 2026-11-28:** #1, #2, #3, #4, #6, #7 (must + should) and #8 (nested 500). #5 waits for the placebo result. Resulting design: [05_updated_design.md](05_updated_design.md); progress: [todo-2026-11-28.md](../notes/todo-2026-11-28.md).

| # | current | recommended | why | cost | priority |
|---|---|---|---|---|---|
| 1 | headline = unweighted accuracy on the 70/30 set | headline = **natural (reweighted) accuracy**, plus fix rate f and break rate b | the 70/30 weighting turns churn into a gain (+8.4 points for an adapter that is no better) | a script change in the eval summary | **must** |
| 2 | no noise-floor control | **placebo adapter** (200 general-chat rows, same recipe), evaluated like the others | the first adapter changes 18% of items each way; we need to know how much is noise | 35 min training + one 7 h eval | **must** |
| 3 | training quotas from test-set failures | **dev split** of ~150-200 labelled pool items (not in test) for the taxonomy, quotas and checkpoints | design choices must not depend on test outputs | small: pool items are labelled anyway | should |
| 4 | 100% of training rows proportional to failures | **~70% targeted + ~30% anchor rows** (all categories; call vs. no-call pairs) | the first adapter broke 17% of right items, most often abstention and multi-turn | ~300 rows, mostly reusable from v2/v3 (they cover every category) | should |
| 5 | labels from one greedy thinking-on run | keep, and **add stable labels** (greedy + 2 samples) only if the placebo churn is large | reduces regression to the mean | ~20+ T4-hours | optional |
| 6 | one seed per configuration | **one repeat with a second seed** | seed variance (Dodge et al. 2020) | 35 min-3 h training + one eval | should |
| 7 | thought length not capped | **cap thoughts at ≤ 512 tokens per turn**, report the thought-token share | learnability gap for ≤ 3B students; loss balance | none (filter at render time) | should |
| 8 | 200 and 1,000 | optionally add a nested **500** | a size curve needs 3 points | ~$0 (subset of 1,000) + training/eval time | optional |

## What stays

- **Stratified 70/30 test set of ~1,000 items**, frozen before training, labels from the bnb-4bit base model with thinking on. Sound, once results are reweighted (01).
- **~1,000 verified, newly written training rows, with 200 as a nested subset**: in line with LIMA / s1K / LIMO for narrow skill transfer.
- **Rejection sampling with code checks, leak checks against all of BFCL V4, same tasks for think and call**: matches APIGen / STaR / Distilling Step-by-Step.
- **QLoRA r16 on one T4**: fixed and not studied.

## Decisions for the user

1. Accept #1, #2 (must), and which of #3, #4, #6, #7 to adopt now.
2. For #4: should the anchor rows come out of the same 1,000 (≈700 targeted + 300 anchor) or be added on top? Recommended: within the 1,000, so the size comparison stays clean.
3. For #3: the dev split takes ~150-200 items out of the pool. If the pool has few wrong items, the dev split can be mostly right items plus ~50 wrong ones.
