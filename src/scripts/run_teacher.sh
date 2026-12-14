#!/bin/bash
# Usage: run_teacher.sh <ids.json> <tag> <port>. DeepSeek on every base-wrong item, then Kimi on the items DeepSeek got wrong (same BFCL loop as the base labels).
set -e
cd "$(dirname "$0")/../.."
IDS=${1:-data/eval/runs/ids_base_wrong_v0.json}; TAG=${2:-base-wrong-v0}; PORT=${3:-8310}
uv run python -m src.scripts.label_local --ids "$IDS" --out data/results/teacher/deepseek-$TAG --teacher deepseek/deepseek-v4.1-flash-1017 --port $PORT
python3 - "$TAG" <<'PY'
import json, sys
tag = sys.argv[1]
wrong = [json.loads(l) for l in open(f"data/results/teacher/deepseek-{tag}/per_case.jsonl")]
ids = {}
for r in wrong:
    if not r["correct"]: ids.setdefault(r["category"], []).append({"id": r["id"], "bfcl_id": r["id"], "label": "wrong"})
json.dump({"name": f"kimi_after_deepseek_{tag}", "ids": ids}, open(f"data/eval/runs/ids_kimi_{tag}.json", "w"), indent=1)
print("kimi items", sum(map(len, ids.values())))
PY
uv run python -m src.scripts.label_local --ids data/eval/runs/ids_kimi_$TAG.json --out data/results/teacher/kimi-$TAG --teacher moonshotai/kimi-k3.1-pro --port $((PORT + 10))
