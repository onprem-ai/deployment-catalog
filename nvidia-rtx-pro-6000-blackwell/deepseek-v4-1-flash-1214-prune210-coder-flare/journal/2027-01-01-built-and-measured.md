# 2027-01-01 Package built for 210 experts, measured with plain Docker

The Coder profile's keep set (`deepseek-v4-1-flash-1214-prune210-coder`, 210 of the 384 routed
experts of each layer) as a prepared package for the Flare runtime, on two RTX PRO 6000 Blackwell,
measured on the same graded coding benchmarks as that profile and as
`deepseek-v4-1-flash-1214-trellismx-2-35bpw-flare` (all 384 experts at 2.35 bits).

## What ran

- **GPUs:** two RTX PRO 6000 Blackwell Server Edition, 96 GB each, PCIe. Host: 24 CPU threads,
  62 GiB of memory, Rocky Linux 10.3, kernel 6.12, Docker 29.10.2.
- **Weights:** DeepSeek's `deepseek-ai/DeepSeek-V4.1-Flash-1214`, revision
  `1589ebaad349c28fa53ee02584ff0b48c1728522`, with the 210 experts of
  `runtime/package-build/keep210-coder.json` in each of the 40 layers, at DeepSeek's own 4 bits
  (MXFP4). The drafter's 128 experts are all kept.
- **Package:** deployment `gb202-tp2`, 99 files, 376,676,599,569 bytes (350.81 GiB), of which the
  Engram tables are 188.83 GiB. Signed with a development key.
- **Engine:** Flare. The benchmarks ran on a runtime built from the commit the package was built
  with (`NVIDIA/hyperflare-inference` at `87112af5058fff929171071d3d732151eda344d5`, one commit
  after release 0.8.1: a packaging change). `compose.yaml` uses the published
  `ghcr.io/local-inference-lab/flare:0.8.1@sha256:cc06ad8addbd754dcece504efa9c215f49d6e489c3427bc340ae76d7a0e1516b`
  and was started afterwards ("The compose file, started", below).
- **Drafting:** the model's own prediction heads, up to seven tokens, adaptive, as the package
  holds it (`flare inspect`). No drafting option is passed at start.

## How the package was built

The files are in `runtime/package-build/`.

1. **The checkpoint with 210 experts.** `prune_checkpoint.py` writes a copy of the checkpoint
   that holds only the kept experts, renumbered 0 to 209 in each layer, with the router's rows
   for them, and `n_routed_experts: 210` in `config.json`. Of the 96,085 tensors, 41,760 are
   dropped, 50,142 renamed and the 120 router tensors cut to 210 rows; 54,325 remain,
   379,362,242,520 bytes against 510,286,023,000. No weight value changes. 8 of the 48 files
   hold no routed expert and are hard links to the original.
2. **The recipe.** The published recipe for this model (`local-inference-lab/hyperflare-blackwell-recipes`
   at `4e9beaa91ce0af0892a8ff8f0794dcf947c8d864`) asks for exactly 384 experts and does not offer
   two GPUs for 4-bit experts. `recipe-210-experts.patch` changes four files of it: the expert
   count is read from the checkpoint, the scratch buffers are sized by it, the device memory is
   computed from it, and two GPUs are offered when the count is below 384.
3. **The build.** `Dockerfile.builder` (CUDA 13.2.1, Rust 1.94.1, uv), `sources.sh` (the three
   sources at fixed commits, the patch applied) and `in-builder.sh`
   (`ignition export <checkpoint> --gpus 0,1 --tp 2`). On the two GPUs it took 35 minutes:

| Step | Time |
|---|---|
| Load weights (81.13 GiB for each GPU) | 20 s |
| Prepare and tune kernels | 13 min 54 s |
| Shared-expert overlap | 3 min 41 s |
| Compile 458 forward graphs | 8 min 4 s |
| Write the package | 2 min 48 s |

The build used 35.8 GiB of host memory at the peak.

`flare inspect` on the package, with the runtime the build used and with the published 0.8.1
image: signatures verified, format version 2, ABI version 6, two ranks, 88,592,089,088 bytes on
each GPU, up to 1,048,576 tokens for a request, up to 32 requests at once, license MIT.

## Start-up

From the engine's log, weights on local disk (NVMe):

| | |
|---|---|
| Start to serving | 16.3 s |
| Weights loaded | 161.9 GiB in 12.8 s |
| Loaded for each GPU | 82.85 GiB |
| KV cache | 13,806,208 tokens, 23.0 GiB over both GPUs (11.50 GiB each) |
| Prefix cache in host memory | 3.5 GiB |
| Engram tables | weights on disk with an 8 GiB row cache, scales (5.7 GiB) in host memory |
| nvidia-smi | 97,184 MiB on each GPU, the same at rest and under load |

## Coding benchmarks

