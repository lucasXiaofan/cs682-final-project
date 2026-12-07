"""docs/pages/2026-11-22_pilot_v2_training_set.html from data/train/pilot_200_v2/ + data/train/tasks_v2/.

  uv run python -m src.traingen.run_v2 render && uv run python -c "from src.traingen.report import report; import pathlib; report(200, pathlib.Path('data/train/pilot_200_v2'))" \
    && uv run python src/report/pilot_v2_page.py
"""
import collections, html, json, pathlib

ROOT = pathlib.Path(__file__).resolve().parents[2]
D = ROOT / "data/train/pilot_200_v2"
TV = ROOT / "data/archive/train/tasks_v2"
TYPE_NAME = {"A": "Call is the answer", "B": "No call (abstain)", "C": "Multi-turn, executed", "D": "Memory"}
CATS = {"A": ["simple_python", "multiple", "parallel", "parallel_multiple", "live_simple", "live_multiple", "live_parallel", "live_parallel_multiple"],
        "B": ["irrelevance", "live_irrelevance"], "C": ["multi_turn_base"], "D": ["memory_kv"]}
e = lambda s: html.escape(str(s))


def jl(p): return [json.loads(l) for l in open(p) if l.strip()]


def pct(x): return f"{100 * x:.0f}%"


def short_msgs(conv, keep_thought):
    out = []
    for m in conv:
        if m["role"] == "system": continue
        c = m["content"]
        out.append({"r": "tool" if m["role"] == "user" and c.startswith("[{'role': 'tool'") else m["role"],
                    "c": c if len(c) < 1600 else c[:1600] + " …",
                    **({"t": (m.get("reasoning_short") or m.get("reasoning") or "")[:1200]} if keep_thought and m["role"] == "assistant" else {})})
    return out


def task_view(a, att):
    t = a["task"]; typ = a["type"]
    v = {"id": a["id"], "type": typ, "cat": a["category"], "slot": a["slot"], "teacher": a["teacher"], "attempt": a["attempt"],
         "tries": [{"m": x["teacher"], "ok": x["valid"], "why": x["why"][:220]} for x in att]}
    if typ in "AB":
        v["ask"] = t["query"]; v["funcs"] = [f["name"] for f in t["functions"]]
        v["gold"] = json.dumps(t.get("gold"), ensure_ascii=False) if typ == "A" else t.get("why_no_tool", "")
    elif typ == "C":
        v["ask"] = " ⏵ ".join(t["turns"]); v["funcs"] = t["classes"]; v["gold"] = " ⏵ ".join("; ".join(g) for g in t["gold"])
    else:
        ep = t["episode"]; v["funcs"] = [t["persona"], t["scenario"]]
        if ep["kind"] == "R":
            v["ask"] = ep["question"]; v["gold"] = "answer: " + " | ".join(ep["aliases"]) + (f"  (stored in {ep['where']})" if ep["where"] != "none" else "  (never stated: must search, then say I do not know)")
        else:
            v["ask"] = " ⏵ ".join(ep["turns"]); v["gold"] = "must store: " + "; ".join(f"{f['key']} = {f['answer']}" for f in ep["due"])
    v["conv"] = short_msgs(a["conversation"], True)
    return v


