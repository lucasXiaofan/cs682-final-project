"""v4 training-data plan: 70% targeted / 30% anchor quotas, nested 200 ⊂ 500 ⊂ 1000, reuse of verified v2/v3 rows, gap list.

  uv run python -m src.traingen.plan_v4 plan [--provisional]   # -> data/train/composition_v4.json (quotas, reuse, gaps)
  uv run python -m src.traingen.plan_v4 assemble               # reused + new (data/train/new_v4/accepted.jsonl) -> train_200_v4, train_800_v4

Quotas (docs/methodology/02_training_data.md, 05_updated_design.md), unit = slot (category; memory_kv split into W/R_archival/R_core/R_none/U):
  targeted 140 of 200: largest remainder over each category's base-WRONG count in the labelled pool (frozen test file "composition")
  anchor    60 of 200: largest remainder over each category's base-RIGHT stratum weight (BFCL share; protects natural accuracy)
  800 = 4 x 200 and 1000 = 5 x 200 in every cell; 500 = 200 + a nested 300 of the 800 (largest remainder of 2.5 x 200).
Reuse: rows of pilot_200_v2 (first) and train_800_v3 per slot; new rows of a slot are shared 1:4 between 200 and 800 (same origin mix). A row is NOT reusable if its think
rendering has a thought > 512 tokens in any turn or any rendering > 8,192 tokens (Gemma tokenizer of the downloaded base model).
Targeted vs. anchor is an allocation rule: a reused row of a slot fills that slot's targeted count first, then its anchor count.
New tasks (tasks_v4) are written only for the remaining gap; targeted new tasks aim at dev-split failure types.
"""
import argparse, collections, glob, json, os, random, sys

from .common import OUT, ROOT, read_jsonl, train_dir

D_SPLIT = {"W": 60, "R_archival": 45, "R_core": 10, "R_none": 15, "U": 20}
TEST = ROOT / "data/eval_sets/eval_ids_v4_bnb_w70.json"
OLD = [("pilot_200_v2", train_dir("pilot_200_v2")), ("train_800_v3", train_dir("train_800_v3"))]
NEW = OUT / "new_v4"
COMP = OUT / "composition_v4.json"
MAX_THOUGHT_TOK, MAX_LEN = 512, 8192
N200, TARGETED = 200, 140


def lr(weights, n):
    tot = sum(weights.values()); raw = {k: n * w / tot for k, w in weights.items()} if tot else {k: 0 for k in weights}
    out = {k: int(v) for k, v in raw.items()}
    for k in sorted(raw, key=lambda k: (raw[k] - out[k], k), reverse=True)[: n - sum(out.values())]: out[k] += 1
    return out


def split_memory(q):
    """category quota dict -> slot quota dict (memory_kv -> memory_kv:<slot> by D_SPLIT)."""
    out = {c: v for c, v in q.items() if c != "memory_kv"}
    for s, v in lr(D_SPLIT, q.get("memory_kv", 0)).items(): out[f"memory_kv:{s}"] = v
    return out


def pool_counts(provisional):
    if TEST.exists():
        T = json.load(open(TEST)); return T["composition"], T["weights"], TEST.name
    if not provisional: sys.exit(f"{TEST.name} not frozen yet; run src.scripts.build_test_set_bnb first, or use --provisional")
    from src.bench.natural import weights_from_pool
    lab = {}
    for p in sorted(glob.glob(str(ROOT / "data/results/kaggle/cs682-*-think*/per_case.jsonl"))):
        if "base-think" not in p and "label-think" not in p: continue
        for r in read_jsonl(p): lab.setdefault(r["id"], (r["category"], r["correct"]))
    comp = collections.defaultdict(lambda: {"pool_wrong": 0, "pool_right": 0})
    for c, ok in lab.values(): comp[c]["pool_right" if ok else "pool_wrong"] += 1
    comp = dict(comp)
    return comp, weights_from_pool({c: {"wrong": v["pool_wrong"], "right": v["pool_right"]} for c, v in comp.items()}), f"PROVISIONAL: {len(lab)} labelled items"


