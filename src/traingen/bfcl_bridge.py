"""Run the teacher through BFCL's OWN prompt-mode inference loop, and verify with BFCL's OWN checkers.

Why: the training rows must look exactly like what E2B sees at test (src/scripts/build_test_set.py, BFCL prompt mode):
system prompt = BFCL's function-calling prompt with the function JSON, tool results come back as a user message holding
repr([{'role': 'tool', 'name': <call>, 'content': <result>}]), consecutive same-role messages are merged (`to_gemma`).
We subclass BFCL's OpenAICompletionsHandler (prompting mode) and only swap the HTTP call for the OpenRouter teacher.
"""
import ast, contextlib, copy, io, os, re, sys, threading, time, types

from bfcl_eval.constants.enums import Language, ReturnFormat
from bfcl_eval.constants import executable_backend_config as ebc
from bfcl_eval.model_handler.api_inference.openai_completion import OpenAICompletionsHandler
from bfcl_eval.eval_checker.ast_eval.ast_checker import ast_checker
from bfcl_eval.eval_checker.multi_turn_eval.multi_turn_checker import multi_turn_checker
from bfcl_eval.eval_checker.multi_turn_eval.multi_turn_utils import is_empty_execute_response
from bfcl_eval.eval_checker.agentic_eval.agentic_checker import agentic_checker
from bfcl_eval.utils import _func_doc_language_specific_pre_processing, is_function_calling_format_output, is_empty_output

from .common import chat, clean_reply

MODEL_NAME = "cs682-teacher"     # BFCL-internal name (instance names in the multi-turn executor are derived from it)
_print_lock = threading.Lock()

from bfcl_eval.constants import model_config as _mc
_mc.MODEL_CONFIG_MAPPING[MODEL_NAME] = _mc.ModelConfig(   # same flags as the student (build_test_set.register_model)
    model_name=MODEL_NAME, display_name=MODEL_NAME, url="", org="cs682", license="n/a", model_handler=None,
    input_price=None, output_price=None, is_fc_model=False, underscore_to_dot=False)


def register_env_class(class_name, module_path):
    """Make BFCL's executor import OUR env class for `class_name` (process-local monkeypatch, nothing on disk)."""
    ebc.CLASS_FILE_PATH_MAPPING[class_name] = module_path
    import bfcl_eval.eval_checker.multi_turn_eval.multi_turn_utils as mtu
    mtu.CLASS_FILE_PATH_MAPPING[class_name] = module_path


def to_gemma(messages):
    """Identical to build_test_set.register_model.to_gemma: what the student actually receives at test."""
    out = []
    for m in messages:
        m = m if isinstance(m, dict) else {"role": m.role, "content": m.content}
        role = {"tool": "user"}.get(m.get("role"), m.get("role")); c = m.get("content") or ""
        if isinstance(c, list): c = "\n".join(x.get("text", "") for x in c if isinstance(x, dict))
        if out and out[-1]["role"] == role: out[-1]["content"] += "\n\n" + c
        else: out.append({"role": role, "content": c})
    return out


HINT_WRAP = "\n\n[Mentor's whisper, unseen by the user: {hint} Use it without mentioning it; reason in your own words.]"


HINT_MODE = os.environ.get("TWINHINT_MODE", "prefill")   # E12: "whisper" (v1, 2026-12-09: the 2B student narrated it) | "prefill"
PREFILL = {}   # user-message text -> hint; the student server opens the thought with the hint on that turn's first step


def add_hints(entry, hints):
    """E12 hints, one per user turn. Returns the exact strings added to the prompt, so strip_hints can remove them.
    whisper: hints[i] is appended to the last user message of turn i (v1; the student kept quoting the 'whisper').
    prefill: the prompt is untouched; the thought of turn i's first step starts with hints[i] (TeacherHandler)."""
    added = []; PREFILL.clear()
    for i, h in enumerate(hints or []):
        if not (h or "").strip() or i >= len(entry["question"]): continue
        m = next(m for m in reversed(entry["question"][i]) if m["role"] == "user")
        if HINT_MODE == "prefill": PREFILL[m["content"]] = h.strip(); continue
        s = HINT_WRAP.format(hint=h.strip()); m["content"] += s; added.append(s)
    return added


def turn_prefix(raw_messages):
    """The hint for this step if it is the first step of a hinted turn (the last message is that turn's user text)."""
    if not PREFILL or not raw_messages: return None
    last = raw_messages[-1]; last = last if isinstance(last, dict) else {"role": last.role, "content": last.content}
    c = last.get("content") or ""
    if last.get("role") != "user" or not isinstance(c, str): return None
    return next((h for k, h in PREFILL.items() if k and k in c), None)


def strip_hints(conv, added):
    for m in conv:
        if m.get("role") == "user":
            for s in added: m["content"] = m["content"].replace(s, "")
    return conv


def prep_functions(functions, category):
    """Same doc pre-processing BFCL applies on load (adds ' Note that the provided function is in Python 3 syntax.')."""
    return _func_doc_language_specific_pre_processing(copy.deepcopy(functions), category)


