# 2026-11-02: Gemma 4 E2B baseline on BFCL + evaluation-set design

## 1. Setup (for the Methods section)
- Model: Gemma 4 E2B-it (`google/gemma-4/transformers/gemma-4-e2b-it/1`), bf16, greedy decoding (`do_sample=False`), thinking disabled (`enable_thinking=False`), max 256 new tokens.
- Hardware: Kaggle, one Tesla T4 (second T4 unused, `CUDA_VISIBLE_DEVICES=0`). Wall time 4,160 s for 1,240 items (about 3.4 s/item).
- Benchmark: BFCL **V3** single-turn Python files run on Kaggle; later checked that V4 single-turn files are the same questions (1,236 of 1,240 items identical by question + function schema; differences are 2 `parallel` and 2 `irrelevance` items). V4 additionally has `memory` and `multi_turn_*`, so V4 is used from now on.
- Prompt-mode (no native tool API): schemas + question in one user message, answer must be a Python call list (`src/bench/single_turn.py: PROMPT`).
- Scoring: our re-implementation of the BFCL AST check (name, required params, value in accepted list, no extra params, call count; irrelevance = must output `[]`). **Not the official checker**; the notebook scorer and the shared V4 scorer disagree on 2 of 1,240 items. Final paper numbers should be re-scored with `bfcl-eval`.

## 2. Results (baseline, 1,240 items)
| Category | n | Accuracy |
|---|---|---|
| simple_python | 400 | 91.0% (V4 re-score 91.2%) |
| multiple | 200 | 88.0% |
| parallel | 200 | 64.5% (65.0%) |
| parallel_multiple | 200 | 48.5% |
| irrelevance | 240 | 66.7% |
| **overall** | 1,240 | **74.7%** (74.8%) |

Raw: `results/kaggle-e2b-baseline-v3/raw/bfcl_results.json`; normalized: `results/kaggle-e2b-baseline-v3/cases.jsonl`; readable: `results/reports/kaggle-e2b-baseline/report.md`.

### Error breakdown (312 wrong items, V4 re-score)
| Failure type | Count |
|---|---|
| output not a parseable Python call list (format; e.g. JSON `{"name":..}` instead of `f(a=1)`) | 159 (51%) |
| made a call although no function applies | 68 |
| wrong/missing/out-of-range parameter | 57 |
| wrong number of calls (parallel) | 19 |
| wrong function | 9 |

Take-aways: (i) about half the errors are **format** errors, the cheapest thing fine-tuning should fix, so expect big gains on parallel/parallel_multiple from format alone; separate this from "real" tool-selection gains in the analysis (RQ4 discussion); (ii) `simple_python` is at 91%, near the proposal's 90% headroom cutoff, so little to gain there and it mostly serves as a regression canary; (iii) `irrelevance` over-calling (68) is the abstention failure.
Caveat: the 159 format failures partly reflect OUR prompt/parser; a native tool-call interface (as used for the official V4 runs) may show a different split. Report this as a prompt-format sensitivity.

## 3. Evaluation-set strategy
Goal: measure improvement AND catch degradation after fine-tuning, with a fixed, pre-registered set.

**A. Single-turn 500** (`data/eval_sets/eval_ids_single_turn_500.json`, built by `src/bench/selection.py`, seed 0): 100 per category, up to half baseline-**wrong** (headroom: does fine-tuning fix them?) and the rest baseline-**correct** (regression check: does fine-tuning break what worked?). Realized: 209 wrong + 291 correct (fewer wrong items exist in simple_python (35) and multiple (24), so those are filled with correct ones).
**B. V4-only 200** (to be selected from the local baseline runs below): memory + multi_turn_base cases, again a mix of baseline-wrong ("challenging") and baseline-correct. Purpose of the correct ones: detect degradation of multi-step / tool-loop ability after single-turn fine-tuning.
**Report both** (i) overall accuracy on the subset and (ii) **fix rate** (wrong -> correct) and **regression rate** (correct -> wrong) separately, with paired bootstrap CIs.
**Bias warning (important for the paper):** because items were chosen using the baseline's outcomes, the baseline's accuracy on the subset is about 42% by construction, not 74.7%. Never compare the subset score to the full-benchmark score; report baseline-on-subset next to fine-tuned-on-subset, and quote full-benchmark numbers separately. Regression to the mean also inflates "fix rate" slightly (greedy decoding at T=0 makes this small; the baseline is deterministic up to numerics).
The 500/200 items are evaluation-only: never used for training or teacher prompting, and decontaminate teacher data against them (function name, parameter names, query 8-grams).

