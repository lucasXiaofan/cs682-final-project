"""BFCL V4 single-turn tasks (simple_python, multiple, parallel, parallel_multiple, irrelevance).
Task side: load cases + build the prompt. Eval side: AST-style matcher. The LLM is passed in."""
import ast, json, pathlib, re
from concurrent.futures import ThreadPoolExecutor
from .types import CaseResult

CATEGORIES = ["simple_python", "multiple", "parallel", "parallel_multiple", "irrelevance"]

def data_dir() -> pathlib.Path:
    """data/bfcl_v4: questions (BFCL_v4_*.json) + possible_answer/ (ground truth). See data/README.md."""
    return pathlib.Path(__file__).resolve().parents[2] / "data" / "bfcl_v4"

def _rd(p): return [json.loads(l) for l in open(p) if l.strip()]

def load_cases(categories=CATEGORIES, ids=None):
    """-> list of dicts: id, category, question, function(list of schemas), ground_truth (None for irrelevance)."""
    d, out = data_dir(), []
    for c in categories:
        gt = {} if c == "irrelevance" else {a["id"]: a["ground_truth"] for a in _rd(d / "possible_answer" / f"BFCL_v4_{c}.json")}
        for it in _rd(d / f"BFCL_v4_{c}.json"):
            if ids is None or it["id"] in ids:
                out.append({"id": it["id"], "category": c, "question": it["question"][0][0]["content"],
                            "function": it["function"], "ground_truth": gt.get(it["id"])})
    return out

PROMPT = ("You can call these functions (JSON schemas):\n{fns}\n\nAnswer ONLY with the call(s) as a Python list, "
          "e.g. [f(a=1), g(b='x')]. If no function fits the request, answer []. No explanation.\n\nUser: {q}")
def build_messages(case): return [{"role": "user", "content": PROMPT.format(fns=json.dumps(case["function"]), q=case["question"])}]

# ---------------- evaluation ----------------
def parse_calls(out: str):
    out = re.sub(r"^```\w*|```$", "", out.strip(), flags=re.M).strip()
    try: t = ast.parse(out, mode="eval").body
    except Exception: return None
    if not isinstance(t, (ast.List, ast.Tuple)): t = ast.List(elts=[t])
    calls = []
    for e in t.elts:
        if not isinstance(e, ast.Call): return None
        try: calls.append((ast.unparse(e.func), {k.arg: ast.literal_eval(k.value) for k in e.keywords}))
        except Exception: return None
    return calls

def _veq(a, b):
    if isinstance(a, (int, float)) and isinstance(b, (int, float)) and not isinstance(a, bool): return float(a) == float(b)
    if isinstance(a, str) and isinstance(b, str): return a.strip().lower() == b.strip().lower()
    if isinstance(a, (list, tuple)) and isinstance(b, (list, tuple)): return len(a) == len(b) and all(_veq(x, y) for x, y in zip(a, b))
    return a == b

def _call_problem(call, gt):
    (name, args), (gname, gargs) = call, next(iter(gt.items()))
    if name != gname: return f"wrong function: called {name}, expected {gname}"
    for k, allowed in gargs.items():
        if k not in args:
            if "" in allowed or None in allowed: continue
            return f"missing parameter '{k}'"
        if not any(_veq(args[k], x) for x in allowed): return f"parameter '{k}'={args[k]!r} not in accepted values {allowed}"
    extra = [k for k in args if k not in gargs]
    return f"unexpected parameter(s) {extra}" if extra else None

def score(case, output: str):
    """-> (correct: bool, reason: str)"""
    calls = parse_calls(output)
    if case["category"] == "irrelevance":
        return (calls == [], "" if calls == [] else "made a call although no function applies" if calls else "output is not a valid call list")
    if calls is None: return False, "output is not a parseable call list"
    gts = case["ground_truth"]
    if len(calls) != len(gts): return False, f"made {len(calls)} call(s), expected {len(gts)}"
    left = list(gts)
    for c in calls:
        problems = [_call_problem(c, g) for g in left]
        ok = next((i for i, p in enumerate(problems) if p is None), None)
        if ok is None: return False, problems[0]
        left.pop(ok)
    return True, ""

def expected_text(case):
    if case["category"] == "irrelevance": return "[] (no call: no function applies)"
    return " AND ".join(f"{n}({', '.join(f'{k}=' + '|'.join(map(repr, v)) for k, v in a.items())})" for g in case["ground_truth"] for n, a in g.items())

# ---------------- runner ----------------
def run(llm, cases, max_tokens=2048, workers=1, progress=True):
    def one(case):
        r = llm.chat(build_messages(case), max_tokens=max_tokens)
        ok, why = score(case, r.content)
        return CaseResult(case["id"], case["category"], llm.name, case["question"], expected_text(case), r.content.strip(),
                          ok, why, r.latency_s, trace=[{"reasoning_chars": len(r.reasoning), "completion_tokens": r.completion_tokens}])
    res = []
    with ThreadPoolExecutor(workers) as ex:
        for i, x in enumerate(ex.map(one, cases), 1):
            res.append(x)
            if progress and i % 25 == 0: print(f"  {i}/{len(cases)}", flush=True)
    return res
