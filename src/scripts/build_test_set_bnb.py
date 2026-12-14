"""Freeze the bnb-4bit test set (70/30) and a dev split from thinking-on labels. See docs/methodology/05_updated_design.md.

  python3 -m src.scripts.build_test_set_bnb            # needs every labelled run in LABEL_RUNS; refuses to overwrite a frozen file
  python3 -m src.scripts.build_test_set_bnb --dry-run  # use whatever is labelled so far, print the composition, write nothing

Label of an item = its result in a thinking-on, greedy run of unsloth/gemma-4-E2B-it-unsloth-bnb-4bit (official bfcl-eval):
right = correct, wrong = not correct (user decision 2026-11-28). Sources (same notebook, model, settings):
  data/results/kaggle/cs682-eval-base-think/per_case.jsonl           1,003 items (2026-11-27)
  data/results/kaggle/cs682-label-think-candidates/per_case.jsonl    the other 1,120 candidates
  data/results/kaggle/cs682-label-think-seeds/per_case.jsonl         the 1,623 live seeds (only if candidates give < 700 wrong)

Rule (seed 0, per (category, label) shuffled with random.Random(f"0:{cat}:{label}")):
  1. dev first: DEV_WRONG = min(60, max(30, W - 702)) wrong + 120 right, split over categories by largest remainder.
  2. test wrong = min(702, remaining wrong), split over categories in proportion to the remaining wrong counts.
  3. test total = 1,003 if test wrong = 702, else round(test_wrong / 0.7); right = total - wrong, in proportion to remaining right.
  4. weights = BFCL V4 category size x the category's wrong/right rate in the labelled pool (src.bench.natural.weights_from_pool).
Outputs: data/eval_sets/eval_ids_v4_bnb_w70.json (test), data/eval_sets/eval_ids_v4_bnb_dev.json (dev).
"""
import argparse, hashlib, json, pathlib, random, sys

from src.bench.natural import BFCL_N, weights_from_pool

ROOT = pathlib.Path(__file__).resolve().parents[2]
LABEL_RUNS = ["data/results/kaggle/cs682-eval-base-think/per_case.jsonl",
              "data/results/kaggle/cs682-label-think-candidates/per_case.jsonl",
              "data/results/kaggle/cs682-label-think-seeds/per_case.jsonl"]
TEST_OUT = ROOT / "data/eval_sets/eval_ids_v4_bnb_w70.json"
DEV_OUT = ROOT / "data/eval_sets/eval_ids_v4_bnb_dev.json"
TARGET_TOTAL, TARGET_WRONG = 1003, 702
DEV_RIGHT = 120
LABEL_MODEL = {"model_id": "unsloth/gemma-4-E2B-it-unsloth-bnb-4bit", "kaggle_model": "langzhelu/gemma-4-e2b-it-unsloth-bnb-4bit/transformers/default/1",
               "mode": "BFCL prompt mode, greedy, thinking ON", "max_new_tokens": 2048, "bfcl_eval": "2026.3.23",
               "notebooks": ["langzhelu/cs682-eval-base-think", "langzhelu/cs682-label-think-candidates", "langzhelu/cs682-label-think-seeds"]}


def largest_remainder(weights, n):
    tot = sum(weights.values())
    if tot == 0 or n == 0: return {k: 0 for k in weights}
    raw = {k: n * w / tot for k, w in weights.items()}; out = {k: int(v) for k, v in raw.items()}
    for k in sorted(raw, key=lambda k: (raw[k] - out[k], k), reverse=True)[: n - sum(out.values())]: out[k] += 1
    return {k: min(v, weights[k]) for k, v in out.items()}


def entry(i, c, label):   # same schema as eval_ids_v4_1003_w70.json
    short = "memory_" + i[len("memory_kv_"):] if c == "memory_kv" else i
    return {"id": short, "bfcl_id": i, "label": label}


