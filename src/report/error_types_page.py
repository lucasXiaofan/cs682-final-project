"""Error-type atlas: every failure type of the base model on BFCL, ranked, with real BFCL examples (base answer vs expected
answer, teacher result) and the training twins written for that type.

  uv run python -m src.report.error_types_page        # -> docs/pages/2026-11-28_error_types.html

Reads data/eval/pool_v0.{json,csv} (src/scripts/build_eval_table.py) and data/train/twins_v0/ (src/traingen/twins.py).
Explanations of each type are written here (MEANING); the detection rules come from src/report/failure_taxonomy.py.
"""
import collections, csv, html, json, pathlib, re

from src.report import failure_taxonomy_bnb  # noqa: F401  (adds the three thinking-on types)
from src.report.failure_taxonomy import TYPES

ROOT = pathlib.Path(__file__).resolve().parents[2]
OUT = ROOT / "docs/pages/2026-11-28_error_types.html"
TW = ROOT / "data/train/twins_v0"
jl = lambda p: [json.loads(l) for l in open(p) if l.strip()] if pathlib.Path(p).exists() else []
esc = lambda s: html.escape(str(s), quote=True)

# what the type means for a reader, and what the right behaviour is
MEANING = {
    "value_surface_form": ("Right function, right entity, but the value is not written in the form the schema asks for. Most cases: the parameter description says \"in the format of 'City, State'\" and the model passes the city alone; or a date the user wrote loosely is not normalised.",
                           "Read the parameter description and rewrite the user's words into exactly that form."),
    "forced_call_irrelevance": ("No offered tool can answer the request, but the model calls the closest one anyway, often inventing argument values. The tools are near misses: same topic or same name, different capability.",
                                "Make no call. Reply in one sentence that no available tool does this."),
    "mem_searched_still_wrong": ("Memory question. The model searched its memory store, but the answer is still wrong: it searched with the wrong key words, read the wrong entry, or gave up with 'I do not know'.",
                                 "Search with several key phrasings, read the retrieved values, answer with the stored fact."),
    "mem_no_search_fact_in_archival": ("Memory question. The fact is in archival memory, but the model answered without searching (usually 'I do not know').",
                                       "Search archival memory before answering a question about the user's past."),
    "type_slip": ("The value is right but its Python type is wrong. Most common: JSON-style lowercase true/false, which BFCL decodes as the string 'true', not the boolean True. Also integers where the schema says float items.",
                  "Write Python literals of the declared type: True / False, 133.0 for float."),
    "mt_state_mismatch": ("Multi-turn task. Every turn produced calls, but after executing them the environment (files, posts, bookings) ends in a different state than the gold run.",
                          "Use the exact arguments the user gave and finish every requested step."),
    "mem_fact_never_stored": ("Memory question. The earlier sessions never saved the fact, so no search at the end could find it. The failure happened while storing, not while answering.",
                              "During earlier sessions, save every personal fact the user mentions, even in passing."),
    "value_wrong": ("A different value from the gold: another entity, number or scale. Some are real mistakes ('under $100' sent as 99, 7% sent as 7.0 instead of 0.07); some are BFCL gold quirks no rule can recover ('brownies' -> 'dessert').",
                    "Use the value and scale the schema implies; for quirks there is nothing to learn."),
    "too_few_calls": ("The request needs one call per entity or value, but the model merged them into one call or dropped some.",
                      "Make one call per value: '2 and 4 GB' means two calls."),
    "malformed_call_syntax": ("The output is not valid Python call syntax, so the decoder fails: calls wrapped in quotes, an unclosed bracket, '<<function>>' prefixes, a lambda.",
                              "Output one bare list: [f(a=1), g(b='x')]."),
    "mt_exec_response_mismatch": ("Multi-turn task. The end state is right, but a read call the gold makes (to show the user something) is missing or wrong, so its result never appears.",
                                  "When the user asks to see or check something, make the read call."),
    "wrong_function": ("The gold function is not in the output. Five of these use the placeholder names func_name1, func_name2 from the format example in BFCL's prompt; others pick a sibling tool.",
                       "Use the real function names from the tool list."),
    "missing_param": ("A parameter the gold needs is absent. Usually an optional one whose value the request implies ('two dice' -> n_rolls=2, 'Shared ride' -> ride_type).",
                      "Fill every parameter the request gives a value for, even when it has a default."),
    "date_year_slip": ("A date with the right month and day but the wrong year: the user gave no year and the model guessed the current one, while BFCL's gold assumes 2023.",
                       "Take the year from the context when it is there; without one, this is a gold quirk."),
    "mt_empty_turn_asks_user": ("Multi-turn task. On one turn the model asked the user for a value (an id, a price) instead of fetching it with a tool, so the turn ended with no call.",
                                "If a tool can look the value up, call it first."),
    "empty_after_thinking": ("The model thought, then wrote an empty answer although a call was needed. It is not the token cap (3 to 1,524 output tokens of 2,048).",
                             "Always end the turn with the call list."),
    "mt_step_limit_loop": ("Multi-turn task. The model repeated the same call (often ls()) until BFCL's 20-step limit stopped the turn.",
                           "Read the tool result and move on; never repeat an identical call."),
    "multi_list_format": ("Several calls, but one [..] list per line instead of one list for all, so the decoder fails.",
                          "Put all calls of one step in a single list."),
    "prose_instead_of_call": ("A tool fits and all required values are present, but the model answered in text, typically asking for an optional detail.",
                              "Call the tool; optional values have defaults."),
    "too_many_calls": ("More calls than the gold: the model split or repeated a request.",
                       "One call per requested result."),
    "unrequested_param": ("The gold accepts only an empty or default value, but the model filled the parameter with a value the user never gave.",
                          "Leave optional parameters out unless the user gave a value."),
    "hallucinated_param": ("The call carries a parameter the function schema does not have (for example '_class' on a search tool that has no class field).",
                           "Use only parameter names from the schema."),
    "extra_calls_single": ("A single-call item that the model split into two or more calls, for example one per filter.",
                           "Put all filters in one call when the function takes them together."),
    "mt_empty_turn_malformed": ("Multi-turn task. One turn's first step mixed prose and a call or had broken syntax, so the turn ended with no calls.",
                                "Each step is either a clean call list or plain text."),
    "mt_empty_turn_multi_list": ("Multi-turn task. One turn's first step used one list per line, failed to decode, and the turn ended with no calls.",
                                 "One call list per step."),
    "other": ("No rule matched.", ""),
}


