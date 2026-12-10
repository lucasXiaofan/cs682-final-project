"""Pack the code + task file the Kaggle E12 rollout notebook needs (2026-12-09) into one tarball dataset.

  uv run python -m src.kaggle_tools.pack_twinhints_code [--owner langzhelu]   # -> data/kaggle_dataset/twinhints_code/
  kaggle/run.sh upload-data data/kaggle_dataset/twinhints_code

The notebook unpacks it and runs `python -m src.traingen.twinhints student --arm A --shard k/n` in the bfcl-eval venv against
one student server per GPU. Earlier rollouts are packed too, so a rerun resumes at the next attempt.
"""
import argparse, json, pathlib, tarfile

ROOT = pathlib.Path(__file__).resolve().parents[2]
FILES = ["src/__init__.py", "src/traingen/__init__.py", "src/traingen/common.py", "src/traingen/bfcl_bridge.py",
         "src/traingen/gen_single.py", "src/traingen/gen_multiturn.py", "src/traingen/gen_memory.py", "src/traingen/memory_env.py",
         "src/traingen/twinhints.py", "data/train/twinhints_v1/tasks.json"]


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--owner", default="langzhelu"); a = ap.parse_args()
    d = ROOT / "data/kaggle_dataset/twinhints_code"; d.mkdir(parents=True, exist_ok=True)
    with tarfile.open(d / "repo.tgz", "w:gz") as tf:
        for f in FILES: tf.add(ROOT / f, arcname=f)
        for f in sorted((ROOT / "src/traingen/envs").glob("*.py")): tf.add(f, arcname=str(f.relative_to(ROOT)))
        for f in sorted((ROOT / "data/train/twinhints_v1").glob("student*.jsonl")): tf.add(f, arcname=str(f.relative_to(ROOT)))
    slug = "cs682-twinhints-code"
    (d / "dataset-metadata.json").write_text(json.dumps({"title": slug, "id": f"{a.owner}/{slug}", "licenses": [{"name": "CC-BY-SA-4.0"}],
        "subtitle": "Code and tasks for the E12 hinted student rollouts on the twin tasks"}, indent=1))
    print(d / "repo.tgz", (d / "repo.tgz").stat().st_size, "bytes")


if __name__ == "__main__":
    main()
