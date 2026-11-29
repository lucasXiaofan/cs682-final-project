# 06. Training recipe after pilot-200

The pilot used 197 DeepSeek and 3 Kimi targets. On the same thinking-on base and 1,003 evaluation IDs it fixed 85 cases and broke 96. In the later student-first v4 generation snapshot, 173/199 accepted trajectories (86.9%) came from the student and 26 from DeepSeek. These are data-composition counts, with v4 efficacy still unmeasured. [Paired pilot results and test protocol](01_test_set.md)

## First comparison at 200 rows

| Rows | Inclusion and target |
|---|---|
| 140 targeted | Write new tasks from failure types observed in development. Run the bnb thinking-on student four times per candidate at T=0.7 with recorded seeds. Keep candidates the student solves at most twice and a teacher solves under the same checker. Use DeepSeek first and Kimi as fallback, with up to three attempts per teacher. |
| 60 anchors | Use verified thinking-on student traces from the v4 pool on synthetic tasks whose base behavior is reliably correct (require four passes on the same qualification test). Rehearse skills associated with dev regressions. Top up with separately authored, checked tasks if needed. |

Allocate the 140 targeted rows by the error mass each type contributes to the equally weighted development capabilities. For type t, its mass is the sum over capabilities of `0.25 × dev errors of type t / all scored dev items in that capability`. Normalize these masses and use largest-remainder rounding. Allocate the 60 anchors analogously using pilot negative flips on the development manifest (from cases the actual base gets right). Keep siblings in the same split. If a quota cannot be filled after verification, record the shortfall and redistribute among available types by the same weights. Record requested and realized counts.

The motivating evidence is targeted teacher augmentation in LLM2LLM and synthetic rehearsal in SSR. The 140/60 allocation, four samples, and eligibility thresholds are project choices for the next pilot. [Lee et al., ACL Findings 2024](https://aclanthology.org/2024.findings-acl.388/) · [Huang et al., 2024](https://arxiv.org/abs/2403.01244)

## Acceptance and comparison

1. **Write and verify.** Use new schemas, queries and simulated environments. Pair near-miss abstentions with callable siblings and missing arguments with versions where the value is supplied. Verify syntax, tool selection and typed arguments, then execute stateful traces against the gold result and check that the outcome satisfies intent. For thinking targets, check that the rationale identifies the deciding schema, argument or prior result and supports the verified action. Keep actual verified student or teacher traces. Track rationale length against the base by capability and inspect outliers for truncation and filler. [APIGen, NeurIPS 2024](https://proceedings.neurips.cc/paper_files/paper/2024/file/61cce86d180b1184949e58939c4f983d-Paper-Datasets_and_Benchmarks_Track.pdf) · [ToolACE, ICLR 2025](https://proceedings.iclr.cc/paper_files/paper/2025/hash/663865ea167425c6c562cb0b6bcf76c7-Abstract-Conference.html) · [Contrast Sets, EMNLP Findings 2020](https://arxiv.org/abs/2004.02709)
2. **Audit the manifests.** Store task and family IDs, split/provenance, skill and failure type, target or anchor status, all student verdicts, teacher/model lineage, checker verdict, and supervised token counts. Audit exact duplicates, schemas, and near-paraphrases against development and the holdout through its custodian.
3. **Keep the first training comparison fixed.** Re-run the original pilot and train the new recipe with matched settings (200 rows, QLoRA r16, learning rate 1e-4, two epochs, sequence limit 8,192, same training seed and base checkpoint). Score both against the frozen base on the same development episodes with thinking on. Record supervised token counts since the new traces can change token exposure. This comparison tests the recipe as a bundle. A subsequent think versus call ablation can hold task IDs, accepted tool calls and evaluation thinking mode fixed.
4. **Scale on development evidence.** Require a positive four-capability mean change over the frozen base and over the replicated pilot adapter, with a lower break rate than the pilot adapter on the same dev IDs. Record fixes and breaks per capability, especially abstention and stateful tasks. On passing, repeat with a second training seed before scaling to nested 500 and 1,000 rows. Lock the selected model and then evaluate it on the primary holdout.

## Provisional trap inventory from the pilot analysis

The counts below are historical planning estimates. Recompute the quotas from the development manifest using the rule above. Use the error-type definitions to write original tasks.

| failure type (01b #) | rows | trap the task must contain | extra check |
|---|---|---|---|
| forced_call_irrelevance (2) | 24 | A **near-miss tool**: name or topic matches, capability does not (16 tasks), plus 8 contrast siblings that do call. | no call; a 1-sentence reason naming the missing capability |
| value_surface_form (1) | 21 | The schema description fixes a form ("City, State", full name, unit), and the user gives the short form. | gold = the described form only |
| type_slip (5) | 14 | float or float-array parameters with integer values in the query; boolean parameters; integer-valued strings. | the Python literal type equals the declared type |
| mem_searched_still_wrong (3) | 12 | The fact is stored under a key that doesn't match the question's words, or the retrieved text states it indirectly. | the answer contains the planted string |
| mem_no_search_fact_in_archival (4) | 10 | The question concerns a fact that is only in archival memory. | at least 1 search before the answer |
| mt_state_mismatch (6) | 10 | Multi-call turns where exact arguments decide the end state. | end state equals the gold run |
| value_wrong (8) | 6 | A canonical spelling in an enum or description (brand names, ids). | BFCL checker |
| mem_fact_never_stored (7) | 6 | **Store sessions**: facts mentioned in passing, which must all be saved. | every planted fact is in the store afterwards |
| missing_param (13) | 4 | An optional parameter with no default whose value the query implies ("two dice" → `n_rolls=2`). | the parameter is present |
| mt_exec_response_mismatch (11) | 4 | The user asks to *see* something, so a read call is needed. | the read call's result is in the trajectory |
| too_few_calls (9) | 4 | N entities and a scalar parameter, so N calls are needed. | call count = entity count |
| date_year_slip (14) | 4 | A date without a year, with the year given elsewhere (system prompt or earlier turn). | the year comes from the context |
| wrong_function (12) | 4 | 3+ similar tools, and several calls in one step. | real names only, never `func_nameN` |
| malformed_call_syntax (10) | 4 | 3+ calls in one step. | a bare `[f(...), g(...)]`, no quoted strings |
| mt_empty_turn_asks_user (15) | 3 | A missing value that a tool can fetch. | first step is a call, not prose |
| empty_after_thinking (16) | 2 | Long schemas with a short request. | non-empty call after the thought |
| mt_step_limit_loop (17) | 2 | An environment error or empty result partway through. | no identical call twice in a row |
| rare types (18–24) | 6 | One call that combines several filters (extra calls); a detail the schema has no field for (hallucinated or unrequested parameters); all values present, so call rather than ask. | BFCL checker |
| **total** | **140** | | |

