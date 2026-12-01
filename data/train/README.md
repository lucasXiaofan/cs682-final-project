# data/train/

| file / folder | what |
|---|---|
| `twins.csv` | **the twin table**: one row per twin, the high-level metadata (below). Grows with every batch (39 now; 200, then 500–1000) |
| `twins.json` | the same twins in full: `meta` (models, rules, counts) and `items[train_id]` = `row` (the CSV row), `task` (functions, query/turns/persona, gold), `base` (the 1-2 samples the rule reads: valid, why, reply, thought length), `base_extra` (a 4th sample on twins run before 2026-11-29), `teacher_attempts`, `target` (the accepted conversation: the teacher's for targeted rows, the base's own for anchors) |
| `twins_v1/` | raw run files of the twins written from `src/traingen/twins_v1/*.py`: `tasks.json`, `validation.json`, `attempts.jsonl` (every base and teacher attempt), `accepted.jsonl` (teacher passes), `base_accepted.jsonl` (base passes, full trace), `costs.jsonl` |
| `sft_twins103_deepseek_med/`, `sft_twins103_gemma31b/` | the two-teacher comparison sets (`uv run python -m src.traingen.package_twins`): the same 60 targeted twins solved by both teachers (each set holds its own teacher's trajectory) + the same 43 anchors (the base's own traces). `sft_think.jsonl` / `sft_call.jsonl` with `capability, role, teacher, thought_source, thought_per_turn, n_tokens`. One twin (tw1_mem23, Gemma 15k tokens) is left out of both because it exceeds the 10,240-token training length. Kaggle: `langzhelu/cs682-train-twins103-{deepseek-med,gemma31b}` (private); notebooks `cs682_train_twins_<teacher>_think.ipynb` |
| `sft_twins103_manifest.json` | which twins went into both sets, the rows left out for length, per-set mix |
| `placebo_200/` | the placebo adapter's 200 general-chat rows (control, not tool use; [01_test_set.md](../../docs/methodology/01_test_set.md#the-placebo-adapter-noise-floor)) |

Older sets (twins_v0, train_200_v4, tasks_v4, pilot_200_v2, train_set_v0) are in `data/archive/train/`.

Rebuild:
```
uv run python -m src.traingen.twins export            # validate + leak-check the twin modules -> twins_v1/tasks.json
uv run python -m src.traingen.twins run --workers 2   # base x3 on the Mac server (resumable; TWINS_TEACHER=none)
uv run python -m src.traingen.twins teach --teacher deepseek_med   # and --teacher gemma31b: up to 3 tries per targeted twin
uv run python -m src.traingen.twins table             # -> twins.csv, twins.json
```
Method: [docs/methodology/02_training_data.md](../../docs/methodology/02_training_data.md).

## How a twin is measured

- **Parent.** A BFCL item the base got wrong in the greedy thinking-on run (Kaggle `cs682-eval-base-think`), assigned `train_source` in `data/eval/assignment_v1.json`, so never an eval or dev item.
- **Twin.** Written by Claude Code. It keeps the parent's failure mechanism and difficulty, with a new domain, names and values. It passes the leak check against BFCL.
- **Base check.** At most 2 samples of `unsloth/gemma-4-E2B-it-unsloth-bnb-4bit` (the same files as the Kaggle model), thinking on, T 0.7, scored with the same checker. Sample 1 fails → targeted (stop); pass then fail → targeted; pass, pass → anchor. Twins checked before 2026-11-30 had 3-4 samples; the rule reads the first 1-2 and keeps the rest in `base_extra`.
- **Teachers.** Two teachers are compared on the same targeted twins: DeepSeek V4.1 Flash with medium reasoning effort, and Gemma 4 31B. Each gets up to 3 tries. Kimi is held back until the two are compared on dev ([teacher search](../../docs/report/teacher_search.md)).

## twins.csv columns

One short row per twin. Everything else (each base sample, every teacher attempt with its full conversation, the parent's
labels, the BFCL category, the leak-check score) is in `twins.json` → `items[train_id]`.

| column | meaning | example |
|---|---|---|
| `train_id` | twin id | `tw1_mem13` |
| `capability` | the eval capability it trains (from the parent's id) | `memory`, `multi_turn`, `single_turn`, `relevance` |
| `parent` | parent BFCL id · its failure type (the parent was base-wrong under greedy thinking-on) | `memory_kv_10-customer-10 · mem_no_search_fact_in_archival` |
| `trap` | the mechanism the twin carries, one line | |
| `base` | the base samples the rule reads (✓ pass, ✗ fail) and the count | `✗ 0/1`, `✓✗ 1/2`, `✓✓ 2/2` |
| `role` | `targeted` (sample 1 fails, or 1 of 2: a training row from a teacher that passes) · `anchor` (2/2: a row from the base's own trace) · `running` | |
| `deepseek_med` | DeepSeek V4.1 Flash, `reasoning.effort = medium`, up to 3 tries (T 0.6, 0.9, 1.0): `pass@k · N` = passed on try k with N thought characters per model turn; `fail x3`; empty = not run (not targeted) | `pass@1 · 210` |
| `gemma31b` | Gemma 4 31B, reasoning on, same schedule | `pass@2 · 470` |
| `other_teachers` | teacher calls made before the two-teacher comparison: `deepseek_v0` (batch 1, reasoning on), `kimi` (one call) | `deepseek_v0 pass@1 · 73` |
| `anchor_thought` | anchors only: thought characters per model turn of the base's own passing trace | `746` |
| `query` | the first user message, shortened | |

Teacher rows: `twins_v1/teach_<teacher>.jsonl` (`uv run python -m src.traingen.twins teach --teacher deepseek_med|gemma31b`).
Adding a teacher = one entry in `TEACHERS` in `src/traingen/twins.py`; the table gets a column for it.
