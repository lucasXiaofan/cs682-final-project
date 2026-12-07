# 2026-11-28: re-label the test set with the bnb-4bit base (thinking on), rebuild 200 + 800 training data, one train notebook for 4 fine-tunes

**Goal (4 deliverables):** (1) a new frozen test set where the bnb-4bit base model, **thinking on**, greedy, is 70% wrong / 30% right;
(2) a 200-row and (3) an 800-row training set with the same distribution, reusing old rows where they fit;
(4) one Kaggle training notebook that covers all 4 fine-tunes: {200, 1000} x {think, call}.

**Update (later on 2026-11-28):** the methodology changes were adopted (dev split, 70% targeted / 30% anchor rows, nested 200/500/1000, placebo, natural accuracy, seed repeat). Where this file differs, [methodology/05_updated_design.md](../methodology/05_updated_design.md) wins.

**Decisions (user, 2026-11-28):**
- Labels come from **thinking-on** runs only: *right* = right with thinking on, *wrong* = wrong with thinking on (thinking scores higher, so it is the harder baseline).
- Label the **current 2,123 candidates** first. Only if they give **< 700 wrong**, also label the live seed pool.
- **Reuse** old training rows (pilot_200_v2, train_800_v3) when their category matches a wrong-category quota. Say clearly which rows are reused and which are new. Teacher budget: **≤ $6**.

## 0. Why: the current test set is not 30% for the model we actually train

The labels of `eval_ids_v4_1003_w70.json` (Kaggle `langzhelu/cs682-bfcl-v4-test-w70-1003`) came from
`unsloth/gemma-4-E2B-it-qat-GGUF` (Q4, Unsloth Studio, thinking off). Every Kaggle run uses
`unsloth/gemma-4-E2B-it-unsloth-bnb-4bit`, and that model is stronger. Base-model runs on Kaggle, 2026-11-27, greedy, no adapter:

| run | thinking | accuracy | on QAT-wrong items (702) | on QAT-right items (301) | time on 2x T4 | output |
|---|---|---|---|---|---|---|
| `cs682-eval-base-nothink` | off | **45.3%** | 24.8% | 93.0% | 2.1 h | `results/kaggle/cs682-eval-base-nothink/` |
| `cs682-eval-base-think` | on | **56.1%** | 42.3% | 88.4% | 7.3 h | `results/kaggle/cs682-eval-base-think/` |

The fine-tuned `pilot200v2-think-qlora-r16-ep2` scored 55.0% with thinking on, which is **below** the base model's 56.1%.
We cannot measure fine-tuning gains on this set, so we have to rebuild it. (A cross-table of both modes per category is in the git history of this file.)

**Model check (done 2026-11-28):** `unsloth/gemma-4-E2B-it-unsloth-bnb-4bit` is downloaded to
`~/.cache/huggingface/hub/models--unsloth--gemma-4-E2B-it-unsloth-bnb-4bit/snapshots/0ae102ac…` (7.6 GB). All 12 files
have the same byte sizes as the Kaggle model `langzhelu/gemma-4-e2b-it-unsloth-bnb-4bit` v1, so the Kaggle runs already use this
exact model. bitsandbytes 4-bit does not run on Apple Silicon, so the laptop copy is only for tokenizer and token-count checks.

**Dataset check (done 2026-11-28):** `langzhelu/cs682-bfcl-v4-test-candidates` is byte-identical to the local
`data/kaggle_test_candidates/out/` (sha256 of all 6 files match). It has 1,868 single-turn candidates + 100 multi_turn_base + 155 memory_kv
= 2,123 items, plus a 1,623-item live seed pool.

## 1. Thinking-on labels, then the new test set

**Reuse:** 1,003 of the 2,123 candidates were already run with thinking on (`cs682-eval-base-think`, same notebook, same model, greedy).
440 of them are wrong. Only the other **1,120** (all single-turn) still need a run.

**Projection:** the per-category wrong rates (thinking on) by QAT label give about **105** more wrong among the 1,120, so about **545 / 2,123**.
That is below 700, so the seed pool will most likely be needed. At the same rates, its 1,623 live items should add about 250 to 300 wrong (live_multiple and live_irrelevance mostly).

### Steps
- **1a. Candidates (running).** `src/scripts/make_label_ids.py candidates` → `data/eval_sets/label_think_candidates.json` (1,120 ids).
  Notebook `cs682_label_think_candidates.ipynb` (from `kaggle/notebooks/build.py`: `base_eval(True)` with the id list written into
  the notebook, so no dataset upload is needed) was pushed 2026-11-28 as
  https://www.kaggle.com/code/langzhelu/cs682-label-think-candidates. Estimated ~4.1 GPU-h, about 2 to 2.5 h on 2x T4.
