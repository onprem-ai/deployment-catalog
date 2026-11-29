# 2026-11-29 First start on four H200, answer checks, full benchmark, GPU memory, CPU and host memory

**Hardware:** one machine with eight NVIDIA H200 (143,771 MiB each), 128 vCPUs, 1,574 GiB of RAM,
driver 580.196.07, Ubuntu 24.04, Docker 29.10.0, a network SSD. The replica ran on GPUs 0 to 3;
GPUs 4 to 7 were idle. **Engine:** vLLM `0.34.1rc1.dev173+g5aea30579`, image
`vllm/vllm-openai:nightly-5aea30579ad672c3c35be43112b7a1f7b293a09e@sha256:d24e5fc7…`. Deployed
through the control plane's development stack from the `drafts` catalog, inference service
`239e96f3-4ff6-4d4a-b5db-c510e62365c5`; the inference node ran release 5.7.0 and reached the control
plane through an SSH tunnel.

**Precision:** weights as Thinking Machines ships them (experts NVFP4 in layers 0 to 39 and MXFP8 in
layers 40 to 47, the rest 16-bit). KV cache 16-bit (`--kv-cache-dtype bfloat16`): this build refuses
FP8 for Inkling 2 models on an H200, measured on the Mini on the same day. The DSpark drafter is in
the checkpoint (`mtp.safetensors`, 16-bit).

**Goal:** the benchmark of the recipe's four-H200 layout, with the settings found on Inkling 2 Mini
on one H200 carried over and little tuning. 13:34 to 17:52 UTC.

## Carried over from Inkling 2 Mini, not tested again

`--kv-cache-dtype bfloat16`; DSpark at the 7 draft tokens the checkpoint fixes (the engine refuses
another count and refuses `enable_adaptive_verification`); `max_cudagraph_capture_size` 2048; the
published model name while it is measured.

## First start: no start, the engine booking was too small

The profile carried the Mini's 128 GiB engine booking. After 27 minutes (13:37 to 14:05 UTC) the
engine stopped: `ValueError: To serve at least one request with the model's max seq len (131072),
(28.92 GiB KV cache is needed, which is larger than the available KV cache memory (25.42 GiB). Based
on the available memory, the estimated maximum model length is 14928.` On each GPU: `Actual usage is
94.6 GiB for consumed memory (weights + non-torch), 1.61 GiB for peak activation, and 3.21 GiB for
CUDAGraph memory`; `3.69 GiB kept for transient activations`; `23136 KV cache blocks (25.42 GiB) fit
within the requested 127.99 GiB`.

The deploy also warned on each GPU: `139.8 GiB free of 140.4 GiB, needs 140 GiB, 0.6 GiB used by
other programs`. The hardware booking is now 139 GiB and the engine booking 134 GiB.

## Second start

Ready 23.1 minutes after the redeploy (14:06:32 to 14:29:39 UTC):

- `Model loading took 93.2 GiB memory and 1121.014876 seconds` on each GPU: 24 shards at about one
  minute each from the network disk.
- `Auto-prefetch is disabled because … the checkpoint size (363.27 GiB) exceeds 90% of available RAM
  (87.09 GiB)`: the container's 96G limit. The second load was not faster than the first, because the
  file cache counts against that limit.
- `Graph capturing finished in 70 secs, took 3.21 GiB`.
- `Desired GPU memory utilization is (0.9585, 134.0 GiB).`
- `28608 KV cache blocks (31.43 GiB) fit within the requested 134.0 GiB. Torch may reserve up to
  103.34 GiB.`
- `GPU KV cache size: 142,428 tokens, Maximum concurrency for 131,072 tokens per request: 1.09x`.
- `init engine (profile, create kv cache, warmup model) took 186.33 s`.

After this start the weight files were read once on the machine, outside any container (841 s,
371 GiB in the file cache), so a later start loads from RAM with the 96G limit unchanged.

**The KV cache.** 28.92 GiB for 131,072 tokens is about 220 KB for each token on each GPU: K and V
for 48 layers with 8 heads of size 128 at 16 bits, with the layout's padding. Only 8 of the 48 layers
use full attention; the cache reserves the full length for all of them. The recipe's figures (43.5
GiB and a 297K-token cache) are about 146 KB for each token, with a later vLLM build.

## Time to ready

From the redeploy request to the replica serving, with the image and the weights on the machine.

| Start | Time to ready | Weights | Engine start | Notes |
|---|---|---|---|---|
| Second start, weights read from the network disk | 23.1 min (14:06:32 to 14:29:39 UTC) | 93.2 GiB on each GPU in 18.7 min | 186 s, of it 70 s CUDA graph capture | the file cache counts against the container's 96G limit, so a restart reads the disk again |
| First start (no start) | 27 min to the refusal (13:37 to 14:05 UTC) | 24 min, first read of the disk | | the KV cache was too small |

With the weights in the machine's file cache (read once on the host, 841 s), the eight-GPU profile
of the same checkpoint was ready in 5.0 minutes: 90 s for the weights, 197 s for the engine start.
This four-GPU profile was not started again after the cache was filled.

## Answer checks (through the API gateway)

| Check | Result |
|---|---|
| Image: left half red, right half blue | correct |
| 8 questions with known answers, 3 times each, temperature 0.7 | 24 / 24 |
| Reasoning: default, `reasoning_effort` low and high | correct; 100, 116 and 125 reasoning tokens |
| `chat_template_kwargs: {"enable_thinking": false}` | no effect (109 reasoning tokens) |
| Two tool calls in one turn; answer from both results | yes; yes |
| Hidden code at 60,010 / 120,382 prompt tokens | found; 9.0 / 8.7 s |

