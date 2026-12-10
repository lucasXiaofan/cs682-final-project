"""Interface features of BFCL's 8 multi-turn apps vs our 4 twin apps (functions, parameters, [Enum] parameters, list
parameters, refusal branches in the source). Input to the E9 explainer page.

    uv run python -m src.report.e9_app_features <out_dir>      # writes <out_dir>/apps.json
"""
import sys
import json,re,importlib,inspect
FD=".venv/lib/python3.11/site-packages/bfcl_eval/data/multi_turn_func_doc/"
SRC=".venv/lib/python3.11/site-packages/bfcl_eval/eval_checker/multi_turn_eval/func_source_code/"
B={"GorillaFileSystem":("gorilla_file_system.json","gorilla_file_system.py"),"MathAPI":("math_api.json","math_api.py"),"MessageAPI":("message_api.json","message_api.py"),"TwitterAPI":("posting_api.json","posting_api.py"),"TicketAPI":("ticket_api.json","ticket_api.py"),"TradingBot":("trading_bot.json","trading_bot.py"),"TravelAPI":("travel_booking.json","travel_booking.py"),"VehicleControlAPI":("vehicle_control.json","vehicle_control.py")}
from src.traingen.envs import ENV_MODULES, env_class, func_docs
def stats(fns):
    P=[p for f in fns for p in f.get("parameters",{}).get("properties",{}).values()]
    enum=sum(1 for p in P if "[Enum]" in p.get("description","") or "enum" in p)
    choice=sum(1 for p in P if re.search(r"'\\w+'(, '\\w+')* or '\\w+'|one of", p.get("description","")))
    req=sum(len(f.get("parameters",{}).get("required",[])) for f in fns)
    return dict(functions=len(fns),params=len(P),enum_params=enum,choice_in_text=choice,list_params=sum(1 for p in P if p.get("type") in("array","list")))
def errs(src):
    return len(re.findall(r'["\']error["\']\s*:',src))
out=[]
for k,(d,s) in B.items():
    fns=[json.loads(l) for l in open(FD+d)]
    out.append({"app":k,"kind":"BFCL",**stats(fns),"refusals":errs(open(SRC+s).read())})
for k,m in ENV_MODULES.items():
    cls=env_class(k); fns=func_docs(cls)
    out.append({"app":k,"kind":"ours",**stats(fns),"refusals":errs(open(importlib.import_module(m).__file__).read())})
for r in out: print(r)
json.dump(out,open(sys.argv[1]+"/apps.json","w"),indent=1)
