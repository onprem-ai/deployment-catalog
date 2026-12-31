# 2026-12-20 Bring-up and tuning on one H200

**Hardware:** one NVIDIA H200 (SXM, 143,771 MiB as the driver reports it, driver
580.196.07), a rented cloud VM with 16 vCPUs and 196 GiB RAM, joined to the control plane as
an inference node.

## Starting point

Mistral's own settings on the GPU its model card names: the fork at `16916ca` (Hopper is
supported, no pull request needed), the model card's serve options, MTP with 3 draft tokens,
plus what every profile here states (FP8 KV cache named, prefix caching, at most 128
requests at once, four API servers from the RTX PRO 6000 profile's health-check finding).
Bookings as the other H200 profiles: 131 GiB, 120 GiB of it for the engine, until measured.

The goal, as for the RTX PRO 6000 profile: one fast user and many users at a comfortable
speed, and figures comparable with it (the same workloads and levels).

## First start (revision c672c9f)

Started on the first try: the fork picks the Humming kernels for the MXFP4 experts and the
MXFP8 linears and `MISTRAL_SPARSE_MQA` for the attention, as on SM120 with pull request #7.
"Model loading took 59.75 GiB"; "Available KV cache memory: 57.39 GiB"; "GPU KV cache size:
8,967,038 tokens, Maximum concurrency for 1,048,576 tokens per request: 8.55x"; CUDA graphs
5.36 GiB. Ready about 6 minutes after the weights were on the node.

Answer checks: 37 of 37 (known answers at every `reasoning_effort`, tool calls single and
parallel, JSON schema, image input), hidden number found at 14,764, 117,804 and 471,084
prompt tokens.

`coding-greedy/1.0.0`, 8 requests per level, the probe of the RTX PRO 6000 profile:

| Requests in flight | Total decode tok/s | Tok/s for each user | TTFT p50 / p95 |
|---|---|---|---|
| 1 | 264 | 274.7 | 0.40 / 0.49 s |
| 16 | 2,058 | 137.9 | 0.46 / 0.69 s |
| 64 | 4,077 | 61.8 | 0.57 / 0.74 s |
| 128 | 5,152 | 40.8 | 0.69 / 0.82 s |

Then the full benchmark on these settings, so the card states Mistral's settings measured;
tuning on the H200 is left for a later session.

## Full benchmark on Mistral's settings

`benchmarks/2026-12-20-1537Z-llmperfbench.yaml` (revision c672c9f, replica 7dfc26eb, 15:37
to 16:22 UTC), no failed request:

| Workload | 1 request | Plateau | Best |
|---|---|---|---|
| `max-prefill/1.0.0` | 7,796 prefill tok/s | 24 | 24,303 prefill tok/s at 32 |
| `max-decode/1.1.0` | 226 decode tok/s, 249 for the user | 48 | 3,391 decode tok/s at 80 |
| `mixed-load/1.1.0` | 152 decode tok/s, 246 for the user | 128 | 2,154 decode tok/s at 128 |

`max-decode` per user: 249 tok/s at 1, 127 at 16, 54 at 64 (TTFT p50 0.40, 0.64, 0.90 s).
The default workloads leave out `coding-greedy` (platform issue 128); it ran after them, from
16:30 UTC, and its results are in the same file.

## GPU memory, CPU and host memory

GPU memory by the guide's query: 138,688 MiB at the peak, reached at 15:35 during the answer
checks with the long needle prompts, before the benchmark, and flat from then on. The
engine's own lines account for 119.4 GiB (weights 59.75, KV cache 50.96, CUDA graphs 5.36,
activations 3.37) and say "keeping 17.24 GiB of free device memory out of the KV cache";
the replica held 15.4 GiB more than its 120 GiB engine booking, so the fork's extensible KV
cache grows into that free memory. The hardware booking is set to 136 GiB to cover the peak.

CPU (window 15:37 to 16:23): 2.33 cores median, 4.27 highest, never throttled (four API
servers). Host memory: 11.8 GiB at the peak in the benchmark, 11.3 GiB at start-up, 0 OOM
kills. Limits: CPU 6, memory 18G; `host_bytes` 18 GiB.

Over the whole replica life (15:20 to 17:40 UTC, coding benchmark included): CPU 4.27 cores
at the most while serving, 5.13 during start-up, which the 6-CPU limit throttled for 15 s
(start-up only, never while serving); host memory 11.85 GiB at the most. The coding benchmark
stayed below both (2.94 cores, 11.66 GiB). Limits unchanged: CPU 6, memory 18G.

## CPU and host memory, set by the guide's rules

The limits above (CPU 6, memory 18G) were set by estimate, not by the table "From the
measurement to the profile" of the platform guide "Measuring CPU and host memory". Set again
from the metrics store, replica 7dfc26eb, container `inference`:

| Window (UTC) | Cores, median | Cores, highest | Throttled | Host memory, peak |
|---|---|---|---|---|
| start-up 15:12-15:22 | 1.04 | 5.13 | 2.0 % | 10.28 GiB |
| default benchmark 15:38-16:22 | 2.35 | 4.27 | 0 % | 11.84 GiB |
| `coding-greedy` 16:31-17:39 | 1.60 | 2.94 | 0 % | 11.84 GiB |

No OOM kill.

| Value | Set | Rule |
|---|---|---|
| `reservations.cpus` | 3 | median under load 2.35, rounded up |
| `limits.cpus` | 7 | highest under load 4.27 × 1.5 = 6.4, rounded up |
| `reservations.memory` | 12G | peak 11.84 GiB, rounded up |
| `limits.memory` | 15G | 11.84 × 1.25 = 14.8, rounded up; 3.2 GiB above the peak |
| `hardware.memory.host_bytes` | 15 GiB | the sum of the memory limits |

Only the limits changed after the benchmarks: they measured the compose file before this
change.
