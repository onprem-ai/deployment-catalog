# Qwen3.8 27B (FP8, MTP, one H200)

[`Qwen/Qwen3.8-27B-FP8`](https://huggingface.co/Qwen/Qwen3.8-27B-FP8/tree/c3a462cc3d38cf351f3b26cbd763469eeb74ef81),
Qwen's official FP8 checkpoint of Alibaba's Qwen3.8-27B, on one H200 GPU with vLLM.

## The model

Alibaba's Qwen team made Qwen3.8-27B available on Hugging Face and ModelScope on
[2026-08-14](https://github.com/QwenLM/Qwen3.8/blob/main/README.md) under the Apache 2.0
license. It is a dense, natively multimodal model that understands images and video, and Alibaba
says it
[matches Qwen3.7-Plus, a mixture-of-experts model ten times its size](https://www.alibabacloud.com/blog/alibaba-unveils-qwen3-8-27b_603463)
on coding, professional work, research and long-horizon agentic tasks. Within two days of release
it was
[one of the five most-liked models on Hugging Face](https://www.alibabacloud.com/blog/alibaba-unveils-qwen3-8-27b_603463).
The [model card](https://huggingface.co/Qwen/Qwen3.8-27B) describes 64 layers mixing Gated
DeltaNet and gated attention, a native context of 262,144 tokens and a multi-token prediction
head trained with the model.

## License

Apache License 2.0, in `licenses/source-0-LICENSE.txt`.
