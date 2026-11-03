"""In-process transformers model (Kaggle GPU, or a LoRA-merged checkpoint). Text only: tools are ignored,
so use it for prompt-mode single-turn evaluation."""
import time
from .base import LLM, LLMResponse

class HFLocalLLM(LLM):
    def __init__(self, name, path, dtype="bfloat16", **_):
        import torch
        from transformers import AutoProcessor, AutoModelForCausalLM
        self.name = name
        self.proc = AutoProcessor.from_pretrained(path)
        self.model = AutoModelForCausalLM.from_pretrained(path, dtype=getattr(torch, dtype), device_map="auto").eval()
        self.torch = torch

    def chat(self, messages, tools=None, max_tokens=2048, temperature=0.0):
        t0 = time.time()
        text = self.proc.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
        inp = self.proc(text=text, return_tensors="pt").to(self.model.device)
        with self.torch.no_grad():
            out = self.model.generate(**inp, max_new_tokens=max_tokens, do_sample=temperature > 0, temperature=temperature or None)
        n = inp["input_ids"].shape[-1]
        return LLMResponse(content=self.proc.decode(out[0][n:], skip_special_tokens=True).strip(),
                           prompt_tokens=n, completion_tokens=out.shape[-1] - n, latency_s=time.time() - t0)
