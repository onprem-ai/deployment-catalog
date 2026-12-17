# DeepSeek V4.1 Flash 1214 Abliterated Cyber (pruned 210/384 experts, disk Engram, 2× RTX PRO 6000 Blackwell)

DeepSeek's [`deepseek-ai/DeepSeek-V4.1-Flash-1214`](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1214/tree/1589ebaad349c28fa53ee02584ff0b48c1728522),
with its routed experts pruned at load time to 210 of 384 per layer for security work, with the refusal direction removed, across two RTX
PRO 6000 Blackwell GPUs with SGLang, the Engram tables read from local disk.

**A draft derived from `deepseek-v4-1-flash-1017-prune210-cyber-abl`** (the branch `abliterated`): the same keep set
(`container-files/keep210-cyber.json`), the same loader and engine settings, DeepSeek's 1214 checkpoint. The keep
set was ranked on the 1017 model's routing. Nothing on this card has been measured with the 1214 weights
yet: `journal/2026-12-17-derived-from-1017.md` lists the assumptions and what checks them.

## The model

DeepSeek released V4.1 Flash on 2026-09-10 with open weights, retired its flagship V4-Pro for it and
[sent every V4-Pro request to it from 2026-09-14](https://www.deepseek.com/en/news/deepseek-v4-1-flash/).
The 1214 checkpoint is
[the update of 2026-12-14, focused on long-horizon, complex agent tasks](https://api-docs.deepseek.com/updates/).
In [DeepSeek's own tests](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1214) it scores
61.1 on Terminal-Bench 4.1 (1017: 39.2) and 13.1 on SWE-sweep (1017: 4.9). It has the same
architecture and the same tensors by name, type and shape as the 1017 checkpoint (compared in
`deepseek-v4-1-flash-1214-sglang-disk-engram`).

## The refusal direction

The 1017 card removes the refusal direction with an overlay: 43 attention output projections of the
1017 checkpoint, edited as `W' = W - lambda r (r^T W)` (lambda 2.125) and re-quantized to FP8. Those
tensors are 1017's and do not belong in 1214. This card keeps the direction, not the tensors: at start,
`container-files/derive_directions.py` recovers `r` per layer from the overlay and the 1017 projections
(weights `base1017`, the files the 1017 cards download, so a node that ran one has them), checks that
re-baking 1017 with it reproduces the overlay (at least 99 % of the bytes, scales identical, fitted
lambda within 2 %), and `abl41.py` bakes it into the 1214 projections while they load. Whether the
1017 direction still removes refusal in 1214 is the assumption this draft tests.

## License

MIT: `licenses/source-0-LICENSE.txt`.
