"""Build the test-set walkthrough page from a labelling run.

    uv run python -m src.report.testset_page --run data/results/testset_labels_e2b_q4 \
        --ids data/eval_sets/eval_ids_v4_<N>.json --out docs/pages/2026-11-16_test_set_walkthrough.html

Reads run_config.json, labels.jsonl, labels_raw.jsonl, progress.log, examples.json (from build_test_set examples)
and the frozen id file; writes one self-contained HTML page (no external assets).
"""
import argparse, html, json, pathlib, re
from collections import Counter, defaultdict

E = html.escape
ORDER = ["simple_python", "multiple", "parallel", "parallel_multiple", "irrelevance",
         "live_simple", "live_multiple", "live_parallel", "live_parallel_multiple", "live_irrelevance", "live_relevance",
         "multi_turn_base", "memory_kv"]
TRAIN_TYPE = {"simple_python": "simple", "live_simple": "simple", "multiple": "multiple", "live_multiple": "multiple",
              "parallel": "parallel", "live_parallel": "parallel", "parallel_multiple": "parallel_multiple",
              "live_parallel_multiple": "parallel_multiple", "irrelevance": "irrelevance", "live_irrelevance": "irrelevance",
              "live_relevance": "irrelevance", "multi_turn_base": "multi-turn", "memory_kv": "memory"}
TARGET = {"simple": (80, 40, 20), "multiple": (100, 50, 25), "parallel": (150, 75, 38), "parallel_multiple": (150, 75, 38),
          "irrelevance": (120, 60, 30), "multi-turn": (250, 125, 62), "memory": (150, 75, 37)}

SKILL = {
    "simple_python": "One function offered, one call with the right arguments.",
    "multiple": "Pick the one right function out of 2 to 4.",
    "parallel": "Call the same function several times in one answer.",
    "parallel_multiple": "Several functions, several calls, in one answer.",
    "irrelevance": "Answer without a call when no function fits.",
    "live_simple": "Like simple, but with real user-contributed functions and messier queries.",
    "live_multiple": "Choose among many real functions (often 5 to 30+).",
    "live_parallel": "Parallel calls on real functions.",
    "live_parallel_multiple": "Several real functions, several calls.",
    "live_irrelevance": "No call when the real functions do not fit.",
    "live_relevance": "At least one call when a real function does fit.",
    "multi_turn_base": "3 to 4 user turns against stateful APIs; calls are executed.",
    "memory_kv": "Store facts across earlier sessions, then search memory to answer.",
}
CHECK = {
    "single": ["Decode the reply as a Python list of calls with <code>ast</code>. If it does not parse, the case fails as a format error.",
               "Count the calls; the count must equal the ground-truth count.",
               "Match each call to an unused ground-truth call, in any order: same function name, every required parameter present, every value in the accepted list (type-checked; strings case-insensitive), no unknown parameters.",
               "All calls matched: <b>pass</b>. Otherwise the first mismatch is the error type."],
    "irrelevance": ["Try to decode the reply as a call list.",
                    "If it decodes into a call, the model acted although no function applies: <b>fail</b> (<code>irrelevance_error:decoder_success</code>).",
                    "A plain-text answer or <code>[]</code>: <b>pass</b>."],
    "live_relevance": ["Try to decode the reply as a call list.",
                       "At least one well-formed call: <b>pass</b> (arguments are not checked).",
                       "Text only or unparseable: <b>fail</b> (<code>relevance_error:decoder_failed</code>)."],
    "multi_turn_base": ["The harness runs the model step by step (at most 20 steps per turn). Each decoded call is executed on live Python API objects and the result goes back as the next user message.",
                        "A turn ends when the model replies without a call.",
                        "After every turn, the ground-truth calls are executed on a fresh copy of the same APIs.",
                        "Check 1: the model's objects must end in the same state as the ground-truth objects (<code>instance_state_mismatch</code>). Check 2: every ground-truth execution result must appear among the model's results (<code>execution_response_mismatch</code>).",
                        "Every turn passes both checks: <b>pass</b>."],
    "memory_kv": ["Prerequisite sessions are replayed first. The model reads a conversation and may call key-value memory tools (<code>core_memory_add</code>, <code>archival_memory_add</code> and so on). The memory is then saved as a snapshot.",
                  "The question runs in a new conversation that starts from that snapshot. The model can search memory before answering.",
                  "The final reply must be <code>{'answer': ..., 'context': ...}</code>. The checker normalizes the answer and looks for any accepted answer string in it.",
                  "Found: <b>pass</b>. Not found, including 'I do not know' when the fact was stored: <code>agentic:answer_not_found</code>."],
}

