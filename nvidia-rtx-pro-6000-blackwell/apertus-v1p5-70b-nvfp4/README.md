# Apertus v1.5 70B (NVFP4 and FP8 weights, FP8 KV cache, 229,376 tokens, one RTX PRO 6000)

[`onprem-ai/Apertus-v1.5-70B-NVFP4`](https://huggingface.co/onprem-ai/Apertus-v1.5-70B-NVFP4), onprem-ai's
quantization of Swiss AI's `swiss-ai/Apertus-v1.5-70B`, on one RTX PRO 6000 Blackwell GPU with
vLLM, one replica on the GPU.

## This profile

| | |
|---|---|
| GPUs | 1× NVIDIA RTX PRO 6000 Blackwell Server Edition (96 GiB) |
| GPU memory booked | 91 GiB, 88 GiB of it for the engine |
| GPU memory at the benchmark's peak | 90.53 GiB |
| KV cache | 39.28 GiB, 257,424 tokens, FP8 |
| Tokens per request | 229,376 (1.1 such requests fit the KV cache) |
| Requests at once | at most 128 (`--max-num-seqs`) |
| Prefill chunk | 4,096 tokens (`--max-num-batched-tokens`) |
| Prefix caching | on (`--enable-prefix-caching`) |
| CPU limit | 4 |
| Host memory limit | 16G (3.9 GiB used at the benchmark's peak) |

## The model

| | |
|---|---|
| Publisher | Swiss AI Initiative, released 2026-07-24 |
| Parameters | 72.8B, dense |
| Layers | 80, each with attention and a non-gated MLP (xIELU activation, no `gate_proj`) |
| Input / output | text / text in this profile's capabilities; the engine accepts up to 2 images per prompt and no audio (`--limit-mm-per-prompt`) |
| Context | the model up to 262,144 tokens; this profile 229,376 |
| Checkpoint | 48 GiB: MLP weights (`up_proj`, `down_proj`) in NVFP4 with 16-bit activations, attention projections in FP8 (dynamic), embeddings and the output head in 16-bit; the Emu3.5 vision tokenizer and the WavTokenizer audio tokenizer as separate safetensors files |
| Reasoning | switched per request with `chat_template_kwargs: {"enable_thinking": ...}`; the `apertus` reasoning parser separates it |
| Tool use | `apertus` tool parser; one call per turn, parallel tool calls are not reliable |

Apertus was first released on 2 September 2025 by
[EPFL, ETH Zurich and the Swiss National Supercomputing Centre (CSCS)](https://ethz.ch/en/news-and-events/eth-news/news/2025/09/press-release-apertus-a-fully-open-transparent-multilingual-language-model.html)
as part of the Swiss AI Initiative, as a fully open model: weights, training data, training code
and intermediate checkpoints are all published. That first release was
[trained on 15 trillion tokens across more than 1,000 languages, 40% of the data non-English](https://ethz.ch/en/news-and-events/eth-news/news/2025/09/press-release-apertus-a-fully-open-transparent-multilingual-language-model.html),
including Swiss German and Romansh. It is trained on the Alps supercomputer at CSCS in Lugano,
and ETH Zurich, EPFL and CSCS call it
[one of the world's largest fully open language models](https://ai.ethz.ch/news-and-events/ai-center-news/2026/07/apertus-15-building-the-next-generation-of-open-ai-infrastructure.html).
Version 1.5 is a
[continued pretraining of 1.0 with 2 trillion more tokens for the 70B model](https://www.apertus-ai.org/articles/2026-07-apertus-1-5/),
adding image and audio understanding, an optional thinking mode, a context of 262,144 tokens and
better tool use; the [model card](https://huggingface.co/swiss-ai/Apertus-v1.5-70B) states that
the training data is fully open. Images and audio enter the model
[as discrete tokens in the same sequence as text](https://www.apertus-ai.org/articles/2026-07-apertus-1-5/),
so the transformer itself is unchanged from 1.0.

## Does it fit

Yes. 47.92 GiB of weights, 0.74 GiB of CUDA graphs and 2.59 GiB of other runtime memory leave
39.28 GiB for the KV cache: 257,424 tokens, 1.1 requests of the full 229,376. The replica's peak
was 90.53 GiB against the 91 GiB booking. The model's full 262,144 tokens do not fit on this card:
they need about 40 GiB of KV cache (journal 2026-07-07). The answer checks of 2026-11-13 included
a hidden number at 7,100, 29,780, 120,524 and 184,148 prompt tokens; the journal counts 21 of 24
checks right.

## Speed on one RTX PRO 6000

`benchmarks/2026-11-13-1956Z-llmperfbench.yaml`: no failed request at any level.

| Workload | 1 request | Plateau | Best |
|---|---|---|---|
| `max-prefill/1.0.0` | 1,336 prefill tok/s | 12 | 2,086 prefill tok/s at 32 |
| `max-decode/1.1.0` | 29 decode tok/s, 34.5 ms per token | 64 | 1,163 decode tok/s at 64 |
| `mixed-load/1.1.0` | 26 decode tok/s | 64 | 301 decode tok/s at 96 |

The median first token comes within 1.06 s up to 64 requests in flight in `mixed-load` and within
1.47 s up to 12 in `max-decode`. A dense 70B model on one GPU is bound by memory bandwidth: the
time per token stays near 34.5 ms up to 16 requests (36.4 ms), so throughput grows almost
linearly with the requests.

Against an FP8 copy of the same weights on the same card (journal 2026-08-03, another benchmark
tool, 16,384 tokens of context): 29.7 against 19.5 decode tok/s for one request, 397.7 against
393.1 at 64 requests, and 2,605 against 2,855 prefill tok/s for one request.

## Settings that differ from the recipe

The recipe is the vLLM command on Swiss AI's
[model card](https://huggingface.co/swiss-ai/Apertus-v1.5-70B).

- **One GPU and onprem-ai's NVFP4 checkpoint.** The recipe serves the 16-bit weights with tensor
  parallel 4.
- **229,376 tokens of context, where the recipe sets 262,144.** The full context needs about
  40 GiB of KV cache; at most about 36.5 GiB are left on this card (journal 2026-07-07).
- **An FP8 KV cache (`--kv-cache-dtype fp8_e4m3`).** It doubled the KV tokens against a 16-bit
  cache (207,760 against 103,872 at the same booking); a French translation came back token for
  token the same.
- **Reasoning parser and tool parser together.** The recipe leaves the tool flags out when
  thinking is on, as tool calling is not supported in thinking mode. Here thinking is a switch in
  each request.
- **The chat template from the checkpoint (`--chat-template`)** with onprem-ai's fixes: string
  concatenation that does not crash on dict arguments or defaults, assistant content sent as a
  list, and assistant messages with tool calls and no content.
- **At most 2 images per prompt and no audio (`--limit-mm-per-prompt`).** Audio was never tested
  end to end.
- **An engine booking of 88 GiB,** where the recipe gives the engine 0.8 of each GPU. The deploy
  writes vLLM's share from it (0.9265), in place of the 0.95 in `compose.yaml`.
- **A prefill chunk of 4,096 tokens and prefix caching named outright.**

## How we deployed it

On 2026-07-07 we started from Swiss AI's prerelease weights. An FP8 copy (71.9 GiB) left about
9 GiB for the KV cache on this card, so we put the MLP weights in NVFP4 and attention in FP8. The
first attempt, llm-compressor's `oneshot` with disk offload, failed on an assertion in its offload
converter, and the supported way, the whole model in RAM, needed about 146 GB on a node with
64 GB. Two passes of
`model_free_ptq` worked after two fixes: llm-compressor assumes a `gate_proj` that Apertus does
not have, so its fused scale mappings were cleared, and the merged quantization config was
rewritten so vLLM reads attention as FP8. The result, 49.0 GiB, decoded 29.7 tokens/s against
20.2 for FP8, with every gsm8k and MMLU difference within its standard error. An FP8 KV cache
made 229,376 tokens fit.

From 2026-07-08 to 2026-07-10 the work moved to serving: five patches to a multimodal vLLM
branch, an image size header written in pixels instead of tokens that put every shape at the
top, chat template crashes on dict arguments, and a missing stop token (72) that let generation
run past every tool call. On 2026-07-08 the prerelease also invented tool sessions under a long
agent prompt with worked examples. On 2026-07-13 the weights were quantized again from the
release candidate, which shipped the stop token fix.

On 2026-08-01 the official release was quantized with the same recipe to 48 GiB; MMLU scored
0.7126 against 0.7205 for an FP8 copy. On 2026-08-03 the capability suite passed 9 of 11:
parallel tool calls and a tool call driven by an image failed. The image moved to Swiss AI's
build with one patched file. The full benchmark on 2026-11-13 changed only the engine booking.

## Image

`onpremai/vllm-apertus-swissai-patched:2026-08-07-2`, pinned by its digest: Swiss AI's vLLM image
for Apertus 1.5 (`ghcr.io/swiss-ai/vllm_apertus_1.5_release`) with one file replaced. The
`apertus` reasoning parser did not end its reasoning phase in streaming mode when the model called
a tool without reasoning first, so the raw `<|tools_prefix|>` text reached the client's content.
The build is in `runtime/Dockerfile`, the patched file in `runtime/patches/`.

## License

Apache License 2.0 (`licenses/source-0-LICENSE.txt`), the license of Swiss AI's weights and of
this quantization: use, change and redistribution, commercial use included, as long as the
license and notices travel with the weights.
