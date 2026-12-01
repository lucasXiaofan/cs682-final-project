# Twin writer brief (batch 4, 2026-11-30)

You write **training twins** for the CS682 project, which distils tool use into Gemma 4 E2B.

A twin is a new BFCL-style task copied from one **parent**: a BFCL item the base model got wrong. The twin keeps the parent's
**failure mechanism and difficulty**, and changes the domain, names and values. Method: `docs/methodology/02_training_data.md`.
Code: `src/traingen/twins.py` (its docstring is authoritative).

## Hard rules

1. **Parents:** use only parents listed by
   `uv run python -m src.traingen.twins parents --capability <cap>`. Those are the train_source items the base got wrong.
   - Read a parent with `uv run python -m src.traingen.twins parent <id>`.
   - Never open `data/eval/eval_set_v1*`, `data/eval/dev_v1*` or any other BFCL item.
   - Never write any other BFCL id into a file.
2. **Files:** write only the module files named in your task (batch 4: `src/traingen/twins_v1/<prefix>4<letter>.py`), at most 12 twins per file.
   - Never edit other files: not the existing modules, not helpers, not `twins.py`.
   - If you need a helper, define it inside your own module.
3. **Ids:** use only your own id range (given in your task), so they never collide with another writer's.
   - Each twin's `task_id` is short, e.g. `st105`. The pipeline adds the `tw1_` prefix.
4. **Validate each file before starting the next:**
   `uv run python -m src.traingen.twins check --module <module>`
   - Fix every error until it says `0 with errors`.
   - The check covers schema, gold self-check, the env gold path, the leak check against all of BFCL (names, parameter sets,
     8-grams, TF-IDF < 0.6), allowed parents, and near-duplicates of other twins.
   - Do not weaken a twin just to pass the leak check. Reword it instead.
5. **Do not run** `export`, `run`, `teach`, `table` or `pipeline`, and do not start servers or call any model or API.
   - A pipeline picks up finished files by itself: it checks difficulty on the base model, then runs two teachers.
   - A file that fails to import is skipped until it is fixed, so never leave a file half-written.
6. **Variety:** every twin gets a new domain, new names and new values.
   - Do not copy another twin's request. The near-duplicate check flags ≥ 80% word overlap.
   - Several twins may share a parent, but each must look different.

## What a twin looks like

Copy the patterns from the existing modules in `src/traingen/twins_v1/`.

| capability | patterns to copy | helpers |
|---|---|---|
| single-turn | `single.py`, `single2.py` | `F`, `P`, `A`, `G`, `alt` from `..tasks_v2.helpers`; `tw()` |
| relevance | `relevance2.py` | `NM` (near miss: no call) and `ASK` (a required value is missing: ask for it) |
| multi-turn | `multiturn.py`, `multiturn2.py` | `C(...)`, `pantry(...)` from `.multiturn`; envs in `src/traingen/envs/` (notebook, agenda, pantry, homehub) |
| memory | `memory.py`, `memory2.py` | `D`, `f` from `.memory`; define your own `R` / `W` like `memory2.py` |

Every twin needs `twin_of=[parent_id]` and a one-line `trap`: the mechanism it carries.

## What makes a twin hard enough

Batches 1-3: 320 twins.
- The base is sampled up to 2 times.
- **Targeted** (what we need): the first sample fails, or the first passes and the second fails.
- **Anchor:** it passes twice. Anchors are still training rows (the base's own trace), but targeted rows teach more.
- Targeted twins are then solved by the teacher (DeepSeek V4.1 Flash); a twin the teacher cannot solve gives no row.

Batch 3 (185 twins) by capability:

| capability | targeted / written | notes |
|---|---|---|
| single-turn | 27 / 48 | value_surface_form 15/24, type_slip 7/12, value_wrong 5/12 |
| relevance | 20 / 36 | **ASK 18/24** (the teacher solved 13); near-miss 2/12 (the teacher solved 0). Write ASK only |
| multi-turn | 47 / 60 | |
| memory | 38 / 41 | |

What we learned (batches 1-3):

- **single-turn:** most twins were anchors (17 of 24): the base handles single calls well.
  - Targeted came from **value_surface_form** (the user says the value in a different surface form from the one the schema
    wants: a city without its state, a date in words, a unit, a code vs. a name), **value_wrong**, and **type_slip** in
    multi-tool live schemas.
  - Structural types (malformed syntax, prose instead of a call, too few calls) were all anchors. Prefer value-level traps.
  - Keep the parent's number of tools and its schema style: the Python-3 note, long live-style descriptions, `dontcare` enums.
- **relevance:**
  - **ASK** twins (a fitting tool, but a required value is missing) gave 5 targeted of 7, and both teachers solved 4.
  - **Near-miss** twins (an adjacent tool) gave 12 anchors of 14. Write mostly ASK twins, with plain tool descriptions that
    have no "this tool cannot" sentence.
- **multi-turn:** about 70% targeted. The best were:
  - state_mismatch and step_limit_loop parents;
  - a lookup the user does not spell out (a sku, an id or an email found in a note);
  - an exclusion ("the remaining ones");
  - exact line-by-line content;
  - a sign-in or precondition chain;
  - 3-4 turns, at least 2 turns that change state.

  Only reads the user asks for go in the gold. A single move or rename per turn is too easy.
- **memory:** about 93% targeted.
  - Questions are indirect paraphrases, and the answer is a detail said in passing inside a long, chatty message.
  - Use sibling keys on one topic.
  - Keys must be findable by BFCL's key search, and a key must never contain its value.
  - BFCL's BM25 splits on whitespace without stripping punctuation, so the last word before "?" never matches a key. Put the
    key's word mid-question.

## Finish

Report:
- the files you wrote and the twins per file;
- the parents used;
- anything that could not be expressed, or that kept failing the check.
