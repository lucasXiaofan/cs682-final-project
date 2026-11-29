"""Development manifest dev_v0, drawn from the labelled (already inspected) pool by the sampling rule of
docs/methodology/01_test_set.md: four capabilities, up to 250 episodes each, whole families, seed 0, and NO use of base
correctness, teacher success or adapter results in eligibility or quotas.

  uv run python -m src.scripts.build_dev_manifest          # refuses to overwrite data/eval/dev_v0.json
  uv run python -m src.scripts.build_dev_manifest --dry-run

Capabilities (01, rule 1):
  single_turn  simple_python, multiple, parallel, parallel_multiple, live_simple, live_multiple, live_parallel, live_parallel_multiple
  relevance    irrelevance, live_irrelevance, live_relevance
  multi_turn   multi_turn_base (the 100 labelled items; the other 100 were never labelled and are kept out for the holdout)
  memory       memory_kv (all 155: 5 scenario families, each with its prerequisite sessions)
Family: live_* items share a family when they share the middle id number (the same function set / user session,
'live_multiple_868-182-5' -> live_multiple:182); memory items by scenario; every other item is its own family.
Quotas: 250 per capability, split over its subcategories in proportion to their eligible items by largest remainder, at
least one family per subcategory; within a subcategory, families in seeded random order (random.Random(f"0:{sub}") on the
sorted family ids) are added while they fit, then the family that brings the count closest to the quota. Capabilities with
fewer than 250 eligible items are taken whole.
Writes data/eval/dev_v0.json (manifest: ids, capability, subcategory, family, rule, eval-set sha256) and data/eval/dev_v0.csv
(SUPERSEDED by src/scripts/build_final_eval.py (eval_set_v1, dev_v1). The pool_v0.csv columns plus capability, rebuilt from pool_v0.csv on every run with --view).
"""
import argparse, collections, csv, datetime, hashlib, json, pathlib, random, sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
EVAL_CSV = ROOT / "data/eval/pool_v0.csv"
OUT = ROOT / "data/archive/eval_sets/dev_v0.json"; OUT_CSV = ROOT / "data/archive/eval_sets/dev_v0.csv"
CAP = {"single_turn": ["simple_python", "multiple", "parallel", "parallel_multiple", "live_simple", "live_multiple",
                       "live_parallel", "live_parallel_multiple"],
       "relevance": ["irrelevance", "live_irrelevance", "live_relevance"], "multi_turn": ["multi_turn_base"], "memory": ["memory_kv"]}
BUDGET = 250
ORDER = sorted((c for v in CAP.values() for c in v), key=len, reverse=True)   # longest prefix first


def category(i): return next(c for c in ORDER if i.startswith(c + "_"))


def family(i, c):
    s = i[len(c) + 1:]
    if c.startswith("live_"): return f"{c}:{s.split('-')[1]}"
    if c == "memory_kv": return f"memory:{s.split('-')[1]}"
    return i


def largest_remainder(w, n):
    tot = sum(w.values()); raw = {k: n * v / tot for k, v in w.items()}; out = {k: max(1, int(r)) for k, r in raw.items()}
    for k in sorted(raw, key=lambda k: (raw[k] - int(raw[k]), k), reverse=True):
        if sum(out.values()) >= n: break
        out[k] += 1
    return out


def pick_families(fams, quota, sub):
    keys = sorted(fams); random.Random(f"0:{sub}").shuffle(keys)
    got, n = [], 0
    for k in keys:
        if n + len(fams[k]) <= quota: got.append(k); n += len(fams[k])
    rest = [k for k in keys if k not in got]
    if n < quota and rest:   # one more family if it brings the count closer to the quota
        k = min(rest, key=lambda k: abs(n + len(fams[k]) - quota))
        if abs(n + len(fams[k]) - quota) < quota - n: got.append(k); n += len(fams[k])
    return got


def view(sel):
    rows = [r for r in csv.DictReader(open(EVAL_CSV)) if r["id"] in sel]
    for r in rows: r["capability"] = sel[r["id"]]["capability"]
    cols = ["id", "capability"] + [c for c in rows[0] if c not in ("id", "capability")]
    freq = collections.Counter(r["error_type"] for r in rows if r["base_think"] == "wrong")
    rows.sort(key=lambda r: (r["base_think"] == "right", -freq.get(r["error_type"], 0), r["error_type"], r["id"]))
    with open(OUT_CSV, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols); w.writeheader(); w.writerows({k: r[k] for k in cols} for r in rows)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--view", action="store_true", help="only rewrite dev_v0.csv from the frozen manifest + the current pool_v0.csv")
    a = ap.parse_args()
    if a.view:
        view(json.load(open(OUT))["items"]); print("wrote", OUT_CSV.relative_to(ROOT)); return
    if OUT.exists() and not a.dry_run: sys.exit(f"{OUT.name} is frozen; delete it by hand only to rebuild")
    ids = [r["id"] for r in csv.DictReader(open(EVAL_CSV))]
    fam = collections.defaultdict(lambda: collections.defaultdict(list))   # sub -> family -> ids
    for i in ids: c = category(i); fam[c][family(i, c)].append(i)
    sel, report = {}, {}
    for cap, subs in CAP.items():
        elig = {s: sum(map(len, fam[s].values())) for s in subs if fam[s]}
        if sum(elig.values()) <= BUDGET: q = elig
        else: q = largest_remainder(elig, BUDGET)
        for s in elig:
            got = list(fam[s]) if q[s] >= elig[s] else pick_families(fam[s], q[s], s)
            for f_ in got:
                for i in fam[s][f_]: sel[i] = {"capability": cap, "subcategory": s, "family": f_}
            report[s] = {"capability": cap, "eligible": elig[s], "eligible_families": len(fam[s]), "quota": q[s],
                         "taken": sum(len(fam[s][f_]) for f_ in got), "families": len(got)}
    caps = collections.Counter(v["capability"] for v in sel.values())
    print(f"{'subcategory':24s} {'cap':12s} {'elig':>5} {'fams':>5} {'quota':>5} {'taken':>5} {'fams':>5}")
    for s, r in report.items(): print(f"{s:24s} {r['capability']:12s} {r['eligible']:5d} {r['eligible_families']:5d} {r['quota']:5d} {r['taken']:5d} {r['families']:5d}")
    print("per capability:", dict(caps), "total", len(sel))
    if a.dry_run: print("dry run: nothing written"); return
    man = {"name": "dev_v0", "frozen": datetime.date.today().isoformat(), "seed": 0,
           "rule": __doc__.split("Capabilities")[1].split("Writes")[0].strip(), "use": "development only: failure and regression counts, "
           "acceptance gates, model selection (docs/methodology/01_test_set.md). Not a holdout: every item was inspected.",
           "source": {"file": str(EVAL_CSV.relative_to(ROOT)), "sha256": hashlib.sha256(EVAL_CSV.read_bytes()).hexdigest(), "ids": len(ids)},
           "composition": report, "per_capability": dict(caps), "items": dict(sorted(sel.items()))}
    json.dump(man, open(OUT, "w"), indent=1)
    view(sel)
    print("wrote", OUT.relative_to(ROOT), OUT_CSV.relative_to(ROOT))


if __name__ == "__main__":
    main()
