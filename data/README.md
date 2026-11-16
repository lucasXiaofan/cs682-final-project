# data/: every dataset in one place

```
data/
  bfcl_v4/                      # BFCL V4 (copied from the bfcl-eval package; the official harness reads its own identical copy)
    BFCL_v4_<category>.json       QUESTIONS (what the model sees): simple_python, multiple, parallel, parallel_multiple,
                                  irrelevance, multi_turn_base, memory, live_* (6 live single-turn categories)
    possible_answer/              GROUND TRUTH (what counts as correct), same file names; irrelevance has none (correct = no call)
    memory_prereq_conversation/   past sessions replayed to fill the memory before memory questions (one file per scenario)
    multi_turn_func_doc/          tool/API definitions: file system, Twitter, ... and memory_kv / memory_vector / memory_rec_sum
  bfcl_v3_single_turn/          # V3 Python single-turn files + answers; what the Kaggle baseline ran on; has dataset-metadata.json
  kaggle_test_candidates/       # public Kaggle `langzhelu/cs682-bfcl-v4-test-candidates`: build.py -> out/ (fixed multi-turn 100 +
                                  memory 155 test, 1,868 single-turn candidates, 1,623 live training-seed items); README.md = Kaggle description
  eval_sets/                    # our fixed evaluation id lists, e.g. eval_ids_single_turn_500.json
  kaggle_dataset/               # what we publish on Kaggle (public `langzhelu/cs682-bfcl-v3-v4`): build.py -> cs682_bfcl_v3_v4.json
                                  = V3 single-turn (5 categories) + V4 multi_turn_base + memory, with answers, prereq sessions, tool docs
```
All files are JSON-lines (one case per line). A case's `id` links the question file to its ground-truth file.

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