- **1b. Count.** Merge `per_case.jsonl` from 1a with `cs682-eval-base-think`. If wrong ≥ 700, skip 1c.
- **1c. Seed pool (only if < 700).** `make_label_ids.py seeds` → `cs682-label-think-seeds` (1,623 ids, ~7.7 GPU-h, about 4 h on 2x T4).
  Every seed that ends up in the test set is removed from the seed pool used by `src/traingen/gen_single.py`.
- **1d. Freeze.** `src/scripts/build_test_set_bnb.py` writes `data/eval_sets/eval_ids_v4_bnb_w70.json` (same schema as
  `eval_ids_v4_1003_w70.json`, with `label_model = unsloth/gemma-4-E2B-it-unsloth-bnb-4bit`, thinking on, greedy, `max_new_tokens` 2048, `bfcl-eval` 2026.3.23).
  Rule: if ≥ 702 wrong, 1,003 = 702 wrong + 301 right. Multi-turn and memory wrong items go in whole. The rest of the wrong
  quota is split across single-turn categories in proportion to each category's wrong count, using the largest-remainder method.
  Right items are split in proportion to each category's right count, and ids are drawn with seed 0.
  If fewer than 702 wrong exist even with the seeds, take all wrong items and set the total to `round(n_wrong / 0.7)`.
- **1e. Acceptance.** (i) From the per-case files, the base model scores exactly 30% on the frozen set with thinking on.
  (ii) Determinism: re-run 100 random frozen items (50 wrong, 50 right) with thinking on; ≥ 98% agree with the stored label.
  (iii) For reference only, also report the thinking-off accuracy on the frozen set (from `cs682-eval-base-nothink` plus a
  thinking-off run on the new items). It will be below 30%.
  (iv) Update `docs/pages/base_model_acceptance.html` (`src.report.acceptance_page`) with a "QAT vs bnb" note.
- **1f. Publish.** New version of `langzhelu/cs682-bfcl-v4-test-w70-1003` with `eval_ids_v4_bnb_w70.json`. Keep the old file
  in the version, because the 2026-11-25/27 runs refer to it. If the total is not 1,003, publish `cs682-bfcl-v4-test-bnb-w70` instead.
- **1g. Failure taxonomy** of the new wrong items with `src/report/failure_taxonomy.py` (thinking-on outputs). It gives the memory W/R/U split
  and the failure-type mix used in step 2.

## 2. Training data: 200 + 800 rows with the same distribution, reuse first

**Quotas.** Shares of the new wrong items per BFCL category (and memory slot W / R_archival / R_core / R_none / U) → 200 quota by
largest remainder. The **800 quota is exactly 4x the 200 quota in every cell**, so 200, 800 and the 1,000 union all have the same
distribution. Written to `data/train/composition_v4.json`.

**Reuse rule.** Candidate rows: all 1,000 accepted rows of `pilot_200_v2` (200) + `train_800_v3` (800). Each was already checked by its
task's verifier, leak-checked against all of BFCL V4, and has both a `call` and a `think` rendering. For each quota cell (category, plus
slot for memory), take old rows up to the cell's 200 + 800 quota, seed 0. Old v2 rows go first into the new 200, the rest into the 800. Additional
check for each reused row: 0 overlap with the new test set (needed now that seed items may be test items: function-name set + query 8-grams).
**Only the cells where old rows run out get new tasks.** Every row in the published files has `"origin": "reused:pilot_200_v2" | "reused:train_800_v3" | "new:v4"`,
and the dataset README has the per-cell table (quota / reused / new).

**Provisional numbers** (wrong counts = the 440 known + the ~105 projected; recomputed after 1d):

| category | wrong | 200 quota | 800 quota | needed | old rows | reused | **new** |
|---|---|---|---|---|---|---|---|
| memory_kv | 140 | 52 | 208 | 260 | 202 | 202 | **58** |
| live_multiple | 93 | 34 | 136 | 170 | 97 | 97 | **73** |
| multi_turn_base | 69 | 25 | 100 | 125 | 127 | 125 | 0 |
| parallel_multiple | 59 | 22 | 88 | 110 | 123 | 110 | 0 |
| irrelevance | 41 | 15 | 60 | 75 | 131 | 75 | 0 |
| live_irrelevance | 36 | 13 | 52 | 65 | 123 | 65 | 0 |
| parallel | 33 | 12 | 48 | 60 | 103 | 60 | 0 |
| simple_python | 28 | 10 | 40 | 50 | 28 | 28 | **22** |
| live_simple | 20 | 7 | 28 | 35 | 34 | 34 | **1** |
| multiple | 13 | 5 | 20 | 25 | 10 | 10 | **15** |
| live_relevance | 7 | 3 | 12 | 15 | 1 | 1 | **14** |
| live_parallel | 3 | 1 | 4 | 5 | 7 | 5 | 0 |
| live_parallel_multiple | 3 | 1 | 4 | 5 | 14 | 5 | 0 |
| **total** | | **200** | **800** | **1,000** | 1,000 | **~817** | **~183** |

