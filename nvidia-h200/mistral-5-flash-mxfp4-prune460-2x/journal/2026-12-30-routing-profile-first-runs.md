# 2026-12-30 The routing profile's first runs

On a rented machine with eight H200, 1.5 TiB of host memory and a network SSD of about
370 MiB/s. The routing profile (`runtime/expert-pruning/compose.profiling.yaml`: the
unpruned checkpoint on four H200, routing counters on, no MTP, no prefix caching) ran on four
of the GPUs with plain Docker Compose; the four-GPU profile ran on the other four.

## What the first starts showed

- The counters install in every process of the engine (`[ml5-routing] routing counters
  installed`, `routes /routing/* added`), and the engine starts and answers with them.
- Counters off, the answer checks pass 59 of 60 (the image check names the blue square
  "Teal"; `mistral-5-flash-mxfp4-4x` has the list).
- The KV cache without MTP: 52.32 GiB for 7,079,932 tokens on each of the four GPUs, 7,935
  bytes on each GPU for each token.

## Starts that failed, and why

All three trace to the disk, which another deployment's weight load kept at its full read
rate at the time:

- The engine's own start limit of 600 s (`VLLM_ENGINE_READY_TIMEOUT_S`) ended a start whose
  weights were still loading. The compose files set 3600 s now.
- A start ended with `Worker failed with error 'I/O task timed out'` after `DeepJIT cache
  warning: /root/.dj: I/O task timed out`: DeepGEMM's compile cache is on the container's
  disk.
- A running engine stopped answering on the first batch of a routing run and ended 300 s
  later (`No available shared memory broadcast block found`, then `TimeoutError` in
  `shm_broadcast`). The first batch compiles Triton kernels (`Triton kernel JIT compilation
  during inference: _sparse_mqa_bf16_split_kernel`), whose cache is on the container's disk
  too.

For these runs the weights are read from a RAM disk (the load then takes 9 s instead of
11 minutes) and `/tmp`, `/root/.triton`, `/root/.cache` and `/root/.dj` are RAM disks of the
container. A copy of the weights in `/dev/shm` owned by the login user was removed by the
system when the login session ended; the copy now sits in a RAM disk of its own.

## Routing statistics

`profile_routing.py`, 16 requests at a time, reasoning effort high, sampling as on the model
card. Each corpus once with answers of one token and once with answers:

| Suite | Requests | Prompt tokens | Answer tokens | Errors | Seconds |
|---|---|---|---|---|---|
| `reasoning-prompt` | 2,000 | 185,707 | 2,000 | 0 | 142 |
| `reasoning-full` (answers up to 1,024 tokens) | 2,000 | 185,707 | 901,177 | 0 | 1,053 |
| `tools-prompt` | 600 | 252,910 | 600 | 0 | 44 |
| `tools-full` (answers up to 512 tokens) | 600 | 252,910 | 90,077 | 0 | 160 |
| `codegen-prompt` | 2,000 | 832,536 | 2,000 | 0 | 144 |
| `codegen-full` (answers up to 1,024 tokens) | stopped by hand after about half of the 2,000 | | | | |

Every file holds 36 sublayers, 10 routed slots for each token, and the four ranks counted the
same in every suite. `codegen-full` was stopped and saved with 1,425,674 tokens counted
(14,256,740 slots in each sublayer): every answer ran to its 1,024 tokens, and a million
answer tokens rank the experts.

Splitting prompt and answer routing by subtracting the two runs of a corpus
(`routing_split.py`) does not hold on this model: two runs of the same prompts do not route
the same in the deep sublayers. For `reasoning`, 16 of the 36 sublayers have an expert that
the run with answers counts less often than the prompt-only run, by up to 365 tokens
(sublayer 44) and 338 (sublayer 70). The keep sets below are built from the runs with
answers as a whole, prompt and answer tokens together.

How much routing weight the best experts of one corpus carry (`reasoning-full`, weight sum,
worst sublayer and mean of the 36): 480 experts 0.9922 and 0.9993, 460 experts 0.9831 and
0.9984, 435 experts 0.9681 and 0.9968, 410 experts 0.9497 and 0.9947, 384 experts 0.9276 and
0.9916. In the worst sublayer 49 of the 512 experts were never picked by `reasoning-full`,
and 49 by `tools-prompt`.

