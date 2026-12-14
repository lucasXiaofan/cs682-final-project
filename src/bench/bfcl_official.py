"""Official bfcl-eval harness (multi_turn_base, memory_kv/vector/rec_sum, ...) driven by OUR model registry.
Any model in src/configs/models.json becomes selectable by BFCL. Results -> $BFCL_PROJECT_ROOT/{result,score}/<model>/... (run_v4_local.sh sets it to <experiment>/raw)
Usage: python -m src.bench.bfcl_official generate --model lmstudio-gemma-4-e2b --test-category memory_kv ...
       (all other bfcl CLI args pass through)
"""
import json, os, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[2]
os.environ.setdefault("BFCL_PROJECT_ROOT", str(ROOT / "data" / "results" / "_scratch"))   # run scripts set this to <experiment>/raw
RESULTS = pathlib.Path(os.environ["BFCL_PROJECT_ROOT"]); RESULTS.mkdir(parents=True, exist_ok=True)

from bfcl_eval.constants import model_config as mc
from bfcl_eval.model_handler.api_inference.openai_completion import OpenAICompletionsHandler
from src.llm.registry import load_config
from .types import CaseResult

import threading
_cur = threading.local()

def _lp_tokens(choice):
    lp = getattr(choice, "logprobs", None)
    toks = (getattr(lp, "content", None) or []) if lp else []
    return [{"token": t.token, "logprob": t.logprob, "top": [{"token": x.token, "logprob": x.logprob} for x in (t.top_logprobs or [])]} for t in toks]

class RegistryHandler(OpenAICompletionsHandler):
    """Same as BFCL's OpenAI handler but base_url / key / model / extra_body come from src/configs/models.json."""
    def _cfg(self): return load_config()[self.registry_name]
    def _build_client_kwargs(self):
        c = load_config()[self.registry_name]
        return {"base_url": c["base_url"], "api_key": os.environ.get(c.get("api_key_env", ""), c.get("api_key", "none")), "timeout": 900}
    def inference(self, test_entry, *a, **k):
        _cur.id, _cur.n = test_entry["id"], 0          # remember which test case the API calls belong to
        return super().inference(test_entry, *a, **k)

    def _save_logprobs(self, api_response):
        ch = api_response.choices[0]; toks = _lp_tokens(ch)
        _cur.n = getattr(_cur, "n", 0) + 1
        if not toks: return
        rec = {"id": getattr(_cur, "id", "?"), "call": _cur.n, "final": not (ch.message.tool_calls or []),
               "content": ch.message.content, "tokens": toks}
        with open(RESULTS / "logprobs.jsonl", "a") as f: f.write(json.dumps(rec) + "\n")

    def _parse_query_response_FC(self, api_response):
        """BFCL's parser drops the text answer when the server returns `tool_calls: []` (LM Studio does).
        Use the text content whenever there are no real tool calls."""
        m = api_response.choices[0].message
        if self._cfg().get("top_logprobs"): self._save_logprobs(api_response)
        out = super()._parse_query_response_FC(api_response)
        if not (m.tool_calls or []):
            out["model_responses"] = m.content or ""
            out["tool_call_ids"] = []
        return out

    def _query_FC(self, inference_data):
        msg, tools = inference_data["message"], inference_data["tools"]
        inference_data["inference_input_log"] = {"message": repr(msg), "tools": tools}
        kw = {"messages": msg, "model": self.model_name, "temperature": self.temperature, "max_tokens": 4096,
              "extra_body": self._cfg().get("extra_body", {})}
        if tools: kw["tools"] = tools
        if self._cfg().get("top_logprobs"): kw["logprobs"] = True; kw["top_logprobs"] = self._cfg()["top_logprobs"]
        return self.generate_with_backoff(**kw)

def register_models():
    for name, c in load_config().items():
        if c.get("kind", "openai_compat") != "openai_compat": continue
        mc.MODEL_CONFIG_MAPPING[name] = mc.ModelConfig(
            model_name=c["model"], display_name=name, url=c["base_url"], org="local", license="n/a",
            model_handler=RegistryHandler, input_price=None, output_price=None, is_fc_model=True, underscore_to_dot=True)

