"""Pick the evaluation subsets from a baseline run.
 - single-turn 500: half baseline-WRONG (headroom: did fine-tuning fix them?) + half baseline-CORRECT (regression check),
   stratified by category.
 - V4-only 200: same idea over memory_* and multi_turn_base results.
Output: JSON {category: [ids]} plus a manifest describing how it was built.
"""
import json, random
from collections import defaultdict

def stratified(results, n_total, frac_wrong=0.5, seed=0):
    """results: list[CaseResult] from ONE baseline run. Returns {category: [ids]}."""
    rng, by = random.Random(seed), defaultdict(lambda: {"w": [], "c": []})
    for r in results: by[r.category]["w" if not r.correct else "c"].append(r.id)
    cats = sorted(by); per_cat = n_total // len(cats); out = {}
    for c in cats:
        w, k = by[c]["w"], by[c]["c"]; rng.shuffle(w); rng.shuffle(k)
        nw = min(len(w), round(per_cat * frac_wrong)); nk = min(len(k), per_cat - nw)
        nw = min(len(w), per_cat - nk)            # top up with wrong if correct pool is small
        out[c] = sorted(w[:nw] + k[:nk])
    return out
