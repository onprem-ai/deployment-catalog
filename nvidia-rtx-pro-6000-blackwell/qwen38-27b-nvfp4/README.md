# Qwen3.8 27B (NVFP4, MTP, one RTX PRO 6000 Blackwell)

[`unsloth/Qwen3.8-27B-NVFP4`](https://huggingface.co/unsloth/Qwen3.8-27B-NVFP4), Unsloth's NVFP4
quantization of Alibaba's
[`Qwen/Qwen3.8-27B`](https://huggingface.co/Qwen/Qwen3.8-27B), served from onprem-ai's mirror on
one RTX PRO 6000 Blackwell GPU with vLLM.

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
