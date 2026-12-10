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

**Q8. Why did training on the same apps fail to improve multi-turn performance?**
We trained M4 on 105 verified DeepSeek trajectories from renamed versions of four of BFCL's eight apps. On
fresh tasks using only those four apps, M4 and the placebo each fixed the same 1 of 15 base errors, and M4 broke 10 of
18 base successes versus 5 for the placebo. Across the 82 evaluation items, M4 hit the 2,048-token generation cap
and returned nothing on 14.5% of model steps (placebo 2.6%). In the trained-app group, 9 of the 10 base successes
that M4 broke had at least one such step. The test establishes the outcome of this training recipe at this budget.
A run with passing base-model trajectories mixed into the teacher data would test whether anchors reduce the cap
failures and allow the student to complete more workflows.

In one TradingBot development case, both models first looked up a company's ticker. The placebo also fetched
the quote that turn. M4 hit the cap immediately after getting the ticker and fetched the quote one turn late,
when the user had already asked to buy. The subsequent calls could still run, and BFCL's turn-one check
still counted the missing quote. In another development case, M4 fetched a quote and placed the order in the same
turn, as required, and completed the four-turn workflow. This pair shows how to distinguish knowing a call from
reliably making it at the right point in a workflow.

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
Many of our memory questions reward a repeatable behaviour, looking up a stored fact before answering. A multi-turn
workflow requires interpreting each tool response and carrying state across user turns. BFCL checks the state and
execution results after each turn. For E6, the fix-rate advantage over the placebo was +23.7 percentage points for
memory and +10.9 for multi-turn, with the multi-turn interval touching zero. Those are two different task sets and
scoring rules. The memory lookup habit also became overused in the transfer test when the answer was already visible.

**Q13. The 512-example model is better. Why is your main result the 280 one?**
We picked 280 as the main result before seeing either score. Switching after seeing the numbers would be cherry-picking,
so we report both.

**Q14. How much did this cost?**
Very little. The teacher cost about 1 cent per solved example, and training ran on a free Kaggle GPU in about 1.5–3 hours.

**Q15. What are the limits?**
One small model, one benchmark, and a few categories with small numbers. The conclusions might not hold for bigger
models or other benchmarks.

**Q16. In the twin example on the poster, what did the small model get wrong?**
It understood the request and picked the right tool, the right places and the right setting. The only mistake is how
it spelled "yes". Its answer is read as Python code, and Python's yes is `True` with a capital T. The model wrote
lowercase `true`, which is how JSON spells it. Python reads lowercase `true` as the word "true" (text), not as a
yes/no value, so the grader marks the call wrong:
`ferry_routing.cheapest_crossing(start_port="Dover", end_port="Calais", avoid_night_sailings=true)` is wrong, and
`... avoid_night_sailings=True)` is right. The tool's own description says "Default is false" in lowercase, which
makes the slip easy. The model made the same mistake on the original toll-road question (`avoid_tolls`), so the twin
repeats that trap with a new tool. We call this a *type slip*.

**Q17. What kinds of mistakes does the small model make?**
Mostly small format mistakes, not reasoning mistakes. See §3.5.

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

### 3.5 Common failure types

The share is how much of the base model's lost accuracy on BFCL each type causes. Examples are from the training
pool.

**1. Calls a tool when none fits**: 19.8%
```
asked:  What is the current time in New York City?      (only a weather tool is available)
model:  weather_forecast.get(location="New York City")
right:  no call, because no tool can tell the time
```

**2. Right value, wrong format**: 15.9%
```
asked:  Find a divorce lawyer ... in Chicago.            (schema: city as 'City, State')
model:  city="Chicago"
right:  city="Chicago, IL"
```

**3. Wrong value type (type slip)**: 11.6%
```
asked:  roots of a polynomial with coefficients 6, -3, 2, -1, 1   (schema: list of floats)
model:  coefficients=[6, -3, 2, -1, 1]
right:  coefficients=[6.0, -3.0, 2.0, -1.0, 1.0]
```
The poster's twin is the same type: `true` instead of Python's `True` (Q16).

**4. Multi-step app: wrong end state**: 7.1%
In a 4-turn messaging task, the model calls tools every turn, but at the end the app's state (for example, which
messages were sent) doesn't match the expected state.

**5. Memory: searched, still said "I don't know"**: 6.1%
```
asked:  How many employees did the startup I interned at have?   (answer 9 is in memory)
model:  archival_memory_key_search(query="data analytics startup internship last summer")
        → "I do not know"
right:  open the matching memory entry and answer 9
```

**6. Memory: never searched**: 4.8%
```
asked:  a question about a delivery box                  (answer 7 is in memory)
model:  no memory call → "I do not know"
right:  search memory first, then answer 7
```

**7. Wrong value**: 4.5%
```
asked:  a vegan recipe for brownies under 30 minutes     (recipe_type = a category)
model:  recipe_type="brownies"
right:  recipe_type="dessert"
```

**8. Wrong year in a date**: 3.5%
```
asked:  a flight from JFK to LAX on the 6th of October    (the benchmark's "today" is in 2023)
model:  departure_date="2024-10-06"
right:  departure_date="2023-10-06"
```

**9. Leaves out a needed argument**: 3.4%
```
asked:  set the air conditioner to 'AIR_CLEAN' mode, strongest wind, with monitoring
model:  body={'airConJobMode': 'AIR_CLEAN', 'windStrength': 'HIGH', 'monitoringEnabled': True}
right:  the same, plus 'airCleanOperationMode': 'POWER_ON'   (the schema says this starts the mode)
```

**10. Memory: fact never saved**: 3.1%
```
asked:  Which city did we visit first on our Europe trip?   (answer London)
model:  "I do not know"; the earlier sessions never saved London, so no search could help
```

**11. Broken call syntax**: 2.6%
```
model:  [chess.rating(...)] [court_case.search(...)] [get_event_date(...)]   (one list per call)
right:  [chess.rating(...), court_case.search(...), get_event_date(...)]     (one list)
```

**12. Too few calls**: 2.0%
```
asked:  heat capacity at 300 K / 2.5 m³, again at 350 K, then at 1.5 m³   (3 cases)
model:  2 calls: (300 K, 2.5 m³), (350 K, 1.5 m³)
right:  3 calls: (300, 2.5), (350, 2.5), (300, 1.5)
```

Takeaway: types 2, 3, 8 and 9 (plus invented arguments) are format slips, not reasoning errors, and together cost
35%. Each twin copies one of these traps.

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
| failure types (§3.5) | E0 | `methodology/01b_test_set_failure_analysis.md` §1, §4 | – |
| poster twin example (Q16) | twins_v1 `tw1_st4` | `src/traingen/twins_v1/single.py` (st4) | `data/train/twins_v1/attempts.jsonl` |
| cost | – | `02_training_data.md` "What the earlier rounds taught us"; `teacher_search.md` §6b–6c | – |
| prior work uses 60k–126k rows | – | `report/main.tex` §2; `methodology/references.md` | – |

Recompute any test-set row with
`uv run python -m src.scripts.score_eval_run <per_case.jsonl> --set eval_set_v1 --placebo results/kaggle/cs682-eval-placebo200-eval-set-v1/per_case.jsonl`.