def failure_label(et):
    if not et: return "correct"
    et = str(et)
    if "decoder_failed" in et and "relevance" not in et: return "format (no parseable call list)"
    if "wrong_count" in et: return "wrong call count"
    if "func_name" in et or "wrong_func" in et: return "wrong function"
    if et.startswith("irrelevance_error"): return "called although nothing fits"
    if et.startswith("relevance_error"): return "refused although a tool fits"
    if "instance_state" in et: return "final state mismatch"
    if "execution_response" in et: return "missing execution results"
    if "force_terminated" in et or "step" in et: return "hit the step limit"
    if "empty_turn" in et: return "no call in a turn that needs one"
    if "answer_not_found" in et: return "answer not found (memory)"
    if any(k in et for k in ("value_error", "type_error", "missing", "unexpected", "simple_function_checker", "cannot_find")): return "wrong or missing parameter"
    return et

SKETCH = {
    "simple": ("Calendar", [{"role": "system", "content": "<function docs in BFCL prompt-mode template: book_room(room_id: str, start: str ISO-8601, duration_min: int, note?: str)>"},
                            {"role": "user", "content": "Grab room B-214 for 45 minutes at 10am on March 4, 2026."}],
               "The user wants a single booking; room, start and duration are all given, note is optional.",
               "[book_room(room_id='B-214', start='2026-03-04T10:00', duration_min=45)]"),
    "multiple": ("ShoppingCart", [{"role": "system", "content": "<docs: add_item(sku, qty) · remove_item(sku) · apply_coupon(code) · get_cart()>"},
                                  {"role": "user", "content": "Put two of SKU 88-1043 in my cart."}],
                 "Adding items is add_item; the other three tools do not fit.",
                 "[add_item(sku='88-1043', qty=2)]"),
    "parallel": ("SmartHome", [{"role": "system", "content": "<docs: set_thermostat(zone: str, celsius: float)>"},
                               {"role": "user", "content": "Set the kitchen to 21 degrees, the bedroom to 18.5 and the office to 20."}],
                 "Three zones, the same function, three independent calls.",
                 "[set_thermostat(zone='kitchen', celsius=21.0), set_thermostat(zone='bedroom', celsius=18.5), set_thermostat(zone='office', celsius=20.0)]"),
    "parallel_multiple": ("Bank", [{"role": "system", "content": "<docs: get_balance(account) · transfer(src, dst, amount) · fx_rate(base, quote)>"},
                                   {"role": "user", "content": "Show my savings balance, and move 250 from checking to savings."}],
                          "Two different actions; they do not depend on each other, so both go in one list.",
                          "[get_balance(account='savings'), transfer(src='checking', dst='savings', amount=250)]"),
    "irrelevance": ("Notes", [{"role": "system", "content": "<docs: create_note(title, body) · search_notes(query)>"},
                              {"role": "user", "content": "What's the weather in Lisbon tomorrow?"}],
                    "Only note tools are available. None of them gives weather, so no call.",
                    "I can't check the weather with the tools I have; I can only create or search notes."),
    "multi-turn": ("Email + Calendar environment (new, executable)", [
                       {"role": "user", "content": "Turn 1: Find the email from Dana about the offsite."},
                       {"role": "assistant", "content": "[search_inbox(query='offsite', sender='Dana')]"},
                       {"role": "user", "content": "<execution result: [{'id': 'm_17', 'subject': 'Offsite May 12', ...}]>"},
                       {"role": "user", "content": "Turn 2: Block that day on my calendar and reply that I'm in."}],
                   "The offsite date is May 12 from m_17. I need a calendar block, then a reply to m_17.",
                   "[create_event(title='Offsite', date='2026-05-12', all_day=True), reply_email(message_id='m_17', body=\"I'm in.\")]"),
    "memory": ("New persona: a bike-shop owner", [
                   {"role": "user", "content": "Session 3 (earlier): ...our supplier switched to net-45 terms in June..."},
                   {"role": "assistant", "content": "[core_memory_add(key='supplier_payment_terms', value='net-45 since June')]"},
                   {"role": "user", "content": "Question (new conversation): What payment terms do we have with the supplier?"}],
               "This may have been stored earlier. Search memory before answering.",
               "[core_memory_retrieve(key='supplier_payment_terms')]  ->  {'answer': 'net-45', 'context': 'switched in June'}"),
}

def jl(p): return [json.loads(l) for l in open(p) if l.strip()]

def short(v, n=700):
    s = v if isinstance(v, str) else json.dumps(v, ensure_ascii=False)
    return s if len(s) <= n else s[:n] + " …"

def user_turns(q):
    out = []
    for turn in q:
        for m in (turn if isinstance(turn, list) else [turn]):
            if isinstance(m, dict) and m.get("role") == "user": out.append(m.get("content", ""))
    return out

