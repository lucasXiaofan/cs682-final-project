"""Build docs/pages/2026-11-18_bfcl_case_atlas.html.
Usage: python src/report/case_atlas_page.py .   (repo root)
Pick one base-right and one base-wrong real test case per category from the frozen w70 test set,
with input, model output, ground truth and checker verdict. Writes cases.json next to this script."""
import json, glob, pathlib, re, sys

ROOT = pathlib.Path(sys.argv[1])
R = ROOT / "data/results/testset_labels_e2b_q4/raw"
D = ROOT / "data/bfcl_v4"
OUT = ROOT / "data/results/testset_labels_e2b_q4/case_atlas_cases.json"
PAGE = ROOT / "docs/pages/2026-11-18_bfcl_case_atlas.html"
TEMPLATE = pathlib.Path(__file__).with_name("case_atlas_template.html")

ids = json.load(open(ROOT / "data/eval_sets/eval_ids_v4_1003_w70.json"))
acc = json.load(open(ROOT / "docs/pages/base_model_acceptance.json"))

def jl(p): return [json.loads(l) for l in open(p) if l.strip()]
def one(pat): return glob.glob(str(R / pat), recursive=True)[0]

DATA_FILE = {c: f"BFCL_v4_{c}.json" for c in acc["per_category"]}
DATA_FILE["memory_kv"] = "BFCL_v4_memory.json"
PA_FILE = {c: f"BFCL_v4_{c}.json" for c in acc["per_category"]}
PA_FILE["memory_kv"] = "BFCL_v4_memory.json"

def mem_bfcl_id(i): return i.replace("memory_kv_", "memory_")

def compact_schema(fn):
    p = fn.get("parameters", {})
    props = {k: {kk: vv for kk, vv in v.items() if kk in ("type", "description", "enum", "default", "items")}
             for k, v in p.get("properties", {}).items()}
    for v in props.values():
        if isinstance(v.get("description"), str) and len(v["description"]) > 140: v["description"] = v["description"][:137] + "..."
    d = fn.get("description", "")
    d = d.replace(" Note that the provided function is in Python 3 syntax.", "")
    return {"name": fn["name"], "description": d[:220], "parameters": {"properties": props, "required": p.get("required", [])}}

def steps_from_log(turn_dict):
    out = []
    for k, v in turn_dict.items():
        if not k.startswith("step"): continue
        for e in v:
            if e.get("role") in ("assistant", "tool"):
                c = e["content"] if isinstance(e["content"], str) else json.dumps(e["content"])
                out.append({"role": e["role"], "content": c[:600]})
            elif e.get("role") == "handler_log":
                out.append({"role": "harness", "content": str(e["content"])[:200]})
    return out

def rel(path): return str(pathlib.Path(path).resolve().relative_to(ROOT.resolve()))

def line_of(path, key, value):
    """1-based line number of the JSONL record whose key == value (None if absent)."""
    for n, l in enumerate(open(path), 1):
        if l.strip() and json.loads(l).get(key) == value: return n
    return None

def exact_prompt(r):
    for e in r.get("inference_log", []):
        if isinstance(e, dict) and e.get("role") == "inference_input":
            return str(e["content"].get("message", e["content"]))[:6000]
    return None

MEM = R / "result/cs682-e2b-q4-prompt/agentic/memory/kv"
MEM_PREREQ = {x["id"]: x for x in jl(MEM / "BFCL_v4_memory_kv_prereq_result.json")}

def trunc(s, n): s = str(s); return s if len(s) <= n else s[:n] + f" …[+{len(s)-n} chars]"

