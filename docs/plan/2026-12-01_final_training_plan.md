# Final training plan (2026-12-01, revised after the self-check)

One final adapter, built from what E0–E8 showed. Runs: `docs/experiments.md`. Earlier step list: `2026-12-01_next_plan.md` (P1–P5); this plan picks from it and changes one call (see "Revised" below).

## Status after the self-check (2026-12-01): F1 on hold

The self-check ([Skills or the Test?](https://claude.ai/artifact/GkP4MNk2xQgzZ3uP7fHLhe)) asked whether the twin method teaches transferable tool-use skills or only the BFCL score.

**Findings**
- **No test item is used.** All 558 twin parents are train_source; eval and dev families are closed to training; memory scenarios are disjoint (train: customer, student; dev: notetaker; eval: finance, healthcare).
- **Twins are rewritten BFCL training items.** Each keeps its parent's trap and often its sentence pattern, with new names. So the claim we can make is transfer within BFCL.
- **Gains are skills, not grader conventions.** On held-out (totals by failure type), behaviour failures are fixed at 21% / 22% (E5 / E6) vs the placebo's 13%, and argument failures at 33% / 36% vs 15%. BFCL convention failures (exact surface form, syntax) are fixed at 22% / 33% vs 27%. 114 of 558 twins targeted those conventions.
- **Transfer reaches some steps but not others.**
  - New tools and a renamed memory API: shown.
  - A different multi-turn app: fails.
  - Outside BFCL: not tested.
- **Eval caveats.**
  - The headline d is mostly memory (E6: +8.2 of +8.5).
  - The memory interval is clustered per item, though the held-out memory items come from 2 scenarios.
  - Dev noise is about 9 d points.

**Decision.** F1's multi-turn block, renamed copies of BFCL's own apps, trains on the test environment's exact behaviour. It would raise the score without showing a skill, so it is on hold. It may run later only as a labelled within-environment result. The plan below replaces it.

### T0 result (2026-12-02): fails

On 260 untouched BFCL items (memory_rec_sum on finance and healthcare, simple_java, simple_javascript, 60 multi_turn_miss items; memory_vector void because its encoder download failed), gaps to the placebo, E5 / E6:

| block | f gap | b gap |
|---|---|---|
| memory, summary backend (22 wrong / 28 right) | −40.9 / −40.9 | +28.6 / +14.3 |
| Java (38 / 62) | 0.0 / 0.0 | +3.2 / +1.6 |
| JavaScript (17 / 33) | +5.9 / 0.0 | +12.1 / +12.1 |
| multi-turn, ask when missing (45 / 15) | +2.2 / +2.2 | +33.3 / +46.7 |
| all, equal weight | **−8.2 / −9.7** | **+19.3 / +18.7** |

- The pre-declared test (transfer gap to the placebo above zero) fails for both adapters. Fixes are at the placebo's level (E5 11, E6 10, placebo 18) and breaks about double (39, 36 vs 20). Without memory it is the same: fixes 10 / 9 vs 8, breaks 19 / 20 vs 8.
- **Memory.** The read habit transfers to a new memory API: E5 and E6 call `memory_retrieve` before answering on 40 / 30 of 50 questions (base 1, placebo 3). The write side does not: they re-append text already stored, so facts fall off the summary's size cap. Training taught "search before answering" on the key-value backend and never "store compactly". Each scenario's summary is built once per run, so this block has 2 independent builds per run and its interval is too narrow.
- **Java / JavaScript.** No fixes beyond the placebo; a few more breaks. The argument-type twins were all Python-typed.
- **Ask when missing.** No gain; more breaks (only 15 base-right items, wide intervals).
- Timeouts at the 3 h cap left 9 / 11 miss_func items ungenerated (counted wrong); dropping them keeps the all-block f gap at −8.8 / −9.6.
- Look-count note: the agent opened two summary-backend outputs from the healthcare scenario to find the cause. Those questions mirror eval_set_v1's held-out memory questions, so no T1 memory task may be written from finance or healthcare content (already a rule; restated).

**What this changes for T1.**
- T1 is required, and T0's suite is its pre-declared test (diagnosis above used only totals plus the two outputs noted).
- Add skills T0 exposed: store memory compactly (no re-appending), and ask for a missing parameter or a missing tool instead of guessing. Include a summary-style memory API among the invented ones, built from training personas only.
- Keep Java and JavaScript out of training so they stay a clean new-format test; argument-type rows should vary types and formats more widely on invented Python APIs.
- E5/E6 stay valid as within-BFCL results (rung 1–2), and the poster must say they do not transfer off-distribution.

**Superseded for T1–T2 by [`2026-12-02_contrastive_skill_plan.md`](2026-12-02_contrastive_skill_plan.md).**

### New order

1. **T0. Transfer suite (no training).**
   - Sets never used for training or choices:
     - BFCL memory with the vector and recursive-summary backends, on the held-out scenarios;
     - `simple_java` and `simple_javascript`;
     - `multi_turn_miss_param` and `multi_turn_miss_func`, without the 18 conversations used as parents.
   - Run base, placebo, E5 and E6 on it.
   - Report f, b and d with the gaps to the placebo, as for eval_set_v1.
2. **T1. Skill-first data.**
   - Six skills:
     - abstain when no tool fits;
     - look up before acting;
     - get argument types right;
     - search memory before answering;
     - check the state and recover from errors;
     - finish every sub-request.
   - Tasks run on many invented APIs and on our own apps, several per skill.
   - BFCL train_source failures set only which skills and how many rows, not sentence patterns. A new check rejects tasks that copy a parent's structure.
   - Drop the convention twins.
   - DeepSeek teacher, anchors kept, about 512 rows.
3. **T2. Pre-declared comparison.**
   - Train S1 on the skill-first set.
   - Compare S1, E6 and the placebo on eval_set_v1 and on the transfer suite.
   - Declared now: the method counts as skill transfer only if its transfer-suite gap to the placebo is above zero.
4. **T3 (optional). One benchmark outside BFCL.** Candidates: API-Bank level 1, NexusRaven, or τ-bench retail with a simulated user. Check offline scoring and the licence first. Use it as a test only.
5. **Eval fixes now.**
   - Cluster memory intervals by scenario and report memory per scenario.
   - Report d with and without memory.
   - Do not rank on dev below its noise.

The sections below are the F1 plan as first written, kept for the record.

## What the experiments decide

| lever | evidence | decision for the final run |
|---|---|---|
| teacher | E3b: DeepSeek +13.3 vs Gemma 31B +3.8 (dev f gap) | DeepSeek V4.1 Flash, medium effort. Kimi only as the one-call fallback |
| recipe | E4: 3 ep / lr 2e-4 fixes less | keep r16, lr 1e-4, 2 epochs, seed 3407 |
| rows | E6: 512 > 280 on held-out (d +8.5 vs +4.5) | start from the 512-row set |
| anchors | E7: without them relevance fixes 7 → 1, memory 13 → 9, d +7.6 vs +14.7 | keep about 1 anchor per 2 targeted rows |
| memory API | E8: renamed API keeps the memory f gap (+41.7 vs +45.8) | all memory rows on the renamed API, so no training row names a BFCL tool |
| where the points are | value table in `next_plan.md` | multi-turn (+0.38 per fix, 37 reachable after E5) and memory (+0.59 per fix) |
| dev_v1 | E8 vs E5: 15 of 156 non-memory items flip with identical data; dev ranked E5 > E6, held-out the reverse | dev is a sanity gate only; it cannot pick between variants a few points apart |

## Revised: multi-turn on renamed copies of BFCL's apps

E8 shows that a renamed API with the same behaviour transfers (memory), while our own apps with different behaviour do not (multi-turn: 7 of 46 fixed with 105 rows). The multi-turn failures we can read on dev are app procedure: `grep` rather than `cat` to extract lines, read the watchlist before adding, look up an id before messaging. So the best lever is E8's method applied to multi-turn:

- Wrap BFCL's 8 multi-turn app classes the way `src/traingen/memory_renamed.py` wraps the memory class. Use composition, new tool names, parameter names and result fields, and keep the behaviour identical.
- The 18 train_source multi-turn parents cover all 8 apps (TradingBot 9, GorillaFileSystem 6, TwitterAPI 3, TicketAPI 3, MathAPI 3, MessageAPI 2, TravelAPI 2, VehicleControlAPI 1).
- The leak check runs unchanged: renamed names pass, and task text, 8-grams, TF-IDF and initial states are still checked against all of BFCL. No exemption is needed, unlike P1 as first written.
- This replaces "P2 before P1" from the E8 update: tool names did not matter, but behaviour did.
- Report the result as transfer within the same app behaviour, not across apps.

## The final training set (F1, about 700 rows)

| block | rows | source |
|---|---|---|
| E6's 512 rows | 512 | `sft_twins512_deepseek_med`; its 148 memory rows re-solved on the renamed API (61 more than E8 re-solved) |
| multi-turn on renamed BFCL apps | ~100 targeted + ~40 anchors | new twins, several per parent (new initial states and requests), weighted to state and response mismatch, plus error-then-retry turns; few step-limit rows |
| memory tie-break and re-search | ~40 targeted + ~10 anchors | P3: sibling keys that tie, and a top key that is wrong and needs a second search; parents from the 33 train_source "searched, still wrong" items |
| not added | – | more single-turn or relevance fix rows (0.04 points per fix); the 138 items no teacher solves |

The roles follow `twins.py`: the base is sampled up to 2×, and each twin becomes targeted or an anchor as usual. DeepSeek costs about $0.05 per 100 rows.

## Steps

1. Write `src/traingen/bfcl_apps_renamed.py` (8 wrappers, an interface map in the docstring, and a gold self-check that each wrapped call returns the same state as BFCL's call).
2. Write the multi-turn and memory twins with Sonnet writers (`twin_writer_brief.md`), then run `twins check --module` and the leak check.
3. Run `twins pipeline`: base check on the local server (one request at a time, watch RAM), then DeepSeek teach.
4. Re-solve E6's 61 extra memory twins on the renamed API (as E8 did).
5. Package F1 with `package_twins` and train it on Kaggle with the fixed recipe.
6. Run F1 on dev_v1 against the placebo, as a sanity gate: it should not lose memory or multi-turn against E6 by more than dev's spread.
7. **Declare F1 the final candidate in `docs/experiments.md` before step 8.**
8. Run F1 on eval_set_v1 once (the fourth look), and report E5 (pre-declared main), E6 and F1 side by side.

Optional, if Kaggle time remains: a second seed of F1 on dev, to measure the spread instead of estimating it. P5 (DPO on the stored base failures) is a separate run after F1 and is not part of the final claim.

## Expected gain (rough)

- Multi-turn fixes 7 → about 14 of 46: about +2.7 d.
- Memory 15 → about 19 of 38: about +2.4 d.
- If breaks stay at E6's level, d rises from +8.5 to about +13.

This is a guess from the value table, not a result. A multi-turn gain of this size has a wide interval on 46 items.

## Guardrails (unchanged)

- Parents only from `train_source` (`data/eval/assignment_v1.json`).
- Never open eval_set_v1 items.
- Never use as parents the 100 unlabelled multi_turn_base items or the miss-function, miss-parameter and long-context sets.
- Leak check against all of BFCL V4.
- Log every eval_set_v1 run.
