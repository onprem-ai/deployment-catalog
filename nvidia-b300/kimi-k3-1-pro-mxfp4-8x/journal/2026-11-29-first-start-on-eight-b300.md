# 2026-11-29 First start on eight B300, answer checks, benchmark, GPU memory, CPU and host memory

**Hardware:** one machine with eight NVIDIA B300 SXM6 PC (275,040 MiB each, CUDA compute capability
10.3), 192 vCPUs, 2,724 GiB of RAM, Ubuntu 24.04. All eight GPUs. **Engine:** vLLM's Kimi K3.1
build, image `vllm/vllm-openai:kimi-k31@sha256:904520f3…`. Deployed through the control plane's
development stack from the `drafts` catalog, inference service
`029dca94-901d-48fe-8988-130654e9283b`; the inference node ran release 5.7.0 and reached the control
plane through an SSH tunnel.

**Precision:** weights as Moonshot AI ships them (routed experts MXFP4 with MXFP8 activations, the
rest 16-bit); KV cache FP8 (`--kv-cache-dtype fp8`); the DSpark drafter 16-bit.

**Goal:** the first start of this profile, its answer checks and its benchmark with `max-prefill`,
`max-decode` and `mixed-load`, for the comparison with NVIDIA's NIM on the same weights and machine
(`kimi-k3-1-pro-mxfp4-8x-nim`). 20:25 to 21:23 UTC.

## Time to ready

From the deploy (or redeploy) request to the replica serving, with the image on the machine and all
1,454 GiB of weights in the machine's file cache (read once on the host in 34 minutes, 19:24 to
19:58 UTC).

| Start | Time to ready | Weights | Engine start | Notes |
|---|---|---|---|---|
| First, 16 API server processes | not reached | 195.16 GiB on each GPU in 161 s | stopped by the operator's change after 3 minutes | replaced for the settings below |
| Second, 8 API server processes, prefill chunk named | 10.05 min (20:35:00 to 20:45:03 UTC) | 195.16 GiB on each GPU in 155 s | 284 s, with two CUDA graph captures (88 s and 78 s) | the benchmark's start |

The recipe's `--load-format fastsafetensors` was removed before the first start. In NVIDIA's NIM,
whose recipe sets the same loader, one of 12 weight parts took about 165 s on this machine, about
33 minutes for all, and the inference node ends a replica that loads for more than 30 minutes.

## The second start

- `Started 8 API server processes`.
- `Chunked prefill is enabled with max_num_batched_tokens=16384` (the first start logged the same
  value with the option not set).
- `Model loading took 195.16 GiB memory and 155.025044 seconds` on each GPU.
- `Graph capturing finished in 88 secs, took 9.38 GiB`, then, after the KV cache was sized,
  `Graph capturing finished in 78 secs, took 7.37 GiB`.
- `Free memory on device (265.08/267.69 GiB) on startup. Desired GPU memory utilization is (0.9488,
  253.98 GiB). Actual usage is 200.47 GiB for consumed memory (weights + non-torch), 22.7 GiB for
  peak activation, and 7.37 GiB for CUDAGraph memory. Replace gpu_memory_utilization config with
  --kv-cache-memory=25019708377 (23.3 GiB)`.
- `GPU KV cache size: 1,794,314 tokens, Maximum concurrency for 1,048,576 tokens per request: 1.71x`.
- `init engine (profile, create kv cache, warmup model) took 283.53 s`.
- Warnings: `Using a slow tokenizer. This might cause a significant slowdown` in every API server
  process; `The number of vision attention heads is not divisible by the tensor parallel size.
  Falling back to data parallelism for the vision encoder`; `Draft model Qwen3DSparkForCausalLM does
  not support external multimodal embeddings`, so the drafter sees text only.

## Answer checks (through the API gateway)

| Check | Result |
|---|---|
| Image: left half red, right half blue | correct |
| 8 questions with known answers, 3 times each, temperature 0.7 | 24 / 24 |
| Reasoning: default, `reasoning_effort` low and high | correct; 88, 37 and 54 reasoning tokens |
| `chat_template_kwargs: {"enable_thinking": false}` | reasoning off: 0 reasoning tokens, correct answer |
| Two tool calls in one turn; answer from both results | yes; yes |
| Hidden code at 213,827 / 427,521 / 858,249 prompt tokens | found; 2.2 / 21.7 / 49.7 s |

Each length was asked once. The texts are the ones used for the other profiles of this day; Kimi's
tokenizer gives fewer tokens for them, so the longest check is 82% of the context. The 2.2 s of the
first length is a prefix cache hit: the same prompt was sent once before, in a request that was
lost when the SSH tunnel to the control plane dropped at 20:45:47 UTC. That drop also refused the
first benchmark start ("the inference node is not connected"); machine, engine and replica were not
affected, and checks and benchmark were started again at 20:46 UTC.

## Benchmark

`benchmarks/2026-11-29-2048Z-llmperfbench.yaml`, 20:48:34 to 21:22:29 UTC, load generator `dev-892868be` from a local registry. No
request failed.

| Workload | 1 request | Plateau | Best |
|---|---|---|---|
| `max-prefill/1.0.0` | 11,488 prefill tok/s, first token after 0.38 s | 24 | 22,640 prefill tok/s at 32 |
| `max-decode/1.1.0` | 221 decode tok/s, 4.4 ms per token | 48 | 2,824 decode tok/s at 48 |
| `mixed-load/1.1.0` | 178 decode tok/s | 40 | 1,408 decode tok/s at 48 |

