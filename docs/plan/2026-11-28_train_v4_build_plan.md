# Plan: the next 200 training rows (train_200_v4)

**Goal.** A 200-row set that fixes more than it breaks, on the natural BFCL mix as well as on the 70/30 test set.
**Bar.** 74% of the natural score is base-right items, so fixes must be **≥ 2.9 x breaks** (fix rate f, break rate b). Target f ≥ 20%, b ≤ 5% (about +1.4 natural points).
The pilot reached f 19%, b 17%.
**Sources.** [lit] = paper in [references](../methodology/references.md); [pilot] = the pilot-200 v2 regression analysis
(`docs/pages/2026-11-28_pilot200v2_regression.html`, summary in [02](../methodology/02_training_data.md)); [data] = the 2,123 thinking-on labels (530 wrong / 1,593 right).

## 1. What the 200 rows look like

| slot | rows | targeted / anchor | what the rows are |
|---|---|---|---|
| live_multiple | 49 | 33 / 16 | pick the right tool among several, values only from the request; includes the contrastive siblings of the near-miss abstain rows |
| live_irrelevance | 31 | 16 / 15 | abstain, in thirds: off-topic / near miss / missing required value (ask); short, messy, sometimes non-English requests, several tools |
| memory_kv (W / R / U) | 28 | 28 / 0 | as in v2/v3: write, retrieve, unknown |
| multi_turn_base | 20 | 19 / 1 | **new** tasks with dependent chains; turns with 1 / 2 / 3+ calls = 64 / 21 / 14% |
| simple_python | 15 | 7 / 8 | one call, all values stated |
| parallel_multiple | 13 | 10 / 3 | independent calls batched in one step |
| live_simple | 12 | 8 / 4 | one call, live-style request |
| irrelevance | 11 | 7 / 4 | abstain, same thirds as live_irrelevance |
| parallel | 10 | 6 / 4 | independent calls batched |
| multiple | 7 | 3 / 4 | pick one tool among several |
| live_parallel, live_parallel_multiple, live_relevance | 4 | 3 / 1 | |
| **total** | **200** | **140 / 60** | about 160 reused v2/v3 tasks that pass the filters + about 40 new tasks; **every thought redone** (section 2) |

Recompute after the seed labels: they move rows towards live_multiple and live_irrelevance.

**Three kinds of row the pilot did not have:**

```text
near miss (no call)     tools: psychology.color_representation(color, context)  "symbolism of a colour in personality psychology"
                        user:  What does the colour purple represent in computer vision?
                        model: (thinks: the tool is about psychology, the question is about computer vision -> it does not answer it)  no call

missing value (ask)     tools: list_directory_contents(dir_path*)
                        user:  list the files in the directory
                        model: Which directory should I list?            (no call, no dir_path="")

dependent chain         user:  convert 20,000 RMB to USD and set that as my budget limit
                        step 1: [compute_exchange_rate(base_currency="RMB", target_currency="USD", value=20000.0)]
                        step 2: [set_budget_limit(access_token="abc123xyz", budget_limit=2857.14)]   (needs step 1's result, so not batched)
```

## 2. Design choices

