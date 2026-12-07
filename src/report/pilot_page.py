"""docs/pages/2026-11-22_pilot_training_set.html from data/train/pilot_<n>/{report.json, sft_call.jsonl, sft_think.jsonl} + composition.

  uv run python -m src.traingen report --n 200 && uv run python src/report/pilot_page.py 200
"""
import html, json, pathlib, sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
TYPE_NAME = {"A": "Call is the answer", "B": "No call (abstain)", "C": "Multi-turn, executed", "D": "Memory"}
CATS = {"A": ["simple_python", "multiple", "parallel", "parallel_multiple", "live_simple", "live_multiple", "live_parallel", "live_parallel_multiple"],
        "B": ["irrelevance", "live_irrelevance", "live_relevance"], "C": ["multi_turn_base"], "D": ["memory_kv"]}
OLD_PLAN = {"A": 480, "B": 120, "C": 250, "D": 150}
e = lambda s: html.escape(str(s))


def pct(x): return f"{100 * x:.1f}%"


def msg_html(m, think):
    role = m["role"]; c = m["content"]
    if role == "system":
        body = e(c[:420]) + ("<span class='cut'> … (" + f"{len(c):,}" + " chars: BFCL prompt-mode instructions + function JSON)</span>" if len(c) > 420 else "")
        return f"<div class='msg sys'><span>system</span>{body}</div>"
    if role == "user":
        tool = c.startswith("[{'role': 'tool'")
        cls, lab = ("tool", "user · tool results") if tool else ("usr", "user")
        cc = c if len(c) < 700 else c[:700] + " …"
        return f"<div class='msg {cls}'><span>{lab}</span>{e(cc)}</div>"
    out = ""
    if think and m.get("reasoning"):
        out += f"<div class='msg thk'><span>thought (think variant)</span>{e(m['reasoning'])}</div>"
    cc = c if len(c) < 900 else c[:900] + " …"
    return out + f"<div class='msg ast'><span>assistant · loss</span>{e(cc)}</div>"


