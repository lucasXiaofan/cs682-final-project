# Why memory improved and multi-turn and single-turn did not (2026-12-01)

**Question.** The DeepSeek-280 adapter (280 twin rows, 2 epochs, lr 1e-4) gains a lot on memory, some on relevance, and
almost nothing on single-turn or multi-turn. Why, and should the training twins change?

**Data used.**
- Runs:
  - `results/kaggle/cs682-eval-twins280-deepseek-med-{eval-set-v1,dev-v1}/`
  - placebo `cs682-eval-placebo200-{eval-set-v1,dev-v1}/`
- Training rows: `data/train/twins.json` and `sft_twins280_manifest.json`.
- eval_set_v1 is used **only as aggregate counts** (per failure type, per teacher outcome), never item by item.
- Each base-wrong eval item carries a failure-type label from the failure taxonomy, plus whether a teacher solved it (`teacher` field).

## Summary

| capability | fix gap (eval) | main reason |
|---|---|---|
| memory | **+21** | training uses BFCL's own memory tools; one simple habit to learn; most rows; base is 90% wrong naturally, so every fix counts |
| relevance | **+11** | "ask, don't guess" twins carry over to "don't force a call" |
| single-turn | +0.7 | half the failures no teacher can fix; failure types with no training rows; base already 78% right, so breaks dominate d |
| multi-turn | +2.2 | the teacher solves 87% of failures, but training uses **different environments** from the test, and the teacher's habits (extra lookup calls) are copied |

**Answer.**
- **Multi-turn** twins should be improved: it is the capability with the most room left.
- **Single-turn and relevance** twins should not get more effort.
- **Memory** works; only trim its mix.
- The 512-row dev result (§8) suggested more rows of the same kind do not help multi-turn. On held-out (`teacher_search.md` §6g), 512 rows fix 7 of 46 multi-turn failures vs 3, and add single-turn fixes; dev was too small to show it.

## 1. The metric explains part of it

d = (1 − p)·f − p·b, where p is the base's natural accuracy on that capability. The base is already right on most
single-turn and relevance items, so d there is mostly about **not breaking**. On memory the base is almost always wrong,
so d is almost all **fixing**.

| capability | p (base natural accuracy) | weight on fixes (1 − p) | weight on breaks (p) | largest possible d |
|---|---|---|---|---|
| memory | 0.10 | 0.90 | 0.10 | +90 |
| multi-turn | 0.31 | 0.69 | 0.31 | +69 |
| single-turn | 0.78 | 0.22 | 0.78 | +22 |
| relevance | 0.85 | 0.15 | 0.85 | +15 |

Even a perfect single-turn adapter could add only 22 points, and one break costs 3.6 times as much as one fix gains. So
a large d was never available on single-turn or relevance. It is available on memory and multi-turn.

## 2. How much a teacher could fix

Base-wrong items on eval_set_v1, split by whether DeepSeek or Kimi solved them during labelling:

| capability | base-wrong | teacher solved | fixed: model / placebo (teacher solved) | fixed: model / placebo (unsolved) |
|---|---|---|---|---|
| single-turn | 150 | 75 (50%) | 30 / 26 | 5 / 8 |
| relevance | 99 | 33 (33%) | 11 / 5 | 13 / 8 |
| multi-turn | 46 | **40 (87%)** | **3 / 2** | 0 / 0 |
| memory | 38 | 28 (74%) | **13 / 6** | 1 / 0 |

- **Single-turn and relevance:** half to two-thirds of the failures are items no teacher solves. These are mostly strict
  or ambiguous golds, so distillation cannot fix them. That is a hard ceiling.
- **Multi-turn:** the teacher solves almost every failure, yet the student fixes 3 of 40. The gap is not in the data's
  reach; **the student is not learning what the teacher does.** This is the biggest open opportunity.
- **Memory:** the student fixes 13 of the 28 the teacher can do. Distillation works here.

## 3. Memory: why it works

