# 01. Evaluation data: the final eval set and the quick dev set

> **Status 2026-12-02.**
> - **The sets and scoring below are current.**
> - **eval_set_v1 looks:** placebo, E5 (declared main) and E6; E9 adds a fourth, multi-turn only, on `data/eval/mt_apps_v1.json`.
> - **Transfer tier added:** `data/eval/transfer_v1.json` (T0), for BFCL sets no training or choice used ([07 §4](07_experiments_and_transfer.md)).
> - **Reporting rules added after the self-check:**
>   - report memory per scenario;
>   - its interval is too narrow when clustered per item;
>   - report d with and without memory;
>   - do not rank variants on dev below its noise (about 9 d points).

**Goal.** Measure what the base model is bad at, then check two things after fine-tuning:
- did it get better at those things?
- did it regress on what it was already good at?

**Result.**

| set | items | use | Kaggle 2×T4 |
|---|---:|---|---|
| [`eval_set_v1`](../../data/eval/eval_set_v1.csv) | 613 | final check, once per candidate model | 3–4 h |
| [`dev_v1`](../../data/eval/dev_v1.csv) | 181 | quick sanity check, rerun freely | ~1 h |

Both are built from the 3,746 already-labelled items in [`pool_v0`](../../data/eval/pool_v0.csv) by `src/scripts/build_final_eval.py`. Runs on either set are scored by `src/scripts/score_eval_run.py`.

## What the pilot measured