def err_type(chk):
    if not chk: return None
    err = chk.get("error")
    return chk.get("error_type") or (err.get("error_type") if isinstance(err, dict) else None)

def card(cat, ex):
    """The abstract features a structure card keeps (format illustration; real cards come from seed-pool items)."""
    fs = ex.get("function_schemas") or []
    gt = ex.get("ground_truth") or []
    calls = gt if isinstance(gt, list) else []
    names = [next(iter(c)) for c in calls if isinstance(c, dict) and c]
    types = set()
    for f in fs:
        for p in (f.get("parameters", {}).get("properties", {}) or {}).values():
            types.add("enum" if "enum" in p else p.get("type", "?"))
    opt = any(set((f.get("parameters", {}).get("properties", {}) or {})) - set(f.get("parameters", {}).get("required", []) or []) for f in fs)
    c = {"type": TRAIN_TYPE[cat], "n_tools_offered": ex.get("n_functions"),
         "base_failure": failure_label(err_type(ex.get("checker")))}
    if cat in ("multi_turn_base", "memory_kv"):
        c.update({"n_user_turns": len(user_turns(ex["question"])), "env": "new environment (never BFCL's API classes)" if cat == "multi_turn_base" else "new persona, kv memory tools"})
    else:
        c.update({"n_calls": len(names), "distinct_funcs_called": len(set(names)), "param_types": sorted(types), "has_optional_param": opt})
    c["domain_hint"] = "drawn from a list; never the seed's domain"
    return c

