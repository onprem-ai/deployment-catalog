# Inkling 2 Mini (NVFP4, DSpark, 16-bit KV cache, 1M context)

[`thinkingmachines/Inkling-2-Mini`](https://huggingface.co/thinkingmachines/Inkling-2-Mini) on
one H200 with vLLM, following
[vLLM's recipe](https://recipes.vllm.ai/thinkingmachines/Inkling-2-Mini), which lists the H200
as verified. The whole GPU is booked and a request may use the model's full context.

## This profile

| | |
|---|---|
| GPU memory booked | 139 GiB, 128 GiB of it for the engine |
| GPU memory at the benchmark's peak | 137.24 GiB |
| KV cache | 89.4 GiB, 1,780,727 tokens, 16-bit (BF16) |
| Tokens per request | 1,048,576 (1.70 such requests fit the KV cache) |
| Time to ready | 4.0 minutes with the weights and the image on the machine |
| CPU limit | 6 (1.5 used at the benchmark's peak) |
| Host memory limit | 20G (10.85 GiB used at the benchmark's peak) |

## The model

| | |
|---|---|
| Publisher | Thinking Machines Lab, released 2026-11-20, Apache 2.0 |
| Parameters | 26.4B total, 3.4B active (5.4B effective: the middle 12 of 24 layers run three times) |
| Input / output | text and images / text |
| Context | up to 1,048,576 tokens |
| Checkpoint | one 19.5 GB safetensors file, mixed NVFP4 and MXFP8, plus a 0.6 GB `mtp.safetensors` |
| Reasoning | always on; the minimum effort does not fully disable it |

Inkling 2 Mini comes from [Thinking Machines Lab, Mira Murati's startup](https://thenextweb.com/news/inkling-2-mini-thinking-machines-looped-open-weights-laptop),
and is [a looped transformer](https://thinkingmachines.ai/news/inkling-2-mini/): its middle layers
run three times for every token, so it can reason more while writing fewer tokens, and it is small
enough to run on a laptop. Artificial Analysis
[put it at 20 on its Intelligence Index, level with Qwen3.8 27B with about five times fewer active parameters](https://thenextweb.com/news/inkling-2-mini-thinking-machines-looped-open-weights-laptop).
The lab released it partly so that researchers can study whether looping makes a model's
chain of thought harder to monitor.

## Speed on one H200

`benchmarks/2026-11-29-1117Z-llmperfbench.yaml`: 55 minutes, no failed request at any of 45
levels.

| Workload | 1 request | Plateau | Best |
|---|---|---|---|
| `max-prefill/1.0.0` | 15,093 prefill tok/s | 16 | 28,243 prefill tok/s at 32 |
| `max-decode/1.1.0` | 299 decode tok/s, 3.3 ms per token | 112 | 5,434 decode tok/s at 128 |
| `mixed-load/1.1.0` | 250 decode tok/s | 192 | 2,966 decode tok/s at 256 |

The prompts of `max-decode` and `mixed-load` are random words, which the DSpark drafter
guesses less often than real text. On real coding prompts (the `coding-greedy/1.0.0` workload,
a probe of four levels) the same settings decode 381 tok/s for one request, 1,732 at 8, 4,382
at 32 and 7,657 at 128 requests in flight.

The checkpoint is NVFP4 and MXFP8, which the H200 does not compute natively.

## Settings that differ from the recipe

- **16-bit KV cache, named outright (`--kv-cache-dtype bfloat16`).** This vLLM build accepts an
  FP8 KV cache for this model only on GPUs of CUDA compute capability 12.x; on an H200 it
  stops at start.
- **CUDA graphs up to 2,048 tokens (`max_cudagraph_capture_size`).** With 7 draft tokens a
  decode step is 8 tokens for each request, and the engine's default on an H200 captures
  graphs up to 512 tokens, 64 requests. Above that the default lost a third of its
  throughput (`max-decode`: 4,082 decode tok/s at 64 requests in flight, 2,514 at 80); with
  2,048 tokens it keeps gaining (4,129 at 64, 4,736 at 80, 5,118 at 96).

DSpark keeps the recipe's 7 draft tokens: the engine accepts no other count for this
checkpoint.

## Image

`vllm/vllm-openai:nightly-5aea30579ad672c3c35be43112b7a1f7b293a09e`, the nightly of 2026-11-26,
pinned by its multi-arch digest. The recipe requires vLLM 0.35.0 or newer, which is not
released. It ran on driver 580.196.07.

## License

Apache License 2.0 (`licenses/source-0-LICENSE.txt`; the repository carries no license file,
its card links apache.org). The publisher also names a
[Model Acceptable Use Policy](https://thinkingmachines.ai/model-acceptable-use-policy/).
