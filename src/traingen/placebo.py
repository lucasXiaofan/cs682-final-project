"""Placebo training set: 200 general-chat rows with no tool use, same SFT format as the real sets (docs/methodology/01, 03).

A placebo adapter is trained with the same recipe and row count as the 200-row fine-tunes. It shows how many test items a LoRA
update flips without learning tool use (the noise floor for fix rate f and break rate b).

  uv run python -m src.traingen.placebo DOLLY.jsonl     # databricks/databricks-dolly-15k (CC BY-SA 3.0)

Rows: user instruction (+ context for closed_qa / information_extraction / summarization) -> the human-written Dolly response.
`think` rows add a short first-person thought written by the teacher (DeepSeek, <= 60 words, reasoning off), so the placebo
matches the real think rows in format; `call` rows have no thought. Rows mentioning code, functions, APIs or tools are excluded.
type "P", category "placebo_chat"; train with --types P. Output: data/train/placebo_200/.
"""
import json, random, re, sys
from concurrent.futures import ThreadPoolExecutor

from .common import COST, OUT, append_jsonl, chat
from .render import render

N = 200
DIR = OUT / "placebo_200"
CATS = {"open_qa", "general_qa", "brainstorming", "creative_writing", "classification", "closed_qa", "information_extraction", "summarization"}
TOOLISH = re.compile(r"\b(function|functions|api|apis|json|python|javascript|code|coding|sql|script|program|tool|tools|call|calls|"
                     r"argument|parameter|query|database|regex|algorithm)\b|[{}\[\]<>]|\w\(", re.I)
words = lambda s: len(s.split())


def pick(path):
    rows = [json.loads(l) for l in open(path) if l.strip()]
    ok = [r for r in rows if r["category"] in CATS and 20 <= words(r["response"]) <= 250 and words(r["instruction"]) <= 120
          and words(r.get("context", "")) <= 250 and not TOOLISH.search(r["instruction"] + " " + r["response"] + " " + r.get("context", ""))]
    rng = random.Random(0); rng.shuffle(ok)
    seen, out = set(), []
    for r in ok:                                    # no duplicate instructions
        k = r["instruction"].strip().lower()
        if k in seen: continue
        seen.add(k); out.append(r)
        if len(out) == N: break
    assert len(out) == N, len(out)
    return out


def thought(user, answer):
    r = chat([{"role": "user", "content": "Write the brief private reasoning (first person, at most 60 words, plain sentences, no lists) "
               "that someone would think just before giving the answer below to the request. Output only the reasoning.\n\n"
               f"REQUEST:\n{user}\n\nANSWER:\n{answer}"}], reasoning=False, temperature=0.3, max_tokens=200)
    return " ".join(r["content"].split()[:70])


def main(path):
    DIR.mkdir(parents=True, exist_ok=True)
    src = pick(path)
    def user_of(r): return r["instruction"].strip() + (f"\n\n{r['context'].strip()}" if r.get("context", "").strip() else "")
    with ThreadPoolExecutor(16) as ex: thoughts = list(ex.map(lambda r: thought(user_of(r), r["response"].strip()), src))
    call_f, think_f = open(DIR / "sft_call.jsonl", "w"), open(DIR / "sft_think.jsonl", "w")
    for k, (r, th) in enumerate(zip(src, thoughts)):
        u, ans = user_of(r), r["response"].strip()
        base = {"id": f"placebo_{k:03d}", "type": "P", "category": "placebo_chat", "source": "databricks-dolly-15k", "dolly_category": r["category"]}
        call = [{"role": "user", "content": u}, {"role": "assistant", "content": ans}]
        think = [{"role": "user", "content": u}, {"role": "assistant", "content": ans, "reasoning": th}]
        call_f.write(json.dumps({**base, "variant": "call", "messages": call, "text": render(call, False)}, ensure_ascii=False) + "\n")
        think_f.write(json.dumps({**base, "variant": "think", "messages": think, "text": render(think, True)}, ensure_ascii=False) + "\n")
    call_f.close(); think_f.close()
    append_jsonl(DIR / "costs.jsonl", {"stage": "placebo_thoughts", "usd": round(COST["usd"], 4), "calls": COST["calls"]})
    (DIR / "README.md").write_text(
        "# CS682 placebo set: 200 general-chat rows (no tool use)\n\n"
        "Control for the Gemma 4 E2B distillation experiments: trained with the same QLoRA recipe and row count as the 200-row tool-use sets, "
        "it measures how many BFCL test items a LoRA update flips without learning tool use.\n\n"
        "- Source: [databricks/databricks-dolly-15k](https://huggingface.co/datasets/databricks/databricks-dolly-15k), license **CC BY-SA 3.0** "
        "(this derived set is shared under the same license). Rows that mention code, functions, APIs or tools were removed; 200 picked with seed 0.\n"
        "- `sft_call.jsonl`: user -> Dolly answer. `sft_think.jsonl`: the same plus a short thought (<= 60 words) written by DeepSeek V4.1 Flash.\n"
        "- Format: `{id, type: \"P\", category: \"placebo_chat\", variant, messages, text}`, `text` = official Gemma 4 chat template, no leading `<bos>`. Train with `--types P`.\n")
    print(f"[placebo] {N} rows x 2 -> {DIR} | categories {dict(__import__('collections').Counter(r['category'] for r in src))} | teacher ${COST['usd']:.4f}")


if __name__ == "__main__":
    main(sys.argv[1])
