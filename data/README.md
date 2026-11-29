# data/

## Start here: the latest versions

| what | CSV (one row per item, easy to scan) | JSON (full details) | README |
|---|---|---|---|
| **final eval set** (frozen 2026-11-29, 613 items, run once per candidate model) | `eval/eval_set_v1.csv` | `eval/eval_set_v1.json` → `items[id]` | [eval/README.md](eval/README.md) |
| **quick dev set** (frozen 2026-11-29, 181 items, ~1 h on Kaggle) | `eval/dev_v1.csv` | `eval/dev_v1.json` → `items[id]` | [eval/README.md](eval/README.md) |
| labelled pool (3,746 BFCL items both sets were drawn from) | `eval/pool_v0.csv` | `eval/pool_v0.json` → `items[id]` | [eval/README.md](eval/README.md) |
| **train set** (training tasks + base/teacher results) | `train/train_set_v0.csv` | `train/train_set_v0.json` → `items[train_id]` | [train/README_train_set.md](train/README_train_set.md) |

- The sets are linked by ids:
  - `train_twin_ids` in the pool CSV are keys of `train/train_set_v0.json` `items`;
  - `twin_of` in the train CSV is an `id` of `eval/pool_v0.json` `items`.
- New training tasks are written only from pool items assigned `train_source` in `eval/assignment_v1.json`, never from the eval or dev set.
- The eval and dev sets are frozen. The pool and the train set only grow.

## Folder status

| folder | status | what |
|---|---|---|
| `eval/` | **latest** | final eval set v1, dev set v1, the labelled pool v0, the split assignment; `runs/` = id lists of the teacher runs |
| `train/train_set_v0.*`, `train/twins_v0/` | **latest** | train set v0 and the twin tasks + every attempt behind it |
| `train/train_200_v4/`, `train/tasks_v4/`, `train/composition_v4.json` | **latest**, input | the v4 student-first 200 rows (also listed in train_set_v0) |
| `train/placebo_200/` | **latest**, control | 200 rows unrelated to tool calling, for the placebo adapter |
| `train/pilot_200_v2/` | baseline | the pilot adapter's training data, kept to re-run the pilot ([06](../docs/methodology/06_training_data_from_failures.md)) |
| `bfcl_v4/` | source | BFCL V4 questions + ground truth (copy of the bfcl-eval package data) |
| `kaggle_test_candidates/` | source | the public Kaggle candidate pool the eval set is labelled from (`build.py` → `out/`) |
| `eval_sets/` | input | id lists the Kaggle notebooks run: `label_think_*.json` (labelling runs), `eval_ids_v4_1003_w70.json` (the 70/30 set the pilot was scored on) |
| `archive/` | superseded | V3 data, the old Kaggle dataset, pilot v1, the v3 800 rows, tasks v2/v3, old id lists. Kept for the old reports; code that still reads them finds them there |

## Where the ground truth is and how each category is graded
| Category | Question file | Ground truth (`possible_answer/`) | How the model is graded |
|---|---|---|---|
| simple_python, multiple, parallel, parallel_multiple | `BFCL_v4_<c>.json`: `question` + `function` (schemas) | `{"triangle_properties.get": {"side1": [5], "get_area": ["", true]}}`: per parameter a LIST of accepted values (`""` = optional) | Parse the model's call(s); same function name, every required parameter present with an accepted value, no extra parameters, same number of calls. Nothing is executed. |
| irrelevance | same | none | Correct only if the model makes NO call. |
| multi_turn_base | several user turns + tool classes (file system, ...) | `ground_truth`: per turn, the list of calls a correct agent makes, e.g. `["cd(folder='document')", "mkdir(dir_name='temp')", ...]` | The model's calls are EXECUTED in a simulated environment, and the resulting state (files, posts, ...) and the execution results are compared with executing the ground-truth calls. Different calls reaching the same state still pass. |
| memory (kv / vector / rec_sum) | one question; memory is filled first by replaying `memory_prereq_conversation/` | `ground_truth`: list of accepted answer strings (+ `source`, the sentence that contains it), e.g. `["strawberry matcha"]` | The final answer must contain one accepted string (lowercase, punctuation stripped, whole-word match). No LLM judge. |

### What "memory backend" means
The same 155 memory questions and the same past conversations are run with three different memory systems the model can use through tool calls:
- `memory_kv`: key-value store; the model writes `(key, value)` and finds keys with keyword (BM25) search.
- `memory_vector`: facts stored as embeddings; search by similarity (all-MiniLM-L6-v2 + FAISS).
- `memory_rec_sum`: one running text summary (max 10,000 chars) the model keeps rewriting; no search at all.
So "465 memory cases" = 155 questions x 3 backends. We have only run `memory_kv` so far.
