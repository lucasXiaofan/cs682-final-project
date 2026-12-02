# Finding a teacher for Gemma 4 E2B (2026-11-29)

**Question.** Which model should write the targeted training rows: the twins the base fails, where the row's target is a teacher trajectory that passes the checker?

**Short answer.**
- No teacher we tried writes thoughts as long as the student's own on single-turn and memory tasks.
- Kimi K3.1 Pro comes closest overall, and reaches 0.9× the base on multi-turn. It is the teacher, with **exactly one call per twin**.
- Gemma 4 31B is almost as long on single-turn and memory, and about 8× cheaper. It is the cheap alternative.
- With Kimi, the current 200-row set costs about **$4–15** in teacher calls, and a 1,000-row set about **$20–75**.
- The real bottleneck is the base-model difficulty check on the Mac (multi-turn), not the teacher bill.

Related: method in [02_training_data.md](../methodology/02_training_data.md) (rules 6 and 10). Twin table in [`data/train/twins.csv`](../../data/train/README.md).

## 1. What a teacher has to do

| criterion | why | how it is measured |
|---|---|---|
| **solve the twin** | a targeted row needs a verified target | the same checker as the base: BFCL rules, multi-turn end state, memory answer |
| **think about as long as the student** (≥ 0.5× the base, rule 6) | the pilot trained on DeepSeek thoughts about 9× shorter than the base's. It lost the thinking-mode gains: items only thinking solves broke at 35%. Small students learn best from reasoning close to their own length ([Li et al., 2025](https://arxiv.org/abs/2502.12143)) | characters of the model's **native** reasoning (`message.reasoning` from OpenRouter with `reasoning: {enabled: true}`), median per model turn |
| **return its reasoning reliably** | a row without a thought cannot teach thinking mode | share of calls with an empty reasoning field |
| **work in multi-step tool loops** | memory and multi-turn twins are 3–13 model turns | provider errors over the conversation |
| **cheap** | rows grow from 200 to 1,000 | OpenRouter `usage.cost` |

**Base reference** (the bnb student, thinking on, T 0.7, its own traces on the twins; per model turn):

| capability | base thought per turn (chars) | source |
|---|---:|---|
| single-turn / relevance | 1,150–1,500 | 22 one-step samples (median 1,152); 71 passing traces (1,500–1,516) |
| memory | 770–1,280 | passing traces 769 (11); one-step question samples 1,284 (26) |
| multi-turn | ~1,000 | 29 passing traces (996) |

The rule-6 floor is therefore about **575–750 characters per turn** for single-turn, **385–640** for memory, and **500** for multi-turn.

## 2. The probe

- **Items.** 10 accepted twins (4 single-turn, 4 memory, 2 multi-turn) from `data/train/twins_v1`.
- **Calls.** One call per twin (one rollout for multi-step), at T 0.6, through the real checker (`src/scripts/teacher_probe.py`).
- **Results.** In `results/analysis/teacher_probe_2026-11-29/`.
- **Caveat.** These 10 twins are ones DeepSeek had already solved, so solve rates here are optimistic. Thought length is the point of the probe.

| teacher (OpenRouter id) | price in / out per M | solved | single-turn thought per turn | memory | multi-turn | cost for 10 | verdict |
|---|---|---:|---:|---:|---:|---:|---|
| `deepseek/deepseek-v4.1-flash-1017` (accepted rows) | — | 10 | 175 (114–271) | 76 (66–95) | 342 (154–531) | ~$0.01 | too short everywhere (0.1–0.35×) |
| `qwen/qwen4-max` | $1.43 / 4.28 | 9 | 125 (88–265) | 156 (91–324) | 262 (235–288) | $0.062 | shorter than DeepSeek, 5× the cost |
| `minimax/minimax-m3.1-flash` | $0.08 / 0.30 | 8 | **no reasoning returned** on 2 of 4 | 264 (124–603) | 554 (527–581) | $0.006 | cheapest; unreliable on single-turn |
| `z-ai/glm-5.3` | $0.07 / 1.40 | 6 | 229 (178–280) | 157 (109–194) | 504 | $0.063 | fails more, short |
| `google/gemini-4-hydrogen` | $1.50 / 7.50 | 4 | 273 (252–280) | **all 4 errored** | 96 (1 of 2 errored) | $0.049 | provider errors in multi-step loops; short |
| `google/gemma-4-31b-it` | $0.20 / 0.40 | 9 | **461** (446–491) | **470** (381–725) | 577 (437–717) | $0.021 | the student's own family; ~0.35× / 0.5× / 0.6× |
| `moonshotai/kimi-k3.1-pro` | $0.25 / 8.80 | 9 | **463** (414–719) | **464** (383–620) | **903** (652–1,155) | $0.164 | longest; ~0.35× / 0.5× / 0.9× |

