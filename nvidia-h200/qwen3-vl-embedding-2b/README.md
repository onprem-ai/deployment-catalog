# Qwen3 VL Embedding 2B (BF16, one H200)

[`Qwen/Qwen3-VL-Embedding-2B`](https://huggingface.co/Qwen/Qwen3-VL-Embedding-2B/tree/9f2f7e710d6d81056aa5c0a4f04764fec6bb7bda),
Alibaba's multimodal embedding model in its original 16-bit weights, on one H200 GPU with vLLM.

## The model

Alibaba's Qwen team (Tongyi Lab)
[released Qwen3-VL-Embedding as open source on 8 January 2026](https://www.ithome.com/0/911/694.htm),
together with a companion ranking model, both built on the Qwen3-VL vision-language model. The
embedding model [maps text, images, document images and video into one shared representation
space](https://arxiv.org/abs/2601.04720) for multimodal search, supports more than 30 languages and
lets the caller shorten the vector (Matryoshka Representation Learning). The
[technical report](https://arxiv.org/abs/2601.04720) puts the 8B model first on the MMEB-V2
benchmark at release, with 77.8; this 2B model scores
[73.2 on the same benchmark](https://github.com/QwenLM/Qwen3-VL-Embedding/).

## License

Apache License 2.0 (`licenses/source-0-LICENSE.txt`).
