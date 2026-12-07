# 2026-11-18: BFCL case atlas and training-data plan

**Artifact:** https://claude.ai/artifact/HdLAySq1CGgCo5XHEEtvcr (private; share it from the page's Share menu)
**Local copy:** `docs/pages/2026-11-18_bfcl_case_atlas.html`
**Rebuild:** `python src/report/case_atlas_page.py .` (run from the repo root; it rereads the labelling run and rewrites the page)
**Sanity check one case:** `python src/report/show_case.py <case_id>` (add `--full` for untruncated strings). It prints the test item, ground truth, model result with `inference_log`, and checker verdict, each with its file path and line number. For memory cases it also prints the earlier sessions and the memory snapshot. Every case card on the page lists the same paths.

## What we did today

1. **Base-model acceptance finished** (`docs/pages/base_model_acceptance.html`). Unsloth Gemma 4 E2B Q4 GGUF, prompt mode, greedy, thinking off: **1,362 / 2,123 = 64.2%**, with 0 inference errors. The test set is frozen as `data/eval_sets/eval_ids_v4_1003_w70.json`: 1,003 items, 702 base-wrong and 301 base-right. multi_turn_base and memory_kv are kept whole.
2. **Case atlas built.** For each of the 13 categories it shows one real right case and one real wrong case. Each case has the user input, the tools given, the agent response, the ground truth and a step-by-step checker verdict. The wrong case uses the most common failure type in that category.
   - Builder: `src/report/case_atlas_page.py` + `src/report/case_atlas_template.html`
   - Extracted cases: `results/testset_labels_e2b_q4/case_atlas_cases.json`
3. **Training-data design** (sections 3–5 of the artifact). It covers training twins, verifiers, the fill-to-1,000 loop, and where the code should go.

## Findings from the real cases

| Finding | Evidence | What it means for training |
|---|---|---|
| Parallel failures are mostly **format** | parallel: 65 of 81 wrong are `ast_decoder:decoder_failed`; parallel_multiple: 82 of 97; live_parallel_multiple: 11 of 11. The model writes `[f(..)]\n[f(..)]` (one list per line) | Every training row must put all calls in **one list**. This is the cheapest fix available. |
| Irrelevance failures = forcing the nearest tool | 103 of 240 (non-live) and 97 of 200 (live) wrong, all `irrelevance_error:decoder_success` | Use near-miss tools: same domain, wrong capability. |
| BFCL's irrelevance check is loose | `irrelevance_4` counts as right although the model wrote a call; it passed only because `c=-c` failed to decode | Our verifier is **stricter**: no parsable call **and** a short reason. |
| Memory: the model never searches | memory_kv 13 / 155 right. In the final question session the model made **no tool call in any of the 155 items**. The 13 right answers came from core memory, which is pasted into the prompt, or from guessing. Example `memory_kv_115-student-35`: in an earlier session the model **did** save "Archie" to archival memory (`user_profile`), but it never searched, so it answered "I do not know" | Training must show `archival_memory_key_search` before the answer, and the store sessions must teach saving facts. The verifier requires a lookup whenever the fact is not in core memory. |
| Multi-turn failure mix | 11 / 100 right. Empty turn 30, state mismatch 29, 20-step limit 18 | Executed verification against new stateful envs. About 15% of tasks should include an env error that the model recovers from. |
| Single-call failures are value slips | simple_python 23 wrong: value_error:string 8, type_error 8 (e.g. `cell_type="human cell"` vs gold `"human"`) | Gold must list every acceptable surface form. |

### How a memory_kv item runs (three stages)

1. **Earlier sessions.** Each scenario's past conversations are replayed with the memory tools available, and the model should save facts. The user side is in `data/bfcl_v4/memory_prereq_conversation/memory_<scenario>.json`. The model side is in `.../agentic/memory/kv/BFCL_v4_memory_kv_prereq_result.json`, and the memory after each session is in `memory_snapshot/prereq_checkpoints/`.
2. **Snapshot.** `memory_snapshot/<scenario>_final.json`. Core memory is pasted into the final prompt. Archival memory is reachable only through `archival_memory_key_search` / `retrieve`.
3. **Final session.** A new context with the question. Its trajectory is in `BFCL_v4_memory_kv_result.json`, and the checker looks for an accepted string in the answer.

In the earlier sessions, many store calls were lost to a format error: several `[...]` lists on separate lines, the same error as in parallel.

## Training-data plan (summary)

**Training twins.** Each BFCL category gets a twin task with the same shape and difficulty but a new function name, a new parameter set, a new domain and a newly written query. Raw material is *structure cards* taken from the live seed pool (`data/kaggle_test_candidates/out/train_seed_pool.json`). A card keeps only the shape: number of functions, parameter types, enums and nesting. No BFCL text or schema reaches a training row.