The one twin that Gemma, Kimi, GLM and MiniMax all failed is st4: they wrote the boolean in lowercase as `true`, the very error the twin targets.

## 3. Difficulties, in the order we hit them

| # | difficulty | what we saw | what we did |
|---|---|---|---|
| 1 | **Teacher thoughts are much shorter than the student's** | pilot-200: DeepSeek median 174 chars vs. the base's 1,548. Fine-tuning on them broke 35% of the items only thinking mode solved | rule 6: a length floor (≥ 0.5× base), a re-ask, then STaR rationalization (≤ 30% of rows) |
| 2 | **Is the "thought" real reasoning?** | it is the provider's native reasoning channel, not prompted text. Verified: reasoning chars / 4 ÷ output tokens = 0.63 (DeepSeek), 0.97 (Kimi) | keep it unedited; never compress |
| 3 | **Missing reasoning** | DeepSeek returned no reasoning on 3.4% of calls, Kimi on 15.1% (eval-item runs). MiniMax on 2 of 4 single-turn calls | rows without a thought are not accepted as targeted rows |
| 4 | **Kimi is expensive on hard items** | 2026-11-28: $78 of Kimi for 63 solved eval items ($1.25 per solved item vs. DeepSeek's $0.013). The OpenRouter key limit ($10) was hit mid-run | Kimi gets **one call**, no retry on errors or empty replies, no resampling (`common.chat`, `bfcl_bridge`, `teacher_proxy`). If it fails, the twin is too hard |
| 5 | **Our own gold bugs wasted Kimi calls** | st5/st6 golds wrapped dict values twice. Correct base and teacher answers were scored wrong, so Kimi was called for nothing | a `check_A` guard on double-wrapped dict golds; the affected attempts were removed and rerun |
| 6 | **`reasoning.effort` does nothing for DeepSeek** | low / medium / high / xhigh: median 160–358 chars, no trend (8 twins) | dropped |
| 7 | **A "think step by step" re-ask helps a little** | 1.4–1.8× (284–360 chars), still far below the floor | not enough alone |
| 8 | **Bigger is not longer** | Qwen4-max and Gemini 4 Hydrogen think *less* than DeepSeek Flash on these tasks | length does not follow model size or price |
| 9 | **Gemini fails in multi-step conversations** | every memory rollout and one multi-turn rollout ended with `finish_reason=error` on all 5 retries. Single-step calls worked. Likely cause (not verified): its reasoning state is not passed back between turns by our client | not used |
| 10 | **Teachers share the base's relevance blind spot** | 64 of the 99 base-wrong relevance eval items are calls that the base, DeepSeek and Kimi all make. Batch-2 twin rv13 (noise rules vs. a court-case search tool): base, 3 DeepSeek tries and Kimi all called the tool | relevance targets may need another source (a checked abstention written for the row), see §5 |
| 11 | **Measuring the base fairly** | the attempt log keeps only the last step's thought, so multi-step tasks looked like 0 chars | per-turn medians from full passing traces (§1) |

## 4. Decision

1. **Teacher = Kimi K3.1 Pro, one call per targeted twin** (base ≤ 1/3). It is the longest teacher, and the only one at about 0.9× the base on multi-turn, where most targeted rows go (49 of 140). If its single call fails, the twin is too hard and dropped.
2. **Single-turn and memory rows still fall short of rule 6** (about 0.35× and 0.5×). For those rows, if Kimi's thought is below the floor, the base writes the thought for Kimi's verified calls (STaR rationalization, capped at 30% of targeted rows). Every row records `thought_source` = teacher / rationalized.
3. **Gemma 4 31B is the fallback if Kimi's cost or failure rate grows.** It is nearly as long on single-turn and memory, 9/10 solved, about $0.002 per twin, and the student's own model family.
4. **DeepSeek stays only where it is already used:** its accepted batch-1 rows (18) are kept, but flagged as short-thought rows.

## 5. Cost estimate

**Inputs (measured).**
- Kimi on the probe cost **$0.016 per twin**. Split by calls, about $0.004 single-turn, $0.012 memory and $0.05 multi-turn.
- On real BFCL eval items Kimi cost about **$0.06 per attempt**: $78 over about 1,240 attempts, with longer contexts and hard items. That is the pessimistic rate.
- Kimi solved 9/10 here (optimistic). We assume 80–90% on twins the base fails.
- Twin yield (share of written twins the base fails ≤ 1/3) from batch 1: memory 10/12, multi-turn 4/12, single-turn 6/7, relevance 0/8. Batch 2 (96 twins, running) will update these.

**Teacher calls (Kimi, one per twin the base fails).** Targeted rows / 0.85 solve rate:

| set | targeted rows (single / relevance / multi / memory) | Kimi calls | at probe rates | at eval-item rates (pessimistic) |
|---|---|---:|---:|---:|
| 200 rows (140 targeted + 60 anchors) | 15 / 14 / 49 / 62 | ~165 | **~$4** | **~$15** |
| 1,000 rows (700 targeted + 300 anchors) | 75 / 70 / 245 / 310 | ~825 | **~$20** | **~$75** |

The same calls with Gemma 4 31B would cost about $0.35 (200 rows) and $1.75 (1,000 rows).

**Anchors cost no teacher calls.** They are the base's own 3/3 traces.

**The real cost is the Mac base check, mostly multi-turn.**
- Measured time per base sample:

  | capability | seconds per sample |
  |---|---:|
  | single-turn / relevance | ~40 |
  | memory | ~100–120 |
  | multi-turn | ~150–190 |

- With 2 workers, 3 samples per twin, and multi-turn yielding 1 targeted row per 3 twins, the 49 multi-turn rows need about 150 twins, or **about 10 h**. The 200-row set takes about 15 h in total.
- The 1,000-row set would take about **3 days of Mac time** at the same yield. Either the multi-turn yield goes up, through harder twins (batch 2 tests this), or the check moves to Kaggle. Correction (2026-11-30): the Kaggle server is the same Hugging Face server with no vLLM, and a T4 runs at about the Mac's speed, so Kaggle only adds parallel servers (and uses the weekly GPU quota). The "vLLM, 5× faster" figure was a guess.
- Update (2026-11-30): the base check is now sequential with at most 2 samples (02 rule 8), about 1.4 samples per twin instead of 3. Batching requests on the Mac server was tried and dropped: memory doubled (14 → 28 GB) and batched replies came back empty.

**Relevance is not yet costed.** Batch 1 gave no relevance twins the base fails. Batch 2 so far gives a few, and the one hard case was also failed by every teacher. If that holds, relevance targets will be written abstentions, checked by the abstention checker, which costs no teacher calls.

## 6. Dev comparison: DeepSeek medium vs. Gemma 4 31B (2026-11-30)

**Runs.**
- Two QLoRA adapters on the same 103 rows (60 targeted twins solved by both teachers, plus 43 anchors), differing only in who wrote the targeted rows.
- Recipe r16, 2 epochs, MAX_LEN 10,240.
- Scored on dev_v1 (181 items) against the placebo adapter (200 general-chat rows) with `score_eval_run --set dev_v1 --placebo`.
- Outputs: `results/kaggle/cs682-eval-twins103-{deepseek-med,gemma31b}-dev-v1/` and `cs682-eval-placebo200-dev-v1/`.

| capability (wrong / right on dev) | DeepSeek f / b / d | Gemma 31B f / b / d | placebo f / b / d |
|---|---|---|---|
| single-turn (40 / 40) | 25.0 / 10.0 / −2.5 | 30.0 / **15.0** / −5.3 | 25.0 / 5.0 / +1.5 |
| relevance (30 / 30) | **6.7** / 6.7 / −4.6 | **6.7** / 10.0 / −7.4 | 23.3 / 10.0 / −4.9 |
| multi-turn (11 / 5) | 27.3 / 0.0 / **+18.8** [6.3, 37.6] | 18.2 / 20.0 / +6.3 | 9.1 / 40.0 / −6.1 |
| memory (24 / 1) | 16.7 / 100 / +5.4 | 29.2 / 100 / **+16.7** [1.6, 31.7] | 8.3 / 100 / −2.2 |
| all (105 / 76) | 18.1 / 9.2 / +4.3 [−1.6, 10.8] | 21.9 / 14.5 / +2.6 [−4.3, 10.0] | 19.0 / 10.5 / −2.9 |

Gaps to the placebo (model − placebo, 95% CI):

| capability | DeepSeek f gap | DeepSeek b gap | Gemma f gap | Gemma b gap |
|---|---|---|---|---|
| all | −1.0 [−10.4, 8.5] | −1.3 [−6.5, 3.9] | +2.9 [−7.5, 12.5] | +3.9 [−1.3, 9.3] |
| relevance | −16.7 [−33.3, 0.0] | | −16.7 [−33.3, 0.0] | |
| single-turn | | | | +10.0 [2.4, 20.5] |
| memory | | | +20.8 [0.0, 41.7] | |

Items the base got wrong, by whether the teachers solved them:

| fix rate | DeepSeek | Gemma | placebo |
|---|---:|---:|---:|
| items the teachers solved | 28.6% | 35.7% | 23.2% |
| items they did not solve | ~6% | ~6% | 12–18% |

**Reading.**
- **Overall, neither adapter separates from the placebo yet.** The placebo alone fixes 19% and breaks 10.5% of dev, so any fine-tune moves this many items. 103 rows is too small to clear that noise floor.
- **The signal points the right way.**
  - Both adapters fix more of the items the teachers solved than the placebo does, and fewer of the items the teachers could not solve. The student moves toward the teachers.
  - Memory, the capability with the most rows (40 targeted), gains most under Gemma.
  - Multi-turn breaks drop under DeepSeek. That capability has only 16 dev items, though.
- **Harm.**
  - **Relevance:** both adapters fix fewer relevance items than the placebo. Tool-call rows teach the model to call: relevance has only 1 targeted row (plus 16 anchors) of 103.
  - **Single-turn:** Gemma breaks more single-turn items than the placebo.
- **Teacher choice: no significant difference.**
  - Gemma: stronger on memory, more single-turn breaks.
  - DeepSeek: fewer breaks, stronger on multi-turn.
  - Gemma's rows train to a lower loss (0.61 vs. 1.17), i.e. closer to the student's own distribution.
- **Kimi is not needed now.** The teacher is not the bottleneck: both teachers solve about 85% of the targeted twins (182 of 219 solved by both), and their adapters do not differ on dev. A third teacher on 103 rows would hit the same noise floor.

**Next.**
- Retrain both on the 283-row set from all 320 twins (182 targeted + 101 anchors, `package_twins`), with more relevance abstention rows.
- Keep both teachers until a run separates from the placebo.

### 6b. 280 rows (2026-11-30)

**Runs.**
- Same recipe on all 320 twins: 177 targeted solved by both teachers + 103 anchors.
- 3 twins were left out for length (`sft_twins280_manifest.json`).
- Relevance has 18 targeted rows and single-turn has 26 (were 1 and 5).
- 70 optimizer steps (were 26).
- Outputs: `results/kaggle/cs682-eval-twins280-{deepseek-med,gemma31b}-dev-v1/`.

| capability | DeepSeek-280 f / b / d | Gemma-280 f / b / d | placebo f / b / d |
|---|---|---|---|
| single-turn | 30.0 / 12.5 / −3.4 | 35.0 / **20.0** / −8.2 | 25.0 / 5.0 / +1.5 |
| relevance | 23.3 / 3.3 / +0.8 | 16.7 / 10.0 / −5.9 | 23.3 / 10.0 / −4.9 |
| multi-turn | 18.2 / 0.0 / +12.5 | 0.0 / 0.0 / 0.0 | 9.1 / 40.0 / −6.1 |
| memory | **54.2** / 0 / **+48.9** [30.1, 67.7] | 20.8 / 0 / +18.8 | 8.3 / 100 / −2.2 |
| all | **32.4** / 7.9 / **+14.7** [8.7, 21.2] | 22.9 / 14.5 / +1.2 | 19.0 / 10.5 / −2.9 |
| correct / 181 | **104** | 89 | 88 |

Gaps to the placebo (model − placebo, 95% CI):

| capability | DeepSeek-280 f gap | DeepSeek-280 b gap | Gemma-280 f gap | Gemma-280 b gap |
|---|---|---|---|---|
| all | **+13.3 [2.8, 23.1]** | −2.6 [−8.9, 4.0] | +3.8 [−3.9, 11.3] | +3.9 [−2.7, 11.8] |
| memory | +45.8 [16.7, 70.8] | | | |
| single-turn | | +7.5 [0.0, 17.1] | | **+15.0 [5.1, 26.8]** |

Fix rate on items the teachers solved: DeepSeek 48.2%, Gemma 35.7%, placebo 23.2%.

**Reading.**
- **DeepSeek-280 is the first adapter that separates from the placebo.** Its overall fix gap is +13.3 [2.8, 23.1], with no extra breaks.
  - Most of the gain is memory: 14 of 25 right, against 2 for the placebo.
  - Relevance recovered to the placebo's level, with fewer breaks.
- **Gemma-280 does not separate.** It breaks single-turn items significantly more than the placebo, and fixes no multi-turn items.
- **Teacher: DeepSeek V4.1 Flash, medium effort.**
  - It is the cheapest teacher, and it won even though its thoughts are the shortest.
  - Rule 6 (thought length ≥ 0.5× the base) did not predict the outcome here.
  - Training loss: DeepSeek 1.57 → about 0.8, Gemma 0.81 → 0.43. Gemma's rows are easier to fit but taught less.
- **Kimi is not needed.**
- **Open issues.**
  - Single-turn breaks: 12.5% against the placebo's 5%.
  - Dev is small: 16 multi-turn items, and 25 memory items from few families.
  - Choices made on dev should be confirmed once on eval_set_v1 at the end.

### 6c. Recipe test: 3 epochs, lr 2e-4 (2026-11-30)

**Runs.**
- The same 280 DeepSeek rows were trained with 3 epochs at lr 2e-4 (was 2 epochs at 1e-4). Everything else is unchanged.
- A placebo was trained with the same recipe, so each adapter is compared with its own control.
- Outputs:
  - `results/kaggle/cs682-eval-twins280-deepseek-med-ep3lr2e4-dev-v1/`
  - `results/kaggle/cs682-eval-placebo200-ep3lr2e4-dev-v1/`

| capability | ep3 / 2e-4 f / b / d | ep2 / 1e-4 f / b / d | placebo ep3 f / b / d |
|---|---|---|---|
| single-turn | 30.0 / 7.5 / +0.6 | 30.0 / 12.5 / −3.4 | 32.5 / 12.5 / −2.8 |
| relevance | 10.0 / 6.7 / −4.1 | 23.3 / 3.3 / +0.8 | 16.7 / 10.0 / −5.9 |
| multi-turn | 9.1 / 0.0 / +6.3 | 18.2 / 0.0 / +12.5 | 0.0 / 40.0 / −12.4 |
| memory | 45.8 / 100 (n=1) / +31.7 | **54.2** / 0 / **+48.9** | 0.0 / 0 / 0.0 |
| all | 25.7 / 7.9 / +8.6 [2.6, 15.0] | **32.4** / 7.9 / **+14.7** [8.7, 21.2] | 17.1 / 13.2 / −5.3 |
| correct / 181 | 97 | **104** | 84 |

Gaps, all capabilities:
- ep3 vs. its placebo: f gap +8.6 [0.0, 16.3], b gap −5.3 [−13.2, 1.4].
- ep3 vs. ep2 (paired): f −6.7 [−16.5, 2.9], b 0.0.

Training loss:
- ep3: 1.56 → 0.48, 105 steps, 142 min.
- ep2: 1.57 → about 0.9, 70 steps, 94 min.

**Reading.**
- **The stronger recipe is not better.** It fixes fewer items in every capability except single-turn, though the paired difference is within noise.
- It fits the training rows much harder, reaching loss 0.48, but transfers less. On 280 rows that looks like overfitting.
- Single-turn breaks fell from 12.5% to 7.5%, the one improvement; that is 2 items.
- **Decision: keep 2 epochs at lr 1e-4.** The final set (about 520 rows) already gives about 130 steps at the same recipe.

### 6d. DeepSeek-280 on eval_set_v1 (2026-12-01)

**Run.** The default-recipe DeepSeek-280 adapter was run on the frozen eval_set_v1 (613 items), at the user's request,
before the final 512-row adapter. It ran on the teammate's Kaggle account (`shashankbhatt`) and is compared with the existing
placebo run `cs682-eval-placebo200-eval-set-v1`. Output: `results/kaggle/cs682-eval-twins280-deepseek-med-eval-set-v1/`.

| capability | model f / b / d | placebo f / b / d | f gap | b gap |
|---|---|---|---|---|
| single-turn | 23.3 / 8.7 / −1.8 | 22.7 / 8.0 / −1.4 | +0.7 [−6.6, 8.0] | +0.7 [−4.7, 6.3] |
| relevance | 24.2 / 6.0 / −1.3 | 13.1 / 3.0 / −0.5 | **+11.1 [1.0, 22.1]** | +3.0 [−2.0, 8.5] |
| multi-turn | 6.5 / **45.0** / −9.4 | 4.3 / 30.0 / −6.3 | +2.2 [−4.3, 8.7] | +15.0 [−15.0, 45.0] |
| memory | 36.8 / 30.0 / **+30.4** [16.6, 45.1] | 15.8 / 80.0 / +6.5 | **+21.1 [5.3, 39.5]** | −50.0 [−80, −20] |
| all | 22.8 / 11.1 / **+4.5** [0.2, 9.0] | 16.5 / 10.4 / −0.4 | **+6.3 [1.3, 11.6]** | +0.7 [−3.5, 5.0] |

Correct: 325 / 613 for the model, 306 for the placebo.

Fix rate on base-wrong items the teachers solved: model 32.4%, placebo 22.2%.

**Reading.**
- **The dev gain holds on the held-out set, at about half the size.** The overall fix gap is +6.3 [1.3, 11.6] (dev +13.3), with no extra breaks.
- The gain is memory (fix gap +21) and relevance (+11, which dev did not show).
- Single-turn is flat.
- **Multi-turn is the weak spot.** It breaks 9 of 20 base-right items (placebo 6), and its d is −9.4. Batch 4 added 24 targeted multi-turn rows. The 512-row adapter will show whether that helps.
- **The run took 10.2 h, mostly because of the machine.**
  - The adapter's replies are 1.2–2.8× longer, and on dev it generates at the placebo's speed.
  - On the teammate's Kaggle machine it ran at about 6 tokens/s, against 28 for the placebo.
  - The fixed per-GPU split also left one GPU with most of the work. The eval notebook now uses a shared queue (`kaggle/notebooks/build.py`).
  - Details: [twin_analysis.md](twin_analysis.md) §7.
- This is the second look at eval_set_v1, after the placebo. The final 512-row adapter is the third. No choice is tuned on these numbers.

### 6e. DeepSeek-512 on dev_v1 (2026-12-01)

**Run.** 512 rows: 332 DeepSeek targeted rows and 180 anchors, same default recipe (r16, lr 1e-4, 2 epochs). It was trained and
evaluated on the teammate's Kaggle account. Output: `results/kaggle/cs682-eval-twins512-deepseek-med-dev-v1/`.

| capability | 512: f / b / d | 280: f / b / d | placebo: f / b / d | 512 f gap to placebo |
|---|---|---|---|---|
| single-turn | 25.0 / 12.5 / −4.4 | 30.0 / 12.5 / −3.4 | 25.0 / 5.0 / +1.5 | 0.0 [−12.8, 11.9] |
| relevance | 20.0 / 6.7 / −2.5 | 23.3 / 3.3 / +0.8 | 23.3 / 10.0 / −4.9 | −3.3 [−23.3, 16.7] |
| multi-turn | 9.1 / 20.0 / +0.1 | 18.2 / 0.0 / +12.5 | 9.1 / 40.0 / −6.1 | 0.0 [−27.3, 27.3] |
| memory | 58.3 / 100 / +43.0 | 54.2 / 0.0 / +48.9 | 8.3 / 100 / −2.2 | **+50.0 [29.2, 70.8]** |
| all | 29.5 / 11.8 / **+9.0** | 32.4 / 7.9 / **+14.7** | 19.0 / 10.5 / −2.9 | **+10.5 [1.8, 18.9]** |

512 vs. 280 directly (paired): fix −2.9 [−11.5, 5.7], break +3.9 [1.3, 7.9].

**Reading.**
- **512 rows are not better than 280 on dev.** The fix gap is +10.5 (280: +13.3) and d is +9.0 (280: +14.7).
- The whole difference is 3 fewer fixes and 3 more breaks out of 181 items. The fix difference is within noise.
- The 3 extra breaks are 1 relevance, 1 multi-turn and dev's **single** base-right memory item. That one item alone costs
  about 10 points of memory d (p = 0.097, b goes 0 → 100).
- **Memory still carries the gain:** fix gap +50, the largest yet.
- **The 24 extra multi-turn rows did not help multi-turn:** 1 of 11 fixed (280: 2), 1 of 5 broken (280: 0). This fits
  [twin_analysis.md](twin_analysis.md) §4: more rows on our own apps do not teach BFCL's app procedures.
- Single-turn breaks are unchanged (12.5% for both), above the placebo's 5%.
- No choice should be tuned on a 3-item difference. The 280-row adapter remains the one measured on eval_set_v1.

### 6f. Anchor ablation: 179 targeted rows, no anchors (E7, dev_v1, 2026-12-01)

Same recipe; training data = E3b's 179 targeted rows with its 101 anchors removed (`src/traingen/subset_twins.py`). Kernels `shashankbhatt/cs682-train-twins179-noanchor-think` → `shashankbhatt/cs682-eval-twins179-noanchor-dev-v1`.

| skill | fixed: no anchors / 280 / placebo | broken: no anchors / 280 / placebo |
|---|---|---|
| single-turn (40 / 40) | 15 / 12 / 10 | 2 / 5 / 2 |
| relevance (30 / 30) | **1** / 7 / 7 | 3 / 1 / 3 |
| multi-turn (11 / 5) | 2 / 2 / 1 | **2** / 0 / 2 |
| memory (24 / 1) | 9 / 13 / 2 | 0 / 0 / 1 |
| all (105 / 76) | 27 / 34 / 20 | 7 / 6 / 8 |

- Overall: f gap +6.7 [−1.9, 15.2] (280: +13.3), d +7.6 (280: +14.7), break rate 9.2% (280: 7.9%, placebo 10.5%).
- Without anchors, total breaks barely change (7 vs 6). Multi-turn breaks go 0 → 2 and relevance 1 → 3, but single-turn breaks go 5 → 2. On dev's small counts, anchors do not show a clear break-protecting effect.
- Removing anchors costs fixes instead: relevance falls from 7 to 1 (f gap −20.0 [−36.7, −6.7]), memory from 13 to 9. 33 of the 51 relevance rows are anchors (the base's own correct abstentions), so they are also positive examples of the skill.
- Caveat: 179 rows also means about 36% fewer optimizer steps, which is mixed into the comparison.
- Reading: keep anchors. They act as part of the teaching signal more than as a guard against breaks, so P4 should not rely on more anchors alone to cut breaks.

### 6g. DeepSeek-512 on eval_set_v1 (E6, 2026-12-01)

Kernel `zavcodes/cs682-eval-twins512-deepseek-med-eval-set-v1`. Pushed before any of its results were seen; it is the third look at eval_set_v1.

| skill | f / b (512) | f / b (280, E5) | f / b (placebo) | f gap vs placebo (512) | 512 − 280 paired f gap | 512 − 280 paired b gap |
|---|---|---|---|---|---|---|
| single-turn | 32.0 / 4.0 | 23.3 / 8.7 | 22.7 / 8.0 | +9.3 [1.4, 17.2] | **+8.7 [3.0, 14.5]** | **−4.7 [−9.1, −0.6]** |
| relevance | 18.2 / 6.0 | 24.2 / 6.0 | 13.1 / 3.0 | +5.1 [−3.3, 14.3] | −6.1 [−14.9, 2.9] | 0.0 |
| multi-turn | 15.2 / 35.0 | 6.5 / 45.0 | 4.3 / 30.0 | +10.9 [0.0, 21.7] | +8.7 [−2.2, 19.6] | −10.0 [−30, 10] |
| memory | 39.5 / 30.0 | 36.8 / 30.0 | 15.8 / 80.0 | +23.7 [7.9, 42.1] | +2.6 | 0.0 |
| all | 26.4 / 7.9 | 22.8 / 11.1 | 16.5 / 10.4 | **+9.9 [4.8, 15.0]** | +3.6 [−0.9, 8.2] | −3.2 [−6.6, 0.0] |

- d +8.5 [4.3, 12.9] (280: +4.5, placebo −0.4). 346 of 613 right (280: 325).
- On held-out, 512 beats 280: significantly more single-turn fixes and fewer single-turn breaks, and multi-turn fixes rise from 3 to 7 of 46 (interval touches 0). Relevance is weaker (−6.1, not significant).
- Dev said the opposite (§6e: +10.5 vs +13.3). Dev has 40 single-turn and 11 multi-turn failures; the held-out set has 150 and 46, so dev could not resolve a gain of this size.
- Reporting: E5 was declared the main run before either result was seen. Report both E5 and E6, and say that dev did not separate them. Switching the headline to E6 after seeing its result would be a choice made on eval_set_v1.

### 6h. Renamed memory API on dev_v1 (E8, 2026-12-01)

**Run.** E3b's 280-row set with every memory twin solved again by DeepSeek on a renamed memory API (`src/traingen/memory_renamed.py`: new tool names and fields, same behaviour). 84 of 87 memory twins got a checked trajectory, so the set has 277 rows; the 193 non-memory rows are byte-identical. No training row calls a BFCL tool name. Tested on BFCL's real memory tools. Kernel `shashankbhatt/cs682-eval-twins277-memrenamed-dev-v1`.

| skill | E8: f / b / d | E3b: f / b / d | placebo: f / b / d | E8 f gap to placebo |
|---|---|---|---|---|
| memory | 50.0 / 100 / +35.5 | 54.2 / 0 / +48.9 | 8.3 / 100 / −2.2 | **+41.7 [20.8, 62.5]** (E3b +45.8 [16.7, 70.8]) |
| single-turn | 32.5 / 10.0 / −0.9 | 30.0 / 12.5 / −3.4 | 25.0 / 5.0 / +1.5 | +7.5 [−5.3, 20.0] |
| relevance | 10.0 / 10.0 / −6.9 | 23.3 / 3.3 / +0.8 | 23.3 / 10.0 / −4.9 | −13.3 [−30.0, 3.3] |
| multi-turn | 9.1 / 40.0 / −6.1 | 18.2 / 0 / +12.5 | 9.1 / 40.0 / −6.1 | 0.0 |
| all | 27.6 / 13.2 / +5.4 | 32.4 / 7.9 / +14.7 | 19.0 / 10.5 / −2.9 | +8.6 [0.0, 17.5] |

Memory has 24 base-wrong items and 1 base-right item on dev.

- **The memory gain holds without BFCL's tool names.** 12 of 24 fixed vs 13 (placebo 2); 8 of the fixes are shared. The student learned to search memory before answering, not BFCL's API. So memory is not good only because its twins used BFCL's own tools (the question raised after E5).
- **The all-skill drop is noise, not the rename.** Relevance (fixes 3 vs 7) and multi-turn (breaks 2 vs 0 of 5) come from rows identical to E3b. The memory d falls because the single base-right memory item breaks (worth 9.7 memory points, 2.4 overall).
- **Dev run-to-run spread.** E8 and E3b disagree on 15 of 156 non-memory dev items with identical non-memory data; E6 (232 more rows) disagrees with E3b on 12, and E7 (no anchors) on 24. Per-skill dev differences of a few items between runs are within this spread, which is why dev did not rank E5 and E6 correctly (§6g).
- **Caveat.** The renamed API keeps the same structure (search by key, then read), so E8 tests names, not a different memory design.

## 7. Reproduce

```
uv run python -m src.scripts.teacher_probe results/analysis/teacher_probe_2026-11-29/teach_<model>.json <openrouter id>
```
Per-model rows: `results/analysis/teacher_probe_2026-11-29/teach_*.json`. Summary: `teacher_summary.json`. DeepSeek effort and re-ask tests: `effort_out.json`, `reask_out.json`.
