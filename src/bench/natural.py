"""Stratified ("natural") metrics for the 70/30 test set, and paired comparisons between runs.

The test set oversamples base-wrong items, so its plain accuracy overstates gains (docs/methodology/01_test_set.md).
Strata are (category, base label). Each stratum's weight is its share of BFCL V4 (category size x the category's
base-wrong / base-right rate from the labelled pool), stored in the test file under "weights" (build_test_set_bnb.py).

  python -m src.bench.natural compare --test data/eval_sets/eval_ids_v4_bnb_w70.json \
      --base data/results/kaggle/cs682-eval-base-think/per_case.jsonl \
      --run pilot=data/results/kaggle/cs682-eval-pilot200v2-think/per_case.jsonl [--run ...] [--placebo P.jsonl] [--md out.md]

Per run: natural accuracy (weighted, with 95% cluster-bootstrap CI), macro accuracy (mean over categories of within-category
natural accuracy), fix rate f (base-wrong -> right), break rate b (base-right -> wrong), f/b minus the placebo's,
fixes/breaks vs. the base run on the same items, McNemar exact p, Holm-adjusted p over all runs.
"""
import argparse, json, math, random, re, sys
from collections import defaultdict

# BFCL V4 category sizes (bfcl-eval 2026.3.23)
BFCL_N = {"simple_python": 400, "multiple": 200, "parallel": 200, "parallel_multiple": 200, "irrelevance": 240,
          "live_simple": 258, "live_multiple": 1053, "live_parallel": 16, "live_parallel_multiple": 24,
          "live_irrelevance": 884, "live_relevance": 16, "multi_turn_base": 200, "memory_kv": 155}


def weights_from_pool(labelled):
    """labelled: {category: {"wrong": w, "right": r}} counts of the labelled pool -> stratum weights summing to 1."""
    tot = sum(BFCL_N[c] for c in labelled)
    out = {}
    for c, x in labelled.items():
        n = x["wrong"] + x["right"]
        out[c] = {k: BFCL_N[c] / tot * x[k] / n for k in ("wrong", "right")} if n else {"wrong": 0.0, "right": 0.0}
    return out


def jl(p): return [json.loads(l) for l in open(p) if l.strip()]


def load_test(path):
    T = json.load(open(path))
    key = lambda x: x.get("bfcl_id", x["id"])      # per_case.jsonl from the eval notebook is keyed by bfcl_id
    label = {key(x): x["label"] for v in T["ids"].values() for x in v}
    cat = {key(x): c for c, v in T["ids"].items() for x in v}
    W = T.get("weights")
    if W is None and "composition" in T:   # old files: pool counts in "composition"
        W = weights_from_pool({c: {"wrong": v["pool_wrong"], "right": v["pool_right"]} for c, v in T["composition"].items()})
    return T, label, cat, W


def cluster_of(i, c):
    """Items that are not independent share a cluster: memory by scenario, everything else by itself."""
    if c == "memory_kv":
        m = re.search(r"-(\w+?)-\d+$", i); return f"mem:{m.group(1) if m else i}"
    return i


def stats(correct, label, cat, W):
    """correct: {id: bool} on the test ids -> natural, macro, f, b."""
    acc = defaultdict(lambda: [0, 0])          # (cat, label) -> [right, n]
    for i, ok in correct.items():
        s = acc[(cat[i], label[i])]; s[0] += bool(ok); s[1] += 1
    nat = 0.0; wsum = 0.0; macro = []
    for c in W:
        within, wc = 0.0, 0.0
        for l in ("wrong", "right"):
            r, n = acc.get((c, l), (0, 0))
            if n and W[c][l] > 0: nat += W[c][l] * r / n; wsum += W[c][l]; within += W[c][l] * r / n; wc += W[c][l]
        if wc: macro.append(within / wc)
    fw = [ok for i, ok in correct.items() if label[i] == "wrong"]; br = [ok for i, ok in correct.items() if label[i] == "right"]
    return {"natural": nat / wsum if wsum else float("nan"), "macro": sum(macro) / len(macro) if macro else float("nan"),
            "plain": sum(correct.values()) / len(correct), "fix_rate": sum(fw) / max(1, len(fw)),
            "break_rate": 1 - sum(br) / max(1, len(br)), "n": len(correct)}


