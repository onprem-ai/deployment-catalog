# Clef 27B (FP8 weights, FP8 KV cache, 16,384 tokens, one RTX PRO 6000 Blackwell)

[`Level5Tech/clef-FP8`](https://huggingface.co/Level5Tech/clef-FP8/tree/3031c4cb113e9d3901d7343dafc0b0a04641e00a),
an FP8 build of Cloudflare's [`Cloudflare/clef`](https://huggingface.co/Cloudflare/clef), on one
RTX PRO 6000 Blackwell GPU with SGLang.

## This profile

| | |
|---|---|
| GPUs | 1× NVIDIA RTX PRO 6000 Blackwell Server Edition (96 GiB) |
| GPU memory booked | 53 GiB, 40 GiB of it for the engine |
| GPU memory at the benchmark's peak | 50.81 GiB |
| KV cache | 9.78 GiB with the Gated DeltaNet state, 169,807 tokens, FP8 |
| Tokens per request | 16,384 (10.4 such requests fit the KV cache) |
| Requests at once | at most 31 (SGLang's `max_running_requests` from the memory pool) |
| CPU limit | 4 |
| Host memory limit | 7G |

## The model

Cloudflare [released Clef and Clef-Flash on 1 October 2026](https://blog.cloudflare.com/clef-decision-models/),
the first models its Workers AI team trained, under Apache 2.0. Clef is post-trained from
Qwen3.8-27B: the backbone with its vision encoder, plus a joint schema head that reads the
final hidden states and scores every option of every question of a request in one prefill.
It generates no text. Its API is the Jev/System One API; Cloudflare reported it as the leader
on the Jev Decision Index at release.

## This build

The FP8 build is by Level5 for the paper
[The Noise Floor of a Quantization Comparison](https://arxiv.org/abs/2611.15671) (arXiv
2611.15671): llm-compressor `FP8_DYNAMIC` (per-channel FP8 weights, per-token dynamic FP8
activations), with `lm_head`, the vision tower and the Gated DeltaNet gate projections kept in
BF16, and the joint schema head unchanged (sha256 `a010ac04...`, the same as Cloudflare's). On
31,275 public questions the paper measured 83.6 % accuracy against 83.7 % for BF16 (-0.11
points, interval [-0.23, +0.02]), with 1.66 % of decisions changed, at 30.65 GB instead of
54.97 GB. NVFP4 lost 0.65 points and changed 4.8 %; that is why this card is FP8.

## APIs

- `POST /v1/decisions` (OpenAI Decisions API), translated by `container-files/decisions_adapter.py`
  into one System One request.
- `POST /<routing model id>/v1/systemone` (System One API, as SGLang serves it).

## Does it fit

Yes. 28.73 GiB of weights and 9.78 GiB for the KV cache and the Gated DeltaNet state are the engine's
static pool (`--mem-fraction-static`); under the benchmark the activations of 16,384-token
prefills, the vision encoder and the CUDA context added 12.30 GiB. The peak was 50.81 GiB against
the 53 GiB booking, 2.19 GiB left. SGLang runs this model without CUDA graphs.

## Speed on one RTX PRO 6000

`benchmarks/2026-12-20-2112Z-decisionperfbench.yaml`: no failed request at any level.

| Workload | 1 request | Plateau | Best | Full pass | Accuracy |
|---|---|---|---|---|---|
| `decide-text/1.0.1` | 18.0/s, 47 ms | 12 | 23.0/s at 16 | 21.1/s | 83.7 % |
| `decide-image/1.0.1` | 11.0/s, 70 ms | 8 | 14.6/s at 12 | 14.3/s | 89.8 % |

Clef 27B makes about 21 text decisions per second on one GPU from 12 requests at once, and 14 with an image; one request alone takes about 50 ms for text and 70 ms with an image. A run before it the same day gave the same figures within half a point (journal
2026-12-20).

## Settings that differ from the recipe

The recipe is SGLang's [Clef cookbook](https://docs.sglang.io/cookbook/autoregressive/Cloudflare/clef):
BF16 weights on one H200, B200 or B300, default settings.

- **FP8 weights (Level5Tech/clef-FP8).** The recipe serves the BF16 weights (54.97 GB), which would leave too little room for the KV cache and activations beside the weights on one 96 GiB GPU for many requests; Level5 measured 83.6 % against 83.7 % accuracy for BF16 on 31,275 questions.
- **The joint head from `clef_head/`.** Level5 keeps the head in a subfolder; the container links it to the model root, where SGLang looks for it.
- **An FP8 KV cache (`--kv-cache-dtype fp8_e4m3`).** The platform's default; the answer checks
  and the decision benchmark ran with it.
- **16,384 tokens of context (`--context-length`).** Clef's own prompt cap; SGLang truncates a
  longer state to it.
- **A fixed memory share (`--mem-fraction-static`),** checked against the engine booking.
- **An adapter for the OpenAI Decisions API (`container-files/decisions_adapter.py`).** SGLang
  answers only `/v1/systemone`; the adapter translates `POST /v1/decisions`, which the platform's
  benchmark and its clients send, into one System One request.

## How we deployed it

On 2026-12-19 we chose the build, wrote the profile from SGLang's support for Clef and pinned
`lmsysorg/sglang:v1.0.0`. SGLang serves Clef only at `/v1/systemone`, so a small adapter in the
container answers the Decisions API. The first start loaded the weights in seconds, and the
answer checks through both APIs (text, images, all three question kinds, refused requests)
came back 11 of 11 right, every repeat with the same probability. The routing name was then
shortened to `clef-27b`.

On 2026-12-20, on platform 5.10.7, the decision benchmark ran twice on one GPU. The GPU memory
under load was above the first booking, so the hardware booking was raised to the measured peak
with headroom. The node's metrics did not arrive during the runs, so the GPU, CPU and host
memory were sampled on the machine during the second run with the node's own formula; the
host memory was far below the first limit, so the CPU and memory limits were set from the
measurement by the catalog's rules.

## License

Apache License 2.0 (`licenses/source-0-LICENSE.txt`); Level5's notice that the weights are a
quantized modification of Cloudflare/clef is `licenses/source-0-NOTICE.txt`.