## The probes

`replicas_benchmark_start` with chosen levels, after a warm-up probe; `measure_while_serving_clients`
true (the service had no other caller). The load generator could not read the coding prompts at
first (`/benchmark-files/SHA256SUMS: permission denied`): an installed inference node keeps a cached
file set readable by its own account only, and the load generator runs as uid 1000. For this session
uid 1000 got read access with an ACL.

| Probe | Requests in flight | Decode tok/s | ITL p50 |
|---|---|---|---|
| `coding-greedy/1.0.0`, 8 requests per level | 1 / 8 / 32 / 128 | 372 / 1,355 / 2,656 / 5,820 | 2.6 / 5.9 / 10.2 / 24.6 ms |
| `max-decode/1.1.0` | 64 / 80 / 96 | 3,515 / 3,965 / 4,403 | 17.8 / 20.3 / 22.5 ms |

- No drop above 64 requests in flight: the CUDA graph setting holds on this model.
- Draft acceptance by position after the coding probe (the engine's counters): 0.75, 0.57, 0.44,
  0.34, 0.28, 0.23, 0.20; 2.81 accepted tokens for each draft. Over the whole session, most of it
  random-word prompts: 0.75, 0.56, 0.42, 0.32, 0.24, 0.19, 0.15; 2.64.
- No tuning round followed: the probes gave no reason for one.

## Full benchmark

`benchmarks/2026-11-29-1448Z-llmperfbench.yaml`, on the committed settings (its `compose_sha256` is this profile's `compose.yaml`), load
generator `dev-892868be` from a local registry, 14:48:16 to 17:51:28 UTC, no failed request at any of
69 levels.

| Workload | 1 request | Plateau | Best |
|---|---|---|---|
| `max-prefill/1.0.0` | 14,312 prefill tok/s, first token after 0.34 s | 8 | 24,732 prefill tok/s at 20 |
| `max-decode/1.1.0` | 337 decode tok/s, 2.9 ms per token | 256 | 6,495 decode tok/s at 256 |
| `mixed-load/1.1.0` | 271 decode tok/s | 160 | 2,607 decode tok/s at 160 |
| `coding-greedy/1.0.0` | 372 decode tok/s, 2.6 ms per token | 256 | 7,132 decode tok/s at 256 |

- `max-prefill` plateaus at 8: about 17 prompts of 8,192 tokens fill the KV cache. At 32 requests in
  flight the first token comes after 5.3 s.
- `max-decode` and `coding-greedy` peak at 256, the engine's sequence limit. Above it requests wait:
  the first token of `max-decode` comes after 21 s at 384 and 42 s at 512, of `coding-greedy` after 50
  s at 384 and 88 s at 512.
- `mixed-load`: the first token comes after 2.0 s at 160 and 5.6 s at 192.
- The engine counted 357 preemptions over the session: requests it put back for lack of KV cache.
- `coding-greedy` took 106 of the 183 minutes.

## GPU memory

Read every 30 s during the benchmark (`inference_services_read` `get`, `vram_used_bytes`): 367
samples; the four GPUs held the same amount.

| Part | Bytes | GiB | Source |
|---|---|---|---|
| `model_weights` | 100,072,737,997 | 93.20 | `Model loading took 93.2 GiB memory` (the drafter included) |
| `cuda_graphs` | 3,446,711,255 | 3.21 | `Graph capturing finished in 70 secs, took 3.21 GiB` |
| `kv_cache` | 33,747,705,528 | 31.43 | `28608 KV cache blocks (31.43 GiB) fit within the requested 134.0 GiB` |
| `runtime_overhead` | 11,498,516,644 | 10.71 | the peak minus the parts above |
| **Peak** | 148,765,671,424 | 138.55 | at 15:16:18 UTC, in `max-decode` at high concurrency |

- KV cache: 142,428 tokens (`GPU KV cache size`).
- The engine's budget from the log is 134.0 GiB, the engine booking. The peak is 4.55 GiB above it.
- Hardware booking 139 GiB: 0.45 GiB of headroom. An H200 has 139.8 GiB free.
- GPU memory when the benchmark started: 135.08 GiB. `mixed-load` and `coding-greedy` did not raise
  the peak.
- `drafters` is left out: the drafter's memory is inside `Model loading took`.

## CPU and host memory

Read every 30 s on the machine during the benchmark (`docker stats` for the replica's container):
402 samples.

- CPU: at most 6.7 CPUs (666.1 %), median 6.1. The limit is 32.
- Host memory of the container: 57.5 to 57.7 GiB. The limit is 96G.
- The machine's own used memory stayed below 37 GiB; its file cache held the weights.

## Next

- A later vLLM build, for the KV cache: the recipe's figures are a third less memory for each token.
  The KV cache is this profile's limit.
- Without an engine limit, as the recipe runs it, about 4 GiB more of each GPU would go to the KV
  cache; the peak then has no room below the GPU's memory, so it needs a measurement.
- The engine's default CUDA graph size gives 2.1 GiB more KV cache on each GPU and loses throughput
  above 64 requests in flight.
- Eight H200 with the same checkpoint (profile `inkling-2-small-nvfp4-8x`), for a longer context.
- CPU limit and host memory limit nearer the measured use (6.7 CPUs, 57.7 GiB); a new benchmark file
  is needed with them, because they are in `compose.yaml`.
