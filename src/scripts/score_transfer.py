"""Score the T0 transfer suite (data/eval/transfer_v1.json). Labels come from the base model's own run on the suite.

    uv run python -m src.scripts.score_transfer --base data/results/kaggle/cs682-eval-transfer-v1-base/per_case.jsonl \
        --placebo data/results/kaggle/cs682-eval-transfer-v1-placebo/per_case.jsonl \
        --model e5=data/results/kaggle/cs682-eval-transfer-v1-e5/per_case.jsonl --model e6=...

Per block: f = share of base-wrong items now right, b = share of base-right items now wrong, and the paired gaps to the placebo.
"all" averages the four blocks equally (memory = vector + rec_sum, multi-turn = miss_param + miss_func, java, javascript),
the same equal weighting as d on eval_set_v1. 95% intervals: 2,000 bootstrap draws over clusters within each block
(memory: scenario x question number, so a question asked on both backends moves together; multi-turn: conversation index;
java / javascript: item). Raw accuracy is never reported.
"""
import argparse, json, random
from collections import defaultdict

BLOCK = {"memory_vector": "memory", "memory_rec_sum": "memory", "multi_turn_miss_param": "multi_turn_miss",
         "multi_turn_miss_func": "multi_turn_miss", "simple_java": "java", "simple_javascript": "javascript"}


def load(p):
    return {x["id"]: x for x in map(json.loads, open(p)) if x}


def cluster(i, cat):
    if cat.startswith("memory"):                    # memory_vector_57-finance-7 -> finance-7
        return "mem:" + i.split("_", 2)[-1].split("_", 1)[-1].split("-", 1)[-1]
    if cat.startswith("multi_turn"):
        return "mt:" + i.rsplit("_", 1)[1]
    return i


def rates(ids, lab, run):
    w = [i for i in ids if lab[i] == "wrong"]; r = [i for i in ids if lab[i] == "right"]
    f = sum(run[i] for i in w) / len(w) if w else float("nan")
    b = sum(not run[i] for i in r) / len(r) if r else float("nan")
    return f, b, len(w), len(r)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", required=True); ap.add_argument("--placebo", required=True)
    ap.add_argument("--model", action="append", required=True, help="name=per_case.jsonl")
    ap.add_argument("--boot", type=int, default=2000)
    ap.add_argument("--exclude", default="", help="comma-separated categories to drop (e.g. a category whose generation crashed in every run)")
    ap.add_argument("--generated-only", action="store_true", help="sensitivity check: drop items any run failed to generate (timeouts)")
    a = ap.parse_args()
    base = load(a.base); pl = load(a.placebo)
    models = {m.split("=", 1)[0]: load(m.split("=", 1)[1]) for m in a.model}
    drop = set(filter(None, a.exclude.split(",")))
    ids = [i for i in base if i in pl and all(i in m for m in models.values()) and base[i]["category"] not in drop]
    if a.generated_only:
        ids = [i for i in ids if all(r[i]["generated"] for r in (base, pl, *models.values()))]
    cat = {i: base[i]["category"] for i in ids}
    lab = {i: "right" if base[i]["correct"] else "wrong" for i in ids}
    ok = lambda run: {i: bool(run[i]["correct"]) for i in ids}
    PL = ok(pl); M = {k: ok(v) for k, v in models.items()}
    blocks = defaultdict(list)
    for i in ids: blocks[BLOCK[cat[i]]].append(i)
    not_gen = {k: sum(not v[i]["generated"] for i in ids) for k, v in [("base", base), ("placebo", pl), *models.items()]}
    print(f"transfer_v1: {len(ids)} items (excluded: {sorted(drop) or 'none'}{', generated-only' if a.generated_only else ''}) | not generated (count as wrong): {not_gen}")

    clus = {b: defaultdict(list) for b in blocks}
    for b, xs in blocks.items():
        for i in xs: clus[b][cluster(i, cat[i])].append(i)
    rng = random.Random(0)

    def gaps(run, sample):
        out = {}
        for b, xs in sample.items():
            fm, bm, _, _ = rates(xs, lab, run); fp, bp, _, _ = rates(xs, lab, PL)
            out[b] = (fm - fp, bm - bp)
        out["all"] = tuple(sum(out[b][k] for b in sample if out[b][k] == out[b][k]) /
                           max(1, sum(out[b][k] == out[b][k] for b in sample)) for k in (0, 1))
        return out

    print(f"\n{'block':16s} {'n_wrong':>7s} {'n_right':>7s}  " + "  ".join(f"{k:>18s}" for k in ["placebo f / b", *[f'{m} f / b' for m in M]]))
    for b, xs in sorted(blocks.items()):
        fp, bp, nw, nr = rates(xs, lab, PL)
        cells = [f"{fp*100:5.1f} / {bp*100:5.1f}"] + [f"{rates(xs, lab, M[m])[0]*100:5.1f} / {rates(xs, lab, M[m])[1]*100:5.1f}" for m in M]
        print(f"{b:16s} {nw:7d} {nr:7d}  " + "  ".join(f"{c:>18s}" for c in cells))

    for m, run in M.items():
        point = gaps(run, blocks)
        draws = defaultdict(list)
        for _ in range(a.boot):
            sample = {b: [i for _ in range(len(cl)) for i in cl[rng.choice(list(cl))]] for b, cl in clus.items()}
            for k, v in gaps(run, sample).items(): draws[k].append(v)
        print(f"\n{m} - placebo (points, 95% cluster bootstrap)")
        for k in [*sorted(blocks), "all"]:
            fs = sorted(x[0] for x in draws[k] if x[0] == x[0]); bs = sorted(x[1] for x in draws[k] if x[1] == x[1])
            ci = lambda s: f"[{s[int(.025*len(s))]*100:6.1f}, {s[int(.975*len(s))-1]*100:6.1f}]" if s else "[  n/a ]"
            print(f"  {k:16s} f gap {point[k][0]*100:6.1f} {ci(fs)}   b gap {point[k][1]*100:6.1f} {ci(bs)}")


if __name__ == "__main__":
    main()
