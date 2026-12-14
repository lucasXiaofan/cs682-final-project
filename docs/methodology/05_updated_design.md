# 05. Updated design (2026-11-28): test set, training data, evaluation

Historical design for the outcome-enriched evaluation. See [the current test and scoring protocol](01_test_set.md) and [the current training recipe](06_training_data_from_failures.md).

This is how the experiment looks after adopting the "must" and "should" changes of [04](04_recommended_changes.md), plus the nested 500-row point.
Numbers marked *provisional* come from the 1,003 items labelled so far. They are recomputed when the thinking-on labelling run finishes
(status: [todo-2026-11-28.md](../notes/todo-2026-11-28.md)).

## 1. Test set and dev split

| | |
|---|---|
| **Label model** | `unsloth/gemma-4-E2B-it-unsloth-bnb-4bit` (the model we fine-tune), **thinking on**, greedy, BFCL prompt mode, `max_new_tokens` 2,048, official `bfcl-eval` 2026.3.23 |
| **Label** | right = correct with thinking on, wrong = not correct |
| **Pool** | the 2,123 test candidates (non-live single-turn: all; live: a random reserve; `multi_turn_base` 100; `memory_kv` 155). If they give < 700 wrong, the 1,623 live seed items are labelled and added |
| **Dev split (new)** | `eval_ids_v4_bnb_dev.json`: 30-60 wrong + 120 right items, stratified by category, drawn **before** the test set. Used for the failure taxonomy, failure-type aims of new tasks, and any hyperparameter / checkpoint choice. Never used to report results |
| **Test set** | `eval_ids_v4_bnb_w70.json`: 1,003 = 702 wrong + 301 right if the pool has enough wrong items, else all remaining wrong items at 70/30. Wrong and right items are split over categories in proportion to the pool counts (largest remainder, seed 0) |
| **Stratum weights (new)** | stored in the file as `weights`: BFCL V4 category size x the category's wrong / right share in the labelled pool. They turn test-set scores into **natural accuracy** (the expected accuracy on BFCL V4's own mix) |
| **Leak guard** | seed items in the test or dev set are removed from the seed pool (`gen_single.seed_cards`). Every training row is leak-checked against all of BFCL V4 |
| **Build** | `python3 -m src.scripts.build_test_set_bnb` (refuses to overwrite a frozen file; `--dry-run` prints the composition) |
| **Published** | new version of `langzhelu/cs682-bfcl-v4-test-w70-1003` (old file kept), or `cs682-bfcl-v4-test-bnb-w70` if the total is not 1,003 |

Known limit: only 100 of the 200 `multi_turn_base` items are in the pool, and they were picked with an older thinking-off label,
so multi-turn's weight is not a random-sample estimate. This is written into the test file (`caveat`).

## 2. Training data

**Three nested sizes, one mix:** 200 ⊂ 500 ⊂ 1,000. Each has the same quota per cell (800 = 4x 200, 1,000 = 5x 200; 500 = 200 + a nested
300 drawn per cell from the 800, seed 0). Unit of a quota = slot: a BFCL category, with `memory_kv` split into W / R_archival / R_core / R_none / U.

| part | share | allocated by |
|---|---|---|
| **targeted** | 140 of 200 (70%) | each category's base-wrong count in the labelled pool |
| **anchor** | 60 of 200 (30%) | each category's base-right stratum weight (its BFCL share of items the base already solves), to protect natural accuracy |

*Provisional* quotas and sources (`uv run python -m src.traingen.plan_v4 plan --provisional`):

| slot | targeted / anchor (of 200) | 200 | 500 | 1,000 | reused v2/v3 | new |
|---|---|---|---|---|---|---|
| memory_kv (5 slots) | 44 / 0 | 44 | 110 | 220 | 202 | 18 |
| live_multiple | 19 / 13 | 32 | 80 | 160 | 97 | 63 |
| multi_turn_base | 22 / 2 | 24 | 60 | 120 | 120 | 0 |
| live_irrelevance | 10 / 16 | 26 | 65 | 130 | 123 | 7 |
| parallel_multiple | 12 / 3 | 15 | 38 | 75 | 75 | 0 |
| irrelevance | 10 / 4 | 14 | 35 | 70 | 70 | 0 |
| simple_python | 5 / 9 | 14 | 35 | 70 | 28 | 42 |
| parallel | 7 / 4 | 11 | 28 | 55 | 55 | 0 |
| live_simple | 6 / 4 | 10 | 25 | 50 | 34 | 16 |
| multiple | 2 / 5 | 7 | 18 | 35 | 10 | 25 |
| live_parallel, live_parallel_multiple, live_relevance | 3 / 0 | 3 | 6 | 15 | 11 | 4 |
| **total** | **140 / 60** | **200** | **500** | **1,000** | **825** | **175** |

