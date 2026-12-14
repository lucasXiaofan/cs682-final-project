"""Score E9, the multi-turn app split (docs/plan/2026-12-02_multiturn_app_split_plan.md), on data/eval/mt_apps_v1.json.

    uv run python -m src.scripts.score_mt_apps --model m4=data/results/kaggle/cs682-eval-mtapps-m4-mt-apps-v1/per_case.jsonl

Defaults add the placebo (eval_set_v1 + dev_v1 runs) and the references E5 and E6 (their eval_set_v1 + dev_v1 runs); every
run is cut to the suite's 82 items. Labels and groups (trained / held_out / mixed) come from the suite file (base labels of
pool_v0). Per group: f = fixes / base-wrong, b = breaks / base-right, with counts, and the gaps to the placebo with a 2,000-draw
item bootstrap (each multi-turn item is its own family). Also, per group, the BFCL checker error types of each run's failures,
from the run's bfcl/multi_turn_base/score file. Aggregates only: ids are never printed. Raw accuracy is never reported.
"""
import argparse, collections, json, random
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
K = "data/results/kaggle/"
DEFAULT_PLACEBO = f"{K}cs682-eval-placebo200-eval-set-v1/per_case.jsonl,{K}cs682-eval-placebo200-dev-v1/per_case.jsonl"
DEFAULT_REFS = [f"e5={K}cs682-eval-twins280-deepseek-med-eval-set-v1/per_case.jsonl,{K}cs682-eval-twins280-deepseek-med-dev-v1/per_case.jsonl",
                f"e6={K}cs682-eval-twins512-deepseek-med-eval-set-v1/per_case.jsonl,{K}cs682-eval-twins512-deepseek-med-dev-v1/per_case.jsonl"]
GROUPS = ("trained", "held_out", "mixed", "all")
ERR = ("instance_state_mismatch", "execution_response_mismatch", "force_terminated", "empty_turn_model_response")


def load(paths, keep):
    out, errs = {}, {}
    for p in paths.split(","):
        p = ROOT / p
        out.update({x["id"]: x for x in map(json.loads, open(p)) if x and x["id"] in keep})
        for f in (p.parent / "bfcl").glob("multi_turn_base*/score/*/multi_turn/BFCL_v4_multi_turn_base_score.json"):
            for l in list(open(f))[1:]:
                e = json.loads(l)
                if e["id"] in keep: errs[e["id"]] = e["error"]["error_type"].split(":")[-1]
    missing = keep - set(out)
    assert not missing, f"{paths}: {len(missing)} suite items missing"
    return {i: bool(out[i]["correct"]) for i in keep}, {i: bool(out[i].get("generated", True)) for i in keep}, errs


