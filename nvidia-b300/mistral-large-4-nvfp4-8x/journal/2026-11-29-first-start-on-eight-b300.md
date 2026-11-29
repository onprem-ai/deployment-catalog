# 2026-11-29 First start on eight B300 with the 1M context, answer checks, benchmark, GPU memory, CPU and host memory

**Hardware:** one machine with eight NVIDIA B300 SXM6 PC (275,040 MiB each, CUDA compute capability
10.3), 192 vCPUs, 2,724 GiB of RAM, driver 580.196.07, Ubuntu 24.04, Docker 29.10.0. All eight GPUs.
**Engine:** vLLM `0.34.0`, image `vllm/vllm-openai:v0.34.0@sha256:20fdb089…`. Deployed through the
control plane's development stack from the `drafts` catalog, inference service
`50d0dc41-7c96-4a16-a91d-9f6f42bf9d0c`; the inference node ran release 5.7.0 and reached the control
plane through an SSH tunnel. The same machine and day as the four-GPU profile's measurement
(`mistral-large-4-nvfp4-4x`, journal `2026-11-29-first-start-on-four-b300.md`).

**Precision:** weights as Mistral ships the NVFP4 checkpoint (experts NVFP4, attention and shared
experts FP8); KV cache FP8 (`--kv-cache-dtype fp8_ds_mla`); the DSpark drafter is in the checkpoint.

**Goal:** the recipe's eight-GPU layout with the checkpoint's full context, and what the four-GPU
measurement taught applied from the first start: four API server processes and an engine booking of
244 GiB. 17:44 to 19:23 UTC.

## Time to ready

From the deploy (or redeploy) request to the replica serving, with the image on the machine and the
weights in the machine's file cache.

| Start | Time to ready | Weights | Engine start | Notes |
|---|---|---|---|---|
| First start, 4 API server processes | 16.8 min (17:44:57 to 18:01:45 UTC) | 77.63 GiB on each GPU in 70 s | 813 s, of it 46 s CUDA graph capture | the FlashInfer autotune runs at every start |
| Second start, 16 API server processes | 17.8 min (18:40:55 to 18:58:41 UTC) | 77.63 GiB on each GPU in 72 s | 828 s | |

## First start

- `Model loading took 77.63 GiB memory and 70.263125 seconds` on each GPU.
- `Graph capturing finished in 46 secs, took 7.51 GiB`.
- `Free memory on device (265.08/267.69 GiB) on startup. Desired GPU memory utilization is (0.9115,
  244.0 GiB). Actual usage is 79.48 GiB for consumed memory (weights + non-torch), 2.74 GiB for peak
  activation, and 7.51 GiB for CUDAGraph memory.`
- `50450 KV cache blocks (152.13 GiB) fit within the requested 244.0 GiB.`
- `GPU KV cache size: 3,228,800 tokens, Maximum concurrency for 1,048,576 tokens per request: 3.08x`.
- `init engine (profile, create kv cache, warmup model) took 813.19 s`.
- `Started 4 API server processes`.

## Answer checks (through the API gateway)

| Check | Result |
|---|---|
| Image: left half red, right half blue | correct |
| 8 questions with known answers, 3 times each, temperature 0.7 | 24 / 24 |
| Reasoning: default, `reasoning_effort` low and high | correct; 325, 109 and 493 reasoning tokens |
| `chat_template_kwargs` | refused: HTTP 400, "chat_template is not supported for Mistral tokenizers" |
| Two tool calls in one turn; answer from both results | yes; yes |
| Hidden code at 256,390 / 512,903 / 1,029,971 prompt tokens | found; 24.5 / 57.3 / 156.9 s |

Each length was asked once. The recipe validated up to 256k tokens.

## Benchmark: two runs, one file

The operator asked for the benchmark with `max-prefill`, `max-decode` and `mixed-load` only, and
then for more API server processes without a new start of the whole benchmark: "we will then only
run the missing workload and then we will patch the files together. i know its not exactly correct
but we will just use the later hash".

| Run | Time (UTC) | API server processes | Workloads | `compose_sha256` |
|---|---|---|---|---|
| 1 | 18:07:27 to 18:40:45, stopped on request | 4 | `max-prefill`, `max-decode` complete; `mixed-load` up to 24 requests in flight | `2374985b…` |
| 2 | 18:59:26 to 19:23:02 | 16 | `mixed-load` complete | `9b5cdcdc…`, this profile's `compose.yaml` |

