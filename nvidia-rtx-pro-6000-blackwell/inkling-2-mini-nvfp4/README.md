# Inkling 2 Mini (NVFP4, DSpark, FP8 KV cache, 512K context)

[`thinkingmachines/Inkling-2-Mini`](https://huggingface.co/thinkingmachines/Inkling-2-Mini) on
one RTX PRO 6000 Blackwell with vLLM, following
[vLLM's recipe](https://recipes.vllm.ai/thinkingmachines/Inkling-2-Mini), with an FP8 KV cache.

## Measured (1 × RTX PRO 6000 Blackwell Server Edition, 2026-11-27)

| | One request | Plateau |
|---|---|---|
| Real coding prompts (`coding-greedy`, probe) | 283–286 tokens per second | 2,106 at 32 requests (not the limit) |
| Short prompts, long answers (`max-decode`) | 211 tokens per second | 3,771–3,945 at 112–160 requests |
| Mixed lengths (`mixed-load`) | 122 tokens per second | 1,970–2,055 at 112–160 requests |
| 8,192-token prompts (`max-prefill`) | 5,465 prefill tokens per second | 19,692–20,801 at 24–40 requests |

- No failed request in the benchmark (`benchmarks/2026-11-27-0829Z-llmperfbench.yaml`, on a quiet
  host; an earlier run with the other GPU busy stopped at lower throughput).
- Ready 4.3 to 5.1 minutes after a deploy.
- Answers: image input, 24 of 24 known answers, parallel tool calls and an answer from their
  results, a hidden code found in a 445,508-token prompt (78 s). The same checks pass through
  the API gateway.
- GPU memory: 21.87 GiB of weights, a 55.45 GiB KV cache of 861,838 tokens; peak 87.90 GiB.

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

The publisher's card supports DGX Spark and Apple silicon with 32 GB or more, and says other
GPUs are possible with 32 GB or more of VRAM.

## Does it fit

Yes: 20.2 GB of weights on a 96 GB card, but not with the model's full context.

- With 84 GiB for the engine, the KV cache holds 861,838 tokens (FP8; 760,811 at the recipe's
  16-bit). One request of 1,048,576 tokens does not fit, so this profile caps a request at
  524,288 tokens: 1.64 requests of that size.
- FP8 gains 13 % here, not a factor of two: the engine's KV layout pads its layer groups.
- The full context needs a second GPU; that is untried.

## Image

`vllm/vllm-openai:nightly-5aea30579ad672c3c35be43112b7a1f7b293a09e`, the nightly of 2026-11-26,
pinned by its multi-arch digest. The recipe requires vLLM 0.35.0 or newer, which is not
released, and names the moving `nightly` tag. This build serves the model on this GPU (SM120)
with driver 595.112.07. Move to the 0.35.0 release image when it exists.

## Before this profile is more than a draft

1. Move to the vLLM 0.35.0 release image.
2. Try `--max-num-seqs`, and two GPUs for the full 1,048,576-token context.

Per-request reasoning effort: the checkpoint's chat template maps `none` to `max` onto an
effort value, but the recipe documents no request parameter for it.

## Checker

No errors, no warnings. Hint: `engine.gpu-memory-share-written`.

## License

Apache License 2.0 (`licenses/source-0-LICENSE.txt`; the repository carries no license file,
its card links apache.org). The publisher also names a
[Model Acceptable Use Policy](https://thinkingmachines.ai/model-acceptable-use-policy/).
