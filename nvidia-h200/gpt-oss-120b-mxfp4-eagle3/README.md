# GPT OSS 120B (MXFP4, EAGLE3, FP8 KV, one H200)

OpenAI's
[`openai/gpt-oss-120b`](https://huggingface.co/openai/gpt-oss-120b/tree/b5c939de8f754692c1647ca79fbf85e8c1e70f8a)
in its native MXFP4 weights, with NVIDIA's EAGLE3 drafter
[`nvidia/gpt-oss-120b-Eagle3-v3`](https://huggingface.co/nvidia/gpt-oss-120b-Eagle3-v3/tree/975baaffe27cc031ba21ae370602735d8e3df052),
on one NVIDIA H200 GPU with vLLM.

## The model

gpt-oss-120b comes from OpenAI, released on 2025-08-05 together with the smaller gpt-oss-20b
under the Apache 2.0 license; OpenAI calls them its
[first open-weight language models since GPT-2](https://openai.com/index/introducing-gpt-oss/).
It is a mixture-of-experts reasoning model that, according to OpenAI, achieves near-parity with
OpenAI o4-mini on core reasoning benchmarks, performs strongly on tool use and function calling,
and lets the caller adjust its reasoning effort
([OpenAI's announcement](https://openai.com/index/introducing-gpt-oss/)). OpenAI worked with
early partners including AI Sweden, Orange and Snowflake, among other things on hosting the
models on-premises for data security
([OpenAI's announcement](https://openai.com/index/introducing-gpt-oss/)).

## License

The model: Apache License 2.0, `licenses/source-0-LICENSE.txt`. The EAGLE3 drafter: NVIDIA Open
Model License, `licenses/source-1-LICENSE.txt`.
