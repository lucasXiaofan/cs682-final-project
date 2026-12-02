"""Ablation sets cut from an existing packaged twin set, rows copied byte for byte (no re-rendering, no new generation).

  uv run python -m src.traingen.subset_twins --src sft_twins280_deepseek_med --role targeted --name noanchor \
      --kaggle-user shashankbhatt
  -> data/train/sft_twins179_deepseek_med_noanchor/ + data/train/sft_twins179_deepseek_med_noanchor_manifest.json

Anchor ablation (2026-12-01): the 280-row DeepSeek set without its 101 anchors, to test whether anchors (the base's own passing
traces) reduce breaks. The manifest has the shape kaggle/notebooks/build.py:twin_train() reads.
Confound: fewer rows also means fewer optimizer steps at the fixed recipe (2 epochs, grad-accum 8).
"""
import argparse, collections, json, re

from .common import OUT


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", required=True, help="folder under data/train, e.g. sft_twins280_deepseek_med")
    ap.add_argument("--role", required=True, choices=("targeted", "anchor"), help="keep only rows with this role")
    ap.add_argument("--name", required=True, help="suffix for the new set, e.g. noanchor")
    ap.add_argument("--teacher", default="deepseek_med")
    ap.add_argument("--kaggle-user", default="langzhelu")
    a = ap.parse_args()
    src = OUT / a.src
    keep = {v: [l for l in open(src / f"sft_{v}.jsonl") if l.strip() and json.loads(l)["role"] == a.role]
            for v in ("call", "think")}
    rows = [json.loads(l) for l in keep["think"]]
    ids = sorted({r["id"] for r in rows}); n = len(ids)
    assert len(rows) == n, "one think row per twin expected"
    stem = re.sub(r"twins\d+", f"twins{n}", a.src)
    dst = OUT / f"{stem}_{a.name}"
    dst.mkdir(parents=True, exist_ok=True)
    for v, lines in keep.items(): (dst / f"sft_{v}.jsonl").write_text("".join(lines))
    slug = f"cs682-train-{dst.name.removeprefix('sft_').replace('_', '-')}"
    (dst / "dataset-metadata.json").write_text(json.dumps({
        "title": slug, "id": f"{a.kaggle_user}/{slug}", "licenses": [{"name": "CC-BY-SA-4.0"}],
        "subtitle": f"{n} BFCL-style twin rows: {a.role} only, cut from {a.src}"[:80],
        "description": f"CS682 ablation. The {a.role} rows of {a.src}, copied unchanged ({n} twins). "
                       "sft_think.jsonl / sft_call.jsonl, Gemma 4 chat template. Train with --types ABCD."}, indent=1))
    c = collections.Counter(f"{r['capability']}/{r['role']}" for r in rows)
    man = {"targeted_shared": ids if a.role == "targeted" else [], "anchors": ids if a.role == "anchor" else [],
           "teachers": [a.teacher], "max_tokens": 10240, "left_out_too_long": {}, "derived_from": a.src,
           "sets": {a.teacher: {"dir": str(dst.relative_to(OUT.parent.parent)), "slug": slug, "rows": n,
                                "by_capability_role": dict(sorted(c.items())), "max_tokens": max(r["n_tokens"] for r in rows)}}}
    (OUT / f"{dst.name}_manifest.json").write_text(json.dumps(man, indent=1))
    print(json.dumps(man["sets"], indent=1))


if __name__ == "__main__":
    main()