## Keep sets

`build_keep_set.py` of the DeepSeek V4.1 Flash pruning, unchanged: for each sublayer the
experts that carry the most weight over three corpora weighted equally (`reasoning-full`,
`tools-full`, `codegen-full`), with the floors reasoning 0.95 and tools 0.92. The kept weight
of each corpus against the best any set of that size can carry for it alone, worst sublayer
and mean:

| Kept of 512 | Reasoning | Tools | Coding |
|---|---|---|---|
| 480 | 0.9972, 0.9992 | 0.9950, 0.9985 | 0.9967, 0.9989 |
| 460 | 0.9933, 0.9978 | 0.9909, 0.9968 | 0.9925, 0.9975 |
| 435 | 0.9885, 0.9954 | 0.9860, 0.9935 | 0.9882, 0.9950 |
| 410 | 0.9811, 0.9912 | 0.9770, 0.9891 | 0.9837, 0.9922 |

No floor binds at these sizes. The command, run in the engine's container with `scipy`
installed, K being the number kept:

```bash
python3 build_keep_set.py --keep K \
  --stats reasoning=stats/routing-reasoning-full.pt:1 --stats tools=stats/routing-tools-full.pt:1 \
  --stats coding=stats/routing-codegen-full.pt:1 --floor reasoning=0.95 --floor tools=0.92 \
  --out keep/keepK.json
```

`container-files/keep460.json` is the file for K = 460 (SHA-256 `e9ba6bca9e511611f98efbc6176415ca0da07095b6bd1d9f8aac3d25248f362d`).

## The first starts on two H200

Tensor parallel 2, MTP with 3 draft tokens, `--gpu-memory-utilization 0.97`, the weights read
from a RAM disk (`Model loading took ... 31 s`). For each of the two GPUs:

| | Unpruned, 512 experts | 435 experts |
|---|---|---|
| Weights (`Model loading took`) | 123.47 GiB | 108.38 GiB |
| Weights and non-torch memory | 124.39 GiB | 109.31 GiB |
| Peak activation, CUDA graphs | 1.56 GiB, 1.8 GiB | 1.56 GiB, 1.8 GiB |
| Kept for transient activations | 5.11 GiB | 5.11 GiB |
| KV cache | 4.27 GiB (522 blocks) | 19.34 GiB (2,364 blocks) |
| KV cache tokens | not started | 2,374,361 |

- The engine starts with fewer than 512 experts in a sublayer: `ml5 expert keep set: loaded
  435 experts in each of 36 sublayers` in both workers, the MTP layer with all its experts
  beside the pruned target, healthy.
- The unpruned checkpoint does not start with the full context on two H200: `To serve at
  least one request with the model's max seq len (1048576), (8.54 GiB KV cache is needed,
  which is larger than the available KV cache memory (4.26 GiB) ... the estimated maximum
  model length is 513024`.
- An expert less frees 0.196 GiB on each GPU (15.09 GiB for 77 experts). A token costs 8,145
  bytes of KV cache on each GPU, the same as with four GPUs: the KV cache is not divided by
  the tensor-parallel ranks.

## Checks on the 435 experts

`checks.py`: `full` 59 of 60 (the image check names the blue square "White"; the unpruned
checkpoint names it "Teal"), GSM8K first 300 greedy 295 correct (98.3 %), tool calls
well-formed 291 of 300 without reasoning effort set and 292 of 300 with high.

## The size chosen

460 experts, a cut of 10 %: by the two measured points about 14.5 GiB of KV cache for about
1.77 million tokens, above the goal of 1.5 million.

## The 460 experts on two H200

`container-files/keep460.json`, the same start as above (`--gpu-memory-utilization 0.97`,
MTP with 3 draft tokens, `--max-num-seqs 32`, weights from the RAM disk), beside the unpruned
checkpoint on two other H200 with `--gpu-memory-utilization 0.99` and
`--max-model-len 524288`. For each GPU:

| | Unpruned, 512 experts | 460 experts |
|---|---|---|
| Weights (`Model loading took`) | 122.47 GiB | 113.3 GiB |
| Weights and non-torch memory | 123.42 GiB | 114.23 GiB |
| Peak activation, CUDA graphs | 1.56 GiB, 1.27 GiB | 1.56 GiB, 1.8 GiB |
| Kept for transient activations | 5.11 GiB | 5.11 GiB |
| KV cache | 5.78 GiB (706 blocks) | 14.42 GiB (1,762 blocks) |
| KV cache tokens | 695,765 | 1,769,723 |
| Requests of the context length that fit | 1.33 of 524,288 | 1.69 of 1,048,576 |

The same checks on both (`checks.py`):

| Check | Unpruned | 460 experts |
|---|---|---|
| `full`, 60 cases | 59 | 59 |
| The failed case | image, red square named "Orange" | image, blue square named "White" |
| GSM8K, first 300, greedy | 296 correct (98.7 %) | 295 correct (98.3 %) |
| Tool calls well-formed of 300, no reasoning effort set | 292 | 293 |
| Tool calls well-formed of 300, `reasoning_effort` high | 291 | 294 |
| Number hidden in a long prompt (`needle`), at 10, 50 and 90 % | 6 of 6, up to 509,754 prompt tokens | 9 of 9, up to 969,314 prompt tokens |

The image case fails on the unpruned checkpoint too, each time with another colour name; it
is a matter of the check's image or of the model, not of the experts left out.

The drafter under the same load (`vllm:spec_decode_*`, 179,000 drafts each): the first draft
token accepted 77.4 % unpruned and 77.2 % with 460 experts, the second 57.2 % and 57.0 %, the
third 41.8 % and 41.5 %.

32 requests in flight (`load.py`, coding prompts, answers of up to 1,024 tokens, greedy):
1,432 answer tok/s unpruned, 1,415 with 460 experts. 32 prompts of about 1,000 tokens in
flight, answers of 16 tokens: 640 requests in 67 s and in 69 s.

GPU memory in use on each GPU, sampled every 5 s over the checks and the load: at most
142,585 MiB unpruned (after the 509,754-token prompts) and 142,319 MiB with 460 experts
(after the 969,314-token prompts), of 143,771 MiB. Neither engine ran out of memory.

## The image check

`checks.py full` sent a plain square of 64 pixels and failed one of its two image cases on
every deployment, the unpruned ones included. Asked six times each with the served sampling,
the unpruned checkpoint on four H200 names a red square of 64 pixels right 4 times and a
blue one 3 times, and squares of 512 pixels 6 of 6 times
(`mistral-5-flash-mxfp4-4x/journal/2026-12-30-first-start-on-four-h200.md`). The check now
sends 512 pixels.

## The profile through the control plane, weights from the disk

Deployed from this profile's files on two H200 (control plane 5.10.10), engine booking
135.5 GiB, for which the deploy wrote `--gpu-memory-utilization 0.9692`. Nothing else read
the disk during the load.

- Start 21:28:09 UTC, `Model loading took 113.3 GiB memory and 1342.8 seconds`, serving at
  21:54:38: 26 min 29 s. Reading the 240.5 GiB takes 22 minutes with two workers, against
  11 minutes with four on the same disk.
- `ml5 expert keep set: loaded 460 experts in each of 36 sublayers` in both workers.
- `1750 KV cache blocks (14.32 GiB) fit within the requested 135.49 GiB`,
  `GPU KV cache size: 1,757,670 tokens`, 1.68 requests of 1,048,576 tokens.
- The log repeats `creating or exporting the allocation failed: CUDA error
  code=800(b'CUDA_ERROR_NOT_PERMITTED')` for both ranks, as in the plain Docker starts; the
  engine goes on and serves.
- `checks.py full` against this replica: 60 of 60. `needle`: 9 of 9, in prompts of 101,154
  to 969,314 tokens.

## Benchmark

The control plane's benchmark against the serving replica, at the same time as the one on
the other two-GPU profile on two other H200 of the machine: `benchmarks/2026-12-30-2221Z-llmperfbench.yaml` (the default workloads,
22:21 to 23:00 UTC) and `22:21 to 23:00` (`coding-greedy`, 23:07 to 23:58 UTC). No request failed, of benchmarks/2026-12-30-2307Z-llmperfbench.yaml.

