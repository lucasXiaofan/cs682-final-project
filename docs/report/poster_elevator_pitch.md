# Poster pitch and Q&A (2026-12-07)


## 1. The 1-minute pitch

> Small language models can run on a phone, but they are bad at using tools, such as calling an app's functions or
> looking something up in memory. We took a 2-billion-parameter model and tried to teach it tool calling by
> fine-tuning it on examples from a bigger model. We tested it on a standard tool-calling benchmark.
>
> **What we did.** We found the questions the small model gets wrong. For each one, we wrote a new practice question
> with the same trick, and had the big model show the right answer.
>
> **First lesson: accuracy alone is misleading.** Any fine-tuning shakes the model up. Some wrong answers become right
> and some right answers become wrong, even when it learns nothing. A model we trained on plain chat, with no tool
> examples at all, still went up 4 points. So instead of accuracy, we count what got **fixed** and what got
> **broken**, and compare against that chat-only model.
>
> **Second lesson: it helps, but only on familiar ground.** Measured this way, our data really works: about 6 points
> more fixes than the chat-only model, and no extra breaks. But on new kinds of tasks the model uses its new habits
> at the wrong time, and it gets worse. It learned **what** to do, but not **when** to do it.

(About 200 words, a little over a minute. If someone looks interested, show them the table in §3.1.)

---

## 2. Questions and answers

**Q1. Why not just report accuracy?**
Because accuracy goes up even when the model learns nothing. The chat-only model went from 45.7% to 49.9% without
seeing a single tool call. Counting fixes and breaks separately shows how much of a gain is real. (Table in §3.1.)

**Q2. Is the +6.3 real, or just noise?**
Yes, it's real. The 95% range is 1.3 to 11.6, which stays above zero. It was measured on 613 test questions that we
locked before training, and we chose this model as our main result before we saw its score.

**Q3. The box says +6.3, but the chart shows about +5 for the same model. Why?**
They measure different things. +6.3 counts only fixes. The chart counts fixes minus breaks, weighted the way the
benchmark weights its categories. Both point the same way.

**Q4. Could the model have seen the test questions during training?**
No. We split the benchmark into training, tuning and test parts before writing any data, and training questions come
only from the training part. Every practice question is also checked against the whole benchmark for copied names or
wording.

**Q5. What is the placebo, and is it a fair comparison?**
It's a model fine-tuned the same way, on the same number of examples, but on ordinary chat with no tool calls. So yes,
it's a fair test of "did the model learn tool calling, or did fine-tuning just shake it?" It isn't perfect: chat
examples are shorter than tool examples.

**Q6. Which teacher worked best?**
DeepSeek, a cheap model with short reasoning. It beat Gemma 31B, which comes from the same family as our student.
That surprised us. Gemma's examples were easier for the student to copy, but they taught it less. This rests on one
comparison, so treat it as a hint.

**Q7. Other projects use 60,000+ examples. Why only 280–512?**
first we have computation and time constraint, through our data generation pipeline 512 is all we can made from bfcl dataset, second each of our examples targets one specific mistake, so a few hundred go a long way. 512 beat 280, so more does help.
But more of the same kind did not fix the transfer problem.

**Q8. The big model solves 87% of the multi-step app tasks. Why can't the small one learn them?**
We think it's too small to learn step-by-step app procedures from about 100 examples. Even when we trained it on the
exact same apps (with renamed functions), it fixed 1 of 15, the same as the placebo. We're not 100% sure: that model
also often ran out of thinking space and gave empty answers.

**Q9. What are "anchors", and do they matter?**
Anchors are practice questions the small model already gets right, with its own answer kept as the example. Yes, they
matter: without them the gain is cut in half.

**Q10. So what's the practical lesson?**
Show the model *when not* to act as well as what to do. Our examples only showed "search memory here", so it learned
to search everywhere.