def pick_samples(call, think):
    """One short, typical row per type (and per memory slot type R/W)."""
    want = [("A", "parallel_multiple"), ("A", "parallel"), ("B", "irrelevance"), ("C", "multi_turn_base"), ("D", "R"), ("D", "W")]
    out = []
    for t, k in want:
        cands = [r for r in call.values() if r["type"] == t and (r["category"] == k or (t == "D" and r["id"].startswith(f"memory_kv_{k.lower()}")))]
        if t == "D": cands = [r for r in call.values() if r["type"] == "D" and r["id"].split("_")[2][0] == k.lower()]
        if not cands: continue
        cands.sort(key=lambda r: len(r["text"]))
        r = cands[len(cands) // 3]
        out.append((t, k, r, think[r["id"]]))
    return out


def build(n):
    d = ROOT / "data/train" / f"pilot_{n}"
    R = json.load(open(d / "report.json")); comp = json.load(open(ROOT / "data/archive/train/composition.json"))
    P, F = comp[f"pilot_{n}"], comp["full_1000"]
    call = {json.loads(l)["id"]: json.loads(l) for l in open(d / "sft_call.jsonl")}
    think = {json.loads(l)["id"]: json.loads(l) for l in open(d / "sft_think.jsonl")}
    acc_type = R["composition"]["actual_per_type"]; acc_cat = R["composition"]["actual_per_category"]

    # ---------------- ratio table
    rows = []
    for t in "ABCD":
        rows.append(f"<tr class='tr-{t}'><td><b>{t}</b> · {TYPE_NAME[t]}</td><td class='num'>{P['wrong_per_type'][t]}</td>"
                    f"<td class='num'>{pct(P['share_wrong'][t])}</td><td class='num muted'>{OLD_PLAN[t]} <small>({OLD_PLAN[t] / 10:.0f}%)</small></td>"
                    f"<td class='num'><b>{F['per_type'][t]}</b></td><td class='num'><b>{P['per_type'][t]}</b></td><td class='num'>{acc_type.get(t, 0)}</td></tr>")
    rows.append(f"<tr class='tot'><td>Total</td><td class='num'>{P['wrong_total']}</td><td class='num'>100%</td><td class='num muted'>1,000</td>"
                f"<td class='num'>1,000</td><td class='num'>{n}</td><td class='num'>{R['accepted']}</td></tr>")
    ratio_tbl = "".join(rows)

    # bars: wrong share vs old plan vs new
    def bar(shares, label):
        segs = "".join(f"<i class='seg s{t}' style='width:{100 * shares[t]:.2f}%' title='{t}: {pct(shares[t])}'><b>{t} {100 * shares[t]:.0f}%</b></i>" for t in "ABCD")
        return f"<div class='bl'><span>{label}</span><div class='stack'>{segs}</div></div>"
    bars = (bar(P["share_wrong"], "702 wrong test cases") + bar({t: OLD_PLAN[t] / 1000 for t in "ABCD"}, "Old 1,000 plan (11-18)")
            + bar({t: F["per_type"][t] / 1000 for t in "ABCD"}, "New 1,000 (same ratio)") + bar({t: P["per_type"][t] / n for t in "ABCD"}, f"Pilot {n}"))

    cat_rows = []
    for t in "ABCD":
        for c in CATS[t]:
            cat_rows.append(f"<tr><td><span class='tg t{t}'>{t}</span> <code>{c}</code></td><td class='num'>{P['wrong_per_category'][c]}</td>"
                            f"<td class='num'>{F['per_category'][c]}</td><td class='num'>{P['per_category'][c]}</td><td class='num'>{acc_cat.get(c, 0)}</td></tr>")
    ms = P["memory_split"]; am = R["composition"]["actual_memory"]
    mem_split = " · ".join(f"{k.replace('_', ' ')} {am.get(k, 0)}/{v}" for k, v in ms.items())

    # ---------------- funnel
    Fn = R["funnel"]; st = Fn["by_status"]
    funnel = (f"<div class='stat'><b>{Fn['tasks_written']}</b><span>tasks written by the teacher</span></div>"
              f"<div class='stat'><b>{st.get('leak', 0)}</b><span>dropped by the leak check</span></div>"
              f"<div class='stat'><b>{st.get('invalid', 0)}</b><span>multi-turn gold paths that failed to execute</span></div>"
              f"<div class='stat'><b>{Fn['rollouts']}</b><span>rollouts through BFCL's loop ({Fn['rollouts_passed']} passed)</span></div>"
              f"<div class='stat'><b>{st.get('retired', 0)}</b><span>tasks retired after 2 failed rollouts</span></div>")
    passrate = " · ".join(f"{t} {pct(v)}" for t, v in Fn["pass_rate_by_type"].items())

    # ---------------- overlap
    O = R["overlap"]
    hist = O["tfidf_hist_0.1_bins"]; hmax = max(hist.values()) if hist else 1
    hbars = "".join(f"<div class='hb'><i style='height:{100 * hist.get(f'{k / 10:.1f}', 0) / hmax:.1f}%'></i><span>{k / 10:.1f}</span><em>{hist.get(f'{k / 10:.1f}', 0)}</em></div>" for k in range(0, 7))
    pairs = "".join(f"<tr><td class='num'>{p['sim']:.2f}</td><td><code>{e(p['id'])}</code><div class='small'>{e(p['train'])}</div></td><td class='small'>{e(p['nearest_bfcl'])}</td></tr>" for p in O["most_similar_pairs"][:5])
    leak_build = ", ".join(f"{k} {v}" for k, v in O["leak_reasons_at_build"].items()) or "none"

    # ---------------- relevance
    Rel = R["relevance"]; shp = Rel["single_turn_shape"]
    rel_rows = "".join(f"<tr><td><code>{c}</code></td><td class='num'>{v['train_n']}</td>"
                       + "".join(f"<td class='num'>{v[k + '_train']}<small> / {v[k + '_test']}</small></td>" for k in ("n_funcs", "n_calls", "params_per_func", "words"))
                       + "</tr>" for c, v in shp.items())
    nn = Rel["single_turn_nearest_test_item"]
    nn_type = nn.get("type_same", 0) / max(1, nn.get("type_same", 0) + nn.get("type_diff", 0))
    nn_cat = nn.get("cat_same", 0) / max(1, nn.get("cat_same", 0) + nn.get("cat_diff", 0))
    mt = Rel["multi_turn"]; mem = Rel["memory"]
    combos = ", ".join(f"{k} {v}" for k, v in sorted(mt["env_combos"].items(), key=lambda x: -x[1]))

    # ---------------- tokens
    T = R["tokens"]
    tok_rows = "".join(f"<tr><td><b>{t}</b> · {TYPE_NAME[t]}</td><td class='num'>{T['call'][t]['rows']}</td>"
                       f"<td class='num'>{T['call'][t]['p50']:,}</td><td class='num'>{T['call'][t]['p95']:,}</td><td class='num'>{T['call'][t]['max']:,}</td>"
                       f"<td class='num'>{T['think'][t]['p50']:,}</td><td class='num'>{T['think'][t]['max']:,}</td></tr>" for t in "ABCD" if t in T["call"])
    tot_call = sum(v["sum"] for v in T["call"].values()); tot_think = sum(v["sum"] for v in T["think"].values())
    maxC = T["call"].get("C", {}).get("max", 0); maxD = T["call"].get("D", {}).get("max", 0); maxAB = max(T["call"].get(t, {}).get("max", 0) for t in "AB")
    maxCt = T["think"].get("C", {}).get("max", 0)

    # ---------------- samples
    samples = pick_samples(call, think); tabs = []; panes = []
    for i, (t, k, rc, rt) in enumerate(samples):
        lab = {"parallel_multiple": "parallel_multiple", "parallel": "parallel", "irrelevance": "irrelevance", "multi_turn_base": "multi-turn", "R": "memory read", "W": "memory write"}[k]
        tabs.append(f"<button class='tab' role='tab' id='st{i}' aria-controls='sp{i}' aria-selected='{str(i == 0).lower()}' type='button'><span class='tk t{t}'>{t}</span>{lab}<small>{e(rc['id'])}</small></button>")
        body_c = "".join(msg_html(m, False) for m in rc["messages"])
        body_t = "".join(msg_html(m, True) for m in rt["messages"])
        panes.append(f"<div class='panel' role='tabpanel' id='sp{i}' aria-labelledby='st{i}' {'hidden' if i else ''}>"
                     f"<div class='two'><div class='card'><h3>call variant <small>thinking off, as at test</small></h3><div class='row-msgs'>{body_c}</div></div>"
                     f"<div class='card'><h3>think variant <small>same calls, thought before each step</small></h3><div class='row-msgs'>{body_t}</div></div></div>"
                     f"<details><summary>Rendered Gemma 4 text of the think row ({len(rt['text']):,} chars)</summary><pre>{e(rt['text'][-2500:])}</pre></details></div>")

    tpl = (ROOT / "src/report/pilot_page_template.html").read_text()
    vals = {
        "N": str(n), "ROWS": str(R["accepted"]), "COST": f"${(R['cost'].get('build_usd') or 0):.2f}", "CALLS": f"{R['cost'].get('calls') or 0:,}",
        "RATIO_TBL": ratio_tbl, "BARS": bars, "CAT_ROWS": "".join(cat_rows), "MEM_SPLIT": mem_split,
        "FUNNEL": funnel, "PASSRATE": passrate, "FIRST_ACC": str(Fn["first_attempt_accepts"]),
        "OV_RULES": str(sum(O["rules_fired_on_accepted"].values())), "OV_CHECKED": str(O["rows_checked"]), "TFIDF_MAX": f"{O['tfidf_max']:.2f}",
        "TFIDF_P50": f"{O['tfidf_p50']:.2f}", "HIST": hbars, "PAIRS": pairs, "LEAK_BUILD": leak_build, "LEAK_N": str(O["dropped_as_leak_at_build"]),
        "REL_ROWS": rel_rows, "NN_TYPE": pct(nn_type), "NN_CAT": pct(nn_cat),
        "MT_TURNS": f"{mt['turns_train_median']} / {mt['turns_test_median']}", "MT_CALLS": f"{mt['gold_calls_per_turn_train_median']} / {mt['gold_calls_per_turn_test_median']}",
        "MT_STEPS": str(mt["model_steps_per_turn_train_median"]), "MT_COMBOS": combos, "MT_N": str(mt["train_tasks"]),
        "MEM_ROWS": str(mem["rows"]), "MEM_PERSONAS": str(mem["personas"]), "MEM_SCEN": ", ".join(f"{k} {v}" for k, v in mem["scenarios"].items()),
        "MEM_READ": f"{mem['read_rows_with_tool_call_before_answer']} of {mem['read_rows']}",
        "TOK_ROWS": tok_rows, "TOK_CALL": f"{tot_call:,}", "TOK_THINK": f"{tot_think:,}", "MAX_C": f"{maxC:,}", "MAX_D": f"{maxD:,}", "MAX_AB": f"{maxAB:,}", "MAX_CT": f"{maxCt:,}",
        "THOUGHT": f"{R['thought_words']['p50']} words median, p95 {R['thought_words']['p95']}",
        "TABS": "".join(tabs), "PANES": "".join(panes),
    }
    for k, v in vals.items(): tpl = tpl.replace("{{" + k + "}}", v)
    assert "{{" not in tpl, tpl[tpl.index("{{"):tpl.index("{{") + 40]
    out = ROOT / "docs/pages/2026-11-22_pilot_training_set.html"; out.write_text(tpl); print(out)


if __name__ == "__main__":
    build(int(sys.argv[1]) if len(sys.argv) > 1 else 200)
