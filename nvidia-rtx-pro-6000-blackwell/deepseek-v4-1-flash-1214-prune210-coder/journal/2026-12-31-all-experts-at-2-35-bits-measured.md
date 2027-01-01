# 2026-12-31 All 384 experts at 2.35 bits, measured against this profile

`2026-12-30-idea-fewer-bits-for-rare-experts.md` asks whether fewer bits for the experts cost less
than leaving experts out. A published package answers the far end of that question: every expert
kept, each at 2, 3 or 4 bits, 2.35 bits on average. It was run on the same two RTX PRO 6000
Blackwell and the same graded coding benchmarks as this profile.

## What was compared

| | This profile | The 2.35-bit package |
|---|---|---|
| Weights | `deepseek-ai/DeepSeek-V4.1-Flash-1214`, experts at 4 bits (MXFP4) | [`local-inference-lab/DeepSeek-V4.1-Flash-1214-TrellisMX-2.35bpw-FLARE`](https://huggingface.co/local-inference-lab/DeepSeek-V4.1-Flash-1214-TrellisMX-2.35bpw-FLARE/tree/41a528b85c6770efbc7ac4ad46d53ba7a280fc6c), deployment `gb202-tp2` |
| Experts in each layer | 210 of 384 | 384 of 384 |
| Engine | SGLang | Flare, image `ghcr.io/local-inference-lab/flare:0.7.5-lil-dcp@sha256:ee4857382a787d81b6e8e21f258553b0a5de4b5c2bd52552bfaf0aac5bda21eb` |
| KV cache | 994,560 tokens | 11,141,120 tokens |
| Run | `benchmarks/2026-12-20-1815Z-agentbench-coding.yaml` | 2026-12-31, plain Docker, not from a deploy profile |

Both runs: bench app of `onprem-ai/model-benchmarks`, four agents, reasoning effort high,
temperature 1.0, top-p 0.95 sent, the same suites, agents and time limits. One run on each side.
Two things differ besides the weights and the engine: the package fixes top-p at 1 on the server,
and its start bypassed the runtime's host check, which costs it speed.

## Solved tasks

| Suite | This profile | The 2.35-bit package |
|---|---|---|
| Terminal-Bench (40) | 26 (65.0 %), 12 over the limit | 28 (70.0 %), 10 over the limit |
| SWE-bench polyglot (60) | 58 (96.7 %) | 57 (95.0 %) |
| Aider polyglot (225) | 125 (55.6 %) | 119 (52.9 %) |
| Total (325) | 209 | 204 |

| Suite | Solved by both | Only this profile | Only the package | By neither |
|---|---|---|---|---|
| Terminal-Bench | 25 | 1 | 3 | 11 |
| SWE-bench polyglot | 56 | 2 | 1 | 1 |
| Aider polyglot | 99 | 26 | 20 | 80 |

- In Aider, 46 tasks change sides, 26 one way and 20 the other. A difference of six is within what
  a second run of either side changes at temperature 1.0.
- The three Terminal-Bench tasks only the package solved (`code-from-image`, `path-tracing`,
  `path-tracing-reverse`) are tasks this profile ran out of time on. The package's engine is
  faster, so they say nothing about the answers.
- Aider by language, this profile / package: C++ 14 / 17, Go 22 / 21, Java 13 / 13,
  JavaScript 39 / 37, Python 16 / 13, Rust 21 / 18.

So: 2.35 bits on average for all experts and 4 bits for 210 of them solve the same share of these
tasks, as far as one run on each side can tell.

## Speed

From the bench app's relay, four agents:

| Suite | Median call speed, this profile | The 2.35-bit package | Wall time, this profile / package |
|---|---|---|---|
| Terminal-Bench | 66 tok/s | 165 tok/s | 1 h 56 min / 1 h 47 min |
| SWE-bench polyglot | 96 tok/s | 259 tok/s | 1 h 28 min / 1 h 16 min |
| Aider polyglot | 83 tok/s | 252 tok/s | 2 h 17 min / 2 h 20 min |

- The two engines differ in everything, so the speed is the engine's, not the bit width's.
- A call is two and a half to three times as fast, a suite at most 14 % shorter: an agent's task
  is also commands, builds and tests, and the package's model writes more in the two agent suites
  (1.5 times the output tokens in Terminal-Bench, 1.3 times in SWE-bench polyglot).
- This profile's Terminal-Bench run shared its replica with other runs for its first 25 minutes,
  which lowers its median there.

## What follows for this profile

- Leaving experts out is no longer the only way onto two GPUs, and not the one with the most KV
  cache: the package has eleven times the tokens.
- This profile's way keeps DeepSeek's own weights and runs on an inference node today. The
  package's runtime reads its tables with io_uring and locked memory, which a deploy profile's
  compose file cannot ask for.
- A mix (most-used experts at 4 bits, the rest at fewer) has less left to gain than the idea
  entry assumed: the far end already matches.