def rates(ids, lab, run):
    w = [i for i in ids if lab[i] == "wrong"]; r = [i for i in ids if lab[i] == "right"]
    fx = sum(run[i] for i in w); br = sum(not run[i] for i in r)
    return (fx / len(w) if w else float("nan")), (br / len(r) if r else float("nan")), fx, len(w), br, len(r)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", action="append", default=[], help="name=per_case.jsonl[,per_case2.jsonl]")
    ap.add_argument("--placebo", default=DEFAULT_PLACEBO)
    ap.add_argument("--no-refs", action="store_true", help="skip the E5 / E6 references")
    ap.add_argument("--boot", type=int, default=2000)
    ap.add_argument("--json", default="", help="also write every number printed here to this file")
    a = ap.parse_args()
    S = json.loads((ROOT / "data/eval/mt_apps_v1.json").read_text())
    items = S["ids"]["multi_turn_base"]
    lab = {x["bfcl_id"]: x["label"] for x in items}; grp = {x["bfcl_id"]: x["group"] for x in items}
    keep = set(lab)
    groups = {g: sorted(i for i in keep if g == "all" or grp[i] == g) for g in GROUPS}
    PL, pl_gen, pl_err = load(a.placebo, keep)
    runs = {}
    for spec in a.model + ([] if a.no_refs else DEFAULT_REFS):
        name, paths = spec.split("=", 1); runs[name] = load(paths, keep)
    print(f"mt_apps_v1: {len(keep)} items; groups {S['groups']}; trained apps {', '.join(S['apps_trained'])}")
    print("not generated (count as wrong): placebo", sum(not v for v in pl_gen.values()),
          "|", ", ".join(f"{m} {sum(not v for v in g.values())}" for m, (_, g, _) in runs.items()))

    print(f"\n{'group':9s} {'wrong':>5s} {'right':>5s}  " + "  ".join(f"{k:>24s}" for k in ["placebo fix / break", *[f"{m} fix / break" for m in runs]]))
    for g, ids in groups.items():
        cells = []
        for run in [PL, *[r[0] for r in runs.values()]]:
            f, b, fx, nw, br, nr = rates(ids, lab, run)
            cells.append(f"{fx:2d}/{nw:<2d} {f*100:5.1f} / {br:2d}/{nr:<2d} {b*100:5.1f}" if nr else f"{fx:2d}/{nw:<2d} {f*100:5.1f} /   -")
        _, _, _, nw, _, nr = rates(ids, lab, PL)
        print(f"{g:9s} {nw:5d} {nr:5d}  " + "  ".join(f"{c:>24s}" for c in cells))

    J = {"groups": {g: dict(zip(("wrong", "right"), rates(ids, lab, PL)[3::2])) for g, ids in groups.items()}, "runs": {}}
    for m, run in [("placebo", PL), *[(k, r[0]) for k, r in runs.items()]]:
        J["runs"][m] = {"rates": {g: dict(zip(("f", "b", "fix", "wrong", "brk", "right"), rates(ids, lab, run))) for g, ids in groups.items()},
                        "gap": {}, "errors": {}}
    rng = random.Random(0)
    for m, (run, _, _) in runs.items():
        print(f"\n{m} - placebo (points, 95% item bootstrap, {a.boot} draws)")
        for g, ids in groups.items():
            def gap(xs):
                fm, bm, *_ = rates(xs, lab, run); fp, bp, *_ = rates(xs, lab, PL)
                return fm - fp, bm - bp
            pt = gap(ids); draws = [gap([rng.choice(ids) for _ in ids]) for _ in range(a.boot)]
            def ci(k):
                s = sorted(d[k] for d in draws if d[k] == d[k])
                return f"[{s[int(.025*len(s))]*100:6.1f}, {s[int(.975*len(s))-1]*100:6.1f}]" if s else "[  n/a ]"
            bg = f"b gap {pt[1]*100:6.1f} {ci(1)}" if pt[1] == pt[1] else "b gap    n/a"
            print(f"  {g:9s} f gap {pt[0]*100:6.1f} {ci(0)}   {bg}")
            def lim(k):
                s_ = sorted(d[k] for d in draws if d[k] == d[k])
                return [s_[int(.025*len(s_))], s_[int(.975*len(s_))-1]] if s_ else None
            J["runs"][m]["gap"][g] = {"f": pt[0], "f_ci": lim(0), "b": pt[1] if pt[1] == pt[1] else None, "b_ci": lim(1)}

    print("\nfailures by BFCL checker error type (counts; 'other' = not in the score file, e.g. not generated)")
    print(f"{'run':9s} {'group':9s} {'fail':>4s}  " + "  ".join(f"{e[:22]:>22s}" for e in ERR) + f"  {'other':>5s}")
    for m, (run, gen, err) in [("placebo", (PL, pl_gen, pl_err)), *runs.items()]:
        for g, ids in groups.items():
            fails = [i for i in ids if not run[i]]
            c = collections.Counter(err.get(i, "other") for i in fails)
            J["runs"][m]["errors"][g] = dict(c, fail=len(fails))
            print(f"{m:9s} {g:9s} {len(fails):4d}  " + "  ".join(f"{c.get(e, 0):22d}" for e in ERR)
                  + f"  {sum(v for k, v in c.items() if k not in ERR):5d}")
    if a.json: Path(a.json).write_text(json.dumps(J, indent=1))


if __name__ == "__main__":
    main()