| # | choice | value | reason | source |
|---|---|---|---|---|
| 1 | size | 200, nested in 500 and 1,000 (same mix) | small curated sets transfer narrow skills; nesting gives a size curve without changing the mix | [lit] LIMA, s1K, LIMO |
| 2 | targeted / anchor | 140 / 60 | rows aimed at failures, plus rows that rehearse what the base already does | [lit] LLM2LLM, s1K; rehearsal: Dong et al. 2024 |
| 3 | how targeted rows are split | half by pool wrong count, half by natural wrong share | the count alone gives memory 26% of rows, but memory is 14% of the natural gain; live_multiple is 31% | [data] |
| 4 | how anchor rows are split | by each category's base-right natural share | breaks cost about 3x more than fixes in the headline; live_multiple + live_irrelevance hold 50% of it | [lit] rehearsal; [data] |
| 5 | **thought source** | the student first: the base model (thinking on) solves the task, up to 3 samples at T 0.7 (stop at the first one the checker passes); teacher only where it fails; all anchors are student rows. **Run locally** with `src/llm/mac_server.py` (the bnb weights, NF4 → fp16 on MPS), not the QAT GGUF | training on the model's own outputs keeps its reasoning style and reduces forgetting; the pilot's teacher thoughts replaced the student's reasoning. Local bnb matches Kaggle: 98.8% label agreement, median length 1.05x. QAT is a different checkpoint: 95.2% agreement, length 0.82x, abstain thoughts 2.4-3.6x longer (`results/local/think_source_check_2026-11-28/`) | [lit] RFT (Yuan et al. 2023), STaR, SDFT (Yang et al. 2024), self-synthesized rehearsal (Huang et al. 2024); [pilot]; [data] |
| 6 | **thought length** | per category, median within **0.7-1.3x the base model's own** (single-turn base: about 290-500 tokens); cap **512 tokens per turn**; teacher thoughts not compressed | pilot thoughts had a median of 25 words; the adapter's output fell to 0.25-0.33x the base's, and 35% of items only thinking solves broke (9% of the others); small students learn best from reasoning near their own length, neither long nor terse | [lit] Li et al. 2025 (cap and matching length); [pilot] (floor) |
| 7 | filler thoughts | none ("The request is clear; I answer directly." removed; such steps get a student thought or no loss) | 51 pilot steps, 45 of them in multi-turn, taught the model to skip reasoning | [pilot] |
| 8 | abstain mix | 1/3 off-topic, 1/3 near miss, 1/3 missing value → ask | all 51 pilot abstain rows were off-topic; the broken test items were near misses; 25 of the pilot's 96 breaks | [lit] When2Call, Hammer; [pilot] |
| 9 | near-miss share | ≈ 28% of abstain rows with ≥ 30% word overlap with the tool (pilot 4%, v3 10%) | matches the test | [pilot] |
| 10 | contrastive siblings | each near miss has a sibling row with the same tool and a request it answers | teaches the boundary, not the topic | [lit] contrast sets (Gardner et al. 2020) |
| 11 | dependent calls | separate steps; the thought names the dependency; batching only for independent calls | the pilot batched dependent calls and cut chains short: 18 multi-turn breaks | [pilot] |
| 12 | multi-turn tasks | new, not only reused; calls per turn as in the test | v4 had 0 new; reused rows batch (46 of 102 in v3) | [pilot]; [data] |
| 13 | argument values | only from the request or an earlier tool result; reject `""`, placeholder URLs, unstated required values | the adapter invented `api_key=""`, `language="en"`, last year's dates | [lit] APIGen semantic check; [pilot] |
| 14 | reuse | v2/v3 tasks reused if they pass rules 7, 11 and 13 and the abstain mix; their thoughts are redone by rule 5 | the reused rows have the same problems as the pilot | [lit] APIGen-style verified reuse; [pilot] |
| 15 | tasks and checks | new functions and personas; a checker per task; leak check vs. BFCL V4 + test + dev | protects against leakage; only verified rows are kept | [lit] APIGen, ToolACE, STaR |
| 16 | think vs. call | same tasks, same final calls; `call` drops the thought | isolates the effect of the reasoning | [lit] Distilling Step-by-Step |
| 17 | recipe | QLoRA r16, lr 1e-4, 2 epochs, 8,192 tokens, fixed | not studied; epochs only changed on dev | [lit] Dodge et al. 2020 |

Each row records `origin`, `role`, `thought_source` (student / teacher), `teacher`; the dataset README reports the shares.

## 3. Gate before 500 / 1,000

Train `train200v4-think` and `placebo200-think`, and evaluate both on the **dev split** (never the test set). Go on only if:

- breaks ≤ 6% of dev right items and ≤ placebo + 3 points;
- fixes ≥ 3 x breaks;
- at most 1 broken abstain item; no net loss in multi-turn;
- the adapter's median output on single-turn items is ≥ 0.7x the base's.

If a gate fails, change the data (more near misses, more student thoughts, more targeted rows), never the test set. Allow at most two rounds.

## 4. The process, in plain terms

For each of the 200 tasks:

1. **Claude Code writes or picks the task** and its checking program. 163 tasks are reused from v2/v3 (already checked and leak-checked);
   37 are new (`src/traingen/tasks_v4/new_*.py`): 13 ask, 8 near-miss, 8 contrastive siblings, 8 value-dependent chains.
   The split comes from `uv run python -m src.traingen.select_v4` → `data/train/tasks_v4/plan.json`.
