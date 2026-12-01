# Mellum2.1 Thinking (FP8, MTP, thinking, one H200)

[`JetBrains/Mellum2.1-12B-A2.5B-Thinking-MTP`](https://huggingface.co/JetBrains/Mellum2.1-12B-A2.5B-Thinking-MTP/tree/d55846102dd1c047e95d4841070f88290227c3b7),
JetBrains' Mellum2.1 Thinking with its multi-token prediction head, on part of one H200 GPU with
vLLM.

## The model

Mellum2.1 was [released by JetBrains on 8 October 2026](https://blog.jetbrains.com/ai/2026/10/mellum2-1-gets-to-work-a-fast-open-model-for-coding-agents/)
under the Apache 2.0 license, as an open model built for coding agents and fast sub-agents that
run on your own hardware. It keeps the 12B mixture-of-experts architecture of Mellum2; the new
version comes from post-training, mostly reinforcement learning with
[millions of sandboxed runs across thousands of real environments](https://blog.jetbrains.com/ai/2026/10/mellum2-1-gets-to-work-a-fast-open-model-for-coding-agents/),
after which it explores a codebase, edits files and checks its own changes. JetBrains names
[private, self-hosted deployment](https://blog.jetbrains.com/ai/2026/10/mellum2-1-gets-to-work-a-fast-open-model-for-coding-agents/)
as a key use case, and its [model card](https://huggingface.co/JetBrains/Mellum2.1-12B-A2.5B-Thinking)
notes that all benchmark figures are self-reported.

## License

Apache License 2.0: `licenses/source-0-LICENSE.txt`.
