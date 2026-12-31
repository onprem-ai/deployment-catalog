# 2026-12-21 Pruning tooling for Mistral's fork, before any GPU time

Nothing is started or measured in this entry. It records why a pruned profile on two H200, what was
written for it, and what only a run can answer.

## Why prune

The unpruned checkpoint is 240.5 GiB, 206.4 GiB of it routed experts (read from the headers of the 13
weight files: 189.0 GiB packed MXFP4 expert weights and 11.8 GiB scales in the 36 MoE sublayers, 5.6 GiB
in the MTP layer) and 34.1 GiB BF16. On two H200 that is about 122 GiB for each GPU of the 139.8 GiB
free on one, which leaves about 18 GiB for CUDA graphs, activations and the KV cache: an estimated 6 to
12 GiB of KV cache. The goal is a KV cache of about 1.5 million tokens. Mistral 5 Nano holds 6,872 bytes
for each token (57.39 GiB for 8,967,038 tokens, FP8); Flash has 12 sparse attention layers against Nano's
8 and twice the indexer heads, so 10 to 17 KB for each token is the estimate, 14 to 24 GiB for 1.5
million tokens. Keeping 410 of 512 experts (a cut of 20 %) frees about 20 GiB for each GPU and covers the
high estimate; the first start of the unpruned four-GPU profile prints the real bytes for each token, and
the number of experts kept is chosen from that.

## What was written

`runtime/expert-pruning/` (its README has the parts and the run order) and `container-files/`:
load-time pruning for the fork (`ml5_expert_keep.py`), routing counters (`ml5_routing.py`), the profiling
compose file, the profiling client, the prompt and answer split, the answer checks. The unit tests pass on
CPU: the counter and the split against a direct computation, the weight stream, the block mapping against
Flash's pattern and router sublayers, and the equality of routing over kept rows with the full routing
with the dropped experts barred.

Read in the fork at `16916ca`:

- Routing is `sigmoid_bias_routing` (`vllm/models/mistral/mistral_large5/nvidia/moe.py`): sigmoid scores,
  top 10 by logit plus bias, weights renormalized over the picked experts. Pruning router rows is exact.
- The number of experts of a MoE comes from `config.n_routed_experts` when `MistralLatentMoE` is built;
  the packed MXFP4 buffers are allocated with it. The patch gives each listed MoE a config with the kept
  number; the MTP layer's config is a copy of its own and keeps 512.
- Both loaders (`mistral` and `runai_streamer`) hand the model a stream of names and tensors, which the
  patch rewrites.
- Mistral 5 runs eagerly inside CUDA graphs (no `torch.compile`), so counters made of tensor operations
  count in graph replays too. Padding rows carry expert id -1 and are not counted.
- The fork's per-rank routing (SP residual) is SM100 only: on H200 every rank routes every token.

## What only a run answers

- Whether the fork starts with fewer than 512 experts in a sublayer (kernel set-up, MTP beside a pruned
  target, tensor parallel 2).
- The real KV cache bytes for each token of Flash, and how far the fork's KV cache grows past the engine
  booking on two GPUs (15.4 GiB on Nano on one H200).
- The routing statistics themselves, and with them the keep set and what it costs in the answer checks.

## Floors

The DeepSeek V4.1 keep sets hold three floors in every layer: reasoning 0.95 (GSM8K train and MATH
train, 2,000 prompts), agentic work across domains 0.92 (the solved tasks of six agentic benchmarks) and
native tool calls 0.92 (600 Berkeley Function Calling Leaderboard prompts). The reasoning and tool-call
corpora are ready. The agentic statistic is a model's own routing and has to be recorded on Flash by
running the benchmarks against the profiling deployment.