def first_user(q):
    for turn in q or []:
        for m in (turn if isinstance(turn, list) else [turn]):
            if isinstance(m, dict) and m.get("role") == "user": return m["content"]
    return ""


def last_user(q):
    out = ""
    for turn in q or []:
        for m in (turn if isinstance(turn, list) else [turn]):
            if isinstance(m, dict) and m.get("role") == "user": out = m["content"]
    return out


def fmt_val(v): return repr(v)


def render_gold(g):
    """BFCL possible answer [{fn: {param: [accepted]}}] -> call strings; optional params (accepting '') marked."""
    calls = []
    for c in g or []:
        (fn, ps), = c.items()
        args = []
        for p, acc in ps.items():
            vals = [a for a in acc if a != ""]
            if not vals: continue
            s = f"{p}={' | '.join(fmt_val(v) for v in vals[:3])}"
            args.append((s, "" in acc))
        calls.append((fn, args))
    return calls


def gold_html(calls):
    out = []
    for fn, args in calls:
        a = ", ".join(f"<span class='opt' title='optional: may be omitted'>{esc(s)}</span>" if opt else esc(s) for s, opt in args)
        out.append(f"{esc(fn)}({a})")
    return "[" + ", ".join(out) + "]"


def schema_hint(entry, err, prefer=()):
    m = re.search(r"parameter '([^']+)'", err or "") or re.search(r"Unexpected parameter: '([^']+)'", err or "")
    if not m: return ""
    p = m.group(1).split(".")[-1]
    fs = sorted(entry.get("function", []), key=lambda f: f["name"] not in prefer)   # the gold's function first
    for f in fs:
        props = f.get("parameters", {}).get("properties", {})
        if p in props:
            d = props[p]
            return f"{f['name']} · <b>{esc(p)}</b> ({esc(d.get('type'))}): {esc(d.get('description', '')[:220])}"
    return f"<b>{esc(p)}</b> is not a parameter of the called function"


