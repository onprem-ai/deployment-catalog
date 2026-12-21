"""Loaded by every Python process of the container (PYTHONPATH names this directory).

Patches Mistral's vLLM fork as its modules are imported, only when switched on:
- ML5_EXPERT_KEEP_SET=<keep set>: expert pruning at load time (ml5_expert_keep.py);
- ML5_ROUTING=1: per-expert routing counters and the /routing routes (ml5_routing.py, in
  runtime/expert-pruning/container-files; only the profiling deployment mounts it).
"""
import importlib.abc
import importlib.machinery
import os
import sys

MOE = "vllm.models.mistral.mistral_large5.nvidia.moe"
MODEL = "vllm.models.mistral.mistral_large5.nvidia.model"
APP = "vllm.entrypoints.launchers.app"


class _Loader(importlib.abc.Loader):
    def __init__(self, original):
        self.original = original

    def create_module(self, spec):
        return self.original.create_module(spec)

    def exec_module(self, module):
        self.original.exec_module(module)
        name = module.__name__
        if os.environ.get("ML5_EXPERT_KEEP_SET") and name in (MOE, MODEL):
            import ml5_expert_keep
            ml5_expert_keep.install(moe_module=module if name == MOE else None,
                                    model_module=module if name == MODEL else None)
        if os.environ.get("ML5_ROUTING") == "1":
            import ml5_routing
            if name == MOE:
                ml5_routing.install(module)
            elif name == APP:
                ml5_routing.add_routes(module)


class _Finder(importlib.abc.MetaPathFinder):
    def find_spec(self, fullname, path=None, target=None):
        if fullname not in (MOE, MODEL, APP):
            return None
        spec = importlib.machinery.PathFinder.find_spec(fullname, path)
        if spec is not None and spec.loader is not None:
            spec.loader = _Loader(spec.loader)
        return spec


if os.environ.get("ML5_EXPERT_KEEP_SET") or os.environ.get("ML5_ROUTING") == "1":
    sys.meta_path.insert(0, _Finder())
