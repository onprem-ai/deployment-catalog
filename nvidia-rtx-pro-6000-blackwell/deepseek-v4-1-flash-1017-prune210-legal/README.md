# DeepSeek V4.1 Flash 1017 Legal (Legal, pruned 210/384 experts, disk Engram, 2× RTX PRO 6000 Blackwell)

DeepSeek's [`deepseek-ai/DeepSeek-V4.1-Flash-1017`](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1017/tree/1bae0e1088993b9b82de08f59de5be5a34e42170),
with its routed experts pruned at load time to 210 of 384 per layer for legal and office document
work, across two RTX PRO 6000 Blackwell GPUs with SGLang, the Engram tables read from local disk.

## The model

DeepSeek released V4.1 Flash on 2026-09-10 as
[the smallest model of its new architecture family](https://www.deepseek.com/en/news/deepseek-v4-1-flash/),
with open weights under the MIT license, and
[sent every V4-Pro request to V4.1 Flash from 2026-09-14](https://www.deepseek.com/en/news/deepseek-v4-1-flash/),
retiring its flagship for it. The 1017 checkpoint is
[an updated post-training release from 2026-10-17](https://api-docs.deepseek.com/updates/) that
DeepSeek reports as stronger on reasoning, coding and agent benchmarks, with shorter outputs. The
[technical report](https://arxiv.org/abs/2609.19969v1) describes 552B backbone parameters plus 196B
parameters of Engram, a conditional memory looked up by token. This legal edition keeps the 210 of
the 384 routed experts per layer that carry the most routing while the model works as an agent on
contracts, spreadsheets, office files and long reports, and drops the rest when the model loads; the
checkpoint itself is DeepSeek's, unchanged. It is chosen for working with documents it is given, not
for legal knowledge stored in the weights.

## How the experts were chosen

The ranking traffic is the four office benchmarks of
[onprem-ai/model-benchmarks](https://github.com/onprem-ai/model-benchmarks) (LegalBench-RAG,
OfficeBench, SpreadsheetBench, OfficeQA Pro), run as graded agent tasks on the unpruned model, plus a
floor that protects the experts the model reasons with. **The ranking set is therefore also the
benchmark set: this profile's scores on those four benchmarks are in-sample** and say less about new
documents than a score on unseen tasks would. The runs, the coverage figures and the limits are in
`journal/2026-12-15-0520-office-routing-ranking.md`.

## License

MIT: `licenses/source-0-LICENSE.txt`.
