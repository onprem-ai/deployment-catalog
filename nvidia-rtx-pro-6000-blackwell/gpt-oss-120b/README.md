# GPT OSS 120B (vLLM, one RTX PRO 6000 Blackwell)

OpenAI's
[`openai/gpt-oss-120b`](https://huggingface.co/openai/gpt-oss-120b/tree/b5c939de8f754692c1647ca79fbf85e8c1e70f8a)
in its original weights, on one NVIDIA RTX PRO 6000 Blackwell GPU with vLLM.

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

Apache License 2.0: `licenses/source-0-LICENSE.txt`.
