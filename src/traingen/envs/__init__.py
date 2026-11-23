"""New stateful envs for type-C (multi-turn) training. Same contract as BFCL's multi-turn classes:
`_load_scenario(config, long_context=False)`, methods return dicts, failures return {"error": ...}, public attributes = state
compared by BFCL's state checker, private (_x) attributes are ignored. None of BFCL's 8 classes or method names is reused.
`func_docs(cls)` builds BFCL-format function docs from the docstrings."""
import inspect, re

ENV_MODULES = {"NotebookAPI": "src.traingen.envs.notebook", "AgendaAPI": "src.traingen.envs.agenda",
               "PantryShopAPI": "src.traingen.envs.pantry", "HomeHubAPI": "src.traingen.envs.homehub"}
_T = {"str": "string", "int": "integer", "float": "float", "bool": "boolean", "list": "array", "dict": "dict"}


def env_class(name):
    import importlib
    return getattr(importlib.import_module(ENV_MODULES[name]), name)


def func_docs(cls):
    """BFCL multi_turn_func_doc format: name, description ('This tool belongs to ... Tool description: ...'), parameters, response."""
    docs = []
    for name, fn in inspect.getmembers(cls, predicate=inspect.isfunction):
        if name.startswith("_"): continue
        doc = inspect.getdoc(fn) or ""
        summary = doc.split("\n\n")[0].replace("\n", " ").strip()
        args = dict(re.findall(r"^\s*(\w+) \([^)]*\): (.+)$", doc.split("Args:")[1].split("Returns:")[0], re.M)) if "Args:" in doc else {}
        rets = re.findall(r"^\s*(\w+) \((\w+)\): (.+)$", doc.split("Returns:")[1], re.M) if "Returns:" in doc else []
        sig = inspect.signature(fn); props, req = {}, []
        for p in list(sig.parameters.values())[1:]:
            ann = p.annotation.__name__ if hasattr(p.annotation, "__name__") else str(p.annotation)
            ann = ann.split("[")[0]
            d = {"type": _T.get(ann, "string"), "description": args.get(p.name, "").strip()}
            if ann == "list": d["items"] = {"type": "string"}
            if p.default is inspect.Parameter.empty: req.append(p.name)
            else: d["default"] = p.default
            props[p.name] = d
        docs.append({"name": name, "description": f"This tool belongs to the {cls._DOC_OWNER} Tool description: {summary}",
                     "parameters": {"type": "dict", "properties": props, "required": req},
                     "response": {"type": "dict", "properties": {r[0]: {"type": _T.get(r[1], "string"), "description": r[2].strip()} for r in rets}}})
    return docs
