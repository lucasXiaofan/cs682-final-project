"""Final eval set (eval_set_v1) and quick dev set (dev_v1), drawn from the labelled pool data/eval/pool_v0 by the rule in
docs/methodology/01_test_set.md. Every remaining pool item is assigned to `train_source` (where new training tasks may be
written from) or `held_back` (a sibling of an eval/dev item: not used anywhere).

  uv run python -m src.scripts.build_final_eval --dry-run   # print the composition only
  uv run python -m src.scripts.build_final_eval             # refuses to overwrite a frozen eval_set_v1.json / dev_v1.json

Rule (seed 0, nothing tuned on adapter results):
  Strata      capability x base outcome. Capabilities: single_turn, relevance, multi_turn, memory (CAP). Base outcome = the
              existing greedy, thinking-on label of the bnb-4bit base (base_think in pool_v0.csv).
  Quotas      QUOTA[split][capability] = (wrong, right). Inside a capability the quota is split over subcategories in
              proportion to the pool's item count of that subcategory x outcome (largest remainder, >= 1 where any exist), so
              each stratum is a proportional sample of its population and can be reweighted to the natural base accuracy.
  Order       within subcategory x outcome: random.Random(f"0:{split}:{sub}:{outcome}").shuffle(sorted ids), first q taken.
  Families    live_* items share a family when they share the middle id number; memory items by scenario; others are
              their own family. A family touched by eval_set_v1 is closed to dev_v1 and train_source; one touched by dev_v1
              is closed to train_source. Unselected siblings become held_back.
  Excluded    from eval_set_v1 only: every family that contains an item read individually (an id quoted in docs/, src/ or a
              twin's twin_of: INSPECTED, recomputed below) or one of Epoch AI's flagged defective BFCL items (DEFECTIVE).
              From dev_v1: twin-parent families (their fix rate is inflated by the twin).
  Memory      whole scenarios, not quotas (each scenario's prerequisite sessions cost the same whatever the number of
              questions): MEMORY[split].
Writes data/eval/{eval_set_v1,dev_v1}.{json,csv}. The JSON is also the Kaggle test-id file (fields name + ids, the format of
kaggle/notebooks/build.py) and holds every item in full under items[id].
"""
import argparse, collections, csv, datetime, hashlib, json, pathlib, random, re, sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
POOL_CSV = ROOT / "data/eval/pool_v0.csv"; POOL_JSON = ROOT / "data/eval/pool_v0.json"
OUT = ROOT / "data/eval"
CAP = {"single_turn": ["simple_python", "multiple", "parallel", "parallel_multiple", "live_simple", "live_multiple",
                       "live_parallel", "live_parallel_multiple"],
       "relevance": ["irrelevance", "live_irrelevance", "live_relevance"], "multi_turn": ["multi_turn_base"], "memory": ["memory_kv"]}
SUB2CAP = {s: c for c, v in CAP.items() for s in v}
QUOTA = {"eval_set_v1": {"single_turn": (150, 150), "relevance": (100, 100), "multi_turn": (46, 20)},
         "dev_v1":      {"single_turn": (40, 40),   "relevance": (30, 30),   "multi_turn": (11, 5)}}
MEMORY = {"eval_set_v1": ["healthcare", "finance"], "dev_v1": ["notetaker"]}   # customer, student -> train_source
# Epoch AI benchmark review of BFCL v4 (https://epoch.ai/benchmarks/berkeley-function-calling-leaderboard/review): items whose
# gold/checker marks a correct answer wrong or a wrong answer right. Only the ones in our scope are listed.
DEFECTIVE = {"memory_kv_39-healthcare-9", "memory_kv_71-finance-16", "memory_kv_23-customer-23", "memory_kv_86-student-6"}
ORDER = sorted(SUB2CAP, key=len, reverse=True)
ID_RE = re.compile(r"\b(?:live_)?(?:simple_python|multiple|parallel_multiple|parallel|irrelevance|simple|relevance|"
                   r"multi_turn_base|memory_kv|memory)_[0-9][0-9A-Za-z_-]*")
SPLIT_DOC = {"eval_set_v1": "final check: run once per candidate model (final adapter, placebo, ablations). Never inspect items, "
                            "never write training tasks from them, never use teacher outputs on them as training rows.",
             "dev_v1": "quick sanity check during development: rerun freely. Do not write training tasks from these items "
                       "(write them from train_source), so the dev fix rate predicts the eval-set fix rate."}


def category(i): return next(c for c in ORDER if i.startswith(c + "_"))


