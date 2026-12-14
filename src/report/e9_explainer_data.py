"""Data for the E9 explainer page (docs/pages/2026-12-08_e9_why_multiturn_fails.html), written to docs/pages/2026-12-08_e9_data.json.

    uv run python -m src.report.e9_explainer_data [replay_dir]

Q1 (same app): the trading app as BFCL shows it and as training shows it (renamed BrokerageAPI), one dev_v1 TradingBot item,
one teacher training row on BrokerageAPI, and base / placebo / E9 (M4) runs on the dev item. Q2 (new app): BFCL's
VehicleControlAPI, the train_source parent the twin was written from, the HomeHub twin task and its teacher row (in E6), and
base / placebo / E6 / E9 runs on one dev_v1 VehicleControl item. Only dev_v1 and train_source items are read: no eval_set_v1 item.
replay_dir (optional) holds base.json / m4.json / probe.json from a local replay of the step where M4 runs out of thinking room.
"""
import glob, json, sys
from pathlib import Path

if __name__ != "__main__": raise ImportError("run as a script: uv run python -m src.report.e9_explainer_data <replay dir>")

from src.traingen.bfcl_apps_renamed import APPS

OUT = Path("docs/pages/2026-12-08_e9_data.json")
K = "data/results/kaggle/"
BF = ".venv/lib/python3.11/site-packages/bfcl_eval/data/"
Q1_DEV, Q2_DEV, Q2_PARENT = "multi_turn_base_107", "multi_turn_base_74", "multi_turn_base_76"
Q1_ROW, Q2_ROW = "multi_turn_base_ma31", "tw1_mt3"
RUNS = {"base": ["cs682-eval-base-think"], "placebo": ["cs682-eval-placebo200-dev-v1"],
        "e6": ["cs682-eval-twins512-deepseek-med-dev-v1"],
        "e9": ["cs682-eval-mtapps-m4-mt-apps-v1", "cs682-eval-mtapps-m4-mt-apps-v1-rest"]}

dev = {x["bfcl_id"] for x in json.load(open("data/eval/mt_apps_v1.json"))["ids"]["multi_turn_base"] if x["split"].startswith("dev")}
assert Q1_DEV in dev and Q2_DEV in dev
tests = {e["id"]: e for e in map(json.loads, open(BF + "BFCL_v4_multi_turn_base.json")) if e["id"] in (Q1_DEV, Q2_DEV, Q2_PARENT)}
gold = {e["id"]: e["ground_truth"] for e in map(json.loads, open(BF + "possible_answer/BFCL_v4_multi_turn_base.json")) if e["id"] in tests}


def functions(system):
    """BFCL prompt-mode system text -> (instruction text, [function docs])."""
    tag = "Here is a list of functions in json format that you can invoke.\n"
    head, rest = system.split(tag, 1)
    fns, end = json.JSONDecoder().raw_decode(rest.lstrip())
    out = []
    for f in fns:
        p = f.get("parameters", {})
        req = set(p.get("required", []))
        out.append({"name": f["name"], "desc": f.get("description", "").split("Tool description: ")[-1].replace(" Note that the provided function is in Python 3 syntax.", ""),
                    "params": [{"name": k, "type": v.get("type", ""), "desc": v.get("description", ""), "req": k in req}
                               for k, v in p.get("properties", {}).items()]})
    return head.strip(), out


def item(i):
    t = tests[i]
    return {"apps": t["involved_classes"], "state": t["initial_config"],
            "turns": [{"user": " ".join(m["content"] for m in turn if m["role"] == "user"), "gold": gold[i][k]} for k, turn in enumerate(t["question"])]}


