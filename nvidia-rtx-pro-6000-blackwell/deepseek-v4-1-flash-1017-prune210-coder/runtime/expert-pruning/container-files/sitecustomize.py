"""Install storage adapter in every serving worker, only when explicitly enabled."""
import importlib.abc
import importlib.machinery
import os
import sys

class EngramLoader(importlib.abc.Loader):
    def __init__(self, original):
        self.original = original

    def create_module(self, spec):
        return self.original.create_module(spec)

    def exec_module(self, module):
        self.original.exec_module(module)
        if module.__name__ == 'sglang.srt.layers.engram':
            from engram_backend import install
            install(module)
        else:
            # V4.1 ratio-1/2 indexers always call the FP4 DeepGEMM kernel.
            # SM120 needs its split-128 planner even when the legacy FP8
            # indexer uses the torch path. The upstream guard misses this case.
            cls = module.PagedIndexerMetadata
            original = cls.__post_init__
            def post_init(self):
                if module._IS_SM120 and self.compress_ratio in (1, 2):
                    self.force_deep_gemm_metadata = True
                original(self)
            cls.__post_init__ = post_init

class EngramFinder(importlib.abc.MetaPathFinder):
    def find_spec(self, fullname, path=None, target=None):
        if fullname not in ('sglang.srt.layers.engram',
                            'sglang.srt.layers.attention.dsv4.metadata'):
            return None
        spec = importlib.machinery.PathFinder.find_spec(fullname, path)
        if spec is not None:
            spec.loader = EngramLoader(spec.loader)
        return spec

if os.environ.get('DSV41_SOURCE'):
    sys.meta_path.insert(0, EngramFinder())


# onprem.ai addition: expert pruning at load time (expert_keep.py), only when DSV41_EXPERT_KEEP_SET
# names a keep set, and routing statistics (routing41.py), only when DSV41_ROUTING=1. Both wrap the
# load_weights of the V4.1 target model (and the keep set also its DSpark drafter's) in one loader
# (a second finder for the same modules would never run); routing41 also adds its /routing routes
# to SGLang's HTTP server.
class ExpertKeepLoader(importlib.abc.Loader):
    CLASSES = {
        'sglang.srt.models.deepseek_v4': 'DeepseekV4ForCausalLM',
        'sglang.srt.models.deepseek_v4_dspark': 'DeepseekV4ForCausalLMDSpark',
    }
    HTTP_SERVER = 'sglang.srt.entrypoints.http_server'

    def __init__(self, original):
        self.original = original

    def create_module(self, spec):
        return self.original.create_module(spec)

    def exec_module(self, module):
        self.original.exec_module(module)
        if module.__name__ == self.HTTP_SERVER:
            import routing41
            routing41.add_routes(module)
            return
        cls = getattr(module, self.CLASSES[module.__name__])
        if os.environ.get('DSV41_EXPERT_KEEP_SET'):
            from expert_keep import wrap_load_weights
            wrap_load_weights(cls)
        if os.environ.get('DSV41_ROUTING') == '1' and module.__name__ == 'sglang.srt.models.deepseek_v4':
            import routing41
            loaded = cls.load_weights

            def load_weights(self, weights, *args, **kwargs):
                out = loaded(self, weights, *args, **kwargs)
                routing41.RUNTIME.attach(self)
                return out
            cls.load_weights = load_weights


class ExpertKeepFinder(importlib.abc.MetaPathFinder):
    def find_spec(self, fullname, path=None, target=None):
        names = tuple(ExpertKeepLoader.CLASSES)
        if os.environ.get('DSV41_ROUTING') == '1':
            names += (ExpertKeepLoader.HTTP_SERVER,)
        if fullname not in names:
            return None
        spec = importlib.machinery.PathFinder.find_spec(fullname, path)
        if spec is not None:
            spec.loader = ExpertKeepLoader(spec.loader)
        return spec


if os.environ.get('DSV41_EXPERT_KEEP_SET') or os.environ.get('DSV41_ROUTING') == '1':
    sys.meta_path.insert(0, ExpertKeepFinder())
