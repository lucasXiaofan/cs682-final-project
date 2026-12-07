# E9: multi-turn app split, execution plan (2026-12-02)

Ticket #136. Last experiment before the 2026-12-15 presentation. Written so a coding agent can run it end to end. Methodology background: `docs/methodology/07_experiments_and_transfer.md` §5. The earlier contrastive plan (`2026-12-02_contrastive_skill_plan.md`) is kept for the record only.

## 1. Question and decision rule

The teacher (DeepSeek V4.1 Flash) solves 40 of 46 held-out multi-turn failures, but the student (Gemma 4 E2B) fixes only 3 (E5) to 7 (E6). E6's multi-turn rows ran on 4 apps of our own (`src/traingen/envs/`), never BFCL's. Two explanations fit:

1. **Learnability.** A 2B model cannot learn long app procedures from about 100 SFT rows, even for apps it trained on.
2. **Transfer.** It learns them, but only for the apps it trained on.

**Design.**
- **Adapter M4, multi-turn only.** About 100 teacher-solved tasks on renamed copies of 4 of BFCL's 8 apps.
  - Trained apps: MessageAPI, TicketAPI, TradingBot, TravelAPI.
  - Held-out apps: GorillaFileSystem, MathAPI, TwitterAPI, VehicleControlAPI.
  - 100 rows matches E6's multi-turn block (105 rows on our own apps), so only the app source differs.
  - All rows are teacher rows (no base check, no anchors) in this fast version.
- **Test set.** The 82 multi-turn items of eval_set_v1 + dev_v1 (66 + 16), grouped by the apps they use:

  | group | items | base-wrong |
  |---|---|---|
  | trained apps only | 33 | 15 |
  | held-out apps only | 29 | 27 |
  | mixed | 20 | – |

  Base and placebo already have runs on all 82, so only M4 needs a new eval.
- **Why this split.** It is the 4/4 split with the most items in each pure group, chosen from app counts only.

**Decision rule** (declare it in `docs/experiments.md` at step 1, before any result):

| M4 vs placebo, fix gap | reading |
|---|---|
| trained-app group > 0 (interval above 0) and held-out group ≈ 0 | **transfer** is the bottleneck: procedures are learned per app |
| trained-app group ≈ 0 | **learnability**: about 100 SFT rows do not teach multi-turn at 2B |
| both groups > 0 | our own apps were too unlike BFCL's; app-like training transfers across apps |

**Caveats.**
- The trained-app group is an upper bound: it trains on the test apps' behaviour under new names. That is an exception to "type C only on our own envs" (CLAUDE.md), made for this diagnostic only and labelled as such everywhere. The claim rests on the held-out group.
- With only 15 base-wrong trained-app items, only a large effect will clear zero. If the result is unclear, add the 100 unassigned items (§5).

## 2. Code map (what exists)

