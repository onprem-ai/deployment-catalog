# DeepSeek V4 Flash (DSpark, two RTX PRO 6000 Blackwell)

[`deepseek-ai/DeepSeek-V4-Flash-DSpark`](https://huggingface.co/deepseek-ai/DeepSeek-V4-Flash-DSpark/tree/62af8fffb2f7030cac4de2f0169f5b8d1101b646),
DeepSeek's preview checkpoint of V4 Flash with its DSpark speculative decoding module attached, on
two RTX PRO 6000 Blackwell GPUs with vLLM.

## The model

DeepSeek released the V4 preview with open weights on 2026-04-24: V4-Pro with 1.6T parameters and
V4-Flash with 284B parameters, 13B of them active per token, both with a one-million-token
context. DeepSeek calls Flash
["your fast, efficient, and economical choice"](https://www.deepseek.com/en/news/v4-preview/),
with reasoning that "closely approaches V4-Pro". On 2026-06-27 DeepSeek published
[DSpark checkpoints that add a draft module to the unchanged preview weights](https://www.marktechpost.com/2026/06/27/deepseek-releases-dspark-a-speculative-decoding-framework-that-accelerates-deepseek-v4-per-user-generation-60-85-over-mtp-1/);
the [model card](https://huggingface.co/deepseek-ai/DeepSeek-V4-Flash-DSpark) states that it is
not a new model but the same checkpoint with that module.

## License

MIT License (`licenses/source-0-LICENSE.txt`), copyright DeepSeek.
