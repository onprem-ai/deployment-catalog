# Mistral 5 Nano (MXFP4, MTP, FP8 KV cache, 1M context, 1× H200)

[`mistralai/NemoChonk-Nano-95B-A7B-Preview`](https://huggingface.co/mistralai/NemoChonk-Nano-95B-A7B-Preview/tree/8b1fcd46eae2d962c3ccdab0d1dc929990ac2a07)
(revision `8b1fcd4`), Mistral's own MXFP4 checkpoint of Mistral 5 Nano Preview, on one
NVIDIA H200, the GPU the model card names, with
[Mistral's vLLM fork](https://github.com/mistral/Mistral5-NemoChonk-Preview).

## This profile

| | |
|---|---|
| GPUs | 1× NVIDIA H200 (140.4 GiB), tensor parallel 1 |
| GPU memory booked | 136 GiB, 120 GiB of it for the engine |
| GPU memory at the benchmark's peak | 135.44 GiB |
| KV cache | 57.39 GiB, 8,967,038 tokens, FP8 (`fp8_ds_mla`) |
| Tokens per request | 1,048,576, the checkpoint's native context (8.55 such requests fit the KV cache) |
| Requests at once | at most 128 (`--max-num-seqs`) |
| Speculative decoding | MTP, the checkpoint's own prediction layer, 3 draft tokens (Mistral's value) |
| Engine | Mistral's vLLM fork at `16916ca` |
| Time to ready | about 6 minutes with the weights on the node, measured before the fork was in the image (its install took 60 s of it) |
| CPU limit | 7 (4.3 used at the benchmarks' peak) |
| Host memory limit | 15G (11.8 GiB used at the benchmarks' peak) |

## The model

Mistral 5 Nano is the smaller of the two models of the Mistral 5 family, which Mistral AI
calls the NemoChonks and released in preview on 2026-12-17
([announcement](https://mistral.ai/news/mistral-5/)). It was pretrained by Mistral's and
NVIDIA's Nemotron pretraining teams together, through the Nemotron Coalition, and
post-trained by Mistral; Mistral calls it the "proud heir" of Mistral 7B.

| | |
|---|---|
| Publisher | Mistral AI, preview released 2026-12-17 ([model card](https://huggingface.co/mistralai/NemoChonk-Nano-95B-A7B-Preview)) |
| Parameters | 95.2B total, 6.7B active for each token; 512 routed experts, 10 active plus 1 shared |
| Input / output | text and images / text |
| Context | 1,048,576 tokens |
| Architecture | hybrid: Gated DeltaProduct linear attention layers and sparse MQA attention layers (`params.json`) |
| Checkpoint | 4 safetensors files, 59.0 GiB: routed experts in MXFP4, linear layers in FP8 |
| Reasoning | `reasoning_effort` is `low`, `high` (default) or `max` |
| Sampling | temperature 1.0, top_p 1.0, min_p 0.005 (model card) |

## Does it fit

Yes, with room for the full context more than eight times over. The 59.0 GiB checkpoint
takes 59.75 GiB on the GPU with its MTP layer; of the 120 GiB the engine is booked, 57.39 GiB
remain for the FP8 KV cache: 8,967,038 tokens. Mistral's fork supports the H200 (Hopper,
SM90) itself: it picks the Humming kernels for the MXFP4 experts and the FP8 linear layers,
and its sparse MQA attention backend.

At the benchmark's peak the replica held 135.44 GiB, 15.4 GiB above its 120 GiB engine
booking (the KV cache grows into memory the engine reports as kept free) and 0.6 GiB below
the 136 GiB hardware booking, 5 GiB below what an H200 has.

## Speed on one H200

`benchmarks/2026-12-20-1537Z-llmperfbench.yaml` (the default workloads) and
`benchmarks/2026-12-20-1630Z-llmperfbench.yaml` (`coding-greedy`), no failed request.

| Workload | 1 request | Plateau | Best |
|---|---|---|---|
| `max-prefill/1.0.0` | 7,796 prefill tok/s | 24 | 24,303 prefill tok/s at 32 |
| `max-decode/1.1.0` | 226 decode tok/s, 249 tok/s for the user | 48 | 3,391 decode tok/s at 80 |
| `mixed-load/1.1.0` | 152 decode tok/s, 246 tok/s for the user | 128 | 2,154 decode tok/s at 128 |
| `coding-greedy/1.0.0` | 263 decode tok/s, 277 tok/s for the user | 128 | 5,109 decode tok/s at 128 |

On real coding prompts (`coding-greedy/1.0.0`), tok/s for each user and time to first token:

| Requests in flight | Total decode tok/s | Tok/s for each user | Time to first token, p50 / p95 |
|---|---|---|---|
| 1 | 263 | 277 | 0.40 / 0.51 s |
| 16 | 1,987 | 126 | 0.48 / 0.60 s |
| 64 | 4,053 | 65 | 0.58 / 0.80 s |
| 128 | 5,109 | 40 | 0.74 / 1.03 s |

The draft tokens are guessed far more often right on real code than on `max-decode`'s
synthetic prompts, so `coding-greedy` shows what coding clients get.

## Settings that differ from the recipe

The recipe is the serve command of the
[model card](https://huggingface.co/mistralai/NemoChonk-Nano-95B-A7B-Preview) with Mistral's
fork; this profile keeps it, MTP with 3 draft tokens included, and adds only what every
profile of this catalog states:

- **FP8 KV cache named (`--kv-cache-dtype fp8_ds_mla`),** the type the engine picks for this
  model anyway.
- **Prefix caching written out (`--enable-prefix-caching`).**
- **At most 128 requests at once (`--max-num-seqs 128`).**
- **Four API server processes (`--api-server-count 4`).** On an RTX PRO 6000 one API server,
  at 192 requests in flight, answered the inference node's health check too late and the
  node restarted the engine.

## How we deployed it

On 2026-12-20, three days after Mistral released the preview, the profile was written from
the RTX PRO 6000 profile of the same model, without that GPU's pull requests: Mistral's fork
supports the H200 itself. It ran on a rented cloud H200 joined to the control plane as an
inference node. The weights downloaded in about 25 minutes, and the engine started on the
first try, with the Humming kernels for the MXFP4 experts and the fork's sparse attention.
The answer checks passed: questions at every `reasoning_effort`, tool calls, JSON-schema
output, image input, and a hidden number found at up to 471,084 prompt tokens.

The profile keeps Mistral's settings, 3 draft tokens included, so it measures the model as
its publisher serves it; tuning it is left for a later session. The full benchmark ran
without a failed request, and a second run measured real coding prompts, which the default
workloads leave out.

Measuring the GPU memory showed that the fork's KV cache grows past the engine's booking
into the memory the engine reports as kept free: 135.44 GiB at the peak against 120 GiB
booked. The hardware booking was raised to 136 GiB to cover it.

## Image

`onpremai/vllm-mistral5:16916ca`, pinned by digest and built from `runtime/Dockerfile`: the
upstream vLLM nightly `vllm/vllm-openai:nightly-5443de9e…` with Mistral's fork at `16916ca` (the
fork's precompiled path, its source checked against its SHA-256). Nothing is downloaded when the
model starts. Replace the image with a vLLM release once upstream vLLM serves the model.

## License

Mistral 5 Ecosystem Open-Weight License (`licenses/source-0-LICENSE.txt`), a modified MIT
license for commercial and non-commercial use. Operating a model-as-a-service business, or
use by an organization with more than $1B annual revenue, requires a separate agreement with
Mistral. The engine fork is Apache-2.0.
