"""Accepted trajectories -> Gemma 4 SFT rows, two variants with byte-identical calls/answers:

  call   assistant messages without reasoning; rendered with the official template, enable_thinking=False
         (= how the student is run at test: BFCL prompt mode, thinking off)
  think  every assistant message keeps the teacher's reasoning in Gemma's thought channel; enable_thinking=True.
         The official template only renders thoughts after the LAST user message (tool results are user messages in prompt
         mode), so for training we open that gate for every assistant step; at inference only the current step thinks.

Each row: {id, type, category, variant, messages, text}. `text` has NO leading <bos> (the tokenizer adds it).
Train with Unsloth `train_on_responses_only(instruction_part="<|turn>user\\n", response_part="<|turn>model\\n")`.
"""
import functools, re

from .common import ROOT, chat

TEMPLATE = ROOT / "src" / "configs" / "gemma4_chat_template.jinja"
GATE = "{%- set thinking_gate = (loop.index0 > ns_turn.last_user_idx) or (preserve_thinking and message.get('tool_calls')) -%}"
MAX_THOUGHT_CHARS = 1200


@functools.lru_cache(maxsize=2)
def template(all_steps_think):
    import jinja2
    src = TEMPLATE.read_text()
    if all_steps_think:
        assert GATE in src; src = src.replace(GATE, "{%- set thinking_gate = true -%}")
    env = jinja2.Environment(trim_blocks=True, lstrip_blocks=True, extensions=["jinja2.ext.loopcontrols"])
    env.globals["raise_exception"] = lambda m: (_ for _ in ()).throw(ValueError(m))
    return env.from_string(src)


def render(messages, think):
    t = template(think).render(messages=messages, bos_token="<bos>", enable_thinking=think, add_generation_prompt=False)
    return t[len("<bos>"):] if t.startswith("<bos>") else t


def compress_thought(text):
    """Keep thoughts short (the student has 2B effective params; long thoughts cost context and VRAM)."""
    if len(text) <= MAX_THOUGHT_CHARS: return text
    r = chat([{"role": "user", "content": "Rewrite this reasoning in at most 90 words, first person, plain sentences. Keep only the "
               "decisive facts and the decision. Do not add anything new.\n\n" + text}], reasoning=False, temperature=0.2, max_tokens=400)
    return r["content"].strip()


def rows_for(acc, filler=True):
    """filler=False (v4): a step without a thought gets no thought (no stock sentence) -- the pilot's filler taught skipping."""
    msgs = acc["conversation"]
    call = [{"role": m["role"], "content": m["content"]} for m in msgs]
    think = []
    for m in msgs:
        mm = {"role": m["role"], "content": m["content"]}
        if m["role"] == "assistant":
            th = (m.get("reasoning_short") or m.get("reasoning") or "").strip()
            if th or filler: mm["reasoning"] = th if th else "The request is clear; I answer directly."
        think.append(mm)
    base = {"id": acc["id"], "type": acc["type"], "category": acc["category"]}
    return ({**base, "variant": "call", "messages": call, "text": render(call, False)},
            {**base, "variant": "think", "messages": think, "text": render(think, True)})


def check_render():
    """The call-variant text must equal the official template's output; assistant turns must be '<|turn>model\\n'."""
    m = [{"role": "system", "content": "S"}, {"role": "user", "content": "Q"}, {"role": "assistant", "content": "[f(a=1)]"},
         {"role": "user", "content": "[{'role': 'tool'}]"}, {"role": "assistant", "content": "done", "reasoning": "r2"}]
    a = render([{k: v for k, v in x.items() if k != "reasoning"} for x in m], False)
    b = render(m, True)
    assert "<|turn>model\n[f(a=1)]<turn|>" in a and "<|channel>" not in a, a
    assert b.startswith("<|turn>system\n<|think|>") and "<|channel>thought\nr2\n<channel|>done" in b, b
    return a, b
