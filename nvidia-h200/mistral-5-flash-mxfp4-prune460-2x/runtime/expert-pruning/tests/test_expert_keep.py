"""Unit test of the load-time pruning: the weight stream, the block mapping, and that routing over the
kept router rows equals the full routing with the dropped experts barred (CPU torch)."""
import copy, json, os, sys, tempfile, types
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "container-files"))
import torch
import ml5_expert_keep as ek
torch.manual_seed(0)

# Mistral 5 Flash: the checkpoint names its 36 routers with these sublayer indices (weight index of
# mistralai/NemoChonk-Flash-422B-A24B-Preview at 5941d16), and params.json has this pattern.
FLASH = "M-M-M*EMEMEM*EMEMEM*EMEMEM*EMEMEM*EMEMEM*EMEMEM*EMEMEMEM*EMEMEM*EMEMEM*EMEMEM*EMEMEM*EMEM-M-"
ROUTERS = [5, 7, 9, 12, 14, 16, 19, 21, 23, 26, 28, 30, 33, 35, 37, 40, 42, 44, 47, 49, 51, 53, 56, 58, 60, 63,
           65, 67, 70, 72, 74, 77, 79, 81, 84, 86]
b2s = ek.block_to_sublayer(FLASH)
assert len(b2s) == 52 and all(FLASH[i + 1] == "E" for i in ROUTERS) and set(ROUTERS) <= set(b2s.values())
assert [s for s in b2s.values() if FLASH[s + 1] == "E"] == ROUTERS

E, K, TOPK = 12, 8, 3
keep_ids = sorted(torch.randperm(E)[:K].tolist())
path = os.path.join(tempfile.mkdtemp(), "keep.json")
json.dump({"5": keep_ids}, open(path, "w"))
keep = ek.load_keep_set(path)

stream = [("layers.5.gate.weight", torch.randn(E, 4)), ("layers.5.router_biases", torch.randn(E)),
          ("layers.7.gate.weight", torch.randn(E, 4)), ("mtp_layers.0.gate.weight", torch.randn(E, 4)),
          ("vision_encoder.transformer.layers.5.attention.wq.weight", torch.randn(2, 2))]
for e in range(E):
    for leaf in ("w1.weight", "w1.weight_scale", "w2.weight", "w2.weight_scale"):
        stream.append(("layers.5.experts.%d.%s" % (e, leaf), torch.full((2,), float(e))))
        stream.append(("layers.7.experts.%d.%s" % (e, leaf), torch.full((2,), float(e))))
        stream.append(("mtp_layers.0.experts.%d.%s" % (e, leaf), torch.full((2,), float(e))))
seen = {}
out = dict(ek.filter_weights(stream, keep, ek._torch_index_select, seen))
assert out["layers.5.gate.weight"].shape[0] == K and out["layers.5.router_biases"].shape[0] == K
assert torch.equal(out["layers.5.gate.weight"], dict(stream)["layers.5.gate.weight"][keep_ids])
assert out["layers.7.gate.weight"].shape[0] == E and out["mtp_layers.0.gate.weight"].shape[0] == E
for new, old in enumerate(keep_ids):
    assert float(out["layers.5.experts.%d.w1.weight" % new][0]) == old
assert "layers.5.experts.%d.w1.weight" % K not in out
assert sum(1 for n in out if n.startswith("layers.7.experts.")) == 4 * E
assert sum(1 for n in out if n.startswith("mtp_layers.0.experts.")) == 4 * E
assert len(seen["5"]) == K and seen["router:5"] == {"gate.weight", "router_biases"}


def route(logits, bias, scale=3.16):
    ids = torch.topk(logits + bias, TOPK, dim=-1).indices
    w = torch.sigmoid(logits).gather(1, ids); w = w / w.sum(-1, keepdim=True) * scale
    return w, ids


logits, bias = torch.randn(50, E), torch.randn(E) * 0.1
barred = torch.full((E,), float("-inf")); barred[keep_ids] = 0
w_full, ids_full = route(logits, bias + barred)                       # the full router, dropped experts barred
w_kept, ids_kept = route(logits[:, keep_ids], bias[keep_ids])         # the router over the kept rows
assert torch.equal(torch.tensor(keep_ids)[ids_kept], ids_full) and torch.allclose(w_kept, w_full)


# install(): the block of a listed sublayer is built with K experts, the others and the MTP layer are not
class MistralLatentMoE:
    def __init__(self, *, vllm_config, config, prefix):
        self.n = config.n_routed_experts


class MistralLarge5ForCausalLM:
    def load_weights(self, weights):
        return {n for n, _ in weights}


os.environ["ML5_EXPERT_KEEP_SET"] = path
moe = types.SimpleNamespace(MistralLatentMoE=MistralLatentMoE)
model = types.SimpleNamespace(MistralLarge5ForCausalLM=MistralLarge5ForCausalLM)
ek.install(moe_module=moe, model_module=model)
cfg = types.SimpleNamespace(hybrid_layer_pattern=FLASH, n_routed_experts=E)
block5 = [b for b, s in b2s.items() if s == 5][0]
assert moe.MistralLatentMoE(vllm_config=None, config=cfg, prefix="model.layers.%d.mlp" % block5).n == K
assert moe.MistralLatentMoE(vllm_config=None, config=cfg, prefix="model.layers.%d.mlp" % (block5 + 1)).n == E
assert moe.MistralLatentMoE(vllm_config=None, config=cfg, prefix="model.layers.52.mlp").n == E and cfg.n_routed_experts == E
names = model.MistralLarge5ForCausalLM().load_weights(stream)
assert "layers.5.experts.%d.w2.weight" % (K - 1) in names and "layers.5.experts.%d.w2.weight" % K not in names
try:
    model.MistralLarge5ForCausalLM().load_weights([s for s in stream if s[0] != "layers.5.router_biases"])
    raise AssertionError("a stream without the router biases must fail")
except RuntimeError:
    pass
print("expert keep test OK")
