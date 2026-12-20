# 2026-12-20 Bring-up and tuning on one RTX PRO 6000 (balanced goal, 5 h budget)

**Hardware:** one NVIDIA RTX PRO 6000 Blackwell Server Edition (SM120, 95.59 GiB) of a
two-GPU node: AMD Ryzen 9 9900X (24 threads), 62 GiB host memory, Rocky Linux 10.2, driver
595.112.07 (CUDA 13.2), Podman.

**Goal:** balanced: a quick single user and comfortable per-user speed and time to first
token with many users. **Budget:** 5 hours of tuning, started 2026-12-19 23:22 UTC.

## Engine and image

- No image of our own could be pushed: the node's Docker Hub token for `onpremai` has
  expired ("personal access token is expired"), so `runtime/Dockerfile` is not built.
- Instead the profile runs the upstream vLLM nightly of the fork's base commit `5443de9e`
  (pinned by digest) and installs, at each start, Mistral's fork with pull request #7 at
  `961a335` from GitHub's tarball (SHA-256 checked) by the fork's precompiled path: 60 s,
  no compiling. Installed: vLLM `0.1.dev0+g961a335`, torch 2.14.0+cu132, mistral-common
  2.0.0rc1, humming-kernels 0.1.20, FlashInfer 0.7.6.post1, runai-model-streamer 0.18.1.
- The base image has no git, hence the tarball and `SETUPTOOLS_SCM_PRETEND_VERSION`.

## Baseline (revision 0b0f016)

MTP 3, `--max-model-len 1048576`, `--max-num-seqs 64`, FP8 KV cache (`fp8_ds_mla`), engine
booking 88 GiB (`--gpu-memory-utilization 0.9265` as the deploy wrote it), default
`--max-num-batched-tokens` 8192.

