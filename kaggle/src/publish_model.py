"""Upload a LoRA adapter folder as a PUBLIC Kaggle Model variation:  <owner>/<model-slug>/transformers/<variation>

  python publish_model.py ADAPTER_DIR VARIATION [--owner USER] [--model cs682-gemma4-e2b-distill] [--notes "..."]

Creates the model if it does not exist, then the variation (first upload) or a new version of it.
Needs Kaggle credentials: KAGGLE_API_TOKEN (or KAGGLE_USERNAME + KAGGLE_KEY) in the environment. On Kaggle the training
notebook reads them from Kaggle Secrets. Works the same from a laptop.
Naming (see kaggle/README.md): VARIATION = <data>-<variant>-<method>-r<rank>-ep<epochs>[-<tag>], e.g. pilot200v2-think-qlora-r16-ep2.
"""
import argparse, json, os, re, subprocess, sys

MODEL_DESC = """# CS682 final project: Gemma 4 E2B tool-calling distillation

LoRA adapters for `unsloth/gemma-4-E2B-it-unsloth-bnb-4bit`, trained with QLoRA (Unsloth) on teacher-written
BFCL-style tool-calling trajectories (DeepSeek, Kimi fallback). One **variation per training run**; the variation
name says how it was trained:

`<data>-<variant>-<method>-r<rank>-ep<epochs>[-<tag>]`

| part | values |
|---|---|
| data | `pilot200v2` = `langzhelu/cs682-train-pilot-200-v2` (200 rows) · `train800v3` = `langzhelu/cs682-train-800-v3` (800 new rows) · `train1000` = `langzhelu/cs682-train-1000` (all 1,000 rows) |
| variant | `call` = answers only (thinking off) · `think` = teacher reasoning in Gemma's thought channel (thinking on) |
| method | `qlora` = 4-bit base + LoRA |
| r / ep | LoRA rank / epochs |

Each variation holds `adapter_config.json`, `adapter_model.safetensors`, the tokenizer and `train_info.json`
(rows, peak VRAM, GPU, minutes, loss, all arguments).

**Evaluate** with the public notebook *cs682-eval-bfcl-w70*: attach this model and the dataset
`langzhelu/cs682-bfcl-v4-test-w70-1003`, set `THINKING` to match the variant, run. Base model: about 30% on that test set
(it holds 70% items the base model fails and 30% it solves).
"""


def sh(*cmd, check=True):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if check and r.returncode: sys.exit(f"FAILED {' '.join(cmd)}\n{r.stdout}\n{r.stderr}")
    return r


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("adapter_dir"); ap.add_argument("variation")
    ap.add_argument("--owner"); ap.add_argument("--model", default="cs682-gemma4-e2b-distill"); ap.add_argument("--notes", default="")
    a = ap.parse_args()
    assert re.fullmatch(r"[a-z0-9][a-z0-9-]{1,48}[a-z0-9]", a.variation), "variation: lowercase letters, digits, dashes"
    assert os.path.exists(os.path.join(a.adapter_dir, "adapter_config.json")), f"no adapter_config.json in {a.adapter_dir}"
    owner = a.owner or re.search(r"username:\s*(\S+)", sh("kaggle", "config", "view").stdout).group(1)
    ref = f"{owner}/{a.model}"

    if sh("kaggle", "models", "get", ref, check=False).returncode:
        d = os.path.join(a.adapter_dir, "..", "_model_meta"); os.makedirs(d, exist_ok=True)
        json.dump({"ownerSlug": owner, "title": a.model, "slug": a.model, "isPrivate": False,
                   "subtitle": "CS682: Gemma 4 E2B QLoRA adapters for BFCL tool calling, one variation per run",
                   "description": MODEL_DESC}, open(os.path.join(d, "model-metadata.json"), "w"), indent=1)
        print(sh("kaggle", "models", "create", "-p", d).stdout)

    info = {}
    p = os.path.join(a.adapter_dir, "train_info.json")
    if os.path.exists(p): info = json.load(open(p))
    usage = (f"# {a.variation}\n\nLoRA adapter for `unsloth/gemma-4-E2B-it-unsloth-bnb-4bit`.\n\n"
             f"```python\nfrom unsloth import FastModel\nmodel, tok = FastModel.from_pretrained('/kaggle/input/<this model path>', "
             f"load_in_4bit=True)\n```\n\n## Training\n```json\n{json.dumps(info, indent=1)}\n```\n")
    full = f"{ref}/transformers/{a.variation}"
    if sh("kaggle", "models", "instances", "get", full, check=False).returncode:
        json.dump({"ownerSlug": owner, "modelSlug": a.model, "instanceSlug": a.variation, "framework": "transformers",
                   "overview": f"QLoRA adapter, run {a.variation}", "usage": usage, "licenseName": "Apache 2.0",
                   "fineTunable": True, "trainingData": [], "modelInstanceType": "Unspecified"},
                  open(os.path.join(a.adapter_dir, "model-instance-metadata.json"), "w"), indent=1)
        print(sh("kaggle", "models", "instances", "create", "-p", a.adapter_dir, "-r", "zip").stdout)
    else:
        print(sh("kaggle", "models", "instances", "versions", "create", full, "-p", a.adapter_dir, "-r", "zip",
                 "-n", a.notes or "new run").stdout)
    print(f"published: https://www.kaggle.com/models/{ref}  (variation {a.variation})")


if __name__ == "__main__":
    main()
