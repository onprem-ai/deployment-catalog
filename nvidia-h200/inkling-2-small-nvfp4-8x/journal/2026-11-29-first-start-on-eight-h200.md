# 2026-11-29 First start on eight H200 with the 1M context, answer checks, benchmark, GPU memory, CPU and host memory

**Hardware:** one machine with eight NVIDIA H200 (143,771 MiB each), 128 vCPUs, 1,574 GiB of RAM,
driver 580.196.07, Ubuntu 24.04, Docker 29.10.0. All eight GPUs. **Engine:** vLLM
`0.34.1rc1.dev173+g5aea30579`, image
`vllm/vllm-openai:nightly-5aea30579ad672c3c35be43112b7a1f7b293a09e@sha256:d24e5fc7…`. Deployed
through the control plane's development stack from the `drafts` catalog, inference service
`27d3e545-de7d-4c64-882f-2c242e3b8da8`; the inference node ran release 5.7.0 and reached the control
plane through an SSH tunnel. The same machine and day as the four-GPU profile's measurement
(`inkling-2-small-nvfp4-4x`, journal `2026-11-29-first-start-on-four-h200.md`).

**Precision:** weights as Thinking Machines ships them (experts NVFP4 and MXFP8, the rest 16-bit);
KV cache 16-bit (`--kv-cache-dtype bfloat16`); the DSpark drafter is in the checkpoint, 16-bit.

**Goal:** whether eight H200 serve the model's full 1,048,576-token context, which four do not, and
the benchmark of that layout. vLLM's recipe has no command for it. 17:52 to 19:33 UTC.

## Time to ready

From the deploy (or redeploy) request to the replica serving, with the image on the machine and the
weights in the machine's file cache (read once on the host during the four-GPU measurement).

| Start | Time to ready | Weights | Engine start | Notes |
|---|---|---|---|---|
| First start, 1 API server process | 5.05 min (17:52:01 to 17:57:04 UTC) | 47.97 GiB on each GPU in 20 s; the loading phase 90 s | 197 s, of it 73 s CUDA graph capture | |
| Second start, 8 API server processes | 4.9 min (18:53:17 to 18:58:09 UTC) | 47.97 GiB on each GPU in 20 s | 197 s | |

The four-GPU profile needed 23.1 minutes with the weights read from the network disk.

## First start

Started on the first try, with no deploy warning.

- `Model loading took 47.97 GiB memory and 19.914888 seconds` on each GPU.
- `Graph capturing finished in 73 secs, took 2.83 GiB`.
- `Free memory on device (137.53/139.8 GiB) on startup. Desired GPU memory utilization is (0.9585,
  134.0 GiB). Actual usage is 49.39 GiB for consumed memory (weights + non-torch), 1.51 GiB for peak
  activation, and 2.83 GiB for CUDAGraph memory.`
- `67504 KV cache blocks (74.16 GiB) fit within the requested 134.0 GiB. Torch may reserve up to
  60.29 GiB.`
- `GPU KV cache size: 2,436,846 tokens, Maximum concurrency for 1,048,576 tokens per request: 2.32x`.
- `init engine (profile, create kv cache, warmup model) took 197.09 s`.

**The KV cache against four GPUs.** 74.16 GiB for 2,436,846 tokens is about 33 KB for each token on
each GPU. On four H200 the engine needed 28.92 GiB for 131,072 tokens, about 220 KB. Eight GPUs hold
17 times the tokens: 2.4 times the memory for the cache, and a seventh of the memory for each token.

## Answer checks (through the API gateway)

| Check | Result |
|---|---|
| Image: left half red, right half blue | correct |
| 8 questions with known answers, 3 times each, temperature 0.7 | 24 / 24 |
| Reasoning: default, `reasoning_effort` low and high | correct; 131, 112 and 125 reasoning tokens |
| `chat_template_kwargs: {"enable_thinking": false}` | no effect (140 reasoning tokens) |
| Two tool calls in one turn; answer from both results | yes; yes |
| Hidden code at 250,305 / 500,820 / 1,032,236 prompt tokens | found; 17.8 / 36.1 / 118.6 s |

Each length was asked once, and each answer ended with `finish_reason: stop`. The recipe reports a
255K-token request that looped in one of two runs on four H200; one correct answer at each length
does not rule that out.

## Benchmark: a first attempt, then two runs for one file

The operator asked for `max-prefill`, `max-decode` and `mixed-load` only.

**First attempt, 18:01:01 UTC, not used.** `max-prefill` finished (17,492 prefill tok/s for one
request, 35,268 at 32). `max-decode` stopped at 80 requests in flight with one failed request: `Post
"http://inference:8080/v1/chat/completions": read tcp 172.18.0.3:37640->172.18.0.2:8080: read:
connection reset by peer`. Up to 64 it had measured 4,993 decode tok/s. The engine did not restart
and logged no error; the same level passed in the next run. It was stopped and started again.