Start-up log:
- Backends: attention `MISTRAL_SPARSE_MQA [kv_cache=fp8_ds_mla]` (8 layers, Triton path);
  MoE `HummingIndexedExperts [w=float4e2m1, a=none]` (28 layers, MXFP4 weights, 16-bit
  activations); 317 linear modules `unquantized [w=bfloat16]` (the Gated DeltaProduct
  projections, routers, shared experts: BF16 in the checkpoint, fork issue #20).
- Weights 59.84 GiB (main model and MTP layer), loaded in 22.6 s; CUDA graphs 3.2 GiB;
  peak activation 1.44 GiB; KV cache 26.32 GiB = 3,721,416 tokens, 3.55 requests of the
  full 1,048,576 tokens. KV cache scale 1.0 (the checkpoint has none).
- From the end of the weights download to ready: 3 min 20 s (60 s of it the fork install,
  86 s engine init with graph capture).

Answer checks through the API gateway, 37 of 37: three questions with known answers three
times at each `reasoning_effort` (low, high, max); a tool call, an answer built from the
tool's result, parallel tool calls; JSON-schema output; image input (two colours); a
hidden number found at 14,764, 117,804, 471,084 and 920,044 prompt tokens (the last in
135 s, about 6,800 prefill tok/s).

## The probe

`coding-greedy/1.0.0` (real coding prompts answered to their natural end, the workload for
speculative decoding), levels 1, 16 and 64, 8 requests per level, `reasoning_effort` as the
load generator sends it. Calibration on the baseline: 32 requests per level gave inter-token
latency 8.44 / 14.35 / 24.23 ms, 8 requests 8.50 / 13.87 / 23.84 ms: about 3 % between runs.
Answers average 1,500 to 3,500 tokens, so one probe takes 10 to 12 minutes.

| Round | Change | 1: tok/s per user (ITL) | 16: per user, total | 64: per user, total | TTFT p50 at 64 |
|---|---|---|---|---|---|
| 0 | baseline (32 requests per level) | 118.5 (8.44 ms) | 69.7, 1,107 | 41.3, 2,647 | 0.42 s |
| 0 | baseline (8 requests per level) | 117.6 (8.50 ms) | 72.1, 1,136 | 41.9, 2,620 | 0.41 s |
| 1 | SM120 kernels: fork PRs #23, #25, #26 overlaid; MXFP8 linears on b12x (PR #19's flag) | 165.6 (6.04 ms) | 76.6, 1,126 | 42.2, 2,669 | 0.62 s |

Round 1 (revision 8683180): kept. The start-up log confirms the overlays, 94 MXFP8 linear
layers on `B12xMxfp8LinearKernel` (they ran on FlashInfer's CUTLASS MXFP8 GEMM before), and
the CuTeDSL skinny GEMM warm-up. One user +41 %; 16 users +6 %; 64 users unchanged. Answer
checks 11 of 11 (quick set, needles at 15k and 118k tokens). KV cache 3,684,408 tokens.
| 2 | MTP drafter's lm_head in NVFP4 (fork PR #18 overlaid, `draft_lm_head_quantization: nvfp4`) | 192.3 (5.20 ms) | 82.4, 1,225 | 42.6, 2,775 | 0.39 s |

Round 2 (revision 7f9f584): kept. The log: "Quantized a nvfp4 copy of the lm_head (262144 x
3072)", on `MarlinNvFp4LinearKernel`; the target head is unchanged and still verifies every
draft token in FP32, so only the acceptance can change. One user +16 %, 16 users +8 %, 64
unchanged. Answer checks 11 of 11. KV cache 3,611,761 tokens (the copy takes about 0.4 GiB).
| 3 | MTP 4 draft tokens (was 3) | 179.5 (5.57 ms) | 77.7, 1,148 | 39.7, 2,606 | 0.42 s |

Round 3 (revision 15497ed): set back. Slower at every level (one user -7 %, 16 -6 %, 64
-7 %); KV cache 3,484,345 tokens. One answer check failed: the parallel tool call request
got one call (Paris) instead of two; sampling is at temperature 1.0 and speculative decoding
does not change the output distribution, so it is repeated on the final settings.
| 4 | MTP 2 draft tokens | 179.9 (5.56 ms) | 80.5, 1,248 | 45.1, 2,892 | 0.43 s |

Round 4 (revision cc18335): set back to 3. One user -6 %, 16 users -2 % (inside the noise), 64
users +6 %; KV cache 3,741,719 tokens. vLLM has no load-adaptive speculative length here, so
MTP 3 (the publisher's value) stays: best for one user, equal at 16. MTP 2 is the choice for
a replica that serves mostly many users at once. Answer checks 11 of 11.

Reference for the scheduler rounds, `mixed-load/1.1.0` (prompts 128 to 8,192 tokens, answers
64 to 1,024), levels 1, 16, 64, 8 requests per level, on the round 2 settings (revision
43aef42): per user 181.8 / 61.3 / 32.6 tok/s (ITL 5.50 / 16.32 / 30.72 ms), TTFT p50 0.23 /
0.35 / 0.84 s, p95 0.54 / 0.69 / 1.27 s, total decode 137 / 895 / 1,594 tok/s.

| Round | Change | mixed-load per user 1 / 16 / 64 (ITL at 64) | TTFT p50 / p95 at 64 | coding-greedy at 64 |
|---|---|---|---|---|
| ref | round 2 settings | 181.8 / 61.3 / 32.6 (30.72 ms) | 0.84 / 1.27 s | 42.6 per user |
| 5 | `--max-num-batched-tokens 4096` (default 8192) | 175.7 / 66.9 / 28.9 (34.65 ms) | 0.82 / 1.51 s | 44.4 per user |

Round 5 (revision b3c9fb9): set back to the default. Better at 16 users (+9 %), worse at 64
on mixed-load (-11 % per user, TTFT p95 +0.24 s); on coding-greedy at 64 +4 %, at the edge of
the noise. Smaller prefill chunks per step do not steady the token rate here.

| Round | Change | coding-greedy per user 1 / 64 / 128 | total at 128 | TTFT p50 at 128 |
|---|---|---|---|---|
| 6 | `--max-num-seqs 128` (was 64) | 194.6 / 45.0 / 30.6 | 3,590 tok/s | 18.56 s |

Round 6 (revision 9859e3c): kept. Nothing lost at 1 and 64 users. At 128 coding requests in
flight the replica still queues some of them (TTFT p50 18.6 s): the KV cache is the limit.
This hybrid model allocates the cache in blocks of 1,408 tokens across five cache groups
("Setting attention block size to 1408 tokens to ensure that attention page size is >=
mamba page size"); with 128 sequences the larger CUDA graphs and activation reserve leave
2,309 blocks, 3,164,917 tokens (3,611,761 at 64), which 128 answers of about 3,600 tokens
do not all fit. Kept because 128 gives 28 % more total throughput when overloaded and costs
nothing below; it costs room for 0.4 full-context requests (3.02 instead of 3.44).

GPU memory, sampled every 30 s over SSH during round 6: at most 94,221 MiB on the GPU, 13 MiB
above the 92 GiB hardware booking; the booking is raised to 93 GiB (95,232 MiB), 2.6 GiB
below what the GPU has.

CPU and host memory (metrics store, round 6 replica dcfb5c34):

| Container | Window | Cores, median | Cores, highest | Throttled | Host memory, peak |
|---|---|---|---|---|---|
| inference | start-up (08:39 to 08:43, fork install and load) | | 1.48 | 0 | 3.0 GiB |
| inference | probe, 1 / 64 / 128 coding requests (08:43 to 08:57) | 1.25 | 1.82 | 0 | 6.0 GiB |

Out-of-memory kills 0. The memory-limit-hit counter rose by 63 (9 of them during the
probe) at a 48G limit while the process held at most 6.0 GiB: the engine reads the 59 GiB
checkpoint through the page cache, which counts against the container's limit and is
reclaimed there. Set by the guide's rules: reservations 2 cores and 6G, limits 3 cores and
8G, `hardware.memory.host_bytes` 8 GiB.

## Decision

Final settings (revision e7f54eb): fork PR #7 plus the SM120 PRs #18, #23, #25, #26 at their
pinned heads, MXFP8 linears on b12x, MTP 3 with the drafter's lm_head in NVFP4,
`--max-num-seqs 128`, default `--max-num-batched-tokens` 8192, FP8 KV cache, 1,048,576-token
context, engine booking 88 GiB, hardware booking 93 GiB.

Against the baseline, coding-greedy, per user: one user 117.6 -> 194.6 tok/s (+65 %), 16
users 72.1 -> 82.4 (+14 %), 64 users 41.9 -> 45.0 (+7 %). What it gives up: MTP 2 would add
about 6 % at 64 users and lose 6 % for one user.

Answer checks on the final settings: 35 of 36 (the blue image was named "navy"), parallel
tool calls 5 of 5 more, hidden number found at 14,764, 117,804 and 471,084 tokens.

## Ideas not tried

- Online MXFP8 for the BF16 Gated DeltaProduct projections (fork issue #20: +12 % for one
  user); needs code that is not published.
- `--max-num-batched-tokens` above 8192 (TTFT was already under 1.3 s at p95 at 64 users).
- Prefix caching off, to free KV cache blocks for more concurrent requests at the cost of
  repeated prompts.
- Two replicas, one per GPU of the node, or tensor parallel 2.
- Our own image (`runtime/Dockerfile` with the overlays) once the Docker Hub token works:
  saves the 60 s install and the network dependency at each start.

## The full benchmark failed at 192 requests; then aiming at 4,000 tok/s

The full benchmark on revision e7f54eb (09:05 UTC) measured `max-prefill/1.0.0` (plateau 20,
16,629 prefill tok/s at 32) and `max-decode/1.1.0` up to 160 requests (3,918 decode tok/s,
30.7 per user, TTFT p50 8.6 s), then failed at 192: the engine's single API server process
answered the inference node's health check too late three times in a row ("context deadline
exceeded"; error report 01a292d6), and the node restarted the engine. The engine was still
working just before: "Avg generation throughput: 3274.9 tokens/s, Running: 53 reqs" and
"SpecDecoding metrics: Mean acceptance length: 2.11, Per-position acceptance rate: 0.648,
0.323, 0.143" (from the error report's log excerpt: the only place the engine's own figures
could be read, platform issue 115). CPU was not throttled (1.90 cores at most). VRAM peak by
the guide's query: 96,124 MiB, above the 93 GiB booking.

Fix (revision 2a8ed83): `--api-server-count 4`, as the Mistral Large 4 profile needed;
hardware booking 94 GiB; CPU limit 6 until measured. `max-decode` at 192 and 256 then ran
without a failed request: 3,905 and 3,915 decode tok/s, TTFT p50 23 s and 34 s (queueing).

| Round | Change | max-decode total at 128 / 192 / 256 | per user | TTFT p50 at 192 |
|---|---|---|---|---|
| 7 | `--max-num-seqs 256` (was 128) | 3,822 / 3,799 / 3,806 | 31.4 / 31.1 / 31.6 | 26.9 s |

Round 7 (revision 52ad0e3): set back to 128. No gain: about 120 requests still run at once
(per-user speed and TTFT unchanged), so the cap is not the limit at this load; the engine's
running count cannot be read (issue 115).

| Round | Change | max-decode total at 128 / 192 (per user) | TTFT p50 at 128 / 192 | coding-greedy at 128 |
|---|---|---|---|---|
| 8 | MTP 2 (was 3), `--max-num-seqs 128` | 4,329 / 4,352 (34.3 / 34.0) | 0.56 / 9.17 s | 4,154 total, 32.4 per user, TTFT 0.41 s (p95 0.55 s) |

Round 8 (revision 6f7664c): kept. Against MTP 3 at 128 coding requests in flight (round 6):
4,154 instead of 3,590 total decode tok/s (+16 %), and the queue is gone (TTFT p50 0.41 s
instead of 18.6 s). With fewer draft tokens per request each step is cheaper, so more
requests fit the same compute. The price is about 6 % for one user (round 4: 179.9 instead
of 192.3 tok/s). Answer checks 11 of 11.

## Final decision (revision 6f7664c)

Changed from the first decision after the full benchmark's failure and the throughput
rounds: MTP 2 instead of 3, `--api-server-count 4`, hardware booking 94 GiB. The rest as
above: fork PR #7 plus the SM120 PRs #18, #23, #25, #26, MXFP8 linears on b12x, the drafter's
lm_head in NVFP4, `--max-num-seqs 128`, default `--max-num-batched-tokens`, FP8 KV cache,
1,048,576 tokens, engine booking 88 GiB. The 5-hour budget ended at 11:05 UTC during the
final full benchmark (started 10:44), which ran to its end on the operator's request for the
4,000 tok/s result.

## Full benchmark of the final revision

`benchmarks/2026-12-20-1044Z-llmperfbench.yaml` (revision 6f7664c, replica e86751d2,
10:44 to 12:03 UTC): `max-decode/1.1.0` 4,338 decode tok/s at 128 users (34.3 per user, TTFT
p50 0.53 s), plateau at 128, 4,331 at 192; `mixed-load/1.1.0` 1,955 at 128 (TTFT p95 2.0 s);
`max-prefill/1.0.0` 16,846 prefill tok/s at 32. One `mixed-load` request at 192 failed with
"connection reset by peer"; the container did not restart and no error report was written,
and the engine's log of a running replica cannot be read over MCP (platform issue 121). A
rerun of `mixed-load` at 160, 192 and 224 had no failed request.

Resources in that window (metrics store): GPU memory peak 93,698 MiB (booking 96,256 MiB);
CPU 1.72 cores median, 2.89 highest, never throttled (four API servers); host memory peak
7.9 GiB, 0 OOM kills. Limits set from them: CPU 4, memory 12G, `host_bytes` 12 GiB. KV cache
with 2 draft tokens: 3,364,126 tokens (3.21 full-context requests).

The routing model id and served name are `mistral-5-nano` again (`mistral-5-nano-tuning`
during tuning). Limits and served name changed after the benchmark, so its `compose_sha256`
is that of the benchmarked compose.

## Coding benchmark on the final settings

The default workloads leave out `coding-greedy` (platform issue 128), so it ran as a second
benchmark file on the final revision: `benchmarks/2026-12-20-1630Z-llmperfbench.yaml`
(16:30 to 18:20 UTC), no failed request. Per user: 179.5 tok/s at 1, 75.2 at 16, 46.2 at 64,
32.4 at 128 (4,133 in total, TTFT p50 0.42 s), plateau at 128; at 160 and 192 the total
stays at 4,113 and 4,068 and requests wait for a slot (TTFT p50 20.9 and 40.9 s). The
probes of the tuning rounds measured 179.9, 80.5, 45.1 and 32.4 (4,154): the same within the
noise of 8 requests per level.

## CPU and host memory, set by the guide's rules

The limits above were set by estimate, not by the table "From the measurement to the
profile" of the platform guide "Measuring CPU and host memory". Set again from the metrics
store, container `inference`:

| Replica | Window (UTC) | Cores, median | Cores, highest | Throttled | Host memory, peak |
|---|---|---|---|---|---|
| e86751d2 | start-up and checks 10:15-10:43 | 1.41 | 2.31 | 1.0 % | 7.92 GiB |
| e86751d2 | default benchmark 10:45-12:02 | 1.63 | 2.54 | 0 % | 7.89 GiB |
| e86751d2 | `mixed-load` rerun 12:03-12:40 | 0.02 | 2.89 | 0 % | 7.89 GiB |
| e4fdc5e2 | start-up 16:22-16:30 | 0.91 | 1.89 | 4.8 % | 7.13 GiB |
| e4fdc5e2 | `coding-greedy` 16:31-18:20 | 1.26 | 2.31 | 0.3 % | 9.32 GiB |

No OOM kill. The coding benchmark needs more host memory than the default workloads.

| Value | Set | Rule |
|---|---|---|
| `reservations.cpus` | 2 | median under load 1.63, rounded up |
| `limits.cpus` | 5 | highest under load 2.89 × 1.5 = 4.3, rounded up |
| `reservations.memory` | 10G | peak 9.32 GiB, rounded up |
| `limits.memory` | 12G | 9.32 × 1.25 = 11.7, rounded up; 2.7 GiB above the peak |
| `hardware.memory.host_bytes` | 12 GiB | the sum of the memory limits |

Only the limits changed after the benchmarks: they measured the compose file before this
change.
