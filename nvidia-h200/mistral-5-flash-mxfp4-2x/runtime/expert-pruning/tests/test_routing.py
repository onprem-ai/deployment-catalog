"""Unit test of the routing counter and of routing_split.py against a direct computation (CPU torch)."""
import os, sys, tempfile, types
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "container-files"))
sys.path.insert(0, os.path.join(HERE, "..", "scripts"))
os.environ["ML5_ROUTING_WORK"] = tempfile.mkdtemp()
import torch, torch.nn as nn
import ml5_routing, routing_split
torch.manual_seed(0)
E, K, T, SCALE = 16, 3, 10, 3.16
PATTERN = "M-M*EME"          # blocks 0, 1, 2, 3 at sublayers 0, 2, 3, 5; MoE in blocks 2 and 3


def sigmoid_bias_routing(hidden_states, gating_output, topk, renormalize, *, router_biases, routed_scale,
                         bias_space, is_padding=None):
    logits = gating_output.float(); scores = torch.sigmoid(logits)
    ids = torch.topk(logits + router_biases.float(), k=topk, dim=-1).indices.to(torch.int32)
    w = scores.gather(1, ids.long()); w = w / w.sum(-1, keepdim=True) * routed_scale
    if is_padding is not None:
        ids = ids.masked_fill(is_padding[:, None], -1); w = w.masked_fill(is_padding[:, None], 0.0)
    return w, ids


class MistralLatentMoE(nn.Module):
    def __init__(self, *, vllm_config, config, prefix):
        super().__init__()
        self.router_biases = nn.Parameter(torch.randn(E) * 0.1, requires_grad=False)
        self.route = lambda logits, pad=None: moe.sigmoid_bias_routing(
            None, logits, K, True, router_biases=self.router_biases, routed_scale=SCALE, bias_space="logit",
            is_padding=pad)


moe = types.SimpleNamespace(sigmoid_bias_routing=sigmoid_bias_routing, MistralLatentMoE=MistralLatentMoE)
ml5_routing.install(moe)
cfg = types.SimpleNamespace(hybrid_layer_pattern=PATTERN)
layers = {b: moe.MistralLatentMoE(vllm_config=None, config=cfg, prefix="model.layers.%d.mlp" % b) for b in (2, 3)}
mtp = moe.MistralLatentMoE(vllm_config=None, config=cfg, prefix="model.layers.9.mlp")   # past the pattern: not counted
rt = ml5_routing.RUNTIME
assert sorted(c.sublayer for c in rt.counters.values()) == [3, 5], [c.sublayer for c in rt.counters.values()]

logits = torch.randn(T, E); pad = torch.zeros(T, dtype=torch.bool); pad[-2:] = True
layers[2].route(logits, pad)                      # not armed: nothing counted
rt.set_suite("s1")
w, ids = layers[2].route(logits, pad); mtp.route(logits)
exp_c = torch.zeros(E, dtype=torch.float64); exp_w = torch.zeros(E, dtype=torch.float64)
for i in range(T - 2):
    for j in range(K):
        exp_c[ids[i, j]] += 1; exp_w[ids[i, j]] += float(w[i, j])
rt.set_suite("")                                  # flushes s1
out = torch.load(os.path.join(os.environ["ML5_ROUTING_WORK"], "rank0", "routing-s1.pt"))
assert sorted(out) == [3, 5]
assert torch.equal(out[3]["counts"], exp_c), (out[3]["counts"], exp_c)
assert torch.allclose(out[3]["weight_sum"], exp_w, atol=1e-6)
assert float(out[3]["counts"].sum()) == (T - 2) * K and float(out[5]["counts"].sum()) == 0
assert abs(float(out[3]["weight_sum"].sum()) - (T - 2) * SCALE) < 1e-4

# routing_split: a full profile minus its prompt profile is the second batch alone
rt.set_suite("p"); layers[2].route(logits); rt.set_suite("")
more = torch.randn(7, E)
rt.set_suite("f"); layers[2].route(logits); w2, ids2 = layers[2].route(more); rt.set_suite("")
load = lambda s: torch.load(os.path.join(os.environ["ML5_ROUTING_WORK"], "rank0", "routing-%s.pt" % s))
sp = routing_split.split(load("p"), load("f"))
exp = torch.zeros(E, dtype=torch.float64)
for i in range(7):
    for j in range(K):
        exp[ids2[i, j]] += 1
assert torch.equal(sp[3]["decode"]["counts"], exp) and float(sp[3]["counts"].sum()) == T * K
print("routing counter test OK")
