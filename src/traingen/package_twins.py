"""Two-teacher SFT sets from the twin table (data/train/twins.json): one per teacher, same tasks, same anchors.

  uv run python -m src.traingen.package_twins            # -> data/train/sft_twins<N>_<teacher>/ for deepseek_med, gemma31b
  uv run python -m src.traingen.package_twins --teachers deepseek_med --kaggle-user shashankbhatt   # one teacher (final set)

Rows = every targeted twin that BOTH teachers solved (the teacher's passing conversation, its native reasoning unedited) +
every anchor (the base's own 3/3 passing trace, identical in both sets). So the two sets differ only in who wrote the
targeted rows. Rendered with render.rows_for(filler=False): a step without a thought gets none.
A twin whose row is longer than MAX_TOKENS (Gemma tokenizer, think variant) in EITHER set is left out of both, so the
two sets keep the same tasks (the training run would otherwise drop it from one set only).
With one teacher (--teachers deepseek_med, the final set since 2026-12-01) the rows are every targeted twin THAT teacher
solved + every anchor.
Row fields: {id, type, category, capability, role, teacher, thought_source, thought_per_turn, variant, messages, text}.
"""
import argparse, collections, json, statistics

from .common import OUT
from .render import rows_for

TEACHERS = ("deepseek_med", "gemma31b")
MAX_TOKENS = 10240          # the training notebook's MAX_LEN for these runs (the 8,192 default would drop 12 Gemma rows)
BASE_TOKENIZER = "unsloth/gemma-4-E2B-it-unsloth-bnb-4bit"
KAGGLE_USER = "langzhelu"


def passing(item, teacher):
    return next((a for a in item["teachers"].get(teacher, []) if a.get("valid") and a.get("conversation")), None)


def conv_of(x, T):
    return passing(x, T)["conversation"] if x["row"]["role"] == "targeted" else x["anchor_target"]


def main():
    global TEACHERS, KAGGLE_USER
    ap = argparse.ArgumentParser()
    ap.add_argument("--teachers", default=",".join(TEACHERS), help="comma list; targeted rows = twins ALL of them solved")
    ap.add_argument("--kaggle-user", default=KAGGLE_USER, help="owner written into dataset-metadata.json")
    a = ap.parse_args()
    TEACHERS, KAGGLE_USER = tuple(a.teachers.split(",")), a.kaggle_user
    from transformers import AutoTokenizer
    tok = AutoTokenizer.from_pretrained(BASE_TOKENIZER); tok = getattr(tok, "tokenizer", tok)
    ntok = lambda tid, x, T: len(tok(rows_for({"id": tid, "type": x["task"]["type"], "category": x["task"]["category"],
                                               "conversation": conv_of(x, T)}, filler=False)[1]["text"])["input_ids"]) + 1
    J = json.loads((OUT / "twins.json").read_text())
    items = J["items"]
    shared = sorted(t for t, x in items.items() if x["row"]["role"] == "targeted" and all(passing(x, T) for T in TEACHERS))
    anchors = sorted(t for t, x in items.items() if x["row"]["role"] == "anchor" and x.get("anchor_target"))
    toks = {t: {T: ntok(t, items[t], T) for T in TEACHERS} for t in shared + anchors}
    too_long = {t: v for t, v in toks.items() if max(v.values()) > MAX_TOKENS}
    shared = [t for t in shared if t not in too_long]; anchors = [t for t in anchors if t not in too_long]
    n = len(shared) + len(anchors)
    summary = {}
    for T in TEACHERS:
        d = OUT / f"sft_twins{n}_{T}"
        d.mkdir(parents=True, exist_ok=True)
        files = {v: open(d / f"sft_{v}.jsonl", "w") for v in ("call", "think")}
        stats = collections.defaultdict(list)
        for tid in shared + anchors:
            x = items[tid]
            role = x["row"]["role"]
            if role == "targeted":
                a = passing(x, T); conv, src, tpt = a["conversation"], T, a.get("thought_per_turn")
            else:
                conv, src, tpt = x["anchor_target"], "base", x["row"].get("anchor_thought")
            acc = {"id": tid, "type": x["task"]["type"], "category": x["task"]["category"], "conversation": conv}
            meta = {"capability": x["row"]["capability"], "role": role, "teacher": T, "thought_source": src,
                    "thought_per_turn": int(tpt) if str(tpt or "").isdigit() else tpt}
            meta["n_tokens"] = toks[tid][T]
            for row in rows_for(acc, filler=False):
                files[row["variant"]].write(json.dumps({**row, **meta}, ensure_ascii=False) + "\n")
            stats[(meta["capability"], role)].append(1)
        for f in files.values(): f.close()
        slug = f"cs682-train-twins{n}-{T.replace('_', '-')}"
        (d / "dataset-metadata.json").write_text(json.dumps({
            "title": slug, "id": f"{KAGGLE_USER}/{slug}", "licenses": [{"name": "CC-BY-SA-4.0"}],
            "subtitle": f"{n} BFCL-style twin trajectories, targeted rows by {T}"[:80],
            "description": (f"CS682 two-teacher comparison. {len(shared)} targeted twins solved by both DeepSeek V4.1 Flash (medium) and "
                            f"Gemma 4 31B, written here by {T}; {len(anchors)} anchors (the base model's own passing traces, identical "
                            "in both sets)." if len(TEACHERS) > 1 else
                            f"CS682 twin set. {len(shared)} targeted twins solved by {T}, {len(anchors)} anchors (the base model's own "
                            "passing traces).") + " sft_think.jsonl / sft_call.jsonl, Gemma 4 chat template. Train with --types ABCD."},
            indent=1))
        counts = collections.Counter(k for k, v in stats.items() for _ in v)
        summary[T] = {"dir": str(d.relative_to(OUT.parent.parent)), "slug": slug, "rows": n,
                      "by_capability_role": {f"{c}/{r}": counts[(c, r)] for c, r in sorted(counts)},
                      "max_tokens": max(toks[t][T] for t in shared + anchors)}
    (OUT / f"sft_twins{n}{'' if len(TEACHERS) > 1 else '_' + TEACHERS[0]}_manifest.json").write_text(json.dumps(
        {"targeted_shared": shared, "anchors": anchors, "teachers": list(TEACHERS), "max_tokens": MAX_TOKENS,
         "left_out_too_long": too_long, "sets": summary}, indent=1))
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main()
