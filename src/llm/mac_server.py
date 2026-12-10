"""OpenAI-compatible chat server for unsloth/gemma-4-E2B-it-unsloth-bnb-4bit on Apple Silicon (MPS). Local twin of kaggle/src/server.py.

  python src/llm/mac_server.py PORT none MAX_SEQ THINK(0|1)       # needs torch, transformers==5.23.0, bitsandbytes==0.50.2

bitsandbytes' 4-bit matmul on MPS runs at ~1 tok/s, so at startup every Linear4bit (NF4) is replaced by an nn.Linear whose weight is
bitsandbytes' own `dequantize_4bit` of that layer in fp16, which is the tensor a T4 (fp16 compute) multiplies with on Kaggle. All other
weights are the checkpoint's own. Prompt rendering, greedy decoding and thought stripping are copied unchanged from kaggle/src/server.py,
so BFCL sees the same answer format. Measured: ~30 tok/s on an M6, vs 1.2 tok/s for native bnb on MPS.
Extra (not on Kaggle): the reply also carries the stripped thought as `reasoning_content`, and a request with temperature > 0
(optional `seed`) samples instead of greedy decoding, for student-written training trajectories.
"""
import glob, json, os, re, sys, threading, time, traceback
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

port, adapter, max_seq, think = int(sys.argv[1]), sys.argv[2], int(sys.argv[3]), sys.argv[4] == "1"
assert adapter == "none", "adapters: evaluate on Kaggle/CUDA (this server is for base-model labels)"
SNAP = os.environ.get("BNB_SNAPSHOT") or glob.glob(os.path.expanduser(
    "~/.cache/huggingface/hub/models--unsloth--gemma-4-E2B-it-unsloth-bnb-4bit/snapshots/*/"))[0]
DEV = "mps"


def load():
    import bitsandbytes as bnb, bitsandbytes.functional as F
    m = AutoModelForCausalLM.from_pretrained(SNAP, device_map=DEV, dtype=torch.float16)
    n = 0
    for name, mod in list(m.named_modules()):
        for cname, child in list(mod.named_children()):
            if isinstance(child, bnb.nn.Linear4bit):
                qs = getattr(child.weight, "quant_state", None)   # skipped modules (e.g. vision tower) load as plain bf16 weights
                w = (F.dequantize_4bit(child.weight.data, qs) if qs is not None else child.weight.data).to(torch.float16)
                lin = torch.nn.Linear(child.in_features, child.out_features, bias=child.bias is not None, device=DEV, dtype=torch.float16)
                lin.weight.data.copy_(w.reshape(child.out_features, child.in_features))
                if child.bias is not None: lin.bias.data.copy_(child.bias.data.to(torch.float16))
                setattr(mod, cname, lin); n += 1
    assert n > 0, "no Linear4bit layers found: is this the bnb-4bit checkpoint?"
    for p in m.parameters():   # non-quantized weights (embeddings, norms) load as bf16; a T4 runs them in fp16, and MPS rejects mixed matmuls
        if p.dtype == torch.bfloat16: p.data = p.data.to(torch.float16)
    m.config.quantization_config = None
    print(json.dumps({"snapshot": SNAP, "dequantized_nf4_layers": n, "device": DEV}), flush=True)
    return m.eval()


model = load()
tok = AutoTokenizer.from_pretrained(SNAP)
START, END = tok.convert_tokens_to_ids("<|channel>"), tok.convert_tokens_to_ids("<channel|>")
lock = threading.Lock()


# ---- copied from kaggle/src/server.py (keep identical) ----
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
# ---- end copy ----


def generate(messages, max_new, temperature=0.0, seed=None, prefix=None):
    """temperature 0 (BFCL default) = greedy, as on Kaggle; > 0 = sampling (student trajectories for training data)."""
    text = tok.apply_chat_template(to_gemma(messages), tokenize=False, add_generation_prompt=True, enable_thinking=think)
    if prefix and think: text += "<|channel>thought\n" + prefix.strip() + "\n"   # E12: the thought opens with the hint
    ids = tok(text, return_tensors="pt", add_special_tokens=False).to(DEV)
    n = ids["input_ids"].shape[-1]
    if n + 16 > max_seq: return "", "", n, 0
    sample = {"do_sample": True, "temperature": float(temperature), "top_p": 1.0, "top_k": 0} if temperature else {"do_sample": False}
    with lock, torch.no_grad():
        if seed is not None: torch.manual_seed(int(seed))
        out = model.generate(**ids, max_new_tokens=min(max_new, max_seq - n), **sample)
        gen = out[0][n:].tolist()
        del out, ids
        if DEV == "mps": torch.mps.empty_cache()   # the MPS cache otherwise grows with every new sequence length (39 GB after a day)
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
        except Exception as e:   # e.g. MPS out of memory under PYTORCH_MPS_HIGH_WATERMARK_RATIO: an error, never an empty reply
            traceback.print_exc(); torch.mps.empty_cache()   # (an empty 200 would be scored as a base failure and mislabel the twin)
            print(json.dumps({"t": round(time.time() - t0, 2), "error": f"{type(e).__name__}: {str(e)[:200]}"}), flush=True)
            return self._send({"error": {"message": f"{type(e).__name__}: {str(e)[:500]}"}}, 503)
        print(json.dumps({"t": round(time.time() - t0, 2), "in": n_in, "out": n_out, "thought_chars": len(thought),
                          "mps_gb": round(torch.mps.driver_allocated_memory() / 2**30, 1), "text": text[:300]}), flush=True)
        self._send({"id": "x", "object": "chat.completion", "created": int(t0), "model": "local",
                    "choices": [{"index": 0, "finish_reason": "stop",
                                 "message": {"role": "assistant", "content": text, "reasoning_content": thought}}],   # BFCL reads only content
                    "usage": {"prompt_tokens": n_in, "completion_tokens": n_out, "total_tokens": n_in + n_out}})


print("ready", flush=True)
ThreadingHTTPServer(("127.0.0.1", port), H).serve_forever()