def mem_chain(scenario, gt):
    """All prereq sessions of a scenario: user turns + model steps + keys written, then the final snapshot."""
    pdata = {x["id"].replace("memory_prereq_", "memory_kv_prereq_"): x for x in jl(D / f"memory_prereq_conversation/memory_{scenario}.json")}
    sids = sorted([k for k in MEM_PREREQ if f"-{scenario}-" in k], key=lambda k: int(k.rsplit("-", 1)[1]))
    gl = [g.lower() for g in gt]
    prev = {"core_memory": {}, "archival_memory": {}}
    sessions = []
    for sid in sids:
        r, d = MEM_PREREQ[sid], pdata[sid]
        logs = [t for t in r["inference_log"] if isinstance(t, dict)]
        turns = []
        for i, q in enumerate(d["question"]):
            user = q[0]["content"] if q else ""
            steps = steps_from_log(logs[i]) if i < len(logs) else []
            for s_ in steps: s_["content"] = trunc(s_["content"], 500 if s_["role"] == "assistant" else 300)
            turns.append({"user": trunc(user, 600), "has_fact": any(g in user.lower() for g in gl), "steps": steps})
        ck = MEM / f"memory_snapshot/prereq_checkpoints/{sid}.json"
        snap = json.load(open(ck)) if ck.exists() else prev
        added = {m: [k for k in snap.get(m, {}) if k not in prev.get(m, {}) or snap[m][k] != prev[m].get(k)] for m in ("core_memory", "archival_memory")}
        prev = snap
        calls = sum(len(re.findall(r"\w+_memory_\w+\(", s_["content"])) for t in turns for s_ in t["steps"] if s_["role"] == "assistant")
        text_replies = sum(1 for t in turns for s_ in t["steps"] if s_["role"] == "harness" and "Error decoding" in s_["content"])
        sessions.append({"id": sid, "topic": d.get("topic"), "turns": turns, "written": added, "n_calls": calls,
                         "n_text_replies": text_replies, "has_fact": any(t["has_fact"] for t in turns),
                         "checkpoint": rel(ck) if ck.exists() else None})
    final = json.load(open(MEM / f"memory_snapshot/{scenario}_final.json"))
    snap = {m: [{"key": k, "value": trunc(v, 2000 if any(g in str(v).lower() for g in gl) else 220), "has_fact": any(g in str(v).lower() for g in gl)} for k, v in final.get(m, {}).items()]
            for m in ("core_memory", "archival_memory")}
    return sessions, snap

def core_memory_snippet(sys_text):
    m = re.search(r"Here is the content of your Core Memory from previous interactions:\n(.*?)\n\n\n", sys_text, re.S)
    return (m.group(1).strip() if m else "")[:900]

