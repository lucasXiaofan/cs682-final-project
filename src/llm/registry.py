"""Name -> LLM. Add a model by adding an entry to src/configs/models.json (or call register())."""
import json, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[2]
CONFIG = ROOT / "src" / "configs" / "models.json"

def load_config(path=CONFIG) -> dict:
    return {k: v for k, v in json.load(open(path)).items() if not k.startswith("_")}

def get_llm(name: str, path=CONFIG):
    cfg = dict(load_config(path)[name]); kind = cfg.pop("kind", "openai_compat")
    if kind == "openai_compat":
        from .openai_compat import OpenAICompatLLM; return OpenAICompatLLM(name, **cfg)
    if kind == "hf_local":
        from .hf_local import HFLocalLLM; return HFLocalLLM(name, **cfg)
    raise ValueError(f"unknown kind {kind!r} for model {name}")