The two thinking-on runs (base and pilot-200 adapter) completed all 1,003 items of the old 70/30 test set. [Base run](https://www.kaggle.com/code/langzhelu/cs682-eval-base-think) · [Pilot run](https://www.kaggle.com/code/langzhelu/cs682-eval-pilot200v2-think)

| Metric | Base | Pilot-200 | Change |
|---|---:|---:|---:|
| Overall | 563/1,003 (56.13%) | 552/1,003 (55.03%) | −1.10 pp |
| On historical QAT-wrong items | 297/702 (42.31%) | 288/702 (41.03%) | −1.28 pp |
| On historical QAT-right items | 266/301 (88.37%) | 264/301 (87.71%) | −0.66 pp |

The same run, split against the bnb thinking-on base labels used from now on:

| capability | fixed / base-wrong (f) | broke / base-right (b) | natural base accuracy p | natural-weighted change (1−p)·f − p·b |
|---|---:|---:|---:|---:|
| single-turn | 57/164 (34.8%) | 39/354 (11.0%) | 78.5% | −1.2 pp |
| relevance | 8/67 (11.9%) | 25/163 (15.3%) | 84.6% | −11.1 pp |
| multi-turn | 4/69 (5.8%) | 18/31 (58.1%) | 31.0% | −14.0 pp |
| memory | 16/140 (11.4%) | 14/15 (93.3%) | 9.7% | +1.3 pp |
| all | 85/440 (19.3%) | 96/563 (17.1%) | | **−6.3 pp** (mean of the 4) |

Label stability, from the items that also have a thinking-off label:

| base item | pilot changed it |
|---|---:|
| wrong, but right with thinking off ("boundary") | fixed 35/66 (53%) |
| wrong both ways (stable) | fixed 50/374 (13%) |
| right, but wrong with thinking off | broke 61/175 (35%) |
| right both ways (stable) | broke 35/388 (9%) |

What this means for the design:
1. **The pilot flips many items both ways.** It fixes 19% of the wrong items and breaks 17% of the right ones. Much of this is churn, and it concentrates on unstable labels. Hence the placebo noise floor (rule 4).
2. **The headline number depends on the item mix.** The overall change shown on the 70/30 set (−1.1 pp) hides a natural-weighted −6.3 pp. At the same flip rates, a 70%-wrong mix would even have displayed +8.4 pp (0.7 × 85/440 − 0.3 × 96/563). Hence: report f and b separately, plus the reweighted change (rules 2 and 5).
3. **The damage is in relevance, multi-turn and memory**, not single-turn. Every capability needs enough right items to see regression (rule 2).

## Design choices, most important first

| # | Design choice (concrete) | Reason | Source |
|---|---|---|---|
| 1 | **Three separate uses of the labelled pool.** `eval_set_v1`: final check, run once per candidate model. `dev_v1`: quick check, rerun freely. `train_source`: the only items new training tasks (twins) may be written from. A family touched by eval or dev is closed to the later uses; its unselected siblings are `held_back`. | A set that guides decisions slowly overfits. Writing a twin from an item makes its fix rate a measure of the twin, not of transfer. Keeping dev out of `train_source` lets the dev fix rate predict the eval-set fix rate. | Reusable holdout: [Dwork et al., 2015](https://arxiv.org/abs/1506.02629). Test reuse: [Recht et al., ICML 2019](https://proceedings.mlr.press/v97/recht19a.html). The 43 twinned items here ([06](06_training_data_from_failures.md)). |
| 2 | **Stratify each capability by base outcome, 50/50 wrong/right** where the pool allows: single-turn 150/150, relevance 99/100, multi-turn 46/20, memory 38/10. Report the fix rate f on wrong items and the break rate b on right items separately. | The question has two sides, so it needs two denominators of similar size. Equal n gives f and b equal precision. A natural sample would be about 80% right in single-turn and relevance, and over 90% wrong in memory, leaving one side nearly unmeasured. | Negative flips: [Yan et al., CVPR 2021](https://arxiv.org/abs/2011.09161). Negative flips of up to 60% in LLM updates: [MUSCLE, 2024](https://arxiv.org/abs/2407.09435). Pilot: 96 breaks against 85 fixes (table above). |
| 3 | **The base outcome is the existing greedy, thinking-on label** (one Kaggle run per item; no new labelling). Items that also have a thinking-off label are tagged boundary or stable, and reported as a slice. | This is the configuration that gets scored, so the label matches the comparison. Four sampled labels per item would cost about 4× a full labelling run. Known weakness: single-run labels are noisy. 17 of the 43 twinned items were greedy-wrong but passed at least 3 of 4 sampled runs, and boundary items are fixed 4× as often (53% vs 13%). Rule 4 absorbs this noise. | Single-output evals ignore non-determinism: [Song et al., NAACL 2025](https://arxiv.org/abs/2407.10457). Resampling is preferred when affordable: [Miller, 2024](https://arxiv.org/abs/2411.00640). Our sampled check: `data/results/analysis/base_samples_twin_parents.jsonl`. |
| 4 | **Noise floor: a placebo adapter.** It is trained with the same QLoRA recipe on 200 general-chat rows with no tool use ([Dolly-15k](#the-placebo-adapter-noise-floor)), and scored on the same sets. The headline is the paired gap: f − f_placebo and b − b_placebo. | Any LoRA update flips fragile items without learning tool use. The wrong stratum was also selected on one noisy measurement, so part of it "improves" by itself (regression to the mean). Subtracting the placebo removes both effects. | Regression to the mean under selection on a baseline value: [Barnett et al., 2005](https://pubmed.ncbi.nlm.nih.gov/15333621/). Seed variance: [Madaan et al., 2024](https://arxiv.org/abs/2406.10229). [`placebo_200`](../../data/train/placebo_200/README.md). |
| 5 | **Never quote the raw accuracy on the set.** Report the natural-weighted change instead: d_c = (1 − p_c)·f_c − p_c·b_c. Here p_c is the capability's natural base accuracy: single-turn 78.5%, relevance 84.6%, multi-turn 31.0%, memory 9.7%, from the pool, which covers every in-scope BFCL item except 100 unlabelled multi-turn ones. d is the mean of the 4 capabilities, equally weighted. | The strata are enriched, so the raw accuracy depends on the mix (the +8.4 pp illusion). Each stratum is a proportional sample of its population (rule 9), so the reweighting is exact. | Stratified estimation: [Fogliato et al., 2024](https://arxiv.org/abs/2406.07320). Pilot: −1.1 pp raw vs −6.3 pp reweighted (table above). |
| 6 | **The eval set excludes every family with an item read one by one:** 144 ids quoted in `docs/`, `src/` or the twin tasks, plus the 43 twinned items, which removes 130 families. Families stay whole: `live_*` items by function set (the middle id number), memory by scenario, everything else alone. | Items studied individually shaped the taxonomy and the training tasks. Siblings share the same function schemas. The aggregate failure taxonomy still saw every item, and that leak is accepted. | Keep a separate, uncontaminated eval set and check overlap by exact match: [practical guide, 2025](https://arxiv.org/abs/2506.13023). [Dwork et al., 2015](https://arxiv.org/abs/1506.02629). The id scan lives in `build_final_eval.inspected()`. |
| 7 | **Paired comparison, family-clustered 95% intervals.** The same items and the same checker are used for every model. 2,000 bootstrap draws resample families within each capability × stratum cell. | Pairing removes item-difficulty variance. Clustered standard errors can be 3× the naive ones. | [Miller, 2024](https://arxiv.org/abs/2411.00640) and [Anthropic, 2024](https://www.anthropic.com/research/statistical-approach-to-model-evals). |
| 8 | **Size to the Kaggle budget.** The eval set is 613 items: 5.9 GPU-h at base speed, 7.4 at pilot speed, so 3–4 h on 2×T4. Dev is 181 items, about 1 h. The old 1,003-item set took 7.3 h. | A final run must fit one 12 h session with margin. Placebo + final + 1–2 ablations must fit the weekly 30 GPU-h. Dev must be cheap enough to run after every training change. The precision table below shows what each size buys. | Measured latencies in `data/results/kaggle/cs682-eval-{base,pilot200v2}-think/bfcl/*/result`. Small sets estimate means well, random subsets less so: [tinyBenchmarks, ICML 2024](https://proceedings.mlr.press/v235/maia-polo24a.html). Hence ≥ 100 per single-turn and relevance stratum. |
| 9 | **Proportional subcategory quotas inside each stratum** (largest remainder, at least 1 per subcategory), sorted ids, `random.Random("0:<split>:<subcategory>:<outcome>")`. | Each stratum is a representative sample of its population. f and b then estimate natural rates, and the error-type mix follows the pool (`forced_call_irrelevance` largest, then `value_surface_form`). | BFCL capability taxonomy: [Patil et al., ICML 2025](https://proceedings.mlr.press/v267/patil25a.html). |
| 10 | **Memory by whole scenario.** Eval: healthcare + finance (38 wrong / 10 right). Dev: notetaker (24 / 1). train_source: customer + student. The 4 items Epoch AI flagged as defective are dropped. Memory is reported, but read with caution. | A scenario's prerequisite sessions cost 149–442 s each, whatever the number of questions. Epoch found defects in 7 of the 10 memory items it sampled. The pilot broke 14 of 15 memory-right items. With only 2 scenarios, the memory interval is item-level and optimistic. | [Epoch AI BFCL review](https://epoch.ai/benchmarks/berkeley-function-calling-leaderboard/review). [BFCL memory blog](https://gorilla.cs.berkeley.edu/blogs/16_bfcl_v4_memory.html). Kaggle latencies. |
| 11 | **Multi-turn: the 100 labelled items are split 66 eval / 16 dev / 18 train_source.** The 100 unlabelled `multi_turn_base` items stay untouched for a later, larger eval. | Only labelled items can be stratified. Multi-turn is the costliest category, at 152–188 s per item. | Kaggle latencies. |
| 12 | **Keep base-wrong items no teacher solved (157 of 333), by design.** Report f on three slices: teacher solved (176, the distillation target); unsolved with both teachers giving exactly the base's answer (49, a suspected strict or ambiguous gold; sensitivity slice); other unsolved (108). Teacher outputs on eval items are diagnostics only, never training rows. | Removing them would select the wrong stratum on a second noisy measurement. f would then stop describing the base's real weaknesses, and the set would have to be refrozen. Their effect on the headline cancels in the placebo gap, because the adapter and the placebo face the same items. They are cheap: mostly single-turn and relevance, about 1 of the 6–7 GPU-h. They also hold the base's biggest weakness: 64 of the 99 relevance-wrong items are calls that the base, DeepSeek and Kimi all make where BFCL wants none. On the eval-set items the pilot was run on, it fixed 23.7% of teacher-solved items, 11.1% of exact-agreement items and 12.0% of other unsolved items. | [Section below](#base-wrong-items-no-teacher-solved). Teacher runs (`teacher` field). [Epoch AI](https://epoch.ai/benchmarks/berkeley-function-calling-leaderboard/review) found gold defects in 20–70% of the sampled items per category. |
| 13 | **Same inference config as the labels:** `bfcl-eval` 2026.3.23, prompt mode, thinking on, greedy, 2,048 new tokens. Unfinished or truncated items count as wrong. If the hardware or code changes, rerun the base on the set. | Base labels are reused without a rerun, so any config change breaks the pairing. Even greedy decoding drifts with batch size or hardware. | [Yuan et al., 2025](https://arxiv.org/abs/2506.09501) (numerical non-determinism). [Song et al., NAACL 2025](https://arxiv.org/abs/2407.10457). |
| 14 | **Decision rules, fixed before any result.** Dev gate before spending an eval-set run: pooled f − f_placebo > 0, and pooled b − b_placebo < +5 pp. Final claim on `eval_set_v1`: the f-gap 95% CI is above 0, the b-gap upper bound is < +5 pp (non-inferiority on what the base does well), and d ≥ 0. | Fixing margins in advance stops thresholds from being picked after seeing the numbers. Regression is a non-inferiority question, not a "no difference" one. | Non-inferiority margins: [Piaggio et al., JAMA 2012](https://doi.org/10.1001/jama.2012.87802) (CONSORT extension). |
| 15 | **Frozen manifests.** Each set's JSON records seed, rule, pool sha256, natural accuracies and every item in full. The builder refuses to overwrite. The JSON doubles as the Kaggle test-id file, and the notebooks embed the ids. | Anyone can rebuild and check the set, and no dataset upload is needed. | `src/scripts/build_final_eval.py`. `kaggle/notebooks/cs682_eval_{eval_set_v1,dev_v1}_think.ipynb`. |

## The sets

| set | single-turn W/R | relevance W/R | multi-turn W/R | memory W/R | total | Kaggle 2×T4 |
|---|---:|---:|---:|---:|---:|---|
| `eval_set_v1` | 150 / 150 | 99 / 100 | 46 / 20 | 38 / 10 | 613 (333 W / 280 R) | 3–4 h |
| `dev_v1` | 40 / 40 | 30 / 30 | 11 / 5 | 24 / 1 | 181 (105 W / 76 R) | ~1 h |
| `train_source` | 218 / 1,228 | 21 / 493 | 12 / 6 | 76 / 4 | 2,058 | (write twins from here) |
| `held_back` | 98 / 427 | 26 / 341 | | 2 / 0 | 894 | not used |

W = base wrong, R = base right. `live_relevance` has only 2 wrong items in the whole pool, both inspected, so relevance has 99 wrong items instead of 100. The per-item assignment is in `data/eval/assignment_v1.json`.

**Precision.** The table gives the 95% half-width of a rate near 20% (the pilot's rates), before clustering. Below about ±12 pp, a slice is a direction, not a result.

| set | single-turn W/R | relevance W/R | multi-turn W/R | memory W/R | pooled W/R |
|---|---|---|---|---|---|
| `eval_set_v1` | ±6.4 / ±6.4 | ±7.9 / ±7.8 | ±11.6 / ±17.5 | ±12.7 / ±25 | **±4.3 / ±4.7** |
| `dev_v1` | ±12.4 / ±12.4 | ±14.3 / ±14.3 | ±24 / ±35 | ±16 / n.a. | **±7.7 / ±9.0** |

Dev can catch a large regression or a clear gain on pooled f or b. Per-capability claims belong on the eval set.

## The placebo adapter (noise floor)

| | |
|---|---|
| data | [`data/train/placebo_200/sft_think.jsonl`](../../data/train/placebo_200/README.md): 200 rows from [databricks/databricks-dolly-15k](https://huggingface.co/datasets/databricks/databricks-dolly-15k) (human-written instruction/answer pairs, CC BY-SA 3.0). Rows mentioning code, functions, APIs or tools are removed; 200 picked with seed 0. Each answer is the Dolly answer unchanged, preceded by a short thought (≤ 60 words, DeepSeek V4.1 Flash, $0.01) so the row has the same think-then-answer shape as the tool-use rows |
| mix | open_qa 49, general_qa 48, brainstorming 32, summarization 21, closed_qa 17, classification 13, creative_writing 10, information_extraction 10 |
| size vs. a tool-use run | the same 200 rows, 2 epochs and 50 optimizer steps. The trained (model-turn) text is 140K characters vs. 240K for pilot-200 (58%). The tool-use rows are mostly long schemas in the prompt, which are not trained |
| recipe | the shared training notebook with `PLACEBO=True`, `VARIANT="think"`: LoRA r16, lr 1e-4, batch 1 × grad-accum 8, max length 8,192, seed 3407, loss on model turns only |
| trained | 2026-11-29: 200 rows, 0 dropped, 5.4 min on one T4, peak VRAM 8.4 GB, final train loss 2.32 (pilot-200: 1.55, 35 min). Adapter in `data/results/kaggle/cs682-train-placebo200-think/adapter/` |
| scored on `eval_set_v1` | 2026-11-29, [`cs682-eval-placebo200-eval-set-v1`](https://www.kaggle.com/code/langzhelu/cs682-eval-placebo200-eval-set-v1), adapter attached (`summary.json`), 613/613 generated. Fix f / break b / natural-weighted d: single 22.7% / 8.0% / −1.4 pp · relevance 13.1 / 3.0 / −0.5 · multi 4.3 / 30.0 / −6.3 · memory 15.8 / 80.0 / +6.5 · pooled 16.5 / 10.4, d −0.4 pp. Placebo churn alone breaks 30% of multi-turn and 8 of 10 memory right items, so those b values need the placebo gap. On the 241 eval items the pilot also ran on, pilot − placebo: f gap +7.3 pp [0.6, 13.9], b gap +13.2 pp [2.6, 24.0]; multi-turn b gap +35 pp [5, 60]. So the pilot's multi-turn regression is real, not churn |
| Kaggle | dataset [`langzhelu/cs682-train-placebo-200`](https://www.kaggle.com/datasets/langzhelu/cs682-train-placebo-200) (private) · notebook [`cs682-train-placebo200-think`](https://www.kaggle.com/code/langzhelu/cs682-train-placebo200-think), built by `placebo_train()` in `kaggle/notebooks/build.py` · output adapter `placebo200-think-qlora-r16-ep2` |

Examples (user → thought → answer, verbatim):

| id | Dolly category | user | thought | answer |
|---|---|---|---|---|
| placebo_006 | open_qa | What is a kite? | I need to define a kite simply for someone asking a basic question. I should mention it's a toy you can buy, lighter than air, tied to a string, flies on wind currents… | A kite is a toy that can be be purchased in a store or a specialty shop. It is a craft that is lighter an air that is tied to a string that you can fly on wind currents… |
| placebo_021 | classification | Categorize each of the following as either 'spicy', 'not spicy' or 'sometimes spicy': jalapenos, chilis, sriracha, chips, pizza, cocktails, fruit, milk | I need to sort each item by typical heat level. Jalapenos, chilis, and sriracha are clearly spicy. Chips, pizza, and cocktails vary by preparation… | Jalapenos are spicy. Chilis are spicy. Sriracha is spicy. Chips are sometimes spicy. Pizza is sometimes spicy. … Fruit is not spicy. MIlk is not spicy. |
| placebo_031 | general_qa | How many grandslams are there in Tennis in one year? | I need to recall the four major tennis tournaments and their order and surfaces… | There are four grandslams in one year. It starts with Australian open which is played on hard court… |
| placebo_093 | closed_qa | Where can I find Leptodactylus tapiti? *(+ a Wikipedia paragraph)* | The user asks where to find this frog, and the provided text already states it's endemic to Brazil… | Leptodactylus tapiti is a species of frog that are native to Brazil. Its natural habitats are moist savanna, subtropical or tropical high-altitude grassland, and rivers. |

The Dolly answers keep their typos ("be be", "lighter an air", "MIlk"). This is intended: the placebo should change the weights about as much as a real run, not teach anything useful. Whatever it fixes or breaks on BFCL is churn.

## Base-wrong items no teacher solved

Wrong items in each set, by what the two teachers did:

| set | capability | teacher solved | unsolved, teachers = base answer | unsolved, other |
|---|---|---:|---:|---:|
| `eval_set_v1` | single-turn | 75 | 21 | 54 |
| | relevance | 33 | 28 | 38 |
| | multi-turn | 40 | 0 | 6 |
| | memory | 28 | 0 | 10 |
| | **all** | **176** | **49** | **108** |
| `dev_v1` | all | 56 | 17 | 32 |

What these items are, from 4 `train_source` examples of the biggest group: relevance items where both teachers failed. Eval items are not read.
- "Find a bakery that sells sourdough bread in Chicago", given `grocery_shop.find_specific_product`: base, DeepSeek and Kimi all call it with `city="Chicago", product="sourdough bread"`.
- "list the server of type", given a server-admin tool set: all three call `list_servers()`.

BFCL's gold says no call in both cases. These are judgement calls of the benchmark, not skills a teacher can show.

**Decision: keep them.**
- They are part of what the base gets wrong on BFCL.
- They cost little.
- Their effect cancels in the placebo gap.

Read f on three slices, all printed by `score_eval_run.py`:

| slice | what it tells you |
|---|---|
| teacher solved | did distillation transfer what the teacher can do? (primary target) |
| unsolved, teachers = base answer | did the model learn BFCL's stricter abstention? Distillation from these teachers should not move it |
| unsolved, other | items no one solves, against the placebo's churn on the same items |

## How to run and score

1. Run `kaggle/notebooks/cs682_eval_dev_v1_think.ipynb` or `kaggle/notebooks/cs682_eval_eval_set_v1_think.ipynb`, with the adapter attached. The notebooks are built by `kaggle/notebooks/build.py`. The base needs no rerun: its labels are the strata.
2. Download `per_case.jsonl` and run:

   ```
   uv run python -m src.scripts.score_eval_run per_case.jsonl --set dev_v1 --placebo <placebo per_case.jsonl>
   ```

   It prints per capability:
   - f, b and d with their family-bootstrap 95% CIs;
   - the gaps to the placebo;
   - the fix rate on the three teacher slices.
3. Run the placebo adapter once on each set, and do it before the first real comparison: train it with `cs682-train-placebo200-think`, then attach its output to the eval notebooks.
