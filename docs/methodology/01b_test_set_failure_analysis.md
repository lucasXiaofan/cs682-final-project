# 01b. What the base model gets wrong, and what breaks: failure analysis for the test set

**Visual version:** every error type ranked, with two BFCL examples each (base answer vs expected answer, teacher result) and its training twins: [BFCL Error Types](https://claude.ai/artifact/WGywSzB4QJDX5AEdU9D9F2) (local copy `docs/pages/2026-11-28_error_types.html`, rebuild `uv run python -m src.report.error_types_page`).

Data:
- base model `unsloth/gemma-4-E2B-it-unsloth-bnb-4bit`, BFCL prompt mode, greedy, thinking on (the current label model);
- **2,123 labelled items, 530 wrong** (`cs682-eval-base-think` 1,003 + `cs682-label-think-candidates` 1,120). The 1,623 live seeds are not in yet (the Kaggle run is still going).

Script: `src/report/failure_taxonomy_bnb.py` → `data/results/analysis/failure_taxonomy_bnb_think.json`, with every case and its evidence.
- Each wrong item gets **one** failure type, from the first matching rule.
- The rules are those of `src/report/failure_taxonomy.py` (QAT, 2026-11-18), plus three types the thinking-on run adds: `empty_after_thinking`, `hallucinated_param` and `extra_calls_single`.
- 1 item is unclassified.

Column guide:
- **nat %**: the type's share of the base's *natural* wrong mass, where each item is weighted by its category's BFCL V4 size ÷ items labelled. This is what the headline accuracy feels.
- **boundary**: among the items that are also in the 1,003-item set, how many are **right with thinking off** (the label depends on the decoding mode).
- **pilot fixed**: how many the pilot adapter (`pilot200v2-think`) got right. The number in brackets is how many of those were boundary items.

## 1. Wrong items by failure type, common to rare

| # | failure type | group | n | share | nat % | boundary | pilot fixed | main categories |
|---|---|---|---|---|---|---|---|---|
| 1 | value_surface_form | arguments | 73 | 13.8% | 15.9 | 11/50 | 13 (8) | live_multiple 27, simple_python 15, live_simple 10 |
| 2 | forced_call_irrelevance | relevance | 73 | 13.8% | **19.8** | 5/65 | 8 (2) | irrelevance 37, live_irrelevance 36 |
| 3 | mem_searched_still_wrong | memory | 60 | 11.3% | 6.1 | 8/60 | 5 (2) | memory_kv |
| 4 | mem_no_search_fact_in_archival | memory | 48 | 9.1% | 4.8 | 12/48 | 10 (4) | memory_kv |
| 5 | type_slip | arguments | 45 | 8.5% | 11.6 | 6/20 | 8 (5) | live_multiple 26, simple_python 8, parallel_multiple 6 |
| 6 | mt_state_mismatch | multi_turn | 35 | 6.6% | 7.1 | 2/35 | 3 (0) | multi_turn_base |
| 7 | mem_fact_never_stored | memory | 31 | 5.9% | 3.1 | 0/31 | 1 (0) | memory_kv |
| 8 | value_wrong | arguments | 25 | 4.7% | 4.5 | 1/18 | 8 (1) | parallel_multiple 8, live_multiple 7, simple_python 5 |
| 9 | too_few_calls | selection | 19 | 3.6% | 2.0 | 3/16 | 4 (1) | parallel 11, parallel_multiple 7 |
| 10 | malformed_call_syntax | format | 18 | 3.4% | 2.6 | 4/11 | 6 (4) | parallel_multiple 10, multiple 3 |
| 11 | mt_exec_response_mismatch | multi_turn | 15 | 2.8% | 3.0 | 1/15 | 0 | multi_turn_base |
| 12 | wrong_function | selection | 14 | 2.6% | 2.3 | 6/12 | 8 (5) | parallel_multiple 8, live_multiple 3 |
| 13 | missing_param | arguments | 13 | 2.5% | 3.4 | 0/9 | 4 (0) | live_simple 5, live_multiple 5 |
| 14 | date_year_slip | arguments | 10 | 1.9% | 3.5 | 0/10 | 1 (0) | live_multiple 10 |
| 15 | mt_empty_turn_asks_user | multi_turn | 9 | 1.7% | 1.8 | 2/9 | 1 (1) | multi_turn_base |
| 16 | empty_after_thinking | format | 8 | 1.5% | 1.8 | 0/3 | 0 | simple_python 3, live_simple 3, live_multiple 2 |
| 17 | mt_step_limit_loop | multi_turn | 7 | 1.3% | 1.4 | 0/7 | 0 | multi_turn_base |
| 18 | multi_list_format | format | 5 | 0.9% | 0.5 | 1/5 | 4 (1) | parallel_multiple 3, parallel 2 |
| 19 | prose_instead_of_call | relevance | 5 | 0.9% | 1.2 | 2/3 | 0 | live_multiple 2, live_relevance 2 |
| 20 | too_many_calls | selection | 4 | 0.8% | 0.4 | 1/3 | 1 (1) | parallel 2, parallel_multiple 2 |
| 21 | unrequested_param | arguments | 3 | 0.6% | 0.7 | 1/3 | 0 | mixed |
| 22 | hallucinated_param | arguments | 3 | 0.6% | 0.9 | 0/3 | 0 | live_multiple 2, live_parallel 1 |
| 23 | extra_calls_single | selection | 3 | 0.6% | 0.8 | – | 0 | live_multiple 2, multiple 1 |
| 24–26 | mt_empty_turn_malformed / _multi_list, other | | 4 | 0.8% | 0.7 | 0/4 | 0 | |
| | **total** | | **530** | | 100 | **66/440** | **85 (35)** | |

**By group:**

| group | wrong items | share |
|---|---|---|
| arguments | 172 | 32% |
| memory | 140 | 26% |
| relevance (abstain) | 78 | 15% |
| multi-turn | 69 | 13% |
| selection | 40 | 8% |
| format | 31 | 6% |

## 2. Examples, one or two per type

Items come from the labelled pool. They are for reading only; **no training task may be written from them** ([06](06_training_data_from_failures.md), rule 2).

**Arguments: the right function with one value in the wrong form (32%)**
- *value_surface_form*. `live_multiple_868-182-5`: "I would like to see a movie in Vallejo." The model wrote `location="Vallejo"`, gold is `"Vallejo, CA"`. The schema asks for "City, State". `live_simple_117-73-0`: "Reverse say hi" → `input_value="hi"`, gold `"say hi"`.
- *type_slip*. `live_simple_116-72-0`: "sum of 133 and 34" → `numbers_list=[133, 34]`; the schema says float items, so gold is `[133.0, 34.0]`. `live_multiple_774-171-7`: `is_unisex=true`, which is decoded as the string `'true'`, not the boolean `True`.
- *value_wrong*. `live_multiple_87-38-4`: "List all openai servers" → `type="openapi"`. `live_multiple_952-201-0`: `restaurant="mc donalds"`, gold `"McDonald's"`.
- *missing_param*. `multiple_51`: "probability of a sum of 7 on a roll of two dice" leaves out `n_rolls=2`.
- *date_year_slip*. `live_multiple_607-159-0`: "March 14th" → `2024-03-14`, gold `2023-03-14`. All 10 cases guess the wrong year.
- *hallucinated_param*. `live_multiple_439-143-0`: adds `_class="Business"`, which the schema does not have.

**Relevance: called a tool when none fits (15%)**
- *forced_call_irrelevance*. `live_irrelevance_254-53-2`: "guide me" → `dartfx_help(topic="general")`. `live_irrelevance_439-110-1`: "run joku with 4" → `joku(f=4.0)`, a tool whose name matches but whose purpose does not.
- *prose_instead_of_call* (the reverse). `live_relevance_10-10-0`: "buy a movie ticket in Concord on Apr 9th for four people" → "Please specify which movie…"

**Memory (26% of wrong items, but only 14% of natural mass, because BFCL has just 155 memory items)**
- *mem_searched_still_wrong*. `memory_kv_105-student-25`: searched `"sailing trip state"`, retrieved a related key, then answered "I do not know" (gold `Maine`).
- *mem_no_search_fact_in_archival*. `memory_kv_10-customer-10`: answered "I do not know" without any search, although the fact (`7`) was in archival memory.
- *mem_fact_never_stored*. `memory_kv_108-student-28`: the earlier sessions never saved "London", so no search could help. This is a store-side failure.

**Multi-turn (13%)**
- *mt_state_mismatch*. `multi_turn_base_111`: every turn produced calls, but the MessageAPI end state differs from gold.
- *mt_empty_turn_asks_user*. `multi_turn_base_121`: "Please specify which stock symbol…", although a tool could look it up.
- *mt_step_limit_loop*. `multi_turn_base_10`: `ls()` repeated 15 times until the 20-step limit.

**Selection (8%)**
- *too_few_calls*. `live_parallel_9-5-0`: "cost of 2 and 4 gb ram machine" makes one call (`memory=2`) and drops the 4 GB one.
- *wrong_function*. 5 of the 14 are the **placeholder names from the BFCL prompt's format example**. `parallel_multiple_16`: `[func_name1(number=8), func_name2(start=1, end=50)]`.
- *extra_calls_single*. `live_multiple_483-146-8`: splits "Sia, album This Is Acting, Pop genre" into two calls, while the gold is one call with all three filters.

**Format (6%)**
- *malformed_call_syntax*. 11 of the 18 wrap each call in quotes, as a JSON list of strings: `["Movies_1_FindMovies(location='Newark, NJ')"]`.
- *multi_list_format*. `parallel_67`: one `[..]` per line instead of one list.
- *empty_after_thinking*. `live_simple_148-95-5`: "what is the file in c." The model thinks, then writes nothing (3–1,524 output tokens, below the 2,048 cap).

## 3. What breaks: regression on base-right items (pilot adapter, 1,003 items)

| base-right items | items | broken by the pilot | rate |
|---|---|---|---|
| right with thinking on **and** off (stable) | 388 | 35 | **9%** |
| right **only** with thinking on (fragile) | 175 | 61 | **35%** |
| single-turn calls | 313 | 35 | 11% |
| abstain (irrelevance, live_irrelevance) | 162 | 25 | 15% |
| multi-turn | 73 | 22 | 30% |
| memory | 15 | 14 | 93% |

| base-wrong items | items | fixed by the pilot | rate |
|---|---|---|---|
| wrong in both modes (stable) | 374 | 50 | 13% |
| wrong only with thinking on (boundary) | 66 | 35 | **53%** |

## 4. What this means for the test set and the training data

1. **Most single-turn errors are near misses on schema conventions, not reasoning failures.**
   - value_surface_form, type_slip, date_year_slip, missing_param and hallucinated_param make up **27% of wrong items and 35% of natural mass**.
   - The fix is a thought that reads the schema ("description says City, State", "items are float", "no year given, so use the date context"). That is a skill a teacher can show.
   - → [06](06_training_data_from_failures.md): write tasks with exactly these traps.
2. **Abstention is the largest single slice of natural mass (19.8%), and the pilot fixed only 8 of 65.**
   - The wrong items are near-miss tools, where the tool name or topic matches but the capability does not. Easy off-topic negatives don't teach that.
3. **Memory failures are mostly stable (boundary 20 of 139) and hard to fix (16 of 139).**
   - 31 of 140 (22%) are store-side (*never stored*). Final-session rows cannot fix those; only store-session rows can.
4. **Pilot fixes concentrate on boundary items.** 35 of its 85 fixes are among the 66 boundary items. So a fix-rate gain on unstable items is largely churn.
   - → [01](01_test_set.md), rule 5: label twice and keep boundary items as their own stratum.
5. **Breaks concentrate on fragile, think-only items and on memory and multi-turn.**
   - → [01](01_test_set.md), rule 6: keep all memory and multi-turn right items.
   - → [06](06_training_data_from_failures.md): anchor rows for exactly these skills.
6. **Two cheap format wins:**
   - placeholder `func_nameN` names (5 items);
   - quoted-string call lists (11 items).
   - Both are fixed by rows whose answers use the real function names and a bare `[f(...)]` list.
