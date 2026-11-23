"""Rebuild the offline-packages dataset langzhelu/cs682-offline-packages (run as a Kaggle CPU kernel with Internet ON;
CPU+internet sessions start at once, GPU+internet ones can queue for hours).

  kernel: CPU, internet on, this file as the script -> download its output -> then on the laptop:
    unsloth/  = output wheels/ minus triton (the GPU image already has the matching triton)
    bfcl/     = output bfcl_wheels/ minus nvidia-*, cuda-*, triton, torch, plus torch==<same>+cpu (cp311) from
                https://download.pytorch.org/whl/cpu ; requirements.txt = bfcl_requirements.txt with the same edits
    python311.tgz, manifest.json as produced
  then: kaggle datasets version -p <dir> -r zip -m "rebuild"

Keep the four install steps below identical to SETUP in kaggle/notebooks/build.py.
"""
import json, os, subprocess, sys, glob, shutil
O = "/kaggle/working"; WH = f"{O}/wheels"; BW = f"{O}/bfcl_wheels"; os.makedirs(WH, exist_ok=True); os.makedirs(BW, exist_ok=True)
sh = lambda c: (print("$", c, flush=True), subprocess.run(c, shell=True, text=True, capture_output=True))[1]
def run(c):
    r = sh(c); print(r.stdout[-1500:], r.stderr[-1500:], flush=True); return r
freeze = lambda: dict(l.split("==", 1) for l in sh(f"{sys.executable} -m pip freeze --all").stdout.splitlines() if "==" in l)
before = freeze()
open("/tmp/c.txt", "w").write("torch==2.11.0\ntorchvision==0.26.0\ntorchaudio==2.11.0\n")
# the exact install steps of the notebooks (kept in sync with kaggle/notebooks/build.py INSTALL)
run("pip install -c /tmp/c.txt unsloth")
run('pip install --no-deps transformers==5.10.1 "tokenizers>=0.22.0,<=0.23.0"')
run('pip install -c /tmp/c.txt "huggingface_hub>=1.5.0,<2.0"')
run("pip install --no-deps --upgrade timm")
after = freeze()
changed = {k: v for k, v in after.items() if before.get(k) != v}
print("changed:", changed, flush=True)
for k, v in changed.items():
    r = run(f"pip wheel --no-deps -q -w {WH} '{k}=={v}'")
    if r.returncode: print("FAILED wheel", k, v)
# the unsloth stack also needs triton on the GPU image (already installed there), nothing else
# bfcl-eval venv: Python 3.11 (python-build-standalone via uv, relocatable) + all of its wheels
run("uv python install 3.11")
py = sh("uv python find 3.11").stdout.strip(); print("py311:", py)
pydir = os.path.dirname(os.path.dirname(os.path.realpath(py)))
run(f"tar -C {os.path.dirname(pydir)} -czf {O}/python311.tgz {os.path.basename(pydir)}")
run(f"uv venv /tmp/bfcl --python {py} --seed -q")
run("uv pip install --python /tmp/bfcl/bin/python bfcl-eval==2026.3.23 soundfile")
reqs = [l for l in sh("/tmp/bfcl/bin/python -m pip freeze").stdout.splitlines() if "==" in l]
open(f"{O}/bfcl_requirements.txt", "w").write("\n".join(reqs) + "\n")
r = run(f"/tmp/bfcl/bin/python -m pip wheel --no-deps -q -w {BW} -r {O}/bfcl_requirements.txt")
json.dump({"unsloth_stack": changed, "python311": os.path.basename(pydir), "bfcl": reqs}, open(f"{O}/manifest.json", "w"), indent=1)
print(sh(f"du -sh {WH} {BW} {O}/python311.tgz; ls {WH} | wc -l; ls {BW} | wc -l").stdout)
