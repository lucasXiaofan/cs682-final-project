"""Score one Kaggle eval run on eval_set_v1 / dev_v1 the way docs/methodology/01_test_set.md prescribes.

  uv run python -m src.scripts.score_eval_run data/results/kaggle/<run>/per_case.jsonl [--set eval_set_v1]
         [--placebo data/results/kaggle/<placebo-run>/per_case.jsonl] [--partial] [--json out.json]

Per capability (single_turn, relevance, multi_turn, memory):
  f  fix rate   = right / base-wrong items           (what the base is bad at: did it improve?)
  b  break rate = wrong / base-right items           (what the base is good at: did it regress?)
  d  natural-weighted accuracy change = (1 - p) * f - p * b, p = the capability's natural base accuracy (stored in the set's
     JSON). The strata are 50/50-ish, so a raw accuracy on the set would overweight the wrong stratum; d undoes that.
Overall: f and b pooled over items, d averaged over the 4 capabilities with equal weight.
With --placebo: the same numbers for the placebo adapter and the paired gaps f - f_placebo, b - b_placebo.
95% intervals: 2,000 bootstrap draws, families resampled within each capability x stratum cell (live_* function-set
families, multi-turn items, memory items; memory has only 2-3 scenarios, so its interval is item-level and optimistic).
Slices of the base-wrong items by teacher outcome (DeepSeek V4.1 Flash, then Kimi K3.1 Pro, same checker):
  teacher solved                      the distillation target: a teacher shows how
  unsolved, teachers = base answer    both teachers gave exactly the base's answer: most likely a strict or ambiguous gold
                                      (e.g. BFCL irrelevance items where a sensible call exists); a sensitivity slice
  unsolved, other                     the teachers failed differently from the base
Items missing from per_case count as wrong, unless --partial (then they are dropped, e.g. for an old run on a subset).
"""
import argparse, collections, json, pathlib, random, re

ROOT = pathlib.Path(__file__).resolve().parents[2]
SLICES = ["teacher solved", "unsolved, teachers = base answer", "unsolved, other"]


def teacher_slice(x):
    t = x.get("teacher") or {}
    if t.get("result") in ("deepseek", "kimi"): return SLICES[0]
    norm = lambda v: re.sub(r"\s+", "", str(v or "")).replace("'", '"').lower()
    b = x.get("base_answer"); b = b.get("answer") if isinstance(b, dict) else b
    ans = [t[m].get("answer") for m in ("deepseek", "kimi") if isinstance(t.get(m), dict)]
    return SLICES[1] if ans and all(norm(v) == norm(b) for v in ans) else SLICES[2]
CAPS = ["single_turn", "relevance", "multi_turn", "memory"]


def load(p): return {r["id"]: bool(r["correct"]) for r in map(json.loads, open(p)) if r.get("id")}


