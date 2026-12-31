# 2026-12-31 Measured with plain Docker, not yet deployable on an inference node

The published 2.35-bit package of DeepSeek V4.1 Flash 1214 for the Flare runtime, on two RTX PRO
6000 Blackwell, measured against `deepseek-v4-1-flash-1214-prune210-coder` on the same graded
coding benchmarks. The question behind it is in that profile's
`journal/2026-12-30-idea-fewer-bits-for-rare-experts.md`: fewer bits for the experts instead of
leaving experts out.

## What ran

- **GPUs:** two RTX PRO 6000 Blackwell Server Edition, 96 GB each, PCIe. Host: 24 CPU threads,
  62 GiB of memory, Rocky Linux 10.3, kernel 6.12, Docker 29.10.2.
- **Engine:** Flare, image
  `ghcr.io/local-inference-lab/flare:0.7.5-lil-dcp@sha256:ee4857382a787d81b6e8e21f258553b0a5de4b5c2bd52552bfaf0aac5bda21eb`.
- **Weights:** `local-inference-lab/DeepSeek-V4.1-Flash-1214-TrellisMX-2.35bpw-FLARE`, revision
  `41a528b85c6770efbc7ac4ad46d53ba7a280fc6c` (branch `gb202`), deployment `gb202-tp2`: all 384
  routed experts of each layer on the GPUs, each expert at 2, 3 or 4 bits for a weight (10,781,
  3,782 and 797 of the 15,360 experts by the package's card), 2.35 bits on average.
  The 141 files the deployment uses are 358.83 GiB; the download took 1 h 53 min.
- **Precision:** experts as above; KV cache and the other weights as the package holds them (the
  runtime has no option for them). Drafting: the model's own prediction heads, up to seven tokens.
- **Sampling:** the package fixes temperature 1 and top-p 1 (`flare inspect`). A request with
  top-p 0.95 is accepted without an error.

The benchmark ran from this command, not from `compose.yaml`:

```
docker run -d --init --gpus '"device=0,1"' --ulimit memlock=-1:-1 --security-opt seccomp=unconfined \
  --memory 40g -e CUDA_DEVICE_MAX_CONNECTIONS=32 -v flare-home:/home/flare \
  -v publisher.json:/p/publisher.json:ro <image> \
  run local-inference-lab/DeepSeek-V4.1-Flash-1214-TrellisMX-2.35bpw-FLARE --revision gb202 \
  --filename model.safetensors --deployment gb202-tp2 --publisher-keys /p/publisher.json \
  --dangerously-approve-key 937c0143f6856d3ee8ad164f62e3d804bd825d7a8750d0accb9a5849f703a8c1 \
  --dangerously-accept-publisher local-inference-lab --gpus 0,1 --max-concurrency 16 \
  --mtp-draft-tokens 7 --mtp-adaptive-verification --mtp-max-verification-token-budget 64 \
  --mtp-adaptive-verification-alpha 1.0 --scheduler-policy balanced \
  --embedding-table-storage disk --embedding-table-cache-size 8G --prefix-cache-memory 4G \
  --kv-cache-limit memory --bypass-performance-check --host 0.0.0.0 --port 8000
```

`compose.yaml` differs from it in five points: the package is read from the weights volume as a
directory instead of the runtime's own download cache, `--offline`, no volume for the runtime's
home directory, `--served-model-name`, and `--no-advertise`. The engine options are the same.
`compose.yaml` was started afterwards with plain Docker Compose ("The compose file, started",
below).

## Start-up

From the engine's log, weights already on local disk (NVMe):

| | |
|---|---|
| Start to serving | 17.3 s |
| Weights loaded | 172.7 GiB in 13.4 s |
| On the GPUs | 171.0 GiB, plus 4.6 GiB of mapped host memory |
| Loaded for each GPU | 85.78 GiB |
| KV cache | 11,141,120 tokens (9,961,472 permanent and 1,179,648 in shared scratch memory), 17.0 GiB and 1.6 GiB |
| Prefix cache in host memory | 3.5 GiB |
| nvidia-smi | 97,110 MiB and 97,108 MiB, the same at rest and under load |

## Coding benchmarks

Bench app of `onprem-ai/model-benchmarks`, four agents, reasoning effort high, temperature 1.0,
top-p 0.95 sent. The same suites, agents, limits and settings as the run in
`deepseek-v4-1-flash-1214-prune210-coder/benchmarks/2026-12-20-1815Z-agentbench-coding.yaml`.
One run on each side.

| Suite | This package | Coder profile (210 of 384 experts, MXFP4) | Wall time, here / Coder |
|---|---|---|---|
| Terminal-Bench (40) | 28 (70.0 %), 10 over the limit | 26 (65.0 %), 12 over the limit | 1 h 47 min / 1 h 56 min |
| SWE-bench polyglot (60) | 57 (95.0 %) | 58 (96.7 %) | 1 h 16 min / 1 h 28 min |
| Aider polyglot (225) | 119 (52.9 %) | 125 (55.6 %) | 2 h 20 min / 2 h 17 min |
| Total (325) | 204 | 209 | 5 h 24 min / 5 h 41 min |

Task by task:

| Suite | Solved by both | Only here | Only by the Coder profile | By neither |
|---|---|---|---|---|
| Terminal-Bench | 25 | 3 | 1 | 11 |
| SWE-bench polyglot | 56 | 1 | 2 | 1 |
| Aider polyglot | 99 | 20 | 26 | 80 |

- The three Terminal-Bench tasks solved only here (`code-from-image`, `path-tracing`,
  `path-tracing-reverse`) are tasks the Coder profile ran out of time on.
- Aider by language, here / Coder: C++ 17 / 14, Go 21 / 22, Java 13 / 13, JavaScript 37 / 39,
  Python 13 / 16, Rust 18 / 21. Nine C++ tasks ended without a compiled result (Coder: 12); both
  runs count them as unsolved.
- With 20 and 26 tasks changing sides in Aider, a difference of six is not a result. The three
  suites show no loss from 2.35 bits that one run can resolve.

Model calls, from the bench app's relay:

| Suite | Calls (failed) | Median call speed, here / Coder | First token, median | Prompt tokens from the prefix cache | Output tokens, here / Coder |
|---|---|---|---|---|---|
| Terminal-Bench | 789 (0) | 165 / 66 tok/s | 0.27 s | 18.6 of 19.6 million | 2.70 / 1.75 million |
| SWE-bench polyglot | 2,280 (0) | 259 / 96 tok/s | 0.17 s | 91.1 of 93.7 million | 0.93 / 0.74 million |
| Aider polyglot | 733 (0) | 252 / 83 tok/s | 0.18 s | 0.29 of 1.27 million | 1.93 / 1.38 million |

Ten Aider answers and no other answer stopped at the output limit. On the 25 Terminal-Bench tasks
both solved, the time for each task is the same on both sides (7,246 s and 7,256 s in total): the
agent uses the faster calls for more calls (13 against 9 for each task at the median), and builds
and tests take what they take.

The benchmark has no file in `benchmarks/`: a benchmark file states the compose file it ran from,
and this run had none.

## One user

Idle engine, one request at a time, eight streamed coding answers of 3,000 tokens each (four
prompts, twice), thinking on:

| | |
|---|---|
| Decode speed, median | 343 tok/s |
| Range | 300 to 443 tok/s |
| First token | 0.02 s |

The package's card states 325 tok/s for one user at a 32K context.

## CPU and host memory

`docker stats` every 30 s during the benchmark, 692 samples, 451 of them under load. The start-up
itself was not sampled.

| | |
|---|---|
| CPU under load | 5.80 cores at the median, 5.93 at the highest |
| Host memory | 21.22 GiB at the peak, 19.29 GiB at the lowest |
| Memory limit of the run | 40 GiB, never reached |
| Power of both GPUs under load | 819 W on average, 915 W at the highest |

Limits set from it: CPU 6 reserved and 9 at most, memory 22 GiB reserved and 27 GiB at most.
`hardware.memory.host_bytes` is the 27 GiB plus the 4.6 GiB of mapped host memory. The start of
`compose.yaml` ran under these limits, with its start-up and 16 requests at once sampled (next
section).

## The compose file, started

`compose.yaml` (SHA-256 `6ca979a689735fb54f0cacf6f002eabefce070ea50a9c3f78b2dbf9fda2cc4bd`) with
plain Docker Compose 5.8.1 on the same host, and a second file for what a deploy decides: the
weights volume bound read-only to the package's directory, and a published port.

| | |
|---|---|
| Start to serving | 16.5 s |
| KV cache | 11,141,120 tokens |
| nvidia-smi | 97,110 MiB and 97,108 MiB |
| Model name served | `deepseek-v4.1-flash-2.35bpw` |
| A question with a known answer | correct, with thinking |
| A tool call | `get_weather` with `{"city": "Basel"}`, finish reason `tool_calls` |
| Host memory during the start, sampled every 2 s | 18.33 GiB while loading, 21.13 GiB when serving |
| Memory limit hit, container killed | no |

Speed on this start, streamed coding answers, thinking on:

| Requests at once | Output of all requests | One request, median | First token, median |
|---|---|---|---|
| 1 (four answers of 3,000 tokens) | 347 tok/s (286 to 377) | 347 tok/s | 0.06 s |
| 16 (16 answers of 4,000 tokens), first round | 1,169 tok/s | 79 tok/s | 0.19 s |
| 16, second round | 1,194 tok/s | 82 tok/s | 0.21 s |

Under 16 requests the container used 5.69 cores at the median and 5.81 at the highest, and
21.16 GiB of host memory: the same as under four agents. The package's card states 1,160 tok/s
for 16 requests.

The image has no `curl`, so the health check's command fails under plain Docker Compose; an
inference node probes the address itself. `GET /health` answers 200.

## Why an inference node cannot run it

Four test starts with the package as a read-only directory, `--offline` and no home volume:

| Container options | Tables | Result |
|---|---|---|
| Docker's defaults | disk | stops at "Prepare embedding tables": `Engram io_uring: Operation not permitted` |
| Docker's defaults | host memory | killed at the 40 GiB memory limit while loading |
| `seccomp=unconfined` | disk | stops at the same step: `register Engram staging: Cannot allocate memory` |
| `seccomp=unconfined` and `memlock` unlimited | disk | serves after 16.4 s, answers a question with thinking, 21.15 GiB of host memory, 11,141,120 KV tokens |

- The runtime reads the Engram table rows with io_uring and registers its buffers as locked
  memory. `security_opt` and `ulimits` are outside the compose subset, so a deploy of this
  profile is refused.
- The host must allow io_uring as well: `kernel.io_uring_disabled` was 2 on this host and was set
  to 0 for the runs.
- With the tables in host memory the runtime needs neither, by the package's card, which names
  320 GiB of host memory as the mark for that mode. This host has 62 GiB.
- `--offline` works with the publisher's key from `container-files/publisher.json`: the log says
  the identity on huggingface.co was not consulted, and the signature and the stored data were
  verified.

## Host check

`flare doctor` fails on six NVIDIA driver settings of the host (among them
`EnablePCIERelaxedOrderingMode`, `EnableResizableBar` and `RegistryDwords` with `ForceP2P`), and
the runtime refuses two GPUs on PCIe until they are set. The host was left as it is and the start
uses `--bypass-performance-check`. The runtime's tracker has an open report of wrong reads on two
RTX PRO 6000 with relaxed ordering forced
(https://github.com/NVIDIA/hyperflare-inference/issues/1169).

## Next

- A way to run it on an inference node: io_uring and locked memory for a profile that asks for
  them, or the tables in host memory on a host with more than 320 GiB.
- The speed benchmark and the coding benchmarks from `compose.yaml`, so the profile gets its
  benchmark files.
- The deployment `gb202-tp2-dcp2` of the same package: 22.28 million KV tokens by its card.
- Pictures as input: the package's card lists them, this profile declares text only and nothing
  else was tried.