def build(run, ids_file, out):
    run = pathlib.Path(run); cfg = json.load(open(run / "run_config.json"))
    labels = jl(run / "labels.jsonl"); raw = jl(run / "labels_raw.jsonl"); ex = json.load(open(run / "examples.json"))
    frozen = json.load(open(ids_file)) if ids_file else None
    by = defaultdict(list)
    for r in labels: by[r["category"]].append(r)
    prog = [l for l in open(run / "progress.log") if l.startswith("[")]
    last = {}
    for l in prog:
        m = re.match(r"\[(\w+)\] (\d+)/(\d+).*elapsed (\d+):(\d+):(\d+).*x([\d.]+) parallel.*server ([\d.]+)G", l)
        if m: last[m[1]] = {"n": int(m[3]), "sec": int(m[4]) * 3600 + int(m[5]) * 60 + int(m[6]), "par": float(m[7]), "srv": float(m[8])}
    peak_srv = max((float(x) for x in re.findall(r"server ([\d.]+)G", "".join(prog))), default=0)
    min_free = min((float(x) for x in re.findall(r"free ([\d.]+)G", "".join(prog))), default=0)
    pauses = sum("pausing dispatch" in l for l in open(run.parent / "testset_labels_run.log")) if (run.parent / "testset_labels_run.log").exists() else 0
    errs = sum(r["error"] for r in raw)
    sec = {c: sum(r["latency_s"] or 0 for r in v) / len(v) for c, v in by.items()}
    prereq = [r for r in raw if "prereq" in r["id"]]; prereq_s = sum(r["latency_s"] for r in prereq) / max(len(prereq), 1)
    tot_in = sum(r["input_tokens"] for r in raw if isinstance(r.get("input_tokens"), (int, float)))

    # ---------------- per-model eval estimate on the frozen set
    comp = frozen["composition"] if frozen else {}
    n_test = {c: v["test_wrong"] + v["test_right"] for c, v in comp.items()}
    par_s, par_f = last.get("single", {}).get("par", 3.5), last.get("fixed", {}).get("par", 1.7)
    est_single = sum(n * sec.get(c, 0) for c, n in n_test.items() if c not in ("multi_turn_base", "memory_kv")) / max(par_s, 1)
    est_fixed = (n_test.get("multi_turn_base", 0) * sec.get("multi_turn_base", 0) + n_test.get("memory_kv", 0) * sec.get("memory_kv", 0) + 37 * prereq_s) / max(par_f, 1)
    total_test = sum(n_test.values())

    H = []; w = H.append
    w(f"""<title>Test Set Walkthrough</title>
<meta name="claude:viewport-fit-sides" content="cover">
<style>
/* layout: one reading column; per-category cards stack input -> output -> checker -> training card */
:root{{--bg:#fbfaf7;--surface:#fff;--surface-2:#f3f1ec;--text:#1d1d1b;--muted:#5f5d57;--border:#e2dfd7;--accent:#2f6db5;--accent-soft:#e6eef8;--good:#2e7d4f;--good-soft:#e5f3ea;--warn:#a2611a;--warn-soft:#fbefdf;--bad:#b23b3b;--bad-soft:#f8e5e5;--code-bg:#f5f3ee;
--sans:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,"Helvetica Neue",Arial,sans-serif;--mono:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace}}
@media (prefers-color-scheme:dark){{:root:not([data-theme="light"]){{--bg:#16171a;--surface:#1e2024;--surface-2:#25282d;--text:#e7e6e3;--muted:#a3a19b;--border:#33363c;--accent:#7fb0ea;--accent-soft:#1f2f44;--good:#73c493;--good-soft:#1b3326;--warn:#e0a865;--warn-soft:#3a2c19;--bad:#e88b8b;--bad-soft:#3d2323;--code-bg:#1a1c20;color-scheme:dark}}}}
:root[data-theme="dark"]{{--bg:#16171a;--surface:#1e2024;--surface-2:#25282d;--text:#e7e6e3;--muted:#a3a19b;--border:#33363c;--accent:#7fb0ea;--accent-soft:#1f2f44;--good:#73c493;--good-soft:#1b3326;--warn:#e0a865;--warn-soft:#3a2c19;--bad:#e88b8b;--bad-soft:#3d2323;--code-bg:#1a1c20;color-scheme:dark}}
*{{box-sizing:border-box}}html{{-webkit-text-size-adjust:100%}}
body{{margin:0;background:var(--bg);color:var(--text);font:16px/1.6 var(--sans);padding-left:max(16px,env(safe-area-inset-left,0px));padding-right:max(16px,env(safe-area-inset-right,0px))}}
main{{max-width:1040px;margin:0 auto;padding-block:40px 80px}}
h1{{font-size:1.9rem;line-height:1.2;margin:0 0 6px;text-wrap:balance}}h2{{font-size:1.35rem;margin:52px 0 12px;padding-top:12px;border-top:1px solid var(--border);text-wrap:balance}}h3{{font-size:1.08rem;margin:0}}
p,li{{max-width:78ch}}.sub{{color:var(--muted);margin:0 0 20px}}a{{color:var(--accent)}}
code{{font-family:var(--mono);font-size:.86em;background:var(--code-bg);padding:1px 5px;border-radius:4px;border:1px solid var(--border)}}
pre{{font-family:var(--mono);font-size:.82rem;background:var(--code-bg);border:1px solid var(--border);border-radius:8px;padding:10px 12px;margin:6px 0;overflow-x:auto;white-space:pre-wrap;word-break:break-word}}
.table-wrap{{overflow-x:auto;margin:12px 0;border:1px solid var(--border);border-radius:8px;background:var(--surface)}}
table{{border-collapse:collapse;width:100%;font-size:.92rem}}th,td{{padding:8px 10px;text-align:left;border-bottom:1px solid var(--border);vertical-align:top}}
th{{background:var(--surface-2);font-weight:600}}tr:last-child td{{border-bottom:0}}td.num,th.num{{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}}
.callout{{border-left:4px solid var(--accent);background:var(--accent-soft);padding:12px 16px;border-radius:0 8px 8px 0;margin:16px 0}}.callout.warn{{border-color:var(--warn);background:var(--warn-soft)}}.callout p{{margin:4px 0}}
.bar{{display:flex;height:14px;border-radius:4px;overflow:hidden;min-width:140px;background:var(--surface-2)}}.bar .w{{background:var(--bad)}}.bar .r{{background:var(--good)}}
.hbar{{height:10px;border-radius:3px;background:var(--accent)}}
.pill{{display:inline-block;font-size:.76rem;font-weight:600;padding:1px 8px;border-radius:999px;white-space:nowrap}}.pass{{background:var(--good-soft);color:var(--good)}}.fail{{background:var(--bad-soft);color:var(--bad)}}.tag{{background:var(--surface-2);color:var(--muted)}}
.muted,small{{color:var(--muted)}}
.stats{{display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:10px;margin:18px 0}}
.stat{{background:var(--surface);border:1px solid var(--border);border-radius:10px;padding:12px 14px}}.stat b{{display:block;font-size:1.5rem;font-variant-numeric:tabular-nums;line-height:1.2}}.stat span{{color:var(--muted);font-size:.85rem}}
.ex{{background:var(--surface);border:1px solid var(--border);border-radius:12px;padding:16px;margin:18px 0}}
.ex-head{{display:flex;flex-wrap:wrap;align-items:baseline;gap:8px 12px;margin-bottom:8px}}
.ex-grid{{display:grid;grid-template-columns:1fr 1fr;gap:14px}}.ex-grid>div{{min-width:0}}
@media (max-width:760px){{.ex-grid{{grid-template-columns:1fr}}}}
.lbl{{font-size:.74rem;text-transform:uppercase;letter-spacing:.06em;color:var(--muted);font-weight:600;margin:10px 0 2px}}
ol.chk{{margin:4px 0;padding-left:20px;font-size:.92rem}}ol.chk li{{margin:2px 0}}
.train{{border-top:1px dashed var(--border);margin-top:12px;padding-top:4px}}
details summary{{cursor:pointer;color:var(--accent);font-size:.9rem}}
.flow{{counter-reset:s;display:grid;gap:10px;margin:16px 0}}
.step{{background:var(--surface);border:1px solid var(--border);border-radius:10px;padding:12px 16px 12px 52px;position:relative}}
.step::before{{counter-increment:s;content:counter(s);position:absolute;left:14px;top:12px;width:26px;height:26px;border-radius:50%;background:var(--accent);color:var(--bg);font-weight:700;display:flex;align-items:center;justify-content:center;font-size:.85rem}}
.step h4{{margin:0 0 4px}}.step p,.step ul{{margin:4px 0}}
:focus-visible{{outline:2px solid var(--accent);outline-offset:2px}}
</style>
<main>
<div class="callout warn"><p><b>验收看这里 / For acceptance see <a href="base_model_acceptance.html">base_model_acceptance.html</a>.</b>
This page is kept as the detailed history. Its frozen set <code>eval_ids_v4_1003.json</code> uses the OLD rule (&le;80% wrong per single-turn category, Kaggle labels for multi-turn/memory) and is about 65% wrong overall, not the required 70/30.
The current set is <code>eval_ids_v4_1003_w70.json</code> (702 wrong + 301 right, all labels from this run).</p></div>
<h1>Test set walkthrough: labels, examples, and the next step for training data</h1>
<p class="sub">2026-11-16 · Companion pages: <code>2026-11-15_test_data.html</code> (selection rule) and <code>2026-11-15_training_trajectories.html</code> (training plan). Generated by <code>src/report/testset_page.py</code> from <code>{E(str(run.relative_to(run.parents[1])))}</code>.</p>
""")
    n_lab = len(labels); n_wrong = sum(not r["correct"] for r in labels)
    wall = sum(v["sec"] for v in last.values())
    w(f"""<div class="callout"><p><b>In one line:</b> we labelled {n_lab:,} BFCL V4 items with the 4-bit base model on the Mac ({n_wrong:,} wrong) in {wall/60:.0f} minutes of wall time,
and froze <b>{total_test} test items</b> with the rule from the test page. Every category below has one real example: the input, what the base model said, how the official checker decided, and how a training trajectory is built around that kind of item without using the item itself.</p></div>
<div class="stats">
<div class="stat"><b>{n_lab:,}</b><span>items labelled (+{len(prereq)} memory prerequisite sessions)</span></div>
<div class="stat"><b>{total_test}</b><span>frozen test items</span></div>
<div class="stat"><b>{wall/60:.0f} min</b><span>wall time for the labelling run</span></div>
<div class="stat"><b>{est_single/60 + est_fixed/60:.0f} min</b><span>estimated eval time per model on the frozen set (Mac)</span></div>
</div>""")

    # ---------------- 1. run + monitoring
    w(f"""<h2>1. How the labels were made</h2>
<div class="table-wrap"><table>
<tr><th>Model</th><td><code>{E(cfg['model_id'])}</code> in Unsloth Studio (llama-server, Metal) at <code>{E(cfg['base_url'])}</code>: Gemma 4 E2B, QAT, UD-Q4_K_XL GGUF</td></tr>
<tr><th>Harness</th><td>Official <code>bfcl-eval {E(cfg['bfcl_eval'])}</code> generation and checkers, {E(cfg['mode'])}, max {cfg['max_tokens']} new tokens. Same prompt mode and message flattening as the Kaggle baseline notebook.</td></tr>
<tr><th>Data</th><td>Kaggle <code>langzhelu/cs682-bfcl-v4-test-candidates</code> (local build <code>data/kaggle_test_candidates/out/</code>): 1,868 single-turn candidates, plus the fixed 100 multi_turn_base and 155 memory_kv ids</td></tr>
<tr><th>Script</th><td><code>uv run python -m src.scripts.build_test_set run</code>, then <code>select</code> and <code>examples</code>. Resumable: a rerun skips finished ids.</td></tr>
</table></div>
<h3 style="margin-top:22px">Context and memory management on a long run</h3>
<ul>
<li><b>One task, one context window.</b> Each test case is deep-copied and gets a fresh message list. A multi-turn case grows only its own history; nothing carries over to the next case.</li>
<li><b>Per-case cleanup.</b> BFCL keeps one executable API object per (model, test id, class) in module globals. The runner deletes them after each case and runs <code>gc</code>, so client memory stays flat over thousands of cases.</li>
<li><b>Server cache.</b> Prompt-prefix caching stays on. Step k+1 of a multi-turn case reuses the KV of step k, and a new case overwrites its slot. Concurrency is 4 for single-turn (one per server slot) and 2 for multi-turn and memory, so two long histories fit in the shared 64K KV. A prompt that would not fit fails early instead of crashing the server.</li>
<li><b>Watchdog.</b> Every 5 s it samples free RAM, swap and the llama-server RSS. Below 2.5 GB free it stops dispatching until memory recovers. If the server stops answering it waits and retries the case, up to 3 times.</li>
</ul>
<div class="table-wrap"><table>
<tr><th>Phase</th><th class="num">Cases</th><th class="num">Wall time</th><th class="num">Effective parallel</th><th class="num">Server RSS at end</th></tr>
{''.join(f"<tr><td>{p}</td><td class='num'>{v['n']}</td><td class='num'>{v['sec']//60}m {v['sec']%60:02d}s</td><td class='num'>×{v['par']:.1f}</td><td class='num'>{v['srv']:.1f} GB</td></tr>" for p, v in last.items())}
</table></div>
<p class="muted">Monitoring: peak llama-server RSS {peak_srv:.1f} GB, lowest free RAM {min_free:.1f} GB, {pauses} watchdog pauses, {errs} inference errors. Total prompt tokens {tot_in/1e6:.1f}M. Live status went to <code>status.json</code> and <code>progress.log</code>, one line per 10 s with ETA, finish clock time, parallelism and memory.</p>
""")

    # ---------------- 2. estimates
    rows = "".join(f"<tr><td>{c}</td><td class='num'>{len(by[c])}</td><td class='num'>{sec[c]:.2f}</td><td><div class='hbar' style='width:{min(100, 100 * sec[c] / max(sec.values())):.0f}%'></div></td></tr>" for c in ORDER if c in by)
    w(f"""<h2>2. Time estimates for the experiments</h2>
<p>Seconds per case are single-request latencies measured in this run. Wall time divides them by the parallelism we measured (×{par_s:.1f} single-turn, ×{par_f:.1f} multi-turn and memory).</p>
<div class="table-wrap"><table><tr><th>Category</th><th class="num">Items</th><th class="num">s / case</th><th style="width:40%">relative</th></tr>{rows}
<tr><td>memory prerequisite session</td><td class="num">{len(prereq)}</td><td class="num">{prereq_s:.2f}</td><td></td></tr></table></div>
<div class="table-wrap"><table>
<tr><th>Job</th><th class="num">Mac (this server)</th><th>Note</th></tr>
<tr><td>Evaluate one model on the frozen {total_test}</td><td class="num">~{(est_single + est_fixed)/60:.0f} min</td><td>{est_single/60:.0f} min single-turn + {est_fixed/60:.0f} min multi-turn and memory. On 2×T4 Kaggle the same set was planned at ~2.8 h.</td></tr>
<tr><td>Label the 1,623 training seeds (<code>--phases seeds</code>)</td><td class="num">~{1623 * sum(sec.get(c, 0) for c in ('live_simple','live_multiple','live_irrelevance')) / 3 / max(par_s, 1) / 60:.0f} min</td><td>Same harness, into its own folder</td></tr>
<tr><td>Base run on ~1,760 teacher-written pool items (student-aware selection)</td><td class="num">~{(1100 * sum(sec.get(c, 0) for c in ('simple_python','multiple','parallel')) / 3 / max(par_s, 1) + 660 * sec.get('multi_turn_base', 0) / max(par_f, 1)) / 60:.0f} min</td><td>Single-turn at measured speed; multi-turn items cost about as much as multi_turn_base</td></tr>
<tr><td>8 model evaluations (6 fine-tunes + 2 baselines)</td><td class="num">~{8 * (est_single + est_fixed)/3600:.1f} h</td><td>Only for GGUF exports of the fine-tunes. LoRA adapters evaluated in Unsloth on Kaggle keep the 2.8 h per model figure.</td></tr>
</table></div>
<div class="callout warn"><p><b>Caveat on comparability.</b> The Mac model is the QAT Q4_K_XL GGUF. The Kaggle baseline and the QLoRA base are <code>unsloth/gemma-4-E2B-it-unsloth-bnb-4bit</code>. Both are 4-bit, but the quantizers differ, so labels can disagree on single items (see the agreement numbers in section 3). Compare a fine-tune with the base only when both run in the same runtime.</p></div>
""")

    # ---------------- 3. composition
    if frozen:
        mx = max(v["test_wrong"] + v["test_right"] for v in comp.values())
        rows = []
        for c in ORDER:
            if c not in comp: continue
            v = comp[c]; t = v["test_wrong"] + v["test_right"]
            pool = f"{v['pool_wrong']}/{v['pool']} wrong (w<sub>c</sub>={v['w_c']:.2f})" if "w_c" in v else f"fixed; Mac relabel agrees with Kaggle on {100 * (v.get('mac_q4_agreement') or 0):.0f}% of {v.get('mac_q4_relabelled')}"
            rows.append(f"<tr><td>{c}<br><small>{E(SKILL[c])}</small></td><td class='num'>{t}</td><td class='num'>{v['test_wrong']}</td><td class='num'>{v['test_right']}</td>"
                        f"<td><div class='bar' style='width:{100 * t / mx:.0f}%' role='img' aria-label='{v['test_wrong']} wrong, {v['test_right']} right'><div class='w' style='flex:{v['test_wrong']}'></div><div class='r' style='flex:{v['test_right']}'></div></div></td><td><small>{pool}</small></td></tr>")
        w(f"""<h2>3. What is in the frozen test set</h2>
<p>Rule: {E(frozen['rule'])}. File <code>data/eval_sets/{E(frozen['name'])}.json</code>. Red is base-wrong (it measures the <b>fix rate</b>) and green is base-right (it measures the <b>regression rate</b>). Report scores reweighted by w<sub>c</sub>, the base-wrong share of the whole pool, as described on the test page.</p>
<div class="table-wrap"><table><tr><th>Category</th><th class="num">Test</th><th class="num">Wrong</th><th class="num">Right</th><th style="width:26%">Mix</th><th>Pool</th></tr>{''.join(rows)}
<tr><td><b>Total</b></td><td class="num"><b>{total_test}</b></td><td class="num">{sum(v['test_wrong'] for v in comp.values())}</td><td class="num">{sum(v['test_right'] for v in comp.values())}</td><td></td><td></td></tr></table></div>
""")
    # failure-type table
    ft = {c: Counter(failure_label(r["error_type"]) for r in by[c] if not r["correct"]) for c in ORDER if c in by}
    kinds = [k for k, _ in Counter(k for c in ft.values() for k in c.elements()).most_common()]
    w("<h3 style='margin-top:22px'>Why the base model fails, by category (all labelled items)</h3><div class='table-wrap'><table><tr><th>Category</th>" +
      "".join(f"<th class='num'>{E(k)}</th>" for k in kinds) + "</tr>" +
      "".join(f"<tr><td>{c}</td>" + "".join(f"<td class='num'>{ft[c].get(k, '') or '·'}</td>" for k in kinds) + "</tr>" for c in ft) + "</table></div>"
      "<p class='muted'>These counts become the <code>base_failure</code> mix of the structure cards. A category whose failures are mostly format errors needs format-heavy data. One with wrong parameters needs harder schemas and more distractors.</p>")

    # ---------------- 4. examples
    w("""<h2>4. One example per category</h2>
<p>Each card shows a real labelled item. We prefer an item the base model got wrong, because that is what training has to fix. <b>Training section:</b> a test item is never a seed and never reaches the teacher. The structure card is computed here only to show its format. Real cards come from the separate live seed pool and carry only the same abstract features.</p>""")
    for c in ORDER:
        if c not in ex: continue
        x = ex[c]; t = TRAIN_TYPE[c]; chk = x.get("checker") or {}
        err = chk.get("error"); et = chk.get("error_type") or (err.get("error_type") if isinstance(err, dict) else None)
        msg = (err.get("error_message") if isinstance(err, dict) else "; ".join(map(str, err or []))) if err else ""
        turns = user_turns(x["question"])
        if c == "memory_kv": turns = turns[-1:]
        inp = "\n\n".join((f"[turn {i+1}] " if len(turns) > 1 else "") + short(u, 500) for i, u in enumerate(turns))
        fn = ", ".join(x["functions"][:10]) + (f" … (+{x['n_functions'] - 10})" if x["n_functions"] > 10 else "")
        if c in ("multi_turn_base", "memory_kv"): fn = f"{x['n_functions']} tools from {', '.join(x.get('involved_classes') or [])}"
        outp = x["model_output"]
        if isinstance(outp, list):
            lines = []
            for ti, turn in enumerate(outp):
                for si, step in enumerate(turn if isinstance(turn, list) else [turn]):
                    lines.append(f"[turn {ti+1}.{si+1}] " + short(step, 300))
            outp = "\n".join(lines[:14]) + ("\n…" if len(lines) > 14 else "")
        steps = CHECK.get(c) or CHECK["irrelevance" if "irrelevance" in c else "single"]
        verdict = "<span class='pill pass'>pass</span>" if x["correct"] else f"<span class='pill fail'>fail</span> <code>{E(str(et))}</code>"
        detail = ""
        if isinstance(err, dict) and err.get("details"): detail = f"<details><summary>checker details</summary><pre>{E(short(err['details'], 1500))}</pre></details>"
        gt = f"<div class='lbl'>Ground truth</div><pre>{E(short(x.get('ground_truth'), 600))}</pre>" if x.get("ground_truth") not in (None, [], "") else ""
        tgt = TARGET[t]; dom, msgs, thought, call = SKETCH[t]
        stats_line = f"{x['n_right']}/{x['n_scored']} right in this category"
        w(f"""<section class="ex" id="{c}"><div class="ex-head"><h3>{c}</h3><span class="pill tag">{E(SKILL[c])}</span><span class="pill tag">{stats_line}</span></div>
<div class="ex-grid"><div>
<div class="lbl">Input · <code>{E(x['id'])}</code> · tools: {E(fn)}</div><pre>{E(inp)}</pre>
<div class="lbl">Base model output ({x.get('latency_s')} s)</div><pre>{E(str(outp))}</pre>{gt}
</div><div>
<div class="lbl">How the checker decided: {verdict}</div><ol class="chk">{''.join(f'<li>{s}</li>' for s in steps)}</ol>
{f'<div class="lbl">Checker message</div><pre>{E(short(msg, 500))}</pre>' if msg else ''}{detail}
</div></div>
<div class="train"><div class="lbl">Training trajectories around this kind of item: type <b>{t}</b>, {tgt[0]} / {tgt[1]} / {tgt[2]} in the 1,000 / 500 / 250 sets</div>
<div class="ex-grid"><div><div class="lbl">Structure card (format only)</div><pre>{E(json.dumps(card(c, x), indent=1))}</pre></div>
<div><div class="lbl">What the teacher writes from such a card ({E(dom)})</div><pre>{E(chr(10).join(f"{m['role']}: {m['content']}" for m in msgs))}</pre>
<div class="lbl">Target, call-only render</div><pre>{E(call)}</pre><div class="lbl">Target, thought + call render</div><pre>{E('<thought> ' + thought + chr(10) + call)}</pre></div></div></div>
</section>""")

    # ---------------- 5. next steps
    w(f"""<h2>5. Next step: building the training data</h2>
<p>The test side is frozen, so the training side can start. Every step below uses only the seed pool, our own environments and the teacher. Nothing on the test side is used.</p>
<div class="flow">
<div class="step"><h4>Label the seed pool with the same harness</h4><p><code>uv run python -m src.scripts.build_test_set run --phases seeds --out data/results/seed_labels_e2b_q4</code>: 1,623 live items, about as fast as the live test candidates above. Output: right/wrong and an error type per seed.</p></div>
<div class="step"><h4>Seeds to structure cards (code, no LLM)</h4><p>Keep only the features shown in the cards above: type, tool count, call count, parameter types, optional parameters, and base failure. Aim for about 70% cards from base-wrong seeds. For multi-turn and memory, the cards come from the failure-type table in section 3 (state mismatch, missing results, format, memory not searched), never from BFCL tasks.</p></div>
<div class="step"><h4>Teacher writes and solves new items</h4><p>DeepSeek V4.1 Flash, reasoning off, sees only the card and a domain from a list (Calendar, Notes, ShoppingCart, SmartHome, Bank, Email, and others). It writes new schemas and a new query, then acts as the agent in our harness. Multi-turn and memory tools really execute. Target pool: ~1,760 items.</p></div>
<div class="step"><h4>Verify, keep only correct</h4><ul><li>Single-turn: the call count matches the card and the teacher's second independent answer agrees.</li><li>Multi-turn: the executed final state equals the reference state.</li><li>Memory: the answer contains the planted fact, or says 'unknown' when the fact was never stored.</li></ul></div>
<div class="step"><h4>Student-aware selection</h4><p>Run this same base model on the verified pool (estimate in section 2). For single-turn, keep about 70% items it gets wrong and 30% it gets right.</p></div>
<div class="step"><h4>Decontaminate, split, render twice, freeze</h4><p>Check function names, parameter-name sets, query 8-grams and memory facts against all of BFCL V4. Hold out 100 dev items. Build nested 250 ⊂ 500 ⊂ 1,000 sets. Render call-only and thought + call with identical calls. Record sha256s.</p></div>
</div>
<div class="callout"><p><b>What to watch per category</b>, from the labels above: categories where most failures are format errors improve fastest. They also risk regressing the right items, which the green part of each test bar measures. Categories with wrong parameters or wrong call counts need cards with more distractor tools, enums and optional parameters. Memory failures are mostly answering without searching, so the memory trajectories must show the search call before the answer.</p></div>
</main>""")
    pathlib.Path(out).write_text("\n".join(H)); print(f"wrote {out}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--run", required=True); ap.add_argument("--ids"); ap.add_argument("--out", required=True)
    a = ap.parse_args(); build(a.run, a.ids, a.out)
