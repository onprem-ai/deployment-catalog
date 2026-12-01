# Qwen3.8 Flash Next (NVIDIA FP4, 1M context, MTP, 2× RTX PRO 6000 Blackwell)

[`nvidia/Qwen3.8-Flash-Next-FP4-Local`](https://huggingface.co/nvidia/Qwen3.8-Flash-Next-FP4-Local/tree/b9ce18a6887e18c089fdea8509a33e63429a3300),
NVIDIA's FP4 checkpoint of Alibaba's `Qwen/Qwen3.8-Flash-Next`, across two RTX PRO 6000
Blackwell GPUs with vLLM.

## The model

Alibaba's Qwen team released Qwen3.8-Flash-Next on 26 August 2026 as
[an open-weight preview of the architecture it plans to use for Qwen4](https://thenextweb.com/news/qwen38-flash-next-qwen4-architecture-open-licence-ai-act).
The [model card](https://huggingface.co/Qwen/Qwen3.8-Flash-Next) lists 125B parameters with 6B
active per token, plus 51B of n-gram embedding tables and a 4B MTP layer, a vision encoder, and a
context of 262,144 tokens natively, extensible to about one million. According to the
[technical report](https://arxiv.org/abs/2608.30320v1), the base model leads its 397B-parameter
predecessor on 8 of 14 pre-training benchmarks and trails it on the rest by at most 2.6 points, with
a third of the active parameters and about a ninth of the training compute. NVIDIA published
[the FP4 checkpoint used here](https://huggingface.co/nvidia/Qwen3.8-Flash-Next-FP4-Local) on 5
October 2026; the base model is under the Qwen Community License 1.0.

## License

The NVIDIA Open Model Agreement (`licenses/source-1-NVIDIA-Open-Model-Agreement.txt`) for the
checkpoint; the base model is under the Qwen Community License 1.0
(`licenses/source-0-LICENSE.txt`).
