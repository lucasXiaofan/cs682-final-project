# CS682 offline packages (Kaggle, internet off)

Pre-downloaded Python packages so the CS682 notebooks (`cs682-train-qlora`, `cs682-eval-bfcl-w70`) run with **Internet off**
on the Kaggle GPU image (Python 3.13, torch 2.11 cu130). Built on Kaggle by `kaggle/offline/build_wheels.py` in the project repo.

- `unsloth/`: the wheels `pip install unsloth` + the transformers/tokenizers/huggingface_hub/timm pins add on the Kaggle image
- `bfcl/`: every wheel of the `bfcl-eval==2026.3.23` venv (Python 3.11), torch swapped for the CPU build (scoring needs no GPU); `requirements.txt` is the exact freeze
- `python311.tgz`: relocatable CPython 3.11 (python-build-standalone, via uv) for that venv
- `manifest.json`: versions
