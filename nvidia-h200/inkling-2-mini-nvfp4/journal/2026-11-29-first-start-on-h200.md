# 2026-11-29 First start on an H200, answer checks, tuning, full benchmark, GPU memory

**Hardware:** one NVIDIA H200 (143,771 MiB), 16 vCPUs, 200 GB of RAM, driver 580.196.07, Ubuntu 24.04, Docker 29.10.0. Nothing
else ran on it. **Engine:** vLLM `0.34.1rc1.dev173+g5aea30579`, image
`vllm/vllm-openai:nightly-5aea30579ad672c3c35be43112b7a1f7b293a09e@sha256:d24e5fc7…`.
Deployed through the control plane's development stack from the `drafts` catalog, inference
service `8d318f30-018b-4978-8451-c710963e726f`; the inference node ran release 5.7.0 and
reached the control plane through an SSH tunnel.

**Precision:** weights mixed NVFP4 and MXFP8, as Thinking Machines ships them. KV cache 16-bit
(`--kv-cache-dtype bfloat16`): FP8 is refused on this GPU, see "First start". The DSpark draft
head is part of the checkpoint (`mtp.safetensors`, BF16).

**Goal:** a balance of one-user speed and throughput. About four hours, 09:07 to 12:13 UTC.

## First start

1. **`--kv-cache-dtype fp8` does not start.** The profile carried it from the measurement on
   an RTX PRO 6000 Blackwell. The engine stopped while it built the model: `ValueError:
   Inkling2 KV cache dtype must be one of ('auto', 'bfloat16')`. The image's
   `vllm/models/inkling2/nvidia/attention.py` adds `float16`, `fp8` and `fp8_e4m3` only when
   the GPU is of compute capability family 12.x; vLLM `main` had the same lines on this day.
   The profile now names `bfloat16`.
2. With that, the engine was ready 3.2 minutes after the deploy (weights and image on the
   machine): weights 22.12 GiB in 14 s, CUDA graph capture 35 s (1.13 GiB), KV cache 91.67 GiB
   and 1,825,893 tokens. The CUDA 13.2 build ran on driver 580.196.07, which reports CUDA 13.0.

Warnings in the start-up log:

- `Draft model Inkling2DSparkModel does not support external multimodal embeddings … using
  text-only draft inputs instead`.
- `Add 7 padding layers, may waste at most 350.00% KV cache memory` (and 12.5 % twice).
- `gpu_memory_utilization=0.9155 caps this instance at 127.99 GiB, keeping 5.41 GiB of free
  device memory out of the KV cache`: the engine booking.

The engine's own default for `max_num_batched_tokens` is 8192, the recipe's tuning value.

## Time to ready

From the deploy (or redeploy) request to the replica serving, with the image and the weights on the
machine.