**The decode rate stops rising at 48 requests in flight,** far below the 128 sequences the engine
allows:

| `max-decode`, requests in flight | 32 | 40 | 48 | 64 | 80 |
|---|---|---|---|---|---|
| decode tok/s | 2,345 | 2,674 | 2,824 | 2,807 | 2,812 |
| first token, p50 | | | 0.41 s | 6.4 s | 12.0 s |

The first token's wait above 48 says that requests queue before the engine. Not examined. What is
known: the engine counted 6 preemptions in the run, so the KV cache ran short at moments (23.3 GiB,
1.79M tokens); every API server process runs the checkpoint's slow tokenizer; CPU use stayed at
9.6 CPUs of 96.

**DSpark** under the benchmark's load: 832,098 drafts, acceptance by position 0.80, 0.60, 0.45,
0.32, 0.23; 2.39 of 5 draft tokens accepted on average (3.15 in the answer checks).

## GPU memory

Read every 30 s during the run (`inference_services_read` `get`, `vram_used_bytes`): 71 samples,
the highest of the eight GPUs.

| Part | Bytes | GiB | Source |
|---|---|---|---|
| `model_weights` | 209,551,454,372 | 195.16 | `Model loading took 195.16 GiB memory` (the drafter included) |
| `cuda_graphs` | 7,913,477,243 | 7.37 | `Graph capturing finished in 78 secs, took 7.37 GiB` |
| `kv_cache` | 25,019,708,377 | 23.30 | `--kv-cache-memory=25019708377 (23.3 GiB)` in the engine's own account |
| `runtime_overhead` | 30,723,933,960 | 28.61 | the peak minus the parts above; the engine names 22.7 GiB of it as peak activation |
| **Peak** | 273,208,573,952 | 254.45 | at 21:13:55 UTC; 254.43 GiB right after the start |

- KV cache: 1,794,314 tokens (`GPU KV cache size`).
- The engine's budget from the log is 253.98 GiB, the engine booking. The peak is 0.45 GiB above it.
- Hardware booking 264 GiB: 9.55 GiB of headroom.
- `drafters` is left out: the drafter's memory is inside `Model loading took`.

## CPU and host memory

Read every 30 s on the machine during the run (`docker stats` for the replica's container): 76
samples.

| | Value |
|---|---|
| CPU, at most | 9.6 CPUs (median 9.4) |
| Host memory of the container | 74.6 to 75.1 GiB |
| Host memory in use on the machine, at most | 95.9 GiB |

The limits are 96 CPUs and 512G.

## GPU power

The power limit is 1,100 W for each GPU, the default and the maximum; no throttle reason was active.
Read on the machine: 635 to 656 W for each GPU at a low level of `max-decode`, about 1,025 W (8.2 kW
for the eight) in `mixed-load` at 21:16 UTC, 37 to 51 °C.

Mean over the whole run, from the control plane's metrics store (`onprem_ai_gpu_power_usage_watts`,
summed over the eight GPUs, a point every 10 s):

| Run | Mean GPU power, 8 GPUs | Highest 10 s point | Points |
|---|---|---|---|
| vLLM card, 20:48:34 to 21:22:29 UTC | 6,686 W | 8,447 W | 204 |

Power for each level is not known for this run: its levels' times were not recorded. The NIM
profile's journal (`kimi-k3-1-pro-mxfp4-8x-nim`) has it for each level. The benchmark files hold no
energy (`docs/proposals/benchmark-energy.md` is approved and not built).

## Probe: 3 draft tokens instead of 5

22:48 to 23:14 UTC, the same machine and image, `num_speculative_tokens` 3 in a temporary commit (the
profile is back on 5). `max-decode` only, as probes (`concurrency_levels`, no benchmark file).

- Time to ready 9.4 minutes. `GPU KV cache size: 2,102,892 tokens` (1,794,314 with 5): the drafter's
  state for each request is smaller.
- No preemption (6 with 5 tokens). DSpark acceptance by position 0.82, 0.64, 0.50; 1.96 of 3 draft
  tokens accepted on average.

| `max-decode`, requests in flight | 1 | 8 | 32 | 48 | 64 | 80 | 96 | 128 |
|---|---|---|---|---|---|---|---|---|
| 3 tokens, decode tok/s | 213 | 1,028 | 2,175 | 2,876 | 3,448 | 3,673 | 3,629 | 3,637 |
| 5 tokens, decode tok/s (the benchmark) | 221 | 1,056 | 2,345 | 2,824 | 2,807 | 2,812 | | |
| 3 tokens, first token p50 | 0.07 s | 0.11 s | 0.15 s | 0.17 s | 0.19 s | 0.50 s | 4.2 s | 15.8 s |
| 5 tokens, first token p50 | 0.08 s | | | 0.41 s | 6.4 s | 12.0 s | | |

The best rises from 2,824 to 3,673 decode tok/s, and requests start to wait at 96 instead of 64; one
request loses 4%. The wait above 48 with 5 tokens was the drafter's state per request filling the
KV cache pool.

## Next

- 3 draft tokens in the profile, with a new benchmark file (see the probe above).
- A larger engine booking for more KV cache: the peak leaves 9.5 GiB below the hardware booking.
- A hidden-fact check at the full 1,048,576 tokens, and each length several times.
- CPU limit and host memory limit nearer the measured use (9.6 CPUs, 75 GiB); a new benchmark file
  is needed with them, because they are in `compose.yaml`.
- The comparison with the NIM profile's benchmark.
