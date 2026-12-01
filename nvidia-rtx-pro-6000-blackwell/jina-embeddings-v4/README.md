# Jina Embeddings v4 (one RTX PRO 6000 Blackwell)

[`jinaai/jina-embeddings-v4-vllm-retrieval`](https://huggingface.co/jinaai/jina-embeddings-v4-vllm-retrieval/tree/1c64a04189fcd31b44753fc8decbf3837766c52e),
Jina AI's build of `jina-embeddings-v4` with the retrieval adapter merged in for vLLM, on one
RTX PRO 6000 Blackwell GPU with vLLM.

## The model

Jina Embeddings v4 is a 3.8B-parameter universal embedding model for text and images, built on
Qwen2.5-VL-3B-Instruct, with single-vector and multi-vector (late-interaction) outputs and
particular strength on visually rich documents such as tables, charts and diagrams
([Jina AI's announcement](https://jina.ai/news/jina-embeddings-v4-universal-embeddings-for-multimodal-multilingual-retrieval/)).
Jina AI lists its release date as
[2025-06-24](https://jina.ai/models/jina-embeddings-v4/). In Jina's own evaluation it scored
66.49 on multilingual retrieval (MMTEB) against 59.27 for OpenAI's `text-embedding-3-large`
([announcement](https://jina.ai/news/jina-embeddings-v4-universal-embeddings-for-multimodal-multilingual-retrieval/)).
Jina AI is a Berlin company, [Jina AI GmbH](https://jina.ai/legal/), that
[Elastic acquired in October 2025](https://ir.elastic.co/News--Events/news/news-details/2025/Elastic-Completes-Acquisition-of-Jina-AI-a-Leader-in-Frontier-Models-for-Multimodal-and-Multilingual-Search/default.aspx).

## License

Qwen Research License Agreement, in `licenses/source-0-LICENSE.txt`.
