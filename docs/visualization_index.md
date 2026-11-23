# Visualization index

Published artifacts for the CS682 Gemma 4 E2B / BFCL V4 project, newest first. All are private claude.ai pages; share one from its Share menu.
Each has a local HTML copy in `docs/` and a command that rebuilds it from the repo.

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