def load_labels(dry):
    lab, srcs = {}, []
    for p in LABEL_RUNS:
        f = ROOT / p
        if not f.exists(): continue
        rows = [json.loads(l) for l in open(f) if l.strip()]
        if not all(r["generated"] for r in rows) and not dry: sys.exit(f"{p}: {sum(not r['generated'] for r in rows)} items not generated; re-run them first")
        for r in rows:
            if r["id"] in lab: continue          # first source wins (same settings)
            lab[r["id"]] = (r["category"], "right" if r["correct"] else "wrong")
        srcs.append({"file": p, "items": len(rows), "sha256": hashlib.sha256(f.read_bytes()).hexdigest()})
    return lab, srcs


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--dry-run", action="store_true"); a = ap.parse_args()
    if not a.dry_run and TEST_OUT.exists(): sys.exit(f"{TEST_OUT.name} is frozen; delete it by hand only if you mean to rebuild")
    lab, srcs = load_labels(a.dry_run)
    by = {}
    for i, (c, l) in sorted(lab.items()): by.setdefault((c, l), []).append(i)
    cats = sorted({c for c, _ in by}, key=list(BFCL_N).index)
    for (c, l), v in by.items(): random.Random(f"0:{c}:{l}").shuffle(v)
    W = sum(len(by.get((c, "wrong"), [])) for c in cats); R = sum(len(by.get((c, "right"), [])) for c in cats)
    dev_wrong = min(60, max(30, W - TARGET_WRONG))
    take = lambda l, q: {c: [by.setdefault((c, l), []).pop() for _ in range(q[c])] for c in cats}
    dev = {"wrong": take("wrong", largest_remainder({c: len(by.get((c, "wrong"), [])) for c in cats}, dev_wrong)),
           "right": take("right", largest_remainder({c: len(by.get((c, "right"), [])) for c in cats}, DEV_RIGHT))}
    rem_w = {c: len(by.get((c, "wrong"), [])) for c in cats}; rem_r = {c: len(by.get((c, "right"), [])) for c in cats}
    tw = min(TARGET_WRONG, sum(rem_w.values()))
    total = TARGET_TOTAL if tw == TARGET_WRONG else round(tw / 0.7)
    test = {"wrong": take("wrong", largest_remainder(rem_w, tw)), "right": take("right", largest_remainder(rem_r, total - tw))}
    pool = {c: {"wrong": sum(1 for (cc, l) in lab.values() if cc == c and l == "wrong"),
                "right": sum(1 for (cc, l) in lab.values() if cc == c and l == "right")} for c in cats}
    weights = weights_from_pool(pool)
    comp = {c: {"bfcl_n": BFCL_N[c], "labelled": pool[c]["wrong"] + pool[c]["right"], "pool_wrong": pool[c]["wrong"], "pool_right": pool[c]["right"],
                "test_wrong": len(test["wrong"][c]), "test_right": len(test["right"][c]),
                "dev_wrong": len(dev["wrong"][c]), "dev_right": len(dev["right"][c])} for c in cats}
    nt = sum(len(v) for s in test.values() for v in s.values())
    print(f"labelled {len(lab)} (wrong {W}, right {R}) | test {nt} = {tw} wrong + {nt - tw} right | dev {dev_wrong} wrong + {DEV_RIGHT} right")
    print(f"{'category':24s} {'bfcl':>5} {'lab':>5} {'W':>4} {'R':>5} {'tW':>4} {'tR':>4} {'dW':>3} {'dR':>4}")
    for c in cats:
        x = comp[c]; print(f"{c:24s} {x['bfcl_n']:5d} {x['labelled']:5d} {x['pool_wrong']:4d} {x['pool_right']:5d} {x['test_wrong']:4d} {x['test_right']:4d} {x['dev_wrong']:3d} {x['dev_right']:4d}")
    nat_base = sum(w["right"] for w in weights.values())
    print(f"base model (thinking on) natural accuracy implied by the labels: {nat_base:.1%}")
    if a.dry_run: print("dry run: nothing written"); return
    common = {"seed": 0, "label_model": LABEL_MODEL, "labels_from": srcs, "composition": comp, "weights": weights,
              "weights_rule": "stratum weight = BFCL V4 category size / total x the category's wrong (right) share in the labelled pool",
              "caveat": "multi_turn_base: only the 100 candidate items are labelled, and they were chosen with an older thinking-off label, so its wrong rate is not a random-sample estimate"}
    ids = lambda s: {c: [entry(i, c, l) for l in ("wrong", "right") for i in s[l][c]] for c in cats if s["wrong"][c] or s["right"][c]}
    json.dump({"name": "eval_ids_v4_bnb_w70", "frozen": __import__("datetime").date.today().isoformat(), "target_total": nt,
               "wrong_frac": round(tw / nt, 4), "rule": __doc__.split("Rule")[1].split("Outputs")[0].strip(), "replaces": "eval_ids_v4_1003_w70.json (QAT GGUF labels)",
               **common, "ids": ids(test)}, open(TEST_OUT, "w"), indent=1)
    json.dump({"name": "eval_ids_v4_bnb_dev", "use": "failure taxonomy, training quotas at failure-type level, hyperparameters, checkpoints. Never the test set.",
               **common, "ids": ids(dev)}, open(DEV_OUT, "w"), indent=1)
    print("wrote", TEST_OUT.relative_to(ROOT), DEV_OUT.relative_to(ROOT))


if __name__ == "__main__":
    main()