def stats(items, runs, nat):
    """items: list of (cap, stratum, id); runs: list of {id: correct}. Returns per-run metric dicts."""
    out = []
    for run in runs:
        m = {}
        for c in CAPS + ["all"]:
            w = [run[i] for cc, s, i in items if s == "wrong" and (c == "all" or cc == c)]
            r = [run[i] for cc, s, i in items if s == "right" and (c == "all" or cc == c)]
            f = sum(w) / len(w) if w else float("nan"); b = 1 - sum(r) / len(r) if r else float("nan")
            m[c] = {"f": f, "b": b, "n_wrong": len(w), "n_right": len(r)}
            if c != "all": p = nat[c]; m[c]["d"] = (1 - p) * f - p * b
        ds = [m[c]["d"] for c in CAPS if m[c]["d"] == m[c]["d"]]
        m["all"]["d"] = sum(ds) / len(ds); out.append(m)
    return out


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("per_case"); ap.add_argument("--set", default="eval_set_v1")
    ap.add_argument("--placebo"); ap.add_argument("--partial", action="store_true"); ap.add_argument("--json")
    ap.add_argument("--boot", type=int, default=2000)
    a = ap.parse_args()
    S = json.load(open(ROOT / f"data/eval/{a.set}.json")); nat = S["natural_base_accuracy"]["per_capability"]
    runs = [load(a.per_case)] + ([load(a.placebo)] if a.placebo else [])
    ids = [i for i in S["items"] if not a.partial or all(i in r for r in runs)]
    for r in runs:
        for i in ids: r.setdefault(i, False)
    items = [(S["items"][i]["capability"], S["items"][i]["stratum"], i) for i in ids]
    clus = lambda i: i if S["items"][i]["capability"] == "memory" else S["items"][i]["family"]
    cells = collections.defaultdict(lambda: collections.defaultdict(list))
    for c, s, i in items: cells[(c, s)][clus(i)].append((c, s, i))
    point = stats(items, runs, nat)
    rng = random.Random(0); boots = []
    for _ in range(a.boot):
        bi = []
        for fam in cells.values():
            keys = list(fam)
            for k in rng.choices(keys, k=len(keys)): bi += fam[k]
        boots.append(stats(bi, runs, nat))

    def ci(fn):
        v = sorted(x for x in (fn(b) for b in boots) if x == x)
        return (v[int(.025 * len(v))], v[int(.975 * len(v)) - 1]) if v else (float("nan"),) * 2

    pct = lambda x: f"{100 * x:5.1f}"
    names = ["model"] + (["placebo"] if a.placebo else [])
    res = {"set": a.set, "n": len(ids), "runs": {}}
    print(f"{a.set}: {len(ids)} items | 95% CI: family bootstrap ({a.boot})")
    print(f"{'':12s} {'run':8s} {'fix f':>16s} {'break b':>16s} {'nat. d (pp)':>18s}   n_wrong n_right")
    for c in CAPS + ["all"]:
        for k, nm in enumerate(names):
            m = point[k][c]; cf = ci(lambda b: b[k][c]["f"]); cb = ci(lambda b: b[k][c]["b"]); cd = ci(lambda b: b[k][c]["d"])
            print(f"{c:12s} {nm:8s} {pct(m['f'])} [{pct(cf[0])},{pct(cf[1])}] {pct(m['b'])} [{pct(cb[0])},{pct(cb[1])}] "
                  f"{pct(m['d'])} [{pct(cd[0])},{pct(cd[1])}]   {m['n_wrong']:5d} {m['n_right']:5d}")
            res["runs"].setdefault(nm, {})[c] = dict(m, f_ci=cf, b_ci=cb, d_ci=cd)
    if a.placebo:
        print("\npaired gap to placebo (model - placebo):")
        for c in CAPS + ["all"]:
            gf = point[0][c]["f"] - point[1][c]["f"]; gb = point[0][c]["b"] - point[1][c]["b"]
            cf = ci(lambda b: b[0][c]["f"] - b[1][c]["f"]); cb = ci(lambda b: b[0][c]["b"] - b[1][c]["b"])
            gd = point[0][c]["d"] - point[1][c]["d"]; cdd = ci(lambda b: b[0][c]["d"] - b[1][c]["d"])
            print(f"{c:12s} f gap {pct(gf)} [{pct(cf[0])},{pct(cf[1])}]   b gap {pct(gb)} [{pct(cb[0])},{pct(cb[1])}]"
                  f"   d gap {pct(gd)} [{pct(cdd[0])},{pct(cdd[1])}]")
            res.setdefault("gap", {})[c] = {"f": gf, "f_ci": cf, "b": gb, "b_ci": cb, "d": gd, "d_ci": cdd}
    sl = {i: teacher_slice(S["items"][i]) for c, st, i in items if st == "wrong"}
    print("\nfix rate by teacher outcome (base-wrong items):")
    for k, nm in enumerate(names):
        for lab in SLICES:
            w = [runs[k][i] for i, v in sl.items() if v == lab]
            if w: print(f"  {nm:8s} {lab:34s} {sum(w):4d}/{len(w):4d} = {pct(sum(w) / len(w))}%")
            res.setdefault("teacher_slice", {}).setdefault(nm, {})[lab] = [sum(w), len(w)]
    if a.json: json.dump(res, open(a.json, "w"), indent=1)


if __name__ == "__main__":
    main()
