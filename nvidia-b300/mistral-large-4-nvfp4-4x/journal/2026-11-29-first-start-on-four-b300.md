# 2026-11-29 First start on four B300, answer checks, full benchmark, GPU memory, CPU and host memory

**Hardware:** one machine with eight NVIDIA B300 SXM6 PC (275,040 MiB each, CUDA compute capability
10.3), 192 vCPUs, 2,724 GiB of RAM, driver 580.196.07, Ubuntu 24.04, Docker 29.10.0. The replica ran
on GPUs 0 to 3; GPUs 4 to 7 were idle. **Engine:** vLLM `0.34.0`, image
`vllm/vllm-openai:v0.34.0@sha256:20fdb089…`. Deployed through the control plane's development stack
from the `drafts` catalog, inference service `0aa6f41a-e496-45b8-b676-2045dfad325e`; the inference
node ran release 5.7.0 and reached the control plane through an SSH tunnel.

**Precision:** weights as Mistral ships the NVFP4 checkpoint (experts NVFP4, attention and shared
experts FP8); KV cache FP8 (`--kv-cache-dtype fp8_ds_mla`); the DSpark drafter is in the checkpoint.

**Goal:** a first measurement of the four-GPU layout, which vLLM's recipe does not list for B300.
No tuning round beyond what the start needed. 14:54 to 17:44 UTC.

## Before the start

The weight files (568 GiB) were read once on the machine, outside any container, in 811 s. The
engine then loads from the machine's file cache, with the profile's 256G memory limit unchanged.
Without that, vLLM reads the checkpoint from the disk at every start: `Auto-prefetch is disabled
because … the checkpoint size (568.15 GiB) exceeds 90% of available RAM (244.62 GiB)`, the
container's limit.

## First start

Ready 16.75 minutes after the deploy (15:11:36 to 15:28:21 UTC), on the first try:

- `Model loading took 147.62 GiB memory and 93.927055 seconds` on each GPU.
- FlashInfer autotune 6.4 minutes (15:20:32 to 15:26:54). Its cache file is inside the container, so
  every start runs it again; `--disable-flashinfer-autotune` skips it and was not tried.
- `Graph capturing finished in 44 secs, took 6.26 GiB`.
- `Free memory on device (265.11/267.69 GiB) on startup. Desired GPU memory utilization is (0.9488,
  253.98 GiB). Actual usage is 148.59 GiB for consumed memory (weights + non-torch), 1.49 GiB for peak
  activation, and 6.26 GiB for CUDAGraph memory.`
- `30170 KV cache blocks (90.98 GiB) fit within the requested 253.98 GiB. Torch may reserve up to
  171.05 GiB.`
- `GPU KV cache size: 1,930,880 tokens, Maximum concurrency for 262,144 tokens per request: 7.37x`.
- `init engine (profile, create kv cache, warmup model) took 770.40 s`.

Warnings in the start-up log:

- `Draft model MistralLarge4DSparkForCausalLM does not support external multimodal embeddings …
  using text-only draft inputs instead`.
- `KV cache page sizes cannot be unified; treating sliding-window layers as full attention for cache
  allocation.`
- `[MNNVL] FABRIC handles failed on this host; using POSIX file descriptors instead` (`CUDA error
  code=800 (CUDA_ERROR_NOT_PERMITTED)` for each rank).
- `Padding num_heads from 16 to 64 for FP8 sparse decode kernel`.
- `gpu_memory_utilization=0.9488 caps this instance at 253.98 GiB, keeping 8.28 GiB of free device
  memory out of the KV cache`: the engine booking.

The deploy warned for each GPU that `NVIDIA B300 SXM6 PC` is not in the hardware catalog.

## Time to ready

From the deploy (or redeploy) request to the replica serving, with the image on the machine and the
weights in the machine's file cache.

| Start | Time to ready | Weights | Engine start | Notes |
|---|---|---|---|---|
| First start | 16.75 min (15:11:36 to 15:28:21 UTC) | 147.62 GiB on each GPU in 94 s | 770 s, of it 6.4 min FlashInfer autotune and 44 s CUDA graph capture | |
| Second start, with four API server processes | 16.4 min (15:43:00 to 15:59:26 UTC) | from the file cache | 776 s | the autotune runs again at every start |

Filling the file cache took 811 s once, before the first start. A start that reads the 568 GiB from
the disk was not measured.

## Answer checks (through the API gateway)

| Check | Result |
|---|---|
| Image: left half red, right half blue | correct |
| 8 questions with known answers, 3 times each, temperature 0.7 | 24 / 24 |
| Reasoning: default, `reasoning_effort` low and high | correct; 103, 93 and 755 reasoning tokens |
| `chat_template_kwargs` | refused: HTTP 400, "chat_template is not supported for Mistral tokenizers" |
| Two tool calls in one turn; answer from both results | yes; yes |
| Hidden code at 48,216 / 96,115 / 200,388 prompt tokens | found; 4.8 / 10.0 / 18.0 s |

## The health check restarted a busy engine

The first coding probe failed at 128 requests in flight: `the stream sent an error: The server had
an error while processing your request`. The engine had not failed: its log shows `200 OK` to the
last line. The inference node had restarted it (error report
`01a227f6-d249-71aa-a38e-c2fb6eee1698`, `inference-service-replica-health-check-timeout`): `container
"inference" was running and has now failed 3 checks in a row. Last check: GET …/health failed …
context deadline exceeded.` One API server process, busy with 128 long prompts, did not answer
`/health` in time.

