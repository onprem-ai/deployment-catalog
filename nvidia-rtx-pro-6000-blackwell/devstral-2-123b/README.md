# Devstral 2 123B (one RTX PRO 6000 Blackwell)

`Devstral-2-123B-Instruct-2512-Q4_K_M` from
[`unsloth/Devstral-2-123B-Instruct-2512-GGUF`](https://huggingface.co/unsloth/Devstral-2-123B-Instruct-2512-GGUF),
a GGUF quantization of Mistral AI's
[`mistralai/Devstral-2-123B-Instruct-2512`](https://huggingface.co/mistralai/Devstral-2-123B-Instruct-2512),
on one RTX PRO 6000 Blackwell GPU with llama.cpp.

## The model

Mistral AI
[released Devstral 2 on 2025-12-09](https://mistral.ai/news/devstral-2-vibe-cli/), a
123B-parameter dense model for coding agents, together with the smaller Devstral Small 2 and
Mistral Vibe, an open-source command-line coding agent. Mistral reports 72.2% on SWE-bench
Verified, which [Ars Technica](https://arstechnica.com/ai/2025/12/mistral-bets-big-on-vibe-coding-with-new-autonomous-software-engineering-agent/)
places among the top-performing open-weights models; in Mistral's own human evaluation it was
preferred over DeepSeek V3.2 but not over Claude Sonnet 4.5
([Mistral](https://mistral.ai/news/devstral-2-vibe-cli/)).

## License

Mistral's Modified MIT License (`licenses/source-0-LICENSE.txt`). It grants no rights to a
company whose global monthly revenue exceeded $20 million in the preceding month; such companies
need a commercial license from Mistral AI.
