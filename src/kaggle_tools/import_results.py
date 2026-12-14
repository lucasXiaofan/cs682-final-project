"""Convert the Kaggle notebook output (kaggle/out/bfcl_results.json, run on BFCL V3 ids) into CaseResult records
keyed by V4 ids (V3 'simple_N' == V4 'simple_python_N'; other categories keep their names)."""
import json, sys, pathlib
from src.bench import single_turn as st
from src.bench.types import CaseResult
from src import experiment

def convert(src, model="kaggle-gemma-4-e2b"):
    cases = {c["id"]: c for c in st.load_cases()}
    out = []
    for r in json.load(open(src)):
        vid = r["id"].replace("simple_", "simple_python_", 1) if r["id"].startswith("simple_") and not r["id"].startswith("simple_python") else r["id"]
        c = cases.get(vid)
        if c is None: continue
        ok, why = st.score(c, r["output"])           # re-score with the shared V4 scorer
        out.append(CaseResult(vid, c["category"], model, c["question"], st.expected_text(c), r["output"], ok, why,
                              trace=[{"kaggle_flag": r["correct"]}]))
    return out

if __name__ == "__main__":
    # python -m src.kaggle_tools.import_results data/results/<kaggle run>/raw/bfcl_results.json data/results/<kaggle run>
    res = convert(sys.argv[1])
    print(sum(r.trace[0]["kaggle_flag"] != r.correct for r in res), "of", len(res), "cases disagree with the notebook scorer")
    import json, pathlib
    side = pathlib.Path(sys.argv[1]).with_name("summary.json")          # the notebook's own summary has 'seconds'
    secs = json.load(open(side)).get("seconds", 0) if side.exists() else 0
    experiment.write(sys.argv[2], res, {"inference": {"kaggle_T4": secs}, "scoring": {}}, {"source": sys.argv[1], "hardware": "Kaggle Tesla T4, bf16, thinking off, V3 ids mapped to V4"})