class TeacherHandler(OpenAICompletionsHandler):
    """BFCL prompt-mode handler whose 'model' is the OpenRouter teacher. Records every step for the training row."""

    def __init__(self, reasoning=True, temperature=0.6, max_tokens=6000, model=None):
        self._client_kwargs = {"api_key": "unused"}
        super().__init__(MODEL_NAME, temperature, MODEL_NAME, False)
        self.reasoning, self.max_tokens, self.teacher_model = reasoning, max_tokens, model
        self.steps = []              # [{messages_in (to_gemma), content, reasoning}]

    def _build_client_kwargs(self): return {"api_key": "unused", "base_url": "http://unused.invalid"}

    def _query_prompting(self, d):
        msgs = to_gemma(d["message"]); prefix = turn_prefix(d["message"])
        t0 = time.time()
        from .common import FALLBACK_MODEL
        for k in range(1 if self.teacher_model == FALLBACK_MODEL else 4):   # native tool syntax -> resample; Kimi: never (cost rule 2026-11-29)
            r = chat(msgs, reasoning=self.reasoning, temperature=min(1.0, self.temperature + 0.15 * k), max_tokens=self.max_tokens, model=self.teacher_model,
                     **({"prefix": prefix} if prefix else {}))
            content = clean_reply(r["content"])
            if not any(x in content for x in ("DSML", "<tool_call", "<|tool", "<｜tool", "function_calls>", "<|tool_calls_section")): break
        self.steps.append({"messages_in": msgs, "content": content, "reasoning": r["reasoning"].strip()})
        resp = types.SimpleNamespace(
            choices=[types.SimpleNamespace(message={"role": "assistant", "content": content})],
            usage=types.SimpleNamespace(prompt_tokens=r["usage"]["in"], completion_tokens=r["usage"]["out"]))
        resp.choices[0].message_content = content
        return resp, time.time() - t0

    def _parse_query_response_prompting(self, api_response):
        content = api_response.choices[0].message_content
        return {"model_responses": content,
                "model_responses_message_for_chat_history": {"role": "assistant", "content": content},
                "input_token": api_response.usage.prompt_tokens, "output_token": api_response.usage.completion_tokens}

    def conversation(self):
        """Final conversation in student format: last prompt + last reply; reasoning attached per assistant message."""
        if not self.steps: return []
        msgs = [dict(m) for m in self.steps[-1]["messages_in"]] + [{"role": "assistant", "content": self.steps[-1]["content"]}]
        k = 0
        for m in msgs:
            if m["role"] == "assistant":
                assert m["content"] == self.steps[k]["content"], "history drifted from recorded steps"
                if self.steps[k]["reasoning"]: m["reasoning"] = self.steps[k]["reasoning"]
                k += 1
        assert k == len(self.steps)
        return msgs


@contextlib.contextmanager
def quiet():
    """BFCL's loops print every step; silence stdout while they run (stderr stays for our own logs)."""
    with _print_lock:
        old = sys.stdout; sys.stdout = io.StringIO()
    try: yield
    finally:
        with _print_lock: sys.stdout = old


# ----------------------------------------------------------------------------------------------- rollouts
def _max_tokens(model, base):
    return base if not model or "deepseek" in model else 3 * base   # thinking models spend part of max_tokens on reasoning


def rollout_single(entry, reasoning=True, temperature=0.6, model=None):
    """entry = BFCL single-turn entry {id, question, function}. Returns (reply, conversation)."""
    h = TeacherHandler(reasoning, temperature, max_tokens=_max_tokens(model, 4000), model=model)
    e = copy.deepcopy(entry)
    with quiet(): reply, _meta = h.inference_single_turn_prompting(e, include_input_log=False)
    return reply, h.conversation()


def rollout_multi(entry, reasoning=True, temperature=0.6, model=None):
    """entry = BFCL multi-turn entry (multi_turn_base-like or memory_kv-like). Returns (per-turn replies, conversation, metadata)."""
    h = TeacherHandler(reasoning, temperature, max_tokens=_max_tokens(model, 6000), model=model)
    e = copy.deepcopy(entry)
    with quiet(): responses, meta = h.inference_multi_turn_prompting(e, include_input_log=False, exclude_state_log=True)
    return responses, h.conversation(), meta


# ----------------------------------------------------------------------------------------------- verifiers
_dec = None
def decoder():
    global _dec
    if _dec is None: _dec = TeacherHandler()
    return _dec


def one_list(reply):
    """Stricter than BFCL: the whole reply is ONE python list literal of calls (no fences, no prose, no `[..]\\n[..]`)."""
    t = reply.strip()
    if not (t.startswith("[") and t.endswith("]")): return False
    try: node = ast.parse(t, mode="eval").body
    except SyntaxError: return False
    return isinstance(node, ast.List) and all(isinstance(x, ast.Call) for x in node.elts) and len(node.elts) > 0


