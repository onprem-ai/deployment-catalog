# Mistral 5 Flash, pruned to 460 of 512 experts (MXFP4, MTP, FP8 KV cache, 1M context, 2× H200)

[`mistralai/NemoChonk-Flash-422B-A24B-Preview`](https://huggingface.co/mistralai/NemoChonk-Flash-422B-A24B-Preview/tree/5941d164b2d55751022d52304750b9878eafac29)
(revision `5941d16`), Mistral's own MXFP4 checkpoint of Mistral 5 Flash Preview, on two
NVIDIA H200 with the full context of 1,048,576 tokens: of the 512 routed experts of each of
its 36 MoE sublayers the 460 are loaded that reasoning, tool-call and coding requests use
most. With [Mistral's vLLM fork](https://github.com/mistral/Mistral5-NemoChonk-Preview).

## This profile

| | |
|---|---|
| GPUs | 2× NVIDIA H200 (140.4 GiB each), tensor parallel 2 |
| Experts | 460 of 512 in each of the 36 routed MoE sublayers (`container-files/keep460.json`); the MTP layer keeps all 512 |
| GPU memory booked | 139.75 GiB on each GPU, 135.5 GiB of it for the engine |
| GPU memory at the benchmark's peak | 138.16 GiB on each GPU |
| KV cache | 14.32 GiB on each GPU, 1,757,670 tokens, FP8 (`fp8_ds_mla`) |
| Tokens per request | 1,048,576, the checkpoint's native context (1.68 such requests fit the KV cache) |
| Requests at once | at most 32 (`--max-num-seqs`) |
| Speculative decoding | MTP, the checkpoint's own prediction layer, 3 draft tokens (Mistral's value) |
| Engine | Mistral's vLLM fork at `16916ca` |
| Time to ready | 26 minutes with the weights on a disk that delivers 370 MiB/s, 22 of them reading the weights |
| CPU limit | 7 (4.5 used at the benchmarks' peak) |
| Host memory limit | 20G (15.61 GiB used at the benchmarks' peak) |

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
| Parameters | 380.9B loaded of the 422.1B published, 24.1B active for each token; 460 of 512 routed experts, 10 active plus 1 shared |
| Input / output | text and images / text |
| Context | 1,048,576 tokens |
| Architecture | hybrid: Gated DeltaProduct linear attention layers and sparse MQA attention layers (`params.json`) |
| Checkpoint | 13 safetensors files, 240.6 GiB: routed experts in MXFP4, the trunk in BF16 |
| Reasoning | `reasoning_effort` is `low`, `high` (default) or `max` |
| Sampling | temperature 1.0, top_p 1.0, min_p 0.005 (model card) |

## Does it fit

Only with experts left out. Two H200 are not a GPU count the model card names. The
published checkpoint takes 122.47 GiB of each of two H200, and what is left holds 695,765
tokens of KV cache, less than one request of the full context needs
(`mistral-5-flash-mxfp4-2x` serves it with 524,288 tokens). With 460 experts the weights
take 113.3 GiB, and 14.32 GiB remain for the KV cache: 1,757,670 tokens.

At the benchmark's peak each GPU held 138.16 GiB, 2.66 GiB above the 135.5 GiB engine
booking (the fork's KV cache grows into memory the engine reports as kept free) and
1.59 GiB below the 139.75 GiB hardware booking. The profile books nearly the whole GPU.

## What leaving experts out changes

The router of each sublayer scores all 512 experts and uses the 10 with the highest
scores. Here it picks its 10 among the 460 kept, by the same scores; no weight is changed.
A token whose 10 experts are all among the 460 is computed as by the published model.
Over 2,000 reasoning problems, 600 tool-call prompts and 2,000 coding prompts the 460 kept
experts carry 99.1 to 99.3 % of the routing weight in the worst sublayer and 99.7 to
99.8 % on average, of what the best 460 experts for each of the three alone would carry
(`journal/2026-12-30-routing-profile-first-runs.md`).

The same checks on the published checkpoint and on this profile, each on two H200:

| Check | Published, 512 experts | This profile, 460 experts |
|---|---|---|
| GSM8K, first 300, greedy | 296 correct (98.7 %) | 295 correct (98.3 %) |
| Tool calls well-formed of 300, no reasoning effort set | 292 | 293 |
| Tool calls well-formed of 300, `reasoning_effort` high | 291 | 294 |
| Draft tokens accepted, first / second / third | 72.2 / 49.8 / 34.1 % | 72.6 / 50.4 / 34.7 % |
| Real coding prompts, 1 user | 188 tok/s | 183 tok/s |
| Real coding prompts, 32 requests | 1,637 decode tok/s | 1,628 decode tok/s |

The speed is the same: an expert left out saves memory, not work for a token.

These checks do not measure everything. Requests far from reasoning, tool calls and code,
other languages for example, were not part of the routing statistics.

## Speed on two H200

`benchmarks/2026-12-30-2221Z-llmperfbench.yaml` (the default workloads) and
`benchmarks/2026-12-30-2307Z-llmperfbench.yaml` (`coding-greedy`), no failed request.

| Workload | 1 request | Plateau | Best |
|---|---|---|---|
| `max-prefill/1.0.0` | 5,818 prefill tok/s | 16 | 13,838 prefill tok/s at 32 |
| `max-decode/1.1.0` | 158 decode tok/s, 173 tok/s for the user | 32 | 1,488 decode tok/s at 32 |
| `mixed-load/1.1.0` | 112 decode tok/s, 169 tok/s for the user | 32 | 935 decode tok/s at 32 |
| `coding-greedy/1.0.0` | 172 decode tok/s, 183 tok/s for the user | 32 | 1,636 decode tok/s at 40 |

On real coding prompts (`coding-greedy/1.0.0`), tok/s for each user and time to first token:

| Requests in flight | Total decode tok/s | Tok/s for each user | Time to first token, p50 / p95 |
|---|---|---|---|
| 1 | 172 | 183 | 0.51 / 0.67 s |
| 8 | 792 | 101 | 0.59 / 0.77 s |
| 16 | 1,146 | 74 | 0.62 / 0.86 s |
| 32 | 1,628 | 53 | 0.66 / 0.92 s |

More than 32 requests at once wait for a free slot.

## Settings that differ from the recipe

The recipe is the serve command of the
[model card](https://huggingface.co/mistralai/NemoChonk-Flash-422B-A24B-Preview) for four
H200 with Mistral's fork. This profile differs in:

- **Two GPUs (`--tensor-parallel-size 2`).**
- **Experts left out when the weights load.** `PYTHONPATH` and `ML5_EXPERT_KEEP_SET` make
  the engine load `container-files/sitecustomize.py` and `ml5_expert_keep.py`, which pass
  on only the experts `container-files/keep460.json` names and the matching router rows.
  The engine's code is not changed.
- **At most 32 requests at once (`--max-num-seqs 32`).** The CUDA graphs for 128 take
  5.6 GiB of each GPU on four H200, for 32 they take 1.8 GiB.
- **FP8 KV cache named (`--kv-cache-dtype fp8_ds_mla`)** and **prefix caching written out
  (`--enable-prefix-caching`).**
- **Four API server processes (`--api-server-count 4`),** as on the Mistral 5 Nano profiles.
- **The engine's start limit raised (`VLLM_ENGINE_READY_TIMEOUT_S: "3600"`).** The engine
  gives up when its workers have not loaded the weights after 600 s; two workers read the
  240 GiB in 22 minutes from a disk that delivers 370 MiB/s.

## How we deployed it

On 2026-12-30, on a rented cloud machine with eight H200. The routing of the published
checkpoint was counted on four of them, with `runtime/expert-pruning`: how often and with
which weight each expert of each sublayer is picked, on reasoning, tool-call and coding
requests. Keep sets of 480, 460, 435 and 410 experts were built from the counts. 435
experts started on two H200 with a KV cache of 2,374,361 tokens, and each expert more
costs 0.196 GiB on each GPU; 460 was chosen as the smallest cut that holds more than 1.5
million tokens.

The profile was then deployed from these files by a control plane, the weights read from
the disk. The answer checks passed 60 of 60 on that replica, and a number hidden in a long
prompt was found 9 of 9 times, at up to 969,314 prompt tokens. Both benchmark runs went
through without a failed request, at the same time as the same runs on the published
checkpoint on two other H200 of the machine.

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
