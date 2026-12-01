# Jina v5 Text Small (embeddings, one RTX PRO 6000 Blackwell)

[`jinaai/jina-embeddings-v5-text-small-retrieval`](https://huggingface.co/jinaai/jina-embeddings-v5-text-small-retrieval/tree/6856e76bb72982e58de0620458a4e8b3614da340),
Jina AI's jina-embeddings-v5-text-small with its retrieval adapter merged in, on one RTX PRO 6000
Blackwell GPU. Queries take the prefix `Query:` and documents the prefix `Document:`.

## The model

jina-embeddings-v5-text-small is
[the fifth generation of Jina AI's multilingual embedding models, released on 2026-02-18](https://huggingface.co/jinaai/jina-embeddings-v5-text-small),
with 677M parameters on a Qwen3-0.6B-Base backbone, trained by distilling Qwen3-Embedding-4B and
adding task-specific contrastive training. Jina AI reports that, according to the MTEB
leaderboard on 2026-02-21, it was
[the strongest embedding model under 1B parameters on MTEB Multilingual v2](https://jina.ai/news/jina-embeddings-v5-text-distilling-4b-quality-into-sub-1b-multilingual-embeddings/),
and that it
[matches jina-embeddings-v4 (3.8B) on retrieval while being 5.6 times smaller](https://jina.ai/news/jina-embeddings-v5-text-distilling-4b-quality-into-sub-1b-multilingual-embeddings/).
It supports 119+ languages, inputs of up to 32K tokens and Matryoshka truncation of its
embeddings ([model card](https://huggingface.co/jinaai/jina-embeddings-v5-text-small)).

## License

Creative Commons Attribution-NonCommercial 4.0 (`licenses/source-0-LICENSE.txt`): no commercial
use without a separate license from Jina AI.
