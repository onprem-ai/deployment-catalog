# Nomic Embed v2 (GGUF Q8_0, embeddings, one RTX PRO 6000 Blackwell)

[`nomic-ai/nomic-embed-text-v2-moe-GGUF`](https://huggingface.co/nomic-ai/nomic-embed-text-v2-moe-GGUF/tree/ffbcf4c99e5d617dda10ec8c0e9f75754b0cbb80),
Nomic AI's own GGUF of `nomic-embed-text-v2-moe`, the Q8_0 file,
on one NVIDIA RTX PRO 6000 Blackwell GPU with llama.cpp. It returns embeddings only, no chat.

## The model

Nomic Embed Text V2 (`nomic-embed-text-v2-moe`) comes from Nomic AI and was presented in the paper
[Training Sparse Mixture Of Experts Text Embedding Models](https://arxiv.org/abs/2502.07972),
dated 2025-02-11, and
[announced by Nomic](https://www.linkedin.com/posts/nomic-ai_announcing-nomic-embed-text-v2-our-new-multilingual-activity-7295488265300660224-KTqK)
the next day. The paper calls it the first general-purpose mixture-of-experts text embedding
model; it is trained on 1.6 billion text pairs, supports about 100 languages, and its weights,
code and training data are all released under Apache 2.0
([model card](https://huggingface.co/nomic-ai/nomic-embed-text-v2-moe)). It is meant for
multilingual retrieval, for example in retrieval-augmented generation
([paper](https://arxiv.org/abs/2502.07972)); Simon Willison called it
[the first embedding model he had seen to use a mixture of experts](https://simonwillison.net/2025/Feb/12/nomic-embed-text-v2/).

## License

Apache License 2.0: `licenses/source-0-LICENSE.txt`.