def quotas(comp, weights):
    tg = split_memory(lr({c: v["pool_wrong"] for c, v in comp.items()}, TARGETED))
    an = split_memory(lr({c: weights[c]["right"] for c in comp}, N200 - TARGETED))
    slots = sorted(set(tg) | set(an))
    q200 = {s: {"targeted": tg.get(s, 0), "anchor": an.get(s, 0)} for s in slots}
    tot200 = {s: q200[s]["targeted"] + q200[s]["anchor"] for s in slots}
    q500 = lr({s: tot200[s] for s in slots}, 500)
    for s in slots: q500[s] = max(tot200[s], min(5 * tot200[s], q500[s]))
    assert sum(q500.values()) == 500, sum(q500.values())
    return {s: {**q200[s], "n200": tot200[s], "n500": q500[s], "n800": 4 * tot200[s], "n1000": 5 * tot200[s]} for s in slots}


_tok = None
def ntok(text):
    global _tok
    if _tok is None:
        from transformers import AutoTokenizer
        snap = glob.glob(os.path.expanduser("~/.cache/huggingface/hub/models--unsloth--gemma-4-E2B-it-unsloth-bnb-4bit/snapshots/*/"))
        _tok = AutoTokenizer.from_pretrained(snap[0] if snap else "unsloth/gemma-4-E2B-it-unsloth-bnb-4bit")
    return len(_tok(text, add_special_tokens=True)["input_ids"])


def reusable_rows():
    """Old rows with both renderings, tagged with origin, slot and why not reusable (if so)."""
    out = []
    for name, d in OLD:
        acc = {r["id"]: r for r in read_jsonl(d / "accepted.jsonl")}
        call = {r["id"]: r for r in read_jsonl(d / "sft_call.jsonl")}; think = {r["id"]: r for r in read_jsonl(d / "sft_think.jsonl")}
        for i, a in acc.items():
            if i not in call or i not in think: continue
            th = max([ntok(m.get("reasoning", "")) for m in think[i]["messages"] if m["role"] == "assistant"] or [0])
            L = max(ntok(call[i]["text"]), ntok(think[i]["text"]))
            why = "thought > 512 tokens" if th > MAX_THOUGHT_TOK else "row > 8192 tokens" if L > MAX_LEN else ""
            out.append({"id": i, "origin": f"reused:{name}", "slot": a["slot"], "type": a["type"], "category": a["category"],
                        "max_thought_tokens": th, "max_tokens": L, "excluded": why})
    return out


