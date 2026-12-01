# Qwen3 Coder Next (Q6_K_XL, one RTX PRO 6000 Blackwell)

The `UD-Q6_K_XL` GGUF files from
[`unsloth/Qwen3-Coder-Next-GGUF`](https://huggingface.co/unsloth/Qwen3-Coder-Next-GGUF),
Unsloth's quantization of Alibaba's
[`Qwen/Qwen3-Coder-Next`](https://huggingface.co/Qwen/Qwen3-Coder-Next), on one RTX PRO 6000
Blackwell GPU with llama.cpp.

## The model

Alibaba's Qwen team released Qwen3-Coder-Next
[on 3 February 2026 under Apache 2.0](https://venturebeat.com/technology/qwen3-coder-next-offers-vibe-coders-a-powerful-open-source-ultra-sparse),
as [an open-weight model designed specifically for coding agents and local development](https://qwen.ai/blog?id=qwen3-coder-next).
It builds on Qwen3-Next-80B-A3B-Base, a hybrid of Gated DeltaNet and attention layers with
mixture-of-experts, and [activates 3 billion of its 80 billion parameters](https://huggingface.co/Qwen/Qwen3-Coder-Next)
for each token. Qwen trained it on about 800,000 verifiable software tasks in executable
environments and reports [over 70% on SWE-Bench Verified](https://arxiv.org/html/2603.00729v1)
(70.6% with SWE-Agent, 71.3% with OpenHands), and SWE-Bench Pro results
[comparable to models with 10 to 20 times more active parameters](https://qwen.ai/blog?id=qwen3-coder-next).

## License

Apache License 2.0 (`licenses/source-0-LICENSE.txt`).
