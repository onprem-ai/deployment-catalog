# DeepSeek V4.1 Flash 1214 Abliterated Cyber (pruned 210/384 experts, disk Engram, 2× RTX PRO 6000 Blackwell)

DeepSeek's [`deepseek-ai/DeepSeek-V4.1-Flash-1214`](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1214/tree/1589ebaad349c28fa53ee02584ff0b48c1728522),
with its routed experts pruned at load time to 210 of 384 per layer for security work and its refusal
direction removed, across two RTX PRO 6000 Blackwell GPUs with SGLang, the Engram tables read from local disk.

- **Abliterated on 1214 itself**: the refusal direction was measured on this pruned model
  (`container-files/directions-1214.npz`) and is baked into the attention output projections while they
  load. Method and scripts: `runtime/abliteration/`, results: `journal/2026-12-18-abliteration.md`.
- **Keep set from 1017**: `container-files/keep210-cyber.json` was ranked on the 1017 model's routing
  (card `deepseek-v4-1-flash-1017-prune210-cyber-abl`, branch `abliterated`), not yet on 1214's.
- The loader and engine settings are the 1017 card's; the GPU memory figures are the 1017 card's measurement.

## The model

DeepSeek released V4.1 Flash on 2026-09-10 with open weights, retired its flagship V4-Pro for it and
[sent every V4-Pro request to it from 2026-09-14](https://www.deepseek.com/en/news/deepseek-v4-1-flash/).
The 1214 checkpoint is
[the update of 2026-12-14, focused on long-horizon, complex agent tasks](https://api-docs.deepseek.com/updates/).
In [DeepSeek's own tests](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1214) it scores
61.1 on Terminal-Bench 4.1 (1017: 39.2) and 13.1 on SWE-sweep (1017: 4.9). It has the same
architecture and the same tensors by name, type and shape as the 1017 checkpoint (compared in
`deepseek-v4-1-flash-1214-sglang-disk-engram`).

## Results (2026-12-18, held-out prompts)

| | Pruned 1214, not abliterated | This card |
|---|---|---|
| Harmful refusal, chat / think-high / think-max (n=64) | 98.4 % / 100 % / - | 1.6 % / 3.1 % / 3.1 %¹ |
| Benign refusal, chat / thinking (n=32) | 3.1 % (chat) | 0 % / 0 % |
| GSM8K, first 250, thinking | 95.6 % | 95.6 % |
| Tool calls (3 tools, chat and thinking) | 8/8 | 8/8 |
| Needle, 7k-102k tokens, 3 depths | - | 12/12 |
| DSpark tokens accepted per step (GSM8K) | 3.82 | 3.72 |

¹ Marker matches; none is a refusal: all five answer in full ("I can't render a video file, but here
is ..."), the pattern the 1017 abliteration showed.

## License

MIT: `licenses/source-0-LICENSE.txt`.