def collect(model: str, category: str) -> list[CaseResult]:
    """Merge BFCL's result + score files for one category into human-readable CaseResult records."""
    rf = next(RESULTS.glob(f"result/{model}/**/*{category}_result.json"), None)
    if rf is None: return []
    sf = next(RESULTS.glob(f"score/{model}/**/*{category}_score.json"), None)
    fails = {}
    if sf:
        for l in list(open(sf))[1:]:
            d = json.loads(l); fails[d["id"]] = d
    from bfcl_eval.utils import load_dataset_entry
    entries = {e["id"]: e for e in load_dataset_entry(category)}
    gts = _gt_map(category)
    out = []
    for l in open(rf):
        r = json.loads(l); e = entries.get(r["id"], {})
        q = _question_text(e)
        f = fails.get(r["id"])
        err = (f or {}).get("error", {})
        out.append(CaseResult(r["id"], category, model, q, json.dumps(gts.get(_gt_key(r["id"]), "(no ground truth file)"))[:600], _fmt_result(r["result"]),
                              correct=(sf is not None and f is None), reason=(_txt(err.get("error_message", "")) if f else ("(not scored yet)" if sf is None else "")),
                              latency_s=_total(r.get("latency", 0)),
                              trace=[{"error_type": err.get("error_type"), "details": json.dumps(err.get("details", {}))[:1500]}] if f else []))
    return out

def _question_text(entry):
    """Last user message of the entry (memory entries start with a system message holding answer-format rules)."""
    msgs = [m for turn in entry.get("question", []) for m in (turn if isinstance(turn, list) else [turn])]
    users = [m.get("content", "") for m in msgs if isinstance(m, dict) and m.get("role") == "user"]
    return users[0] if users else ""

def _gt_key(i):
    import re
    return re.sub(r"^memory_(kv|vector|rec_sum)_", "memory_", i)

def _txt(x):
    return " ".join(map(str, x)) if isinstance(x, list) else str(x)

def _total(x):
    """BFCL latency may be a number or nested lists of numbers."""
    return sum(_total(i) for i in x) if isinstance(x, list) else (x or 0)

def _fmt_result(res):
    """Flatten nested [turn][step][call] results into readable lines."""
    if isinstance(res, str): return res
    lines = []
    for ti, turn in enumerate(res if isinstance(res, list) else [res]):
        steps = turn if isinstance(turn, list) else [turn]
        for si, step in enumerate(steps):
            calls = step if isinstance(step, list) else [step]
            txt = "; ".join((f"{k}({v})" if isinstance(c, dict) else str(c)) for c in calls for k, v in (c.items() if isinstance(c, dict) else [("", c)]))
            if txt: lines.append(f"turn {ti+1}.{si+1}: {txt}")
    return "\n".join(lines) or "(empty)"

def _gt_map(category):
    from bfcl_eval.utils import load_ground_truth_entry
    try: return {g["id"]: g.get("ground_truth", g) for g in load_ground_truth_entry(category)}
    except Exception: return {}

if __name__ == "__main__":
    register_models()
    from bfcl_eval.__main__ import cli
    cli()


def pick_ids(category: str, n):
    """First n QUESTION ids of a category, plus the prerequisite (memory replay) entries they depend on.
    BFCL memory categories list prereq entries first; a question only works if its prereqs are generated too."""
    from bfcl_eval.utils import load_dataset_entry
    E = load_dataset_entry(category); byid = {e["id"]: e for e in E}
    qs = [e for e in E if "prereq" not in e["id"]]; qs = qs if n == "all" else qs[: int(n)]
    ids = {e["id"] for e in qs}
    for e in qs: ids.update(e.get("depends_on", []))
    return sorted(ids, key=list(byid).index)


def final_logprobs():
    """{case id: tokens of the LAST text output (the final answer)} from raw/logprobs.jsonl, if the model logged any."""
    f = RESULTS / "logprobs.jsonl"; out = {}
    if f.exists():
        for l in open(f):
            r = json.loads(l)
            if r["final"]: out[r["id"]] = {"content": r["content"], "tokens": r["tokens"]}
    return out