1. **Same environment in training and test.** Memory twins run on BFCL's own `MemoryAPI_kv`
   (`src/traingen/memory_env.py`): the same tools, system prompt, BM25 key search and error strings. Only the persona and
   the facts are new. What the student learns is exactly what the test asks.
2. **One habit to learn.** The main failure is answering "I don't know" without searching memory, labelled
   `mem_no_search_fact_in_archival`: 22 of the 38 eval failures. Every teacher row shows the same fix: search archival
   memory, then answer. The model fixed 11 of 22 of these, the placebo 5.
3. **The most data.** 80 targeted rows, 38% of training tokens.
4. **The metric counts it fully:** see §1.

**Weak spots.**
- `mem_searched_still_wrong` (13 eval failures) has the most training rows (35) but gains only 3 vs. 1. Finding the
  right sibling key is harder than remembering to search.
- `mem_fact_never_stored` has 18 rows (38 in the 512 set) but only 3 eval items, so most of those rows are spent on a
  rare case.

## 4. Multi-turn: why it does not work

1. **Different environments.** To pass the leak check, multi-turn twins run on four new environments: NotebookAPI,
   AgendaAPI, PantryShopAPI, HomeHubAPI (`src/traingen/envs/`). None of BFCL's 8 classes or method names is reused. The
   eval uses BFCL's environments: TravelAPI 21 items, VehicleControlAPI 19, MessageAPI 14, GorillaFileSystem 14,
   TwitterAPI 13, TradingBot 12, TicketAPI 9, MathAPI 7.
   - What fails there is mostly environment-specific: which call needs a prior login or lookup, what an id or unit
     means, how state must end up.
   - 55 rows on four other APIs do not teach that. Unlike memory, the skill does not carry over.
2. **Failure-type mix does not match the test.**

   | failure type | eval failures | targeted training rows (280) | (512) |
   |---|---|---|---|
   | mt_state_mismatch | 27 | 20 | 33 |
   | mt_exec_response_mismatch | 11 | 5 | 5 |
   | mt_empty_turn_asks_user | 6 | 9 | 11 |
   | mt_step_limit_loop | 2 | **18** | **24** |

   Step-limit loops are a third of the multi-turn rows but 2 of 46 eval failures. `exec_response_mismatch` (the model
   leaves out a call whose result the user asked for) is under-covered.
3. **The student copies the teacher's extra lookups.**
   - In 78% of the teacher's multi-turn rows, DeepSeek makes calls beyond the gold path: about 2 per item (7.7 vs. 5.7).
     They are almost all reads: `room_devices`, `find_groceries`, `room_list`, `show_folders`.
   - The base's own anchors add only 0.7.
   - After training, the student takes more steps per multi-turn item: 12.1 vs. 9.2 for the placebo on eval_set_v1, and
     10.2 vs. 9.2 on dev.
   - More steps means more chances to change state wrongly or run out of steps. This is a plausible cause of the extra
     breaks (9 of 20 base-right items vs. the placebo's 6). That difference is **not significant** (b gap +15, 95% CI
     [−15, 45]): the placebo already breaks 30%, and multi-turn has only 20 base-right items.
4. **Long rows, few of them.** About 7,300 tokens per targeted row, so 51% of all training tokens come from only 55
   multi-turn examples spread over four environments.

## 5. Single-turn: why it does not change

1. **Half the failures cannot be fixed by distillation:** see §2.
2. **Many failure types have no targeted rows.** Twins of `malformed_call_syntax`, `missing_param`, `wrong_function`,
   `prose_instead_of_call` and similar parents all became anchors: the base solved the twin twice. The base fails these
   on BFCL's specific items, not as a general skill, so no targeted row exists for them (39 eval failures).
