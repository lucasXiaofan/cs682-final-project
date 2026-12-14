"""Print every raw record behind one labelled BFCL case, for sanity checks.

Usage (from the repo root):
  python src/report/show_case.py parallel_51
  python src/report/show_case.py memory_kv_115-student-35          # + earlier sessions and memory snapshot
  python src/report/show_case.py multi_turn_base_132 --full        # do not shorten long strings

Reads: data/bfcl_v4/* (question, ground truth) and data/results/testset_labels_e2b_q4/raw/{result,score}/* (model run).
"""
import argparse, json, pathlib, re

ROOT = pathlib.Path(__file__).resolve().parents[2]
D = ROOT / "data/bfcl_v4"
RUN = ROOT / "data/results/testset_labels_e2b_q4"
MEM = RUN / "raw/result/cs682-e2b-q4-prompt/agentic/memory/kv"


def find(path, key, value):
    for n, line in enumerate(open(path), 1):
        if line.strip():
            rec = json.loads(line)
            if rec.get(key) == value:
                return n, rec
    return None, None


def shorten(x, n):
    if n is None: return x
    if isinstance(x, str): return x if len(x) <= n else x[:n] + f" …[+{len(x) - n} chars]"
    if isinstance(x, list): return [shorten(v, n) for v in x]
    if isinstance(x, dict): return {k: shorten(v, n) for k, v in x.items()}
    return x


def show(title, path, line, rec, n):
    print(f"\n=== {title}\n--- {path.relative_to(ROOT)}" + (f" : line {line}" if line else ""))
    print(json.dumps(shorten(rec, n), indent=1, ensure_ascii=False) if rec is not None else "(no record)")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("id")
    ap.add_argument("--full", action="store_true", help="print long strings in full")
    a = ap.parse_args()
    n = None if a.full else 800
    acc = json.load(open(ROOT / "docs/pages/base_model_acceptance.json"))["per_category"]
    cat = next((c for c in sorted(acc, key=len, reverse=True) if a.id.startswith(c + "_")), None)
    if not cat: raise SystemExit(f"unknown category for id {a.id}")
    bid = a.id.replace("memory_kv_", "memory_") if cat == "memory_kv" else a.id
    dname = "BFCL_v4_memory.json" if cat == "memory_kv" else f"BFCL_v4_{cat}.json"

    show("TEST ITEM", D / dname, *find(D / dname, "id", bid), n)
    pa = D / "possible_answer" / dname
    if pa.exists(): show("GROUND TRUTH", pa, *find(pa, "id", bid), n)
    res = ROOT / acc[cat]["result_file"]
    show("MODEL RESULT + inference_log", res, *find(res, "id", a.id), n)
    sc = ROOT / acc[cat]["score_file"]
    line, rec = find(sc, "id", a.id)
    if rec: show("CHECKER VERDICT", sc, line, {k: v for k, v in rec.items() if k not in ("prompt", "inference_log")}, n)
    else: print(f"\n=== CHECKER VERDICT\n--- {sc.relative_to(ROOT)}\nnot in score file -> graded RIGHT (score files list failures only)")

    if cat == "memory_kv":
        scen = re.search(r"-(\w+)-\d+$", a.id).group(1)
        print(f"\n##### EARLIER SESSIONS for scenario '{scen}' (run before every {scen} question)")
        pre = [json.loads(l) for l in open(MEM / "BFCL_v4_memory_kv_prereq_result.json") if l.strip()]
        for rec in pre:
            if f"-{scen}-" in rec["id"]:
                calls = re.findall(r"\w+_memory_\w+\([^)]*\)", json.dumps(rec["result"]))
                print(f"\n--- {rec['id']}: {len(calls)} memory call(s)")
                for c in calls: print("   ", shorten(c, None if a.full else 200))
                ck = MEM / f"memory_snapshot/prereq_checkpoints/{rec['id']}.json"
                if ck.exists(): print(f"    memory after this session: {ck.relative_to(ROOT)}")
        fin = MEM / f"memory_snapshot/{scen}_final.json"
        show("MEMORY THE FINAL QUESTION SEES", fin, None, json.load(open(fin)), n)


if __name__ == "__main__":
    main()
