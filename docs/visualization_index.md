# Visualization index

Published artifacts for the CS682 Gemma 4 E2B / BFCL V4 project, newest first. All are private claude.ai pages; share one from its Share menu.
Older pages have a local HTML copy in `docs/` and a rebuild command. The 2026-11-30 and later pages are hand-built; their source is listed with each entry.

| date | artifact | what it is about |
|---|---|---|
| 2026-12-10 | [E12 hint distillation](https://claude.ai/artifact/BDTEJjtTQrCVbRAtwTKqjq) | E12 on dev_v1: the base Gemma solves Claude-written twins with a DeepSeek or a Claude hint opening its thought, and trains on its own passes (229 rows per arm). Fix gap to placebo +6.7 [−1.9, 15.0] (DeepSeek hint) and +3.8 [−3.8, 11.3] (Claude hint) vs E5's +13.3; memory gains, relevance loses; writers tie (−1.5 d); thinking-cap rate back to the placebo level |
| 2026-12-08 | [Fixes and Breaks by Failure Type](https://claude.ai/artifact/E6dZYL4LuQdCpu3R7H3ijT) | per base failure type, fixes by placebo / E5 / E6 on eval_set_v1; per skill, fixes and breaks for every dev_v1 setting (E1–E8); what the broken answers become on eval_set_v1 and on T0 |
| 2026-12-09 | [E10 and E11 multi-turn](https://claude.ai/artifact/EncrEFz6LFFCmfzrQZGJq8) | what E10 (E9 teacher rows + 48 anchors) and E11 (the student's own thinking, alone or toward hidden verified calls, + anchors) are; E11 fix gap +12.3 [3.2, 22.0] overall and +14.8 [3.6, 29.6] on held-out apps, trained-app gap not clear of 0; steps out of thinking room 14% (E9) to 0.7%. E10 (teacher rows + anchors) fix gap 0.0 [−8.3, 8.5] overall |
| 2026-12-08 | [E9 multi-turn diagnosis](https://claude.ai/artifact/VaFDRbq8vV6b26oXZwdFEQ) | why E9 (M4) failed: on trained apps the student knows the call but loops until the 2,048-token thinking cap (teacher thoughts are short; the cap tracks teacher-only training); on new apps the error-recovery habit transfers but app-specific facts do not. One dev_v1 example each |
| 2026-12-01 | [Skills or the Test?](https://claude.ai/artifact/GkP4MNk2xQgzZ3uP7fHLhe) | self-check of the design: no test items in training, what a twin is (parent vs twin), skills vs BFCL conventions, the transfer ladder, eval weak spots, and the rethink (transfer suite, skill-first data). 2026-12-02: T0 result added (transfer test fails: fixes at the placebo level, breaks about double) |
| 2026-12-01 | [E5 vs E8 Training Data](https://claude.ai/artifact/4xz64nj5a4zBT6KotGHZod) | the main run's 280 rows vs the renamed-memory-API set (E8): which rows differ, the two memory APIs, and every memory twin side by side |
| 2026-12-01 | [Where the Twins Transfer](https://claude.ai/artifact/WoYsYYNiEtGm2RksRmvo5D) | all four skills after E5, plus E6 (512 rows, held-out) and E7 (no anchors, dev) results: which transfer, failure types per skill with twins and examples, why d is only +4.5, what a fix is worth, and the next-step plan (P1–P5) |
| 2026-11-30 | [CS682 Poster Plan](https://claude.ai/artifact/KimgGpq2j9rx1NiYSef76Y) | poster layout and content plan |
| 2026-11-28 | [BFCL Error Types](https://claude.ai/artifact/WGywSzB4QJDX5AEdU9D9F2) | the base model's 26 error types, with examples and the twins written for them |
| 2026-11-28 | [Pilot-200 v2 Regression](https://claude.ai/artifact/AbMGFvxZdUw8vEAKbWGNio) | why the first pilot adapter broke as much as it fixed (motivated f/b/d and the placebo) |
| 2026-11-23 | [CS682 training brief](https://claude.ai/artifact/P4FdhiU4bJE6Tj4KFvm7T1) | editable doc: the training plan for distilling tool use into Gemma 4 E2B |
| 2026-11-22 | [Pilot-200 v2 Training Set](https://claude.ai/artifact/9scDa3zN3qSev3XF8rR25q) | the 200 hand-written pilot tasks and their teacher trajectories |
| 2026-11-22 | [Pilot-200 Training Set](https://claude.ai/artifact/R7isQkez3gcN55hE8KZCw1) | superseded: the first pilot set, with teacher-written tasks |
| 2026-11-18 | [BFCL Case Atlas](https://claude.ai/artifact/HdLAySq1CGgCo5XHEEtvcr) | one right and one wrong base case per BFCL category, and how each checker grades |
| 2026-11-16 | [Test Set Walkthrough](https://claude.ai/artifact/GCJNmhPZXzXhxbvRmHrDJd) | how the test set was labelled with the 4-bit base model |

## 2026-12-08 · Fixes and Breaks by Failure Type
**Link:** https://claude.ai/artifact/E6dZYL4LuQdCpu3R7H3ijT
**Local:** `docs/pages/2026-12-08_failure_type_fixes.html` + `docs/pages/2026-12-08_failure_type_fixes.json` · **Rebuild:** `uv run python -m src.report.failure_type_fixes_data` (refreshes the page's inline data). Counts only, no item ids. Base types from `data/results/analysis/failure_taxonomy_bnb_think.json`; broken answers are classified with the same rules on each run's raw bfcl files.

- **Fixes (eval_set_v1, 333 base-wrong).** Beyond the placebo: call-or-not E5 24 vs 13 of 99, memory never searched 11 vs 5 of 22, type slip 10 vs 4 of 16. Right value, wrong format (45) and missing argument (17) do not move.
- **Settings (dev_v1).** Memory fixes: placebo 2/24, 103-row sets and Gemma 31B-280 4–7, DeepSeek-280 13, renamed tools 12. No anchors: relevance 7 → 1.
- **Breaks (eval_set_v1, 280 base-right).** Totals 29 / 31 / 22 (E2 / E5 / E6). Placebo breaks memory by not searching (7). The twin models loop until the step limit in multi-turn (4 / 3 vs 0), think and then answer nothing (E5 3), and call a tool when none fits (5–6 vs 3). Multi-turn: E5 breaks 9 of 20.
- **Breaks (T0).** 20 / 39 / 36: memory summary backend 12 / 20 / 16, multi-turn timeouts 0 / 6 / 7, text instead of a Java/JS call 1 / 3 / 5.

## 2026-12-10 · E12 hint distillation
**Link:** https://claude.ai/artifact/BDTEJjtTQrCVbRAtwTKqjq
**Local:** `docs/pages/2026-12-10_e12_hint_distillation.html` + `docs/pages/2026-12-10_e12_data.json` · **Rebuild data:** `uv run python -m src.report.e12_data` (rewrites the JSON and the page's embedded data). **Source:** hand-built page. Runs: `data/results/kaggle/cs682-eval-twinhint-{deepseek,claude}-dev-v1`, placebo and E5 dev runs; training rows `data/train/sft_twinhint229_{deepseek,claude}`; rollouts `data/train/twinhints_v1/`. Experiment: `07` §5c.

- What E12 is (tasks by Claude, hints by DeepSeek or Claude, rows by the base), rollout yields of the leaky run 1 (hint in the prompt) and the clean run 2 (hint opens the thought), training-set make-up, fix and break gap forest plots per skill (E5, E12-D, E12-C), paired writer gap, fixes and breaks by failure type, thinking-cap rate, answers, and one memory row in both arms.

## 2026-12-09 · E10 and E11 multi-turn

**Local:** `docs/pages/2026-12-09_e10_e11_own_voice.html` + `docs/pages/2026-12-09_e10_e11_data.json` · **Rebuild data:** `uv run python -m src.report.e10_e11_data` (rewrites the JSON and the page's embedded data; runs `score_mt_apps --json` and `diagnose_mt_apps` with RUNS_EXTRA / TRAIN_EXTRA). Experiment: `07` §5b.

- Training-set make-up per adapter, how a hinted own-voice row is made, fix-gap interval plot per group (E9, E10, E11, E6 ref.), fix/break table, thinking-limit step rate, failure anatomy at the first wrong turn, turns passed, and answers to: why E9 failed, do anchors fix it, did the model learn the apps, does it help unseen apps, how to train.

## 2026-12-08 · E9 multi-turn diagnosis
**Link:** https://claude.ai/artifact/VaFDRbq8vV6b26oXZwdFEQ
**Local:** `docs/pages/2026-12-08_e9_why_multiturn_fails.html` + `docs/pages/2026-12-08_e9_data.json` · **Rebuild data:** `uv run python -m src.report.e9_explainer_data <replay dir>` (replay dir = base.json / m4.json / probe.json from the local rerun of the stuck step). **Source:** hand-built page. Aggregates from `src/scripts/diagnose_mt_apps.py`; M4 eval `data/results/kaggle/cs682-eval-mtapps-m4-mt-apps-v1{,-rest}`; placebo and E6 dev runs; training rows `data/train/sft_mtapps105_deepseek_med` (anchors from `sft_twins512_deepseek_med`). Experiment: E9 in `experiments.md`, `07` §5.

- **Full cases (v3).** Q1: TradingBot vs renamed BrokerageAPI function table, the dev problem with correct calls, a full teacher training conversation (notes, calls, app replies), and base / placebo / E9 side by side per request. Q2: VehicleControlAPI manual, the BFCL training parent the twin came from (and the base's failed answer), the HomeHub twin with its app, problem and teacher solution, and base / placebo / E6 / E9 on a dev car problem.
- **Cause and scope.** Running out of thinking room by problem type for every dev run: teacher-only models (E1, E7, E9) 4–24% on all four types, the base model ≤ 0.4%, anchored models about 1–5%. Next experiment: forced stop at inference (no training), then E9 + anchors, student-written notes, and no notes.
- **v4: conclusion first.** Four findings on top; then where the base's 23 multi-turn failures (train_source + dev_v1) come from (exact value or format 8, stops/asks 7, a step the app requires 6), why the twins miss them (our apps have 0 enum and 0 list parameters and almost no "do X first" rules), a replay of the stuck step on 7 models (E7 and E9 get stuck, the others answer; E9 sampled at T 0.7 answers 5 of 5), and an anchor vs teacher thinking example. Casebooks are folded. Extra inputs: `uv run python -m src.report.e9_app_features <dir>` and `uv run python -m src.report.e9_base_mt_failures <dir>`.
- **Wording.** Written in plain language with a who's-who box. "E9 model" on the page = the M4 adapter in the notes (multi-turn only, 105 DeepSeek rows on 4 renamed BFCL apps, no anchors).

- **Same app (trained group).** M4 fixes 1/15 (placebo 1/15) and breaks 10/18 (placebo 5/18); 14.5% of its steps hit the thinking cap with an empty reply (placebo 2.6%, E6 0.8%), on 9 of its 10 breaks.
- **Example (dev_v1 TradingBot).** After `get_symbol_by_name`, M4 writes "I will call get_stock_info(symbol=\"ZETA\")" and repeats it 42 times until the cap; the base closes after 242 tokens. A local replay (MPS fp16, adapter merged, greedy) gives P(close thought) at that point 0.97 for the base vs 0.30 → 0.32 → 0.12 for M4.
- **Teacher thoughts are not long.** Median about 150 characters per step vs 1,139 for the student's own (anchor) thoughts; the teacher hedges more (33% vs 16%). The cap tracks teacher-only training (E1 12.5%, E7 8.8%, M4 14.5% vs 1–3% anchored; loss 1.44–1.55 vs 0.90–1.17), so the learnability verdict is confounded until M4 is retrained with anchors.
- **Different app.** E8 renamed memory's tools but kept its rules; on a backend with other rules (T0 summary backend) memory fails too (f gap −40.9). Grid: same rules / new rules × memory / multi-turn.
- **Example (dev_v1 VehicleControl).** E6 recovers from the "doors unlocked" and "brake not pressed" errors (the placebo gives up), but asks `displayCarStatus("engine")` instead of `"climate"` for AC and fan speed, so BFCL fails the turn: the habit transfers, the app's facts do not.

## 2026-12-01 · E5 vs E8 Training Data
**Link:** https://claude.ai/artifact/4xz64nj5a4zBT6KotGHZod
**Source:** hand-built page plus `data.json` from `sft_twins280_deepseek_med` and `sft_twins277_deepseek_med_memrenamed` (`sft_think.jsonl`). Experiments: E5 and E8 in `experiments.md`.

- **Difference.** All 193 non-memory rows are byte-identical. All 84 memory rows in E8 were solved again on the renamed API (`src/traingen/memory_renamed.py`); 3 twins have no checked trajectory there and are left out (280 → 277).
- **Interface.** BFCL's 15 memory tools next to the renamed ones, the prompt wording ("Core/Archival Memory" vs "Pinned Notes/Notebook") and the result fields (`ranked_results`/`value` vs `matches`/`text`).
- **Behaviour.** Same median calls and steps per row, and the same first action (search 64/62, write 23/22).
- **Browser.** Any of the 87 memory twins as E5 | E8 lanes (thoughts, calls, tool results, answer), plus every non-memory row shown once.

## 2026-12-01 · Where the Twins Transfer (was "Memory Twins and Fixes")
**Link:** https://claude.ai/artifact/WoYsYYNiEtGm2RksRmvo5D
**Source:** hand-built page. E5 and placebo eval_set_v1 runs (per-type aggregates only), `data/train/sft_twins280_deepseek_med`, `data/train/twins.json`, `data/eval/pool_v0.json` + `assignment_v1.json`.

- **Latest results (v7).** E6 vs E5 vs placebo on eval_set_v1 per skill (E6: single-turn f gap +9.3, multi-turn d −0.4 vs −9.4, all d +8.5 vs +4.5) and E7 vs E5 on dev (anchors removed: relevance fixes 7 → 1, d +7.6 vs +14.7).
- **Outcomes.** f gap to placebo: memory +21.1, relevance +11.1 (invented tools only), single-turn +0.7, multi-turn +2.2 with breaks 9/20 vs 6/20.
- **Same-API question.** Relevance transfers with no BFCL tool names, so habit transfer does not need the same API. Multi-turn (our own apps) does not transfer. E8 (dev): renamed memory API keeps the memory f gap (+41.7 vs +45.8).
- **Per skill.** Failure types with wrong / teacher-solves / model vs placebo fixed / training rows / train_source parents, plus one twin example per skill (base failure → teacher row). Memory keeps its three failure → twin → row chains.
- **What a fix is worth.** One multi-turn fix = +0.38 d points, memory +0.59, single-turn and relevance +0.04. Reachable: multi-turn +13.9, memory +8.9.
- **Case studies (dev_v1).** Every dev item (181) in full: system prompt, hidden app state and gold, then base / E5 / placebo side by side (calls, tool results, app state after each turn, checker diff). Five annotated multi-turn walkthroughs (131, 197 fixed; 195, 8, 104 still wrong), and all 78 multi-turn training twins with teacher thoughts. Data: `cases.json`, built by `uv run python src/report/where_twins_transfer_cases.py <outdir>` from `data/results/kaggle/cs682-eval-{base-think,twins280-deepseek-med-dev-v1,placebo200-dev-v1}/bfcl/*/{result,score}`.
- **Plan.** P1 multi-turn twins on BFCL's own apps (needs a leak-check exemption), P2 habit twins on our apps (control), P3 memory tie-breaking twins, P4 fewer breaks (anchors, on-policy anchors, contrastive relevance pairs), P5 DPO on the stored base failures. Guardrails against test leakage. Full text: `docs/plan/2026-12-01_next_plan.md`.

## 2026-11-30 · CS682 Poster Plan
**Link:** https://claude.ai/artifact/KimgGpq2j9rx1NiYSef76Y
**Local:** `docs/pages/2026-11-30_poster_plan.html`

- Layout and content plan for the A1 poster (`docs/poster/poster_a1.tex`).

## 2026-11-28 · BFCL Error Types
**Link:** https://claude.ai/artifact/WGywSzB4QJDX5AEdU9D9F2
**Local:** `docs/pages/2026-11-28_error_types.html` · **Rebuild:** `uv run python -m src.scripts.build_eval_table && uv run python -m src.traingen.twins table && uv run python -m src.report.error_types_page` (data: `data/eval/pool_v0.json`, `data/train/twins_v0/`; analysis: [01b](methodology/01b_test_set_failure_analysis.md))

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
**Local:** `docs/pages/2026-11-28_pilot200v2_regression.html` · **Rebuild:** hand-written page. Numbers come from `data/results/kaggle/cs682-eval-{base-think,base-nothink,pilot200v2-think}/`, the raw BFCL results of `cs682-eval-base-think` (`kaggle kernels output langzhelu/cs682-eval-base-think`), `data/train/pilot_200_v2/`, `data/train/train_800_v3/` and `data/train/composition_v4.json`

- **Problem.** `pilot200v2-think` scores 55.0% vs the base's 56.1% with thinking on (natural 71.2 vs 73.6): 85 fixes and 96 breaks, McNemar p = 0.46. Three shifts are significant on their own: multi-turn 4 fixes / 18 breaks (31% → 17%, p = 0.004), abstention (`irrelevance` + `live_irrelevance`) 8 / 25 (p = 0.005), `parallel_multiple` 21 / 5 (+16, p = 0.003). The adapter breaks 35% of items that only thinking solves, against 9% of items both modes solve.
- **Cause A: thinking collapse.** The training thoughts have a median of 25 words (compressed to ≤ 90 words; 51 filler steps "The request is clear; I answer directly."). Adapter output tokens fell to 0.25–0.33x the base's on most single-turn categories (e.g. irrelevance 448 → 116).
- **Cause B: easy negatives.** All 51 abstain rows ask off-topic questions (word overlap with the tool ≥ 30%: 4% / 0% in training vs 28% in the test). The broken test items are near misses, where the adapter calls the on-topic tool and invents values (`""`, `"en"`, last year's dates).
- **Cause C: batching dependent calls.** 87 of 200 rows have a multi-call step. In multi-turn, the adapter batches dependent calls (`set_budget_limit(budget_limit=)`) and stops chains early. This helps `parallel_multiple` and hurts `multi_turn_base`.
- **v4 plan.** Fixes the measurement (placebo, natural accuracy, dev split), but not the rows: 825 of 1,000 rows are reused, and the v3 rows have the same issues (thought median 25 words, 179 filler steps, 9.9% near-miss abstains, 46/102 multi-turn rows batched). There are 0 new irrelevance or multi-turn rows.
- **Fixes.** Self-distilled thoughts from the student (rejection sampling), with the teacher only where the student fails; a floor on thought length; near-miss and missing-value abstain rows plus contrastive pairs; dependent-call chains in separate steps, with a checker rule; anchors built from the student's own passing trajectories; reuse filters; a dev-split gate before the 500/1,000 runs.

## 2026-11-22 · Pilot-200 v2 Training Set (current)
**Link:** https://claude.ai/artifact/9scDa3zN3qSev3XF8rR25q
**Local:** `docs/pages/2026-11-22_pilot_v2_training_set.html` · **Rebuild:** `uv run python -m src.traingen.run_v2 render && uv run python -c "from src.traingen.report import report; import pathlib; report(200, pathlib.Path('data/train/pilot_200_v2'))" && uv run python src/report/pilot_v2_page.py`

- **Who does what.** Claude Code wrote all 200 tasks and their gold answers by hand (`src/traingen/tasks_v2/`, exported to `data/train/tasks_v2/*.json`). DeepSeek V4.1 Flash produced the trajectories inside BFCL's prompt-mode harness, with up to 3 tries per task. Kimi K3.1 Pro took over on tasks DeepSeek failed. Code grades everything with BFCL's checkers plus stricter rules. No model wrote or changed a task.
- **Result.** 200/200 tasks have a passing trajectory: 197 from DeepSeek, 3 from Kimi (lm11, pm24 and pa12, where DeepSeek wrote lowercase `true`/`false`). The set keeps the same ratio as the 702 wrong cases (A 84 · B 51 · C 25 · D 40), giving 400 rows (`sft_call.jsonl`, `sft_think.jsonl`). Teacher cost was $0.38.
- **Gate and fixes.** `validate_tasks` checks every task offline before any API call. It covers schema, gold types and enums, a gold self-check with BFCL's checker, multi-turn gold paths run on the env, memory facts being findable, and the leak check. Four task fixes after the first run are listed on the page: an integer score array, one reworded memory message, unchanged reruns for the lowercase booleans, and 10 reworded memory questions.
- **Overlap and relevance.** Against all of BFCL V4, 0 rules fire and the highest TF-IDF is 0.60. Abstain requests are now 8 and 7 words against the test's 9 and 8. The longest row is 7,586 tokens, so Kaggle's `MAX_LEN=8192` keeps all rows.
- **Browser.** The page lets you browse all 200 tasks with their request, tools, gold, every teacher try and the accepted trajectory.

## 2026-11-22 · Pilot-200 Training Set (superseded: teacher-written tasks)
**Link:** https://claude.ai/artifact/R7isQkez3gcN55hE8KZCw1
**Local:** `docs/pages/2026-11-22_pilot_training_set.html` · **Rebuild:** `uv run python -m src.traingen report --n 200 && uv run python src/report/pilot_page.py 200`

- **Ratio.** The 702 base-wrong test cases by task type: A call is the answer 292 (41.6%), B no call 179 (25.5%), C multi-turn 89 (12.7%), D memory 142 (20.2%). The 1,000-row plan now follows that ratio (A 416 · B 255 · C 127 · D 202), replacing the 11-18 mix (480 / 120 / 250 / 150).
- **Pilot.** 200 tasks in the same ratio (A 84 · B 51 · C 25 · D 40), each turned into two rows with identical calls: `sft_call.jsonl` (thinking off) and `sft_think.jsonl` (teacher thought before each step).
- **Build.** DeepSeek V4.1 Flash wrote every task and solved it inside BFCL's own prompt-mode handler. BFCL's own checkers verified the result, with stricter rules on top: calls in one list, short abstain replies, search before answering memory questions. Multi-turn rows run on 4 new envs, and memory rows on BFCL's `MemoryAPI_kv` with 8 new personas. The build cost $0.34 for 1,660 calls.
- **No overlap, still relevant.** Overlap was checked against all of BFCL V4 by name, parameter set, 8-gram, TF-IDF (≥ 0.6) and memory answer. 0 rules fired on the 200 rows; max TF-IDF is 0.41. Relevance is shown by shape tables against the test set, with one known gap: abstain requests are wordier than the test's.
- **Training.** Exact Gemma 4 token counts, and what runs on Kaggle T4 vs RunPod. `MAX_LEN=11264` keeps all rows; 8192 drops 1 call row and 7 think rows.

## 2026-11-18 · BFCL Case Atlas
**Link:** https://claude.ai/artifact/HdLAySq1CGgCo5XHEEtvcr
**Local:** `docs/pages/2026-11-18_bfcl_case_atlas.html` · **Rebuild:** `python src/report/case_atlas_page.py .` · notes: `docs/notes/2026-11-18_case-atlas-and-training-factory.md`

- One real right case and one real wrong case per category (13 categories) from the base-model labelling run. Each shows the input, the tools, the response, the ground truth and a step-by-step checker verdict.
- How BFCL grades each checker family (AST, relevance, multi-turn state, memory answer), and where the training verifiers are stricter.
- The original training-data design by execution type (A/B/C/D tabs), the fill-to-1,000 loop, and the code layout that `src/traingen/` now implements.

## 2026-11-16 · Test Set Walkthrough
**Link:** https://claude.ai/artifact/GCJNmhPZXzXhxbvRmHrDJd
**Local:** `docs/pages/2026-11-16_test_set_walkthrough.html` · **Rebuild:** `uv run python -m src.report.testset_page`

- How the test set was labelled with the 4-bit base model, one example per category, and the next step towards training data.
