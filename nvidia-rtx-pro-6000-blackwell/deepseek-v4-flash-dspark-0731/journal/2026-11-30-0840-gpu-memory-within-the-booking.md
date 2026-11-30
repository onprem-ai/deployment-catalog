# 2026-11-30 GPU memory within the 94 GiB booking

**Hardware:** 2 × NVIDIA RTX PRO 6000 Blackwell Server Edition (97,887 MiB each; an idle GPU
shows 97,251 MiB usable). Image and engine settings unchanged apart from the memory share.

## Why

The card booked 97,280 MiB (95 GiB) per GPU, above the product's 94 GiB target (total minus
1 GiB for the driver), and told vLLM `--gpu-memory-utilization 0.98`. Under load the replica
held up to 96,742 MiB, which fit only because the booking was above the target; a 95 GiB
booking is more than an idle GPU of the product ever shows free.

## Change

- Hardware booking 97,280 -> **96,256 MiB** (94 GiB), the target.
- Engine booking `--gpu-memory-utilization 0.98` -> **0.966** (98,507,912,380 bytes per GPU),
  so that the engine's overshoot under load (about 1.7 GiB) plus a margin fits the booking.

## Measurement (2026-11-30 08:38 UTC)

GPU memory read on the node with `nvidia-smi` ten times per second per GPU (the control plane's
own samples, every few seconds, miss short peaks). Load through the gateway: one fresh
250,039-token prompt (no prefix-cache hit), then 8 fresh 46,192-token prompts at once. All
answers correct (long prompt 39 s, parallel 5-30 s).

| | Peak per GPU | Margin to 96,256 MiB |
|---|---|---|
| Before (share 0.98, booking 97,280 MiB), agentic load, 3 days | 96,742 MiB | -486 MiB (over the 94 GiB target) |
| **Share 0.966**, after the long prompt | **95,697 MiB** | **559 MiB** |
| **Share 0.966**, during the 8 parallel prompts | 95,697 MiB | 559 MiB |

The control plane's metric for the replica agrees (95,688 MiB). vLLM's start-up figures:
KV cache **465,642 tokens** (was 539,477), 1.78 requests of 262,144 tokens at once; CUDA graph
pool 0.24 GiB.

## Cost

The KV pool shrinks by 14 % (539,477 -> 465,642 tokens); the context (262,144) and every other
setting are unchanged. The measured breakdown in `ai-deploy.yaml` is this run's peak: weights and
CUDA graphs as before, the KV cache scaled to the new pool, and the rest as runtime overhead.
