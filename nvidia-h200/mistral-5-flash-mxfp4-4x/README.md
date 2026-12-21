# Mistral 5 Flash (MXFP4, MTP, FP8 KV cache, 1M context, 4× H200)

[`mistralai/NemoChonk-Flash-422B-A24B-Preview`](https://huggingface.co/mistralai/NemoChonk-Flash-422B-A24B-Preview/tree/5941d164b2d55751022d52304750b9878eafac29)
(revision `5941d16`), Mistral's own MXFP4 checkpoint of Mistral 5 Flash Preview, on four
NVIDIA H200, a setting the model card names, with
[Mistral's vLLM fork](https://github.com/mistral/Mistral5-NemoChonk-Preview).

## The model

Mistral 5 Flash is the larger of the two models of the Mistral 5 family, which Mistral AI
calls the NemoChonks and released in preview on 2026-12-17
([announcement](https://mistral.ai/news/mistral-5/)). It was pretrained by Mistral's and
NVIDIA's Nemotron pretraining teams together, through the Nemotron Coalition, and
post-trained by Mistral. Mistral says it "matches the performance of the latest models from
DeepSeek, GLM, and Qwen at a significantly smaller size", and reports 40.4 on the Artificial
Analysis Intelligence Index v5.0.2, against 40.6 for DeepSeek V4.1 Flash 1214 with 552B
parameters
([model card](https://huggingface.co/mistralai/NemoChonk-Flash-422B-A24B-Preview)). In
Mistral's own test on 200 pull requests of its code base, held out from training, Flash
solved 77 %, against 60 % for Mistral Large 4 (announcement).

| | |
|---|---|
| Publisher | Mistral AI, preview released 2026-12-17 ([model card](https://huggingface.co/mistralai/NemoChonk-Flash-422B-A24B-Preview)) |
| Parameters | 422.1B total, 24.1B active for each token; 512 routed experts, 10 active plus 1 shared |
| Input / output | text and images / text |
| Context | 1,048,576 tokens |
| Architecture | hybrid: Gated DeltaProduct linear attention layers and sparse MQA attention layers (`params.json`) |
| Checkpoint | 13 safetensors files, 240.6 GiB: routed experts in MXFP4, the trunk in BF16 |
| Reasoning | `reasoning_effort` is `low`, `high` (default) or `max` |
| Sampling | temperature 1.0, top_p 1.0, min_p 0.005 (model card) |

## License

Mistral 5 Ecosystem Open-Weight License (`licenses/source-0-LICENSE.txt`), a modified MIT
license for commercial and non-commercial use. Operating a model-as-a-service business, or
use by an organization with more than $1B annual revenue, requires a separate agreement with
Mistral. The engine fork is Apache-2.0.
