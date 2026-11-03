"""Backend-agnostic LLM interface. Benchmarks only ever see `LLM.chat`."""
from __future__ import annotations
from abc import ABC, abstractmethod
from dataclasses import dataclass, field

@dataclass
class LLMResponse:
    content: str = ""                                   # final text (may be empty if only tool calls)
    tool_calls: list[dict] = field(default_factory=list)  # [{"id","name","arguments"(json str)}]
    reasoning: str = ""                                 # thinking text if the backend exposes it
    prompt_tokens: int = 0
    completion_tokens: int = 0
    latency_s: float = 0.0

class LLM(ABC):
    name: str
    @abstractmethod
    def chat(self, messages: list[dict], tools: list[dict] | None = None,
             max_tokens: int = 2048, temperature: float = 0.0) -> LLMResponse: ...