2. **The base model answers it on the Mac** (bnb weights, `src/llm/mac_server.py`, thinking on): up to 3 samples at temperature 0.7
   (memory: 1, the base solves ~10% of memory items). Stop at the first sample the checker accepts, and keep its answer **and its own thought**.
   An empty reply on a "no tool fits" task counts as a correct abstention (BFCL scores it right, and it is what the base does).
3. **If all samples fail, a teacher answers**: DeepSeek (3 tries), then Kimi (3 tries), checked the same way.
4. **Rows are rendered** into `sft_call.jsonl` + `sft_think.jsonl`: no thought compression, no filler; a step where the model did not think gets no thought.
5. **Train and check on Kaggle**: 200 rows + placebo, dev-split gate (section 3), then 500 / 1,000.

| what | where | command | time |
|---|---|---|---|
| label the 1,623 live seeds (bigger dev split, final quotas) | Kaggle | pushed 2026-11-28: https://www.kaggle.com/code/langzhelu/cs682-label-think-seeds | ~4 h |
| student server | Mac | `TORCHDYNAMO_DISABLE=1 .venv-bnb/bin/python -I src/llm/mac_server.py 8202 none 32768 1` | starts in ~1 min |
| validate tasks | Mac | `TRAINGEN_SET=v4 uv run python -m src.traingen.validate_tasks` | minutes |
| solve all tasks (resumable) | Mac + DeepSeek/Kimi API | `TRAINGEN_SET=v4 uv run python -m src.traingen.run_v2 run --workers 3` | ~4-6 h |
| render | Mac | `TRAINGEN_SET=v4 uv run python -m src.traingen.run_v2 render` | minutes |
| train 200 + placebo, dev eval | Kaggle | train notebook `TRAIN_SIZE=200`; eval notebook on the dev split | ~3-4 h |

`.venv-bnb` (git-ignored) = `uv venv .venv-bnb --python 3.12 && uv pip install --python .venv-bnb/bin/python torch transformers==5.23.0 bitsandbytes==0.50.2 accelerate`.

**Open point: teacher thoughts are short by nature.** DeepSeek V4.1 Flash writes ~20-35-word thoughts even uncompressed
("We need answer with function call only. Need invoke ..."). Teacher rows therefore stay below the length floor (rule 6).
After the run, count the teacher share per category. If it is large, let the student write the thought for those rows
(STaR rationalization: the student sees the accepted calls as a hint and its thought is kept only if its own answer matches).

## 5. Status (2026-11-28)

- [x] Seeds labelling pushed to Kaggle.
- [x] `select_v4.py` (quotas, reuse pick, new-task list), `tasks_v4` package, `TRAINGEN_SET=v4` (student first, then teachers),
      checker rules: ask verifier, batched dependent calls (multi-turn); validation: 163 reused tasks, 0 errors, 0 leaks.
- [x] Smoke test (3 tasks): the multi-turn task passed on the student's first sample with its own 65-334-word thoughts.
- [x] 37 new tasks written (`tasks_v4/new_lib.py`, `new_a.py` 8 siblings, `new_b.py` 8 near misses + 13 ask, `new_c.py` 8 chains);
      all 200 tasks validate: counts = quotas, 0 errors, 0 leaks, no 8-gram overlap with v2/v3 (one tool renamed after a parameter-set leak).
- [x] Render for v4: no compression, no filler; rows carry `origin`, `slot`, `kind`, `thought_source`.
- [x] Solve run, 163 reused tasks: all accepted. New tasks: running (`logs/run_new.log`). 10 ask tasks were wrongly rejected
      ("Please provide X." has no '?'); `verify_ask` fixed, retry queued (`logs/run_ask_retry.log`).
- [!] **Finding (2026-11-28):** 85% of the rows are solved by the student on its first sample, and 88% of the targets are the
      student's own outputs. This set is mostly self-distillation, and it guards against regressions more than it teaches.
      The follow-up design is in `docs/methodology/06_training_data_from_failures.md`: tasks per failure type, a
      difficulty filter (base passes ≤ 2/4), teacher-written targets for all 140 targeted rows, and 60 anchors taken from this run.
      Failure statistics: `docs/methodology/01b_test_set_failure_analysis.md`. Recommended test set: `docs/methodology/01_test_set.md`.
- [ ] Render, audit (thought length vs. the base, teacher share per category), publish, train, gate.
- [ ] Re-run `select_v4` when the seed labels arrive; adjust the few rows that move.
