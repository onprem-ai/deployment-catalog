# Apertus v1.5 70B (FP8, FP8 KV cache, 65,536 tokens, one H200)

[`onprem-ai/Apertus-v1.5-70B-FP8`](https://huggingface.co/onprem-ai/Apertus-v1.5-70B-FP8/tree/70378c8df951c9f932e0a28f72e0148d868b5f6b),
onprem-ai's FP8 quantization of Swiss AI's `swiss-ai/Apertus-v1.5-70B`, on one H200 GPU with
vLLM, one replica on the GPU.

## This profile

| | |
|---|---|
| GPUs | 1× NVIDIA H200 |
| GPU memory booked | 131 GiB, 120 GiB of it for the engine |
| GPU memory at the benchmark's peak | 128.83 GiB, during `max-prefill` |
| KV cache | 43.92 GiB, 287,840 tokens, FP8 |
| Tokens per request | 65,536 (4.4 such requests fit the KV cache) |
| Requests at once | at most 128 (`--max-num-seqs`) |
| Prefill chunk | 16,384 tokens (`--max-num-batched-tokens`) |
| Prefix caching | on (`--enable-prefix-caching`) |
| Engine start | 167.88 s, 81.7 s of it compilation |
| CPU limit | 4 (at most 1.3 used in the tuning probe) |
| Host memory limit | 16G (at most 5.2 GiB used in the tuning probe) |

## The model

| | |
|---|---|
| Publisher | Swiss AI Initiative, weights [released 2026-07-24](https://www.apertus-ai.org/articles/2026-07-apertus-1-5/) |
| Parameters | 72.8B, dense |
| Input / output | text / text in this profile's capabilities; the engine accepts up to 2 images per prompt and no audio (`--limit-mm-per-prompt`) |
| Context | the model up to 262,144 tokens; this profile 65,536 |
| Checkpoint | 78,383,153,152 bytes on disk, revision `70378c8d`: the layers' linear projections in FP8 (dynamic); the vision and audio tokenizers as separate safetensors files; 70.75 GiB in GPU memory |
| Reasoning | switched per request with `chat_template_kwargs: {"enable_thinking": ...}`; the `apertus` reasoning parser separates it |
| Tool use | `apertus` tool parser; one call per turn, no parallel tool calls |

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

Yes, with room. 70.75 GiB of weights and 14.16 GiB of other runtime memory (CUDA graphs,
activations, the encoders' buffers) leave 43.92 GiB for the KV cache: 287,840 tokens, 4.4
requests of the full 65,536. At 128 requests in the tuning probe the KV cache was a third full.
The replica's peak, 128.83 GiB, came in `max-prefill` and was 0.8 GiB above the 128 GiB first
booked, so the booking is now 131 GiB.

## Speed on one H200

`benchmarks/2026-11-13-0934Z-llmperfbench.yaml`: no failed request at any level.

| Workload | 1 request | Plateau | Best |
|---|---|---|---|
| `max-prefill/1.0.0` | 2,816 prefill tok/s | 16 | 6,128 prefill tok/s at 32 |
| `max-decode/1.0.0` | 44 decode tok/s, 22.7 ms per token | none up to 128 | 3,059 decode tok/s at 128 |
| `mixed-load/1.0.0` | 42 decode tok/s | none up to 128 | 873 decode tok/s at 128 |

The median first token comes within 0.71 s up to 128 requests in flight in `mixed-load` and
within 1.31 s up to 32 in `max-decode` (3.27 s at 128). `max-decode` and `mixed-load` were still
growing at 128, the most requests the profile admits.

## Settings that differ from the recipe

The recipe is the vLLM command on Swiss AI's
[model card](https://huggingface.co/swiss-ai/Apertus-v1.5-70B).

- **One GPU and onprem-ai's FP8 checkpoint.** The recipe serves the 16-bit weights with tensor
  parallel 4. FP8 runs natively on Hopper.
- **65,536 tokens of context, where the recipe sets 262,144.**
- **An FP8 KV cache (`--kv-cache-dtype fp8_e4m3`).**
- **Reasoning parser and tool parser together.** The recipe leaves the tool flags out when
  thinking is on, as tool calling is not supported in thinking mode. Here thinking is a switch in
  each request.
- **The chat template from the checkpoint (`--chat-template`).**
- **At most 2 images per prompt and no audio (`--limit-mm-per-prompt`).**
- **An engine booking of 120 GiB (`--gpu-memory-utilization 0.8584`),** where the recipe gives
  the engine 0.8 of each GPU.
- **A prefill chunk of 16,384 tokens and prefix caching named outright.**

## How we deployed it

On 2026-11-13 we copied the catalog's FP8 profile for one RTX PRO 6000 Blackwell to one H200.
That profile used a mirror of onprem-ai's FP8 weights without a pinned revision, 32,768 tokens of
context, 4,096 batched tokens and `--enforce-eager`, which it needed to fit 91 GiB. For the H200
the weights come from their published repository at a pinned revision. Swiss AI's image stayed:
vLLM v0.33.0 does not know the `Apertus1p5ForConditionalGeneration` architecture, and Swiss AI's
build includes compute capability 9.0.

With the larger GPU we removed `--enforce-eager` so CUDA graphs speed up decoding, raised the
context to 65,536 tokens and the prefill chunk to 16,384, and booked 120 GiB for the engine. One
probe round gave 44 tokens/s for one request and 2,782 at 128. At 128 requests the KV cache was
a third full and the first token took 4.5 s: the GPU's compute was the limit, so more sequences
or a larger booking would add nothing, and we stopped after that round. Apertus has no published
drafter, so there is no speculative decoding.

The answer checks went through the API gateway. A prime count was right with thinking off and on.
A train timetable question was wrong with thinking off (285 instead of 205 minutes); with thinking
on the model reached 205 but wrote its working into the answer. Tool use worked one call per
turn, an image question was right and `/v1/messages` answered. The full benchmark then peaked at
128.83 GiB, 0.8 GiB above the 128 GiB booking, which was raised to 131 GiB.

## Image

`ghcr.io/swiss-ai/vllm_apertus_1.5_release:latest-amd64`, Swiss AI's vLLM image for Apertus 1.5,
the image the model card names, pinned by its digest. It is used unchanged. The RTX PRO 6000
NVFP4 profile's image patches one file of this image, because the `apertus` reasoning parser can
let a streamed tool call leak into the content when the model calls a tool without reasoning
first; this profile does not carry that patch.

## License

Apache License 2.0 (`licenses/source-0-LICENSE.txt`), the license of Swiss AI's weights and of
this quantization: use, change and redistribution, commercial use included, as long as the
license and notices travel with the weights.