**Rows and checks**
- **Reused** rows come from `pilot_200_v2` and `train_800_v3`, all already checked by code and leak-checked. A row is not reused if its thought is > 512 tokens
  in any turn or the row is > 8,192 tokens. *Provisional:* no old row fails (longest thought 304 tokens, longest row 7,893).
- **New** rows exist only for gap cells: tasks in `src/traingen/tasks_v4/` (Claude Code agent), each with its checking program. `TRAINGEN_SET=v4` runs
  validate → teacher (DeepSeek, Kimi fallback, rejection sampling) → render. Targeted new tasks aim at the dev split's failure types.
  New rows of a slot are shared 1:4 between the 200 and 800 sets, so both have the same reused/new mix (*provisional:* 35 new in the 200, 140 in the 800).
- Every row records `origin` (`reused:pilot_200_v2` / `reused:train_800_v3` / `new:v4`), `role` (targeted / anchor), `slot` and `in500`.
  `plan_v4 assemble` writes `train_200_v4/` and `train_800_v4/` (`sft_call.jsonl`, `sft_think.jsonl`). Dataset READMEs carry the per-slot reused/new table.
- **Think vs. call** rows share the task and the final calls. Think rows put the (compressed) teacher reasoning in Gemma's thought channel.
- **Cost:** 175 new rows ≈ $0.20-0.50 (v2 + v3 cost $1.11 for 1,000) plus $0.01 for the placebo thoughts; hard cap $6.

**Placebo set (new):** `data/train/placebo_200/` (built): 200 general-chat rows from Dolly 15k (CC BY-SA 3.0). Rows about code, functions, APIs or tools are removed.
Same format, with a call variant and a think variant (a ≤ 60-word thought by DeepSeek), type `P`. Published as `langzhelu/cs682-train-placebo-200`.

## 3. Training runs (one notebook)

`cs682-train-pilot200v2-think` (source `TRAIN` in `kaggle/notebooks/build.py`), parameters `TRAIN_SIZE` 200 / 500 / 1000, `VARIANT` think / call,
`SEED` (default 3407), `PLACEBO`. Fixed: QLoRA 4-bit, LoRA r16, lr 1e-4, 2 epochs, `MAX_LEN` 8,192, loss on model turns.

| run | variation name | time on 1 T4 |
|---|---|---|
| 6 fine-tunes | `train{200,500,1000}v4-{think,call}-qlora-r16-ep2` | 35 min / 1.5 h / 3 h |
| placebo (think and call) | `placebo200-{think,call}-qlora-r16-ep2` | 35 min each |
| seed repeat | `train200v4-think-qlora-r16-ep2-s1` | 35 min |

## 4. Evaluation

**Runs on the frozen test set** (eval notebook, `TEST_FILE="eval_ids_v4_bnb_w70.json"`): base thinking on, base thinking off, the 6 fine-tunes in their own mode,
both placebos in their own mode, the seed repeat. A determinism check re-runs 100 frozen items with thinking on (≥ 98% must match the label).

**Numbers per run:**

| metric | what it is | where |
|---|---|---|
| **natural accuracy** (headline) | stratum accuracies x `weights`, with a 95% cluster-bootstrap CI (memory clustered by scenario) | `summary.json → natural_accuracy`; `src.bench.natural compare` |
| macro accuracy | mean over categories of the within-category natural accuracy | `compare` |
| fix rate f / break rate b | base-wrong items now right / base-right items now wrong | `summary.json → fix_rate, break_rate` |
| f − f_placebo, b − b_placebo | gain beyond the churn any LoRA causes | `compare --placebo` |
| fixes / breaks vs. the mode-matched base, McNemar exact p, Holm p | paired significance | `compare` |
| plain accuracy | unweighted 70/30 score, **labelled as such**, for continuity only | `summary.json → accuracy` |

```bash
python -m src.bench.natural compare --test data/eval_sets/eval_ids_v4_bnb_w70.json \
  --base data/results/kaggle/<base-think>/per_case.jsonl --placebo data/results/kaggle/<placebo-think>/per_case.jsonl \
  --run 200=data/results/kaggle/<train200v4-think>/per_case.jsonl --run 500=... --run 1000=... --md data/results/compare_think.md
```
Think and call adapters get separate tables, each against the base and placebo in the same thinking mode.

**What the new metric changes, shown on the old set** (QAT-labelled strata, thinking on):

| run | natural | plain 70/30 | fixes / breaks vs. base | McNemar p |
|---|---|---|---|---|
| base | 73.6 [71.0, 76.3] | 56.1 | | |
| pilot200v2-think | 71.2 [68.2, 74.5] | 55.0 | 85 / 96 | 0.46 |

**Rules:** the test set is used once per final model. All choices are made on the dev split. Every `summary.json` records the test file, the adapter, thinking and `max_new_tokens`.