def boot_ci(correct, label, cat, W, key="natural", B=1000, seed=0):
    """95% CI by resampling clusters within each stratum (keeps the stratified design)."""
    rng = random.Random(seed); groups = defaultdict(lambda: defaultdict(list))
    for i in correct: groups[(cat[i], label[i])][cluster_of(i, cat[i])].append(i)
    vals = []
    for _ in range(B):
        samp = {}
        for g, cl in groups.items():
            keys = list(cl)
            for k in (rng.choice(keys) for _ in keys):
                for i in cl[k]: samp[f"{i}#{len(samp)}"] = (correct[i], label[i], cat[i])
        c2 = {k: v[0] for k, v in samp.items()}; l2 = {k: v[1] for k, v in samp.items()}; k2 = {k: v[2] for k, v in samp.items()}
        vals.append(stats(c2, l2, k2, W)[key])
    vals.sort(); return vals[int(0.025 * B)], vals[int(0.975 * B) - 1]


def mcnemar(fixes, breaks):
    n = fixes + breaks
    if n == 0: return 1.0
    k = min(fixes, breaks)
    return min(1.0, 2 * sum(math.comb(n, j) for j in range(k + 1)) / 2 ** n)


def holm(ps):
    order = sorted(range(len(ps)), key=lambda i: ps[i]); out = [0.0] * len(ps); run = 0.0
    for r, i in enumerate(order):
        run = max(run, min(1.0, (len(ps) - r) * ps[i])); out[i] = run
    return out


def per_case(path, ids):
    d = {r["id"]: bool(r["correct"]) for r in jl(path)}
    missing = ids - d.keys()
    if missing: print(f"warning: {path}: {len(missing)} test ids missing, counted wrong", file=sys.stderr)
    return {i: d.get(i, False) for i in ids}


def compare(test, base, runs, placebo=None, boot=1000):
    T, label, cat, W = load_test(test); ids = set(label)
    B = per_case(base, ids); P = per_case(placebo, ids) if placebo else None
    ps = stats(P, label, cat, W) if P else None
    rows = [("base", B)] + ([("placebo", P)] if P else []) + [(n, per_case(p, ids)) for n, p in runs]
    out = []
    for name, C in rows:
        s = stats(C, label, cat, W); lo, hi = boot_ci(C, label, cat, W, B=boot)
        fx = sum(C[i] and not B[i] for i in ids); bk = sum(B[i] and not C[i] for i in ids)
        out.append({"run": name, **{k: round(v, 4) for k, v in s.items() if k != "n"}, "n": s["n"],
                    "natural_ci": [round(lo, 4), round(hi, 4)], "fixes_vs_base": fx, "breaks_vs_base": bk,
                    "mcnemar_p": round(mcnemar(fx, bk), 4),
                    "f_minus_placebo": round(s["fix_rate"] - ps["fix_rate"], 4) if ps and name not in ("base", "placebo") else None,
                    "b_minus_placebo": round(s["break_rate"] - ps["break_rate"], 4) if ps and name not in ("base", "placebo") else None})
    tested = [r for r in out if r["run"] != "base"]
    for r, p in zip(tested, holm([r["mcnemar_p"] for r in tested])): r["holm_p"] = round(p, 4)
    return {"test": T.get("name"), "weights_from": "test file" if "weights" in T else "old composition (pool counts)", "runs": out}


def to_md(res):
    pc = lambda x: "" if x is None else f"{100 * x:.1f}"
    lines = [f"Test set `{res['test']}` · weights: {res['weights_from']}", "",
             "| run | natural acc [95% CI] | macro | plain (unweighted) | f | b | f − f_placebo | b − b_placebo | fixes / breaks | McNemar p | Holm p |",
             "|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in res["runs"]:
        lines.append(f"| {r['run']} | {pc(r['natural'])} [{pc(r['natural_ci'][0])}, {pc(r['natural_ci'][1])}] | {pc(r['macro'])} | {pc(r['plain'])} "
                     f"| {pc(r['fix_rate'])} | {pc(r['break_rate'])} | {pc(r['f_minus_placebo'])} | {pc(r['b_minus_placebo'])} "
                     f"| {r['fixes_vs_base']} / {r['breaks_vs_base']} | {r['mcnemar_p'] if r['run'] != 'base' else ''} | {r.get('holm_p', '')} |")
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    c = sp.add_parser("compare"); c.add_argument("--test", required=True); c.add_argument("--base", required=True)
    c.add_argument("--run", action="append", default=[], help="name=per_case.jsonl"); c.add_argument("--placebo")
    c.add_argument("--boot", type=int, default=1000); c.add_argument("--md"); c.add_argument("--json")
    a = ap.parse_args()
    res = compare(a.test, a.base, [tuple(x.split("=", 1)) for x in a.run], a.placebo, a.boot)
    md = to_md(res); print(md)
    if a.md: open(a.md, "w").write(md + "\n")
    if a.json: json.dump(res, open(a.json, "w"), indent=1)


if __name__ == "__main__":
    main()
