# 2026-12-30 First start on four H200

The profile's first start, on a rented machine with eight H200 (140.4 GiB each, 139.8 GiB free
on an empty GPU), 128 CPUs, 1.5 TiB of host memory and a network SSD that delivers about
370 MiB/s. The profile runs on four of the GPUs, deployed by a control plane (5.10.10) from
this profile's files. The other four GPUs ran the routing profile of
`mistral-5-flash-mxfp4-prune460-2x` at the same time.

## The weights

- Download of the 13 weight files (240.5 GiB) at revision `5941d16`: 12 min 38 s.
- Loading them onto the four GPUs takes about 11 minutes from this disk
  (`Loading safetensors using Runai Model Streamer`, 77,432 tensors in 11 min 02 s).
- The Run:ai streamer reads the disk itself and does not use the operating system's file
  cache: with every weight file held in the cache, a start still read the disk at its full
  370 MiB/s for the whole load. Two loads at the same time share that rate.

## The engine's start limit

The first start through the control plane ended after ten minutes: `TimeoutError: Timed out
waiting for engine core processes to start ... Waited 600s (configured by
VLLM_ENGINE_READY_TIMEOUT_S)`. The engine has a start limit of its own, apart from the compose
health check's `start_period` (3600 s here), and 240 GiB from this disk take longer than its
600 s. `compose.yaml` now sets `VLLM_ENGINE_READY_TIMEOUT_S` to 3600. The second start, with
it, reached serving.

One start ran while another deployment loaded its weights from the same disk; its
`Model loading took` line then says 1337 s. Starts are compared only when nothing else reads
the disk.

## GPU memory at the start

From the engine's log of the serving replica, for each of the four GPUs, with MTP (3 draft
tokens) and `--gpu-memory-utilization` at the engine booking of 120 GiB:

| Part | GiB |
|---|---|
| Weights (`Model loading took`) | 63.74 |
| Weights and non-torch memory (`Actual usage`) | 64.8 |
| Peak activation | 2.67 |
| CUDA graphs | 5.64 |
| Kept for transient activations | 4.07 |
| KV cache (11,093 blocks) | 45.38 |
| Free device memory kept out of the KV cache by the booking | 15.57 |

`GPU KV cache size: 5,624,687 tokens`, 5.36 requests of the full 1,048,576 tokens. That is
8,663 bytes of KV cache on each GPU for each token.

The same checkpoint without MTP and without prefix caching (the routing profile on the other
four GPUs, the same booking): 62.39 GiB weights and non-torch memory, 0.22 GiB CUDA graphs,
52.32 GiB KV cache for 7,079,932 tokens, 7,935 bytes on each GPU for each token.

## Answer checks

`runtime/expert-pruning/scripts/checks.py` of `mistral-5-flash-mxfp4-prune460-2x`, against
the serving replica of this profile after the benchmarks:

- `full`: 60 of 60. Known answers at every reasoning effort, each asked three times, the
  single and the parallel tool call, the answer from a tool result, the JSON schema output
  and the two image cases.
- `needle`: the number hidden at 10, 50 and 90 % of a long prompt found 9 of 9 times, in
  prompts of 101,154 to 969,314 tokens.

Against the same checkpoint without MTP (the routing profile) `full` gave 59 of 60, the
image check naming its blue square "Teal". The check then sent a plain square of 64 pixels.
Asked six times each with the served sampling (temperature 1.0), this replica names a red
square of 64 pixels right 4 times and a blue one 3 times ("Orange", "White"), a blue one of
224 pixels 4 times, and red, blue and green of 512 pixels 6 of 6 times; with temperature 0
it names all but the 64-pixel blue right. The check now sends 512 pixels.

## Benchmark

The control plane's benchmark against the serving replica, nothing else on its four GPUs:
`benchmarks/2026-12-30-1917Z-llmperfbench.yaml` (the default workloads, 19:17 to 20:20 UTC)
and `benchmarks/2026-12-30-2021Z-llmperfbench.yaml` (`coding-greedy`, 20:21 to 21:26 UTC).
No request failed, of 2,640 and of 1,424.