**Q11. Your tuning set showed +13, the test only +6. Why?**
The tuning set is small (181 questions). Two training runs on identical data differ by about 9 points there. That's
why we only trust the larger, locked test set.

**Q12. Why is most of the gain in memory?**
Memory is one simple habit: look it up before answering. The base model almost always got memory questions wrong,
so there was a lot of room to improve.

**Q13. The 512-example model is better. Why is your main result the 280 one?**
We picked 280 as the main result before seeing either score. Switching after seeing the numbers would be cherry-picking,
so we report both.

**Q14. How much did this cost?**
Very little. The teacher cost about 1 cent per solved example, and training ran on a free Kaggle GPU in about 1.5–3 hours.

**Q15. What are the limits?**
One small model, one benchmark, and a few categories with small numbers. The conclusions might not hold for bigger
models or other benchmarks.

---

## 3. Main arguments

### 3.1 Accuracy hides what the model learned; fixes and breaks show it

All four models answered the same 613 locked test questions. By design, the base model gets 333 of them wrong and 280
right.

| model | accuracy | change vs base | fixed (of 333 base-wrong) | broken (of 280 base-right) |
|---|---:|---:|---:|---:|
| base model, no fine-tuning | 45.7% | – | – | – |
| **placebo**: fine-tuned on 200 plain-chat rows, no tool calls | 49.9% | **+4.2** | 55 (16.5%) | 29 (10.4%) |
| **ours, 280 rows** (E5, main result) | 53.0% | +7.3 | 76 (22.8%) | 31 (11.1%) |
| ours, 512 rows (E6) | 56.4% | +10.7 | 88 (26.4%) | 22 (7.9%) |

How to read it:
- **The placebo gains 4.2 points while learning nothing about tools.** Fine-tuning shuffled 84 answers (55 fixed,
  29 broken). So most of our +7.3 would have happened anyway.
- **What's left after the placebo is the real gain:** 21 extra fixes and only 2 extra breaks for the 280-row model,
  and 33 extra fixes with 7 *fewer* breaks for the 512-row model. That is the "+6.3 fix gap" on the poster.
- **Accuracy can even hide damage.** Our first attempt (E1, 200 generic tool rows) changed accuracy by only −1.1
  points. Underneath, it fixed 85 answers and broke 96. That run is why we switched to counting fixes and breaks.

