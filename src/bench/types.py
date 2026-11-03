"""The one record format every benchmark produces and every report consumes."""
from dataclasses import dataclass, asdict, field
import json

@dataclass
class CaseResult:
    id: str
    category: str          # e.g. simple_python, memory_kv, multi_turn_base
    model: str
    question: str          # what the user asked (last user turn / first turn for multi-turn)
    expected: str          # ground truth, human readable
    output: str            # what the model produced, human readable
    correct: bool
    reason: str = ""       # why it failed (empty if correct)
    latency_s: float = 0.0
    trace: list = field(default_factory=list)   # tool calls / steps, optional

def save(results, path):
    with open(path, "w") as f:
        for r in results: f.write(json.dumps(asdict(r)) + "\n")

def load(path):
    """Reads both our CaseResult jsonl and an experiment's cases.jsonl (which calls the output `model_output`)."""
    out = []
    for l in open(path):
        if not l.strip(): continue
        d = json.loads(l); d["output"] = d.pop("model_output", d.get("output", ""))
        d.setdefault("model", "")
        out.append(CaseResult(**{k: v for k, v in d.items() if k in CaseResult.__dataclass_fields__}))
    return out