3. **Where there are rows, it partly works.**
   - `type_slip`: 7 rows, fixed 10 of 16 vs. the placebo's 4. A real gain.
   - `value_surface_form`: 14 rows, fixed 8 of 45 vs. the placebo's 10. No gain. The "right" surface form (a city with or
     without its state, a date format) depends on each BFCL gold's convention, so a rule learned from twins does not
     match the test's gold.
4. **The metric:** p = 0.78, so breaks dominate; see §1. The adapter's single-turn breaks match the placebo (8.7% vs. 8.0%).

## 6. Relevance: a gain from an unexpected source

- Every eval relevance failure is `forced_call_irrelevance`: the base calls a tool when none fits.
- The targeted training rows are almost all **ASK** twins: a fitting tool with a required value missing, so ask for it.
  17 of 18 rows in the 280 set.
- The near-miss twins, which are the closer match, became anchors, because the base handled them.
- Still, the model fixed 24 vs. 13. It gained on both teacher-solved items (11 vs. 5) and unsolved ones (13 vs. 8).
- **"Don't call when you can't fill the call properly" seems to transfer to "don't force a call".** Dev showed no gain
  (7 vs. 7, only 30 items).
- 66 of 99 failures are teacher-unsolved, and p = 0.85, so there is little d left to win.

## 7. Correction: eval runtime

The eval_set_v1 run took 10.2 h. This was **not** mainly the adapter.
- On dev, the adapter generates at the same speed as the placebo: 27.5 vs. 28.7 tokens/s on live_multiple.
- Its replies are 1.2–2.8× longer.
- On the teammate's Kaggle machine it ran at 5.9 tokens/s, against the placebo's 28.0 on the user's account, and one GPU
  got most of the work.
- The eval notebook now uses a shared work queue (`kaggle/notebooks/build.py`). Machine speed is outside our control.

## 8. Recommendations

**512-row dev result (2026-12-01, `teacher_search.md` §6e):** no better than 280. The fix gap is +10.5 vs. +13.3, and d is
+9.0 vs. +14.7; the difference is 3 fixes and 3 breaks. The 24 extra multi-turn rows did not move multi-turn (1 of 11 fixed).
More rows of the same kind do not help, which supports changing *what* the multi-turn twins teach (priorities 1–3) rather than
adding more of them.

**512-row held-out result (2026-12-01, `teacher_search.md` §6g):** better than 280: f gap +9.9 vs +6.3, d +8.5 vs +4.5. Single-turn gains significantly (paired f +8.7, b −4.7 vs 280); multi-turn fixes 7 of 46 vs 3. More rows do help, but slowly: the multi-turn fix rate is still 15%, against 87% the teacher solves.

| priority | change | why |
|---|---|---|
| 1 | **Multi-turn environments closer to BFCL's mechanics**, with new names (leak check still applies). Add a booking env (sign-in, card or account id, price and currency lookups) and a messaging/social env (log in, look up a user id, then post or send). Make the notebook env path-relative like a file system (current folder, move and copy by path). | 87% of eval multi-turn failures are teacher-solvable. The current four envs do not share the eval's preconditions and id lookups. |
| 2 | **Rebalance multi-turn traps:** fewer step-limit twins (24 rows vs. 2 eval items), more `exec_response_mismatch` (a read the user asks for whose result must be reported) and `state_mismatch` twins. | Match the eval's failure mix (§4.2). |
| 3 | **Among the teacher's passing attempts, prefer the one with the fewest extra calls.** Selection only: trajectories and thoughts stay unedited, as the data rules require. | Stop the student from learning extra lookups (§4.3). |
| 4 | **Memory:** keep it as is. Write no more `mem_fact_never_stored` twins (38 rows for 3 eval items). New memory twins should target `mem_searched_still_wrong`: sibling keys, the right key on the second search. | Spend rows where eval failures are. |
| 5 | **Single-turn and relevance:** no new twins. Keep the `type_slip` rows (they work). Watch break rates. | Low ceiling and low weight in d (§1, §2). |

Do not change the training recipe: the stronger recipe overfitted (`teacher_search.md` §6c).
