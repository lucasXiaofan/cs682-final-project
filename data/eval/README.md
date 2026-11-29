# data/eval: the final eval set, the quick dev set and the labelled pool

| file | what |
|---|---|
| **`eval_set_v1.csv` / `.json`** | **final eval set**, frozen 2026-11-29, 613 items. Run once per candidate model (final adapter, placebo, ablations). Never inspect its items or write training tasks from them |
| **`dev_v1.csv` / `.json`** | **quick dev set**, frozen 2026-11-29, 181 items. A sanity check after each training change (~1 h on Kaggle); rerun freely, but do not write training tasks from it |
| `pool_v0.csv` / `.json` | the labelled pool both were drawn from: 3,746 BFCL items with base label, error type, teacher result and twins (was `eval_set_v0`) |
| `assignment_v1.json` | every pool id → `eval_set_v1` / `dev_v1` / `train_source` (write new training tasks only from these) / `held_back` (a sibling of an eval or dev item: unused) |
| `runs/` | id lists of the teacher runs on the pool |

Design and reasons: [docs/methodology/01_test_set.md](../../docs/methodology/01_test_set.md). Build: `uv run python -m src.scripts.build_final_eval` (refuses to overwrite the frozen sets). The old 755-item `dev_v0` is in `data/archive/eval_sets/`.

## Composition

| set | single-turn W/R | relevance W/R | multi-turn W/R | memory W/R | total |
|---|---:|---:|---:|---:|---:|
| `eval_set_v1` | 150 / 150 | 99 / 100 | 46 / 20 | 38 / 10 (healthcare, finance) | 613 |
| `dev_v1` | 40 / 40 | 30 / 30 | 11 / 5 | 24 / 1 (notetaker) | 181 |

W/R = the base gets it wrong / right: bnb-4bit Gemma 4 E2B, thinking on, greedy, `bfcl-eval` 2026.3.23. That is the label of the existing Kaggle runs; no new labelling was done.
- The eval set holds no item that was read one by one (docs, case pages, twins) and none of their family members.
- Neither set has a training twin.

## Run and score

| step | how |
|---|---|
| run | Kaggle notebook `kaggle/notebooks/cs682_eval_eval_set_v1_think.ipynb` or `cs682_eval_dev_v1_think.ipynb`. The ids are embedded, so you only attach the adapter |
| score | `uv run python -m src.scripts.score_eval_run per_case.jsonl --set eval_set_v1 --placebo <placebo per_case.jsonl>` |

Never report the raw accuracy on these sets: they are 50/50-ish by design. Report instead:
- `f`: fixed / base-wrong;
- `b`: broke / base-right;
- `d`: natural-weighted change;
- the gaps to the placebo.

## CSV columns (eval_set_v1, dev_v1)

Rows: wrong items first, grouped by `error_type` from common to rare, then right items.

| column | values |
|---|---|
| `id` | BFCL id; key in the JSON's `items` (full question, schemas, gold, base answer, teacher answer) |
| `capability` | `single_turn` / `relevance` / `multi_turn` / `memory` |
| `base_think` | `right` / `wrong`: the stratum |
| `base_nothink` | same model with thinking off; blank = not labelled. `wrong` + `right` here marks a boundary item |
| `error_type` | failure type of a wrong item ([01b](../../docs/methodology/01b_test_set_failure_analysis.md)) |
| `teacher` | `deepseek` / `kimi` solved it, `failed` (neither did), `kimi_skipped` (DeepSeek failed, Kimi not run), `not_run` (base-right) |

The JSON is also the Kaggle test-id file: `name` + `ids` = {category: [{bfcl_id, label}]}. It also records:
- `natural_base_accuracy`, used for `d`;
- the rule, seed and pool sha256;
- `memory_prereqs` for its scenarios.

## pool_v0 columns

These are the columns above minus `capability`, plus `train_twin_ids`: the training twins of the item, `;`-separated. Each one is a key of `data/train/train_set_v0.json` → `items`.

Twins are written from `train_source` items only (`assignment_v1.json`).