| Start | Time to ready | Weights | CUDA graphs | Notes |
|---|---|---|---|---|
| First working start (recipe's settings, 16-bit KV cache) | 3.2 min (09:15:41 to 09:18:51 UTC) | 22.12 GiB in 14 s | 35 s, 1.13 GiB | |
| Final settings (CUDA graphs up to 2,048 tokens) | 4.0 min (11:05:37 to 11:09:38 UTC) | 22.12 GiB in 15 s | 72 s, 3.47 GiB | the larger graph set adds the time |

The first deploy on the new machine also downloaded the image and the weights (27.6 GiB together):
6.9 minutes from the deploy to the start of loading (09:07:03 to 09:13:55 UTC).

## Answer checks (through the API gateway, `https://<control plane>/v1`)

On the first working settings, and the first five rows again on the final settings.

| Check | Result |
|---|---|
| Image: left half red, right half blue | correct |
| 8 questions with known answers, 3 times each, temperature 0.7 | 24 / 24 |
| Reasoning: default, `reasoning_effort` low and high | correct; 63, 86 and 270 reasoning tokens |
| `chat_template_kwargs: {"enable_thinking": false}` | no effect (150 reasoning tokens) |
| Two tool calls in one turn; answer from both results | yes; yes |
| Hidden code at 62,882 / 185,334 / 445,619 prompt tokens | found; 5 / 18 / 83 s |
| Hidden code at 1,031,674 prompt tokens | found; 376 s |

The first request of 1,032,119 prompt tokens, with `max_tokens` 2000, came back with an empty
answer after 392 s; its finish reason was not recorded. With `max_tokens` 8000 the same size
answered correctly with 434 completion tokens.

## The probe

`replicas_benchmark_start` with `concurrency_levels: [1, 8, 32, 128]` and
`requests_per_level: 8`, `coding-greedy/1.0.0`, after a warm-up probe on every new replica;
`measure_while_serving_clients` true (the service had no other caller).

The load generator could not read the coding prompts on this node at first:
`/benchmark-files/SHA256SUMS: permission denied`. An installed inference node keeps a cached
file set readable by its own account only (mode 0600, uid 995), and the load generator image
runs as uid 1000. For this session uid 1000 got read access to the prompt set with an ACL.

Noise, two runs on the same replica: 381.2 and 381.9 decode tok/s at 1 request (0.2 %),
1,724 and 1,748 at 8 (1.4 %), 4,256 and 4,344 at 32 (2 %), 6,912 and 6,553 at 128 (5.5 %).

| Round | Change | Result | Kept |
|---|---|---|---|
| 0 | baseline: the recipe's command with a 16-bit KV cache | `coding-greedy` 381 / 1,724 / 4,256 / 6,912 decode tok/s at 1 / 8 / 32 / 128; 2.6 / 4.2 / 7.1 / 18.8 ms between tokens | |
| 1 | DSpark `num_speculative_tokens` 5 | no start: `Inkling2 DSpark requires num_speculative_tokens = 7 (the checkpoint's block size - 1)` | no |
| 2 | DSpark `enable_adaptive_verification` true | no start: `AssertionError` in `Inkling2DSparkSpeculator.__init__` (`assert self._draft_topk is None and not self.enable_adaptive_verification`) | no |
| 3 | `--compilation-config '{"max_cudagraph_capture_size":2048}'` | `max-decode` at 64 / 80 / 96 / 128 / 192: 4,129 / 4,736 / 5,118 / 5,471 / 5,892 decode tok/s, against 4,082 / 2,514 / 2,968 / 3,723 / 5,163 | yes |

- Draft acceptance by position on the baseline (the engine's counters, mostly coding prompts):
  0.75, 0.57, 0.44, 0.34, 0.28, 0.22, 0.18; 2.8 accepted tokens for each draft. No preemption.
- Round 2: the engine gives no reason. The Inkling draft model has no confidence head, which
  the generic DSpark path uses for adaptive verification, and the Inkling speculator has its
  own sampling loop.
- Round 3 came from the first full benchmark (below). With 7 draft tokens a decode step is 8
  tokens for each request. `vllm/config/vllm.py` captures CUDA graphs for such batches only up
  to the platform's `legacy_max_tokens`, 512 on GPUs outside compute capability family 10.x:
  64 requests. During the drop the container used 115 % of a CPU and the GPU 55 to 65 %, so
  the 6-CPU limit was not the cause. Cost of 2048: CUDA graphs 3.47 GiB (1.13 GiB before), KV
  cache 89.4 GiB and 1,780,727 tokens (91.67 GiB and 1,825,893), graph capture 72 s (35 s),
  ready after 4.0 minutes (3.2). Not bracketed: 2048 tokens is the engine's default 256
  sequences times 8.
- `coding-greedy` on the final settings, 1 / 8 / 32 / 128: 381 / 1,732 / 4,382 / 7,657 decode
  tok/s.

## Full benchmark

A first full run on the settings of round 0 (`benchmarks` holds no file of it: its compose
file is not this profile's) took 32 minutes with no failed request and showed the drop:
`max-decode` 4,268 decode tok/s at 64, 2,948 at 80, 3,387 at 96, and its ladder stopped there;
`mixed-load` 2,268 at 64 and 2,037 at 80.

`benchmarks/2026-11-29-1117Z-llmperfbench.yaml`, on the committed settings (its
`compose_sha256` is this profile's `compose.yaml`), load generator `dev-892868be` from a
local registry, 55 minutes, no failed request at any of 45 levels.

| Workload | 1 request | Plateau | Best |
|---|---|---|---|
| `max-prefill/1.0.0` | 15,093 prefill tok/s | 16 | 28,243 prefill tok/s at 32 |
| `max-decode/1.1.0` | 299 decode tok/s, 3.3 ms per token | 112 | 5,434 decode tok/s at 128 |
| `mixed-load/1.1.0` | 250 decode tok/s | 192 | 2,966 decode tok/s at 256 |

- `max-prefill` at 20 requests measured 22,348 prefill tok/s between 27,526 at 16 and 27,754
  at 24: one low level, not repeated.
- `max-decode` ended at 128 on the plateau rule; the probe of round 3 measured 5,892 decode
  tok/s at 192.

## GPU memory

Read every 30 s during the full benchmark (`inference_services_read` `get`,
`vram_used_bytes`): 111 samples.

| Part | Bytes | GiB | Source |
|---|---|---|---|
| `model_weights` | 23,751,169,147 | 22.12 | `Model loading took 22.12 GiB memory` (the draft head's file included) |
| `cuda_graphs` | 3,725,884,129 | 3.47 | `Graph capturing finished in 72 secs, took 3.47 GiB` |
| `kv_cache` | 95,992,519,066 | 89.40 | `40688 KV cache blocks (89.4 GiB) fit within the requested 127.99 GiB` |
| `runtime_overhead` | 23,886,812,938 | 22.25 | the peak minus the parts above |
| **Peak** | 147,356,385,280 | 137.24 | at 11:55:25 UTC, in `mixed-load` at 192 to 384 requests in flight |

- KV cache: 1,780,727 tokens (`GPU KV cache size`).
- The engine's budget from the log is 127.99 GiB, the 128 GiB engine booking. The peak is
  9.24 GiB above it. The engine's own line says `Torch may reserve up to 47.63 GiB`.
- The hardware booking was 136 GiB, 1.24 GiB below this peak. It is now 139 GiB: 1.76 GiB of
  headroom. An H200 has 139.8 GiB free (0.6 GiB are held by other programs), so a booking of
  140 GiB gets the deploy warning "Not enough VRAM" on every H200.
- The peak grew with the concurrency: 121.0 GiB when ready, 123.3 GiB after the long prompts,
  129.9 GiB at 192 requests in `max-decode`, 137.24 GiB in `mixed-load` at 192 and above.
- `drafters` is left out: the draft head's memory is inside `Model loading took`.
- Host: the container held 10.85 GiB of its 20G limit and used at most 1.5 of its 6 CPUs.

## Next

- A smaller engine booking, about 120 GiB, to get headroom below the hardware booking: the KV
  cache would still hold more than one request of the full context. It needs a new
  measurement.
- `--max-num-seqs` above the engine's 256, with CUDA graphs to match, for more than 256
  requests in flight.
- Move to the vLLM 0.35.0 release image when it exists, and try `--kv-cache-dtype fp8` again
  when vLLM accepts it for this model on Hopper.