Bench app of `onprem-ai/model-benchmarks`, four agents, reasoning effort high, temperature 1.0,
top-p 0.95. The same suites, agents, limits and settings as the run in
`deepseek-v4-1-flash-1214-prune210-coder/benchmarks/2026-12-20-1815Z-agentbench-coding.yaml` and
as the run of the 2.35-bit package. One run on each side, 2026-12-31 23:58 to 2027-01-01 05:04
UTC.

During that run the public Java package index refused the bench machine's downloads (HTTP 429),
so the test steps of 56 Java tasks could not fetch their build dependencies
(https://github.com/onprem-ai/model-benchmarks/issues/15): all 47 Java tasks of Aider and 9 of
SWE-bench polyglot. These 56 tasks were run again on 2027-01-01, 10:36 to 11:29 UTC, with the
same package, agents and settings, once the index answered again; the tables count each task
once, with the result of the pass in which its tests ran.

| Suite | Tasks | This package | Coder profile | All 384 experts at 2.35 bits | Wall time |
|---|---|---|---|---|---|
| Terminal-Bench | 40 | 28 (70.0 %), 10 over the limit | 26 | 28 | 1 h 44 min |
| SWE-bench polyglot | 60 | 56 (93.3 %) | 58 | 57 | 1 h 26 min and 28 min |
| Aider polyglot | 225 | 123 (54.7 %) | 125 | 119 | 1 h 55 min and 62 min |
| Total | 325 | 207 | 209 | 204 | 6 h 36 min |

Task by task against the Coder profile:

| Suite | Solved by both | Only here | Only by the Coder profile | By neither |
|---|---|---|---|---|
| Terminal-Bench | 25 | 3 | 1 | 11 |
| SWE-bench polyglot | 56 | 0 | 2 | 2 |
| Aider polyglot | 103 | 20 | 22 | 80 |

- The three Terminal-Bench tasks solved only here: `chess-best-move`, `code-from-image`,
  `db-wal-recovery`. Only by the Coder profile: `query-optimize`.
- The four SWE-bench polyglot tasks not solved, with their tests run: `babel__babel-15649`,
  `babel__babel-16130`, `matplotlib__matplotlib-20676`, `reactivex__rxjava-7597`.
- Aider by language, here / Coder profile / 2.35 bits: C++ 15 / 14 / 17, Go 22 / 22 / 21,
  Java 13 / 13 / 13, JavaScript 39 / 39 / 37, Python 14 / 16 / 13, Rust 20 / 21 / 18. Eleven C++
  tasks ended without a compiled result (Coder: 12); all runs count them as unsolved.
- The Java tasks: 13 of 47 in Aider on all three sides (10 of them the same tasks as the Coder
  profile's, 3 on each side only), and all 9 of SWE-bench polyglot on all three sides.
- Same keep set, same weights, another engine: the three suites show no difference that one run
  can resolve.

Model calls, from the bench app's relay:

| Suite | Calls (failed) | Median call speed, here / Coder / 2.35 bits | First token, median | Prompt tokens from the prefix cache | Output tokens, here / Coder |
|---|---|---|---|---|---|
| Terminal-Bench | 680 (0) | 110 / 66 / 165 tok/s | 0.24 s | 14.0 of 14.9 million | 3.89 / 1.75 million |
| SWE-bench polyglot | 2,129 (0) | 229 / 96 / 259 tok/s | 0.14 s | 73.7 of 76.2 million | 0.84 / 0.74 million |
| Aider polyglot | 752 (0) | 175 / 83 / 252 tok/s | 0.17 s | 0.26 of 1.32 million | 1.74 / 1.38 million |

Two Terminal-Bench answers and seven Aider answers stopped at the output limit. The engine ran
the five hours without a restart and without an error line in its log.

Against the 2.35-bit package, on the tasks both solved: a call is slower here, a task is not.

| Suite | Solved by both | Median time for a task, here / 2.35 bits | Median output tokens for a task, here / 2.35 bits |
|---|---|---|---|
| Terminal-Bench | 26 | 207 s / 179 s | 13,810 / 17,701 |
| SWE-bench polyglot | 45 | 222 s / 244 s | 11,115 / 12,135 |
| Aider polyglot | 88 | 96 s / 113 s | 1,007 / 920 |

The two runs were hours apart on a bench machine with other load, so differences of 20 to 30
seconds for a task are not a result.

The benchmark has no file in `benchmarks/`: a benchmark file states the compose file it ran from,
and this run had a runtime built from source and no compose file.

## Why a call is slower than on the 2.35-bit package

One user, four coding answers of 3,000 tokens on each package, one after the other on the same
GPUs, with the engine's own counters for drafting (`flare_speculative_*` in `GET /metrics`):

| | This package | All 384 experts at 2.35 bits |
|---|---|---|
| Output | 265 tok/s | 342 tok/s |
| Tokens for a round of drafting and checking | 3.64 | 4.14 |
| GPU time for a round | 13.6 ms | 12.0 ms |
| Drafts offered for a round | 4.4 | 5.2 |
| Drafts accepted | 60.3 % | 60.6 % |
| Accepted at depth 2, 3 and 4 | 68, 53 and 43 % | 73, 60 and 50 % |

The gap of 29 % is two halves of about 13 % each. A round takes longer, although it carries
fewer tokens. And a round yields fewer tokens: the drafter's second to fourth token is accepted
less often, so the adaptive drafting offers a fifth draft in 28 % of the rounds, against 70 %.
The drafter's heads are unchanged and were trained with the full model. The two packages ran on
different runtime versions (this one on the build's commit, the other on 0.7.5), so a part of
either half can come from the runtime.

## Long prompts

A fact hidden in a long text and asked for, temperature 0, five prompts of each length:

| Prompt tokens | Correct |
|---|---|
| 4,068 | 5 of 5 |
| 40,263 | 5 of 5 |
| 160,934 | 5 of 5 |
| 603,314 | 5 of 5 |

## CPU and host memory

`docker stats` and `nvidia-smi` every 6 s during the benchmark, 3,027 samples, 2,429 of them
under load. The run had 12 CPU cores and 40 GiB of memory as its limits.

| | |
|---|---|
| CPU under load | 5.69 cores at the median, 5.93 at the 95th percentile, 6.00 at the highest |
| Host memory | 17.35 GiB at the peak, 17.31 GiB at the median |
| Power of both GPUs under load | 643 W on average, 999 W at the highest |

Limits set from it: CPU 6 reserved and 9 at most, memory 18 GiB reserved and 22 GiB at most.
The engine maps no host memory beside the container's ("165.0 GiB GPU, 0.0 GiB host" at the
start), so `hardware.memory.host_bytes` is the 22 GiB.

## The compose file, started

`compose.yaml` (SHA-256 `a288bc40b94a2f7ae0d99dfb58030fb106ed6438322ccd306aaaa0464414b12c`), with
the published 0.8.1 image, with plain Docker Compose 5.8.1 on the same host, and a second file
for what a deploy decides: the weights volume bound read-only to the package's directory, and a
published port. The container runs under `container-files/seccomp-io-uring.json` (the kernel
reports seccomp mode 2, filtered), which Compose reads from beside the compose file.

| | |
|---|---|
| Start to serving | 16.2 s |
| KV cache | 13,806,208 tokens |
| nvidia-smi | 97,184 MiB on each GPU |
| Model name served | `deepseek-v4.1-flash-coder-flare` |
| A question with a known answer | correct, with thinking |
| A tool call | `get_weather` with `{"city": "Basel"}`, finish reason `tool_calls` |
| Host memory during the start, sampled every 2 s | 14.04 GiB while loading, 16.75 GiB when serving |
| Memory limit hit, container killed | no |

Speed on this start, streamed coding answers, thinking on:

| Requests at once | Output of all requests | One request, median | First token, median |
|---|---|---|---|
| 1 (four answers of 3,000 tokens) | 302 tok/s (262 to 317) | 302 tok/s | 0.06 s |
| 16 (16 answers of 4,000 tokens), first round | 1,078 tok/s | 80 tok/s | 1.44 s |
| 16, second round | 1,069 tok/s | 78 tok/s | 0.78 s |

Under 16 requests the container used 5.55 cores at the median and 5.86 at the highest, and
16.78 GiB of host memory.

The image has no `curl`, so the health check's command fails under plain Docker Compose; an
inference node probes the address itself. `GET /health` answers 200.

## What keeps it from an inference node

- **io_uring and locked memory.** The runtime reads the Engram table rows from disk with io_uring
  and registers its buffers as locked memory. `compose.yaml` asks for both as the compose subset
  allows it: `security_opt` names the published filter file that is Docker's default with the
  three io_uring calls allowed beside it (`spec/seccomp`), and `ulimits` lifts the locked-memory
  limit. An inference node runs these two fields from the platform release that reads them
  (https://github.com/onprem-ai/platform/issues/309), and the host must have
  `kernel.io_uring_disabled = 0`. The four test starts that show the need are in the journal of
  `deepseek-v4-1-flash-1214-trellismx-2-35bpw-flare`.
- **The package is not published.** `ai-deploy.yaml` names the model storage repository it is to
  be published under. The package exists once, on the host it was built on.
- **The signing key.** The package is signed with the builder's development key, which
  `compose.yaml` accepts by its fingerprint. A published package is signed anew with a key kept
  for that purpose; `container-files/publisher.json` and the fingerprint in `compose.yaml` change
  with it.

## Host check

As for the 2.35-bit package: the runtime refuses two GPUs on PCIe until six NVIDIA driver
settings of the host are set. The host was left as it is and the start uses
`--bypass-performance-check`.

## Next

- The coding benchmarks and the speed benchmark from `compose.yaml`, so the profile gets its
  benchmark files.
- Publish the package in model storage, signed with a lasting key.
- A German question with a request for a German answer was answered in English once; compare
  with the Coder profile.