| file | state | what it does |
|---|---|---|
| `src/traingen/bfcl_apps_renamed.py` | **done, self-check passes** | Wraps BFCL's MessageAPI, TicketAPI, TradingBot and TravelAPI as ChatLinkAPI, HelpdeskAPI, BrokerageAPI and TripDeskAPI. |
| `src/traingen/mtapps.py` | **written, not run yet** | CLI with `suite`, `write`, `teach` and `package`; details below. |
| `src/traingen/gen_multiturn.py` | reference | The original type C generator on our own envs. `mtapps.py` mirrors its `WRITER` prompt, `validate()` and `solve_and_verify()`. |
| `src/traingen/bfcl_bridge.py` | reused | `register_env_class` (points BFCL's executor at our module); `prep_functions`; `rollout_multi` (teacher in BFCL prompt mode); `verify_multi_turn` (BFCL `multi_turn_checker` + one-list rule); `batched_dependency`; `multi_turn_checker`; `quiet`; `MODEL_NAME`. |
| `src/traingen/common.py` | reused | `chat` (OpenRouter; reads `.env` itself, so no export needed); `extract_json`; `COST`; `REASONING`; `TEACHER_MODEL` (`deepseek/deepseek-v4.1-flash-1017`); `append_jsonl` / `read_jsonl`; `OUT` = `data/train`. |
| `src/traingen/leakcheck.py` | reused | `check([], text)`: BFCL 8-grams and TF-IDF < 0.6 on the task text. |
| `src/traingen/render.py` | reused | `rows_for(acc, filler=False)` → (call row, think row) in the Gemma 4 chat template. |
| `src/traingen/package_twins.py` | reused | `BASE_TOKENIZER`; `MAX_TOKENS` = 10240 (longer rows are dropped). |
| `src/traingen/twins.py` | reused | `_per_turn`, `_thoughts` (thought-length bookkeeping). |
| `src/traingen/memrenamed.py` | reference | Same pattern, done for memory in E8 (teach → package → manifest). |
| `kaggle/notebooks/build.py` | **needs edits (step 5)** | `twin_train(teacher, manifest=..., owner=...)` builds a training notebook from a manifest; `eval_split(split)` builds an eval notebook from `data/eval/<split>.json`. |
| `kaggle/run.sh` | reused | `upload-data DIR [--public]`; `run NB SLUG --dataset ... --model ... --kernel ... --public --no-wait`; `status`; `output`. |
| `src/scripts/score_eval_run.py`, `src/scripts/score_transfer.py` | reference | Fix/break scoring and the cluster bootstrap. `score_mt_apps.py` (step 9) is a small variant. |
| `data/eval/assignment_v1.json`, `data/eval/pool_v0.json` | inputs | Splits, and base labels (`items[id]["labels"]["base_think_correct"]`). |

**`bfcl_apps_renamed.py`, how it works.**
- `APPS` maps each new class to its BFCL class, module, doc file and suite text, with `{old fn: (new fn, {old param: new param})}`.
- The wrapper owns a real BFCL instance and **shares its `__dict__`**, so BFCL's state checker (`vars()`) sees the original state attributes. Only the renamed methods are public, so old names fail like unknown functions.
- Old function names inside result text are rewritten to the new ones.
- Helpers:
  - `docs(cls)`: BFCL-format function docs with the new names;
  - `default_state(cls)`: BFCL's `DEFAULT_STATE`;
  - `register()`: registers all 4 classes with BFCL's executor;
  - `ORIGINAL`: maps new → BFCL class name;
  - `HELD_OUT`: the held-out apps.
- Self-check: `uv run python -m src.traingen.bfcl_apps_renamed`. It must print `OK` for all 4 apps and `leakcheck ... clean`.

**`mtapps.py` subcommands.**
- **`suite`**
  - Writes `data/eval/mt_apps_v1.json`: the 82 ids, each with `label` (`right` / `wrong` from pool_v0's base labels), `group` and `split`.
  - Never print or quote these ids.
- **`write --n N --workers W`**
  - DeepSeek (no reasoning, T 0.9, JSON mode) writes one task from the `WRITER` prompt. The prompt contains:
    - tool listing and default states, plus a train_source parent's start state as a format example (`EXAMPLE_PARENT`);
    - 3–4 turns and two traps from `TRAPS`;
    - a theme from `THEMES`.
  - `gold_ok` runs the gold path turn by turn on the renamed apps and requires:
    - no error result;
    - at least 2 turns that change state;
    - BFCL's checker accepting gold vs gold.
  - Then the leak check runs.
  - Each task records `twin_of` (one of the 5 trained-app train_source parents in `PARENTS`) and its `traps`.
  - Output, append-only: `data/train/mtapps_v1/tasks.jsonl`, with `valid` / `why` per attempt.
- **`teach [--ids a,b] --workers W`**
  - DeepSeek medium solves each valid task, at T 0.6, then 0.9, then 1.0, until a pass.
  - The pass is checked by `verify_multi_turn` against the gold and `batched_dependency`.
  - Output: `data/train/mtapps_v1/teach.jsonl`; costs go to `costs.jsonl`.
- **`package --kaggle-user zavcodes`**
  - Writes `data/train/sft_mtapps<N>_deepseek_med/` (`sft_think.jsonl`, `sft_call.jsonl`, `dataset-metadata.json`) and `data/train/sft_mtapps<N>_deepseek_med_manifest.json`, in the shape `twin_train` reads.

## 3. Steps

Kaggle accounts (token names in `.env`):

| token | account | use |
|---|---|---|
| `KAGGLE_API_TOKEN` | langzhelu | **do not use** (about 5 GPU h left) |
| `KAGGLE_API_TOKEN_2` | shashankbhatt | ~7 h left |
| `KAGGLE_API_TOKEN_3` | zavcodes | ~19 h left, **use this one** |

Quotas reset 2026-12-05. In zsh, never `source .env`; export the one token you need before calling `kaggle/run.sh` (it only reads `.env` when `KAGGLE_API_TOKEN` is unset):
```bash
export KAGGLE_API_TOKEN=$(sed -n 's/^KAGGLE_API_TOKEN_3[[:space:]]*=[[:space:]]*//p' .env | tr -d " \"'") PATH="$PWD/.venv/bin:$PATH"
# (.env keys have a space before '=', so a plain grep '^KAGGLE_API_TOKEN_3=' matches nothing and run.sh falls back to token 1)
```
The Kaggle CLI is `.venv/bin/kaggle`.

### Step 1. Freeze the test suite (2 min)
```bash
uv run python -m src.traingen.mtapps suite     # expect: 82 {'trained': 33, 'held_out': 29, 'mixed': 20}
```
Add the E9 row to `docs/experiments.md` now, with the decision rule from §1. That declares it before any result.

### Step 2. Write tasks (~2 h, under $0.50)
```bash
uv run python -m src.traingen.mtapps write --n 3 --workers 2      # smoke test
```
Read `data/train/mtapps_v1/tasks.jsonl`. For invalid rows, read `why`. Likely fixes:
- **Wrong state format** (TradingBot `orders` / `stocks`, TravelAPI tokens and cards). Tighten `formats()` or add another example start state from a train_source parent (`EXAMPLE_PARENT`; HelpdeskAPI has none yet).
- **`turn k: Error during execution`.** The gold path is wrong. Keep rejecting these; never relax the check.
- **`only 1 turns change state`.** Fine to keep rejecting.

Aim for a valid rate of 50% or more; then:
```bash
uv run python -m src.traingen.mtapps write --n 130 --workers 6
```
Checks before moving on:
- Count valid tasks per app combination; each app should appear in at least 25.
- No two tasks have near-identical first turns. Optional: TF-IDF between our own tasks, as in `twins.near_duplicates`.
- `max_tfidf` is below 0.6 for every task (the leak check already enforces it).

### Step 3. Teacher solves (~1 h, under $0.50)
```bash
uv run python -m src.traingen.mtapps teach --ids multi_turn_base_ma0,multi_turn_base_ma1 --workers 2   # smoke test
uv run python -m src.traingen.mtapps teach --workers 4
```
- **Expected pass rate** within 3 tries is 60–80%. If fewer than about 95 tasks pass, run `write` with a higher `--n` and `teach` again (both resume).
- **If many attempts fail on one error**, look at the `why` column:
  - `force-terminated` (step limit): usually a bad task; drop it.
  - `instance_state_mismatch`: the gold may be ambiguous; drop the task.
- **Never** edit or shorten teacher thoughts.

### Step 4. Package (~5 min)
```bash
uv run python -m src.traingen.mtapps package --kaggle-user zavcodes
```
Check the manifest:
- `rows` is about 100;
- `left_out_too_long` is small;
- `by_capability_role` is `multi_turn/targeted` only.

### Step 5. Notebooks (`kaggle/notebooks/build.py`, ~20 min)
Never edit `.ipynb` files by hand.

1. In `__main__`, after the memrenamed block, add:
   ```python
   for m in sorted((ROOT / "data/train").glob("sft_mtapps*_deepseek_med_manifest.json")):
       save("cs682_train_mtapps_think.ipynb", twin_train("deepseek_med", manifest=m.name, owner="zavcodes"))
   ```
   `twin_train` asserts that the row count equals the manifest's `rows` and prints the mix.
2. In `eval_split`:
   - add `"mt_apps_v1": "about 2.5 h"` to `hours`;
   - cap the budget as for `transfer_v1`: `TIME_BUDGET_H = 3.5`.
3. Add `"mt_apps_v1"` to the split loop: `for split in ("eval_set_v1", "dev_v1", "transfer_v1", "mt_apps_v1")`.
4. Run `uv run python kaggle/notebooks/build.py`.
5. Check that `kaggle/notebooks/cs682_eval_mt_apps_v1_think.ipynb` exists. Its `test_ids.json` cell lists 82 multi_turn_base ids.

### Step 6. Upload the training data (~10 min)
```bash
kaggle/run.sh upload-data data/train/sft_mtapps<N>_deepseek_med --public
.venv/bin/kaggle datasets status zavcodes/cs682-train-mtapps<N>-deepseek-med   # wait for "ready"
```

### Step 7. Train M4 on Kaggle (~1 h GPU)
```bash
kaggle/run.sh run kaggle/notebooks/cs682_train_mtapps_think.ipynb cs682-train-mtapps<N>-deepseek-med-think \
  --dataset zavcodes/cs682-train-mtapps<N>-deepseek-med --dataset langzhelu/cs682-offline-packages \
  --model langzhelu/gemma-4-e2b-it-unsloth-bnb-4bit/transformers/default/1 --public --no-wait
kaggle/run.sh status zavcodes/cs682-train-mtapps<N>-deepseek-med-think
```
- Internet stays off. Training uses the fixed recipe (r16, lr 1e-4, 2 epochs, seed 3407, max length 10240).
- The adapter lands in the kernel output at `/kaggle/working/adapter/`.
- If `run.sh` does not pin the Docker image, push with this `kernel-metadata.json` instead, via `.venv/bin/kaggle kernels push -p <dir> --accelerator NvidiaTeslaT4`. This is the pattern T0 used.
  ```json
  {"id": "zavcodes/<slug>", "title": "<slug>", "code_file": "<nb>.ipynb", "language": "python", "kernel_type": "notebook",
   "is_private": false, "enable_gpu": true, "enable_internet": false,
   "dataset_sources": ["langzhelu/cs682-offline-packages", "..."], "kernel_sources": ["..."],
   "model_sources": ["langzhelu/gemma-4-e2b-it-unsloth-bnb-4bit/transformers/default/1"],
   "docker_image": "gcr.io/kaggle-private-byod/python@sha256:fc720c15545eb096a510e1f085b17fc118387a007599424d953a4f327b71cacf"}
  ```

### Step 8. Evaluate M4 on the 82 items (~2.5 h GPU)
This run is a further eval_set_v1 look (multi-turn only); log it.
```bash
kaggle/run.sh run kaggle/notebooks/cs682_eval_mt_apps_v1_think.ipynb cs682-eval-mtapps-m4-mt-apps-v1 \
  --kernel zavcodes/cs682-train-mtapps<N>-deepseek-med-think --dataset langzhelu/cs682-offline-packages \
  --model langzhelu/gemma-4-e2b-it-unsloth-bnb-4bit/transformers/default/1 --public --no-wait
kaggle/run.sh output zavcodes/cs682-eval-mtapps-m4-mt-apps-v1 results/kaggle/cs682-eval-mtapps-m4-mt-apps-v1
```
- The eval notebook finds the adapter under `/kaggle/input/notebooks/zavcodes/<train slug>/adapter`. E6's transfer run used the same pattern.
- Check `summary.json`: `items` 82, `generated` 82. Timeouts count as wrong; report them.

### Step 9. Score per app group (~30 min; new file `src/scripts/score_mt_apps.py`)
Inputs:
- `--model results/kaggle/cs682-eval-mtapps-m4-mt-apps-v1/per_case.jsonl`
- placebo: `results/kaggle/cs682-eval-placebo200-eval-set-v1/per_case.jsonl` + `results/kaggle/cs682-eval-placebo200-dev-v1/per_case.jsonl`
- references: E6 (`cs682-eval-twins512-deepseek-med-{eval-set-v1,dev-v1}`) and E5 (`cs682-eval-twins280-deepseek-med-{eval-set-v1,dev-v1}`)

Logic:
- Read groups and base labels from `data/eval/mt_apps_v1.json`.
- Keep only the 82 ids. Take each run's `correct`.
- For each group (trained / held_out / mixed / all), compute f and b for M4, the placebo, E5 and E6.
- Compute the gaps to the placebo with a 2,000-draw bootstrap. Each multi-turn item is its own family, so resample items; see `score_transfer.py`.
- Print counts (fixes and breaks out of n) next to every rate, because the groups are small.
- Print aggregates only, **never ids**.

Also record per group how often M4's failures are:
- `instance_state_mismatch`;
- `execution_response_mismatch`;
- `force_terminated`;
- an empty turn.

The checker error types come from the eval run's `bfcl/multi_turn_base/score/...` files. These are totals only, and they show *where* M4 still fails.

### Step 10. Record (~1 h)
- `docs/experiments.md`: the E9 row (result, conclusion sentence, kernels, dataset).
- `docs/methodology/07_experiments_and_transfer.md` §5: results.
- Poster `poster/poster_a1.tex` (the multi-turn subbox and the "Next" line). Rebuild with `cd poster && tectonic poster_a1.tex`; it must stay 1 page.
- Ticket #136: reply with the numbers. Then write a handoff with `ticket-relay handoff cs682 --ticket 136 ...`.

## 4. Time and compute

| step | elapsed | GPU | cost |
|---|---|---|---|
| 1 suite | 2 min | – | – |
| 2 write | ~2 h | – | < $0.50 |
| 3 teach | ~1 h | – | < $0.50 |
| 4–6 package, notebooks, upload | ~0.5 h | – | – |
| 7 train | ~1 h | ~1 h | – |
| 8 eval | ~2.5 h | ~2.5 h | – |
| 9–10 score, record | ~1.5 h | – | – |
| **total** | **~8.5 h** | **~3.5 h** | **< $1** |

## 5. Optional, only if time remains or the result is unclear

- **Anchored version.**
  - Base-check each task on the local student server: `.venv-bnb/bin/python src/llm/mac_server.py 8202 none 10240 1`, one request at a time, watching RAM.
  - Roles as in `twins.py`: base fails the first try → targeted; base passes twice → its own trace becomes the anchor.
  - Add a `base` subcommand to `mtapps.py` modelled on `memrenamed.run("base", ...)`. Measured cost is about 3.5 min per task, so 7–9 h overnight.
- **More test items.** Add the 100 unassigned multi_turn_base items (not train_source, eval or dev; never opened) as a `mt_apps_v2` suite.
  - Run base, placebo, E6 and M4 on them: about 3 GPU h each, about 12 h in all, after the 12-05 reset.
  - That gives about 70 trained-app and 70 held-out-app items in total.
- **Crossover.** Train a second adapter on the other 4 apps (wrap GorillaFileSystem, MathAPI, TwitterAPI and VehicleControlAPI the same way). Each group is then trained for one adapter and held-out for the other, which removes group difficulty as a confound.

## Run log (2026-12-02)

- **Step 1.** Suite frozen: 82 = trained 33 / held-out 29 / mixed 20. E9 row and decision rule added to `docs/experiments.md` before any result.
- **Step 2, writer fixes** (smoke tests at 0/6 and 2/11 valid). None of these relax a check:
  - ChatLink's `generated_ids` is a Python `set` and BFCL breaks on a list, so it is hidden from the writer and stripped (`HIDDEN`).
  - TravelAPI prices only a fixed route table, so the writer now sees the real routes (`routes()`).
  - Tokens and some ids are random draws. Gold calls may now write `<<key>>`. `gold_ok` runs the gold one call at a time and fills each placeholder from the latest returned value (or from the start state), and the concrete gold is stored (`gold`; the writer's version is `gold_raw`). BFCL's checker replays the same seeded calls, so the values match.
  - The tool listing now shows parameter types, nested dict keys, short parameter notes and returned keys (the teacher always saw the full docs).
  - Valid rate after the fixes: about 67%.
- **Step 3.** Teacher pass rate within 3 tries is about 58%. Failures are real ambiguity (e.g. "check the price before booking" → the teacher shows the price and waits), and they stay rejected.
- **Step 4, length and balance.**
  - 29 solved rows exceed the fixed 10,240-token limit. All of them pair TripDesk with another app, because the two tool listings together are long.
  - TripDesk (TravelAPI, which is in 18 of the 33 trained-app test items) was down to 11 rows, so 43 extra TripDesk-only tasks were written (`write --classes TripDeskAPI`).
  - `package --max-rows 105` (E6's multi-turn block size) then drops the rows whose least-covered app is best covered.
  - Result: 105 rows, apps 32–36 each, combos TripDesk 32, Brokerage 20, ChatLink+Helpdesk 15, ChatLink 12, Helpdesk 11, Helpdesk+Brokerage 10, ChatLink+Brokerage 5. No TripDesk pair survives the length limit.
  - Totals: 258 valid tasks, 149 solved, about $1.1 (teacher $0.82, writer about $0.25).
- **Step 5.** `build.py` adds a `data=` prefix to `twin_train`, so the adapter variation is `mtapps105-deepseekmed-think-qlora-r16-ep2`.
- **Step 6.** The `.env` token grep in §3 was wrong (keys have a space before `=`); it is fixed above.
- **Step 7.** Pushed with the pinned image: `zavcodes/cs682-train-mtapps105-deepseek-med-think`. Done: 105 rows, 0 dropped, 73.5 min, peak VRAM 13.2 GB, train loss 1.44.
- **Step 8.** Eval pushed with the pinned image: `zavcodes/cs682-eval-mtapps-m4-mt-apps-v1` (training kernel attached as the adapter).
  - It hit the 3.5 h budget at 46/82 items. The single category runs on one GPU, and M4 hits the 2,048-token thinking cap with an empty reply on 17% of calls (E6 1%, placebo 2%), at 80–100 s each.
  - Held-out finished (29/29); 27 trained and 9 mixed items were not reached.
  - Resume: `data/eval/mt_apps_v1_rest.json` (the 36 missing items) → `cs682_eval_mt_apps_v1_rest_think.ipynb` (budget 8 h) → `zavcodes/cs682-eval-mtapps-m4-mt-apps-v1-rest`. Greedy decoding, same adapter and image, so the two runs merge: `--model m4=<first>/per_case.jsonl,<rest>/per_case.jsonl` (later files override).
- **Step 9.** Resume run complete (36/36, 2.3 h). Merged: all 82 generated. Trained f 1/15 vs placebo 1/15 (gap 0.0), held-out 0/27 vs 1/27, trained breaks 10/18 vs 5/18 (b gap +27.8 [7.1, 47.4]). Decision rule → **learnability**. Thinking cap with empty reply on 113/784 calls (14%).

## 6. Guardrails

- Parents (`twin_of`) only from train_source (`PARENTS` in `mtapps.py`). Never write a task from an eval, dev or unassigned item, or from the miss_func, miss_param or long_context sets.
- Never print or quote eval_set_v1 / dev_v1 ids in docs, src or the poster; report totals.
- Leak check every task against all of BFCL V4; do not relax the gold or verification checks.
- Never edit teacher thoughts. Kimi is not used.
- Keep Kaggle datasets and notebooks public. Do not use token 1 (langzhelu).
- Commit only when the user asks; never commit `.env`.
