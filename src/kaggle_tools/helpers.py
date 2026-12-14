"""Thin helpers around the `kaggle` CLI so a notebook in docs/tutorial/ can be run on a Kaggle GPU in one call.
Credentials: KAGGLE_API_TOKEN in the environment or in the repo's .env (loaded here). Never hard-coded.

    from src.kaggle_tools import helpers as k
    k.upload_dataset("data/archive/bfcl_v3_single_turn")                       # one-time / when data changes
    ref = k.push_notebook("docs/tutorial/kaggle_gemma4_e2b_bfcl_baseline.ipynb", "gemma4-e2b-bfcl-baseline",
                          datasets=["langzhelu/bfcl-v3-python-cs682"], models=["google/gemma-4/transformers/gemma-4-e2b-it/1"])
    k.wait(ref)                         # blocks until COMPLETE / ERROR (prints status every 60 s, bounded by max_hours)
    k.download_output(ref, "data/results/my-run/raw")
"""
import json, os, pathlib, shutil, subprocess, tempfile, time

ROOT = pathlib.Path(__file__).resolve().parents[2]

def _env():
    env = dict(os.environ)
    f = ROOT / ".env"
    if f.exists():
        for line in f.read_text().splitlines():
            if "=" in line and not line.lstrip().startswith("#"):
                k, v = line.split("=", 1); env.setdefault(k.strip(), v.strip().strip('"').strip("'"))
    return env

def kaggle(*args, check=True) -> str:
    r = subprocess.run(["kaggle", *map(str, args)], capture_output=True, text=True, env=_env())
    out = (r.stdout + r.stderr).strip()
    if check and r.returncode != 0: raise RuntimeError(f"kaggle {' '.join(map(str, args))} failed:\n{out}")
    return out

def username() -> str:
    for l in kaggle("config", "view").splitlines():
        if l.strip().startswith("- username:"): return l.split(":", 1)[1].strip()
    raise RuntimeError("cannot determine Kaggle username (is KAGGLE_API_TOKEN set?)")

def upload_dataset(folder, new_version_note="update"):
    """folder must contain dataset-metadata.json. Creates the dataset, or uploads a new version if it exists."""
    folder = pathlib.Path(folder)
    meta = json.load(open(folder / "dataset-metadata.json"))
    try: return kaggle("datasets", "create", "-p", folder)
    except RuntimeError:
        return kaggle("datasets", "version", "-p", folder, "-m", new_version_note)

def push_notebook(notebook, slug, gpu="NvidiaTeslaT4", datasets=(), models=(), internet=False, private=True) -> str:
    """Copy `notebook` into a temp folder with a generated kernel-metadata.json, push it, return 'user/slug'."""
    notebook = pathlib.Path(notebook); ref = f"{username()}/{slug}"
    with tempfile.TemporaryDirectory() as d:
        shutil.copy(notebook, d)
        json.dump({"id": ref, "title": slug, "code_file": notebook.name, "language": "python", "kernel_type": "notebook",
                   "is_private": private, "enable_gpu": bool(gpu), "enable_internet": internet,
                   "dataset_sources": list(datasets), "model_sources": list(models)}, open(f"{d}/kernel-metadata.json", "w"), indent=1)
        args = ["kernels", "push", "-p", d] + (["--accelerator", gpu] if gpu else [])
        print(kaggle(*args))
    return ref

def status(ref) -> str:
    return kaggle("kernels", "status", ref).split('"')[-2].split(".")[-1]   # RUNNING / COMPLETE / ERROR / QUEUED ...

def wait(ref, poll_s=60, max_hours=4.0):
    """Block until the kernel stops running (bounded). Returns the final status."""
    t0 = time.time()
    while time.time() - t0 < max_hours * 3600:
        s = status(ref); print(f"[{time.strftime('%H:%M:%S')}] {ref}: {s}", flush=True)
        if s in ("COMPLETE", "ERROR", "CANCEL_ACKNOWLEDGED"): return s
        time.sleep(poll_s)
    return "TIMEOUT"

def download_output(ref, out_dir):
    """Everything the notebook wrote to /kaggle/working plus the run log -> out_dir."""
    out_dir = pathlib.Path(out_dir); out_dir.mkdir(parents=True, exist_ok=True)
    return kaggle("kernels", "output", ref, "-p", out_dir)
