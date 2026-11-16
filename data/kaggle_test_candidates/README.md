# CS682 BFCL V4: test candidates and training-seed pool (Gemma 4 E2B distillation)

This dataset splits BFCL V4 into two sides so that the test set and the training data never overlap:
- the **test side**: a **fixed** multi-turn + memory test set, plus single-turn **candidates**;
- the **training-seed side**: items that may be turned into abstract *structure cards*. A teacher LLM uses the cards to write **new** training trajectories. We never train on the text of these items.

All items are copied unchanged from the Berkeley Function Calling Leaderboard (gorilla-llm, `bfcl-eval` 2026.3.23, Apache 2.0). We only add selection, labels and metadata. The split is deterministic (seed 0) and was built by `data/kaggle_test_candidates/build.py` in the CS682 final-project repo.

## Files
| File | Status | Contents |
|---|---|---|
| `test_fixed_multi_turn_memory.json` | **FIXED** | `multi_turn_base` 100 + `memory_kv` 155 items, with ground truth, base-model label, memory prerequisite conversations and multi-turn tool docs |
| `test_candidates_single_turn.json` | **CANDIDATES** | 1,868 single-turn items. The final test items are picked from these after labelling with the 4-bit base model |
| `train_seed_pool.json` | **SEED POOL** | 1,623 live single-turn items, used only to build structure cards for teacher-written training data |
| `excluded_from_seeding.json` | rule | the 100 unselected `multi_turn_base` ids, which can be neither test items nor seeds |
| `manifest.json` | | fixed test ids, all counts, base-failure statistics, sha256 of every source file |

## 1. Fixed test ids (do not change)
Listed in `manifest.json -> fixed_test_ids`. Labels come from `unsloth/gemma-4-E2B-it-unsloth-bnb-4bit` (4-bit, greedy, thinking off), scored with the official `bfcl-eval` checker.

| Category | Items | Base right | Base wrong | How selected |
|---|---|---|---|---|
| multi_turn_base | 100 of 200 | 19 | 81 | all 19 base-right + 81 base-wrong, spread across API-class combinations; all 8 API classes covered |
| memory_kv | 155 of 155 | 23 | 132 | all (5 scenarios: student 50, customer 30, healthcare 25, finance 25, notetaker 25) |

## 2. Single-turn test candidates (final pick pending)
| Category | Candidates | Source | Base label |
|---|---|---|---|
| simple_python | 400 | non-live (all) | bf16, in-house scorer (provisional) |
| multiple | 200 | non-live (all) | bf16 (provisional) |
| parallel | 200 | non-live (all) | bf16 (provisional) |
| parallel_multiple | 200 | non-live (all) | bf16 (provisional) |
| irrelevance | 240 | non-live (all) | bf16 (provisional) |
| live_simple | 100 of 258 | live, random reserve | none yet |
| live_multiple | 300 of 1,053 | live, random reserve | none yet |
| live_parallel | 8 of 16 | live, random reserve | none yet |
| live_parallel_multiple | 12 of 24 | live, random reserve | none yet |
| live_irrelevance | 200 of 884 | live, random reserve | none yet |
| live_relevance | 8 of 16 | live, random reserve | none yet |
| **total** | **1,868** | | |

The live reserve was drawn at random **before** any label existed, so it is unbiased. Final step: label all candidates with the 4-bit base model and the official checker, then pick per category up to 80% base-wrong items and fill the rest with base-right items.

### How hard is non-live single-turn for Gemma 4 E2B? (bf16 baseline)
| Category | Wrong | of which format errors | Wrong excluding format | Remaining failure types |
|---|---|---|---|---|
| simple_python | 35 / 400 | 11 | 24 | wrong/missing parameter 24 |
| multiple | 24 / 200 | 8 | 16 | parameter 13, wrong function 2, call count 1 |
| parallel | 70 / 200 | 54 | 16 | call count 10, parameter 6 |
| parallel_multiple | 103 / 200 | 74 | 29 | parameter 14, call count 8, wrong function 7 |
| irrelevance | 80 / 240 | 12 | 68 | made a call although none applies 68 |
| **total** | **312 / 1,240** | **159** | **153** | |

About half the non-live failures are output-format errors, which fine-tuning should fix quickly. Only 153 failures need real tool-use skill, and 68 of those are in irrelevance. That is why the live reserve is in the candidate pool: live items use real, longer, messier user functions, which should be the harder single-turn signal. This is still to be confirmed by the 4-bit label run.

## 3. What is left for making training trajectories
| Pool | Items | How it is used |
|---|---|---|
| live_simple | 158 | seeds |
| live_multiple | 753 | seeds |
| live_parallel | 8 | seeds (up to 5 new items per seed) |
| live_parallel_multiple | 12 | seeds (up to 5 new items per seed) |
| live_irrelevance | 684 | seeds |
| live_relevance | 8 | seeds |
| **total single-turn seeds** | **1,623** | label with the base model and keep the failures; a teacher writes ~600 new single-turn trajectories from structure cards |
| multi-turn / memory | 0 items | no item can be a seed: all BFCL multi-turn tasks share the same 8 API classes, and the variants copy the base tasks. The ~400 multi-turn and memory training trajectories come from the base model's **failure types** and use new environments and personas |

**Rules:** a teacher sees only a structure card (category, number of tools and calls, parameter types, base failure type) and never BFCL text. Training data is decontaminated against **all** of BFCL V4: function names, parameter-name sets, query 8-grams and memory facts. No checkpoint or hyperparameter choice is made on the test side.

## Citation
Patil et al., *The Berkeley Function Calling Leaderboard (BFCL): From Tool Use to Agentic Evaluation of Large Language Models*, ICML 2025. Data under Apache 2.0 from https://github.com/ShishirPatil/gorilla.
