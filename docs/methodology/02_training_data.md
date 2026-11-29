# 02. Training data: size, mix, synthesis, checks, think vs. call

**Where each design choice comes from.** Every choice below is tagged:

| tag | source |
|---|---|
| **[lit]** | the literature (papers in [references.md](references.md)) |
| **[pilot]** | our own analysis of why the first adapter `pilot200v2-think-qlora-r16-ep2` scored below the base model (2026-11-28; page: `docs/2026-11-28_pilot200v2_regression.html`, https://claude.ai/artifact/AbMGFvxZdUw8vEAKbWGNio) |
| **[lit + pilot]** | a literature method that we adopt because the pilot analysis showed we need it |

Status words: **adopted** (in the v4 plan of [05](05_updated_design.md)), **proposed** (from the pilot analysis, not yet in code; steps in [the to-do list](#to-do-training-data-v4-after-the-pilot-analysis)).

## What the first 200 rows did (pilot analysis, summary)

Base model (thinking on) vs. `pilot200v2-think` on the same 1,003 items: 56.1% → 55.0%, 85 fixes / 96 breaks, McNemar p = 0.46.
Overall, the drop could be noise. Three category shifts are significant on their own:

| shift | fixes / breaks | exact p | accuracy |
|---|---|---|---|
| multi-turn worse (`multi_turn_base`) | 4 / 18 | 0.004 | 31% → 17% |
| abstention worse (`irrelevance` + `live_irrelevance`) | 8 / 25 | 0.005 | 72.5 → 65.0, 70.1 → 62.6 |
| parallel calls better (`parallel_multiple`) | 21 / 5 | 0.003 | 63.6 → 78.5 |

Breaks cluster on items that **only thinking** solves: 61 of 175 (35%) items that the base gets right with thinking on but wrong with it off were broken.
Only 35 of 388 (9%) items it gets right in both modes were broken. Three properties of the rows explain this:

1. **Thinking collapse.** Training thoughts have a median of 25 words (p90 113). `compress_thought` rewrites long reasoning into ≤ 90 words, and 51 of 519 steps
   (45 of them multi-turn) carry the filler "The request is clear; I answer directly." The adapter copied the length. Its median output on single-turn
   categories is 0.25-0.33x the base's (e.g. `irrelevance` 448 → 116 tokens), so the deliberation that thinking mode adds was lost.
2. **Easy negatives only.** All 51 abstain rows ask questions unrelated to the tool ("hey there!", "who directed Arrival"). Near-miss share
   (≥ 30% of the query's words in the tool's name or description): 4% / 0% in training vs. 28% in the test. The broken test items are near misses. The adapter
   calls the on-topic tool and invents values (`api_key=""`, `language="en"`, last year's dates). No row shows "the tool fits, but a required value is missing, so ask".
3. **Batching dependent calls.** 87 of 200 rows contain a step with several calls. 21 of 84 multi-turn user turns batch them, sometimes on purpose when the calls depend on each other.
   In the test, the adapter sends `set_budget_limit(budget_limit=)` in the same step as the exchange-rate lookup it needs, and it stops chains early
   (8 state mismatches, 5 empty turns among the 18 breaks). The same signal explains the `parallel_multiple` gain.

The reused v3 rows have the same properties: thought median 25 words, 179 filler steps of 2,071, 9.9% near-miss abstains, 46 of 102 multi-turn rows batched.
So the v4 plan as adopted (825 of 1,000 rows reused) would carry all three forward. The sections below are written with that in mind.

Limits: one adapter, one seed, no placebo run yet. Part of the 96 breaks is ordinary LoRA churn. The three shifts are significant, and the example
outputs match the mechanisms. The training/inference mismatch in the thought gate (see *Think vs. call*) is a hypothesis.

## How many rows

| evidence | rows | lesson |
|---|---|---|
| LIMA (Zhou et al. 2023) | 1,000 | a small, curated set can align a strong pretrained model |
| s1K (Muennighoff et al. 2025) | 1,000 | **selection matters**: difficulty + diversity + quality together beat random, longest-trace or diversity-only selection |
| LIMO (Ye et al. 2025) | 817 | curated reasoning samples can draw out abilities the base model already has |
| APIGen / xLAM (Liu et al. 2024) | 60,000 | broad function-calling skill from scratch needs far more data, verified in several stages |
| FireAct / AgentTuning | 500-1,900 agent trajectories | a few hundred to a few thousand trajectories already change agent behaviour |

- **[lit] adopted.** Our goal is narrow: fix specific failure types of an instruction-tuned model that can already call tools. That puts us in the LIMA / s1K regime,
  where **~1,000 high-quality, verified rows** is a reasonable upper size.
- **[lit] adopted.** **200 ⊂ 500 ⊂ 1,000, nested**, with the same distribution, gives a three-point size curve with no confound from changing the mix.
- **[pilot] proposed.** The size curve only means something if the 200-row point does not regress. Train the fixed 200-row set first and gate the 500 / 1,000 runs on
  the dev split (to-do T12). More rows of the pilot kind would multiply the three signals above by 5.

## Which mix of tasks

**Old rule (pilot_200_v2):** rows per category in proportion to the base model's **wrong** count per category on the test set.
**[lit]** This follows the error-driven idea (LLM2LLM, Lee et al. 2024: generate new data from the student's failures; s1K: pick hard examples). It has three problems:

1. **Nothing protects skills the base already has.** **[lit + pilot]** The first adapter broke 17% of base-right items, most often abstention and multi-turn.
   The standard fix is **rehearsal / replay**: mix in examples of skills to keep (Dong et al. 2024 find that the *amount* of each skill's data matters more than the exact ratio).
   LoRA forgets less than full fine-tuning (Biderman et al. 2024), but not nothing.
2. **The counts came from the test set.** **[lit]** See 01: use a dev split, or at least only category-level counts, never test-item text or outputs.
3. **Counts favour big categories, not fixable ones.** Memory has 140 wrong items, but many memory failures need retrieval behaviour that 200 rows may not teach,
   while format-type failures in `parallel` are fixed quickly. Proportional-to-failures is a fair default, but do not read a small gain in a big category as "distillation failed".

**Current rule (adopted, 70/30 mirror of the test set):**

| share | what | how allocated | source |
|---|---|---|---|
| ~70% **targeted** | tasks aimed at the base model's failure types (failure taxonomy on the dev split) | proportional to failure counts per (category, failure type), largest remainder | [lit] LLM2LLM, s1K |
| ~30% **anchor** | tasks of every category where the base model is usually right | in proportion to each category's base-right stratum weight | [lit] rehearsal (Dong et al. 2024) |

The 200 and 800 sets use the same quota table (800 = 4x 200 in every cell), so 200, 800 and the 1,000 union share one distribution.

**Changes to the mix from the pilot analysis (proposed):**

- **[lit + pilot] Anchors must be real rehearsal, not just a count.** In `plan_v4` today a reused row fills its slot's targeted count first, then the anchor count,
  so "anchor" rows are the same kind of rows. Anchors should be base-right-type tasks solved by the **student itself** (its own passing trajectory, see *How rows are made*).
  That is self-synthesized rehearsal (Huang et al. 2024) and self-distillation fine-tuning (Yang et al. 2024): training on the model's own outputs closes the
  distribution gap that drives forgetting. Set `role = anchor` by how the row was made (to-do T11).
- **[lit + pilot] Abstention rows: three kinds, about one third each** (to-do T6):

  | kind | example | answer | source |
  |---|---|---|---|
  | off-topic (what exists now) | "who directed Arrival" + an Elo calculator | no call | [lit] BFCL irrelevance |
  | **near miss**: same domain, different question | "what does purple mean in computer vision" + a colour-psychology tool | no call | [pilot]; function masking for irrelevance (Hammer, Lin et al. 2025) |
  | **missing required value**: the tool fits, a required parameter is not given | "list files in the directory" + `list_directory_contents(dir_path)` | ask for the value, no call | [lit] When2Call (Ross et al. 2025: call / ask a follow-up / cannot answer) |

  Each near miss gets a **contrastive sibling**: the same tool schema with a request it really answers, so the boundary is learned instead of the topic.
  **[lit]** contrast sets (Gardner et al. 2020). Target: the training near-miss share close to the test's 28%, measured with the same overlap script (to-do T1).
- **[pilot] Multi-turn gets new rows** instead of reusing all 120 (v4 has 0 new), aimed at the dev split's chain failures. Calls-per-turn mix follows the test's
  ground truth: 1 call 64%, 2 calls 21%, 3+ calls 14% (to-do T9).

## How rows are made

1. **[lit] adopted. Tasks are written new** (Claude Code agent): new functions, environments and personas; only *structure* is taken from BFCL (category, number of tools and calls,
   parameter types, failure type). This follows APIGen / ToolACE (synthetic APIs) and protects against test leakage.
2. **[lit] adopted. Each task has a checking program**: expected call(s), "no call", end state of the executed environment (multi-turn), or the remembered answer (memory).
   **[pilot] proposed, two more checker rules:**
   - *No invented values* (to-do T7): every argument must come from the request or an earlier tool result. Reject `""`, placeholder URLs (`example.com`) and
     unstated values for required parameters. The adapter produced all of these. **[lit]** This is a semantic check in the sense of APIGen's format → execution → semantic stages.
   - *No batched dependent calls* (to-do T8): a call whose argument value first appears in a tool result of the same step fails the trajectory. Independent calls may still
     share a step (that is what `parallel` and `parallel_multiple` test).
3. **Who writes the trajectory.**
   - Pilot rows: **[lit]** the teacher solves, the checker filters (rejection sampling; STaR, Zelikman et al. 2022; APIGen). DeepSeek main, Kimi fallback, teacher stored per row.
   - **[lit + pilot] proposed: student first, teacher only where the student fails** (to-do T3, T4). For every task, sample the base student with thinking on
     (k = 4, temperature 0.7) and keep a passing trajectory: rejection-sampling fine-tuning on the student's own samples (RFT, Yuan et al. 2023; STaR).
     These rows are in the student's own reasoning style and length, which is what the pilot lost.
     Tasks with no passing student sample get the teacher trajectory, either with its reasoning **uncompressed** up to the 512-token cap, or rewritten by the student
     given the correct calls as a hint (STaR rationalization). Each row stores `thought_source = student | teacher | rationalized`, and the dataset README reports the shares,
     because the source of the thought is now a variable.
4. **[lit] adopted. Leak check** against all of BFCL V4 and the frozen test set (function names, parameter-name sets, query 8-grams, memory facts), plus no duplicate tasks between 200 and 800.
5. **Reuse.** **[lit]** adopted: old verified rows (pilot_200_v2, train_800_v3) may fill a quota cell when their category (and memory slot) matches. Each row records
   `origin = reused:<set> | new:v4`, and the dataset README has a per-cell table of reused vs. new rows.
   **[pilot] proposed, reuse filters** (to-do T10): a reused row is rejected if it has a filler thought, batches dependent calls, or is an off-topic abstain row beyond the
   off-topic third of its slot. For reused rows that pass, keep the task and the final calls, but take the thought from the student sample (step 3) where one passes.
   Rough size: 150-250 of the 825 planned reused rows fail the filters; the freed cells get new rows.

## Think vs. call

- **[lit] adopted. Same tasks, same final calls**: the `think` row adds reasoning in Gemma's thought channel, and the `call` row has only the answer.
  This isolates the effect of the reasoning text (Distilling Step-by-Step, Hsieh et al. 2023: rationales help small students).
- **Thought length: a cap and a floor.**
  - **[lit] adopted, cap ≤ 512 thought tokens per turn.** Students at or under 3B learn worse from long chain-of-thought (Li et al. 2025, "learnability gap").
  - **[pilot] proposed, floor.** The pilot shows the other side of the same paper: thoughts far shorter than the student's own are also a distribution shift.
    Li et al. find that small students learn best from reasoning close to their own capacity (shorter chains, smaller teachers, or a mix), not from the shortest
    possible text. Our 25-word thoughts replaced the student's ~300-500-token reasoning and erased most of the thinking-mode gain.
    Rule: the training median thought length per category must be within about **0.7-1.3x** of the base model's own median on the dev split (to-do T5).
    The old note that think rows are "only ~90 tokens longer than call rows, which is good" is withdrawn. That small gap is the symptom.
  - **[pilot] proposed, no filler thoughts.** Steps without real reasoning either get a generated thought or have their thought tokens masked out of the loss (to-do T2).
- **[lit] adopted. Loss balance.** When reasoning tokens dominate the loss, the short call tokens get little training signal (BalanceSFT, 2025). Report the
  thought-token share. With student-length thoughts this share goes up, so check the ratio and consider weighting the call tokens.
- **[pilot] hypothesis, thought gate.** `render.py` opens Gemma's thought gate for every past assistant step in training, while at inference the template only
  shows the current step's thought. Multi-turn is the only category where training contexts contain old thoughts that inference contexts never do. A cheap test is to train
  one variant where earlier steps' thoughts are dropped from the context (only the current step thinks), matching inference (to-do T13, optional).
- **[lit] adopted. Train and evaluate in the same mode**: a think adapter is evaluated with thinking on and a call adapter with thinking off, each against the base model
  in the same mode. Cross-mode evals are optional extras.

## Fixed training recipe (not studied)

QLoRA on the 4-bit base, LoRA r16, lr 1e-4, 2 epochs, `MAX_LEN` 8,192 (no row is dropped), one T4. **[lit]** Fine-tuning results vary with seed and data order (Dodge et al. 2020),
so train **at least one configuration twice with a different seed** to measure seed variance. Choose epochs and checkpoints on the dev split, never on the test set.

## Checks before a training set is published

| check | threshold | source |
|---|---|---|
| quota per cell (200 / 800 exact, 500 nested) | exact | [lit] adopted |
| row ≤ 8,192 tokens, thought ≤ 512 tokens per turn | all rows | [lit] adopted |
| leak check vs. BFCL V4 + frozen test set | 0 rule hits | [lit] adopted |
| median thought tokens per category vs. base model's own (dev split) | 0.7-1.3x | [pilot] proposed |
| filler thoughts | 0 | [pilot] proposed |
| near-miss share of abstain rows | ≈ 28% (test share) | [pilot] proposed |
| missing-value (ask) rows among abstain rows | ≈ 1/3 | [lit + pilot] proposed |
| batched dependent calls | 0 | [pilot] proposed |
| invented / placeholder argument values | 0 | [lit + pilot] proposed |
| `thought_source` shares reported | reported | [lit + pilot] proposed |

## To-do: training data v4 after the pilot analysis

Order: T1-T2 and T5-T8 can start now. T3 needs the frozen test + dev split (it must not sample test items). T12 waits for T1-T11.

- [ ] **T1** `src/report/data_audit.py`: the pilot analysis as a script. Per training set: thought words (median, p90, ≤ 30-word share), filler count,
  abstain near-miss share (≥ 30% word overlap), rows / turns with batched calls, calls-per-turn mix. Run it on pilot_200_v2, train_800_v3 and every new v4 set.
- [ ] **T2** `src/traingen/render.py`: remove the filler thought "The request is clear; I answer directly." Steps without reasoning get a generated thought
  (student, T3) or a loss mask on their thought tokens (`src/train/sft_qlora.py`).
- [ ] **T3** Student sampling: a Kaggle notebook (from `kaggle/notebooks/build.py`, same `server.py` as the eval notebooks) that runs the base model with thinking on,
  k = 4, temperature 0.7, on every v4 task (reused + new) in BFCL prompt mode. It scores each sample with the task's own checker and writes the accepted student trajectories with
  `thought_source = student`. Uses no test or dev items.
- [ ] **T4** Teacher fallback without compression: drop `compress_thought` (or raise its limit to the 512-token cap). Optional STaR rationalization for tasks where both student
  and teacher pass but only the teacher's thought exists. Store `thought_source`.
- [ ] **T5** Thought-length floor in `plan_v4` checks: per category, training median within 0.7-1.3x of the base model's median on the dev split (base output tokens from the dev-split labelling run).
- [ ] **T6** `src/traingen/tasks_v4/`: abstain tasks of the two new kinds (near miss, missing required value → ask) and a contrastive sibling for each near miss.
  New checker outcome `ask` (no call, the text asks for the missing parameter).
- [ ] **T7** Checker rule *no invented values*: reject `""`, placeholder URLs and unstated required values. Apply to new and reused rows.
- [ ] **T8** Checker rule *no batched dependent calls* (an argument that first appears in a tool result of the same step). Re-run the teacher with the rule
  on reused multi-turn rows that fail (21 turns in v2, 46 rows in v3), or drop them.
- [ ] **T9** `src/traingen/tasks_v4/`: new multi-turn tasks with real dependent chains (lookup → action), aimed at the dev split's chain failures. Calls-per-turn mix 64 / 21 / 14%.
- [ ] **T10** `src/traingen/plan_v4.py`: reuse filters (filler thought, dependent batching, off-topic abstain beyond a third). Recompute the gap list and the cost
  (expected well under $1 extra at $1.11 per 1,000 rows; hard cap $6).
- [ ] **T11** Anchors: anchor rows = base-right-type tasks with the student's own passing trajectory (T3); `role` set by provenance, not quota order.
- [ ] **T12** Gate: train the fixed 200-row think set + the placebo, evaluate on the **dev split** first. Go on to 500 / 1,000 and the test set only if
  abstention (near-miss items), multi-turn and adapter thought length do not drop against the base.
- [ ] **T13** (optional) Thought-gate test: one 200-row variant with earlier steps' thoughts dropped from the training context, matching inference.
- [ ] Update [05_updated_design.md](05_updated_design.md) (quota/reuse table, cost) and the dataset READMEs once T10 gives the new reused/new split.
