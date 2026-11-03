"""CaseResult list -> Markdown / HTML report a person can read: summary table, then every case with
question, expected, model output, verdict and the reason. Failures first (most useful), correct cases after."""
import html, collections, datetime

def summary(results):
    by = collections.defaultdict(list)
    for r in results: by[r.category].append(r)
    rows = [(c, len(v), sum(x.correct for x in v), sum(x.latency_s for x in v) / max(len(v), 1)) for c, v in sorted(by.items())]
    n = len(results); k = sum(r.correct for r in results)
    return rows, n, k

def to_markdown(results, title="Evaluation report", max_chars=700):
    rows, n, k = summary(results); model = results[0].model if results else "?"
    L = [f"# {title}", f"*model:* `{model}`  |  *generated:* {datetime.datetime.now():%Y-%m-%d %H:%M}  |  *cases:* {n}  |  **accuracy {k}/{n} = {100*k/max(n,1):.1f}%**", "",
         "| category | cases | correct | accuracy | avg latency (s) |", "|---|---|---|---|---|"]
    L += [f"| {c} | {t} | {ok} | {100*ok/t:.1f}% | {lat:.1f} |" for c, t, ok, lat in rows]
    cut = lambda s: s if len(s) <= max_chars else s[:max_chars] + " ...[truncated]"
    for head, flag in (("Wrong cases", False), ("Correct cases", True)):
        sel = [r for r in results if r.correct == flag]
        L += ["", f"## {head} ({len(sel)})"]
        for r in sel:
            L += ["", f"### {'PASS' if r.correct else 'FAIL'} `{r.id}` ({r.category})", f"**Question:** {cut(r.question)}", "",
                  f"**Expected:** `{cut(r.expected)}`", "", f"**Model output:**", "```", cut(r.output), "```"]
            if r.reason: L.append(f"**Why it failed:** {r.reason}")
    return "\n".join(L)

def to_html(results, title="Evaluation report"):
    rows, n, k = summary(results)
    h = [f"<html><meta charset=utf-8><title>{title}</title><style>body{{font:14px system-ui;max-width:980px;margin:2em auto}}"
         ".p{border-left:4px solid #2a9d4b}.f{border-left:4px solid #d33}.c{padding:6px 12px;margin:10px 0;background:#fafafa}pre{white-space:pre-wrap;background:#eee;padding:6px}"
         f"</style><h1>{title}</h1><p><b>accuracy {k}/{n} = {100*k/max(n,1):.1f}%</b></p><table border=1 cellpadding=4><tr><th>category<th>cases<th>correct<th>acc<th>avg s"]
    h += [f"<tr><td>{c}<td>{t}<td>{ok}<td>{100*ok/t:.1f}%<td>{lat:.1f}" for c, t, ok, lat in rows] + ["</table>"]
    for r in sorted(results, key=lambda r: r.correct):
        e = html.escape
        h.append(f"<div class='c {'p' if r.correct else 'f'}'><b>{'PASS' if r.correct else 'FAIL'}</b> {e(r.id)} <i>({e(r.category)})</i><br><b>Q:</b> {e(r.question)}<br>"
                 f"<b>Expected:</b> <code>{e(r.expected)}</code><br><b>Output:</b><pre>{e(r.output)}</pre>" + (f"<b>Why:</b> {e(r.reason)}" if r.reason else "") + "</div>")
    return "\n".join(h)
