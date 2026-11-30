# 2026-11-30 GPU memory peak: the allocator, not the share

**Hardware:** 2 × NVIDIA RTX PRO 6000 Blackwell Server Edition (97,887 MiB each; an idle GPU
shows 97,251 MiB usable). Image and engine settings as before.

## Why

The card booked 97,152 MiB per GPU, the whole usable GPU, because its measured peak after long
prompts was 97,027-97,057 MiB. The product's target for a hardware booking is now its total minus
900 MiB, 96,987 MiB (platform-alpha #448); the previous target was 96,256 MiB (94 GiB).

## Measurements

GPU memory read on the node with `nvidia-smi`, ten readings per second per GPU (the control
plane's own samples every few seconds missed the peak, or caught it only in some runs). Load
through the gateway: one fresh 288,519-token prompt, then 12 fresh 46,212-token prompts at once.
Every answer correct in every run.

| Engine share | Prefill chunk | `expandable_segments` | Peak after the long prompt | Peak, 12 parallel | KV pool | Long prompt |
|---|---|---|---|---|---|---|
| 0.961 | 1,024 | no | 97,053 MiB | | | 63 s |
| 0.947 | 1,024 | no | **97,127 MiB** | 95,293 MiB | 655,394 tokens | 63 s |
| 0.947 | 512 | no | **97,189 MiB** | 94,305 MiB | 820,214 tokens | 101 s |
| 0.947 | 512 | yes | 92,085 MiB | 92,085 MiB | 834,307 tokens | 99 s |
| **0.975** | **1,024** | **yes** | **95,391 MiB** | **95,391 MiB** | **1,059,618 tokens** | **63 s** |

- Without `expandable_segments`, a long prefill takes the GPU to within about 120 MiB of full,
  whatever the engine's share: lowering the share from 0.975 to 0.947 only moved memory from the
  KV pool to the spike. A smaller prefill chunk does not help either.
- The spike is fragmentation in PyTorch's caching allocator: with
  `PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True` it is gone, and the peak stays below the
  engine's own budget plus 0.6 GiB.

## Change

- `PYTORCH_CUDA_ALLOC_CONF: "expandable_segments:True"` in the compose file. Share 0.975, prefill
  chunk 1,024 and every other setting unchanged.
- Hardware booking 97,152 -> **96,987 MiB**, the new target: the peak 95,391 MiB leaves
  **1,596 MiB**. The booking depends on platform-alpha #448; under the previous 96,256 MiB
  target the margin would be 865 MiB.
- Measured breakdown and KV pool from this run: 1,059,618 tokens (was 1,014,536), 3.53
  requests of 300,000 tokens at once. Long prompts are as fast as before.
