"""python -m src.cli <command>
  models                                          list models from src/configs/models.json
  single --model M [--categories ..] [--ids-file F] [--limit N] [--workers W] [--tag T]
                                                  run + score single-turn -> data/results/<experiment>/
  finalize EXP_DIR --model M --categories a,b     turn an official-BFCL run in EXP_DIR/raw into summary.json/cases.jsonl/report.md
  report RESULTS.jsonl --out DIR                  rebuild an experiment folder from a CaseResult jsonl (e.g. imported Kaggle run)
  select --results BASE.jsonl --n 500 --out ids.json   pick wrong/correct stratified subset
"""
import argparse, json, pathlib
from src.bench import types
from src import experiment

ROOT = pathlib.Path(__file__).resolve().parents[1]

def main():
    ap = argparse.ArgumentParser(); sp = ap.add_subparsers(dest="cmd", required=True)
    sp.add_parser("models")
    s = sp.add_parser("single"); s.add_argument("--model", required=True); s.add_argument("--categories", default=",".join(__import__("src.bench.single_turn", fromlist=["x"]).CATEGORIES))
    s.add_argument("--ids-file"); s.add_argument("--limit", type=int); s.add_argument("--workers", type=int, default=1); s.add_argument("--tag", default="")
    f = sp.add_parser("finalize"); f.add_argument("exp_dir"); f.add_argument("--model", required=True); f.add_argument("--categories", required=True); f.add_argument("--meta", default="{}")
    r = sp.add_parser("report"); r.add_argument("results"); r.add_argument("--out", required=True)
    z = sp.add_parser("select"); z.add_argument("--results", required=True); z.add_argument("--n", type=int, default=500); z.add_argument("--out", required=True)
    a = ap.parse_args()
    if a.cmd == "models":
        from src.llm.registry import load_config
        for k, v in load_config().items(): print(f"{k:24} {v.get('kind','openai_compat'):14} {v.get('model', v.get('path',''))}")
    elif a.cmd == "single":
        from src.bench import single_turn as st; from src.llm.registry import get_llm
        ids = None
        if a.ids_file: d = json.load(open(a.ids_file)); ids = {i for v in d.values() for i in v}
        cases = st.load_cases(a.categories.split(","), ids)[: a.limit]
        print(f"{len(cases)} cases, model {a.model}")
        d = experiment.new_dir(a.model, a.tag or "single_turn"); import time; t = time.time()
        res = st.run(get_llm(a.model), cases, workers=a.workers)
        experiment.write(d, res, {"inference": {"all": time.time() - t}, "scoring": {}}, {"model": a.model, "categories": a.categories, "ids_file": a.ids_file, "workers": a.workers})
    elif a.cmd == "finalize":
        import os; d = pathlib.Path(a.exp_dir).resolve(); os.environ["BFCL_PROJECT_ROOT"] = str(d / "raw")
        from src.bench import bfcl_official as bo
        res = [x for cat in a.categories.split(",") for x in bo.collect(a.model, cat)]
        meta = json.loads(a.meta); lps = bo.final_logprobs()
        if lps:
            with open(d / "logprobs_final.jsonl", "w") as f:
                for i, v in lps.items(): f.write(json.dumps({"id": i, **v}) + "\n")
            meta["logprobs_saved_for_cases"] = len(lps)
        experiment.write(d, res, experiment.read_timing(d / "raw" / "timing.csv"), meta)
    elif a.cmd == "report":
        res = types.load(a.results); experiment.write(a.out, res, None, {"source": a.results})
    elif a.cmd == "select":
        from src.bench.selection import stratified
        sel = stratified(types.load(a.results), a.n); json.dump(sel, open(a.out, "w"), indent=1); print({k: len(v) for k, v in sel.items()})
if __name__ == "__main__": main()
