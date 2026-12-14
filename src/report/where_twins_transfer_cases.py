"""Dev_v1 case studies for the 'Where the Twins Transfer' page: base / E5 / placebo / DeepSeek on every dev item, plus all multi-turn twins."""
import json, glob, sys, ast, collections, os
from bfcl_eval.model_handler.utils import system_prompt_pre_processing_chat_model
S = sys.argv[1]; K = "data/results/kaggle/"
RUNS = {"base": "cs682-eval-base-think", "e5": "cs682-eval-twins280-deepseek-med-dev-v1", "placebo": "cs682-eval-placebo200-dev-v1"}
def J(s):
    if not isinstance(s, str): return s
    for f in (json.loads, ast.literal_eval):
        try: return f(s)
        except Exception: pass
    return s
dev = json.load(open("data/eval/dev_v1.json"))["items"]; dev = dev if isinstance(dev, list) else list(dev.values())
want = {x["id"] for x in dev}
res, err = {}, {}
for name, d in RUNS.items():
    res[name], err[name] = {}, {}
    for f in glob.glob(f"{K}{d}/bfcl/*/result/**/*_result.json", recursive=True):
        for l in open(f):
            r = json.loads(l)
            if r["id"] in want: res[name][r["id"]] = r
    for f in glob.glob(f"{K}{d}/bfcl/*/score/**/*_score.json", recursive=True):
        for l in open(f):
            r = json.loads(l)
            if r.get("id") in want: err[name][r["id"]] = r
    print(name, len(res[name]), "results", len(err[name]), "errors", file=sys.stderr)
corr = {n: {json.loads(l)["id"]: json.loads(l)["correct"] for l in open(f"{K}{d}/per_case.jsonl")} for n, d in RUNS.items() if n != "base"}

def short(v, n=4000):
    s = v if isinstance(v, str) else json.dumps(v, ensure_ascii=False)
    return s if len(s) <= n else s[:n] + f" … [{len(s) - n} more chars]"
def steps_from_log(log):
    """multi-turn / memory: list of turns, each {user, steps:[{out, note, tool}], state}"""
    turns, system = [], None
    for e in log:
        if isinstance(e, list):
            st = {x["class_name"]: x["content"] for x in e if isinstance(x, dict) and x.get("role") == "state_info"}
            if turns: turns[-1]["state"] = short(st, 3000)
            continue
        if not isinstance(e, dict): continue
        t = {"user": [], "steps": []}
        for m in e.get("begin_of_turn_query", []):
            if m["role"] == "system": system = m["content"]
            elif m["role"] == "user": t["user"].append(m["content"])
        for k in sorted([k for k in e if k.startswith("step_")], key=lambda k: int(k.split("_")[1])):
            s = {"out": "", "note": "", "tool": []}
            for m in e[k]:
                if m["role"] == "assistant": s["out"] = m["content"] if isinstance(m["content"], str) else json.dumps(m["content"])
                elif m["role"] == "handler_log": s["note"] = m.get("content", "") + (" " + m["error"] if m.get("error") else "")
                elif m["role"] == "tool": s["tool"].append(short(m["content"], 1500))
            t["steps"].append(s)
        turns.append(t)
    return system, turns
def error_of(e):
    if not e: return None
    er = e.get("error") or {}
    if isinstance(er, dict):
        return {"type": er.get("error_type"), "msg": er.get("error_message"), "details": short(er.get("details"), 3500)}
    return {"type": e.get("error_type"), "msg": short(er, 1500), "details": short({k: e[k] for k in ("model_result_decoded", "possible_answer") if k in e}, 2500)}

