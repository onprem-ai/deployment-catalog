# Mistral 5 Flash (MXFP4, MTP, FP8 KV cache, 1M context, 4× H200)

[`mistralai/NemoChonk-Flash-422B-A24B-Preview`](https://huggingface.co/mistralai/NemoChonk-Flash-422B-A24B-Preview/tree/5941d164b2d55751022d52304750b9878eafac29)
(revision `5941d16`), Mistral's own MXFP4 checkpoint of Mistral 5 Flash Preview, on four
NVIDIA H200, a setting the model card names, with
[Mistral's vLLM fork](https://github.com/mistral/Mistral5-NemoChonk-Preview).

## This profile

| | |
|---|---|
| GPUs | 4× NVIDIA H200 (140.4 GiB each), tensor parallel 4 |
| GPU memory booked | 136 GiB on each GPU, 120 GiB of it for the engine |
| GPU memory at the benchmark's peak | 131.94 GiB on each GPU |
| KV cache | 45.38 GiB on each GPU, 5,624,687 tokens, FP8 (`fp8_ds_mla`) |
| Tokens per request | 1,048,576, the checkpoint's native context (5.36 such requests fit the KV cache) |
| Requests at once | at most 128 (`--max-num-seqs`) |
| Speculative decoding | MTP, the checkpoint's own prediction layer, 3 draft tokens (Mistral's value) |
| Engine | Mistral's vLLM fork at `16916ca` |
| Time to ready | 26 minutes in our start: 22 of them reading the weights from a disk that delivers 370 MiB/s while a second deployment read it too (alone, the read takes 11 minutes), then 3 minutes for the KV cache, the warm-up and the CUDA graphs |
| CPU limit | 11 (7.3 used at the benchmarks' peak) |
| Host memory limit | 35G (27.45 GiB used at the benchmarks' peak) |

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

## Does it fit

Yes, with room for the full context five times over. Four H200 are a GPU count the model
card names. The 240.5 GiB checkpoint takes 63.74 GiB on each GPU with its MTP layer; of the
120 GiB the engine is booked, 45.38 GiB remain for the FP8 KV cache: 5,624,687 tokens.

At the benchmark's peak each GPU held 131.94 GiB, 11.94 GiB above the 120 GiB engine booking
(the fork's KV cache grows into memory the engine reports as kept free) and 4.06 GiB below
the 136 GiB hardware booking.

Two H200 hold the same checkpoint with a context of 524,288 tokens
(`mistral-5-flash-mxfp4-2x`), and the full context with 460 of the 512 experts
(`mistral-5-flash-mxfp4-prune460-2x`).

## Speed on four H200

`benchmarks/2026-12-30-1917Z-llmperfbench.yaml` (the default workloads) and
`benchmarks/2026-12-30-2021Z-llmperfbench.yaml` (`coding-greedy`), no failed request.

| Workload | 1 request | Plateau | Best |
|---|---|---|---|
| `max-prefill/1.0.0` | 7,420 prefill tok/s | 32 | 21,870 prefill tok/s at 40 |
| `max-decode/1.1.0` | 203 decode tok/s, 222 tok/s for the user | 48 | 2,983 decode tok/s at 80 |
| `mixed-load/1.1.0` | 141 decode tok/s, 217 tok/s for the user | 112 | 1,826 decode tok/s at 128 |
| `coding-greedy/1.0.0` | 229 decode tok/s, 246 tok/s for the user | 96 | 4,509 decode tok/s at 128 |

On real coding prompts (`coding-greedy/1.0.0`), tok/s for each user and time to first token:

| Requests in flight | Total decode tok/s | Tok/s for each user | Time to first token, p50 / p95 |
|---|---|---|---|
| 1 | 229 | 246 | 0.41 / 0.58 s |
| 16 | 1,795 | 115 | 0.53 / 0.91 s |
| 64 | 3,467 | 55 | 0.64 / 0.87 s |
| 128 | 4,509 | 35 | 0.78 / 1.09 s |

## Settings that differ from the recipe

The recipe is the serve command of the
[model card](https://huggingface.co/mistralai/NemoChonk-Flash-422B-A24B-Preview) for four
H200 with Mistral's fork; this profile keeps it, MTP with 3 draft tokens included, and adds:

- **FP8 KV cache named (`--kv-cache-dtype fp8_ds_mla`),** the type the engine picks for this
  model anyway.
- **Prefix caching written out (`--enable-prefix-caching`).**
- **At most 128 requests at once (`--max-num-seqs 128`).**
- **Four API server processes (`--api-server-count 4`),** as on the Mistral 5 Nano profiles.
- **The engine's start limit raised (`VLLM_ENGINE_READY_TIMEOUT_S: "3600"`).** The engine
  gives up when its workers have not loaded the weights after 600 s; 240 GiB from a disk
  that delivers 370 MiB/s take 11 minutes.

## How we deployed it

On 2026-12-30 the profile ran on four of the eight H200 of a rented cloud machine, joined
to a control plane as an inference node and deployed from this profile's files. The weights
downloaded in 12 min 38 s. The first start ended at the engine's own start limit of 600 s
while the weights were still being read; with the limit raised the second start reached
serving. The Run:ai streamer reads the disk itself, so weights held in the file cache do
not shorten a start.

The answer checks passed 60 of 60 on the serving replica: known answers at every
`reasoning_effort`, single and parallel tool calls, an answer from a tool result,
JSON-schema output and image input. A number hidden in a long prompt was found 9 of 9
times, at up to 969,314 prompt tokens. Both benchmark runs then went through without a failed
request, and the GPU memory, CPU and host memory were read from the same runs
(`journal/2026-12-30-first-start-on-four-h200.md`).

The profile keeps Mistral's settings, so it measures the model as its publisher serves it.

## Image

`onpremai/vllm-mistral5:16916ca`, pinned by digest and built from
[`../mistral-5-nano-mxfp4/runtime/Dockerfile`](../mistral-5-nano-mxfp4/runtime/Dockerfile): the
upstream vLLM nightly `vllm/vllm-openai:nightly-5443de9e…` with Mistral's fork at `16916ca` (the
fork's precompiled path, its source checked against its SHA-256). Nothing is downloaded when the
model starts. The runs of this profile installed the same fork over the same nightly in the start
command (about 60 s of each start); the image has not been started with this model yet. Replace
the image with a vLLM release once upstream vLLM serves the model.

## License

Mistral 5 Ecosystem Open-Weight License (`licenses/source-0-LICENSE.txt`), a modified MIT
license for commercial and non-commercial use. Operating a model-as-a-service business, or
use by an organization with more than $1B annual revenue, requires a separate agreement with
Mistral. The engine fork is Apache-2.0.