Source: `methodology/07_experiments_and_transfer.md` §1 (counts), `methodology/01_test_set.md` ("What the pilot
measured", "The placebo adapter").

### 3.2 Finding what to teach is noisy

Not every mistake is a skill you can teach.
- **Some "mistakes" are luck.** In one early batch, 17 of 43 questions the model "got wrong" were ones it got right
  at least 3 times out of 4 when we asked again. Fix: we ask the model twice before deciding it really fails.
- **Some "mistakes" are the benchmark's own quirks.** For 157 of 333 test failures, no teacher model gets them right
  either. On 64 of 99 "should not call a tool" failures, the big models make the same call our model does.
- **Some practice questions came out too easy.** Of 43 early practice questions, 36 were easier than the original.
  Fix: copy the original's difficulty (the same number of tools and the same messy wording), not just its trick.
- **What was learnable:** real behaviours (fixed 21% vs placebo 13%) and argument errors (33% vs 15%). Benchmark
  formatting rules were not learnable (22% vs 27%).

### 3.3 Training is noisy

- **Any fine-tune shakes the model.** The placebo fixes 16.5% of failures and breaks 10.4% of correct answers.
- **The same data gives different results.** Two runs on identical data disagree on about 10% of the tuning-set
  questions, which is about 9 points. The tuning set even ranked our 280- and 512-row models in the wrong order.
- **Training harder made it worse.** 3 epochs instead of 2 fitted the data better but fixed fewer test questions.
- **Fix:** we keep one fixed training recipe, so only the data changes. We use the small tuning set only for choices,
  and make claims only on the locked test set.

### 3.4 What transfers and what doesn't

**Transfers, on new questions of the same kind:**
- **Memory:** "look it up before answering". This holds even when we renamed all the memory tools, so it learned the
  habit and not the names.
- **Not forcing a tool call** when none fits.
- **Fixing argument types**, for example writing a number as a number and not as text.

**Doesn't transfer:**
- **New kinds of tasks** (260 questions unlike the training data). It fixes no more than the placebo and breaks about
  twice as much.
- **Knowing *when* to act.** When the facts were already on screen, it still searched memory on 30–40 of 50 questions
  (the base model did it once). It also re-saved notes until old facts were pushed out.
- **Multi-step app tasks.** The teacher solves 87% of them; the student fixes only 3–7 of 46, even after training on
  the same apps.

**In one line:** it learned the action, not the condition for using it.

---

## 4. Sources

| claim | experiment | where to read it | raw output |
|---|---|---|---|
| base model weak at multi-step apps (31%) and memory (10%) | E0 | `methodology/01_test_set.md`; `experiments.md` E0 | `results/kaggle/cs682-eval-base-think/` |
| accuracy / fix / break table (§3.1) | E2, E5, E6 | `methodology/07_experiments_and_transfer.md` §1 | `results/kaggle/cs682-eval-{placebo200,twins280-deepseek-med}-eval-set-v1/`; Kaggle `zavcodes/cs682-eval-twins512-deepseek-med-eval-set-v1` |
| pilot: −1.1 accuracy, 85 fixed, 96 broken | E1 | `01_test_set.md` "What the pilot measured"; `pages/2026-11-28_pilot200v2_regression.html` | Kaggle `langzhelu/cs682-eval-pilot200v2-think` |
| +6.3 fixes (range 1.3–11.6), +0.7 breaks | E5 | `07` §1; `report/teacher_search.md` §6d | as above |
| 17 of 43 "mistakes" were luck; 36 of 43 twins too easy | twins_v0 | `methodology/02_training_data.md` "What the earlier rounds taught us", rules 7–8 | `results/analysis/base_samples_twin_parents.jsonl` |
| 157 of 333 failures no teacher solves; 64 of 99 relevance | – | `01_test_set.md` "Base-wrong items no teacher solved", rule 12 | – |
| behaviours / arguments / formatting fix rates | E5, E6 | `07` §3 | – |
| run-to-run spread about 9 points | E8 vs E3b | `07` §1; `teacher_search.md` §6h | – |
| 3 epochs worse | E4 | `07` §2; `teacher_search.md` §6c | – |
| teacher choice (DeepSeek vs Gemma 31B) | E3 | `07` §2; `teacher_search.md` §6b | – |
| anchors halve the gain when removed | E7 | `07` §2; `teacher_search.md` §6f | – |
| renamed memory tools keep the gain | E8 | `07` §2; `teacher_search.md` §6h | – |
| no transfer to new kinds of tasks | T0 | `07` §4; `experiments.md` T0 | `results/kaggle/transfer_v1_score.txt` |
| teacher solves 87%, student fixes 3–7 of 46 | E5, E6 | `07` §1; `report/twin_analysis.md` §2, §4 | – |
| multi-step apps not learned even on trained apps | E9 | `07` §5; `plan/2026-12-02_multiturn_app_split_plan.md` | Kaggle `zavcodes/cs682-eval-mtapps-m4-mt-apps-v1` (+ `-rest`) |
| cost | – | `02_training_data.md` "What the earlier rounds taught us"; `teacher_search.md` §6b–6c | – |
| prior work uses 60k–126k rows | – | `report/main.tex` §2; `methodology/references.md` | – |

Recompute any test-set row with
`uv run python -m src.scripts.score_eval_run <per_case.jsonl> --set eval_set_v1 --placebo results/kaggle/cs682-eval-placebo200-eval-set-v1/per_case.jsonl`.