def family(i):
    c = category(i); s = i[len(c) + 1:]
    if c.startswith("live_"): return f"{c}:{s.split('-')[1]}"
    if c == "memory_kv": return f"memory:{s.split('-')[1]}"
    return i


def scenario(i): return i.split("-")[1]


def inspected(ids):
    """Pool ids quoted anywhere in docs/, src/ or the twin tasks: they were read one by one."""
    hit = set()
    files = [f for r in ("docs", "src", "data/train/twins_v0") for f in (ROOT / r).rglob("*")
             if f.is_file() and f.suffix in (".md", ".py", ".html", ".json") and f.stat().st_size < 5e6
             and f.resolve() != pathlib.Path(__file__).resolve()]
    for f in files:
        for m in ID_RE.findall(f.read_text(errors="ignore")):
            m = m.rstrip("-_")
            if m.startswith("memory_") and not m.startswith("memory_kv"): m = "memory_kv_" + m[len("memory_"):]
            if m in ids: hit.add(m)
    return hit


def largest_remainder(w, n):
    w = {k: v for k, v in w.items() if v}
    if not w or n <= 0: return {}
    tot = sum(w.values()); raw = {k: n * v / tot for k, v in w.items()}; out = {k: max(1, int(r)) for k, r in raw.items()}
    for k in sorted(raw, key=lambda k: (raw[k] - int(raw[k]), k), reverse=True):
        if sum(out.values()) >= n: break
        out[k] += 1
    return out


def draw(split, rows, closed, excluded):
    """Stratified draw for one split; returns {id: meta} and a shortfall report."""
    pop = collections.Counter((category(r["id"]), r["base_think"]) for r in rows)
    sel, short = {}, {}
    for cap, (nw, nr) in QUOTA[split].items():
        for outcome, n in (("wrong", nw), ("right", nr)):
            q = largest_remainder({s: pop[(s, outcome)] for s in CAP[cap]}, n)
            for s, k in q.items():
                elig = sorted(r["id"] for r in rows if category(r["id"]) == s and r["base_think"] == outcome
                              and family(r["id"]) not in closed and family(r["id"]) not in excluded)
                random.Random(f"0:{split}:{s}:{outcome}").shuffle(elig)
                for i in elig[:k]: sel[i] = {"capability": cap, "subcategory": s, "stratum": outcome, "family": family(i)}
                if len(elig) < k: short[f"{s}:{outcome}"] = (k, len(elig))
    for r in rows:
        i = r["id"]
        if category(i) == "memory_kv" and scenario(i) in MEMORY[split] and i not in excluded_items(split):
            sel[i] = {"capability": "memory", "subcategory": "memory_kv", "stratum": r["base_think"], "family": family(i)}
    return sel, short


def excluded_items(split): return DEFECTIVE if split == "eval_set_v1" else set()


def nat_acc(rows):
    by = collections.defaultdict(list)
    for r in rows: by[category(r["id"])].append(r["base_think"] == "right")
    sub = {s: round(sum(v) / len(v), 4) for s, v in by.items()}
    cap = {}
    for c, subs in CAP.items():
        v = [x for s in subs for x in by[s]]; cap[c] = round(sum(v) / len(v), 4)
    return sub, cap, {s: len(v) for s, v in by.items()}