## 4. Local V4 runs (this laptop, LM Studio, Gemma 4 E2B MLX 4-bit, thinking OFF, first 20 + 20 cases)
Harness: official `bfcl-eval` 2026.3.23 (native tool calls, temperature 0), driven by `src/scripts/run_v4_local.sh` (defaults). Experiment folder: `results/20261102-1428_lmstudio-gemma-4-e2b-nothink_mt20-mem20/` (summary.json, cases.jsonl, report.md).

| Set | Cases | Correct | Accuracy |
|---|---|---|---|
| multi_turn_base (first 20 of 200) | 20 | 1 | 5.0% |
| memory_kv (first 20 of 155, all `customer` scenario) | 20 | 0 | 0.0% |

Timing (1 worker): about 1,496 s inference for 20 multi-turn + 10 replay sessions + 20 memory questions; multi-turn about 14.7 s/case; memory questions about 2.3 s each once memory is built (the replay of 10 sessions / 109 user turns dominated the 24 min); scoring 8 s. Earlier with thinking ON, E2B took 4 to 33 s per single-turn item.
Failure types: multi-turn: 9 file-system state mismatches, 4 missing execution results, 3 Twitter-API state mismatches, 2 empty responses, 1 MessageAPI mismatch. Memory: **in the 3 inspected cases the model answered "I do not know" without calling any memory-search tool**, even though the replay had stored the facts (snapshot contained e.g. Seattle, age 35). So memory failure here is failure to retrieve (tool use at question time), not failure to store. Needs a thinking-ON comparison before concluding; do not over-interpret 20 cases.
Harness lessons (reproducibility): (1) BFCL's `--run-ids` runs every category in the id file at once and ignores `--test-category`; memory questions need their `depends_on` replay (prereq) entries in the id list. (2) BFCL's OpenAI handler discards the text answer when a server returns `tool_calls: []` (LM Studio does); fixed in `RegistryHandler._parse_query_response_FC`; before the fix every memory answer was empty (0/20 for the wrong reason). (3) The local E2B is a different build from the Kaggle bf16 model, so do not compare numbers across them.

### 4b. Same 40 cases with DeepSeek (API, thinking OFF) and time estimate for full Gemma E2B V4
`deepseek/deepseek-v4.1-flash-1017` via OpenRouter (reasoning disabled, top-5 logprobs requested, `require_parameters`), same 20 multi_turn_base + 20 memory_kv ids (`results/20261102-1535_openrouter-deepseek-v4.1-flash-nothink_same-cases-as-20261102-1428/`).
| Model | multi_turn_base | memory_kv | Total | Inference time |
|---|---|---|---|---|
| Gemma 4 E2B (local, no thinking) | 1/20 | 0/20 | 1/40 | 1,496 s |
| DeepSeek V4.1 Flash (API, no thinking) | 9/20 | 6/20 | 15/40 | 1,142 s |
Logprobs: saved for the final text output in 23 of 40 cases (6/20 memory questions, 11/20 multi-turn; plus 6 replay sessions); where present, 99% of tokens carry a real 5-alternative list. In the remaining cases the API returned no logprobs (cause unverified; provider routing is the suspect). Tool-call turns carry no useful logprobs.
Gemma E2B full-run estimate (1 worker, no thinking; rates from the 20+20 run): multi-turn 16.4 s/case; memory replay about 9.9 s per user turn (323 turns over 5 scenarios = about 53 min per backend: customer 18, student 18, finance 8, healthcare 6, notetaker 4 min); memory question about 2.3 s. 200 multi-turn = about 55 min; 155 memory questions x 3 backends = about 1 h per backend, about 3 h total (vector/rec_sum unmeasured; rec_sum probably slower). **About 4 h total, 4 to 5.5 h range.** Thinking ON measured about 10x slower on 6 short single-turn items (14.0 vs 1.4 s), so about 40 h if that ratio held (agentic loops may differ).

## 5. Open items
- Re-score baseline with official `bfcl-eval` (single-turn) to replace the in-house scorer.
- Select the V4-only 200 after local runs finish; record the final id file under `configs/`.
- Decide thinking ON vs OFF for the final comparison (proposal lists thinking as a baseline).
