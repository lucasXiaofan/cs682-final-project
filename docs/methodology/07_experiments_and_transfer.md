# 07. Experiments, self-check and transfer (2026-12-02)

The details behind the poster (`docs/poster/poster_a1.tex`) from E5 onward. The run ledger, with kernels, datasets and commands, is `docs/experiments.md`. The eval design is in [01](01_test_set.md) and the data pipeline in [02](02_training_data.md). Never quote eval_set_v1 ids here; every number is a total.

## 0. Main question

**How should SFT data be built from a teacher so that a weak small student (Gemma 4 E2B) becomes a better tool user, and not only a higher BFCL scorer?**

Building SFT data means making a decision at each stage. Each run below changes one decision.

| # | decision | evidence | status |
|---|---|---|---|
| 1 | what to target | base-wrong train_source items, base sampled up to 2×, teacher-solvable only. Behaviour and argument failures fixed at ~2× the placebo's rate; BFCL-convention failures not (§3). Generic tool data hurt (E1) | answered (targeted vs untargeted only indirectly: E1 used another generator) |
| 2 | who answers | E3b: DeepSeek (other family, short thinking) +13.3 vs Gemma 31B +3.8, dev f gap | answered; one comparison, near dev noise |
| 3 | how many rows | 103 too few (E3a); 512 > 280 on held-out (E6 vs E5) | answered within 100–512 |
| 4 | what to mix in | E7: anchors are teaching signal | answered |
| 5 | recipe | E4: 3 ep / lr 2e-4 fixes less | fixed |
| 6 | tool names | E8: renamed memory API keeps the gain | answered: behaviour, not names |
| 7 | does it transfer | T0: no, off the training distribution (§4) | answered (negative) |
| 8 | why multi-turn fails | E9 app split (§5) | **running** |

## 1. Held-out results (eval_set_v1, 613 items)

Scored with `uv run python -m src.scripts.score_eval_run <per_case> --set eval_set_v1 --placebo data/results/kaggle/cs682-eval-placebo200-eval-set-v1/per_case.jsonl`. Intervals are 95% family bootstrap (2,000 draws).

| skill (n wrong / right) | E5 f gap | E6 f gap | E6 b gap | E5 d | E6 d | placebo d |
|---|---|---|---|---|---|---|
| single-turn (150 / 150) | +0.7 | +9.3 [1.4, 17.2] | −4.0 | −1.8 | +3.7 | −1.4 |
| relevance (99 / 100) | +11.1 | +5.1 [−3.3, 14.3] | +3.0 | −1.3 | −2.3 | −0.5 |
| multi-turn (46 / 20) | +2.2 | +10.9 [0.0, 21.7] | +5.0 | −9.4 | −0.4 | −6.3 |
| memory (38 / 10) | +21.1 | +23.7 [7.9, 42.1] | −50.0 | +30.4 | +32.7 | +6.5 |
| **all** | **+6.3 [1.3, 11.6]** | **+9.9 [4.8, 15.0]** | −2.5 | **+4.5** | **+8.5** | −0.4 |