`benchmarks/2026-11-29-1859Z-llmperfbench.yaml` is run 2's file with the `max-prefill` and `max-decode` results of run 1 inserted
unchanged before its `mixed-load` result. Its `measured_on` and `compose_sha256` are run 2's. So the
file's hash names a compose file with `--api-server-count 16`, and two of its three workloads were
measured with `--api-server-count 4`; nothing else differs between the two compose files. No
request failed in either run. Load generator `dev-892868be` from a local registry.

| Workload | 1 request | Plateau | Best |
|---|---|---|---|
| `max-prefill/1.0.0` (4 API servers) | 7,713 prefill tok/s, first token after 0.78 s | 16 | 17,507 prefill tok/s at 32 |
| `max-decode/1.1.0` (4 API servers) | 250 decode tok/s, 3.5 ms per token | 128 | 6,101 decode tok/s at 160 |
| `mixed-load/1.1.0` (16 API servers) | 156 decode tok/s | 112 | 2,186 decode tok/s at 112 |

`max-decode` ended at 192 (6,068 decode tok/s, first token after 10.6 s) on the plateau rule; the
engine runs at most 128 sequences.

**4 against 16 API server processes,** `mixed-load` decode tok/s at the levels both runs measured:

| Requests in flight | 1 | 2 | 4 | 8 | 12 | 16 | 20 | 24 |
|---|---|---|---|---|---|---|---|---|
| 4 | 164 | 313 | 663 | 854 | 1,032 | 1,167 | 1,437 | 1,391 |
| 16 | 156 | 318 | 617 | 864 | 1,019 | 1,142 | 1,318 | 1,572 |

No difference beyond the scatter between levels. At these loads the API servers are not the limit.
What 16 gives over 4 at 112 requests in flight and above was not measured.

## GPU memory

Read every 30 s during both runs (`inference_services_read` `get`, `vram_used_bytes`): 69 and 49
samples, the highest of the eight GPUs.

| Part | Bytes | GiB | Source |
|---|---|---|---|
| `model_weights` | 83,354,577,797 | 77.63 | `Model loading took 77.63 GiB memory` (the drafter included) |
| `cuda_graphs` | 8,063,801,098 | 7.51 | `Graph capturing finished in 46 secs, took 7.51 GiB` |
| `kv_cache` | 163,348,343,685 | 152.13 | `50450 KV cache blocks (152.13 GiB) fit within the requested 244.0 GiB` |
| `runtime_overhead` | 10,267,152,876 | 9.56 | the peak minus the parts above |
| **Peak** | 265,033,875,456 | 246.83 | at 19:02:15 UTC, in `mixed-load` of run 2; 246.47 GiB in run 1 |

- KV cache: 3,228,800 tokens (`GPU KV cache size`).
- The engine's budget from the log is 244.0 GiB, the engine booking. The peak is 2.83 GiB above it.
  On four B300 the peak was 11.5 GiB above a 254 GiB booking.
- Hardware booking 264 GiB: 17.2 GiB of headroom.
- `drafters` is left out: the drafter's memory is inside `Model loading took`.

## CPU and host memory

Read every 30 s on the machine during both runs (`docker stats` for the replica's container).

| Run | API server processes | CPU, at most | CPU, median | Host memory of the container |
|---|---|---|---|---|
| 1 | 4 | 13.2 CPUs | 10.0 | 56.4 to 57.6 GiB |
| 2 | 16 | 13.3 CPUs | 10.4 | 66.4 to 70.0 GiB |

The limits are 64 CPUs and 256G. Twelve more API server processes cost about 12 GiB of host memory.

## Next

- A larger engine booking: the peak leaves 17 GiB below the hardware booking, and the overshoot was
  2.8 GiB.
- The repeat of the 1M hidden-fact check several times, and with more than one long request at once.
- `--disable-flashinfer-autotune` against the start time, with a probe for what it costs in speed.
- CPU limit and host memory limit nearer the measured use (13.3 CPUs, 70 GiB); a new benchmark file
  is needed with them, because they are in `compose.yaml`.
- One run of the three workloads on one compose file, to replace the file built from two runs.
