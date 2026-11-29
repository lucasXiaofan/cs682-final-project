"""train_200_v4: quotas, reused-task pick and the list of tasks to write new. Plan: docs/plan/2026-11-28_train_v4_build_plan.md.

  uv run python -m src.traingen.select_v4          # -> data/train/tasks_v4/plan.json (re-run when new labels arrive)

Quotas (200 = 140 targeted + 60 anchor; unit = category, memory_kv split W/R_archival/R_core/R_none/U as in plan_v4.D_SPLIT):
  targeted: largest remainder over 0.5 x (category's share of pool WRONG items) + 0.5 x (its share of the natural wrong mass)
  anchor:   largest remainder over the category's natural RIGHT mass (BFCL size x right rate)
Labels: every thinking-on bnb run in LABEL_RUNS (src.scripts.build_test_set_bnb), first source wins.
Abstain categories (irrelevance, live_irrelevance) are split in thirds: off_topic / near_miss / ask (missing required value).
A reused abstain task is near_miss if >= 30% of its query words appear in its tools' names/descriptions, else off_topic.
Reused tasks come from tasks_v2 + tasks_v3 (already validated, leak-checked); thoughts are NOT reused: every task is solved again
by the student (run_v2 with TRAINGEN_SET=v4). New tasks (src/traingen/tasks_v4/new_*.py) fill: ask rows, missing near-miss rows,
one contrastive sibling per new near miss (counted in its call category), and multi_turn_base chains (NEW_CHAINS).
"""
import collections, json, random, re

from .common import OUT, ROOT, read_jsonl, train_dir
from .plan_v4 import D_SPLIT, lr
from src.bench.natural import BFCL_N
from src.scripts.build_test_set_bnb import LABEL_RUNS

DIR = OUT / "tasks_v4"
ABSTAIN = ("irrelevance", "live_irrelevance")
NEW_CHAINS = 8          # multi_turn_base tasks written new (value-dependent chains); the rest are reused
NEW_NEAR_MISS = {"irrelevance": 2, "live_irrelevance": 6}   # written new, each with a sibling call task
SIBLING_CAT = {"irrelevance": "simple_python", "live_irrelevance": "live_multiple"}
STOP = set("the a an of to in for is what how do i my and on with can are does at by from this that be it you me your".split())


def toks(s): return {w for w in re.findall(r"[a-z]+", s.lower()) if w not in STOP and len(w) > 2}


def overlap(t):
    ft = set()
    for f in t["functions"]: ft |= toks(f["name"].replace("_", " ").replace(".", " ") + " " + f.get("description", ""))
    q = toks(t["query"]); return len(q & ft) / max(1, len(q))


def labels():
    lab, used = {}, []
    for p in LABEL_RUNS:
        f = ROOT / p
        if not f.exists(): continue
        used.append(p)
        for r in read_jsonl(f): lab.setdefault(r["id"], (r["category"], r["correct"]))
    pool = collections.defaultdict(lambda: {"wrong": 0, "right": 0})
    for c, ok in lab.values(): pool[c]["right" if ok else "wrong"] += 1
    return dict(pool), used


def quotas(pool):
    W = sum(v["wrong"] for v in pool.values())
    wmass = {c: BFCL_N[c] * v["wrong"] / (v["wrong"] + v["right"]) for c, v in pool.items()}
    rmass = {c: BFCL_N[c] * v["right"] / (v["wrong"] + v["right"]) for c, v in pool.items()}
    blend = {c: 0.5 * pool[c]["wrong"] / W + 0.5 * wmass[c] / sum(wmass.values()) for c in pool}
    tg, an = lr(blend, 140), lr(rmass, 60)
    return {c: {"targeted": tg[c], "anchor": an[c], "n": tg[c] + an[c]} for c in sorted(pool, key=list(BFCL_N).index)}


def old_tasks():
    out = {}
    for s in ("tasks_v2", "tasks_v3"):
        for typ, f in (("A", "A_single.json"), ("B", "B_single.json"), ("C", "C_multiturn.json"), ("D", "D_personas.json")):
            for t in json.load(open(train_dir(s) / f)):
                out.setdefault(typ, []).append(dict(t, _origin=f"reused:{s}"))
    return out


def main():
    pool, used = labels(); Q = quotas(pool); T = old_tasks(); rng = random.Random(0)
    pick, new = {}, collections.Counter()
    need = {c: q["n"] for c, q in Q.items() if c != "memory_kv"}
    # abstain: thirds, near-miss partly new (with siblings in the call categories)
    kinds = {}
    for c in ABSTAIN:
        n = need[c]; third = {"off_topic": n - 2 * (n // 3), "near_miss": n // 3, "ask": n // 3}
        kinds[c] = third
        cand = [t for t in T["B"] if t["category"] == c]; rng.shuffle(cand)
        near = [t for t in cand if overlap(t) >= 0.3]; off = [t for t in cand if overlap(t) < 0.3]
        n_new_near = min(NEW_NEAR_MISS[c], third["near_miss"])
        took_near = near[: third["near_miss"] - n_new_near]
        new[f"{c}:near_miss"] = third["near_miss"] - len(took_near)
        new[f"{c}:ask"] = third["ask"]
        pick[c] = [dict(t, kind="near_miss") for t in took_near] + [dict(t, kind="off_topic") for t in off[: third["off_topic"]]]
        sib = SIBLING_CAT[c]; new[f"{sib}:sibling"] += new[f"{c}:near_miss"]
    # call categories (A) and live_relevance (B)
    for c, n in need.items():
        if c in ABSTAIN or c == "multi_turn_base": continue
        typ = "B" if c == "live_relevance" else "A"
        n_reuse = n - new.get(f"{c}:sibling", 0)
        cand = [t for t in T[typ] if t["category"] == c]; rng.shuffle(cand)
        pick[c] = cand[:n_reuse]
        if len(pick[c]) < n_reuse: new[f"{c}:gap"] = n_reuse - len(pick[c])
    # multi-turn: NEW_CHAINS new, rest reused
    cand = list(T["C"]); rng.shuffle(cand)
    n_new_c = min(NEW_CHAINS, need["multi_turn_base"])
    pick["multi_turn_base"] = cand[: need["multi_turn_base"] - n_new_c]; new["multi_turn_base:chain"] = n_new_c
    mem = lr(D_SPLIT, Q["memory_kv"]["n"])
    plan = {"rule": __doc__.split("\n\n")[1], "labels_from": used, "pool": pool,
            "quota": Q, "abstain_kinds": kinds, "memory_split": mem,
            "reused": {c: [t["task_id"] for t in v] for c, v in pick.items()},
            "reused_kind": {t["task_id"]: t.get("kind") for v in pick.values() for t in v if t.get("kind")},
            "new": {k: v for k, v in new.items() if v},
            "totals": {"reused_ABC": sum(map(len, pick.values())), "new": sum(new.values()), "memory": Q["memory_kv"]["n"]}}
    DIR.mkdir(parents=True, exist_ok=True)
    json.dump(plan, open(DIR / "plan.json", "w"), indent=1)
    print(json.dumps({k: plan[k] for k in ("labels_from", "abstain_kinds", "memory_split", "new", "totals")}, indent=1))
    print({c: q["n"] for c, q in Q.items()}, "sum", sum(q["n"] for q in Q.values()))


if __name__ == "__main__":
    main()
