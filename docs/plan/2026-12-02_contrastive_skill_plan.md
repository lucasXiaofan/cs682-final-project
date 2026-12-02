# Last experiment: where training tasks come from, and what each row must show (2026-12-02, revised)

## 0. Main question and the design dimensions

**Main research question.** How should supervised fine-tuning data be built so that a weak small student (Gemma 4 E2B) becomes a better tool user, not only a higher BFCL scorer?

Building SFT data means making a decision at each stage. Below, each stage is mapped to what E0–E8 and T0 showed.

| # | dimension | question | evidence so far | status |
|---|---|---|---|---|
| 1 | what to target | which problems become rows? | Rows come from items the base fails (sampled up to 2×) that the teacher solves. Unsolved items give no correct row (138 of 288 held-out failures: no teacher solves). By failure type, behaviour and argument failures are fixed at about 2× the placebo's rate; BFCL-convention failures are not (114 twins, no gain). Untargeted generic tool data hurt (E1: 85 fixes, 96 breaks). | answered (targeted vs untargeted is indirect: E1 used another generator) |
| 2 | who answers | which teacher? | E3b: DeepSeek (other family, short thinking) +13.3 vs Gemma 31B +3.8 dev f gap | answered, one comparison near dev noise |
| 3 | how much | how many rows? | E3a: 103 too few; E6 512 > E5 280 on held-out (d +8.5 vs +4.5) | answered within 100–512 |
| 4 | what to mix in | the base's own passing traces? | E7: without anchors relevance fixes 7 → 1, memory 13 → 9, d halves | answered: keep about 1 anchor per 2 targeted rows |
| 5 | how to train | recipe | E4: 3 epochs / lr 2e-4 fixes less | fixed, not a data question |
| 6 | surface vs behaviour | do tool names matter? | E8: renamed memory API keeps the gain | answered: names don't, behaviour does |
| 7 | **where tasks come from** | rewrite benchmark failures (twins), or write broad skill tasks on many invented APIs and apps? | Twins gain inside BFCL but not on untouched sets (T0: fixes at the placebo's level, breaks about 2×). Multi-turn on our 4 apps barely reaches BFCL's apps (7 of 46). | **open: the binding constraint** |
| 8 | **what each row shows** | the action only, or the action and the condition that makes it right? | T0: the retrieve action carried to a new backend without its condition (40 / 30 of 50 vs base 1); untrained memory writing got worse | **open** |

Dimensions 1–6 are the recipe we have. The two open ones are the ones T0 says decide transfer, so the last experiment covers both with two adapters, using E6 as the third arm:

| arm | task source | rows show | answers |
|---|---|---|---|
| E6 (exists) | twins of BFCL train_source failures, 4 own apps | action | – |
| **S-broad** | skill-first: many invented APIs and about 12 small invented apps; BFCL failures set only the skill weights | action | E6 vs S-broad → **dimension 7** |
| **S-pair** | same tasks as S-broad | action + contrast (half the rows are the "action is wrong" twin of another row) | S-broad vs S-pair → **dimension 8** |

All three use 512 rows, the DeepSeek teacher, about 1 anchor per 2 targeted rows and the fixed recipe. That keeps dimensions 1–6 at their answered settings.

**Not equal in every respect.**
- E6 vs S-broad changes the task source, the API and app count, and drops the convention twins, all together. It compares recipe A with recipe B, not one factor.
- S-broad vs S-pair differs only in the pairing.

**Expected reading:**
- **Dimension 7.** S-broad may be at or below E6 on held-out BFCL, because E6's tasks are shaped like BFCL's. It should break less than E6 on the blind transfer tier. If it does not, task source is not what limits transfer.
- **Dimension 8.** S-pair should keep the warranted-action rate and push the unwarranted rate back to the base's. S-broad is expected to show the same reflex as E6.

The sections below give the mechanism behind dimension 8, the measures and the build. Section 7 places it in the literature.


This replaces T1–T2 of `2026-12-01_final_training_plan.md`. It follows from T0 (`docs/experiments.md`, T0 row): on BFCL sets no training touched, E5 and E6 fix no more than the placebo and break about twice as much.

## 1. What "teaches what, not when" means

Every tool-use skill we train has two parts:

- **the action**: call a function, abstain, call `memory_retrieve`, ask for a missing argument, store a fact;
- **the condition**: the state of the conversation that makes the action right. Examples: a fitting tool exists; the fact is not already in the prompt; a required argument is missing; the fact is new.

A twin row shows the action in a context where it is right. It never shows the same kind of context where the action would be wrong. A student fitting these rows can learn either rule:

| rule the student could learn | fits the twin rows? | behaviour on a new API or backend |
|---|---|---|
| "retrieve when the answer is not in front of me" (the condition) | yes | retrieves only when needed |
| "in memory tasks, retrieve before answering" (the reflex) | yes | retrieves always, even when useless |

Supervised fine-tuning gives no reason to prefer the first rule. The reflex is simpler, so a 2B model can be expected to learn it.

**What T0 showed.**
- On the summary backend the memory text is already in the prompt; the base answers 28 of 50 questions without retrieving (1 retrieve in 50).
- E5 and E6 retrieve on 40 and 30 of 50 questions. The action carried over to a new API, and the condition did not.
- A neighbouring skill no row covered got worse: they re-append text they already stored, so facts fall off the summary's size cap.
- Same pattern elsewhere:
  - the multi-turn adapters break more ask-when-missing items than they fix;
  - on JavaScript, E5 and E6 each break 4 of 33 base-right items (placebo 0) while fixing at the placebo's rate.

So the gains inside BFCL can be explained by the reflex: held-out BFCL items mostly sit in contexts where the reflex happens to be right.

T0 alone does not prove it. Three other explanations fit T0 too:

- **H-drift.** Any SFT on BFCL-shaped rows moves the model away from formats it has not seen (Java, JS, the summary backend). The breaks are general drift, not a missing condition.
- **H-content.** The twins cover too few APIs and skills. With wider coverage, the same "action only" rows would transfer.
- **H-capacity.** A 2B model with QLoRA r16 cannot hold conditional rules, whatever the data.

## 2. Why contrastive pairs test it

**Contrastive pair.** Two tasks on the same invented API, written together, that differ in one detail. That detail flips the right action:

| skill | half A: action is right | half B: same setup, action is wrong |
|---|---|---|
| call vs abstain | a tool fits the request | the closest tool computes something else → no call |
| ask vs call | a required argument is missing → ask | the argument is given → call |
| missing tool | the needed function is absent → say so / ask | the function is present → call it |
| retrieve vs answer | the fact is not in the prompt → retrieve | the fact is already in the prompt → answer directly |
| store vs skip | a new fact → store it | a fact already stored → do not re-append |
| look up vs act | an id is unknown → look it up first | the id was given earlier in the turn → act directly |

The two halves of a pair share the API, the wording and the topic. The only thing the student can use to tell them apart is the condition, so the reflex no longer fits the data. That is exactly what a paired design is for: it removes the shortcut (contrast sets, Gardner et al. 2020, use the same idea for evaluation).

**The decisive comparison is an ablation, not S-pair against E6.**
- S-pair is trained on both halves of the pairs.
- S-broad is trained on the same skills, the same invented APIs and the same row count, using only A halves: 256 of them shared with S-pair, plus 256 more A tasks.
- Both use the same recipe, teacher and anchor rule.
- The pairing is the only thing that differs between them.

| outcome | reading |
|---|---|
| S-pair keeps the action where it is right and drops it where it is wrong; S-broad does it in both | **supports the hypothesis**: pairing teaches the condition |
| both condition correctly | H-content: wider coverage was enough, and pairing adds nothing |
| both still show the reflex | H-capacity, or the pairs were too few |
| both break off-distribution while their unwarranted-action rates stay low | H-drift: the breaks are not about conditions |

E6 and the placebo are kept as reference points; no new runs are needed for them except on the new eval pieces below.

## 3. What we measure, and is the score expected to go up?

**Primary measure: conditional action rates, not accuracy.** For each skill, two rates:
- **warranted rate**: P(action | the condition holds). Higher is better.
- **unwarranted rate**: P(action | it does not hold). Lower is better.

The reflex index is the unwarranted rate minus the base's. Counting actions in the logs is enough to get these; no checker is needed.

**Predictions, declared before any S-pair data is written:**

| measure | E6 (measured or expected) | S-broad expected | S-pair expected |
|---|---|---|---|
| retrieve when the memory is in the prompt (summary backend) | 60% (30/50) | high | near base (≤ 10%) |
| ask when the argument is given (multi_turn_base-style, probe set) | – | up | near base |
| transfer suite, blind tier: break gap to placebo | Java +1.6, JavaScript +12.1 (T0) | about E6 | **≤ +5** |
| transfer suite, blind tier: fix gap to placebo | ≤ 0 | ≤ 0 | **> 0** (this is the success bar from T2) |
| eval_set_v1: fix gap to placebo | +9.9 | – | may be lower than E6 (no BFCL-shaped rows); acceptable if the break gap is no worse |

**So, does the eval score go up?** Not necessarily, and that is intended.
- On held-out BFCL, S-pair may score *below* E6, because E6's rows are shaped like BFCL items and S-pair's are not.
- The result we want is a lower break rate off-distribution and unwarranted-action rates near the base, with fixes at least at the placebo's level.
- If S-pair matches E6 inside BFCL and breaks less outside it, the method is better for the goal (a better tool user), even if no headline number rises.

## 4. Eval changes needed

The existing eval cannot measure the condition directly, so three changes, all frozen before S-pair data is written:

1. **Transfer suite v2 (`data/eval/transfer_v2.json`)**, split into two declared tiers.
   - **Blind tier** (decides the claim):
     - simple_java and simple_javascript (already run);
     - memory_vector, rerun with the encoder fixed (unset `HF_HUB_OFFLINE` for that step, or pre-cache all-MiniLM-L6-v2 in the offline dataset);
     - a 30-item sample of `multi_turn_long_context`, without the 18 parent conversations.
     - None of these has been opened.
   - **Targeted tier** (reported, not decisive): memory_rec_sum and multi_turn_miss_param/func. T0 shaped the S-pair design, so these are no longer blind.
   - New runs: base, placebo and E6 on memory_vector and long_context; S-pair and S-broad on the whole suite.
2. **Decision probes (`data/eval/probes_v1.json`, ~120 items, 20 per skill, 10 per side).**
   - Matched pairs written by a separate writer pass on API domains that no S-pair task uses (a held-out domain list fixed in advance).
   - Scored by action counts.
   - Caveat: S-pair is trained in this pair format, so probes measure mechanism (does E6 show the reflex, does S-broad), not the headline claim. The headline stays the BFCL blind tier.
3. **Reflex index from existing logs, zero cost.**
   - Unwarranted retrieve rate on memory_rec_sum (memory in the prompt), from the T0 runs.
   - Call rate on relevance items vs single-turn items (from dev_v1 runs).
   - Totals only, no eval_set_v1 item opened.

**Optional outside-BFCL test (T3): When2Call** (NVIDIA, NAACL 2025).
- Why: it measures this exact decision (call, ask a follow-up, or say it cannot), so it is the cleanest test outside BFCL.
- How: use its multiple-choice log-probability scoring, which runs offline.
- Before using it: check the licence. Its training split must never be used.

## 5. Training data (S-pair and S-broad)

- **512 rows each.** S-broad: 512 action-side tasks over six skills, weighted like E6's skill mix minus the convention twins. S-pair: 256 of those tasks plus their 256 contrast halves. The 256 shared tasks keep the two arms comparable.
- **Multi-turn on about 12 small invented apps** (E6 used 4), so dimension 7 also tests app diversity. Each app has its own procedure rules (sign in first, look up an id, confirm before writing).
- **Invented APIs only, in many domains.**
  - No row is written from a BFCL item; BFCL train_source failures only set the skill list and its weights.
  - Memory skills use two invented backends (key-value and summary-style), with personas written from scratch. No finance or healthcare content, because those mirror the held-out memory scenarios.
  - Java and JavaScript stay out of training; argument types vary more widely on Python-style APIs.
- **Pipeline: the existing twin pipeline with a `skill` parent instead of `twin_of`.**
  - New module set `src/traingen/skills_v1/`.
  - `twins.py` accepts `parent = "skill:<name>"` for this set only. The leak check against all of BFCL V4 is unchanged.
  - A new check rejects a pair whose halves differ in more than the declared detail (token diff outside the marked span).
  - Base check: up to 2 samples on the local server, one request at a time, watching RAM. A base-wrong half becomes targeted (DeepSeek medium teaches); a base-right half becomes an anchor (the base's own trace).
  - **Both halves of a pair stay in the set either way.** Pairs must not be dropped by role.
- **Recipe unchanged:** r16, lr 1e-4, 2 epochs, seed 3407, thoughts unedited.

## 6. Order, cost and the one-look rule

| step | where | cost |
|---|---|---|
| 1. freeze transfer_v2 + probes_v1 and declare §3's predictions in `docs/experiments.md` | local | – |
| 2. write the S-pair / S-broad tasks (Sonnet writers), check them, leak check | local | ~$1 |
| 3. base check of ~720 tasks | local server, one request at a time | the slow step, several hours |
| 4. DeepSeek teach the targeted halves | OpenRouter | < $1 |
| 5. train S-pair and S-broad | Kaggle, zavcodes | ~1–2 h each |
| 6. S-pair and S-broad on transfer_v2 + probes; base, placebo and E6 on the new blind pieces | Kaggle, zavcodes + shashankbhatt | ~10 h total |
| 7. only if S-pair passes the blind-tier bar: S-pair on eval_set_v1 once (logged as a further look) | Kaggle | ~3 h |

- Token 1 (langzhelu) is not used.
- If time runs short, drop step 7 and the probes. The S-pair vs S-broad ablation on the blind tier is the irreducible part.

## 7. Where this sits in the literature (quick search, 2026-12-02; not a full survey)

**Known already:**
- **When to call is a known problem.** When2Call (Ross et al., NAACL 2025) benchmarks call / ask / cannot-answer. It finds preference optimisation (RPO) with chosen-vs-rejected answers helps more than SFT.
- **Tool overuse is known**, and distillation can copy redundant teacher calls into the student:
  - SMART (Qian et al., 2025);
  - "Alignment for Efficient Tool Calling" (EMNLP 2025);
  - a 2026 IJCAI paper on distilled redundant calls.
- **Failure-driven data synthesis is an active line:**
  - LoopTool's error-driven expansion makes "structurally similar but contextually diverse" samples from failures, which is what our twins are;
  - FUSE; PaDA-Agent;
  - LLM2LLM and Targeted Data Generation, earlier.
- **Name and format overfitting in function calling is known:**
  - Hammer: function masking, with naming-style drops across benchmarks;
  - STAR (2026) reports SFT collapsing on a different call format.
- **SFT vs RL for transfer is contested.** ToolRL claims RL generalises better. A 2026 controlled study across Qwen3 0.6B–32B finds LoRA-SFT best in distribution and RL ahead off-distribution by under a point on average.

**What this project can add, stated with its limits:**
1. **A placebo for tool-use distillation.**
   - Fine-tuning on 200 tool-free chat rows fixes 16.5% of single-run base failures.
   - The failure-driven papers above report gains against the base model or size-matched synthetic data. We found none with a placebo, so part of their reported gain may be regression to the mean plus generic tuning.
   - This is a methodological point any of them could adopt.
2. **Where the cost of failure-driven SFT lands.**
   - The twins pass a leak check, yet the gain stays inside the benchmark's distribution.
   - The break gap is about +0.7 on held-out BFCL and about +19 on untouched BFCL sets.
   - In-distribution evaluation, which those papers use, would not see this. One benchmark, one student, so it is a case study, not a law.
3. **Mechanism: the action transfers without its condition**, and an untrained neighbouring skill (memory writing) degrades.
   - The overuse papers attribute extra calls to redundant teacher trajectories or RL rewards.
   - Here every teacher trajectory was right in its own context; the condition was lost by the student.
4. **If S-pair beats S-broad:** minimal-pair SFT, with no preference loss, restores the condition at 2B. When2Call needed RPO, so this would be a cheap alternative worth reporting. If it fails, the negative result is also informative: paired SFT is not enough, consistent with When2Call's SFT vs RPO gap.

**Confirmations, not novel:**
- anchors reduce breaks (self-distillation: SDFT, S3FT);
- renamed APIs keep memory gains (Hammer);
- a different-family short-thinking teacher taught more than the student's own family (near dev noise; treat as weak).

Sources: When2Call https://arxiv.org/abs/2504.18851 · SMART https://arxiv.org/abs/2502.11435 · Alignment for Efficient Tool Calling https://aclanthology.org/anthology-files/pdf/emnlp/2025.emnlp-main.898.pdf · RADAR/SMARTER https://www.ijcai.org/proceedings/2026/0670.pdf · LoopTool https://arxiv.org/pdf/2511.09148 · FUSE https://aclanthology.org/2026.realm-1.13/ · PaDA-Agent https://ar5iv.labs.arxiv.org/html/2510.18143 · Hammer https://arxiv.org/abs/2410.04587 · STAR https://arxiv.org/pdf/2602.03022 · ToolRL https://arxiv.org/html/2504.13958 · SFT or RL for tool-calling agents https://arxiv.org/pdf/2609.17848 · Contrast sets https://arxiv.org/abs/2004.02709
