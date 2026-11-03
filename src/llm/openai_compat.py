"""Any OpenAI-compatible /chat/completions endpoint: LM Studio, OpenRouter, vLLM, llama.cpp, OpenAI."""
import json, os, time, urllib.request, urllib.error
from .base import LLM, LLMResponse

class OpenAICompatLLM(LLM):
    def __init__(self, name, base_url, model, api_key=None, api_key_env=None, extra_body=None, timeout=600, top_logprobs=0, **_):
        self.name, self.base_url, self.model = name, base_url.rstrip("/"), model
        self.api_key = os.environ.get(api_key_env) if api_key_env else api_key
        if api_key_env and not self.api_key: raise RuntimeError(f"set env var {api_key_env} for model {name}")
        self.extra_body, self.timeout, self.top_logprobs = extra_body or {}, timeout, top_logprobs

    def chat(self, messages, tools=None, max_tokens=2048, temperature=0.0):
        body = {"model": self.model, "messages": messages, "temperature": temperature, "max_tokens": max_tokens, **self.extra_body}
        if tools: body["tools"] = tools
        if self.top_logprobs: body["logprobs"] = True; body["top_logprobs"] = self.top_logprobs
        req = urllib.request.Request(self.base_url + "/chat/completions", json.dumps(body).encode(),
                                     {"Content-Type": "application/json", "Authorization": f"Bearer {self.api_key or 'none'}"})
        t0 = time.time()
        try: r = json.load(urllib.request.urlopen(req, timeout=self.timeout))
        except urllib.error.HTTPError as e: raise RuntimeError(f"{self.name}: HTTP {e.code} {e.read()[:300]!r}") from e
        m = r["choices"][0]["message"]; u = r.get("usage", {})
        return LLMResponse(
            content=m.get("content") or "",
            tool_calls=[{"id": t["id"], "name": t["function"]["name"], "arguments": t["function"]["arguments"]} for t in m.get("tool_calls") or []],
            reasoning=m.get("reasoning_content") or m.get("reasoning") or "",
            prompt_tokens=u.get("prompt_tokens", 0), completion_tokens=u.get("completion_tokens", 0), latency_s=time.time() - t0)