def trunc(s, n=420):
    s = str(s); return s if len(s) <= n else s[:n - 1] + "…"


TEACH = {"deepseek": ("DeepSeek solves it", "ok"), "kimi": ("Kimi solves it (DeepSeek failed)", "ok"),
         "failed": ("both teachers fail", "bad"), "kimi_skipped": ("DeepSeek fails · Kimi not run", "pend"),
         "not_run": ("teacher not run yet", "pend")}


def example_card(x, row):
    e, ev, c = x["entry"], (x["failure"] or {}).get("evidence", {}), x["category"]
    t_lab, t_cls = TEACH.get(row["teacher"], (row["teacher"], "pend"))
    head = f"<div class='ex-head'><code class='id'>{esc(x['id'])}</code><span class='pill {t_cls}'>{esc(t_lab)}</span></div>"
    body = []
    if c == "memory_kv":
        body.append(f"<div class='lab'>question (final session)</div><p class='q'>{esc(trunc(last_user(e['question']), 300))}</p>")
        calls = ev.get("final_session_calls") or []
        body.append(f"<div class='lab'>base searches</div><pre class='code'>{esc(trunc(', '.join(map(str, calls)) or 'no memory call', 300))}</pre>")
        body.append(f"<div class='lab bad'>base answer</div><pre class='code bad'>{esc(trunc(ev.get('answer', ''), 300))}</pre>")
        where = "in archival memory" if ev.get("answer_in_archival") else "in core memory" if ev.get("answer_in_core") else "nowhere in the final memory"
        body.append(f"<div class='lab ok'>expected</div><pre class='code ok'>answer contains: {esc(' | '.join(map(str, ev.get('accepted', []))))}</pre>"
                    f"<p class='note'>The fact is {where}.</p>")
    elif c == "multi_turn_base":
        q = e["question"]; gt = (x["ground_truth"] or {}).get("ground_truth", []); res = x["base_answer"] or []
        rows_ = []
        for j in range(min(3, len(gt))):
            user = q[j][0]["content"] if j < len(q) and q[j] else ""
            base = [s for s in (res[j] if j < len(res) else []) if s.strip()]
            rows_.append(f"<div class='turn'><div class='lab'>turn {j + 1} · user</div><p class='q'>{esc(trunc(user, 200))}</p>"
                         f"<div class='two'><div><div class='lab bad'>base steps</div><pre class='code bad'>{esc(trunc(chr(10).join(base) or '(no call)', 320))}</pre></div>"
                         f"<div><div class='lab ok'>gold calls</div><pre class='code ok'>{esc(trunc(chr(10).join(gt[j]), 320))}</pre></div></div></div>")
        body.append("".join(rows_))
        if len(gt) > 3: body.append(f"<p class='note'>{len(gt) - 3} more turn(s) not shown.</p>")
        body.append(f"<div class='lab'>checker</div><p class='err'>{esc(trunc(ev.get('error', ev.get('checker_error_type', '')), 260))}</p>")
    else:
        body.append(f"<div class='lab'>request</div><p class='q'>{esc(trunc(first_user(e['question']), 320))}</p>")
        tools = ", ".join(f["name"] for f in e.get("function", []))
        body.append(f"<div class='lab'>tools offered</div><p class='tools'>{esc(trunc(tools, 260))}</p>")
        gold_fns = [list(g)[0] for g in ((x["ground_truth"] or {}).get("ground_truth") or [])]
        hint = schema_hint(e, ev.get("error", ""), gold_fns)
        if hint: body.append(f"<div class='lab'>schema says</div><p class='hint'>{hint}</p>")
        body.append(f"<div class='lab bad'>base answer</div><pre class='code bad'>{esc(trunc(ev.get('model_output') or x['base_answer'] or '(empty)', 420))}</pre>")
        if c in ("irrelevance", "live_irrelevance"): exp = "no call: a short reply that no tool fits"
        elif x["ground_truth"]: exp = gold_html(render_gold(x["ground_truth"]["ground_truth"]))
        else: exp = "a call to a fitting tool (any arguments)"
        body.append(f"<div class='lab ok'>expected</div><pre class='code ok'>{exp if x['ground_truth'] else esc(exp)}</pre>")
        body.append(f"<div class='lab'>checker</div><p class='err'>{esc(trunc(ev.get('error', ''), 240))}</p>")
    return f"<article class='ex'>{head}{''.join(body)}</article>"