def write(split, sel, rows_by_id, pool, nat, sha, inspected_n):
    sub_acc, cap_acc, sub_n = nat
    comp = collections.Counter((v["capability"], v["subcategory"], v["stratum"]) for v in sel.values())
    ids_kaggle = collections.defaultdict(list)
    for i, v in sorted(sel.items()): ids_kaggle[v["subcategory"]].append({"bfcl_id": i, "label": v["stratum"]})
    scen = {scenario(i) for i, v in sel.items() if v["subcategory"] == "memory_kv"}
    items = {}
    for i, v in sorted(sel.items()):
        x = dict(pool["items"][i]); x.pop("train_ids", None); x.update(v); items[i] = x
    man = {"name": split, "frozen": datetime.date.today().isoformat(), "seed": 0, "use": SPLIT_DOC[split],
           "rule": __doc__.split("Rule")[1].split("Writes")[0].strip(), "design": "docs/methodology/01_test_set.md",
           "labels": "base_think = bnb-4bit Gemma 4 E2B, thinking on, greedy, bfcl-eval 2026.3.23 (pool_v0, Kaggle runs "
                     "cs682-eval-base-think, cs682-label-think-candidates, cs682-label-think-seeds)",
           "source": {"file": str(POOL_CSV.relative_to(ROOT)), "sha256": sha, "ids": len(rows_by_id)},
           "inspected_ids_excluded_by_family": inspected_n if split == "eval_set_v1" else 0,
           "defective_excluded": sorted(excluded_items(split) & set(rows_by_id)),
           "n": len(sel), "per_capability_stratum": {f"{c}:{s}": n for (c, s), n in sorted(
               collections.Counter((v["capability"], v["stratum"]) for v in sel.values()).items())},
           "composition": {f"{c}:{s}:{o}": n for (c, s, o), n in sorted(comp.items())},
           "natural_base_accuracy": {"per_subcategory": sub_acc, "per_capability": cap_acc, "pool_items": sub_n,
                                     "note": "pool_v0 covers every in-scope BFCL item except 100 unlabelled multi_turn_base; "
                                             "used to reweight the strata to the natural distribution"},
           "ids": dict(ids_kaggle), "items": items,
           "memory_prereqs": {k: v for k, v in pool.get("memory_prereqs", {}).items() if k.split("-")[1] in scen}}
    json.dump(man, open(OUT / f"{split}.json", "w"), indent=1, ensure_ascii=False)
    cols = ["id", "capability", "base_think", "base_nothink", "error_type", "teacher"]
    rr = [dict(rows_by_id[i], capability=v["capability"]) for i, v in sel.items()]
    freq = collections.Counter(r["error_type"] for r in rr if r["base_think"] == "wrong")
    nat = lambda s: [int(t) if t.isdigit() else t for t in re.split(r"(\d+)", s)]
    rr.sort(key=lambda r: (r["base_think"] == "right", -freq.get(r["error_type"], 0), r["error_type"], list(CAP).index(r["capability"]), nat(r["id"])))
    with open(OUT / f"{split}.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols); w.writeheader(); w.writerows({k: r.get(k, "") for k in cols} for r in rr)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--dry-run", action="store_true"); a = ap.parse_args()
    if not a.dry_run and any((OUT / f"{s}.json").exists() for s in QUOTA):
        sys.exit("eval_set_v1.json / dev_v1.json are frozen; delete them by hand only to rebuild")
    rows = list(csv.DictReader(open(POOL_CSV))); by = {r["id"]: r for r in rows}
    seen = inspected(set(by))
    twin_par = {i for r in rows if r.get("train_twin_ids") for i in [r["id"]]}
    bad_fam = {family(i) for i in seen | twin_par | (DEFECTIVE & set(by))}
    ev, s1 = draw("eval_set_v1", rows, set(), bad_fam)
    closed = {family(i) for i in ev} | {f"memory:{s}" for s in MEMORY["eval_set_v1"]}
    dv, s2 = draw("dev_v1", rows, closed, {family(i) for i in twin_par})
    closed2 = closed | {family(i) for i in dv} | {f"memory:{s}" for s in MEMORY["dev_v1"]}
    assign = {i: "eval_set_v1" if i in ev else "dev_v1" if i in dv else "held_back" if family(i) in closed2 else "train_source"
              for i in by}
    c = collections.Counter(assign.values())
    for name, sel, sh in (("eval_set_v1", ev, s1), ("dev_v1", dv, s2)):
        cs = collections.Counter((v["capability"], v["stratum"]) for v in sel.values())
        print(f"{name}: {len(sel)} items", {f"{k[0]}:{k[1]}": n for k, n in sorted(cs.items())}, "shortfall" if sh else "", sh or "")
    print(f"inspected ids {len(seen)}, twin parents {len(twin_par)}, families excluded from eval_set_v1 {len(bad_fam)}")
    tw = collections.Counter((category(i).startswith("memory"), by[i]["base_think"]) for i, s in assign.items() if s == "train_source")
    print("assignment", dict(c), "| train_source wrong:", sum(n for (m, o), n in tw.items() if o == "wrong"))
    if a.dry_run: print("dry run: nothing written"); return
    pool = json.load(open(POOL_JSON)); sha = hashlib.sha256(POOL_CSV.read_bytes()).hexdigest(); nat = nat_acc(rows)
    write("eval_set_v1", ev, by, pool, nat, sha, len(seen)); write("dev_v1", dv, by, pool, nat, sha, 0)
    json.dump({"rule": "see eval_set_v1.json rule", "counts": dict(c), "assigned_to": dict(sorted(assign.items()))},
              open(OUT / "assignment_v1.json", "w"), indent=0)
    print("wrote data/eval/{eval_set_v1,dev_v1}.{json,csv}, data/eval/assignment_v1.json")


if __name__ == "__main__":
    main()