| Workload | 1 request | Plateau | Best |
|---|---|---|---|
| `max-prefill/1.0.0` | 5,818 prefill tok/s | 16 | 13,838 prefill tok/s at 32 |
| `max-decode/1.1.0` | 158 decode tok/s, 173 tok/s for the user | 32 | 1,488 decode tok/s at 32 |
| `mixed-load/1.1.0` | 112 decode tok/s, 169 tok/s for the user | 32 | 935 decode tok/s at 32 |
| `coding-greedy/1.0.0` | 172 decode tok/s, 183 tok/s for the user | 32 | 1,636 decode tok/s at 40 |

| Requests in flight | Total decode tok/s | Tok/s for each user | Time to first token, p50 / p95 |
|---|---|---|---|
| 1 | 172 | 183 | 0.51 / 0.67 s |
| 2 | 320 | 168 | 0.57 / 0.66 s |
| 4 | 505 | 134 | 0.57 / 0.67 s |
| 8 | 792 | 101 | 0.59 / 0.77 s |
| 12 | 983 | 87 | 0.60 / 0.81 s |
| 16 | 1,146 | 74 | 0.62 / 0.86 s |
| 20 | 1,320 | 67 | 0.63 / 0.88 s |
| 24 | 1,383 | 58 | 0.64 / 0.84 s |
| 32 | 1,628 | 53 | 0.66 / 0.92 s |
| 40 | 1,636 | 51 | 13.30 / 18.43 s |
| 48 | 1,626 | 52 | 27.71 / 33.05 s |

Tok/s for each user is 1 divided by the median time between two tokens of an answer. Above
32 requests in flight (`--max-num-seqs 32`) further requests wait for a free slot: the
total stays, the time to the first token grows to 13 s at 40 and 28 s at 48.

The drafter over all runs (`vllm:spec_decode_*`): the first draft token accepted 72.6 %, the
second 50.4 %, the third 34.7 %.

## GPU memory under load

`max_over_time(sum by (inference_service_replica_id, gpu_uuid)
(onprem_ai_inference_service_replica_gpu_vram_used_bytes{...})[...])` from the metrics store,
the same on both GPUs: 132.63 GiB over the start, 138.14 GiB over the answer checks with their 969,314-token prompts, 138.16 GiB over the benchmarks. The peak of 138.16 GiB is 2.66 GiB above the engine booking of
135.5 GiB and 1.59 GiB below the hardware booking of 139.75 GiB. Both bookings stay.
`ai-deploy.yaml` holds the parts: weights 113.3 GiB, CUDA graphs 1.8 GiB, KV cache 14.32 GiB, and 8.74 GiB for the rest up to the peak.

## CPU and host memory

Measured from the metrics store, replica `d67cc2fb`. The container ran with the first values:
limits of 32 CPUs and 64G.

| Container | Window | Cores, median | Cores, highest | Throttled | Host memory, peak |
|---|---|---|---|---|---|
| inference | start-up, 21:28 to 21:55 UTC | 0.1 | 4.0 | 10.0 % | 14.07 GiB |
| inference | answer checks, 21:55 to 22:21 UTC | 1.2 | 3.4 | 0 % | 15.17 GiB |
| inference | default workloads, 22:21 to 23:00 UTC | 4.1 | 4.5 | 0 % | 15.60 GiB |
| inference | `coding-greedy`, 23:07 to 23:58 UTC | 4.0 | 4.3 | 0 % | 15.61 GiB |

No memory limit hit and no out-of-memory kill in any window.

Set (rule): reservations 5 CPUs (median 4.1, up) and 16G (peak 15.61, up); limits 7 CPUs
(4.5 x 1.5, up) and 20G (15.61 x 1.25, up); `host_bytes` 20 GiB (sum of limits). The benchmark files name the compose file with the first values; the limits were set
after the runs.

## Speed against the unpruned checkpoint

The same benchmark at the same time on `mistral-5-flash-mxfp4-2x`, the unpruned checkpoint
on two other H200 of the machine (460 experts first, unpruned second): `max-prefill` best
13,838 and 13,870 prefill tok/s, `max-decode` best 1,488 and 1,526 decode tok/s,
`mixed-load` best 935 and 916, `coding-greedy` 183 and 188 tok/s for one user and 1,628 and
1,637 decode tok/s at 32 requests. Leaving out 52 experts of each sublayer does not change
the speed.
