#!/usr/bin/env bash
# =============================================================================
# Run BFCL V4 multi-turn + agentic-memory cases on a model from src/configs/models.json, score them with the
# official bfcl-eval checkers, and write ONE experiment folder with the results and the timing.
#
# USAGE
#   src/scripts/run_v4_local.sh [options]
#
# OPTIONS (all optional)
#   -m, --model NAME     model key in src/configs/models.json                        (default: lmstudio-gemma-4-e2b-nothink)
#                          lmstudio-gemma-4-e2b          = thinking ON  (much slower: many hidden reasoning tokens)
#                          lmstudio-gemma-4-e2b-nothink  = thinking OFF
#   -n, --mt-n N         multi_turn_base cases: first N of 200; 0 = skip; all     (default: 20)
#   -k, --mem-n N        memory QUESTIONS per backend: first N of 155; 0 = skip; all   (default: 20)
#   -b, --backends LIST  memory backends: memory_kv,memory_vector,memory_rec_sum (default: memory_kv)
#   -i, --ids-from DIR   reuse the exact case ids of an earlier experiment folder (overrides -n/-k/-b)
#   -t, --threads N      parallel requests to the model; 1 is safest for LM Studio  (default: 1)
#   -h, --help           show this help
#
# EXAMPLES
#   src/scripts/run_v4_local.sh -m openrouter-deepseek-v4.1-flash-nothink -i data/results/<earlier experiment>   # same cases, API model
#   src/scripts/run_v4_local.sh                          # first try: 20 multi-turn + 20 memory(kv), thinking OFF
#   src/scripts/run_v4_local.sh -m lmstudio-gemma-4-e2b  # same, thinking ON (compare speed + accuracy)
#   src/scripts/run_v4_local.sh -n 50 -k 0               # 50 multi-turn only
#   src/scripts/run_v4_local.sh -n 0 -k 20 -b memory_kv,memory_vector,memory_rec_sum   # memory, all backends
#   src/scripts/run_v4_local.sh -n all -k all -b memory_kv,memory_vector,memory_rec_sum  # everything (hours/days)
#
# NOTES
#   * LM Studio server must be running: `lms server start`.
#   * Memory questions are ordered by scenario (customer first). A small -k therefore covers ONE scenario, and the
#     script automatically includes that scenario's prerequisite "replay" sessions (customer = 10 sessions, 109 turns);
#     that replay, not the questions, dominates memory time.
#
# OUTPUT: data/results/<timestamp>_<model>_mt<N>-mem<K>/
#   summary.json   accuracy, time used (inference/scoring, sec per case), per-category, failure types, config
#   cases.jsonl    per case: id, question, expected, model_output, correct, reason, latency_s
#   report.md      human-readable, failures first
#   raw/           BFCL's own result/score files, logs/, timing.csv (only needed for debugging)
# =============================================================================
set -u
MODEL=lmstudio-gemma-4-e2b-nothink; MT_N=20; MEM_N=20; BACKENDS=memory_kv; THREADS=1; IDS_FROM=""
usage() { awk '/^# =====/{n++; next} n==1{sub(/^# ?/,""); print}' "$0"; }
while [ $# -gt 0 ]; do case "$1" in
  -m|--model) MODEL=$2; shift 2;; -n|--mt-n) MT_N=$2; shift 2;; -k|--mem-n) MEM_N=$2; shift 2;;
  -b|--backends) BACKENDS=$2; shift 2;; -t|--threads) THREADS=$2; shift 2;; -i|--ids-from) IDS_FROM=$2; shift 2;; -h|--help) usage; exit 0;;
  *) echo "unknown option $1 (try -h)"; exit 1;; esac; done

cd "$(dirname "$0")/../.."; PY="uv run python"
[ -f .env ] && { set -a; . ./.env; set +a; }   # API keys (OPENROUTER_API_KEY, ...)
if $PY -c "from src.llm.registry import load_config as c;import sys;sys.exit(0 if 'localhost' in c()['$MODEL']['base_url'] else 1)"; then curl -s -m 3 localhost:1234/v1/models >/dev/null || { echo "LM Studio server not reachable on :1234 (run: lms server start)"; exit 1; }; fi
TAG=mt${MT_N}-mem${MEM_N}; [ -n "$IDS_FROM" ] && TAG=same-cases-as-$(basename $IDS_FROM | cut -c1-13)
EXP=data/results/$(date +%Y%m%d-%H%M)_${MODEL}_$TAG; mkdir -p $EXP/raw/logs
export BFCL_PROJECT_ROOT=$PWD/$EXP/raw; B="$PY -m src.bench.bfcl_official"; T=$EXP/raw/timing.csv
echo "step,category,cases,seconds,sec_per_case,start" > $T
echo "experiment folder: $EXP"

# ids to run: first N questions of each category (+ their memory prerequisites) -> where BFCL looks for --run-ids
if [ -n "$IDS_FROM" ]; then cp $IDS_FROM/raw/test_case_ids_to_generate.json $EXP/raw/; else
$PY - "$MT_N" "$MEM_N" "$BACKENDS" <<'PYEOF'
import json, os, sys
from src.bench.bfcl_official import pick_ids
mt, mem, backends = sys.argv[1], sys.argv[2], sys.argv[3].split(",")
ids = {}
if mt != "0": ids["multi_turn_base"] = pick_ids("multi_turn_base", mt)
if mem != "0":
    for b in backends: ids[b] = pick_ids(b, mem)
json.dump(ids, open(os.environ["BFCL_PROJECT_ROOT"] + "/test_case_ids_to_generate.json", "w"), indent=1)
print({k: len(v) for k, v in ids.items()}, "(memory counts include prerequisite replay entries)")
PYEOF
fi

# NOTE: with --run-ids BFCL runs EVERY category in the id file in one go, so generate once, then score per category.
CATS=$($PY -c "import json,os;print(' '.join(json.load(open(os.environ['BFCL_PROJECT_ROOT']+'/test_case_ids_to_generate.json'))))")
NQ=0; S=$(date +%s); echo "=== $(date +%T) generating: $CATS (model $MODEL)"
$B generate --model $MODEL --test-category ${CATS// /,} --run-ids --skip-server-setup --num-threads $THREADS > $EXP/raw/logs/generate.log 2>&1
G=$(( $(date +%s) - S ))
N_MT=$([ "$MT_N" = 0 ] && echo 0 || $PY -c "import json,os;print(len(json.load(open(os.environ['BFCL_PROJECT_ROOT']+'/test_case_ids_to_generate.json')).get('multi_turn_base',[])))")
echo "inference,all,$((N_MT)),$G,0,$(date -r $S +%T)" >> $T
echo "=== inference done in ${G}s"
S=$(date +%s)
for CAT in $CATS; do
  echo "=== $(date +%T) scoring $CAT"
  $B evaluate --model $MODEL --test-category $CAT --partial-eval > $EXP/raw/logs/evaluate.$CAT.log 2>&1
done
E=$(( $(date +%s) - S )); echo "scoring,all,0,$E,0,$(date -r $S +%T)" >> $T

$PY -m src.cli finalize $EXP --model $MODEL --categories ${CATS// /,} \
  --meta "{\"mt_n\":\"$MT_N\",\"mem_n\":\"$MEM_N\",\"backends\":\"$BACKENDS\",\"threads\":$THREADS,\"harness\":\"bfcl-eval official\"}"
echo "open: $EXP/summary.json   $EXP/report.md"
