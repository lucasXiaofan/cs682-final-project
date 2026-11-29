# Visualization index

Published artifacts for the CS682 Gemma 4 E2B / BFCL V4 project, newest first. All are private claude.ai pages; share one from its Share menu.
Each has a local HTML copy in `docs/` and a command that rebuilds it from the repo.

## 2026-11-28 · BFCL Error Types
**Link:** https://claude.ai/artifact/WGywSzB4QJDX5AEdU9D9F2
**Local:** `docs/2026-11-28_error_types.html` · **Rebuild:** `uv run python -m src.scripts.build_eval_table && uv run python -m src.traingen.twins table && uv run python -m src.report.error_types_page` (data: `data/eval/eval_set_v0.json`, `data/train/twins_v0/`; analysis: [01b](methodology/01b_test_set_failure_analysis.md))

- **Rank.** All 26 error types of the base model (bnb-4bit, thinking on, greedy) over the 530 wrong items of 2,123 labelled, most frequent first. Each bar is split by teacher outcome: DeepSeek solves, Kimi solves, both fail, pending.
- **Per type.**
  - What the type means and the correct behaviour.
  - The rule that detects it.
  - Two real BFCL items: request, tools, the schema line that decides, the base answer, the expected answer with accepted alternatives, the checker message, and whether the teacher solves it.
  - Multi-turn items show the user turn next to the base and gold calls; memory items show the base searches and the accepted answer strings.
- **Training twins.** Up to 2 per type, of the 43 written so far. Each new task carries the same trap. It shows its base pass count (4 samples), a wrong base sample, the expected answer, the teacher result and an excerpt of the teacher's thought (the training target).
- Types with no twin yet are the memory and multi-turn ones (those twins need new environments and personas).

## 2026-11-28 · Pilot-200 v2 Regression
**Link:** https://claude.ai/artifact/AbMGFvxZdUw8vEAKbWGNio
**Local:** `docs/2026-11-28_pilot200v2_regression.html` · **Rebuild:** hand-written page. Numbers come from `results/kaggle/cs682-eval-{base-think,base-nothink,pilot200v2-think}/`, the raw BFCL results of `cs682-eval-base-think` (`kaggle kernels output langzhelu/cs682-eval-base-think`), `data/train/pilot_200_v2/`, `data/train/train_800_v3/` and `data/train/composition_v4.json`

