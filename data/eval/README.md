# data/eval: the labelled eval pool (draft v0)

| file | what |
|---|---|
| `eval_set_v0.csv` | one row per BFCL item, keyed by `id` (the BFCL id) |
| `eval_set_v0.json` | the same items in full under `items[id]`; memory prerequisite sessions under `memory_prereqs` |
| `runs/` | id lists of the teacher runs on this pool |
| `dev_v0.json` | **frozen development manifest** (755 ids): capability, subcategory, family, sampling rule, sha256 of the pool it was drawn from |
| `dev_v0.csv` | the eval CSV columns plus `capability`, for the dev ids only (refresh with `uv run python -m src.scripts.build_dev_manifest --view`) |

Build: `uv run python -m src.scripts.build_eval_table` (sources and column rules are in its docstring).

**dev_v0** follows [01](../../docs/methodology/01_test_set.md):
- 4 capabilities with up to 250 episodes each, drawn from whole families with seed 0;
- base correctness, teacher success and adapter results play no part in choosing items;
- composition: single-turn 250, relevance 250, multi-turn 100 (every labelled item), memory 155 (all 5 scenarios).

**dev_v0 is development material, not a holdout.** Every item in the pool was inspected. The only untouched BFCL items left are the 100 unlabelled multi_turn_base items. Single-turn, relevance and memory need independently authored families for the holdout (01, rule 2).

**Draft status.**
- The rows are final; the set grows. New labelling runs add rows:
  - the 1,623 live seeds;
  - the other 100 multi-turn items;
  - a second, sampled label.
- New teacher runs fill `teacher_*` columns for rows that are still `not_run`.
- The frozen dev/test split is drawn from this pool later ([01](../../docs/methodology/01_test_set.md)).

## CSV columns

Rows: the wrong items first, grouped by `error_type` from common to rare (the order of [01b](../../docs/methodology/01b_test_set_failure_analysis.md)), then the right items.


| column | values |
|---|---|
| `id` | BFCL id, also the key in `eval_set_v0.json` → `items` |
| `base_think` | `right` / `wrong`: base model (bnb-4bit), thinking on, greedy, official bfcl-eval checker |
| `base_nothink` | `right` / `wrong` with thinking off; blank = not labelled (only the 1,003-item subset has it) |
| `error_type` | failure type of a wrong item ([01b](../../docs/methodology/01b_test_set_failure_analysis.md)) |
| `teacher` | `deepseek` (DeepSeek V4.1 Flash solved it) · `kimi` (DeepSeek failed, Kimi K3.1 Pro solved it) · `failed` (both wrong) · `not_run` (base-right items, or not run yet). `kimi_skipped` = DeepSeek wrong and Kimi never ran on it (the Kimi run was stopped for cost before the 46 memory items) |
| `train_twin_ids` | training twins of this item, `;`-separated. Each id is a key of `data/train/train_set_v0.json` → `items` (one row of `train_set_v0.csv`); the task alone is also in `data/train/twins_v0/tasks.json` |

The checker's error message, the base and teacher answers, the query, the gold and the full schema are in the JSON.

## Twins and the test set

A twin carries the item's failure mechanism, not its content: new domain, new function and parameter names, and it passes the BFCL leak check.
- Twins are written by reading the item, so a twinned item is no longer held out.
- **When the split is frozen, every item with a non-empty `train_twin_ids` goes to the dev split, never to the holdout.** This matches [06](../../docs/methodology/06_training_data_from_failures.md): tasks are written from failures observed in development.
- On dev, report the fix rate separately for items with and without a twin. The twinned slice measures whether the taught mechanism transfers. The holdout stays untouched.
