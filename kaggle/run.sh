#!/usr/bin/env bash
# Run a local notebook on a Kaggle GPU. See kaggle/README.md.
#
#   kaggle/run.sh upload-data DIR [--public]         # DIR needs dataset-metadata.json
#   kaggle/run.sh run NOTEBOOK.ipynb SLUG [options]  # push -> wait -> download output
#   kaggle/run.sh status REF                         # REF = username/slug
#   kaggle/run.sh output REF OUT_DIR
#
# run options:
#   --dataset user/name     attach a Kaggle dataset (repeatable)
#   --model owner/model/framework/variation/version   attach a Kaggle model (repeatable)
#   --kernel user/slug      attach another notebook's output, e.g. a training run's adapter (repeatable)
#   --gpu NvidiaTeslaT4     accelerator (default); use "none" for CPU
#   --internet              enable internet in the kernel (default off)
#   --out DIR               where to download results (default: data/results/kaggle/SLUG)
#   --no-wait               push and return; check later with `status` / `output`
#   --public                make the notebook public (default private)
#
# Credentials: KAGGLE_API_TOKEN from the environment, or from ./.env (never committed).
set -euo pipefail
cd "$(dirname "$0")/.."

if [[ -z "${KAGGLE_API_TOKEN:-}" && -f .env ]]; then set -a; source .env; set +a; fi
[[ -n "${KAGGLE_API_TOKEN:-}" ]] || { echo "KAGGLE_API_TOKEN not set (export it or put it in .env)"; exit 1; }
command -v kaggle >/dev/null || { echo "kaggle CLI missing: pip install kaggle"; exit 1; }

username() { kaggle config view | sed -n 's/^- username: *//p'; }
kstatus()  { kaggle kernels status "$1" | grep -o 'KernelWorkerStatus\.[A-Z_]*' | cut -d. -f2; }

cmd="${1:-}"; shift || true
case "$cmd" in
upload-data)
  dir="${1:?usage: upload-data DIR [--public]}"; pub=(); [[ "${2:-}" == --public ]] && pub=(--public)
  [[ -f "$dir/dataset-metadata.json" ]] || { echo "$dir/dataset-metadata.json missing"; exit 1; }
  ref=$(python3 -c "import json,sys;print(json.load(open(sys.argv[1]))['id'])" "$dir/dataset-metadata.json")
  if kaggle datasets status "$ref" >/dev/null 2>&1; then kaggle datasets version -p "$dir" -m "update"   # exists -> new version
  else kaggle datasets create -p "$dir" ${pub[@]+"${pub[@]}"}; fi
  ;;
status) kstatus "${1:?usage: status user/slug}" ;;
output) kaggle kernels output "${1:?usage: output REF OUT_DIR}" -p "${2:?usage: output REF OUT_DIR}" ;;
run)
  nb="${1:?usage: run NOTEBOOK SLUG [options]}"; slug="${2:?usage: run NOTEBOOK SLUG [options]}"; shift 2
  gpu=NvidiaTeslaT4; internet=false; public=false; wait=1; out="data/results/kaggle/$slug"; datasets=(); models=(); kernels=()
  while [[ $# -gt 0 ]]; do case "$1" in
    --dataset) datasets+=("$2"); shift 2;;
    --model) models+=("$2"); shift 2;;
    --kernel) kernels+=("$2"); shift 2;;
    --gpu) gpu="$2"; shift 2;;
    --internet) internet=true; shift;;
    --out) out="$2"; shift 2;;
    --no-wait) wait=0; shift;;
    --public) public=true; shift;;
    *) echo "unknown option $1"; exit 1;;
  esac; done
  [[ -f "$nb" ]] || { echo "notebook not found: $nb"; exit 1; }
  ref="$(username)/$slug"
  tmp="$(mktemp -d)"; trap 'rm -rf "$tmp"' EXIT
  cp "$nb" "$tmp/"
  # generate kernel-metadata.json (the file `kaggle kernels push` requires)
  python3 - "$tmp/kernel-metadata.json" "$ref" "$(basename "$nb")" "$gpu" "$internet" "$public" \
    "$(IFS=,; echo "${datasets[*]:-}")" "$(IFS=,; echo "${models[*]:-}")" "$(IFS=,; echo "${kernels[*]:-}")" <<'PY'
import json, sys
path, ref, nb, gpu, net, pub, ds, ms, ks = sys.argv[1:]
json.dump({"id": ref, "title": ref.split("/")[1], "code_file": nb, "language": "python",
           "kernel_type": "notebook", "is_private": pub != "true", "enable_gpu": gpu != "none",
           "enable_internet": net == "true",
           "dataset_sources": [d for d in ds.split(",") if d],
           "model_sources": [m for m in ms.split(",") if m],
           "kernel_sources": [k for k in ks.split(",") if k]}, open(path, "w"), indent=1)
PY
  acc=(); [[ "$gpu" != none ]] && acc=(--accelerator "$gpu")
  kaggle kernels push -p "$tmp" ${acc[@]+"${acc[@]}"}      # <- THIS uploads the notebook and starts the run
  echo "pushed: https://www.kaggle.com/code/$ref"
  (( wait )) || { echo "check: $0 status $ref ; fetch: $0 output $ref DIR"; exit 0; }
  while :; do
    s="$(kstatus "$ref")"; echo "[$(date +%H:%M:%S)] $ref: $s"
    case "$s" in COMPLETE) break;; ERROR|CANCEL*) echo "run failed ($s); logs: kaggle kernels logs $ref"; exit 1;; esac
    sleep 60
  done
  mkdir -p "$out"; kaggle kernels output "$ref" -p "$out"; echo "results in $out"
  ;;
*) sed -n '2,20p' "$0"; exit 1;;
esac
