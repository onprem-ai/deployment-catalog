# Mistral 5 Flash (MXFP4, MTP, FP8 KV cache, 524K context, 2× H200)

[`mistralai/NemoChonk-Flash-422B-A24B-Preview`](https://huggingface.co/mistralai/NemoChonk-Flash-422B-A24B-Preview/tree/5941d164b2d55751022d52304750b9878eafac29)
(revision `5941d16`), Mistral's own MXFP4 checkpoint of Mistral 5 Flash Preview, as
published, on two NVIDIA H200 with a context of 524,288 tokens, half the model's. With
[Mistral's vLLM fork](https://github.com/mistral/Mistral5-NemoChonk-Preview).

## This profile

| | |
|---|---|
| GPUs | 2× NVIDIA H200 (140.4 GiB each), tensor parallel 2 |
| GPU memory booked | 139.75 GiB on each GPU, 138.25 GiB of it for the engine |
| GPU memory at the benchmark's peak | 138.02 GiB on each GPU |
| KV cache | 5.78 GiB on each GPU, 695,765 tokens, FP8 (`fp8_ds_mla`) |
| Tokens per request | 524,288 (`--max-model-len`), half the checkpoint's native context (1.33 such requests fit the KV cache) |
| Requests at once | at most 32 (`--max-num-seqs`) |
| Speculative decoding | MTP, the checkpoint's own prediction layer, 3 draft tokens (Mistral's value) |
| Engine | Mistral's vLLM fork at `16916ca` |
| Time to ready | 26 minutes with the weights on a disk that delivers 370 MiB/s, 22 of them reading the weights |
| CPU limit | 8 (4.8 used at the benchmarks' peak) |
| Host memory limit | 20G (15.25 GiB used at the benchmarks' peak) |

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

With half the context. Two H200 are not a GPU count the model card names. The checkpoint
takes 122.47 GiB of each GPU; one request of the full 1,048,576 tokens needs 8.54 GiB of
KV cache on each GPU, and 5.78 GiB are left: 695,765 tokens. With the full context the
engine stops at the start and names 513,024 tokens as the most it can serve.

At the benchmark's peak each GPU held 138.02 GiB, 1.73 GiB below the 139.75 GiB hardware
booking. The profile books nearly the whole GPU.

For the full context on two H200, `mistral-5-flash-mxfp4-prune460-2x` loads 460 of the 512
experts and holds 1,757,670 tokens, at the same speed. Four H200
(`mistral-5-flash-mxfp4-4x`) hold the published checkpoint with 5,624,687 tokens.

## Speed on two H200

`benchmarks/2026-12-30-2222Z-llmperfbench.yaml` (the default workloads) and
`benchmarks/2026-12-30-2307Z-llmperfbench.yaml` (`coding-greedy`), no failed request.

| Workload | 1 request | Plateau | Best |
|---|---|---|---|
| `max-prefill/1.0.0` | 5,874 prefill tok/s | 20 | 13,870 prefill tok/s at 32 |
| `max-decode/1.1.0` | 153 decode tok/s, 170 tok/s for the user | 32 | 1,526 decode tok/s at 32 |
| `mixed-load/1.1.0` | 110 decode tok/s, 161 tok/s for the user | 48 | 916 decode tok/s at 32 |
| `coding-greedy/1.0.0` | 173 decode tok/s, 188 tok/s for the user | 32 | 1,637 decode tok/s at 32 |

On real coding prompts (`coding-greedy/1.0.0`), tok/s for each user and time to first token:

| Requests in flight | Total decode tok/s | Tok/s for each user | Time to first token, p50 / p95 |
|---|---|---|---|
| 1 | 173 | 188 | 0.51 / 0.67 s |
| 8 | 790 | 101 | 0.58 / 0.77 s |
| 16 | 1,153 | 73 | 0.62 / 0.85 s |
| 32 | 1,637 | 52 | 0.65 / 0.86 s |

More than 32 requests at once wait for a free slot.

## Settings that differ from the recipe

The recipe is the serve command of the
[model card](https://huggingface.co/mistralai/NemoChonk-Flash-422B-A24B-Preview) for four
H200 with Mistral's fork. This profile differs in:

- **Two GPUs (`--tensor-parallel-size 2`).**
- **Half the context (`--max-model-len 524288`).**
- **At most 32 requests at once (`--max-num-seqs 32`).** The CUDA graphs for 128 take
  5.6 GiB of each GPU on four H200, for 32 they take 1.3 GiB.
- **FP8 KV cache named (`--kv-cache-dtype fp8_ds_mla`)** and **prefix caching written out
  (`--enable-prefix-caching`).**
- **Four API server processes (`--api-server-count 4`),** as on the Mistral 5 Nano profiles.
- **The engine's start limit raised (`VLLM_ENGINE_READY_TIMEOUT_S: "3600"`).** The engine
  gives up when its workers have not loaded the weights after 600 s; two workers read the
  240 GiB in 22 minutes from a disk that delivers 370 MiB/s.

## How we deployed it

On 2026-12-30, on two of the eight H200 of a rented cloud machine. A first start with the
full context ended with the engine's message that the KV cache is too small; with 524,288
tokens it started. The profile was then deployed from these files by a control plane, the
weights read from the disk. The answer checks passed 60 of 60 on that replica, a number hidden in
a long prompt was found 6 of 6 times, at up to 509,754 prompt tokens, and both benchmark
runs went through without a failed request.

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
