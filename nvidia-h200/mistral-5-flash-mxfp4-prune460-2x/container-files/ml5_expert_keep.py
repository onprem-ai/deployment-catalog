"""Expert pruning for Mistral 5 (Mistral's vLLM fork) at load time (onprem.ai).

ML5_EXPERT_KEEP_SET names a keep-set JSON: {"<sublayer>": [expert ids], ...}, the sublayer
being the index the checkpoint names the router with (`layers.<sublayer>.gate.weight`). For
every listed sublayer:

- the routed MoE of that decoder block is built with as many experts as the set keeps
  (`n_routed_experts`), so the engine allocates only those;
- the checkpoint stream `MistralLarge5ForCausalLM.load_weights` receives is rewritten:
  routed expert tensors of experts not in the set are dropped, kept experts are renumbered
  0..k-1 in ascending id order, and the router (`gate.weight`, `router_biases`) keeps the
  same rows in the same order.

The MTP layer (`mtp_layers.*`) and sublayers the set does not list keep all experts.

This is exact, not an approximation of masking: the model scores each expert on its own
(sigmoid, no softmax across experts), selects the top k by logit plus bias and normalizes
the weights over the selected experts only (`sigmoid_bias_routing`). Removing a router row
is the same as giving that expert a bias of minus infinity.
"""
import copy
import json
import os
import re

_EXPERT = re.compile(r"^(?P<pre>(?:.*\.)?)layers\.(?P<idx>\d+)\.experts\.(?P<e>\d+)\.(?P<rest>.+)$")
_ROUTER = re.compile(r"^(?P<pre>(?:.*\.)?)layers\.(?P<idx>\d+)\.(?P<what>gate\.weight|router_biases)$")
_BLOCK = re.compile(r"(?:^|\.)layers\.(\d+)\.mlp$")
MIXERS = "M*"   # the symbols of hybrid_layer_pattern that start a decoder block


def load_keep_set(path):
    raw = json.load(open(path))
    keep = {}
    for key, ids in raw.items():
        ids = sorted(int(i) for i in ids)
        if len(set(ids)) != len(ids):
            raise ValueError("keep set %s: duplicate expert ids in %r" % (path, key))
        keep[str(int(key))] = ids
    sizes = {len(v) for v in keep.values()}
    if len(sizes) != 1:
        raise ValueError("keep set %s: sizes differ between sublayers: %s" % (path, sorted(sizes)))
    return keep


def block_to_sublayer(pattern):
    """{decoder block index: checkpoint sublayer index} of a hybrid_layer_pattern."""
    out, block = {}, -1
    for i, symbol in enumerate(pattern):
        if symbol in MIXERS:
            block += 1
            out[block] = i
    return out


def filter_weights(weights, keep, index_select, seen=None):
    """Rewrite a (name, tensor) stream. index_select(tensor, ids) returns tensor rows ids."""
    remap = {key: {e: i for i, e in enumerate(ids)} for key, ids in keep.items()}
    for name, tensor in weights:
        m = _EXPERT.match(name)
        if m:
            table = remap.get(m["idx"])
            if table is None:
                yield name, tensor
                continue
            new = table.get(int(m["e"]))
            if new is None:
                continue
            if seen is not None:
                seen.setdefault(m["idx"], set()).add(new)
            yield "%slayers.%s.experts.%d.%s" % (m["pre"], m["idx"], new, m["rest"]), tensor
            continue
        m = _ROUTER.match(name)
        if m:
            ids = keep.get(m["idx"])
            if ids is not None:
                if tensor.shape[0] <= ids[-1]:
                    raise ValueError("%s has %d rows, keep set needs id %d" % (name, tensor.shape[0], ids[-1]))
                tensor = index_select(tensor, ids)
                if seen is not None:
                    seen.setdefault("router:" + m["idx"], set()).add(m["what"])
        yield name, tensor


def _torch_index_select(tensor, ids):
    import torch
    return tensor.index_select(0, torch.tensor(ids, dtype=torch.long, device=tensor.device)).contiguous()


def install(moe_module=None, model_module=None):
    """Patch the fork's classes. Called by sitecustomize.py as each module is imported."""
    path = os.environ.get("ML5_EXPERT_KEEP_SET")
    if not path:
        return
    keep = load_keep_set(path)
    k = len(next(iter(keep.values())))

    if moe_module is not None and not getattr(moe_module.MistralLatentMoE.__init__, "_ml5_keep", False):
        cls = moe_module.MistralLatentMoE
        original_init = cls.__init__

        def __init__(self, *, vllm_config, config, prefix, **kwargs):
            m = _BLOCK.search(prefix)
            sub = block_to_sublayer(getattr(config, "hybrid_layer_pattern", "")).get(int(m.group(1))) if m else None
            if sub is not None and str(sub) in keep:
                config = copy.copy(config)
                config.n_routed_experts = k
            original_init(self, vllm_config=vllm_config, config=config, prefix=prefix, **kwargs)

        __init__._ml5_keep = True
        cls.__init__ = __init__
        print("ml5 expert keep set: %s, %d experts in %d sublayers" % (path, k, len(keep)), flush=True)

    if model_module is not None and not getattr(model_module.MistralLarge5ForCausalLM.load_weights, "_ml5_keep", False):
        cls = model_module.MistralLarge5ForCausalLM
        original_load = cls.load_weights

        def load_weights(self, weights, *args, **kwargs):
            seen = {}
            out = original_load(self, filter_weights(weights, keep, _torch_index_select, seen), *args, **kwargs)
            short = [s for s in keep if len(seen.get(s, ())) != k or len(seen.get("router:" + s, ())) != 2]
            if short:
                raise RuntimeError("ml5 expert keep set: sublayers without all kept experts or router rows: %s" % short)
            print("ml5 expert keep set: loaded %d experts in each of %d sublayers" % (k, len(keep)), flush=True)
            return out

        load_weights._ml5_keep = True
        cls.load_weights = load_weights
