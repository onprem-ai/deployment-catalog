# DeepSeek V4.1 Flash 1214 Coder (pruned 210/384 experts, disk Engram, 2× RTX PRO 6000 Blackwell)

DeepSeek's [`deepseek-ai/DeepSeek-V4.1-Flash-1214`](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1214/tree/1589ebaad349c28fa53ee02584ff0b48c1728522),
with its routed experts pruned at load time to 210 of 384 per layer for coding, across two RTX
PRO 6000 Blackwell GPUs with SGLang, the Engram tables read from local disk.

**A draft from `deepseek-v4-1-flash-1017-prune210-coder`** (`main` of this repository): the same loader, engine
settings and ranking method, DeepSeek's 1214 checkpoint, and a keep set (`container-files/keep210-coder.json`)
ranked on 1214's own routing: two thirds the 1017 coding corpora, one third the agentic coding benchmarks
(Terminal-Bench, SWE-bench polyglot, Aider), with every layer keeping at least 95 % of the best possible reasoning
share and 92 % of the best possible agentic share (`journal/2026-12-19-agentic-keep-set.md`). Measured on two
GPUs: Terminal-Bench 30 of 40, SWE-bench polyglot 50 of 60 (the set without agentic share: 29 and 39), GSM8K
96.4 % (first 250, thinking), HumanEval 96.3 %, tool calls 8 of 8, needle 10 of 12.

## The model

DeepSeek released V4.1 Flash on 2026-09-10 with open weights, retired its flagship V4-Pro for it and
[sent every V4-Pro request to it from 2026-09-14](https://www.deepseek.com/en/news/deepseek-v4-1-flash/).
The 1214 checkpoint is
[the update of 2026-12-14, focused on long-horizon, complex agent tasks](https://api-docs.deepseek.com/updates/).
In [DeepSeek's own tests](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1214) it scores
61.1 on Terminal-Bench 4.1 (1017: 39.2) and 13.1 on SWE-sweep (1017: 4.9). It has the same
architecture and the same tensors by name, type and shape as the 1017 checkpoint (compared in
`deepseek-v4-1-flash-1214-sglang-disk-engram`).

## License

MIT: `licenses/source-0-LICENSE.txt`.
