"""python bfcl_run.py <generate|evaluate> <category> <ids.json|-> <port>   (run inside the bfcl-eval venv)

Registers our local server as a BFCL prompt-mode model and runs the official generate / evaluate for ONE category.
generate: runs exactly the ids in ids.json (a JSON list of BFCL ids) plus the memory prerequisite sessions they depend on.
Embedded into the Kaggle eval notebook by kaggle/notebooks/build.py.
"""
import json, os, sys
from bfcl_eval.constants import model_config as mc
from bfcl_eval.model_handler.api_inference.openai_completion import OpenAICompletionsHandler

NAME = "cs682-gemma4-e2b"
step, cat, ids_file, port = sys.argv[1:5]


class Handler(OpenAICompletionsHandler):
    def _build_client_kwargs(self): return {"base_url": f"http://127.0.0.1:{port}/v1", "api_key": "none", "timeout": 3600}

    def _query_prompting(self, d):
        d["inference_input_log"] = {"message": repr(d["message"])}
        return self.generate_with_backoff(messages=d["message"], model="local", temperature=float(os.environ.get("TEMPERATURE", 0)),
                                          max_tokens=int(os.environ.get("MAX_NEW_TOKENS", 1024)))


mc.MODEL_CONFIG_MAPPING[NAME] = mc.ModelConfig(model_name=NAME, display_name=NAME, url="", org="cs682", license="apache-2.0",
    model_handler=Handler, input_price=None, output_price=None, is_fc_model=False, underscore_to_dot=False)

if step == "generate":
    from bfcl_eval.utils import load_dataset_entry
    E = load_dataset_entry(cat); order = [e["id"] for e in E]; by = {e["id"]: e for e in E}
    want = set(json.load(open(ids_file)))
    missing = want - set(order); assert not missing, f"ids not in bfcl-eval data: {sorted(missing)[:5]}"
    ids = set(want)
    for i in want: ids.update(by[i].get("depends_on", []))
    json.dump({cat: sorted(ids, key=order.index)}, open(os.environ["BFCL_PROJECT_ROOT"] + "/test_case_ids_to_generate.json", "w"))
    sys.argv = ["bfcl", "generate", "--model", NAME, "--test-category", cat, "--run-ids", "--skip-server-setup", "--num-threads", os.environ.get("BFCL_THREADS", "1")]
else:
    sys.argv = ["bfcl", "evaluate", "--model", NAME, "--test-category", cat, "--partial-eval"]
from bfcl_eval.__main__ import cli
cli()