- **Counts.** E5 has 76 fixes and 31 breaks; E6 has 88 and 22; the placebo has 55 and 29. E5's break gap is +0.7 [−3.5, 5.0].
- **d** = (1−p)f − p·b per skill at the natural p (78.5, 84.6, 31.0, 9.7%). "all" averages the four skills equally.
- **Memory dominates.** In E6, memory gives +8.2 of the +8.5; without memory, d is +0.3 vs the placebo's −2.7.
- **Memory by scenario** (eval scenarios are disjoint from training's):
  - healthcare: E5 10 of 16 fixed, placebo 6;
  - finance: E5 4 of 22, E6 7 of 22, placebo 0.
- **Look count.** E5 was declared the main run before its eval result. E6 was pushed before E5's result was seen. Both are reported.
- **Dev noise.** E8 and E3b disagree on 15 of 156 non-memory dev items with byte-identical rows, about 9 d points. Dev ranked E5 above E6; held-out ranked them the other way.

**Who solves the held-out failures** (E5, 288 wrong answers):

| | single | relevance | multi | memory | all |
|---|---|---|---|---|---|
| no teacher solves | 70 | 53 | 6 | 9 | 138 |
| a teacher solves | 45 | 22 | 37 | 15 | 119 |
| newly broken | 13 | 6 | 9 | 3 | 31 |

Multi-turn is the odd one: the teacher solves 40 of 46 base failures, yet the student fixes 3 (E5) or 7 (E6).

## 2. Ablations (dev_v1)

| run | change | result | reading |
|---|---|---|---|
| E3a | teacher at 103 rows | neither teacher separates from the placebo | too few rows |
| E3b | DeepSeek vs Gemma 4 31B at 280 rows | f gap +13.3 [2.8, 23.1] vs +3.8. Median thought per turn 121–676 vs 418–976 characters (student: 963–1,613). Training loss 0.8 vs 0.43. Single-turn break gap +7.5 vs +15.0 | easier-to-fit, same-family rows transfer less |
| E4 | 3 epochs, lr 2e-4 | f gap +8.6 vs its placebo; 6.7 fewer fixes than 2 epochs | keep the default recipe |
| E7 | no anchors (179 targeted) | d +7.6 vs +14.7; relevance fixes 7 → 1, memory 13 → 9; breaks 7 vs 6 | anchors teach, not only protect |
| E8 | memory rows re-solved on a renamed API (`src/traingen/memory_renamed.py`) | memory f gap +41.7 [20.8, 62.5] vs +45.8; 12 vs 13 of 24 fixed, 8 shared | the habit transfers; tool names do not matter |

### All variants on one scale (poster section 5)

The y-axis is d (accuracy change on BFCL's natural mix) minus the placebo's d on the same items, with a 95% family bootstrap. `score_eval_run.py` prints it as `d gap` (added 2026-12-02).

| variant | dev d gap (181) | held-out d gap (613) |
|---|---|---|
| pilot 200, unfiltered (E1) | −0.9 [−7.1, 4.7] (full dev run 2026-12-02; f gap −1.0, b gap +2.6) | – (only 241 shared items: −1.7 [−8.7, 5.3], b gap +13.2) |
| Gemma 31B, 103 (E3a) | +5.5 [−1.3, 12.5] | – |
| DeepSeek, 103 (E3a) | +7.2 [0.3, 14.9] | – |
| Gemma 31B, 280 (E3b) | +4.1 [−2.1, 10.0] | – |
| **DeepSeek, 280 (E3b / E5)** | **+17.6 [8.6, 25.9]** | **+4.9 [−0.2, 10.0]** |
| DeepSeek, 512 (E6) | +11.9 [4.8, 19.4] | +8.9 [3.7, 14.0] |
| 280, 3 epochs, lr 2e-4 (E4) | +11.5 [3.7, 19.1] (vs main placebo; +13.9 vs its own) | – |
| 280, no anchors (E7) | +10.5 [1.6, 19.4] | – |
| 280, renamed memory API (E8) | +8.3 [1.2, 15.9] | – |

\* The pilot was evaluated on the earlier w70 test set, so it is scored with `--partial` on the dev and held-out items it shares. A full dev_v1 run of the pilot adapter would remove the asterisk.

Reading (dev noise is about 9 points):
- **The data source matters most.** Generic tool rows score about the placebo's level; twins of the student's own failures, solved by DeepSeek, score highest.
- **Teacher.** At 103 rows the two teachers tie (+5.5 vs +7.2, intervals overlap). At 280 rows DeepSeek leads, +17.6 vs +4.1.
- **Size.** 103 rows are too few. On held-out data, 512 rows beat 280.
- **Anchors and recipe.** Dropping anchors or training harder lowers the dev gap, by amounts within dev noise.

## 3. Self-check: skills or the test? (published page: https://claude.ai/artifact/GkP4MNk2xQgzZ3uP7fHLhe)

**No test item in training.**
- All 558 twin parents are train_source.
- Families with an eval or dev item are closed to training. Families are: live by function set, memory by scenario, everything else alone.
- Every twin passes the leak check against all of BFCL V4 (names, parameter sets, 8-grams, TF-IDF < 0.6).

**Twins are rewritten training items.** TF-IDF on user text:

| twin type | n | to own parent (median / p90) | to nearest held-out item (median / p90 / max) |
|---|---|---|---|
| A single-turn | 190 | 0.25 / 0.46 | 0.20 / 0.33 / 0.50 |
| B abstain | 97 | 0.02 / 0.20 | 0.19 / 0.34 / 0.46 |
| C multi-turn | 120 | 0.07 / 0.14 | 0.17 / 0.24 / 0.34 |

Memory twins (151) use new personas. So the held-out claim is transfer **within BFCL**.

**Gains are skills, not grader conventions.** The 333 held-out base failures, by failure type:

| group | failure types | base-wrong | twins | fixed E5 / E6 / placebo | rate |
|---|---|---|---|---|---|
| behaviour | abstain, memory search/store, state and response, asking instead of acting, wrong function, missing parameter, too few calls | 216 | 367 | 46 / 48 / 28 | 21% / 22% / 13% |
| arguments | type slip, wrong value, date slip, invented parameter | 39 | 77 | 13 / 14 / 6 | 33% / 36% / 15% |
| BFCL conventions | exact surface form, call syntax, list format, prose instead of a call, empty reply, step-limit loop | 78 | 114 | 17 / 26 / 21 | 22% / 33% / 27% |

## 4. Transfer suite (T0)

**Suite.** `data/eval/transfer_v1.json`, 310 items, built by `uv run python -m src.scripts.make_transfer_suite`. None of these sets was used for training or choices.
- memory_vector and memory_rec_sum, finance and healthcare, prerequisite items excluded: 50 + 50;
- simple_java: 100; simple_javascript: 50;
- multi_turn_miss_param and multi_turn_miss_func: 30 + 30 (seed 682), excluding the 18 train_source parent conversations and any item whose first user turn matches one.

**Runs.**
- Kernels: zavcodes/cs682-eval-transfer-v1-{base,placebo}, shashankbhatt/cs682-eval-transfer-v1-{e5,e6}.
- Notebook: `kaggle/notebooks/cs682_eval_transfer_v1_think.ipynb`, capped at 3 h.
- Labels come from the base run.

**Scoring.**
```bash
uv run python -m src.scripts.score_transfer --base data/results/kaggle/cs682-eval-transfer-v1-base/per_case.jsonl \
  --placebo data/results/kaggle/cs682-eval-transfer-v1-placebo/per_case.jsonl \
  --model e5=data/results/kaggle/cs682-eval-transfer-v1-e5/per_case.jsonl --model e6=data/results/kaggle/cs682-eval-transfer-v1-e6/per_case.jsonl \
  --exclude memory_vector            # add --generated-only for the timeout check
```
- Outputs: `data/results/kaggle/transfer_v1_score.txt` and `transfer_v1_score_generated_only.txt`.
- Blocks are averaged equally.
- Clusters:
  - memory by scenario × question number;
  - multi-turn by conversation;
  - Java and JavaScript by item.

**memory_vector is void.** All four runs crashed: the sentence-transformers encoder could not download because HF offline mode was set, even with internet on. A rerun needs `HF_HUB_OFFLINE` unset for that step, or the encoder cached in the offline dataset.

| block (base wrong / right) | f gap E5 / E6 | b gap E5 / E6 | fixes / breaks: placebo · E5 · E6 |
|---|---|---|---|
| memory, summary backend (22 / 28) | −40.9 / −40.9 | +28.6 / +14.3 | 10/12 · 1/20 · 1/16 |
| Java (38 / 62) | 0.0 / 0.0 | +3.2 / +1.6 | 2/3 · 2/5 · 2/4 |
| JavaScript (17 / 33) | +5.9 / 0.0 | +12.1 / +12.1 | 1/0 · 2/4 · 1/4 |
| ask when missing (45 / 15) | +2.2 / +2.2 | +33.3 / +46.7 | 5/5 · 6/10 · 6/12 |
| **all** | **−8.2 [−15.9, −0.5] / −9.7 [−16.2, −2.5]** | **+19.3 [6.6, 31.3] / +18.7 [7.0, 30.0]** | 18/20 · 11/39 · 10/36 |

- **Timeouts.** 9 (E5) and 11 (E6) miss_func items were not generated before the cap and count as wrong. Dropping them leaves the all-block f gap at −8.8 / −9.6.
- **Without memory.** Fixes 10 / 9 vs the placebo's 8; breaks 19 / 20 vs 8.

**Mechanism (memory).**
- On the summary backend the stored memory is in the prompt. The base retrieves on 1 of 50 questions and the placebo on 3; E5 and E6 retrieve on 40 and 30.
- E5 and E6 also re-append stored text. Repeated sentences in the two final summaries: E5 78 and 34, E6 97 and 0, base 0 and 0, placebo 38 and 0. Facts then fall off the summary's size cap.
- The twins taught the action (search memory) only in contexts where it was right. The student kept the action without the condition, and an untrained neighbouring skill (writing memory) got worse.
- Each scenario's summary is built once per run, so the memory interval is too narrow. The direction is the same in every block.

**Look note.** To find the cause, two summary-backend outputs from the healthcare scenario were opened. Those questions mirror eval_set_v1's memory questions, so no training task may draw on finance or healthcare content.

**Pre-declared rule.** In the self-check plan, transfer counted only if the transfer-suite gap to the placebo is above zero. E5 and E6 fail it.

## 5. Multi-turn app split (E9)

**Plan and commands:** `docs/plan/2026-12-02_multiturn_app_split_plan.md`; ticket #136.

**Question.** Is multi-turn limited by **learnability** (a 2B model cannot learn app procedures from about 100 rows) or by **transfer** (it learns them only for the apps it saw)?

**Design.**
- **Train.** M4, a multi-turn-only adapter: about 100 DeepSeek-solved tasks on renamed copies of MessageAPI, TicketAPI, TradingBot and TravelAPI (`src/traingen/bfcl_apps_renamed.py`).
  - The renamed apps have the same state and results as BFCL's, the old names are blocked, and the leak check is clean.
  - Tasks come from `src/traingen/mtapps.py`.
- **Test.** The 82 eval + dev multi-turn items, grouped by app (`data/eval/mt_apps_v1.json`):
  - 33 trained-app (15 base-wrong);
  - 29 held-out-app (27 base-wrong);
  - 20 mixed.
- **Compare.** Gaps to the placebo per group, with E6 (105 multi-turn rows on our own apps, 7 of 46 fixed) as the same-size reference.
- **Upper bound.** The trained-app group trains on the test apps' behaviour under new names, so it is an upper bound and is labelled that way. The claim rests on the held-out group.

**Result (2026-12-02): learnability.** M4 fixes no more than the placebo even on the apps it was trained on.

| group | base-wrong / base-right | M4 fix | placebo fix | M4 break | placebo break | f gap (95% CI) | b gap (95% CI) |
|---|---|---|---|---|---|---|---|
| trained (upper bound) | 15 / 18 | 1/15 | 1/15 | 10/18 | 5/18 | 0.0 [0.0, 0.0] | **+27.8 [7.1, 47.4]** |
| held-out | 27 / 2 | 0/27 | 1/27 | 0/2 | 0/2 | −3.7 [−11.5, 0.0] | 0.0 |
| mixed | 15 / 5 | 0/15 | 1/15 | 3/5 | 3/5 | −6.7 [−21.4, 0.0] | 0.0 [−66.7, 66.7] |
| all | 57 / 25 | 1/57 | 3/57 | 13/25 | 8/25 | −3.5 [−9.3, 0.0] | +20.0 [0.0, 40.0] |

- **Decision rule** (declared in the E9 row before any result): trained-app gap ≈ 0 → **learnability**. About 100 verified multi-turn rows do not teach a 2B model BFCL-style app procedures, even for the same apps under new names.
- **Breaks.** On the trained apps M4 breaks twice as many base-right items as the placebo. Its extra failures are mostly `execution_response_mismatch` (9 vs 2): it runs the right app but different calls.
- **Thinking cap.** M4 hits the 2,048-token thinking cap with an empty reply on 14.5% of its steps on these items (placebo 2.6%, E6 0.8%). BFCL reads the empty reply as the end of the turn, so the turn's remaining calls never happen.
- **Diagnosis** (`src/scripts/diagnose_mt_apps.py`, aggregates only). The learnability verdict is confounded by this breakdown:
  - 9 of M4's 10 broken trained-app items had a capped empty step (placebo 1 of 5, E6 1 of 6). M4 fails in the first turn on 13 of 33 trained-app items (placebo 5) and passes 43% of turns before its first failure (placebo 61%, E6 62%).
  - At the failing turn M4 mostly leaves out a needed call (11 of 24 failures) or makes none (9); wrong arguments are 1. The calls it leaves out are well covered in training (22–36 calls each).
  - The training rows check out: 96% of the trained-group gold calls use a function seen in training (80% seen 5+ times); no renamed function leaks into the eval (0 of 545 calls); structure is close (median 3 turns and 8 calls per row vs 4 and 5 per test item); teacher thoughts are short (median 152 characters per calling step, 3 of 367 closing thoughts over 4,000). Thin spots: `list_all_airports` 0, `cancel_booking` 1, `verify_traveler_information` 1 training calls.
  - The cap is not copied from long thoughts. It tracks **teacher-only training**: E1 pilot 12.5%, E7 (no anchors) 8.8%, M4 14.5%, against 1–3% for every anchored adapter (E5 2.6% is E7's anchored parent). Teacher-only adapters also end training with higher loss (M4 1.44, E7 1.54, E1 1.55 vs 0.90–1.17).
  - The apps are not too hard: the base solves 18 of 33 trained-app items (held-out 2 of 29), and DeepSeek solved 149 of 258 written tasks.
  - **Next test:** M4 with anchors (the base's own passing traces on the renamed tasks). If the cap rate falls to 1–3% and the trained-app fix gap stays 0, learnability stands.
- **Memory vs multi-turn.** E6's memory fix gap is +23.7 (one habit, 1 turn, graded on the answer) against +10.9 [0.0, 21.7] for multi-turn (3–4 turns, every turn's state must match). Per-turn skill compounds: the placebo passes 61% of trained-app turns but 42% of the items.
  - The first eval stopped at its 3.5 h budget after 46 of 82 items. The other 36 were rerun (`data/eval/mt_apps_v1_rest.json`, greedy, merged); every item was generated in the end.
- **References.** E5 fixes 4/15 on the trained-app group and E6 5/27 on the held-out group, but both intervals touch 0.
- **Caveats.** The groups are small (15 base-wrong trained items). TripDesk rows are single-app only (TripDesk pairs exceeded the 10,240-token row limit), while 18 of the 33 trained-app items involve TravelAPI. The mixed group is reported but carries no claim.
- **Data:** 105 DeepSeek-solved rows (`data/train/sft_mtapps105_deepseek_med`), 32–36 per app; details in the plan's run log. Kernels: `zavcodes/cs682-train-mtapps105-deepseek-med-think`, `zavcodes/cs682-eval-mtapps-m4-mt-apps-v1` (+ `-rest`). Score: `uv run python -m src.scripts.score_mt_apps --model m4=<first>/per_case.jsonl,<rest>/per_case.jsonl`.

## 5b. Multi-turn with anchors and the student's own voice (E10, E11; declared 2026-12-09, before results)

- **Question.** Is E9's flat result a data-style problem that anchors or the student's own thinking can fix, or is the 2B student unable to learn app procedures from about 100 multi-turn rows? And does what it learns carry over to unseen apps?
- **E10 = M4 + anchors.** The same 105 DeepSeek rows, plus the base's own unaided passes (T 0.7, one try) on the other 153 valid written tasks for the same 4 renamed apps. Rows with any thought over 6,000 chars are dropped, so no anchor teaches the loop.
- **E11 = own voice + anchors.**
  - Same 105 tasks, same anchors, no teacher thinking.
  - Each row is the student's unaided pass if it has one. Otherwise it is a hinted pass: the task's reference calls (written with the task by DeepSeek, kept only if they run cleanly on the app and pass the checker) are appended to each user turn as a hidden reference, the reference is stripped from the row, and passes whose thought mentions it are rejected.
  - Code: `src/traingen/mtapps.py student` / `package-student`.
- **Student runs (2026-12-09, data only, no eval seen).**
  - Unaided base passes: 18 of 153 rest tasks (12%), but 43 of the 105 teacher tasks (41%); the tasks the teacher solved are the easier ones.
  - Hinted: 32 passes out of 105 tries, plus 37 passes rejected because the thought named the reference.
  - Rest anchors left after the 10,240-token limit: 11. That dose was too light next to 105 teacher rows, so **E10's anchors also include the base's unaided passes on the teacher's own tasks** (as E6 pairs a parent with its base trace).
  - E10 = 105 teacher + 48 anchors = 153 rows (`data/train/sft_mtapps153_anchors`).
  - E11, first pass: 55 own-voice rows on 61 covered tasks. A second hinted round (up to 2 more seeds) on the 44 uncovered tasks added 6 passes; most other tries leaked the reference.
  - E11 = 37 unaided + 24 hinted own-voice rows + 11 rest anchors = 72 rows (`data/train/sft_mtapps72_ownvoice`).
  - Caveat: only the 24 hinted rows hold calls the base could not already find, so E11 is a weaker app-learning test than E10. Its 2,048-token cap rate is still a clean read on the style question.
- **Same recipe and test as E9.** r16, lr 1e-4, 2 epochs, 10,240-token rows; `mt_apps_v1`, greedy, placebo and E5/E6 as references, f/b and gaps only.
- **Decision rules.**
  - *Loop:* E10's 2,048-token cap rate on base-right items falls from M4's level to the placebo's level.
  - *Learnability:* the trained-app fix gap over the placebo becomes positive with a 90% interval that clears 0 for E10 or E11. If both stay at 0 with the cap rate fixed, the student does not learn app procedures from this much data.
  - *Teacher style:* if E11 beats E10 on the trained group, the teacher's thinking style is what blocks learning.
  - *Transfer:* the held-out fix gap is read only if learnability holds. A held-out gain without a trained gain is a general multi-turn habit, not app learning.

- **Results (2026-12-09).** Test: `mt_apps_v1`, 82 multi-turn items (66 from eval_set_v1, 16 from dev_v1), base 57 wrong / 25 right, one greedy run each. Page: `docs/pages/2026-12-09_e10_e11_own_voice.html` (https://claude.ai/artifact/EncrEFz6LFFCmfzrQZGJq8).

  | all 82 | placebo | M4 (E9) | E10 | E11 |
  |---|---|---|---|---|
  | fixes / 57 | 3 | 1 | 3 | 10 |
  | breaks / 25 | 8 | 13 | 6 | 7 |
  | steps out of thinking room | 2.6% | 14.5% | 7.1% | 0.7% |

  - Fix gaps vs placebo, 95% item bootstrap:
    - E11: all +12.3 [3.2, 22.0]; held-out +14.8 [3.6, 29.6]; trained +6.7 [−16.7, 30.8].
    - E10: all 0.0 [−8.3, 8.5]; trained +13.3 [−10.5, 38.9]; held-out −3.7.
  - *Loop:* E10 halves it but stays at about 3× the placebo, so the rule is not met. E11 falls below the placebo.
  - *Learnability:* not shown; both trained-app intervals include 0. The trained group is tested under BFCL's original names, while training used the renamed copies.
  - *Teacher style:* E11 does not beat E10 on the trained group (2 vs 3 fixes). It does beat E10 on the loop and on held-out and overall fixes. Teacher thinking is what keeps the loop alive.
  - *Transfer:* E11's held-out gain clears 0 without a trained gain. By the rule, this is a general multi-turn habit, not app knowledge carried over.
  - Caveats: one run each and a small count (7 more fixes than the placebo out of 57). This is a further look at eval_set_v1, and the non-multi-turn items were not run.

## 5c. Hint distillation on the twins: the student's own trajectories, hint by DeepSeek or by Claude (E12; declared 2026-12-09, before any rollout)

- **Question.** Can the teacher's knowledge reach the student as a short hint during generation, with the training row in the student's own voice, on all four skills? And does it matter who writes the hint?
- **Who wrote what.**
  - **Tasks and gold answers:** Claude Code (Sonnet twin writers, `src/traingen/twins_v1/`); the same twin pool as E5/E6, every parent train_source. These run on our own apps (Pantry, Notebook, Agenda, HomeHub; `src/traingen/envs/`) and the memory scenarios. No BFCL app or tool name is used in training.
  - **Hints:**
    - E12-D: DeepSeek V4.1 Flash, medium effort, one call per task.
    - E12-C: Claude Code, as Sonnet subagents.
    - Both writers get the same brief (`twinhints.BRIEF`) and the same card: tools, user turns, start state, gold behaviour, and the base's failed attempt with its checker reason. They do not see the twin's "trap" note.
  - **Training traces:** the base Gemma 4 E2B (thinking on, T 0.7, BFCL prompt mode, up to 3 tries), with the hint appended to each user turn as `[Mentor's whisper, unseen by the user: … ]`. Before the row is saved the hint is removed. A pass is rejected if its thought uses a marker word ("mentor", "whisper", "hint", …); these words appear in 0 of 789 unhinted base thoughts.
- **The hint is guidance, not the answer.** At most 45 words per user turn. A hint may name a tool or a single value but must not write out a call; `check_hints` rejects call syntax. With answer-style hints both writers would hand over the same gold calls, and the comparison would measure nothing.
- **Data** (`src/traingen/twinhints.py pool`):
  - **Hint tasks:** targeted twins the base failed on its first sample. Every memory (131) and multi-turn (88) twin, plus the relevance (14) and single-turn (18) twins of E5's 280 set.
  - **Shared rows,** the base's own unaided passes, identical in both arms:
    - memory 20 = 9 anchors + 11 pass-then-fail;
    - multi-turn 32 = 26 + 6;
    - relevance 20;
    - single-turn 20.
  - **Arms are matched.** For each skill both arms keep the same number of hinted passes, taking tasks both arms passed first. Expected size: about 200 rows per arm.
  - **Limits:** rows with a thought over 6,000 chars or over 10,240 tokens are dropped.
- **Synthetic example.**
  - User turn: "Add two of the oat milk to my basket and use my winter code."
  - Gold: `find_groceries(keyword='oat milk')`, then `basket_add(sku='d213', quantity=2)`, then `use_promo(code='WINTER15')`.
  - Hint: "Search first; the SKU comes from the search result. The code is in your account notes."
  - Row: the user turn without the hint, followed by the base's own thoughts and calls.
  - At test the model sees BFCL's own apps and tool names, unchanged.
- **Recipe and test.**
  - Recipe as E5: r16, lr 1e-4, 2 epochs, 10,240-token rows, `--types ABCD`.
  - Test: **dev_v1 first** (181 items, greedy). References: the placebo (`cs682-eval-placebo200-dev-v1`) and E5 (`cs682-eval-twins280-deepseek-med-dev-v1`, the same twin tasks with DeepSeek's own rows).
  - Reported: per-skill f/b gaps, d gap, failure types and the 2,048-token cap rate.
- **Decision rules.**
  - *Hint distillation works:* an E12 arm's dev f gap over the placebo clears 0, with no larger break gap than E5.
  - *Writer matters:* E12-D and E12-C differ by more than dev noise (about 9 d points). Inside that band the writers tie.
  - *Own voice vs teacher rows:* compare with E5 on the memory and multi-turn fix counts and the cap rate. The tasks are the same, but E5 has more targeted rows.
  - The yield (hinted passes per task) is reported per writer as a result in itself.
- **Run 1, whisper delivery (2026-12-09; failed the leak check, kept in `data/train/twinhints_v1/whisper/`).**
  - 718 attempts per arm on 6 Kaggle T4s, about 4 h.
  - **The hints work.** Tasks solved with a hint, out of tasks the base had failed:

    | | memory (131) | multi-turn (88) | relevance (14) | single-turn (18) |
    |---|---|---|---|---|
    | DeepSeek hint | 101 | 36 | 14 | 16 |
    | Claude hint | 98 | 43 | 12 | 15 |

  - **But the passing attempts mostly narrate the hint:** 366 (DeepSeek) and 348 (Claude) correct attempts say "the mentor's whisper suggests …" in the thought. Only 27 and 25 tasks pass cleanly, 3 of them memory.
  - Training on those rows would teach the student to cite a hint that is absent at test. Cutting the sentences out would edit the thought. Neither was done.
- **Run 2, prefill delivery (changed 2026-12-09, before any training).**
  - The prompt is untouched. On the first step of each hinted turn the student server opens the thought channel with the hint text (`<|channel>thought\n{hint}\n`), and the student continues the thought itself (`thought_prefix` in `kaggle/src/server.py` and `src/llm/mac_server.py`; `TWINHINT_MODE=prefill`, the default, in `bfcl_bridge.py`).
  - **What changes in the row:** the hint is the first sentence of that step's thought, written by the hint writer; the rest of the thought and every call are the base's own. The distilled hint therefore sits *inside* the trained thought. Under the whisper design it would have shaped the thought without appearing in it.
  - The leak check is unchanged. Rows are tagged `hint_mode`; `thought_source` reads "base, opened by the {arm} hint".
  - Local smoke test, one task per skill, DeepSeek hints: 4/4 passed clean.

- **Training (2026-12-09).** 229 rows per arm (`data/train/sft_twinhint229_{deepseek,claude}`): 138 hinted own passes (memory 86, multi-turn 27, relevance 12, single-turn 13) plus 91 shared rows. Run 2 clean passes per task, DeepSeek / Claude hint: memory 93 / 86 of 131, multi-turn 27 / 29 of 88, relevance 14 / 13 of 14, single-turn 13 / 13 of 18. Recipe as E5; Kaggle `langzhelu/cs682-train-twinhint-deepseek-think`, `shashankbhatt/cs682-train-twinhint-claude-think`.
- **Results on dev_v1 (2026-12-10).** Runs `cs682-eval-twinhint-{deepseek,claude}-dev-v1`. Page: `docs/pages/2026-12-10_e12_hint_distillation.html` (https://claude.ai/artifact/BDTEJjtTQrCVbRAtwTKqjq).

  | dev_v1 (105 wrong / 76 right) | fixed | broken | f gap | b gap | d gap | memory f gap | cap rate |
  |---|---|---|---|---|---|---|---|
  | placebo | 20 | 8 | — | — | — | — | 4 / 352 |
  | E5 (DeepSeek rows, 280) | 34 | 6 | +13.3 [2.8, 23.1] | −2.6 | +17.6 [8.6, 25.9] | +45.8 [16.7, 70.8] | 11 / 429 |
  | E12-D (DeepSeek hint) | 27 | 9 | +6.7 [−1.9, 15.0] | +1.3 | +7.8 [−0.8, 15.9] | +25.0 [0, 50] | 5 / 404 |
  | E12-C (Claude hint) | 24 | 9 | +3.8 [−3.8, 11.3] | +1.3 | +6.3 [0.1, 12.7] | +16.7 [4.2, 33.3] | 4 / 401 |

  - *Hint distillation works:* **not met.** Neither arm's overall f gap clears 0, and both break gaps exceed E5's. The gain is memory; relevance fixes fall below the placebo (3 and 4 vs 7; f gap −13.3, −10.0).
  - *Writer matters:* **no, the writers tie.** Claude arm minus DeepSeek arm, paired: d −1.5 [−10.1, 6.9], f −2.9, b 0.
  - *Own voice vs teacher rows:* E5 fixes more memory items (13 vs 8 and 6). Multi-turn is level (2 vs 2 and 1). The own-voice arms keep the 2,048-token cap rate at the placebo's level, while E5 more than doubles it.
  - By the rule, no E12 arm goes to eval_set_v1. E5 remains the best dev result.

## 5d. Cascade: own pass, else hinted own pass, else teacher (E13; declared 2026-12-10, before any E13 rollout)

- **Question.** Does a per-task cascade beat or match E5 (DeepSeek rows + anchors) on the same tasks? Each task gets the first clean row from this order:
  1. the base's own unaided pass;
  2. the base's pass with a DeepSeek hint opening its thought;
  3. DeepSeek's own verified trajectory.

  Asked by the user after E12. E12 showed hinted own rows alone teach less than teacher rows. E13 keeps a teacher row wherever the student cannot produce one.
- **Who wrote what.**
  - **Tasks and gold answers:** Claude Code (Sonnet twin writers), E5's exact 280 twins (`sft_twins280_manifest.json`), every parent train_source. No new twins.
    - Multi-turn tasks run only on our own apps (Pantry, Notebook, Agenda, HomeHub).
    - Memory tasks run on the **renamed memory API** of E8 (`memory_renamed.py`: Pinned Notes / Notebook, new tool, parameter and result names).
  - **Hints:** DeepSeek V4.1 Flash, medium effort (E12 showed the writers tie; DeepSeek also writes the teacher rows).
    - Non-memory: E12's run-2 hints and passes.
    - Memory: new hints from a renamed-interface card (`cascade.card`), with the base's failed renamed-API try. The E12 memory hints name BFCL's tiers ("archival memory", "keys"), so they are rewritten by the writer, not edited.
  - **Rows:**
    - own rows: the base Gemma 4 E2B (thinking on, T 0.7, BFCL prompt mode, prefill hint delivery);
    - teacher rows: the E5 row (non-memory) or the E8 row (memory), unchanged.
- **Cascade per task** (`src/traingen/cascade.py`). A row with a thought over 6,000 chars or over the token limit falls through to the next stage.

  | E5 role | stage 1 | stage 2 | stage 3 |
  |---|---|---|---|
  | anchor | E5 anchor row (memory: E8's renamed-API base pass) | – | – |
  | targeted, non-memory | twins base sample, if it passed | E12 run 2 DeepSeek-hinted pass | E5 DeepSeek row |
  | targeted memory (and 2 memory anchors with no E8 renamed pass) | one unaided renamed-API try | up to 3 hinted renamed-API tries | E8 DeepSeek row |

- **New compute:**
  - Memory: 82 unaided tries (Kaggle, `cs682_cascade_rollouts_none`), then DeepSeek hints for the failures, then up to 3 hinted tries each (`cs682_cascade_rollouts_hint_p*`).
  - Everything else is reused. Expected size: about 280 rows (E8 lost 3 unsolved memory twins; the cascade may recover them).
- **Synthetic example (memory, renamed).**
  - User: "What's the name of my climbing gym?"
  - Gold: `notebook_find(phrase='climbing gym')`, then `notebook_read(label='climbing_gym')`, then `{'answer': 'Boulder Barn', ...}`.
  - Hint: "The gym is a saved detail, not a pinned one. Search the Notebook labels for it and read the matching note before you answer."
  - At test the model sees BFCL's own memory tools (`archival_memory_key_search`, `archival_memory_retrieve`), unchanged.
- **Recipe and test.**
  - Recipe as E5 (r16, lr 1e-4, 2 epochs, 10,240-token rows, `--types ABCD`); Kaggle `zavcodes/cs682-train-cascade-think`.
  - Test: dev_v1 first, references placebo, E5 and E8.
- **Decision rule for the final eval set.**
  - Run eval_set_v1 (613 items, about 10 h on one T4) if E13's dev d gap to the placebo is at least E5's minus the dev noise band, i.e. ≥ +8.6 (E5 +17.6, noise about 9 points).
  - Its overall f gap interval must also clear 0.
  - That would be the fourth look at eval_set_v1 (after placebo, E5, E6), reported as such.
- **Data (2026-12-10, before training).**
  - Renamed-API memory, 82 twins:
    - unaided pass on one try: 9;
    - DeepSeek hints for the other 73 (all checked, $0.012);
    - hinted pass within 3 tries: 39 of 73 (168 attempts, 0 leak rejections).
  - Set: `data/train/sft_cascade279_deepseek` (279 rows; Kaggle `zavcodes/cs682-train-cascade279-deepseek`).

    | skill | anchor | own unaided | own hinted | teacher |
    |---|---|---|---|---|
    | memory (86) | 5 | 9 | 39 | 33 |
    | multi-turn (78) | 23 | 3 | 21 | 31 |
    | relevance (51) | 33 | 4 | 12 | 2 |
    | single-turn (64) | 38 | 8 | 13 | 5 |
    | **all (279)** | **99** | **24** | **85** | **71** |

  - Unsolved at every stage: 1 memory twin.
  - 2 hinted relevance rows fell through to the teacher (thought over 6,000 chars).
  - Compared with E5, 108 of E5's 179 teacher rows become the student's own rows.
- **Result on dev_v1 (2026-12-10; `data/results/kaggle/cs682-eval-cascade-dev-v1`).** Gaps to the placebo, 95% family bootstrap:

  | run | fix / brk | f gap | d gap | memory f gap | cap |
  |---|---|---|---|---|---|
  | E5 teacher + anchors | 34 / 6 | +13.3 [2.8, 23.1] | +17.6 [8.6, 25.9] | +45.8 | 2.6% |
  | E8 renamed memory | 29 / 10 | +8.6 [0.0, 17.5] | +8.3 [1.2, 15.9] | +41.7 | 2.1% |
  | E12-D hint rows | 27 / 9 | +6.7 [−1.9, 15.0] | +7.8 [−0.8, 15.9] | +25.0 | 1.2% |
  | **E13 cascade** | **23 / 9** | **+2.9 [−6.7, 12.4]** | **+5.1 [−0.7, 11.1]** | **+8.3** | **1.6%** |

  - **Decision rule not met** (d gap +5.1 < +8.6; f gap interval spans 0), so eval_set_v1 was **not** run for E13. eval_set_v1 looks stay at placebo, E5, E6 (+ E9 multi-turn).
  - Paired against E5 on the same items: d −12.5 [−19.9, −4.9], f −10.5 [−18.3, −2.8]; almost all of it is memory (d −33.9 [−52.7, −15.1]). Against E8 (same renamed memory API, teacher rows): memory f −33.3 [−58.3, −8.3], overall d −3.2 [−9.8, 3.9].
  - Memory: E13 fixes 4 of 24 base-wrong memory items (E5 13, E8 12, placebo 2). Still wrong: 13 search-then-wrong, 4 no search, 2 fact never stored. E5 and E8 fixed 3–4 "fact never stored" items; E13 fixed none.
  - Elsewhere E13 ≈ E5: single-turn fixes and breaks match, relevance fixes 7 (as E5), multi-turn breaks 2 of 5 (E5 0, placebo 2).
  - Reading: with the renamed API held fixed (E8 vs E13), replacing 48 of 86 teacher memory rows by the student's own (mostly hinted) rows removes most of the memory gain. The student's own memory traces carry the hint's strategy but not the teacher's habits (store facts as they come, read the matching entry before answering), and those habits are what transfer. Own rows keep the cap rate low (1.6% vs 2.6%) but that does not buy accuracy here.

## 6. Limitations

- **Fragile labels.** Each base label comes from one greedy run. The placebo controls for this on average, not per item.
- **One benchmark, one student.** The transfer suite is still BFCL, and all claims are for Gemma 4 E2B with one recipe.
- **Most of d is memory**, from two held-out scenarios.
- **Small dev set.** Dev noise is about 9 d points, so dev cannot rank close variants.
- **Eval-set looks.** E5, E6 and the placebo are three looks at eval_set_v1; E9 is a fourth, multi-turn only.
- **Training on BFCL apps.** E9's trained-app group trains on BFCL's app behaviour, so it is reported as an upper bound only.

## 7. Related work (details in [references](references.md))

**What is new here, stated as a case study.**
- **A placebo for tool-use distillation.** Failure-driven data papers (LoopTool, FUSE, PaDA-Agent, LLM2LLM, Targeted Data Generation) report gains against the base. We found none with a placebo.
- **Where the cost lands.** The break gap is about +0.7 in distribution vs about +19 off it, despite a clean leak check.
- **The mechanism.** The action transfers without its condition, and an untrained neighbouring skill degrades.

**Known already.**
- When to call: When2Call, which finds preference optimisation beats SFT.
- Tool overuse: SMART; Alignment for Efficient Tool Calling; RADAR.
- Name and format overfitting: Hammer, STAR.
- SFT vs RL transfer: ToolRL, and a controlled 2026 study finding the gap small.
