"""OpenAI-compatible chat server around Gemma 4 E2B (Unsloth 4-bit, optional LoRA adapter). One process per GPU.

  python server.py PORT MODEL_ID ADAPTER_DIR|none MAX_SEQ THINK(0|1)

BFCL prompt mode: tool docs are in the system prompt, the model writes `[func(a=1), ...]`, tool results come back as
user text. Greedy decoding. THINK=1 renders the prompt with enable_thinking=True and strips the thought channel
(`<|channel>thought ... <channel|>`) from the reply, so BFCL only sees the answer. An unfinished thought = empty answer.
Embedded into the Kaggle eval notebook by kaggle/notebooks/build.py; do not import from the repo.
"""
import json, re, sys, time, threading, traceback
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from unsloth import FastModel
import torch

port, model_id, adapter, max_seq, think = int(sys.argv[1]), sys.argv[2], sys.argv[3], int(sys.argv[4]), sys.argv[5] == "1"
model, proc = FastModel.from_pretrained(model_name=adapter if adapter != "none" else model_id,
                                        max_seq_length=max_seq, load_in_4bit=True, dtype=None)
FastModel.for_inference(model)
tok = getattr(proc, "tokenizer", proc)
START, END = tok.convert_tokens_to_ids("<|channel>"), tok.convert_tokens_to_ids("<channel|>")
lock = threading.Lock()


def to_gemma(messages):
    """BFCL prompt-mode messages -> plain system/user/assistant text turns (tool results arrive as user text)."""
    out = []
    for m in messages:
        role = {"tool": "user"}.get(m.get("role"), m.get("role"))
        c = m.get("content") or ""
        if isinstance(c, list): c = "\n".join(x.get("text", "") for x in c if isinstance(x, dict))
        if out and out[-1]["role"] == role: out[-1]["content"] += "\n\n" + c
        else: out.append({"role": role, "content": c})
    return out


def split_thought(gen):
    """generated ids -> (thought, answer). No thought channel -> everything is the answer."""
    if END in gen:
        k = len(gen) - 1 - gen[::-1].index(END)
        return tok.decode(gen[:k], skip_special_tokens=True).strip(), tok.decode(gen[k + 1:], skip_special_tokens=True).strip()
    if START in gen:   # thought never closed (ran out of tokens): no answer
        return tok.decode(gen, skip_special_tokens=True).strip(), ""
    return "", tok.decode(gen, skip_special_tokens=True).strip()


def generate(messages, max_new, temperature=0.0, seed=None, prefix=None):
    """temperature 0 (what BFCL sends) = greedy; > 0 = sampling, for student-written training rows (2026-12-08, as mac_server)."""
    text = tok.apply_chat_template(to_gemma(messages), tokenize=False, add_generation_prompt=True, enable_thinking=think)
    if prefix and think: text += "<|channel>thought\n" + prefix.strip() + "\n"   # E12: the thought opens with the hint
    ids = tok(text, return_tensors="pt", add_special_tokens=False).to("cuda")
    n = ids["input_ids"].shape[-1]
    if n + 16 > max_seq: return "", "", n, 0
    with lock, torch.no_grad():
        if temperature and seed is not None: torch.manual_seed(int(seed))
        sample = {"do_sample": True, "temperature": float(temperature), "top_p": 1.0, "top_k": 0} if temperature else {"do_sample": False}
        out = model.generate(**ids, max_new_tokens=min(max_new, max_seq - n), **sample)
    gen = out[0][n:].tolist()
    if prefix and think: gen = [START] + gen   # the prefilled channel opener: no END = unfinished thought, no answer
    thought, answer = split_thought(gen)
    if prefix and think: thought = "thought\n" + prefix.strip() + "\n" + re.sub(r"^\s*thought\s*", "", thought, count=1)
    return thought, answer, n, len(gen)


class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass

    def _send(self, obj, code=200):
        b = json.dumps(obj).encode(); self.send_response(code); self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)

    def do_GET(self): self._send({"object": "list", "data": [{"id": "local", "object": "model"}]})

    def do_POST(self):
        req = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        t0 = time.time()
        try: thought, text, n_in, n_out = generate(req["messages"], req.get("max_tokens") or 1024, req.get("temperature") or 0.0, req.get("seed"),
                                                   req.get("thought_prefix"))
        except Exception:
            traceback.print_exc(); torch.cuda.empty_cache(); thought, text, n_in, n_out = "", "", 0, 0
        print(json.dumps({"t": round(time.time() - t0, 2), "in": n_in, "out": n_out, "thought_chars": len(thought),
                          "text": text[:300]}), flush=True)
        self._send({"id": "x", "object": "chat.completion", "created": int(t0), "model": "local",
                    "choices": [{"index": 0, "finish_reason": "stop", "message": {"role": "assistant", "content": text, "reasoning_content": thought}}],
                    "usage": {"prompt_tokens": n_in, "completion_tokens": n_out, "total_tokens": n_in + n_out}})


print("ready", flush=True)
ThreadingHTTPServer(("127.0.0.1", port), H).serve_forever()