def twin_card(t, att, acc):
    base = [a for a in att if a["who"] == "base"]
    teach = [a for a in att if a["who"] != "base"]
    ok_t = next((a for a in teach if a["valid"]), None)
    bp = sum(a["valid"] for a in base)
    b_lab = f"base {bp}/{len(base)}" + ("" if len(base) == 4 else " (running)")
    b_cls = "bad" if base and bp <= 2 else "ok" if len(base) == 4 else "pend"
    if ok_t: t_lab, t_cls = f"{ok_t['who']} solves it", "ok"
    elif any(a["who"] == "kimi" for a in teach): t_lab, t_cls = "teachers fail", "bad"
    else: t_lab, t_cls = "teacher pending", "pend"
    role = ("targeted (teacher target)" if ok_t and len(base) == 4 and bp <= 2 else "too easy for the base" if len(base) == 4 and bp == 3
            else "anchor candidate" if len(base) == 4 and bp == 4 else "")
    if t["type"] == "B": exp = "no call: a short reply that no tool fits — " + esc(t.get("why_no_tool", ""))
    else: exp = gold_html(render_gold(t["gold"]))
    wrong = next((a for a in base if not a["valid"]), None)
    parts = [f"<div class='ex-head'><code class='id'>{esc(t['train_id'])}</code><span class='pill {b_cls}'>{esc(b_lab)}</span>"
             f"<span class='pill {t_cls}'>{esc(t_lab)}</span>{f'<span class=pill>{esc(role)}</span>' if role else ''}</div>",
             f"<p class='note'>twin of <code>{esc(', '.join(t['twin_of']))}</code> · trap: {esc(t.get('trap', ''))}</p>",
             f"<div class='lab'>request</div><p class='q'>{esc(t['query'])}</p>",
             f"<div class='lab'>tools offered</div><p class='tools'>{esc(', '.join(f['name'] for f in t['functions']))}</p>"]
    if wrong: parts.append(f"<div class='lab bad'>a wrong base sample</div><pre class='code bad'>{esc(trunc(wrong['reply'] or '(empty)', 300))}</pre>")
    parts.append(f"<div class='lab ok'>expected</div><pre class='code ok'>{exp}</pre>")
    if acc:
        conv = acc["conversation"]; last = next((m for m in reversed(conv) if m["role"] == "assistant"), {})
        th = last.get("reasoning", "")
        if th: parts.append(f"<div class='lab'>teacher's thought (training target, excerpt)</div><p class='thought'>{esc(trunc(th, 380))}</p>")
    return f"<article class='ex twin'>{''.join(parts)}</article>"


USE = {}


