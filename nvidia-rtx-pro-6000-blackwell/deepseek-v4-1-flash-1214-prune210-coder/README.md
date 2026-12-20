# DeepSeek V4.1 Flash 1214 Coder (pruned 210/384 experts, disk Engram, 2× RTX PRO 6000 Blackwell)

DeepSeek's [`deepseek-ai/DeepSeek-V4.1-Flash-1214`](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1214/tree/1589ebaad349c28fa53ee02584ff0b48c1728522),
with its routed experts pruned at load time to the 210 of 384 per layer that coding work uses most, across two RTX
PRO 6000 Blackwell GPUs with SGLang, the Engram tables read from local disk. Thinking is on by default.

The keep set (`container-files/keep210-coder.json`) is ranked on 1214's own routing of the coding corpus and the agentic coding benchmarks Terminal-Bench, SWE-bench polyglot and Aider, with floors that keep, in
every layer, about 95 % of the best possible routing for reasoning and about 92 % for agentic work and native
tool calls (`journal/2026-12-20-keep-set.md`). Loader and engine settings are those of
`deepseek-v4-1-flash-1017-prune210-coder`.

Measured on two GPUs, thinking on, four agents at once: SWE-bench polyglot 58 of 60, Terminal-Bench 26 of 40; GSM8K 95.6 %, HumanEval 97.0 %, native tool calls 8 of 8 (`journal/2026-12-20-agentic-benchmarks.md`).
The method, the data and the comparison with the unpruned model:
[Domain-focused expert pruning](https://www.onprem.ai/en/knowhow/domain-focused-expert-pruning/).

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
