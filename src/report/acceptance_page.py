"""Stable acceptance entry for the base-model run: docs/pages/base_model_acceptance.html (+ .json with the same numbers).

    python3 -m src.report.acceptance_page            # defaults below; stdlib only, no model server needed

Every number on the page is recomputed here from the RAW BFCL result/score files (src/bench/acceptance.py), not
copied from labels_summary.json or an earlier page. The first screen answers only: did the run finish, accuracy,
failures/missing, the final test set and whether it meets the 70/30 rule. Details and history come after.
"""
import argparse, html, json, pathlib, time
from src.bench import acceptance as acc

E = html.escape
ROOT = pathlib.Path(__file__).resolve().parents[2]
REPRO = [
    ("独立重算 + 校验 + 重建本页（不调用模型，几秒）", "python3 -m src.report.acceptance_page"),
    ("重建 70/30 测试集（已存在则拒绝覆盖）", "python3 -m src.scripts.build_test_set select-ratio"),
    ("从头重跑全部 2,123 题（需本机 Unsloth Studio，约 1 小时；结果已齐全，不需要）", "uv run python -m src.scripts.build_test_set run"),
]


def rel(p, out_dir):
    import os
    return os.path.relpath(ROOT / p, out_dir)


def build(run, data, ids, out):
    run, data, ids, out = (ROOT / p for p in (run, data, ids, out)); od = out.parent
    audit = acc.audit_run(run, data); t = audit["total"]; cfg = audit["run_config"]
    doc = json.load(open(ids)); checks = acc.validate_set(doc, audit, data)
    flat = [e for c in acc.ORDER for e in doc["ids"].get(c, [])]
    sw = sum(e["label"] == "wrong" for e in flat); sn = len(flat); sr = sn - sw
    set_ok = all(ok for _, ok, _ in checks)
    accepted = t["run_complete"] and set_ok
    # old frozen set, re-measured with THIS run's labels (for the change log)
    old_p = ROOT / "data/archive/eval_sets/eval_ids_v4_1003.json"; old = None
    if old_p.exists():
        od_ = json.load(open(old_p)); verdict = {it["id"]: it["correct"] for it in audit["items"]}
        of = [e for v in od_["ids"].values() for e in v]
        kv = lambda i: i.replace("memory_", "memory_kv_", 1) if i.startswith("memory_") else i
        old = {"n": len(of), "wrong_own_label": sum(e["label"] == "wrong" for e in of),
               "wrong_this_run": sum(not verdict[kv(e["id"])] for e in of)}

    summary = {"generated": time.strftime("%Y-%m-%d %H:%M"), "accepted": accepted,
               "model": {"id": cfg.get("model_id"), "quant": "UD-Q4_K_XL (QAT GGUF)", "server": "Unsloth Studio / llama-server, Mac",
                         "mode": cfg.get("mode"), "bfcl_eval": cfg.get("bfcl_eval"), "started": cfg.get("started")},
               "run": t, "per_category": audit["per_category"], "problems": audit["problems"],
               "test_set": {"file": str(ids.relative_to(ROOT)), "sha256": acc.sha256(ids), "total": sn, "wrong": sw, "right": sr,
                            "wrong_pct": sw / sn, "checks": [{"check": c, "ok": ok, "detail": d} for c, ok, d in checks]},
               "old_set_1003": old}
    out.with_suffix(".json").write_text(json.dumps(summary, indent=1, ensure_ascii=False))

    pill = lambda ok: f'<span class="pill {"pass" if ok else "fail"}">{"通过" if ok else "未通过"}</span>'
    raw_dir = rel(run / "raw", od)
    H = []; w = H.append
    w(f"""<!doctype html><meta charset="utf-8"><title>CS682 base model 验收</title>
<style>
:root{{--bg:#fbfaf7;--card:#fff;--text:#1d1d1b;--muted:#5f5d57;--border:#e2dfd7;--good:#2e7d4f;--good-soft:#e5f3ea;--bad:#b23b3b;--bad-soft:#f8e5e5;--accent:#2f6db5;--code:#f5f3ee}}
@media (prefers-color-scheme:dark){{:root{{--bg:#16171a;--card:#1e2024;--text:#e7e6e3;--muted:#a3a19b;--border:#33363c;--good:#73c493;--good-soft:#1b3326;--bad:#e88b8b;--bad-soft:#3d2323;--accent:#7fb0ea;--code:#1a1c20;color-scheme:dark}}}}
body{{margin:0;background:var(--bg);color:var(--text);font:16px/1.55 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,"PingFang SC",sans-serif;padding:0 16px}}
main{{max-width:960px;margin:0 auto;padding:32px 0 80px}}h1{{font-size:1.6rem;margin:0 0 4px}}h2{{font-size:1.2rem;margin:40px 0 10px;padding-top:10px;border-top:1px solid var(--border)}}
.sub,.muted{{color:var(--muted)}}a{{color:var(--accent)}}code,pre{{font-family:ui-monospace,Menlo,monospace;font-size:.86em;background:var(--code);border:1px solid var(--border);border-radius:4px;padding:1px 5px}}
pre{{padding:8px 10px;white-space:pre-wrap}}
.verdict{{font-size:1.25rem;font-weight:700;padding:14px 18px;border-radius:10px;margin:16px 0}}.verdict.ok{{background:var(--good-soft);color:var(--good)}}.verdict.no{{background:var(--bad-soft);color:var(--bad)}}
table{{border-collapse:collapse;width:100%;background:var(--card);border:1px solid var(--border);border-radius:8px;font-size:.93rem}}th,td{{padding:7px 10px;border-bottom:1px solid var(--border);text-align:left}}
th{{font-weight:600}}td.n,th.n{{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}}.big td{{font-size:1.05rem}}.big td.n{{font-weight:700}}
.pill{{font-size:.78rem;font-weight:600;padding:1px 8px;border-radius:999px}}.pass{{background:var(--good-soft);color:var(--good)}}.fail{{background:var(--bad-soft);color:var(--bad)}}
</style><main>
<h1>CS682 base model 跑题 + 70/30 测试集：验收</h1>
<p class="sub">由 <code>src/report/acceptance_page.py</code> 生成于 {summary['generated']}；所有数字都从原始 BFCL 逐题结果/判分文件重新计算。机器可读版本：<a href="{out.with_suffix('.json').name}">{out.with_suffix('.json').name}</a></p>
<div class="verdict {'ok' if accepted else 'no'}">{'✅ 满足验收' if accepted else '❌ 未满足验收'}：{'全部跑完' if t['run_complete'] else '未跑完/有问题'}，测试集 {sw} 错 / {sr} 对</div>
<table class="big">
<tr><td>完成状态</td><td class="n">{'已跑完' if t['run_complete'] else '未完成'}</td></tr>
<tr><td>完成数 / 总数</td><td class="n">{t['done']:,} / {t['candidates']:,}</td></tr>
<tr><td>正确数</td><td class="n">{t['right']:,}</td></tr>
<tr><td>错误数</td><td class="n">{t['wrong']:,}</td></tr>
<tr><td>正确率（正确 ÷ {t['candidates']:,}）</td><td class="n">{t['accuracy']:.2%}</td></tr>
<tr><td>推理失败（服务/harness 报错）</td><td class="n">{t['inference_errors']}</td></tr>
<tr><td>未完成 / 缺失</td><td class="n">{t['missing']}</td></tr>
<tr><td>最终测试集总量</td><td class="n">{sn:,}</td></tr>
<tr><td>其中 错题 / 对题</td><td class="n">{sw} / {sr}（{sw / sn:.2%} / {sr / sn:.2%}）</td></tr>
<tr><td>是否满足验收</td><td class="n">{pill(accepted)}</td></tr>
</table>
<p class="muted">模型：<code>{E(str(cfg.get('model_id')))}</code> UD-Q4_K_XL，{E(str(cfg.get('mode')))}，bfcl-eval {E(str(cfg.get('bfcl_eval')))}，运行开始 {E(str(cfg.get('started')))}。
1,003 × 70% = 702.1，取最近整数 702 错 + 301 对，所以是 69.99% / 30.01%，不是精确的 70/30。</p>

<h2>证据与链接</h2>
<ul>
<li>测试集 ID 清单：<a href="{rel(ids, od)}">{E(str(ids.relative_to(ROOT)))}</a>（sha256 <code>{summary['test_set']['sha256'][:16]}…</code>）</li>
<li>原始逐题输出（每类一个文件）：<a href="{raw_dir}/result/{acc.BFCL_NAME}/">{E(str((run / 'raw/result').relative_to(ROOT)))}/</a></li>
<li>官方 checker 判分（每类错题清单 + 准确率表头）：<a href="{raw_dir}/score/{acc.BFCL_NAME}/">{E(str((run / 'raw/score').relative_to(ROOT)))}/</a></li>
<li>逐题标签：<a href="{rel(run / 'labels.jsonl', od)}">labels.jsonl</a>，运行配置：<a href="{rel(run / 'run_config.json', od)}">run_config.json</a>，运行日志：<a href="{rel(run / 'progress.log', od)}">progress.log</a></li>
<li>任务/验收模板（以后给 agent 派活用）：<a href="../notes/agent_task_template.md">agent_task_template.md</a></li>
<li>详细报告（耗时、每类示例、训练数据计划）：<a href="2026-11-16_test_set_walkthrough.html">2026-11-16_test_set_walkthrough.html</a>（注意：其中的 1,003 题集是旧规则，见下文）</li>
</ul>
<p class="muted"><code>data/results/</code> 在 .gitignore 里，原始输出只在这台机器上。</p>
<h3>复现 / 验证命令</h3>""")
    for d, c in REPRO: w(f"<p>{E(d)}</p><pre>{E(c)}</pre>")

    w("<h2>测试集校验</h2><table><tr><th>检查</th><th>结果</th><th>细节</th></tr>")
    run_checks = [("全部候选题都有输出和判分", t["missing"] == 0 and t["done"] == t["candidates"], f"{t['done']}/{t['candidates']}，缺失 {t['missing']}"),
                  ("没有推理失败", t["inference_errors"] == 0 and t["prereq_inference_errors"] == 0, f"题目 {t['inference_errors']}，prerequisite {t['prereq_inference_errors']}"),
                  ("labels.jsonl 与原始判分一致", t.get("labels_jsonl_mismatches") == 0, f"不一致 {t.get('labels_jsonl_mismatches')}"),
                  ("原始文件无重复/越界 ID", not audit["problems"], "; ".join(audit["problems"]) or "无")]
    for c, ok, d in run_checks + checks: w(f"<tr><td>{E(c)}</td><td>{pill(ok)}</td><td>{E(str(d))}</td></tr>")
    w("</table>")

    w("""<h2>任务约定（本次验收口径）</h2><ul>
<li><b>目标</b>：指定 base model 跑完全部候选题，算真实正确率，再从这个模型自己的判分里抽 70% 错 / 30% 对 的测试集。</li>
<li><b>候选范围（分母）</b>：<code>data/kaggle_test_candidates/out</code> 的全部 2,123 题 = 单轮 1,868 + multi_turn_base 100 + memory_kv 155。memory 的 37 个 prerequisite session 只是前置对话，会被重放，但<b>不是题目，不计入分母，也不进测试集</b>。</li>
<li><b>判分</b>：官方 bfcl-eval 2026.3.23 checker；出现在该类 score 文件失败清单里 = 错。模型输出无法解析（decoder_failed、空回复等）算模型答错，不算推理失败。</li>
<li><b>推理失败 / 未完成</b>：结果里是 <code>Error during inference</code> = 推理失败；候选题没有结果行或没有 score 文件 = 未完成。两者都必须为 0 才算跑完；不从分母里剔除。</li>
<li><b>测试集</b>：沿用已有规模 1,003；错题 = round(0.7×1,003) = 702，对题 = 301。multi_turn_base 和 memory_kv 整类保留（用本次模型的标签），剩余配额按各单轮类别的错/对题数量比例分配（最大余数法），类内用固定种子 <code>random.Random("0:&lt;类别&gt;:&lt;标签&gt;")</code> 抽。</li>
<li><b>隔离</b>：测试集不得包含训练 seed pool（1,623 题）或被排除的 100 道 multi_turn_base。</li></ul>""")

    w("<h2>各类别明细（来自原始判分文件）</h2><table><tr><th>类别</th><th class=n>题数</th><th class=n>对</th><th class=n>错</th><th class=n>正确率</th><th class=n>推理失败</th><th class=n>缺失</th><th class=n>进测试集 错/对</th></tr>")
    for c in acc.ORDER:
        v = audit["per_category"][c]; cp = doc["composition"][c]
        w(f"<tr><td>{c}</td><td class=n>{v['n']}</td><td class=n>{v['right']}</td><td class=n>{v['wrong']}</td><td class=n>{v['right'] / v['n']:.1%}</td>"
          f"<td class=n>{v['inference_errors']}</td><td class=n>{v['missing']}</td><td class=n>{cp['test_wrong']} / {cp['test_right']}</td></tr>")
    w(f"<tr><th>合计</th><th class=n>{t['candidates']}</th><th class=n>{t['right']}</th><th class=n>{t['wrong']}</th><th class=n>{t['accuracy']:.2%}</th><th class=n>{t['inference_errors']}</th><th class=n>{t['missing']}</th><th class=n>{sw} / {sr}</th></tr></table>")
    w("""<p class="muted">注意：multi_turn_base 这 100 题本身是 2026-11-03 用 Kaggle bnb-4bit 模型的标签挑过的（该模型的 19 道对题 + 81 道错题），所以 2,123 题的总正确率不是 BFCL 官方全集上的正确率，只是这个候选池上的正确率。</p>""")

    if old:
        w(f"""<h2>相对旧测试集的变更</h2>
<p>旧文件 <code>data/eval_sets/eval_ids_v4_1003.json</code>（2026-11-16，保留未改）规则是“单轮每类 90 题、每类最多 80% 错题；multi-turn/memory 固定且用 Kaggle bnb-4bit 的标签”。
按它自己的标签是 {old['wrong_own_label']}/{old['n']} = {old['wrong_own_label'] / old['n']:.1%} 错；按本次 Mac Q4 模型的判分是 {old['wrong_this_run']}/{old['n']} = {old['wrong_this_run'] / old['n']:.1%} 错。两者都不是 70/30。</p>
<p>新文件 <code>{E(doc['name'])}.json</code> 改为：全部标签来自本次模型；整体 702 错 / 301 对；不再有“每类 90 题”的上限。旧的 walkthrough 页面和旧 ID 文件都保留作历史记录。</p>""")
    w("<h2>耗时与训练数据讨论</h2><p>见详细报告 <a href=\"2026-11-16_test_set_walkthrough.html\">2026-11-16_test_set_walkthrough.html</a> 第 1、2、5 节（这些内容与验收无关，放在这里）。</p></main>")
    out.write_text("\n".join(H)); print(f"wrote {out} and {out.with_suffix('.json')}")
    print(json.dumps({"accepted": accepted, **{k: t[k] for k in ("done", "candidates", "right", "wrong", "accuracy", "inference_errors", "missing")},
                      "test_set": f"{sn} = {sw} wrong + {sr} right ({sw / sn:.2%})"}, ensure_ascii=False))
    return accepted


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--run", default="data/results/testset_labels_e2b_q4"); ap.add_argument("--data", default="data/kaggle_test_candidates/out")
    ap.add_argument("--ids", default="data/eval_sets/eval_ids_v4_1003_w70.json"); ap.add_argument("--out", default="docs/pages/base_model_acceptance.html")
    a = ap.parse_args()
    raise SystemExit(0 if build(a.run, a.data, a.ids, a.out) else 1)