**The two runs of the file.** After `max-decode` the operator asked for more API server processes
without a new start of the whole benchmark: "we will then only run the missing workload and then we
will patch the files together. i know its not exactly correct but we will just use the later hash".

| Run | Time (UTC) | API server processes | Workloads | `compose_sha256` |
|---|---|---|---|---|
| 1 | 18:18:11 to 18:52:47, stopped on request | 1 | `max-prefill`, `max-decode` complete | `84c81f37…` |
| 2 | 18:58:51 to 19:32:50 | 8 | `mixed-load` complete | `7dedc610…`, this profile's `compose.yaml` |

`benchmarks/2026-11-29-1858Z-llmperfbench.yaml` is run 2's file with the `max-prefill` and `max-decode` results of run 1 inserted
unchanged before its `mixed-load` result. Its `measured_on` and `compose_sha256` are run 2's. So the
file's hash names a compose file with `--api-server-count 8`, and two of its three workloads were
measured with one API server process; nothing else differs between the two compose files. No
request failed in either run. Load generator `dev-892868be` from a local registry.

| Workload | 1 request | Plateau | Best |
|---|---|---|---|
| `max-prefill/1.0.0` (1 API server) | 18,014 prefill tok/s, first token after 0.26 s | 8 | 34,875 prefill tok/s at 32 |
| `max-decode/1.1.0` (1 API server) | 440 decode tok/s, 2.1 ms per token | 256 | 8,613 decode tok/s at 256 |
| `mixed-load/1.1.0` (8 API servers) | 317 decode tok/s | 256 | 3,830 decode tok/s at 256 |

- `max-decode` and `mixed-load` peak at 256, the engine's sequence limit. Above it requests wait:
  the first token of `max-decode` comes after 31.6 s at 512, of `mixed-load` after 13.0 s at 384 and
  24.5 s at 512.
- `mixed-load` at 160 requests in flight: 3,594 decode tok/s and the first token after 0.70 s. On
  four H200: 2,607 and 1.95 s.
- No preemption in run 2: the KV cache did not run short.
- What 8 API server processes change against 1 was not measured on one workload: run 1 has no
  `mixed-load` level, and run 2 no other workload.

## GPU memory

Read every 30 s during both runs (`inference_services_read` `get`, `vram_used_bytes`): 70 samples
each; the eight GPUs held the same amount.

| Part | Bytes | GiB | Source |
|---|---|---|---|
| `model_weights` | 51,507,395,297 | 47.97 | `Model loading took 47.97 GiB memory` (the drafter included) |
| `cuda_graphs` | 3,038,689,362 | 2.83 | `Graph capturing finished in 73 secs, took 2.83 GiB` |
| `kv_cache` | 79,628,693,668 | 74.16 | `67504 KV cache blocks (74.16 GiB) fit within the requested 134.0 GiB` |
| `runtime_overhead` | 14,943,214,633 | 13.92 | the peak minus the parts above |
| **Peak** | 149,117,992,960 | 138.88 | at 19:09:42 UTC, in `mixed-load` of run 2; 137.60 GiB in run 1 |

- KV cache: 2,436,846 tokens (`GPU KV cache size`).
- The engine's budget from the log is 134.0 GiB, the engine booking. The peak is 4.88 GiB above it.
- Hardware booking 139 GiB: 0.12 GiB of headroom. An H200 has 139.8 GiB free.
- `drafters` is left out: the drafter's memory is inside `Model loading took`.

## CPU and host memory

Read every 30 s on the machine during both runs (`docker stats` for the replica's container): 77
samples each.

| Run | API server processes | CPU, at most | CPU, median | Host memory of the container |
|---|---|---|---|---|
| 1 | 1 | 11.1 CPUs | 10.2 | 53.3 GiB |
| 2 | 8 | 10.9 CPUs | 10.2 | 64.2 to 65.2 GiB |

The limits are 32 CPUs and 96G. Seven more API server processes cost about 12 GiB of host memory.

## Next

- An engine booking of about 128 GiB: the peak then has about 6 GiB of headroom, and the KV cache
  still holds two requests of the full context.
- The repeat of the long hidden-fact checks several times, for the loop the recipe reports.
- A later vLLM build, and `--kv-cache-dtype fp8` when vLLM accepts it for this model on Hopper.
- 1 against 8 API server processes on one workload.
- CPU limit and host memory limit nearer the measured use (11.1 CPUs, 65 GiB); a new benchmark file
  is needed with them, because they are in `compose.yaml`.
- One run of the three workloads on one compose file, to replace the file built from two runs.