def main():
    global USE
    asg = ROOT / "data/eval/assignment_v1.json"; USE = json.load(open(asg))["assigned_to"] if asg.exists() else {}
    D = json.load(open(ROOT / "data/eval/pool_v0.json")); items = D["items"]
    rows = {r["id"]: r for r in csv.DictReader(open(ROOT / "data/eval/pool_v0.csv"))}
    wrong = [r for r in rows.values() if r["base_think"] == "wrong"]
    by = collections.defaultdict(list)
    for r in wrong: by[r["error_type"]].append(r)
    order = sorted(by, key=lambda t: (-len(by[t]), t))
    n_lab, n_w = len(rows), len(wrong)
    tasks = json.load(open(TW / "tasks.json")) if (TW / "tasks.json").exists() else []
    att = collections.defaultdict(list)
    for a in jl(TW / "attempts.jsonl"): att[a["train_id"]].append(a)
    acc = {a["train_id"]: a for a in jl(TW / "accepted.jsonl")}
    twins_of_type = collections.defaultdict(list)
    for t in tasks:
        for i in t["twin_of"]:
            if i in rows: twins_of_type[rows[i]["error_type"]].append(t)

    groups = {t: TYPES.get(t, ("other",))[0] for t in order}
    gcount = collections.Counter()
    for t in order: gcount[groups[t]] += len(by[t])
    mx = max(len(v) for v in by.values())
    rank_rows = []
    for k, t in enumerate(order, 1):
        rs = by[t]; tc = collections.Counter(r["teacher"] for r in rs)
        segs = "".join(f"<span class='seg {cls}' style='width:{100 * tc[key] / mx:.2f}%' title='{lab}: {tc[key]}'></span>"
                       for key, cls, lab in (("deepseek", "s-ds", "DeepSeek solves"), ("kimi", "s-km", "Kimi solves"),
                                             ("kimi_skipped", "s-pd", "DeepSeek fails, Kimi not run"),
                                             ("not_run", "s-nr", "teacher not run yet"), ("failed", "s-fl", "both fail")) if tc[key])
        nt = len(twins_of_type.get(t, []))
        rank_rows.append(f"<a class='rk' href='#{t}'><span class='rk-n'>{k}</span><span class='rk-name'><b>{esc(TYPES.get(t, ('', t))[1])}</b>"
                         f"<code>{esc(t)}</code></span><span class='chip g-{groups[t]}'>{esc(groups[t])}</span>"
                         f"<span class='bar'>{segs}</span><span class='rk-num'>{len(rs)}</span><span class='rk-pct'>{100 * len(rs) / n_w:.1f}%</span>"
                         f"<span class='rk-tw'>{nt or ''}</span></a>")

    sections = []
    for k, t in enumerate(order, 1):
        rs = by[t]; tc = collections.Counter(r["teacher"] for r in rs)
        twinned = {i for tt in twins_of_type.get(t, []) for i in tt["twin_of"]}
        def score(r):   # an item with a twin first, then a teacher-solved one, then different categories
            return (r["id"] not in twinned, r["teacher"] not in ("deepseek", "kimi"), r["id"])
        # examples only from train_source: eval_set_v1 / dev_v1 items (and their held_back siblings) are never shown
        ex = [r for r in rs if USE.get(r["id"], "train_source") == "train_source"]
        pick, cats = [], set()
        for r in sorted(ex, key=score):
            c = items[r["id"]]["category"]
            if len(pick) == 1 and c in cats and any(items[x["id"]]["category"] not in cats for x in ex): continue
            pick.append(r); cats.add(c)
            if len(pick) == 2: break
        if len(pick) < 2: pick += [r for r in sorted(ex, key=score) if r not in pick][:2 - len(pick)]
        m, fix = MEANING.get(t, ("", ""))
        cats_n = collections.Counter(items[r["id"]]["category"] for r in rs).most_common(3)
        solved = tc["deepseek"] + tc["kimi"]
        exs = "".join(example_card(items[r["id"]], r) for r in pick)
        tws = twins_of_type.get(t, [])
        tw_html = ("<div class='twins'><h4>Training twins <span class='sub'>new tasks with the same trap, new domain and names "
                   f"({len(tws)} written)</span></h4><div class='grid'>"
                   + "".join(twin_card(x, att[x["train_id"]], acc.get(x["train_id"])) for x in tws[:2]) + "</div></div>") if tws else \
                 "<p class='note notwin'>No training twin yet for this type.</p>"
        sections.append(
            f"<section class='type' id='{t}'><header><span class='rk-n big'>{k}</span><div><h3>{esc(TYPES.get(t, ('', t))[1])}</h3>"
            f"<code class='tname'>{esc(t)}</code> <span class='chip g-{groups[t]}'>{esc(groups[t])}</span></div></header>"
            f"<p class='stats'><b>{len(rs)}</b> wrong items ({100 * len(rs) / n_w:.1f}%) · teacher solves {solved} · "
            f"mostly {esc(', '.join(f'{c} {n}' for c, n in cats_n))}</p>"
            f"<div class='meaning'><p>{esc(m)}</p>{f'<p class=fix><b>Correct behaviour:</b> {esc(fix)}</p>' if fix else ''}"
            f"<p class='rule'><b>Detected by:</b> {esc(TYPES.get(t, ('', '', '', ''))[3])}</p></div>"
            f"<h4>BFCL examples</h4><div class='grid'>{exs}</div>{tw_html}</section>")

    gsum = " · ".join(f"<span class='chip g-{g}'>{g}</span> {n}" for g, n in gcount.most_common())
    tcount = collections.Counter(r["teacher"] for r in wrong)
    page = TEMPLATE.replace("{{N_LAB}}", f"{n_lab:,}").replace("{{N_W}}", str(n_w)).replace("{{RANK}}", "".join(rank_rows)) \
        .replace("{{SECTIONS}}", "".join(sections)).replace("{{GROUPS}}", gsum).replace("{{N_TW}}", str(len(tasks))) \
        .replace("{{T_DS}}", str(tcount["deepseek"])).replace("{{T_KM}}", str(tcount["kimi"])) \
        .replace("{{T_PEND}}", str(tcount["kimi_skipped"] + tcount["not_run"])).replace("{{T_FL}}", str(tcount["failed"]))
    OUT.write_text(page)
    print("wrote", OUT.relative_to(ROOT), f"{len(order)} types, {len(tasks)} twins")