- **Problem.** `pilot200v2-think` scores 55.0% vs the base's 56.1% with thinking on (natural 71.2 vs 73.6): 85 fixes and 96 breaks, McNemar p = 0.46. Three shifts are significant on their own: multi-turn 4 fixes / 18 breaks (31% → 17%, p = 0.004), abstention (`irrelevance` + `live_irrelevance`) 8 / 25 (p = 0.005), `parallel_multiple` 21 / 5 (+16, p = 0.003). The adapter breaks 35% of items that only thinking solves, against 9% of items both modes solve.
- **Cause A: thinking collapse.** The training thoughts have a median of 25 words (compressed to ≤ 90 words; 51 filler steps "The request is clear; I answer directly."). Adapter output tokens fell to 0.25–0.33x the base's on most single-turn categories (e.g. irrelevance 448 → 116).
- **Cause B: easy negatives.** All 51 abstain rows ask off-topic questions (word overlap with the tool ≥ 30%: 4% / 0% in training vs 28% in the test). The broken test items are near misses, where the adapter calls the on-topic tool and invents values (`""`, `"en"`, last year's dates).
- **Cause C: batching dependent calls.** 87 of 200 rows have a multi-call step. In multi-turn, the adapter batches dependent calls (`set_budget_limit(budget_limit=)`) and stops chains early. This helps `parallel_multiple` and hurts `multi_turn_base`.
- **v4 plan.** Fixes the measurement (placebo, natural accuracy, dev split), but not the rows: 825 of 1,000 rows are reused, and the v3 rows have the same issues (thought median 25 words, 179 filler steps, 9.9% near-miss abstains, 46/102 multi-turn rows batched). There are 0 new irrelevance or multi-turn rows.
- **Fixes.** Self-distilled thoughts from the student (rejection sampling), with the teacher only where the student fails; a floor on thought length; near-miss and missing-value abstain rows plus contrastive pairs; dependent-call chains in separate steps, with a checker rule; anchors built from the student's own passing trajectories; reuse filters; a dev-split gate before the 500/1,000 runs.

## 2026-11-22 · Pilot-200 v2 Training Set (current)
**Link:** https://claude.ai/artifact/9scDa3zN3qSev3XF8rR25q
**Local:** `docs/2026-11-22_pilot_v2_training_set.html` · **Rebuild:** `uv run python -m src.traingen.run_v2 render && uv run python -c "from src.traingen.report import report; import pathlib; report(200, pathlib.Path('data/train/pilot_200_v2'))" && uv run python src/report/pilot_v2_page.py`

- **Who does what.** Claude Code wrote all 200 tasks and their gold answers by hand (`src/traingen/tasks_v2/`, exported to `data/train/tasks_v2/*.json`). DeepSeek V4.1 Flash produced the trajectories inside BFCL's prompt-mode harness, with up to 3 tries per task. Kimi K3.1 Pro took over on tasks DeepSeek failed. Code grades everything with BFCL's checkers plus stricter rules. No model wrote or changed a task.
- **Result.** 200/200 tasks have a passing trajectory: 197 from DeepSeek, 3 from Kimi (lm11, pm24 and pa12, where DeepSeek wrote lowercase `true`/`false`). The set keeps the same ratio as the 702 wrong cases (A 84 · B 51 · C 25 · D 40), giving 400 rows (`sft_call.jsonl`, `sft_think.jsonl`). Teacher cost was $0.38.
- **Gate and fixes.** `validate_tasks` checks every task offline before any API call. It covers schema, gold types and enums, a gold self-check with BFCL's checker, multi-turn gold paths run on the env, memory facts being findable, and the leak check. Four task fixes after the first run are listed on the page: an integer score array, one reworded memory message, unchanged reruns for the lowercase booleans, and 10 reworded memory questions.
- **Overlap and relevance.** Against all of BFCL V4, 0 rules fire and the highest TF-IDF is 0.60. Abstain requests are now 8 and 7 words against the test's 9 and 8. The longest row is 7,586 tokens, so Kaggle's `MAX_LEN=8192` keeps all rows.
- **Browser.** The page lets you browse all 200 tasks with their request, tools, gold, every teacher try and the accepted trajectory.

## 2026-11-22 · Pilot-200 Training Set (superseded: teacher-written tasks)
**Link:** https://claude.ai/artifact/R7isQkez3gcN55hE8KZCw1
**Local:** `docs/2026-11-22_pilot_training_set.html` · **Rebuild:** `uv run python -m src.traingen report --n 200 && uv run python src/report/pilot_page.py 200`

- **Ratio.** The 702 base-wrong test cases by task type: A call is the answer 292 (41.6%), B no call 179 (25.5%), C multi-turn 89 (12.7%), D memory 142 (20.2%). The 1,000-row plan now follows that ratio (A 416 · B 255 · C 127 · D 202), replacing the 11-18 mix (480 / 120 / 250 / 150).
- **Pilot.** 200 tasks in the same ratio (A 84 · B 51 · C 25 · D 40), each turned into two rows with identical calls: `sft_call.jsonl` (thinking off) and `sft_think.jsonl` (teacher thought before each step).
- **Build.** DeepSeek V4.1 Flash wrote every task and solved it inside BFCL's own prompt-mode handler. BFCL's own checkers verified the result, with stricter rules on top: calls in one list, short abstain replies, search before answering memory questions. Multi-turn rows run on 4 new envs, and memory rows on BFCL's `MemoryAPI_kv` with 8 new personas. The build cost $0.34 for 1,660 calls.
- **No overlap, still relevant.** Overlap was checked against all of BFCL V4 by name, parameter set, 8-gram, TF-IDF (≥ 0.6) and memory answer. 0 rules fired on the 200 rows; max TF-IDF is 0.41. Relevance is shown by shape tables against the test set, with one known gap: abstain requests are wordier than the test's.
- **Training.** Exact Gemma 4 token counts, and what runs on Kaggle T4 vs RunPod. `MAX_LEN=11264` keeps all rows; 8192 drops 1 call row and 7 think rows.

## 2026-11-18 · BFCL Case Atlas
**Link:** https://claude.ai/artifact/HdLAySq1CGgCo5XHEEtvcr
**Local:** `docs/2026-11-18_bfcl_case_atlas.html` · **Rebuild:** `python src/report/case_atlas_page.py .` · notes: `docs/2026-11-18_case-atlas-and-training-factory.md`

- One real right case and one real wrong case per category (13 categories) from the base-model labelling run. Each shows the input, the tools, the response, the ground truth and a step-by-step checker verdict.
- How BFCL grades each checker family (AST, relevance, multi-turn state, memory answer), and where the training verifiers are stricter.
- The original training-data design by execution type (A/B/C/D tabs), the fill-to-1,000 loop, and the code layout that `src/traingen/` now implements.

## 2026-11-16 · Test Set Walkthrough
**Link:** https://claude.ai/artifact/GCJNmhPZXzXhxbvRmHrDJd
**Local:** `docs/2026-11-16_test_set_walkthrough.html` · **Rebuild:** `uv run python -m src.report.testset_page`

- How the test set was labelled with the 4-bit base model, one example per category, and the next step towards training data.
