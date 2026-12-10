"""Pack the code + task files the Kaggle student-rollout notebook needs (E10/E11, 2026-12-08) into one tarball dataset.

  uv run python -m src.kaggle_tools.pack_mtapps_code [--owner langzhelu]   # -> data/kaggle_dataset/mtapps_code/{repo.tgz,dataset-metadata.json}
  kaggle/run.sh upload-data data/kaggle_dataset/mtapps_code

One tarball because `kaggle datasets create` skips sub-folders. The notebook unpacks it and runs
`python -m src.traingen.mtapps student ...` in the bfcl-eval venv against one student server per GPU.
"""
import argparse, io, json, pathlib, tarfile

ROOT = pathlib.Path(__file__).resolve().parents[2]
FILES = ["src/__init__.py", "src/traingen/__init__.py", "src/traingen/common.py", "src/traingen/bfcl_bridge.py",
         "src/traingen/bfcl_apps_renamed.py", "src/traingen/mtapps.py",
         "data/train/mtapps_v1/tasks.jsonl", "data/train/sft_mtapps105_deepseek_med_manifest.json"]


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--owner", default="langzhelu"); a = ap.parse_args()
    d = ROOT / "data/kaggle_dataset/mtapps_code"; d.mkdir(parents=True, exist_ok=True)
    with tarfile.open(d / "repo.tgz", "w:gz") as tf:
        for f in FILES: tf.add(ROOT / f, arcname=f)
        # earlier rollouts, so a retry resumes at the next attempt (seed) and skips covered tasks
        for f in sorted((ROOT / "data/train/mtapps_v1").glob("student*.jsonl")): tf.add(f, arcname=str(f.relative_to(ROOT)))
    slug = "cs682-mtapps-code"
    (d / "dataset-metadata.json").write_text(json.dumps({"title": slug, "id": f"{a.owner}/{slug}", "licenses": [{"name": "CC-BY-SA-4.0"}],
        "subtitle": "Code and tasks for the student rollouts on renamed BFCL apps"}, indent=1))
    print(d / "repo.tgz", (d / "repo.tgz").stat().st_size, "bytes")


if __name__ == "__main__":
    main()
