"""OpenAI-compatible local server that answers with an OpenRouter TEACHER, so BFCL's own eval loop
(kaggle/src/bfcl_run.py, the same one the base model is labelled with) can score the teacher on real BFCL items.

  uv run python -m src.llm.teacher_proxy <port> <openrouter model> [temperature]

Same message conversion as the student server (src/llm/mac_server.py to_gemma: tool results arrive as user text), so the
teacher sees exactly the prompt the student sees. The request's temperature / max_tokens are ignored (bfcl_run.py sends
greedy + the student's budget); the teacher uses its own (thinking models spend tokens on reasoning). Native tool syntax
(DSML, <tool_call>, ...) is not BFCL prompt format, so such replies are resampled, as in src/traingen/bfcl_bridge.py.
Every call is logged as one JSON line on stdout (model, seconds, tokens, cost).
"""
import json, sys, time, traceback
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from src.traingen.bfcl_bridge import to_gemma
from src.traingen.common import COST, FALLBACK_MODEL, chat, clean_reply

port, MODEL = int(sys.argv[1]), sys.argv[2]
TEMP = float(sys.argv[3]) if len(sys.argv) > 3 else 0.6
MAX_TOKENS = 8000 if "deepseek" in MODEL else 24000
NATIVE = ("DSML", "<tool_call", "<|tool", "<｜tool", "function_calls>", "<|tool_calls_section")


def answer(messages):
    msgs = to_gemma(messages)
    for k in range(1 if MODEL == FALLBACK_MODEL else 4):   # Kimi: one call, no resample (cost rule 2026-11-29)
        r = chat(msgs, reasoning=True, temperature=min(1.0, TEMP + 0.15 * k), max_tokens=MAX_TOKENS, model=MODEL)
        content = clean_reply(r["content"])
        if not any(x in content for x in NATIVE): break
    return content, r


class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass

    def _send(self, obj, code=200):
        b = json.dumps(obj).encode(); self.send_response(code); self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)

    def do_GET(self): self._send({"object": "list", "data": [{"id": "local", "object": "model"}]})

    def do_POST(self):
        req = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        t0 = time.time(); usd0 = COST["usd"]
        try: text, r = answer(req["messages"]); u = r["usage"]; reason = r["reasoning"]
        except Exception:   # the teacher failed after its own retries: an empty answer (scored wrong), never a crash of the BFCL loop
            traceback.print_exc(); text, u, reason = "", {"in": 0, "out": 0}, ""
        print(json.dumps({"model": MODEL, "t": round(time.time() - t0, 1), "in": u["in"], "out": u["out"],
                          "usd": round(COST["usd"] - usd0, 5), "reasoning_chars": len(reason), "text": text[:300]}), flush=True)
        self._send({"id": "x", "object": "chat.completion", "created": int(t0), "model": "local",
                    "choices": [{"index": 0, "finish_reason": "stop",
                                 "message": {"role": "assistant", "content": text, "reasoning_content": reason}}],
                    "usage": {"prompt_tokens": u["in"], "completion_tokens": u["out"], "total_tokens": u["in"] + u["out"]}})


print("ready", MODEL, port, flush=True)
ThreadingHTTPServer(("127.0.0.1", port), H).serve_forever()
