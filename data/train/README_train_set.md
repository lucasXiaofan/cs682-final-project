# train_set_v0: training tasks with what the base model and the teachers did on each (draft)

| file | what |
|---|---|
| `train_set_v0.csv` | one row per training task, keyed by `train_id` |
| `train_set_v0.json` | the same rows in full under `items[train_id]`: the task (functions, query, gold), every base and teacher attempt, and the accepted target trajectory |
| `twins_v0/` | twin tasks (`tasks.json`, `validation.json`), all attempts (`attempts.jsonl`), accepted teacher trajectories (`accepted.jsonl`) |
| `train_200_v4/` | the v4 student-first set; `teacher_check.jsonl` = one DeepSeek run on the tasks the base solved |

Build:
```
uv run python -m src.traingen.twins export
uv run python -m src.traingen.twins run
uv run python -m src.traingen.twins table
```
The task source is `src/traingen/twins_v0/*.py`, written by Claude Code.

**Draft status.** Rows are final once written; more twins are added by new modules in `src/traingen/twins_v0/`.

## CSV columns

| column | meaning |
|---|---|
| `source` | `twins_v0` (written per base-wrong eval item) or `train_200_v4` (written per category) |
| `twin_of` | the eval item(s) whose failure mechanism the task carries; ids match `data/eval/eval_set_v0.csv` |
| `target_failure_type` | that item's failure type |
| `trap` | the mechanism in one line |
| `base_samples`, `base_passes` | bnb base, thinking on, T 0.7, same checker. Twins: always 4 samples. v4: up to 3, stopped at the first pass |
| `teacher_deepseek`, `deepseek_attempts` | `right` / `wrong` / `not_run`, and the number of DeepSeek attempts (T 0.6, 0.9, 1.0; stop at the first pass) |
| `teacher_kimi`, `kimi_attempts` | the same for Kimi K3.1 Pro, run only after 3 DeepSeek failures |
| `target_source` | who wrote the accepted target: `deepseek`, `kimi` or `base` |
| `role` | see below |
| `max_tfidf` | similarity to the nearest BFCL question (the leak check drops tasks at ≥ 0.6) |

**Roles.**

For twins:
- `targeted`: the base passes ≤ 2 of 4 and a teacher passes. The target is the teacher's verified trajectory, so these rows are distillation.
- `too_easy`: the base passes 3 of 4. Not used as targeted.
- `anchor_candidate`: the base passes 4 of 4. Can serve as a regression anchor.
- `unsolved`: no teacher passes. Check the task by hand.

For v4 rows:
- `self_distill`: the target is the base's own output.
- `teacher_target`: the base failed 3 times, so the target is the teacher's.

## Finding from twins_v0 (2026-11-28): why most twins came out easy

The base was sampled 4 times (T 0.7) on the 43 parent eval items, too (`results/analysis/base_samples_twin_parents.jsonl`, `src/scripts/sample_base_on_items.py`).

| parent (sampled) | twin ≤ 2/4 | twin ≥ 3/4 |
|---|---:|---:|
| ≤ 2/4 (stably wrong) | 5 | 21 |
| ≥ 3/4 (greedy-wrong, but usually right when sampled) | 2 | 15 |

Two separate causes:
1. **Unstable labels.** 17 of 43 parents (40%) are wrong only under greedy decoding. A twin of such an item cannot be hard. Twin only parents that pass ≤ 1/4 when sampled.
2. **Twins cleaner than the parent.** 21 twins of stably-wrong parents were easy. The parents carry 4–5 tools with 3–6K characters of schema; the twins carried 2–3 short tools. The parents also have noisy or ambiguous wording: "1,5 and 10 years", typos, descriptions offering both 'City, State' and 'City, Country'. A twin must keep the parent's tool count, schema length, description style and wording noise, with only the domain and names changed.

The base 4-sample filter on the twin itself stays: it caught all 36 easy twins.
