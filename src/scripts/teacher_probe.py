"""Teacher probe (docs/report/teacher_search.md): one call per twin, T 0.6, reasoning on, through the real twin checker;
thought length per model turn. Usage: uv run python -m src.scripts.teacher_probe <out.json> <openrouter model id>"""
import json, os, sys, time, statistics as st
os.environ["TWINS_SET"] = "v1"
sys.path.insert(0, ".")
from concurrent.futures import ThreadPoolExecutor
from src.traingen import twins, common as C
M = sys.argv[2]
ids = ["tw1_st2", "tw1_st3", "tw1_st4", "tw1_st5", "tw1_mem1", "tw1_mem3", "tw1_mem8", "tw1_mem9", "tw1_mt1", "tw1_mt4"]
T = {t["train_id"]: t for t in json.load(open(twins.DIR / "tasks.json"))}
def run(i):
    t0 = time.time(); v, conv = twins.solve(T[i], 900, 0.6, M)
    th = [len(m.get("reasoning") or "") for m in conv if m.get("role") == "assistant"]
    return {"id": i, "valid": v["valid"], "why": v["why"][:120], "steps": len(th), "thought_total": sum(th),
            "thought_per_step_median": st.median(th) if th else 0, "sec": round(time.time() - t0, 1),
            "reply": (conv[-1]["content"] if conv else "")[:200]}
with ThreadPoolExecutor(5) as ex: out = list(ex.map(run, ids))
json.dump({"rows": out, "cost": C.COST, "by_model": C.COST_BY_MODEL}, open(sys.argv[1], "w"), indent=1)
for r in out: print(r)
print("cost", C.COST)