| Workload | 1 request | Plateau | Best |
|---|---|---|---|
| `max-prefill/1.0.0` | 7,420 prefill tok/s | 32 | 21,870 prefill tok/s at 40 |
| `max-decode/1.1.0` | 203 decode tok/s, 222 tok/s for the user | 48 | 2,983 decode tok/s at 80 |
| `mixed-load/1.1.0` | 141 decode tok/s, 217 tok/s for the user | 112 | 1,826 decode tok/s at 128 |
| `coding-greedy/1.0.0` | 229 decode tok/s, 246 tok/s for the user | 96 | 4,509 decode tok/s at 128 |

| Requests in flight | Total decode tok/s | Tok/s for each user | Time to first token, p50 / p95 |
|---|---|---|---|
| 1 | 229 | 246 | 0.41 / 0.58 s |
| 2 | 429 | 230 | 0.46 / 0.65 s |
| 4 | 711 | 189 | 0.46 / 0.65 s |
| 8 | 1,177 | 151 | 0.57 / 0.70 s |
| 12 | 1,488 | 131 | 0.49 / 0.76 s |
| 16 | 1,795 | 115 | 0.53 / 0.91 s |
| 20 | 2,062 | 105 | 0.51 / 0.77 s |
| 24 | 2,229 | 96 | 0.51 / 0.88 s |
| 32 | 2,653 | 86 | 0.56 / 0.81 s |
| 40 | 2,952 | 75 | 0.58 / 0.78 s |
| 48 | 3,171 | 68 | 0.60 / 0.89 s |
| 64 | 3,467 | 55 | 0.64 / 0.87 s |
| 80 | 3,690 | 46 | 0.66 / 0.98 s |
| 96 | 4,364 | 45 | 0.73 / 1.08 s |
| 112 | 4,458 | 40 | 0.73 / 1.10 s |
| 128 | 4,509 | 35 | 0.78 / 1.09 s |

Tok/s for each user is 1 divided by the median time between two tokens of an answer.

The drafter over both runs (`vllm:spec_decode_*`, 2.39 million drafts by 20:55 UTC): the
first draft token accepted 70.7 %, the second 47.7 %, the third 31.9 %, 1.50 draft tokens
kept for each step.

## GPU memory under load

`max_over_time(sum by (inference_service_replica_id, gpu_uuid)
(onprem_ai_inference_service_replica_gpu_vram_used_bytes{...})[...])` from the metrics store,
the same on each of the four GPUs: 85.56 GiB over the start, 131.94 GiB over the default
workloads, 125.32 GiB over `coding-greedy`. The peak of 131.94 GiB is 11.94 GiB above the
engine booking of 120 GiB (the fork's KV cache grows into memory the engine reports as kept
free) and 4.06 GiB below the hardware booking of 136 GiB. Both bookings stay.
`ai-deploy.yaml` holds the parts: weights 63.74 GiB, CUDA graphs 5.64 GiB, KV cache
45.38 GiB, and 17.18 GiB for the rest up to the peak.

## CPU and host memory

Measured from the metrics store, replica `8c77fdbb`, start-up 18:46 to 19:14 UTC, default
workloads 19:17 to 20:21 UTC, `coding-greedy` 20:21 to 21:27 UTC. The container ran with
the first values: limits of 32 CPUs and 64G.

| Container | Window | Cores, median | Cores, highest | Throttled | Host memory, peak |
|---|---|---|---|---|---|
| inference | start-up | 2.1 | 5.1 | 2.4 % | 25.62 GiB |
| inference | default workloads | 6.3 | 7.3 | 0 % | 27.40 GiB |
| inference | `coding-greedy` | 6.2 | 7.0 | 0 % | 27.45 GiB |

No memory limit hit and no out-of-memory kill in any window.

Set (rule): reservations 7 CPUs (median 6.3, up) and 28G (peak 27.45, up); limits 11 CPUs
(7.3 x 1.5, up) and 35G (27.45 x 1.25, up); `host_bytes` 35 GiB (sum of limits). The
benchmark files name the compose file with the first values (`compose_sha256` `f9847d35`);
the limits and `--gpu-memory-utilization 0.8583`, the share the deploy writes from the
engine booking, were set after the runs.
