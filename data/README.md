# data/

## Local outputs

Kaggle downloads and raw experiment outputs live in `data/results/` and are ignored by Git. Generation logs live in `data/logs/`. In frozen metadata and historical notes, paths starting with `results/` or `logs/` refer to these directories under `data/`. The original split files and traces are preserved.

## Start here: the latest versions

| what | CSV (one row per item, easy to scan) | JSON (full details) | README |
|---|---|---|---|
| **final eval set** (frozen 2026-11-29, 613 items, run once per candidate model) | `eval/eval_set_v1.csv` | `eval/eval_set_v1.json` → `items[id]` | [eval/README.md](eval/README.md) |
| **quick dev set** (frozen 2026-11-29, 181 items, ~1 h on Kaggle) | `eval/dev_v1.csv` | `eval/dev_v1.json` → `items[id]` | [eval/README.md](eval/README.md) |
| labelled pool (3,746 BFCL items both sets were drawn from) | `eval/pool_v0.csv` | `eval/pool_v0.json` → `items[id]` | [eval/README.md](eval/README.md) |
| **twin table** (training twins + base/teacher results; grows per batch) | `train/twins.csv` | `train/twins.json` → `items[train_id]` | [train/README.md](train/README.md) |

- The sets are linked by ids:
  - `twin_of` in `train/twins.csv` is an `id` of `eval/pool_v0.json` `items` (`train_twin_ids` in the pool CSV point to the archived twins_v0).
- New training tasks are written only from pool items assigned `train_source` in `eval/assignment_v1.json`, never from the eval or dev set.
- The eval and dev sets are frozen. The pool and the train set only grow.

## Folder status

| folder | status | what |
|---|---|---|
| `eval/` | **latest** | final eval set v1, dev set v1, the labelled pool v0, the split assignment; `runs/` = id lists of the teacher runs |
| `train/twins.*`, `train/twins_v1/` | **latest** | the twin table and the run files behind it |
| `train/mtapps_v1/`, `train/sft_mtapps105_deepseek_med*` | E9 diagnostic | multi-turn tasks on renamed copies of 4 BFCL apps (`src/traingen/mtapps.py`): `tasks.jsonl` (written, `valid`/`why`), `teach.jsonl` (DeepSeek solves), `costs.jsonl`; the packaged 105-row set + manifest. Not part of the twin table |
| `eval/mt_apps_v1.json` | E9 suite | the 82 eval_set_v1 + dev_v1 multi_turn_base ids, grouped trained / held-out / mixed apps |
| `eval/mt_apps_v1_rest.json` | E9 resume | the 36 of those 82 that M4's first eval did not reach in its time budget (same labels and groups) |
| `train/placebo_200/` | **latest**, control | 200 rows unrelated to tool calling, for the placebo adapter |
| `bfcl_v4/` | source | BFCL V4 questions + ground truth (copy of the bfcl-eval package data) |
| `kaggle_test_candidates/` | source | the public Kaggle candidate pool the eval set is labelled from (`build.py` → `out/`) |
| `eval_sets/` | input | id lists the Kaggle notebooks run: `label_think_*.json` (labelling runs), `eval_ids_v4_1003_w70.json` (the 70/30 set the pilot was scored on) |
| `archive/` | superseded | V3 data, the old Kaggle dataset, pilot v1, the v3 800 rows, tasks v2/v3/v4, the v4 200 rows, pilot_200_v2 (the pilot adapter's training data), twins_v0 and train_set_v0, old id lists. Kept for the old reports; code that still reads them finds them there |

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
