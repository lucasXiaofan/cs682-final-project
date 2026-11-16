# 2026-11-03: public Kaggle dataset, QLoRA base model, V4 multi-turn + memory baseline on Kaggle

## 1. What was picked (and why)
| Decision | Choice | Why |
|---|---|---|
| Model (baseline = QLoRA base) | `unsloth/gemma-4-E2B-it-unsloth-bnb-4bit` (Hugging Face, Apache 2.0, not gated) | Unsloth's pre-quantized dynamic 4-bit Gemma 4 E2B-it. QLoRA trains a LoRA adapter on top of exactly these frozen 4-bit weights, so baseline vs fine-tune differ only by the adapter. Smaller download than the 16-bit `unsloth/gemma-4-E2B-it` (which also works with `load_in_4bit=True`). |
| Fine-tuning tool | Unsloth `FastModel` + TRL `SFTTrainer`, LoRA on language layers only | Unsloth publishes Gemma 4 E2B text fine-tuning notebooks (incl. Kaggle variants); same install recipe as our notebook. |
| V4 categories | `multi_turn_base` (200) + `memory` (155 questions) with the `memory_kv` backend | Multi-turn variants (`miss_func`, `miss_param`, `long_context`) and other memory backends (`vector` needs an embedding model, `rec_sum`) are left out for now; each is one more line in the notebook's `JOBS` dict. |
| Evaluation mode | Official `bfcl-eval` 2026.3.23, **prompt mode** (tool docs in the system prompt, model writes `[f(a=1), ...]`), greedy, thinking off, max 1024 new tokens | Matches the plain-text target we will train on; the official checker (executes multi-turn calls; whole-word match for memory answers). Not directly comparable to the 2026-11-02 LM Studio run, which used native function calling (FC mode). |

### Can QLoRA training run on Kaggle? Yes
- Hardware: 2x Tesla T4 (16 GB each, no bf16 -> fp16), 12 h per session, ~30 GPU-h per week.
- Memory: E2B in 4-bit is ~3-4 GB of weights; LoRA (r=8-16) + 8-bit AdamW + gradient checkpointing fits a T4 with sequences of a few thousand tokens. BFCL multi-turn prompts (tool docs + history) are 3-8k tokens, so use `max_seq_length` ~8192 and batch 1 with gradient accumulation.
- Unsloth trains on ONE GPU (the second T4 can't be used for the same training run); use it to evaluate at the same time.
- Needs internet (pip + HF download), i.e. a phone-verified Kaggle account. Save the adapter to `/kaggle/working/` and download it, or publish it as a Kaggle dataset/model and attach it to the eval notebook (`ADAPTER = "/kaggle/input/..."`).

## 2. What was created
- **Public Kaggle dataset** `langzhelu/cs682-bfcl-v3-v4`: https://www.kaggle.com/datasets/langzhelu/cs682-bfcl-v3-v4
  One file `cs682_bfcl_v3_v4.json` (2.4 MB): V3 Python single-turn (simple 400, multiple 200, parallel 200,
  parallel_multiple 200, irrelevance 240; questions + answers) and V4 `multi_turn_base` 200 + `memory` 155
  (questions, answers, memory prerequisite conversations, multi-turn tool definitions), plus sha256 of every source file.
- **Same file in the repo**: `data/kaggle_dataset/cs682_bfcl_v3_v4.json`, built by `data/kaggle_dataset/build.py`
  from `data/bfcl_v3_single_turn/` + `data/bfcl_v4/`; `dataset-metadata.json` next to it.
  The notebook asserts that the V4 parts are identical to the data inside `bfcl-eval` (what BFCL actually runs).
- **`kaggle/` folder** (Kaggle GPU runs live here; `tutorial/` stays for teaching notebooks):
  - `kaggle/run.sh`: `upload-data DIR [--public]`, `run NOTEBOOK SLUG [--dataset ..] [--model ..] [--internet] [--gpu ..] [--no-wait]`, `status`, `output`.
  - `kaggle/README.md`: step-by-step for teammates (token in `.env`, phone verification, commands, what `kaggle kernels push` does).
  - `kaggle/notebooks/gemma4_e2b_bfcl_v4_baseline.ipynb`: installs Unsloth (kernel Python) and `bfcl-eval` (separate uv venv, it pins numpy 1.26);
    starts one OpenAI-compatible server per T4 around the 4-bit model; runs BFCL generation with one category per GPU in parallel; scores with `bfcl evaluate --partial-eval`; writes `summary.json`.
    Set `ADAPTER` to evaluate a fine-tune with the same harness.
- `.gitignore`: `docs/` is no longer ignored (docs are kept in git).

## 3. Runs
### 3.1 Smoke run (pipeline check): kernel `langzhelu/gemma4-e2b-bfcl-v4-smoke`
2 multi_turn_base cases + 1 memory_kv question (plus its 10 customer prerequisite sessions), 2x T4, one category per GPU.
Output in `results/kaggle/gemma4-e2b-bfcl-v4-smoke/` (gitignored).
- Everything worked: install, HF download, 2 servers, BFCL generation, official scoring. multi_turn_base 0/2, memory_kv 1/1 (n is too small to mean anything).
- Speed: multi-turn about 43 s/case (prompts are about 9k tokens; 8-15 s per model call). Memory: 2,028 s for one scenario's 10 replay sessions + 1 question (160 model calls, about 11 s each).
- The model already writes BFCL's call format (`[cd(folder='workspace')]`), but makes formatting errors that fine-tuning should fix:
  calls wrapped in quotes (`["mkdir(dir_name='temp')"]`, parsed as no call -> `empty_turn_model_response`), several lists
  on separate lines, and the same `archival_memory_add` repeated until BFCL's 20-step limit.
- Known harmless error: `bfcl evaluate` returns exit code 1 when a category has only 1 scored entry (`statistics.stdev` in the leaderboard table); the score file is written before that.

### 3.2 Full baseline: kernel `langzhelu/gemma4-e2b-bfcl-v4-baseline` (submitted 2026-11-03)
All 200 multi_turn_base cases (GPU 0) + all 155 memory_kv questions with their prerequisite sessions (GPU 1); 10.5 h generation budget.
Status COMPLETE (finished 20:09). Output: `results/kaggle/gemma4-e2b-bfcl-v4-baseline/` (`summary.json`, BFCL result/score files, server logs).

| Category | n | Correct | Accuracy | Generation time |
|---|---|---|---|---|
| multi_turn_base | 200 | 19 | **9.5%** | 16,865 s (4.7 h, GPU 0; 1,763 model calls, 9.6 s avg, ~8.3k prompt tokens) |
| memory_kv | 155 questions (+37 prereq sessions) | 23 | **14.8%** | 8,334 s (2.3 h, GPU 1; 689 calls, 12.1 s avg) |

Failure types (official checker):
- multi_turn_base (181 wrong): final state differs from ground truth 64 (`instance_state_mismatch`); no parseable call in a turn 63 (`empty_turn_model_response`,
  mostly the quoted-string format `["mkdir(...)"]`); execution results miss expected ones 37; hit the 20-step limit 17 (`force_terminated`).
- memory_kv (132 wrong): all `answer_not_found` (the final answer does not contain an accepted string).
- 188 model calls (87 multi-turn, 101 memory) were a single end-of-turn token, i.e. the model chose to stop; no server errors, no prompt over 32k tokens.

Takeaway for training: about a third of the multi-turn failures are pure output format (`empty_turn_model_response`), the cheapest target for QLoRA SFT.
Caveat: prompt mode, 4-bit weights, so not comparable to leaderboard FC numbers or to our 11-02 LM Studio run.
