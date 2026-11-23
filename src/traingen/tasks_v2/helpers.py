"""Small helpers for the hand-written v2 tasks (written by Claude Code, not by a teacher model).

F(name, desc, **params)   BFCL-format function schema; a param without `default` is required.
P(type, desc, ...)        one parameter.
G(fn, **values)           one gold call in BFCL possible-answer format: every parameter of `fn` gets a list of accepted values.
                          A value given as alt(a, b, ...) accepts any of them; an optional parameter that is not given gets
                          ["", default] (may be omitted or set to its default).
"""
NO = object()


class alt(tuple):
    def __new__(cls, *xs): return super().__new__(cls, xs)


def P(t, desc, default=NO, enum=None, items=None):
    d = {"type": t, "description": desc}
    if enum: d["enum"] = list(enum)
    if items: d["items"] = {"type": items}
    if default is not NO: d["default"] = default
    return d


def F(_name, _desc, **params):
    req = [k for k, v in params.items() if "default" not in v]
    return {"name": _name, "description": _desc, "parameters": {"type": "dict", "properties": params, "required": req}}


def _acc(v):
    if isinstance(v, alt): return list(v)
    if isinstance(v, dict): return [{k: _acc(x) for k, x in v.items()}]
    return [v]


def G(fn, **values):
    props = fn["parameters"]["properties"]; req = set(fn["parameters"]["required"])
    unknown = set(values) - set(props)
    assert not unknown, f"{fn['name']}: unknown gold params {unknown}"
    out = {}
    for p, spec in props.items():
        if p in values: out[p] = _acc(values[p])
        elif p in req: raise AssertionError(f"{fn['name']}: required param {p} missing from gold")
        else: out[p] = ["", spec["default"]] if "default" in spec else [""]
    return {fn["name"]: out}


def A(task_id, category, functions, query, gold):
    return {"task_id": task_id, "category": category, "type": "A", "functions": functions, "query": query, "gold": gold}


def B(task_id, category, functions, query, why_no_tool):
    return {"task_id": task_id, "category": category, "type": "B", "functions": functions, "query": query, "why_no_tool": why_no_tool}