def verify_ast(reply, functions, gold, category):
    """BFCL AST check of `reply` vs our gold (BFCL possible_answer format) + one-list rule."""
    if not one_list(reply): return {"valid": False, "why": "not a single list of calls"}
    try: dec = decoder().decode_ast(reply, ReturnFormat.PYTHON, False)
    except Exception as e: return {"valid": False, "why": f"decode failed: {e}"}
    if not is_function_calling_format_output(dec): return {"valid": False, "why": "wrong output format"}
    r = ast_checker(functions, dec, gold, Language.PYTHON, category, MODEL_NAME)
    return {"valid": bool(r["valid"]), "why": "; ".join(map(str, r.get("error", []))) if not r["valid"] else ""}


def contains_call(reply):
    """BFCL relevance rule: does the reply decode into a (non-empty) call list?"""
    try: dec = decoder().decode_ast(reply, ReturnFormat.PYTHON, False)
    except Exception: return False
    return not is_empty_output(dec)


def verify_abstain(reply, max_chars=400):
    """Stricter than BFCL irrelevance: no decodable call, no '[' call-ish text, short plain-text reason."""
    t = reply.strip()
    if contains_call(t): return {"valid": False, "why": "reply decodes as a call"}
    if t.startswith("[") or "(" in t.split("\n")[0][:40] and "=" in t[:80]: return {"valid": False, "why": "call-like text"}
    if len(t) > max_chars or len(t) < 15: return {"valid": False, "why": f"length {len(t)}"}
    return {"valid": True, "why": ""}


def verify_ask(reply, ask_terms, max_chars=300):
    """v4 'ask' tasks (a fitting tool, a required value missing): no call, a short question that names the missing value
    (one of ask_terms, e.g. ["directory", "path", "folder"])."""
    t = reply.strip()
    if contains_call(t) or t.startswith("["): return {"valid": False, "why": "called instead of asking"}
    request = re.search(r"\b(please|could you|can you|would you|let me know|tell me|provide|specify|share|which|what)\b", t, re.I)
    if "?" not in t and not request: return {"valid": False, "why": "no question"}   # "Please provide X." is a valid ask
    if not 10 <= len(t) <= max_chars: return {"valid": False, "why": f"length {len(t)}"}
    if not any(w.lower() in t.lower() for w in ask_terms): return {"valid": False, "why": f"does not ask for {ask_terms}"}
    return {"valid": True, "why": ""}


def batched_dependency(conv):
    """v4 rule: a step must not hold a call whose argument value first appears in the tool result of an EARLIER call
    of the SAME step (the value could not have been known). Returns a reason string or ''. Works on the student-format
    conversation (assistant call list -> user message with repr([{'role': 'tool', 'name': <call>, 'content': <result>}]))."""
    seen = ""
    for k, m in enumerate(conv):
        c = m.get("content") or ""
        if m["role"] != "assistant" or not one_list(c):
            seen += c; continue
        calls = ast.parse(c.strip(), mode="eval").body.elts
        if len(calls) > 1 and k + 1 < len(conv):
            try: res = ast.literal_eval(conv[k + 1]["content"])
            except Exception: res = None
            if isinstance(res, list) and len(res) == len(calls):
                for j, call in enumerate(calls[1:], 1):
                    vals = [kw.value.value for kw in call.keywords if isinstance(kw.value, ast.Constant)]
                    for v in vals:
                        s = str(v)
                        if len(s) < 3 or s in seen: continue
                        if any(s in str(r.get("content", "")) for r in res[:j] if isinstance(r, dict)):
                            return f"batched dependent call: {ast.unparse(call)[:80]} uses {s!r} from an earlier result in the same step"
        seen += c
    return ""


def decode_turns(responses):
    """Same decoding as BFCL's multi-turn runner: per turn, the list of decoded call-lists of every step."""
    out = []
    for turn in responses:
        steps = []
        for item in turn:
            try:
                d = decoder().decode_execute(item, has_tool_call_tag=False)
                if is_empty_execute_response(d): continue
                steps.append(d)
            except Exception: continue
        out.append(steps)
    return out


def verify_multi_turn(responses, entry, gold_turns):
    """BFCL multi_turn_checker on our env + gold path, plus: every step that holds a call is a clean single list."""
    if len(responses) != len(gold_turns): return {"valid": False, "why": "force-terminated (turn count)"}
    for turn in responses:
        for item in turn[:-1]:
            if not one_list(item): return {"valid": False, "why": f"non-final step is not a single call list: {item[:80]!r}"}
        if turn and contains_call(turn[-1]): return {"valid": False, "why": "turn ended on a call (step limit)"}
    with quiet():
        r = multi_turn_checker(decode_turns(responses), gold_turns, entry, "multi_turn_base", MODEL_NAME + "_v")
    return {"valid": bool(r["valid"]), "why": "" if r["valid"] else f"{r.get('error_type')}: {str(r.get('error_message'))[:300]}"}


def verify_memory_answer(final_text, aliases):
    r = agentic_checker(final_text, aliases)
    return {"valid": bool(r["valid"]), "why": "" if r["valid"] else "answer string not found"}
