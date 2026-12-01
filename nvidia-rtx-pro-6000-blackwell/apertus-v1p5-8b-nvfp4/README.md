# Apertus v1.5 8B (NVFP4, one RTX PRO 6000 Blackwell)

[`onprem-ai/Apertus-v1.5-8B-NVFP4`](https://huggingface.co/onprem-ai/Apertus-v1.5-8B-NVFP4/tree/ac39f47d3672b4e10be215dd47b7ace4f0c290db),
onprem-ai's NVFP4 quantization of Swiss AI's Apertus v1.5 8B, on one RTX PRO 6000 Blackwell GPU
with vLLM.

## The model

Apertus was first released on 2 September 2025 by
[EPFL, ETH Zurich and the Swiss National Supercomputing Centre (CSCS)](https://ethz.ch/en/news-and-events/eth-news/news/2025/09/press-release-apertus-a-fully-open-transparent-multilingual-language-model.html),
who call it Switzerland's first large-scale, open, multilingual language model; its
architecture, weights, training data and methods are all openly accessible. Version 1.5 extends
the 8B and 70B models with image understanding, an optional thinking mode, a context four times
longer and better tool use, and its
[weights were released on Hugging Face on 2026-07-24](https://www.apertus-ai.org/articles/2026-07-apertus-1-5/)
under the Apache 2.0 license. The 8B model is a
[continued pretraining of Apertus 1.0 with 4 trillion more tokens](https://huggingface.co/swiss-ai/Apertus-v1.5-8B),
and Swiss AI reports that it outperforms similarly sized open-weight models on instruction
following and multilingual tasks
([Swiss AI](https://www.apertus-ai.org/articles/2026-07-apertus-1-5/)).

## License

Apache License 2.0 (`licenses/source-0-LICENSE.txt`), the license of Swiss AI's weights and of
this quantization.
