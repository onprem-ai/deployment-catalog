# EmbeddingGemma 2 (BF16, 768d, one H200)

[`google/embeddinggemma-2`](https://huggingface.co/google/embeddinggemma-2/tree/f9972ac22e696a105c482202646979e33e4b5a1e),
Google DeepMind's multimodal embedding model in its published 16-bit weights, on a small part of
one H200 GPU with vLLM.

## The model

EmbeddingGemma 2 was [released by Google DeepMind on 6 October 2026](https://blog.google/innovation-and-ai/technology/developers-tools/embeddinggemma-2/)
under the Apache 2.0 license, built on the Gemma 4 architecture. Google CEO Sundar Pichai
[called it Google's first open, natively multimodal embedding model](https://timesofindia.indiatimes.com/technology/tech-news/google-ceo-sundar-pichai-announces-embeddinggemma-2-model-says-it-is-companys-first-open-natively-multimodal-embedding-model/articleshow/134755324.cms):
it maps text, code, images, video and audio into one shared 768-dimensional space, so one model
serves search and retrieval-augmented generation (RAG) across all of them. Google reports that it
[outperforms some specialist models more than twice its size](https://blog.google/innovation-and-ai/technology/developers-tools/embeddinggemma-2/),
and the [model card](https://huggingface.co/google/embeddinggemma-2) lists more than 100 languages.

## License

Apache License 2.0: `licenses/source-0-LICENSE.txt`.