def run(name, i):
    res = sco = None
    for d in RUNS[name]:
        for f in glob.glob(f"{K}{d}/bfcl/multi_turn_base/result/*/multi_turn/BFCL_v4_multi_turn_base_result.json"):
            for l in open(f):
                e = json.loads(l)
                if e["id"] == i: res = e
        for f in glob.glob(f"{K}{d}/bfcl/multi_turn_base/score/*/multi_turn/BFCL_v4_multi_turn_base_score.json"):
            for l in list(open(f))[1:]:
                e = json.loads(l)
                if e["id"] == i: sco = e
    correct = None
    for d in RUNS[name]:
        for x in map(json.loads, open(f"{K}{d}/per_case.jsonl")):
            if x["id"] == i: correct = bool(x["correct"])
    if res is None: return None
    turns = []
    for k, t in enumerate([t for t in res["inference_log"] if isinstance(t, dict)]):
        toks = res["output_token_count"][k]; toks = toks if isinstance(toks, list) else [toks]
        steps = []
        for s, key in enumerate(sorted([x for x in t if x.startswith("step_")], key=lambda x: int(x[5:]))):
            msgs = t[key]
            out = next((m["content"] for m in msgs if m["role"] == "assistant"), "")
            tools = [m["content"] for m in msgs if m["role"] == "tool"]
            steps.append({"out": out if isinstance(out, str) else json.dumps(out), "tools": tools, "tokens": toks[s] if s < len(toks) else None})
        turns.append(steps)
    err = (sco or {}).get("error") or {}
    return {"correct": correct, "turns": turns, "error": {"type": err.get("error_type"), "message": err.get("error_message"),
                                                          "missing": (err.get("details") or {}).get("missing_items")} if err else None}


def row(path, rid, tasks=None):
    r = next(x for x in map(json.loads, open(path)) if x["id"] == rid)
    ms = r["messages"]
    head, fns = functions(ms[0]["content"])
    turns, cur = [], None
    for m in ms[1:]:
        c = m["content"]
        if m["role"] == "user" and not c.lstrip().startswith("[{'role': 'tool'"):
            cur = {"user": c, "steps": []}; turns.append(cur)
        elif m["role"] == "user":
            cur["steps"][-1]["tools"].append(c)
        else:
            cur["steps"].append({"thought": m.get("reasoning") or "", "out": c, "tools": []})
    task = tasks.get(rid) if tasks else None
    return {"id": rid, "apps": r.get("apps"), "n_tokens": r["n_tokens"], "functions": fns, "instruction": head, "turns": turns,
            "task": task}


def dev_functions(i):
    for d in RUNS["placebo"]:
        for f in glob.glob(f"{K}{d}/bfcl/multi_turn_base/result/*/multi_turn/BFCL_v4_multi_turn_base_result.json"):
            for l in open(f):
                e = json.loads(l)
                if e["id"] == i:
                    q = e["inference_log"][1]["begin_of_turn_query"]
                    return functions(next(m["content"] for m in q if m["role"] == "system"))
    for f in glob.glob(f"{K}cs682-eval-base-think/bfcl/multi_turn_base/result/*/multi_turn/BFCL_v4_multi_turn_base_result.json"):
        for l in open(f):
            e = json.loads(l)
            if e["id"] == i:
                q = e["inference_log"][1]["begin_of_turn_query"]
                return functions(next(m["content"] for m in q if m["role"] == "system"))


mt_tasks = {t["task_id"]: t for t in map(json.loads, open("data/train/mtapps_v1/tasks.jsonl")) if t.get("valid", True)}
twins = json.load(open("data/train/twins.json"))["items"]
trading = APPS["BrokerageAPI"]
rename = [{"old": o, "new": n, "params": pm} for o, (n, pm) in trading[4].items()]

instr, q1_test_fns = dev_functions(Q1_DEV)
_, q2_test_fns = dev_functions(Q2_DEV)
_, parent_fns = dev_functions(Q2_PARENT)
q1_row = row("data/train/sft_mtapps105_deepseek_med/sft_think.jsonl", Q1_ROW, mt_tasks)
q2_row = row("data/train/sft_twins512_deepseek_med/sft_think.jsonl", Q2_ROW)
tw = twins[Q2_ROW]
q2_row["task"] = {k: tw["task"][k] for k in ("classes", "initial_config", "turns", "gold", "trap")}

D = {
    "instruction": instr,
    "q1": {"test_app": {"name": "TradingBot", "functions": q1_test_fns}, "train_app": {"name": "BrokerageAPI", "functions": q1_row["functions"]},
           "rename": rename, "dev": item(Q1_DEV), "row": {k: v for k, v in q1_row.items() if k not in ("functions", "instruction")},
           "runs": {n: run(n, Q1_DEV) for n in ("base", "placebo", "e9")}},
    "q2": {"test_app": {"name": "VehicleControlAPI + MathAPI", "functions": q2_test_fns},
           "parent": {**item(Q2_PARENT), "functions": parent_fns, "error_type": tw["parent"]["error_type"], "base": run("base", Q2_PARENT)},
           "twin_app": {"name": " + ".join(q2_row["apps"] or tw["task"]["classes"]), "functions": q2_row["functions"]},
           "row": {k: v for k, v in q2_row.items() if k not in ("functions", "instruction")},
           "dev": item(Q2_DEV), "runs": {n: run(n, Q2_DEV) for n in ("base", "placebo", "e6", "e9")}},
}

