# 03. Evaluation protocol

Historical design for the outcome-enriched evaluation. See [the current test and scoring protocol](01_test_set.md) and [the current training recipe](06_training_data_from_failures.md).

## Runs

| run | model | thinking | purpose |
|---|---|---|---|
| base-think | base, no adapter | on | reference for think adapters |
| base-call | base, no adapter | off | reference for call adapters (scores below 30% on a thinking-on-labelled set) |
| 6 fine-tunes | {200, 500, 1000} x {think, call} (nested) | matching mode | the experiment |
| placebo | 200 general-chat rows, same recipe | on (and off if budget allows) | noise floor: churn without tool-use learning |
| seed repeat | one of the 6, second training seed | matching | seed variance |

All runs use the official `bfcl-eval` checker (2026.3.23), prompt mode, greedy decoding, the same `max_new_tokens` (2,048 thinking on, 1,024 off),
and the frozen test file. Unfinished items count as wrong.

## Numbers to report (per run, overall and per category)

1. **Natural accuracy (headline)**: stratum accuracies reweighted to the labelled pool (formula in 01), with a 95% bootstrap CI.
2. **Fix rate f** on base-wrong items and **break rate b** on base-right items, each with a CI, and minus the placebo's f and b.
3. **Net change vs. base**: number of fixes − breaks, with a McNemar exact test (Dietterich 1998: McNemar is the recommended test when a method can be run once on a fixed test set).
4. The unweighted test-set accuracy, **labelled as such**, for continuity with older notes only.

## Statistics

- **Paired, not separate**: compare models on the same items (question-level differences; Miller 2024).
- **Clustered errors**: memory items share 5 scenarios and multi-turn items share 8 API classes. Bootstrap by cluster for those categories.
- **Multiple comparisons**: 3 fine-tunes per thinking mode vs. base; with Holm correction a result needs p < 0.017 to 0.05. Per-category numbers are descriptive.
- **Power**: ~1,000 items detect a ~5-point net change at the churn we measured (see 01). Smaller effects need more items or repeated runs.

## Results table template

| run | natural acc [CI] | f − f_placebo | b − b_placebo | fixes / breaks | McNemar p | train rows | thinking |
|---|---|---|---|---|---|---|---|
| base | | 0 | 0 | 0 / 0 | | 0 | |

## Good practice for the team

- Use the test set **once per final model**. Use the dev split for epochs, learning rates and checkpoints.
- Record in each `summary.json`: test file and sha256, adapter version, thinking, `max_new_tokens`, `bfcl-eval` version, wall time.
- Check thinking is really on or off (`thought_chars` in the server logs) before trusting a run.
