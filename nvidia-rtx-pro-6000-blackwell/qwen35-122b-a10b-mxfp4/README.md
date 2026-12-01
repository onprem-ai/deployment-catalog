# Qwen3.5 122B-A10B (MXFP4, one RTX PRO 6000 Blackwell)

The `Qwen3.5-122B-A10B-MXFP4_MOE` GGUF from
[`unsloth/Qwen3.5-122B-A10B-GGUF`](https://huggingface.co/unsloth/Qwen3.5-122B-A10B-GGUF),
Unsloth's quantization of Alibaba's
[`Qwen/Qwen3.5-122B-A10B`](https://huggingface.co/Qwen/Qwen3.5-122B-A10B/tree/dc4d348443bc740c68e2d77492492c11606384d5),
served from onprem-ai's mirror on one RTX PRO 6000 Blackwell GPU with llama.cpp.

## The model

Qwen3.5-122B-A10B comes from Alibaba's Qwen team, which published it on 2026-02-24
([Qwen's announcement](https://www.linkedin.com/feed/update/urn:li:activity:7432105033208516608))
as the largest of three open-weight medium models, next to Qwen3.5-35B-A3B and Qwen3.5-27B,
under the Apache 2.0 license
([VentureBeat](https://venturebeat.com/technology/alibabas-new-open-source-qwen3-5-medium-models-offer-sonnet-4-5-performance)).
It is a mixture-of-experts model with
[122B parameters in total and 10B active per token](https://huggingface.co/Qwen/Qwen3.5-122B-A10B),
mixing Gated DeltaNet linear-attention layers with gated attention, and it accepts text, images
and video. On most language and vision benchmarks reported at release it
[outperformed OpenAI's GPT-5-mini](https://www.deeplearning.ai/the-batch/alibabas-latest-flagship-models-are-open-weights-moe-performers-in-sizes-from-less-than-1b-parameters).

## License

Apache License 2.0, in `licenses/source-0-LICENSE.txt`.