TEMPLATE = """<title>BFCL Error Types</title>
<meta name="claude:viewport-fit-sides" content="cover">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500&family=IBM+Plex+Sans:wght@400;500;600&family=Space+Grotesk:wght@500;600&display=swap">
<style>
/* Layout: a ranked index (stacked bars by teacher outcome) on top, then one section per error type with example cards in a 2-column grid. */
:root{--bg:#f6f7f9;--panel:#ffffff;--fg:#1b2230;--muted:#5d6676;--line:#dde1e8;--accent:#2f5bd3;
--bad:#b3261e;--bad-bg:#fbeceb;--ok:#1d7a46;--ok-bg:#e8f5ee;--pend:#8a6a12;--pend-bg:#fbf4e1;
--ds:#2f5bd3;--km:#7b4fd0;--pd:#e3b341;--nr:#c5cad3;--fl:#8b929e;
--g-arguments:#2f5bd3;--g-memory:#7b4fd0;--g-relevance:#c0562b;--g-multi_turn:#1d7a6e;--g-selection:#8a6a12;--g-format:#9c3d74;--g-other:#5d6676;
--f-head:'Space Grotesk',system-ui,sans-serif;--f-body:'IBM Plex Sans',system-ui,sans-serif;--f-mono:'IBM Plex Mono',ui-monospace,Menlo,monospace}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){--bg:#12151b;--panel:#1a1e26;--fg:#e6e9ef;--muted:#9aa3b2;--line:#2c323d;--accent:#7d9cf0;
--bad:#f08b83;--bad-bg:#3a1f1e;--ok:#6fcf97;--ok-bg:#16301f;--pend:#e3c169;--pend-bg:#342b14;--ds:#7d9cf0;--km:#ad8cf0;--pd:#c9a03a;--nr:#4a515d;--fl:#7d8592;
--g-arguments:#7d9cf0;--g-memory:#ad8cf0;--g-relevance:#ec8c62;--g-multi_turn:#5fc4b5;--g-selection:#e3c169;--g-format:#e08cbd;--g-other:#9aa3b2;color-scheme:dark}}
:root[data-theme="dark"]{--bg:#12151b;--panel:#1a1e26;--fg:#e6e9ef;--muted:#9aa3b2;--line:#2c323d;--accent:#7d9cf0;
--bad:#f08b83;--bad-bg:#3a1f1e;--ok:#6fcf97;--ok-bg:#16301f;--pend:#e3c169;--pend-bg:#342b14;--ds:#7d9cf0;--km:#ad8cf0;--pd:#c9a03a;--nr:#4a515d;--fl:#7d8592;
--g-arguments:#7d9cf0;--g-memory:#ad8cf0;--g-relevance:#ec8c62;--g-multi_turn:#5fc4b5;--g-selection:#e3c169;--g-format:#e08cbd;--g-other:#9aa3b2;color-scheme:dark}
body{background:var(--bg);color:var(--fg);font-family:var(--f-body);font-size:15px;line-height:1.5}
.wrap{max-width:1120px;margin:0 auto;padding-block:32px 64px;padding-left:max(16px,env(safe-area-inset-left,0px));padding-right:max(16px,env(safe-area-inset-right,0px))}
h1,h2,h3,h4{font-family:var(--f-head);text-wrap:balance;margin:0}
h1{font-size:2rem;font-weight:600}h2{font-size:1.3rem;margin-top:40px}h3{font-size:1.25rem}h4{font-size:1rem;margin:18px 0 10px}
.lede{color:var(--muted);max-width:72ch;margin:10px 0 0}
code,pre{font-family:var(--f-mono);font-size:.82rem}
.keys{display:flex;flex-wrap:wrap;gap:8px 18px;margin:18px 0 0;color:var(--muted);font-size:.85rem;align-items:center}
.sw{display:inline-block;width:12px;height:12px;border-radius:2px;vertical-align:-1px;margin-right:5px}
.s-ds{background:var(--ds)}.s-km{background:var(--km)}.s-pd{background:var(--pd)}.s-nr{background:var(--nr)}.s-fl{background:var(--fl)}
.rank{margin-top:14px;background:var(--panel);border:1px solid var(--line);border-radius:8px;overflow-x:auto}
.rk{display:grid;grid-template-columns:2.2em minmax(190px,1.5fr) 92px minmax(120px,2fr) 3em 3.6em 2.4em;gap:10px;align-items:center;
padding:7px 14px;border-bottom:1px solid var(--line);color:inherit;text-decoration:none;min-width:640px}
.rk:last-child{border-bottom:0}.rk:hover{background:color-mix(in srgb,var(--accent) 7%,transparent)}.rk:focus-visible{outline:2px solid var(--accent);outline-offset:-2px}
.rk.hd{font-size:.72rem;text-transform:uppercase;letter-spacing:.06em;color:var(--muted);padding-block:9px}
.rk-n{font-family:var(--f-head);color:var(--muted);font-variant-numeric:tabular-nums}
.rk-n.big{font-size:1.6rem;min-width:1.6em}
.rk-name{display:flex;flex-direction:column;min-width:0}.rk-name b{font-weight:500;font-size:.9rem}.rk-name code{color:var(--muted);font-size:.72rem}
.bar{display:flex;height:12px;background:color-mix(in srgb,var(--line) 45%,transparent);border-radius:2px;overflow:hidden}
.seg{display:block;height:100%}
.rk-num,.rk-pct,.rk-tw{font-variant-numeric:tabular-nums;text-align:right;font-size:.88rem}.rk-pct{color:var(--muted)}.rk-tw{color:var(--accent)}
.chip{display:inline-block;font-size:.7rem;padding:1px 7px;border-radius:99px;border:1px solid currentColor;letter-spacing:.03em;white-space:nowrap;justify-self:start}
.g-arguments{color:var(--g-arguments)}.g-memory{color:var(--g-memory)}.g-relevance{color:var(--g-relevance)}.g-multi_turn{color:var(--g-multi_turn)}
.g-selection{color:var(--g-selection)}.g-format{color:var(--g-format)}.g-other{color:var(--g-other)}
.type{margin-top:44px;padding-top:22px;border-top:2px solid var(--line);scroll-margin-top:12px}
.type header{display:flex;gap:14px;align-items:flex-start}.tname{color:var(--muted)}
.stats{color:var(--muted);margin:8px 0 0;font-size:.9rem}
.meaning{max-width:78ch}.meaning p{margin:10px 0 0}.fix{color:var(--ok)}.rule{color:var(--muted);font-size:.85rem}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,440px),1fr));gap:14px}
.ex{background:var(--panel);border:1px solid var(--line);border-radius:8px;padding:14px 16px;min-width:0}
.ex.twin{border-style:dashed;border-color:color-mix(in srgb,var(--accent) 45%,var(--line))}
.ex-head{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin-bottom:6px}
.id{font-weight:500}
.pill{font-size:.72rem;padding:2px 8px;border-radius:99px;background:color-mix(in srgb,var(--line) 60%,transparent);color:var(--muted)}
.pill.ok{background:var(--ok-bg);color:var(--ok)}.pill.bad{background:var(--bad-bg);color:var(--bad)}.pill.pend{background:var(--pend-bg);color:var(--pend)}
.lab{font-size:.68rem;text-transform:uppercase;letter-spacing:.07em;color:var(--muted);margin-top:10px}
.lab.bad{color:var(--bad)}.lab.ok{color:var(--ok)}
.q{margin:2px 0 0}.tools{margin:2px 0 0;font-family:var(--f-mono);font-size:.76rem;color:var(--muted);overflow-wrap:anywhere}
.hint{margin:2px 0 0;font-size:.85rem;overflow-wrap:anywhere}
.code{margin:3px 0 0;padding:8px 10px;border-radius:6px;white-space:pre-wrap;overflow-wrap:anywhere;background:color-mix(in srgb,var(--line) 35%,transparent)}
.code.bad{background:var(--bad-bg)}.code.ok{background:var(--ok-bg)}
.opt{opacity:.62}
.err{margin:2px 0 0;font-size:.82rem;color:var(--muted);overflow-wrap:anywhere}
.note{color:var(--muted);font-size:.82rem;margin:6px 0 0}.notwin{margin-top:14px}
.thought{margin:2px 0 0;font-size:.82rem;font-style:italic;color:var(--muted);overflow-wrap:anywhere}
.two{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,180px),1fr));gap:8px}
.turn+.turn{margin-top:6px;border-top:1px dotted var(--line)}
.sub{font-family:var(--f-body);font-weight:400;color:var(--muted);font-size:.82rem}
.groups{margin-top:10px;color:var(--muted);font-size:.85rem;display:flex;flex-wrap:wrap;gap:6px 12px;align-items:center}
</style>
<div class="wrap">
<h1>BFCL Error Types</h1>
<p class="lede">What the base model (Gemma 4 E2B, bnb-4bit, thinking on, greedy) gets wrong on BFCL V4: {{N_W}} wrong items out of {{N_LAB}} labelled.
Each wrong item has one error type. For each type: what it means, two real BFCL items with the base answer and the expected answer,
whether the teacher (DeepSeek, then Kimi) solves it, and the training twins written for it.</p>
<div class="groups">{{GROUPS}}</div>
<h2>Ranked by frequency</h2>
<div class="keys"><span><i class="sw s-ds"></i>DeepSeek solves ({{T_DS}})</span><span><i class="sw s-km"></i>Kimi solves ({{T_KM}})</span>
<span><i class="sw s-pd"></i>DeepSeek fails, Kimi not run ({{T_PEND}})</span><span><i class="sw s-fl"></i>both fail ({{T_FL}})</span>
<span>Last column: training twins written ({{N_TW}} in all). Click a row for its examples.</span></div>
<div class="rank"><div class="rk hd"><span>#</span><span>error type</span><span>group</span><span>wrong items, by teacher outcome</span><span style="text-align:right">n</span><span style="text-align:right">share</span><span style="text-align:right">twins</span></div>{{RANK}}</div>
{{SECTIONS}}
<p class="note" style="margin-top:40px">Data: <code>data/eval/pool_v0.json</code>, <code>data/train/train_set_v0.json</code>. Rebuild: <code>uv run python -m src.report.error_types_page</code>.
Expected answers show BFCL's accepted values; dimmed arguments are optional (may be left out); <code>a | b</code> means either is accepted.</p>
</div>
"""

if __name__ == "__main__":
    main()
