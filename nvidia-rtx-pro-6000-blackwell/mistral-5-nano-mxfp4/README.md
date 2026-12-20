# Mistral 5 Nano (MXFP4, MTP, FP8 KV cache, 1M context, 1× RTX PRO 6000)

[`mistralai/NemoChonk-Nano-95B-A7B-Preview`](https://huggingface.co/mistralai/NemoChonk-Nano-95B-A7B-Preview/tree/8b1fcd46eae2d962c3ccdab0d1dc929990ac2a07)
(revision `8b1fcd4`), Mistral's own MXFP4 checkpoint of Mistral 5 Nano Preview, on one RTX PRO 6000 Blackwell with
[Mistral's vLLM fork](https://github.com/mistral/Mistral5-NemoChonk-Preview), its open pull
request for SM12x GPUs and four more open pull requests that make it faster on this GPU.
Tuned for one fast user and many users at a comfortable speed at once: 168 decode tok/s for
one request, 4,338 decode tok/s for 128 requests at 34 tok/s each.

## This profile

| | |
|---|---|
| GPUs | 1× NVIDIA RTX PRO 6000 Blackwell (95.59 GiB), tensor parallel 1 |
| GPU memory booked | 94 GiB, 88 GiB of it for the engine |
| GPU memory at the benchmark's peak | 91.50 GiB |
| KV cache | 25.07 GiB, 3,364,126 tokens, FP8 (`fp8_ds_mla`) |
| Tokens per request | 1,048,576, the checkpoint's native context (3.21 such requests fit the KV cache) |
| Requests at once | at most 128 (`--max-num-seqs`) |
| Speculative decoding | MTP, the checkpoint's own prediction layer, 2 draft tokens; the drafter reads an NVFP4 copy of the lm_head |
| Engine | Mistral's vLLM fork at pull request #7, with the files of pull requests #18, #23, #25 and #26 |
| Time to ready | about 4 minutes with the weights on the node, 60 s of it installing the fork |
| CPU limit | 5 (2.9 used at the benchmarks' peak) |
| Host memory limit | 12G (9.3 GiB used at the benchmarks' peak) |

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

Yes, with room for the full context three times over. The 59.0 GiB checkpoint takes 60.29 GiB
on the GPU with its MTP layer, which leaves 25.07 GiB of FP8 KV cache: 3.36 million tokens.

It does not start without help: Mistral's fork supports Hopper (SM90) and data-centre
Blackwell (SM100/SM103), and on an RTX PRO 6000 (SM120) its MXFP4 expert kernels refuse the
GPU ([fork issue #14](https://github.com/mistral/Mistral5-NemoChonk-Preview/issues/14)).
[Pull request #7](https://github.com/mistral/Mistral5-NemoChonk-Preview/pull/7) sends SM12x
GPUs down the fork's Hopper paths (Humming kernels for the experts, Triton kernels for the
sparse attention); with it the model starts and answers every check.

At the benchmark's peak the engine held 91.50 GiB, 3.5 GiB above its 88 GiB booking and
2.5 GiB below the hardware booking.

## Speed on one RTX PRO 6000

`benchmarks/2026-12-20-1044Z-llmperfbench.yaml` (the default workloads) and
`benchmarks/2026-12-20-1630Z-llmperfbench.yaml` (`coding-greedy`): no failed request up to
160 requests in flight. One `mixed-load` request at 192 failed (connection reset); a repeat at 160, 192 and
224 had no failure (journal).

| Workload | 1 request | Plateau | Best |
|---|---|---|---|
| `max-prefill/1.0.0` | 7,660 prefill tok/s | 20 | 16,846 prefill tok/s at 32 |
| `max-decode/1.1.0` | 162 decode tok/s, 168 tok/s for the user | 128 | 4,364 decode tok/s at 160 |
| `mixed-load/1.1.0` | 128 decode tok/s, 157 tok/s for the user | | 1,955 decode tok/s at 128 |
| `coding-greedy/1.0.0` | 176 decode tok/s, 180 tok/s for the user | 128 | 4,133 decode tok/s at 128 |

For each user, `max-decode/1.1.0`:

| Requests in flight | Total decode tok/s | Tok/s for each user | Time to first token, p50 / p95 |
|---|---|---|---|
| 1 | 162 | 168 | 0.22 / 0.23 s |
| 16 | 1,283 | 81 | 0.28 / 0.36 s |
| 64 | 3,092 | 49 | 0.38 / 0.72 s |
| 128 | 4,338 | 34 | 0.53 / 0.98 s |
| 192 | 4,331 | 34 | 11.5 / 25.4 s, requests wait for a slot |

Against Mistral's own settings (the fork with #7, MTP 3, nothing else), on real coding
prompts (`coding-greedy/1.0.0`, 1,500 to 3,600 output tokens), tok/s for each user; Mistral's
settings from the tuning probes, this profile from the benchmark file:

| Requests in flight | Mistral's settings | This profile |
|---|---|---|
| 1 | 117.6 | 179.5 |
| 16 | 72.1 | 75.2 |
| 64 | 41.9 | 46.2 |
| 128 | | 32.4 (4,133 in total) |

## Settings that differ from the recipe

The recipe is the serve command of the [model card](https://huggingface.co/mistralai/NemoChonk-Nano-95B-A7B-Preview) with Mistral's fork.

- **Pull request #7 and four speed pull requests of the fork.** #23 (BF16 router and decay
  kernels), #25 (GEMM plans for small batches) and #26 (a recurrent kernel tile for the linear
  attention) gave 41 % for one user; #18 (the drafter's lm_head in NVFP4) another 16 %.
- **The FP8 linear layers on the b12x kernels**
  (`--kernel-config.linear_backend_per_quant '{"mxfp8": "b12x"}'`), together with the three
  pull requests above.
- **2 draft tokens instead of 3.** 16 % more throughput at 128 requests in flight and no
  queue there, for about 6 % less speed for one user; 4 draft tokens were slower everywhere.
- **At most 128 requests at once (`--max-num-seqs 128`).** 256 gained nothing.
- **Four API server processes (`--api-server-count 4`).** With one, 192 requests in flight
  kept it too busy to answer the inference node's health check, and the node restarted the
  engine.

## How we deployed it

On 2026-12-19 the profile was written from the model card and the fork's issues, before any
run: Mistral's fork does not start on an RTX PRO 6000, and its open pull request #7 routes
these GPUs to the fork's Hopper kernels. On 2026-12-20 a first try to build an image of our
own failed (the registry token had expired), so the start installs the fork from a pinned
GitHub tarball over a public vLLM nightly instead. With Mistral's settings the model passed
every answer check, including a hidden number found at 920,044 prompt tokens, and gave
118 tok/s to one user on coding prompts.

Tuning then ran in rounds of one change each, measured with the platform's benchmark on the
same coding prompts. Three open pull requests of the fork with faster kernels for this GPU
and the b12x kernels for the FP8 layers gave 41 % for one user; an NVFP4 lm_head for the
drafter (#18) another 16 %. A larger prefill batch and a higher cap of requests at once
gave nothing. The first full benchmark failed at 192 requests: the engine's only API server
answered the health check too late and the node restarted it, and four API servers fixed
that. Going for throughput, 2 draft tokens instead of 3 lifted 128 requests from 3,590 to
4,154 tok/s and removed the queue there, for about 6 % less for one user. The final full
benchmark measured 4,338 tok/s at 128 requests and 168 tok/s for one. The final settings
answered the checks again: questions at every `reasoning_effort`, tool calls, JSON-schema
output, image input and hidden numbers at up to 471,084 prompt tokens.

## Image

The upstream vLLM nightly `vllm/vllm-openai:nightly-5443de9e…`, pinned by digest. At each
start the command installs Mistral's fork at pull request #7's head `961a335` over it (from
GitHub's tarball, SHA-256 checked, by the fork's precompiled path: no compiling, about 60 s),
then overlays the files of pull requests #18, #23, #25 and #26 at their head commits, each
SHA-256 checked. The start therefore needs access to GitHub. `runtime/Dockerfile` builds the
same software into an image (`onpremai/vllm-mistral5`), not built yet; replace both with
Mistral's fork once these changes are merged there, and with a vLLM release once upstream
vLLM serves the model.

## License

Mistral 5 Ecosystem Open-Weight License (`licenses/source-0-LICENSE.txt`), a modified MIT
license for commercial and non-commercial use. Operating a model-as-a-service business, or
use by an organization with more than $1B annual revenue, requires a separate agreement with
Mistral. The engine fork is Apache-2.0.
