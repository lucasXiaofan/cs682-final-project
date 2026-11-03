"""Build the ONE json file we publish on Kaggle (dataset `langzhelu/cs682-bfcl-v3-v4`) from the raw files in data/.
    python data/kaggle_dataset/build.py      -> data/kaggle_dataset/cs682_bfcl_v3_v4.json
The file in this folder is byte-identical to the one on Kaggle (the notebook checks the BFCL package against it).
Every raw file is JSON-lines; here each becomes a list of objects under the same relative name.
"""
import hashlib, json, pathlib
D = pathlib.Path(__file__).resolve().parents[1]; OUT = pathlib.Path(__file__).with_name("cs682_bfcl_v3_v4.json")
V3 = ["simple", "multiple", "parallel", "parallel_multiple", "irrelevance"]
V4 = ["multi_turn_base", "memory"]                # the selected V4 categories

def jl(p): return [json.loads(l) for l in open(p) if l.strip()]
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()

files = {}
def add(p):
    p = D / p; files[str(p.relative_to(D))] = sha(p); return jl(p)

v3 = {c: {"questions": add(f"bfcl_v3_single_turn/BFCL_v3_{c}.json"),
          "answers": add(f"bfcl_v3_single_turn/possible_answer_BFCL_v3_{c}.json") if c != "irrelevance" else []} for c in V3}
v4 = {c: {"questions": add(f"bfcl_v4/BFCL_v4_{c}.json"), "answers": add(f"bfcl_v4/possible_answer/BFCL_v4_{c}.json")} for c in V4}
v4["memory"]["prereq_conversations"] = {p.stem: add(p.relative_to(D)) for p in sorted((D / "bfcl_v4/memory_prereq_conversation").glob("*.json"))}
v4["multi_turn_func_doc"] = {p.stem: add(p.relative_to(D)) for p in sorted((D / "bfcl_v4/multi_turn_func_doc").glob("*.json")) if p.stem != "web_search"}

out = {"name": "cs682-bfcl-v3-v4", "version": 1,
       "description": "BFCL V3 Python single-turn (5 categories) + BFCL V4 multi_turn_base and memory (questions, ground truth, "
                      "memory prerequisite conversations, multi-turn tool definitions). Source: bfcl-eval 2026.3.23 / gorilla-llm BFCL.",
       "counts": {**{f"v3/{c}": len(v["questions"]) for c, v in v3.items()}, **{f"v4/{c}": len(v4[c]["questions"]) for c in V4}},
       "source_sha256": files, "v3": v3, "v4": v4}
OUT.write_text(json.dumps(out, ensure_ascii=False))
print(OUT, f"{OUT.stat().st_size/1e6:.1f} MB", out["counts"])
