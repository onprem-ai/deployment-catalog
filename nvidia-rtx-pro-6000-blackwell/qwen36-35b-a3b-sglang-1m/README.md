# Qwen3.6 35B-A3B (1M context, MTP, one RTX PRO 6000 Blackwell)

[`RedHatAI/Qwen3.6-35B-A3B-NVFP4`](https://huggingface.co/RedHatAI/Qwen3.6-35B-A3B-NVFP4),
RedHatAI's NVFP4 quantization of Alibaba's
[`Qwen/Qwen3.6-35B-A3B`](https://huggingface.co/Qwen/Qwen3.6-35B-A3B/tree/995ad96eacd98c81ed38be0c5b274b04031597b0),
on one NVIDIA RTX PRO 6000 Blackwell GPU with SGLang, its context extended to 1M tokens, with
MTP speculative decoding.

## The model

Qwen3.6-35B-A3B comes from Alibaba's Qwen team, which put it on Hugging Face and ModelScope on
2026-04-16 as the first open-weight model of the Qwen3.6 generation
([Qwen's GitHub README](https://github.com/QwenLM/Qwen3.6),
[Qwen on LinkedIn](https://www.linkedin.com/posts/qwen_meet-qwen36-35b-a3bnow-open-source-activity-7450542497833066496-ISDm));
Alibaba Cloud's announcement followed on 2026-04-17. It is a sparse mixture of experts that
activates 3 billion of its 35 billion parameters per token, with a vision encoder for image
input, under the Apache 2.0 license
([model card](https://huggingface.co/Qwen/Qwen3.6-35B-A3B)). In
[Alibaba's own benchmarks](https://www.alibabacloud.com/blog/qwen3-6-35b-a3b-thinking-open-weights-uncompromised-agentic-coding_603043)
it surpasses its predecessor Qwen3.5-35B-A3B by a wide margin at agentic coding and rivals much
larger dense models such as Qwen3.5-27B and Gemma 4 31B: 73.4 on SWE-bench Verified against
52.0 for Gemma 4 31B.

## License

Apache License 2.0: `licenses/source-0-LICENSE.txt`.