# ---- how often each model runs out of thinking room (2,048 tokens, empty answer), per problem type, dev_v1 only ----
CAP_RUNS = [("base model", "cs682-eval-base-think", "none", True), ("placebo", "cs682-eval-placebo200-dev-v1", "chat rows", False),
            ("E1 pilot", "cs682-eval-pilot200v2-dev-v1", "teacher only", False), ("E7", "cs682-eval-twins179-noanchor-dev-v1", "teacher only", False),
            ("E9 (M4)", "cs682-eval-mtapps-m4-mt-apps-v1*", "teacher only", False), ("E3a", "cs682-eval-twins103-deepseek-med-dev-v1", "with anchors", False),
            ("E5 (280)", "cs682-eval-twins280-deepseek-med-dev-v1", "with anchors", False), ("E8", "cs682-eval-twins277-memrenamed-dev-v1", "with anchors", False),
            ("E6 (512)", "cs682-eval-twins512-deepseek-med-dev-v1", "with anchors", False)]
DEV_CAT = {x["bfcl_id"]: c for c, xs in json.load(open("data/eval/dev_v1.json"))["ids"].items() for x in xs}
capab = lambda c: "relevance" if c in ("irrelevance", "live_irrelevance", "live_relevance") else "multi_turn" if c.startswith("multi_turn") else "memory" if c.startswith("memory") else "single_turn"


def _flat(r, t):
    if isinstance(r, list):
        for a, b in zip(r, t if isinstance(t, list) else [t] * len(r)): yield from _flat(a, b)
    else: yield r, t


def cap_rates():
    out = []
    for name, d, kind, whole in CAP_RUNS:   # the base run labelled the whole pool: use all of it (it covers only part of dev_v1)
        c = {}
        for f in glob.glob(f"{K}{d}/bfcl/*/result/**/*_result.json", recursive=True):
            if "prereq" in f: continue
            cat = f.split("/bfcl/")[1].split("/")[0]
            for l in open(f):
                e = json.loads(l)
                if not whole and e["id"] not in DEV_CAT: continue
                cp = capab(cat)
                for o, n in _flat(e["result"], e.get("output_token_count")):
                    o = o if isinstance(o, str) else json.dumps(o)
                    x = c.setdefault(cp, [0, 0]); x[1] += 1
                    x[0] += isinstance(n, (int, float)) and n >= 2048 and not o.strip()
        out.append({"name": name, "kind": kind, "scope": "whole labelled pool" if whole else "dev_v1", "by": c})
    return out


D["cap_rates"] = cap_rates()
D["anchor"] = row("data/train/sft_twins512_deepseek_med/sft_think.jsonl", "tw1_mt12")
D["anchor"].pop("functions"); D["anchor"].pop("instruction")

if len(sys.argv) > 1:
    rd = Path(sys.argv[1])
    strip = lambda s: s.replace("<|channel>thought\n", "").split("<channel|>")
    b, m = json.load(open(rd / "base.json")), json.load(open(rd / "m4.json"))
    D["q1"]["replay"] = {"turn": 0, "step": 1, "base": {"thought": strip(b["raw"])[0].strip(), "answer": strip(b["raw"])[1].replace("<turn|>", "").strip() if len(strip(b["raw"])) > 1 else "", "tokens": b["n_out"]},
                         "e9": {"thought": strip(m["raw"])[0].strip(), "answer": "", "tokens": m["n_out"]},
                         "probe": json.load(open(rd / "probe.json"))}
    D["q1"]["adapters"] = [json.load(open(f)) for t in ("base", "placebo", "e1", "e7", "e5", "e6", "e9") for f in [rd / f"multi_{t}.json"] if f.exists()]
    for a in D["q1"]["adapters"]: a["greedy"]["thought"] = a["greedy"]["thought"][:4000]
    if (rd / "anatomy_cs682-eval-base-think.json").exists():
        D["base_mt_failures"] = json.load(open(rd / "anatomy_cs682-eval-base-think.json"))
    if (rd / "apps.json").exists(): D["apps"] = json.load(open(rd / "apps.json"))
OUT.write_text(json.dumps(D, ensure_ascii=False))
print(OUT, OUT.stat().st_size, "bytes")
