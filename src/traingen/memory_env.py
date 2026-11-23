"""BFCL's MemoryAPI_kv with the snapshot passed inline (initial_config['snapshot']) instead of BFCL's result-folder files.
All tool methods, limits, BM25 key search and error strings are inherited unchanged. Registered under the same class name, so
the func docs, the memory system prompt and the executor are exactly BFCL's."""
from copy import deepcopy

from bfcl_eval.eval_checker.multi_turn_eval.func_source_code.memory_kv import MemoryAPI_kv as _BFCLMemoryKV

INSTANCES = {}   # test_id -> live instance (read by the verifier after a rollout)


class MemoryAPI_kv(_BFCLMemoryKV):
    def _load_scenario(self, initial_config, long_context=False):
        snap = initial_config.get("snapshot") or {}
        self.core_memory = deepcopy(snap.get("core_memory", {}))
        self.archival_memory = deepcopy(snap.get("archival_memory", {}))
        self.test_id = initial_config.get("test_id", "?"); self.scenario = initial_config.get("scenario", "?")
        INSTANCES[self.test_id] = self

    def _flush_memory_to_local_file(self):
        pass
