# Expert pruning for Mistral 5 Flash on Mistral's vLLM fork

The code that builds and loads the keep set of the two-H200 profile `mistral-5-flash-mxfp4-prune460-2x`: fewer than the
512 routed experts per MoE sublayer, chosen from the routing the unpruned model shows, so the checkpoint
and a KV cache for long contexts fit two GPUs. The method is the one of the DeepSeek V4.1 Flash profiles
(`nvidia-rtx-pro-6000-blackwell/deepseek-v4-1-flash-1017-prune210-coder/runtime/expert-pruning`, article
[Domain-focused expert pruning](https://www.onprem.ai/en/knowhow/domain-focused-expert-pruning/)); this
folder holds what Mistral's fork needs instead of SGLang's. The profile's journal records the runs.

## Why pruning is exact here

Mistral 5 scores each expert on its own (sigmoid of the router logit, no softmax across experts), picks the
top 10 by logit plus load-balancing bias, and normalizes the weights over the picked experts only
(`sigmoid_bias_routing` in the fork). Removing an expert's router row is the same as giving it a bias of
minus infinity: the model routes as the full model would with those experts barred.

The checkpoint stores every routed expert as tensors of its own
(`layers.<sublayer>.experts.<e>.w1.weight`, `.w1.weight_scale`, `.w2.*`, packed MXFP4), so dropping experts
needs no requantization and no pruned copy of the weights.

## The parts

| File | What it does |
|---|---|
| `../../container-files/sitecustomize.py` | Patches the fork as its modules are imported, switched by environment variables. |
| `../../container-files/ml5_expert_keep.py` | `ML5_EXPERT_KEEP_SET=<keep set>`: builds each listed MoE with as many experts as the set keeps, drops the other experts' tensors from the weight stream, renumbers the kept ones and keeps the same router rows. The MTP layer keeps all experts. |
| `container-files/ml5_routing.py` | `ML5_ROUTING=1`: sums, per sublayer and expert, what the routing function returns (count, gate-weight mass), and adds `/routing/control`, `/routing/status` and `/routing/file` to the API server. |
| `compose.profiling.yaml` | The profiling deployment: the unpruned four-H200 profile with the counters, without speculative decoding and without prefix caching. |
| `scripts/profile_routing.py` | Arms the counters, sends a corpus, saves rank 0's statistics and checks that the ranks agree. |
| `scripts/routing_split.py` | Prompt and answer routing apart: a corpus profiled with one answer token, subtracted from the same corpus profiled with its answers. |
| `scripts/checks.py` | Answer checks through the OpenAI API: known answers at every reasoning effort, tool calls, JSON schema, image, needle in long context, GSM8K, well-formed tool calls. |
| `tests/` | The counter and the split against a direct computation, the weight stream, the block mapping, and that routing over kept router rows equals the full routing with the dropped experts barred (CPU torch). |

The keep set itself is built with the DeepSeek profile's `scripts/build_keep_set.py`, which reads the
statistics format `routing_split.py` writes: a 0/1 program per sublayer that keeps exactly K experts,
maximizes the weighted routing mass of the ranking corpora and holds every floor.

## Keys of a keep set

`{"<sublayer>": [expert ids]}`, the sublayer as the checkpoint numbers it. Flash has 36 routed MoE
sublayers (5, 7, 9, 12, ... 86) of the 92 in `hybrid_layer_pattern`; a decoder block's MoE is stored under
the index of the block's mixer. Every listed sublayer keeps the same number of experts.

## Run order

1. Deploy `compose.profiling.yaml` on four H200 (a copy of `mistral-5-flash-mxfp4-4x` in a draft, with
   `container-files/` holding `sitecustomize.py` and `ml5_routing.py`). Its log says
   `[ml5-routing] routing counters installed`.
2. For each corpus: `ML5_MAX_TOKENS=1 profile_routing.py <suite>-prompt corpus.jsonl stats/`, then
   `ML5_MAX_TOKENS=<answer length> profile_routing.py <suite>-full corpus.jsonl stats/`, then
   `routing_split.py stats/routing-<suite>-prompt.pt stats/routing-<suite>-full.pt stats/<suite>.pt`.
   Traffic of an agent harness: `profile_routing.py arm <suite>`, run the harness, `save <suite> stats/`.
3. `build_keep_set.py --keep K --stats ... --floor ... --out keep460.json` (the profile's journal has the
   command), into the profile's `container-files/`.
4. Deploy the profile on two H200. Its log says `ml5 expert keep set: loaded K experts in each of 36 sublayers`.
5. `checks.py full`, `needle`, `gsm8k` and `tools` on the unpruned and on the pruned deployment.

Tests: `uv run --with torch python tests/test_routing.py` and `tests/test_expert_keep.py`.
