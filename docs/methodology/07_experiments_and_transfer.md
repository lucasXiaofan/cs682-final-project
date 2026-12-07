# 07. Experiments, self-check and transfer (2026-12-02)

The details behind the poster (`poster/poster_a1.tex`) from E5 onward. The run ledger, with kernels, datasets and commands, is `docs/experiments.md`. The eval design is in [01](01_test_set.md) and the data pipeline in [02](02_training_data.md). Never quote eval_set_v1 ids here; every number is a total.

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

Scored with `uv run python -m src.scripts.score_eval_run <per_case> --set eval_set_v1 --placebo results/kaggle/cs682-eval-placebo200-eval-set-v1/per_case.jsonl`. Intervals are 95% family bootstrap (2,000 draws).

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
uv run python -m src.scripts.score_transfer --base results/kaggle/cs682-eval-transfer-v1-base/per_case.jsonl \
  --placebo results/kaggle/cs682-eval-transfer-v1-placebo/per_case.jsonl \
  --model e5=results/kaggle/cs682-eval-transfer-v1-e5/per_case.jsonl --model e6=results/kaggle/cs682-eval-transfer-v1-e6/per_case.jsonl \
  --exclude memory_vector            # add --generated-only for the timeout check
```
- Outputs: `results/kaggle/transfer_v1_score.txt` and `transfer_v1_score_generated_only.txt`.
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