items = []
for x in dev:
    cap = x["capability"]; iid = x["id"]
    entry = J(x["entry"]); labels = J(x["labels"]); fail = J(x["failure"]); teach = J(x["teacher"]) or {}
    base_ok = x["stratum"] == "right"; e5 = corr["e5"].get(iid); pl = corr["placebo"].get(iid)
    out = {"id": iid, "cap": cap, "sub": x["subcategory"], "base_ok": base_ok, "e5_ok": e5, "pl_ok": pl,
           "ftype": (fail or {}).get("type") if isinstance(fail, dict) else None,
           "ftype_label": (fail or {}).get("label") if isinstance(fail, dict) else None,
           "gold": short(J(x["ground_truth"]), 5000),
           "teacher": {k: {"ok": v.get("correct"), "ans": short(v.get("answer"), 5000)} for k, v in teach.items() if isinstance(v, dict)}}
    runs = {}
    for n in RUNS:
        r = res[n].get(iid)
        ok = base_ok if n == "base" else corr[n].get(iid)
        d = {"ok": ok, "error": error_of(err[n].get(iid)) if not ok else None}
        if r is None:
            if n == "base":
                ba = J(x["base_answer"])
                if cap in ("multi_turn",) and isinstance(ba, list):
                    d["turns"] = [{"user": [], "steps": [{"out": st if isinstance(st, str) else json.dumps(st), "note": "", "tool": []} for st in (t if isinstance(t, list) else [t])]} for t in ba]
                    d["from_label"] = True
                else: d["raw"] = short(ba, 4000); d["from_label"] = True
                fe = (fail or {}).get("evidence") if isinstance(fail, dict) else None
                if not ok and fe: d["error"] = {"type": fe.get("checker_error_type"), "msg": short(fe.get("error"), 1500), "details": short({k: v for k, v in fe.items() if k not in ("checker_error_type", "error")}, 2500)}
            else: d["missing"] = True
        elif r.get("inference_log"):
            sysm, turns = steps_from_log(r["inference_log"]); d["turns"] = turns
            if sysm and "system" not in out: out["system"] = sysm
            if sysm and cap == "memory": d["system"] = sysm[sysm.rfind("\n]") + 2:].strip()
        else: d["raw"] = short(r["result"], 4000)
        runs[n] = d
    out["runs"] = runs
    if cap == "multi_turn":
        out["initial_config"] = short(entry.get("initial_config"), 6000); out["path"] = entry.get("path"); out["classes"] = entry.get("involved_classes")
    if "system" not in out and isinstance(entry, dict) and entry.get("function"):
        q = [dict(m) for m in entry["question"][0]]
        msgs = system_prompt_pre_processing_chat_model(q, entry["function"], iid)
        out["system"] = msgs[0]["content"]; out["user"] = [m["content"] for m in msgs[1:] if m["role"] == "user"]
    items.append(out)

# multi-turn training twins (280 set): full rows
T = json.load(open("data/train/twins.json"))["items"]
twins = []
for l in open("data/train/sft_twins280_deepseek_med/sft_think.jsonl"):
    r = json.loads(l)
    if r["capability"] != "multi_turn": continue
    t = T[r["id"]]; task = J(t["task"]); base = J(t["base"]) or []
    msgs = []
    for m in r["messages"]:
        c = m["content"] if isinstance(m["content"], str) else json.dumps(m["content"])
        role = "tool" if m["role"] == "user" and c.startswith("[{'role': 'tool'") else m["role"]
        msgs.append({"r": role, "c": c, **({"th": m["reasoning"]} if m.get("reasoning") else {})})
    twins.append({"id": r["id"], "role": r["role"], "ftype": (J(t["parent"]) or {}).get("error_type"), "trap": task.get("trap"),
                  "classes": task.get("classes"), "initial_config": short(task.get("initial_config"), 6000), "gold": short(task.get("gold"), 5000),
                  "base_why": [b.get("why") for b in base], "msgs": msgs, "tok": r.get("n_tokens")})
json.dump({"dev": items, "twins": twins}, (os.makedirs(S, exist_ok=True), open(f"{S}/cases.json", "w"))[1], ensure_ascii=False)
import os
c = collections.Counter((i["cap"], "fixed" if (not i["base_ok"] and i["e5_ok"]) else "broken" if (i["base_ok"] and not i["e5_ok"]) else "still wrong" if not i["base_ok"] else "kept") for i in items)
print(sorted(c.items()), len(twins), os.path.getsize(f"{S}/cases.json") / 1e6, "MB")
print(sum(1 for i in items if any(r.get("missing") for r in i["runs"].values())), "items with a missing run")