def build():
    R = json.load(open(D / "report.json")); comp = json.load(open(ROOT / "data/archive/train/composition.json"))
    P = comp["pilot_200"]; Tm = R["teachers"]
    acc = jl(D / "accepted.jsonl"); att = jl(D / "attempts.jsonl")
    byid = collections.defaultdict(list)
    for x in att: byid[x["task_id"]].append(x)
    think = {r["id"]: r for r in jl(D / "sft_think.jsonl")}
    for a in acc:   # use the compressed thought that went into the training row
        th = [m for m in think[a["id"]]["messages"] if m["role"] == "assistant"]
        k = 0
        for m in a["conversation"]:
            if m["role"] == "assistant":
                m["reasoning_short"] = th[k].get("reasoning", ""); k += 1
    views = [task_view(a, byid[a["id"]]) for a in acc]
    order = {c: i for i, c in enumerate(sum(CATS.values(), []))}
    views.sort(key=lambda v: (v["type"], order.get(v["cat"], 99), v["id"]))

    # composition table
    ac = R["composition"]["actual_per_category"]; at = R["composition"]["actual_per_type"]
    comp_rows = []
    for t in "ABCD":
        cells = " ".join(f"<span class='cc'><code>{c}</code> {ac.get(c, 0)}/{P['per_category'][c]}</span>" for c in CATS[t] if P["per_category"].get(c))
        if t == "D":
            am = R["composition"]["actual_memory"]
            cells = " ".join(f"<span class='cc'>{k.replace('_', ' ')} {am.get(k, 0)}/{n}</span>" for k, n in P["memory_split"].items())
        tm = Tm["accepted_by_type_teacher"].get(t, {})
        comp_rows.append(f"<tr><td><span class='tk t{t}'>{t}</span> {TYPE_NAME[t]}</td><td class='num'>{P['wrong_per_type'][t]}</td>"
                         f"<td class='num'>{pct(P['share_wrong'][t])}</td><td class='num'><b>{at.get(t, 0)}</b>/{P['per_type'][t]}</td>"
                         f"<td class='num'>{tm.get('deepseek', 0)}</td><td class='num'>{tm.get('kimi', 0)}</td><td class='cats'>{cells}</td></tr>")

    # pass-rate bars per type and teacher
    pr = Tm["pass_rate_by_type_teacher"]
    rollouts_t = {t: {m: sum(1 for x in att if x["type"] == t and x["teacher"] == m) for m in ("deepseek", "kimi")} for t in "ABCD"}
    bars = ""
    for t in "ABCD":
        for m in ("deepseek", "kimi"):
            n = rollouts_t[t][m]; r = pr[t][m]
            label = f"{pct(r)} of {n}" if n else "not needed"
            bars += (f"<div class='pb'><span class='pl'><span class='tk t{t}'>{t}</span> {m}</span>"
                     f"<span class='track'><i class='fill {m}' style='width:{100 * r if n else 0:.1f}%'></i></span><span class='pv'>{label}</span></div>")
    att_idx = Tm["accepted_attempt_index"]
    idx_cells = "".join(f"<div class='ai {'k' if int(k) >= 3 else 'd'}'><b>{att_idx.get(str(k), att_idx.get(k, 0))}</b><span>{'DeepSeek' if k < 3 else 'Kimi'} try {k % 3 + 1}</span></div>" for k in range(6))
    kimi_rows = "".join(f"<tr><td><code>{e(i)}</code></td><td class='small'>{e(' · '.join(sorted(set(w[:90] for w in ws))))}</td></tr>"
                        for i, ws in sorted(Tm["deepseek_failure_reasons_on_kimi_tasks"].items()))
    hard = Tm["hard_unsolved"]

    # overlap / relevance
    O = R["overlap"]; Rel = R["relevance"]; shp = Rel["single_turn_shape"]
    rel_rows = "".join(f"<tr><td><code>{c}</code></td><td class='num'>{v['train_n']}</td>"
                       + "".join(f"<td class='num'>{v[k + '_train']}<small> / {v[k + '_test']}</small></td>" for k in ("n_funcs", "n_calls", "params_per_func", "words"))
                       + "</tr>" for c, v in shp.items())
    nn = Rel["single_turn_nearest_test_item"]
    mt = Rel["multi_turn"]; mem = Rel["memory"]
    Tk = R["tokens"]
    tok_rows = "".join(f"<tr><td><span class='tk t{t}'>{t}</span> {TYPE_NAME[t]}</td><td class='num'>{Tk['call'][t]['p50']:,}</td><td class='num'>{Tk['call'][t]['max']:,}</td>"
                       f"<td class='num'>{Tk['think'][t]['p50']:,}</td><td class='num'>{Tk['think'][t]['max']:,}</td></tr>" for t in "ABCD" if t in Tk["call"])
    max_all = max(v["max"] for vv in Tk.values() for v in vv.values())
    by_model = {}
    for c in jl(D / "costs.jsonl"):
        for m, v in (c.get("by_model") or {}).items():
            b = by_model.setdefault(m, {"usd": 0.0, "calls": 0}); b["usd"] += v["usd"]; b["calls"] += v["calls"]
    val = json.load(open(TV / "validation.json"))

    vals = {
        "N_ACC": str(R["accepted"]), "N_DS": str(Tm["accepted_by_teacher"].get("deepseek", 0)), "N_KIMI": str(Tm["accepted_by_teacher"].get("kimi", 0)),
        "N_HARD": str(len(hard)), "COST": f"${R['cost']['build_usd']:.2f}", "CALLS": f"{R['cost']['calls']:,}",
        "COST_DS": f"${by_model.get('deepseek', {}).get('usd', 0):.2f}", "COST_KIMI": f"${by_model.get('kimi', {}).get('usd', 0):.2f}",
        "ROLLOUTS": str(R["funnel"]["rollouts"]), "COMP_ROWS": "".join(comp_rows), "BARS": bars, "IDX": idx_cells,
        "KIMI_ROWS": kimi_rows or "<tr><td colspan='2'>No task needed Kimi.</td></tr>",
        "HARD": ("None. Every task has a passing trajectory." if not hard else ", ".join(f"<code>{e(h)}</code>" for h in hard)),
        "OV_RULES": str(sum(O["rules_fired_on_accepted"].values())), "TFIDF_MAX": f"{O['tfidf_max']:.2f}", "TFIDF_P50": f"{O['tfidf_p50']:.2f}",
        "REL_ROWS": rel_rows, "NN_TYPE": f"{nn.get('type_same', 0)}/{nn.get('type_same', 0) + nn.get('type_diff', 0)}",
        "NN_CAT": f"{nn.get('cat_same', 0)}/{nn.get('cat_same', 0) + nn.get('cat_diff', 0)}",
        "MT_TURNS": f"{mt['turns_train_median']} / {mt['turns_test_median']}", "MT_CALLS": f"{mt['gold_calls_per_turn_train_median']} / {mt['gold_calls_per_turn_test_median']}",
        "MEM_READ": f"{mem['read_rows_with_tool_call_before_answer']} of {mem['read_rows']}", "MEM_PERSONAS": str(mem["personas"]),
        "TOK_ROWS": tok_rows, "MAX_ALL": f"{max_all:,}",
        "THOUGHT": f"{R['thought_words']['p50']} words (p95 {R['thought_words']['p95']})",
        "VAL_N": str(sum(int(v.split('/')[0]) for k, v in val["counts"].items() if isinstance(v, str)) + sum(int(x.split('/')[0]) for x in val["counts"].get("memory_kv", {}).values())),
        "DATA": json.dumps(views, ensure_ascii=False).replace("</", "<\\/"),
    }
    tpl = (ROOT / "src/report/pilot_v2_page_template.html").read_text()
    for k, v in vals.items(): tpl = tpl.replace("{{" + k + "}}", v)
    assert "{{" not in tpl, tpl[tpl.index("{{"):tpl.index("{{") + 40]
    out = ROOT / "docs/pages/2026-11-22_pilot_v2_training_set.html"; out.write_text(tpl); print(out, f"{len(tpl) / 1e6:.2f} MB")


if __name__ == "__main__":
    build()