- Each task is stored as `{spec, gold, verifier}`.
- The verifier reuses BFCL's **checker logic** (AST, relevance, multi-turn state, memory answer) on our own gold. The checker code is shared; BFCL data is not.
- Multi-turn uses new env classes (Calendar, Notes, ShoppingCart, SmartHome, Bank, Email). None of BFCL's 8 API classes is used.
- Memory keeps the `core_/archival_memory_*` interface, because it is part of the harness, but uses 8 new personas.
- **Leak check** runs before any rollout. A task is dropped if its function name matches a BFCL name, its parameter-name set equals that of a BFCL function, or its query shares an 8-gram with any BFCL query. For memory, fact strings are also matched against the BFCL prereq conversations and answers.

**Fill-to-1,000 loop.** The unit is a task, and a ledger tracks each task as open, solved or retired.

1. Round 1 runs all tasks.
2. Each later round reruns only the **open** tasks, on the next rung of the ladder:
   1. DeepSeek V4.1 Flash, low effort
   2. DeepSeek V4.1 Flash, default effort
   3. A stronger model
   4. A stronger model with the verifier error shown as feedback and one retry. Only the clean final trajectory is kept.
3. A task that is still open after every rung is retired and replaced from the same family.
4. The plan writes about 1,490 tasks to keep 1,000, using the family quotas from the 2026-11-15 plan. The artifact has a simulator for planning rounds and cost.

**Thinking and non-thinking.** Each verified rollout is run with reasoning on (low or default effort) and gives **two** rows:
- **call-only:** the reasoning is removed.
- **thought + call:** the reasoning goes in Gemma's thinking channel, capped at about 60–150 tokens.

The calls are identical in both rows, so thinking is the only variable in the experiment.

**Proposed code layout** (not written yet):

```
src/traingen/  cards.py  write_tasks.py  leakcheck.py  envs/  memory_env.py
               rollout.py  verify.py  ledger.py  render.py  __main__.py
data/train/    cards/  tasks/<family>.jsonl  attempts.jsonl  accepted.jsonl
               sft_call.jsonl  sft_think.jsonl
```

CLI sketch: `tasks` → `leakcheck` → `rollout --only-open --model ... --effort ...` (repeat per rung) → `status` → `retire --refill` → `render --variant call|think`.

## Next steps

1. Implement `verify.py` first: wrap the bfcl-eval checkers so they run on our gold, and add the two stricter rules.
2. Write `ledger.py` and `rollout.py` with resumable, append-only `attempts.jsonl`, and connect them to `configs/models.json` (`openrouter-deepseek-v4.1-flash-*`).
3. Build one family end to end (parallel is the best first target because its failures are mostly format), then run a 50-task pilot to measure the rung-1 pass rate.
4. Build the multi-turn envs and memory personas. They need the most authoring work.

## Update: training data by execution type (artifact section 3, tabs)

| Tab | Categories | Executed / state | Graded on | Rows | Kaggle bucket |
|---|---|---|---|---|---|
| A call is the answer | simple, multiple, parallel, parallel_multiple, live_* calls | no / no | call text vs gold | 480 | 2048 |
| B no call / must call | irrelevance, live_irrelevance, live_relevance | no / no | decodes as a call or not | 120 | 2048 |
| C executed, changes state | multi_turn_base | yes / env state | state per turn + results | 250 | 8192 (slice by turn) |
| D memory | memory_kv | yes / store persists across sessions | final answer string only | 150 | 6144 |

**Memory store rules** (from `bfcl_eval/.../memory_kv.py`):
- Core memory: at most 7 keys of 300 chars each, pasted into every prompt.
- Archival memory: at most 50 keys of 2,000 chars each, hidden from the prompt.
- **`key_search` runs BM25 on key names only, not values.** E2B stored "Archie" under `user_profile`, which no search can reach.

**What E2B does wrong on memory:**
- 0 of 155 final sessions made any tool call.
- 47 memory calls were lost to the multi-list format.
- 89 "Key name must be unique" errors were never fixed.
- In finance it called `archival_memory_clear` once archival memory was full.

**Memory plan.** Split the task into episodes that can each be checked on their own, instead of whole multi-session episodes (about 100 turns per graded bit):
- **W write (60 rows):** includes about 20 no-save turns. Checks: fact stored, findable by `key_search(question)` in the top 5, one list, no errors left, no clear.
- **R read (70 rows):** 45 archival, 10 core, 15 never stated. Checks: search and retrieve happen before the answer; the answer matches an alias, or is "I do not know" for never-stated facts.
- **U upkeep (20 rows):** duplicate key, core or archival full, a fact that changed.
- **End-to-end:** a dev check only, not training rows.

Data comes from 8 new personas, each with a fact table and a fixed user script. The env uses bfcl_eval's `MemoryAPI_kv`. W rows keep only the last 2 turns of the session so they fit in about 6K tokens.

All VRAM limits are untested. Run a 20-step T4 pilot on the longest row of each bucket first.