With `--api-server-count 4` (`Started 4 API server processes`) the same probe passed. Second start:
16.4 minutes, the same KV cache.

## The probe

`replicas_benchmark_start` with `coding-greedy/1.0.0`, `concurrency_levels: [1, 8, 32, 128]` and
`requests_per_level: 8`, after a warm-up probe; `measure_while_serving_clients` true (the service had
no other caller). The load generator could not read the coding prompts at first (`/benchmark-files/
SHA256SUMS: permission denied`): an installed inference node keeps a cached file set readable by its
own account only, and the load generator runs as uid 1000. For this session uid 1000 got read access
with an ACL.

| Requests in flight | Decode tok/s | ITL p50 | TTFT p50 |
|---|---|---|---|
| 1 | 242 | 3.9 ms | 0.32 s |
| 8 | 1,083 | 7.1 ms | 0.41 s |
| 32 | 2,712 | 12.0 ms | 0.47 s |
| 128 | 5,760 | 22.7 ms | 0.58 s |

Draft acceptance by position (the engine's counters): 0.82, 0.64, 0.50 after the probe, 1.96 accepted
tokens for each draft of 3; 0.79, 0.60, 0.43 (1.82) over the whole session, most of it the
benchmark's random-word prompts. No preemption.

## Full benchmark

`benchmarks/2026-11-29-1614Z-llmperfbench.yaml`, on the committed settings (its `compose_sha256` is this profile's `compose.yaml`), load
generator `dev-892868be` from a local registry, 16:14:22 to 17:44:13 UTC, no failed request at any
level. The run was stopped on request during `coding-greedy`, after its tenth level; the file holds
those ten levels with `stop_reason: cancelled` and the three other workloads complete. The file names
the GPU as the driver does, `NVIDIA B300 SXM6 PC`: the hardware catalog had no B300 product.

| Workload | 1 request | Plateau | Best |
|---|---|---|---|
| `max-prefill/1.0.0` | 7,480 prefill tok/s, first token after 0.75 s | 16 | 16,522 prefill tok/s at 32 |
| `max-decode/1.1.0` | 228 decode tok/s, 4.0 ms per token | 128 | 5,231 decode tok/s at 160 |
| `mixed-load/1.1.0` | 150 decode tok/s | 96 | 1,967 decode tok/s at 112 |
| `coding-greedy/1.0.0` (10 levels) | 246 decode tok/s | | 2,869 decode tok/s at 40 |

`max-decode` ended at 192 (5,201 decode tok/s) on the plateau rule; the engine runs at most 128
sequences.

## GPU memory

Read every 30 s during the benchmark (`inference_services_read` `get`, `vram_used_bytes`): 209
samples, the highest of the four GPUs.

| Part | Bytes | GiB | Source |
|---|---|---|---|
| `model_weights` | 158,505,768,059 | 147.62 | `Model loading took 147.62 GiB memory` (the drafter included) |
| `cuda_graphs` | 6,721,623,818 | 6.26 | `Graph capturing finished in 44 secs, took 6.26 GiB` |
| `kv_cache` | 97,689,031,148 | 90.98 | `30170 KV cache blocks (90.98 GiB) fit within the requested 253.98 GiB` |
| `runtime_overhead` | 22,208,168,591 | 20.68 | the peak minus the parts above |
| **Peak** | 285,124,591,616 | 265.54 | at 16:51:54 UTC, in `max-decode` at 128 requests in flight and above |

- KV cache: 1,930,880 tokens (`GPU KV cache size`).
- The engine's budget from the log is 253.98 GiB, the 254 GiB engine booking. The peak is 11.6 GiB
  above it.
- The hardware booking was 264 GiB, 1.5 GiB below this peak. It is now 267 GiB: 1.46 GiB of headroom,
  and 2.1 GiB below what the engine saw free on a B300 (267.69 GiB).
- The peak did not grow after `max-decode`: `mixed-load` and the coding levels stayed at it.
- GPU memory when ready: 250.84 GiB.
- `drafters` is left out: the drafter's memory is inside `Model loading took`.

## CPU and host memory

Read every 30 s on the machine during the probe and the benchmark (`docker stats` for the replica's
container): 226 samples.

- CPU: at most 9.1 CPUs (912.58 %), median 5.3. The limit is 64.
- Host memory of the container: 28.5 to 30.4 GiB. The limit is 256G.
- The machine's own used memory stayed below 54 GiB; its file cache held the 568 GiB of weights.

## Next

- An engine booking of 244 GiB, for about 8 GiB of headroom below the hardware booking. The
  eight-GPU profile starts with it.
- The context: the checkpoint takes 1,048,576 tokens and the KV cache holds 1.93M; a start with
  `--max-model-len 1048576` and the hidden-fact check up to 1M decides whether the profile may serve
  it.
- CPU limit and host memory limit nearer the measured use (9.1 CPUs, 30.4 GiB); a new benchmark file
  is needed with them, because they are in `compose.yaml`.
- `--disable-flashinfer-autotune` against the 6.4 minutes it adds to every start, with a probe for
  what it costs in speed.
- The `coding-greedy` ladder to its end, if its figures are wanted in a file.