def cmd_plan(a):
    comp, weights, src = pool_counts(a.provisional)
    Q = quotas(comp, weights)
    rows = reusable_rows()
    by = collections.defaultdict(list)
    for r in rows:
        if not r["excluded"]: by[r["slot"]].append(r)
    plan, gaps = {}, {}
    for s, q in Q.items():
        have = by.get(s, [])[: q["n1000"]]           # v2 rows first (read order), so they land in the 200 set
        gap = q["n1000"] - len(have)                 # new rows, shared 1:4 between 200 and 800 so both sets have the same origin mix
        g200 = min(q["n200"], round(gap / 5)); g800 = gap - g200
        r200 = have[: q["n200"] - g200]; r800 = have[q["n200"] - g200:]
        plan[s] = {**q, "reused_200": [r["id"] for r in r200], "reused_800": [r["id"] for r in r800], "new_200": g200, "new_800": g800}
        if g200 or g800:
            n_new = g200 + g800; tg_left = max(0, 5 * q["targeted"] - (len(r200) + len(r800)))   # reused rows fill targeted first
            gaps[s] = {"new_200": g200, "new_800": g800, "new_targeted": min(n_new, tg_left), "new_anchor": n_new - min(n_new, tg_left)}
    tot = lambda k: sum(len(v[k]) if isinstance(v[k], list) else v[k] for v in plan.values())
    summary = {"reused": tot("reused_200") + tot("reused_800"), "new": tot("new_200") + tot("new_800"),
               "reused_200": tot("reused_200"), "new_200": tot("new_200"), "reused_800": tot("reused_800"), "new_800": tot("new_800"),
               "excluded_old_rows": dict(collections.Counter(r["excluded"] for r in rows if r["excluded"])),
               "old_rows_unused": sum(len(by[s]) for s in by) - (tot("reused_200") + tot("reused_800"))}
    out = {"rule": __doc__.split("Quotas")[1].split("New tasks")[0].strip(), "counts_from": src, "summary": summary,
           "slots": plan, "gaps": gaps, "old_rows": rows}
    json.dump(out, open(COMP, "w"), indent=1)
    print(f"counts from: {src}\n{'slot':26s} {'tg':>3} {'an':>3} {'n200':>4} {'n500':>4} {'n800':>4} {'reuse':>5} {'new':>4}")
    for s, p in plan.items():
        print(f"{s:26s} {p['targeted']:3d} {p['anchor']:3d} {p['n200']:4d} {p['n500']:4d} {p['n800']:4d} "
              f"{len(p['reused_200']) + len(p['reused_800']):5d} {p['new_200'] + p['new_800']:4d}")
    print(json.dumps(summary)); print("wrote", COMP.relative_to(ROOT))


def cmd_assemble(_):
    P = json.load(open(COMP))
    if "PROVISIONAL" in P["counts_from"]: sys.exit("composition_v4.json is provisional; re-run `plan` on the frozen test set first")
    old = {}
    for name, d in OLD:
        for v in ("call", "think"):
            for r in read_jsonl(d / f"sft_{v}.jsonl"): old[(r["id"], v)] = {**r, "origin": f"reused:{name}"}
    new = collections.defaultdict(list)
    for r in read_jsonl(NEW / "sft_call.jsonl"): new[r.get("slot") or r["category"]].append(r["id"])
    newrows = {(r["id"], v): {**r, "origin": "new:v4"} for v in ("call", "think") for r in read_jsonl(NEW / f"sft_{v}.jsonl")}
    sets = {"train_200_v4": [], "train_800_v4": []}; rng = random.Random(0)
    for s, p in P["slots"].items():
        ids200 = p["reused_200"] + new[s][: p["new_200"]]; ids800 = p["reused_800"] + new[s][p["new_200"]: p["new_200"] + p["new_800"]]
        assert len(ids200) == p["n200"] and len(ids800) == p["n800"], f"{s}: need {p['n200']}/{p['n800']}, have {len(ids200)}/{len(ids800)} (generate the gap first)"
        in500 = set(rng.sample(ids800, p["n500"] - p["n200"]))
        for i, k in enumerate(ids200): sets["train_200_v4"].append((s, k, "targeted" if i < p["targeted"] else "anchor", True))
        for i, k in enumerate(ids800): sets["train_800_v4"].append((s, k, "targeted" if i < 4 * p["targeted"] else "anchor", k in in500))
    for name, items in sets.items():
        d = OUT / name; d.mkdir(parents=True, exist_ok=True)
        for v in ("call", "think"):
            with open(d / f"sft_{v}.jsonl", "w") as f:
                for s, k, role, i5 in items:
                    r = old.get((k, v)) or newrows[(k, v)]
                    f.write(json.dumps({**r, "slot": s, "role": role, "in500": i5}, ensure_ascii=False) + "\n")
        print(name, len(items), dict(collections.Counter(old.get((k, "call"), {}).get("origin", "new:v4") for _, k, _, _ in items)),
              "in500:", sum(i5 for *_, i5 in items))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    p = sp.add_parser("plan"); p.add_argument("--provisional", action="store_true")
    sp.add_parser("assemble")
    a = ap.parse_args(); {"plan": cmd_plan, "assemble": cmd_assemble}[a.cmd](a)


if __name__ == "__main__":
    main()
