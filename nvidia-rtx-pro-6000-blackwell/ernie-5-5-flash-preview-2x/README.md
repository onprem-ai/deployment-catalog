# ERNIE 5.5 Flash Preview (FP4 experts, DSpark, 300K context, 2× GPU)

[`baidu/ERNIE-5.5-Flash-Preview`](https://huggingface.co/baidu/ERNIE-5.5-Flash-Preview) on two
RTX PRO 6000 Blackwell GPUs, tensor-parallel, with vLLM 0.32.0 and Baidu's
[vLLM-ERNIE](https://github.com/baidu/vLLM-ERNIE) plugin. The command is the "V2" configuration of
the community SM120 port
[`hyudryu/ERNIE-5.5-Flash-Preview-2-RTXPro6000`](https://github.com/hyudryu/ERNIE-5.5-Flash-Preview-2-RTXPro6000)
at `8c5b856`, with 4 DSpark draft tokens instead of 7 and 12 sequences instead of 8.

## The model

Baidu [introduced ERNIE 5.5 Flash Preview on 11 November 2026](https://ernie.baidu.com/release/ernie-5-5-flash-preview/)
as the first post-trained model on ERNIE 5.5 Flash Base, with 280B total parameters, 14B active,
built for coding, 3D modeling, knowledge work and content creation. The weights followed on
Hugging Face
[on 23 November 2026 under a plain Apache 2.0 license](https://www.orcarouter.ai/blog/ernie-5-5-flash-preview-weights-released),
which is more permissive than the base model's own license with its territory exclusions and
revenue threshold. Baidu's [model card](https://huggingface.co/baidu/ERNIE-5.5-Flash-Preview)
calls it an intermediate checkpoint from post-training that may still fall short in places.

## Does it fit

| Repository | Weights on disk | Two 96 GB GPUs |
|---|---|---|
| `ERNIE-5.5-Flash-Preview` (blockwise FP8, MXFP4 routed experts) | 165.9 GB (154.5 GiB) | yes: this profile |
| `ERNIE-5.5-Flash-Preview-FP8` | 301.9 GB | no |
| `ERNIE-5.5-Flash-Preview-BF16` | 599.6 GB | no |

The port's author reports 80.45 GiB of weights on each GPU, which leaves about 12.8 GiB per GPU
for activations, CUDA graphs and the KV cache. That is why the context per request is below the
model's 1,048,576 tokens:

| Port configuration | Tokens per request | KV pool | KV cache per GPU |
|---|---|---|---|
| Baseline (smallest patch) | 140,000 | 140,304 tokens | 5.83 GiB |
| V1 | 524,288 | 543,803 tokens | 7.82 GiB |
| V2 | 300,000 | 1,213,175 tokens | 9.02 GiB |
| **This profile** (V2's settings, sized by the engine booking) | **300,000** | **1,014,536 tokens** | **7.54 GiB** |

V2's pool is larger than one full-context request, but its author did not test a cap above
300,000 with that memory budget; the longest prompt run was 498K tokens (V1, 119 s to first
token, peak 97,027 of 97,887 MiB). The full context needs four GPUs; a four-GPU profile
exists only as an untested draft and is not part of this catalog.

## Measured (2 × RTX PRO 6000 Blackwell Server Edition, 2026-11-28)

| | One request | Plateau |
|---|---|---|
| Short prompts, long answers (`max-decode`) | 137 tokens per second | 572–618 at 12 to 32 requests |
| Mixed lengths (`mixed-load`) | 106 tokens per second | 358–413 at 12 to 32 requests |
| 8,192-token prompts (`max-prefill`) | 3,835 prefill tokens per second | 4,635–4,746 at 8 to 32 requests |

- No failed request in the benchmark (`benchmarks/2026-11-28-2010Z-llmperfbench.yaml`).
  `benchmarks/2026-11-27-0017Z-llmperfbench.yaml` is the earlier setting with the KV cache
  fixed at 9.02 GiB: the same throughput within a few percent, and 157 tokens per second for
  one request on real coding prompts (`coding-greedy`, not repeated).
- Ready 6.6 to 7.1 minutes after a deploy, with the weights in the page cache.
- Answers: 24 of 24 known answers, every reasoning mode, parallel tool calls and an answer
  from their results; a hidden code found in prompts of up to 243,702 tokens (64 s), and in
  four 216,416-token prompts sent at once.
- The same answer checks pass through the API gateway (hidden code at 208,790 prompt tokens).
- GPU memory: 79.66 GiB of weights, a 7.54 GiB KV cache (1,014,536 tokens, 3.38 requests of
  300,000 tokens) and 1.67 GiB of CUDA graphs per GPU, sized by the engine booking of
  92.6 GiB; peak 97,057 of 97,887 MiB. The profile books the whole GPU, and there is no room
  to spare: an idle GPU has 97,251 MiB free.

## Reported by the port's author (not measured by onprem-ai)

V2, two RTX PRO 6000 Blackwell held at 450 W, 1,024 output tokens, mean of three workloads:

| Requests at once | 1 | 2 | 4 | 8 |
|---|---|---|---|---|
| Decode, tokens per second (all requests) | 233 | 321 | 613 | 864 |

Prefill 5,000–6,700 tokens per second; 22 s to first token at 128K prompt tokens, 62 s at 289K.
The repository was two days old with no stars or issues when this profile was written
(2026-11-26): one person's report, not reproduced.

## Image

`onpremai/vllm-ernie55:0.32.0-ba322a5-sm120v2@sha256:f6977c10…`, on Docker Hub since 2026-11-27.
`runtime/Dockerfile` builds it from three pinned parts: the unmodified `vllm/vllm-openai:v0.32.0`
image, Baidu's plugin at `ba322a5` (Apache-2.0), and the port's four V2 files laid over the plugin
(`attention.py`, `moe.py`) and vLLM (`deep_gemm_moe.py`, `kv_cache_utils.py`).

- The stock plugin refuses to start on these GPUs: its attention runs on FlashMLA, which has
  SM90/SM100 kernels only. The port routes it to FlashInfer's SM120 sparse-MLA kernels.
- **The port's repository has no license file.** Its files are not in this catalog (the
  Dockerfile fetches them at build time); the pushed image contains them.

## Before this profile is more than a draft

1. Ask the SM120 port's author for a license, or replace the port when Baidu's plugin or vLLM
   supports these GPUs.
2. Measure the probe's noise, then try 3 and 5 draft tokens and 16 sequences.
3. A request cap up to about 520,000 tokens works with `--max-num-seqs 4` (one prompt, no
   benchmark); the model's full 1,048,576 tokens crashed the engine on these two GPUs
   (`journal/2026-11-27-tuning-and-benchmark.md`).

## Checker

No errors, no warnings, no hints (33 rules passed). The tokenizer's three Python files are
part of the image, not of the weights download.

## License

Apache License 2.0 for the weights (`licenses/source-0-LICENSE.txt`). Baidu's card says the
license covers the Preview weights only; ERNIE 5.5 Flash Base stays under its own agreement.