cases = {}
for cat, st in acc["per_category"].items():
    test_ids = {x["bfcl_id"]: x["label"] for x in ids["ids"][cat]}
    res = {r["id"]: r for r in jl(ROOT / st["result_file"])}
    sc = {s["id"]: s for s in jl(ROOT / st["score_file"])[1:]}
    data = {}
    for it in jl(D / DATA_FILE[cat]):
        key = it["id"] if cat != "memory_kv" else it["id"].replace("memory_", "memory_kv_")
        data[key] = it
    pa = {}
    if (D / "possible_answer" / PA_FILE[cat]).exists():
        for a in jl(D / "possible_answer" / PA_FILE[cat]):
            key = a["id"] if cat != "memory_kv" else a["id"].replace("memory_", "memory_kv_")
            pa[key] = a
    # error type histogram among wrong items in the pool
    etypes = {}
    for s in sc.values():
        et = s.get("error_type") or (s.get("error") or {}).get("error_type") if isinstance(s.get("error"), dict) else s.get("error_type")
        etypes[et] = etypes.get(et, 0) + 1
    common = sorted(etypes.items(), key=lambda kv: -kv[1])
    # pick wrong: in test set, most common non-decoder error type if available, shortest prompt
    def plen(i): return len(json.dumps(data.get(i, {}).get("question", ""))) + len(json.dumps(data.get(i, {}).get("function", "")))
    wrong_ids = [i for i, l in test_ids.items() if l == "wrong" and i in sc]
    right_ids = [i for i, l in test_ids.items() if l == "right" and i in res and i not in sc]
    pref = [et for et, _ in common]
    def et_of(i):
        s = sc[i]; e = s.get("error")
        return s.get("error_type") or (e.get("error_type") if isinstance(e, dict) else None)
    wpick = None
    for et in pref:
        cand = [i for i in wrong_ids if et_of(i) == et]
        if cand: wpick = min(cand, key=plen); break
    if not wpick and wrong_ids: wpick = min(wrong_ids, key=plen)
    rpick = min(right_ids, key=plen) if right_ids else None
    if cat == "memory_kv" and "memory_kv_1-customer-1" in right_ids: rpick = "memory_kv_1-customer-1"
    in_test_right = bool(rpick)
    if not rpick:
        pool_right = [i for i in res if i not in sc]
        rpick = min(pool_right, key=plen) if pool_right else None
    # also pull a format-error example if it's a big share
    exs = []
    for label, i in (("right", rpick), ("wrong", wpick)):
        if not i: continue
        it, r, s = data[i], res[i], sc.get(i)
        ex = {"id": i, "label": label, "in_test": label == "wrong" or in_test_right}
        if cat in ("multi_turn_base",):
            ex["turns"] = [t[0]["content"] if t else "(no new user message)" for t in it["question"]]
            ex["classes"] = it.get("involved_classes")
            ex["initial_config"] = json.dumps(it.get("initial_config"))[:1200]
            logs = [t for t in r["inference_log"] if isinstance(t, dict)]
            ex["model_turns"] = [steps_from_log(t) for t in logs]
            ex["ground_truth"] = pa[i]["ground_truth"]
        elif cat == "memory_kv":
            ex["turns"] = [it["question"][0][0]["content"]]
            ex["scenario"] = it.get("scenario")
            log = r["inference_log"][0] if isinstance(r["inference_log"][0], dict) else r["inference_log"][-1]
            sysmsg = log["begin_of_turn_query"][0]["content"]
            ex["core_memory"] = core_memory_snippet(sysmsg)
            ex["model_turns"] = [steps_from_log(log)]
            ex["ground_truth"] = pa[i]["ground_truth"]
            ex["fact_source"] = pa[i].get("source", "")[:400]
            ex["final_tools"] = re.findall(r'"name": "(\w+)"', sysmsg)
            ex["sessions"], ex["snapshot"] = mem_chain(ex["scenario"], ex["ground_truth"])
        else:
            ex["turns"] = [it["question"][0][-1]["content"][:1200]]
            ex["functions"] = [compact_schema(f) for f in it["function"]][:4]
            ex["n_functions"] = len(it["function"])
            ex["model_output"] = r["result"] if isinstance(r["result"], str) else json.dumps(r["result"])
            ex["exact_prompt"] = exact_prompt(r)
            ex["ground_truth"] = pa[i]["ground_truth"] if i in pa else None
        bid = mem_bfcl_id(i) if cat == "memory_kv" else i
        dfile, afile = D / DATA_FILE[cat], D / "possible_answer" / PA_FILE[cat]
        refs = [{"what": "test item (question, tools)", "path": rel(dfile), "line": line_of(dfile, "id", bid)}]
        if afile.exists() and line_of(afile, "id", bid):
            refs.append({"what": "ground truth", "path": rel(afile), "line": line_of(afile, "id", bid)})
        refs.append({"what": "model output + inference_log (full trajectory, exact prompts)", "path": st["result_file"], "line": line_of(ROOT / st["result_file"], "id", i)})
        if s: refs.append({"what": "checker verdict", "path": st["score_file"], "line": line_of(ROOT / st["score_file"], "id", i)})
        else: refs.append({"what": "checker verdict: right items are not written to the score file (it lists only failures)", "path": st["score_file"], "line": None})
        if cat == "memory_kv":
            sc_ = ex["scenario"]
            refs += [{"what": f"earlier sessions: user side ({sc_})", "path": rel(D / f"memory_prereq_conversation/memory_{sc_}.json"), "line": None},
                     {"what": "earlier sessions: model side (tool calls), one line per session", "path": rel(MEM / "BFCL_v4_memory_kv_prereq_result.json"), "line": None},
                     {"what": "memory after each earlier session", "path": rel(MEM / "memory_snapshot/prereq_checkpoints") + "/", "line": None},
                     {"what": "memory the final question sees", "path": rel(MEM / f"memory_snapshot/{sc_}_final.json"), "line": None}]
        if cat == "multi_turn_base":
            refs.append({"what": "API docs given to the model", "path": rel(D / "multi_turn_func_doc") + "/", "line": None})
        ex["raw"] = refs
        if s:
            e = s.get("error")
            ex["eval"] = {"valid": False, "error_type": et_of(i),
                          "error": (e.get("error_message") if isinstance(e, dict) else (e if isinstance(e, list) else [str(e)])),
                          "details": json.dumps(e.get("details"))[:1500] if isinstance(e, dict) and e.get("details") else None}
        else:
            ex["eval"] = {"valid": True, "error_type": None, "error": None, "details": None}
        exs.append(ex)
    cases[cat] = {"n": st["n"], "right": st["right"], "wrong": st["wrong"],
                  "test_right": ids["composition"][cat]["test_right"], "test_wrong": ids["composition"][cat]["test_wrong"],
                  "error_types": common[:6], "examples": exs}
    print(cat, rpick, wpick, common[:3])

json.dump(cases, open(OUT, "w"), indent=1, ensure_ascii=False)
print(OUT, OUT.stat().st_size)

PAGE.write_text(TEMPLATE.read_text().replace("/*CASES*/", json.dumps(cases, ensure_ascii=False).replace("</", "<\\/")))
print(PAGE)