Memory reuse also has to match the slot split (W / R / U), so a few more memory rows may be new. If the seed pool is used, live_multiple and
live_irrelevance quotas grow, so expect more new live rows.

**New rows** (same pipeline as v2/v3, `src/traingen/run_v2.py`, `TRAINGEN_SET=v4`):
- **2a. Tasks and checking code (Claude Code agent):** `src/traingen/tasks_v4/` only for the cells with a gap. Each task has its own
  check (expected calls / abstain / end-state check of the environment / memory answer). `validate_tasks` (schema, reference solution, quota)
  and `leakcheck` against all of BFCL V4 and the new test set. No task overlaps with v2/v3.
- **2b. Trajectories:** DeepSeek first, Kimi as fallback. A trajectory is accepted only if the task's check passes. One accepted trajectory gives
  `sft_call.jsonl` (answer only) and `sft_think.jsonl` (teacher reasoning in Gemma's thought channel).
- **Cost:** v2 + v3 cost $1.11 for 1,000 rows, so ~183 new rows ≈ $0.20 to 0.50, and up to ~$1.50 with retries and a larger live gap.
  The run stops if `costs.jsonl` passes **$6**.
- **2c. Checks:** 200 / 800 rows exactly per quota, every row ≤ 8,192 Gemma tokens (laptop tokenizer), 0 overlap with the new test set,
  0 duplicate tasks between 200 and 800. Report page via `src.traingen.report` with the reused/new split.
- **2d. Publish** as public datasets `langzhelu/cs682-train-200-v4` and `langzhelu/cs682-train-800-v4` (`sft_call.jsonl`, `sft_think.jsonl`,
  `tasks.jsonl`, `composition.json`, README with the reuse table). The old datasets stay, marked "built against the QAT test set".

## 3. One training notebook for all 4 fine-tunes

Update `langzhelu/cs682-train-pilot200v2-think` (source: `TRAIN` cells in `kaggle/notebooks/build.py`, pushed with `kaggle/run.sh`):

```python
TRAIN_SIZE = 200        # 200 -> cs682-train-200-v4 only; 1000 -> cs682-train-200-v4 + cs682-train-800-v4 combined
VARIANT    = "think"    # "think" (thought channel, train + eval with thinking on) | "call" (answers only, thinking off)
```

- **3a. Inputs:** both datasets are always attached. `TRAIN_SIZE=1000` concatenates `sft_{VARIANT}.jsonl` from both, asserts
  200 + 800 = 1,000 rows with unique ids, then shuffles with seed 0. Everything else is fixed (LoRA r16, lr 1e-4, 2 epochs, `MAX_LEN=8192`).
- **3b. Naming:** `VARIATION = f"train{TRAIN_SIZE}v4-{VARIANT}-qlora-r16-ep2"` under `langzhelu/cs682-gemma4-e2b-distill`.
- **3c. Eval:** `TEST_FILE` parameter (added 2026-11-28, default still `eval_ids_v4_1003_w70.json`) switches to `eval_ids_v4_bnb_w70.json` once frozen.
  `THINKING=True` for think adapters, `False` for call adapters. Base reference: 30% with thinking on.
- **3d. Time on one T4:** 200 rows took 35 min (peak 11.8 GB). 1,000 rows ≈ 3 h.
- **3e. Kaggle caveat:** keep the title `cs682-train-pilot200v2-think` so the shared URL keeps working. Update the Discord message in `docs/notes/todo-2026-11-23.md`.

## Order and time

| # | step | where | wall time |
|---|---|---|---|
| 1a | thinking-on labels, 1,120 candidates | Kaggle 2x T4 | ~2.5 h (running) |
| 1c | thinking-on labels, 1,623 seeds (if needed) | Kaggle 2x T4 | ~4 h |
| 1d-1g | freeze, accept (determinism run ~1 h), publish, taxonomy | laptop + Kaggle | 2-3 h |
| 2 | quotas, reuse, ~183 new rows, checks, publish | laptop + DeepSeek/Kimi | half a day |
| 3 | train notebook, smoke run (`PILOT_STEPS=20`) | laptop + Kaggle | 1-2 h |
| | 4 fine-tunes + 4 evals | Kaggle (teammates) | train 2 x 35 min + 2 x 3 h; eval 7 h with thinking on |
