# Clef-Flash 9B (BF16 weights, FP8 KV cache, 16,384 tokens, one RTX PRO 6000 Blackwell)

[`Cloudflare/clef-flash`](https://huggingface.co/Cloudflare/clef-flash/tree/22b75507981345858dd152fbd9a6f8c0c4068b0a),
Cloudflare's own release, on one RTX PRO 6000 Blackwell GPU with SGLang.

## This profile

| | |
|---|---|
| GPUs | 1× NVIDIA RTX PRO 6000 Blackwell Server Edition (96 GiB) |
| GPU memory booked | 33 GiB, 26 GiB of it for the engine |
| GPU memory at the benchmark's peak | 31.20 GiB |
| KV cache | 7.48 GiB with the Gated DeltaNet state, 258,493 tokens, FP8 |
| Tokens per request | 16,384 (15.8 such requests fit the KV cache) |
| Requests at once | at most 72 (SGLang's `max_running_requests` from the memory pool) |
| CPU limit | 5 |
| Host memory limit | 7G |

## The model

Cloudflare [released Clef and Clef-Flash on 1 October 2026](https://blog.cloudflare.com/clef-decision-models/)
under Apache 2.0. Clef-Flash is post-trained from Qwen3.5-9B: the backbone with its vision
encoder, plus a joint schema head that scores every option of every question of a request in
one prefill. It generates no text. Its API is the Jev/System One API; Cloudflare offers it for
latency-critical decisions (median 38.8 ms in its Decision Index run, against 209.3 ms for Clef).

## Precision

BF16, the publisher's weights, by the operator's decision (2026-12-19): at 19 GB the model
fits easily, and the measured FP8 cost is not zero for this model. In
[arXiv 2611.15671](https://arxiv.org/abs/2611.15671), FP8 lowered Clef-Flash's accuracy on
31,275 public questions from 82.2 % to 82.0 % (-0.20 points, interval [-0.32, -0.09]) and
changed 1.20 % of its decisions; NVFP4 lost 0.95 points. Single-request latency is set by
per-layer overhead, not arithmetic, so FP8 would not make one decision faster
([kurcontko/clef-flash-NVFP4-Hybrid](https://huggingface.co/kurcontko/clef-flash-NVFP4-Hybrid)).

## APIs

- `POST /v1/decisions` (OpenAI Decisions API), translated by `container-files/decisions_adapter.py`
  into one System One request.
- `POST /<routing model id>/v1/systemone` (System One API, as SGLang serves it).

## Does it fit

Yes. 17.85 GiB of weights and 7.48 GiB for the KV cache and the Gated DeltaNet state are the engine's
static pool (`--mem-fraction-static`); under the benchmark the activations of 16,384-token
prefills, the vision encoder and the CUDA context added 5.87 GiB. The peak was 31.20 GiB against
the 33 GiB booking, 1.80 GiB left. SGLang runs this model without CUDA graphs.

## Speed on one RTX PRO 6000

`benchmarks/2026-12-20-2112Z-decisionperfbench.yaml`: no failed request at any level.

| Workload | 1 request | Plateau | Best | Full pass | Accuracy |
|---|---|---|---|---|---|
| `decide-text/1.0.1` | 34.2/s, 25 ms | 12 | 49.5/s at 16 | 44.8/s | 80.5 % |
| `decide-image/1.0.1` | 16.2/s, 50 ms | 8 | 26.5/s at 24 | 25.0/s | 88.7 % |

Clef-Flash makes about 45 text decisions per second on one GPU from 12 requests at once, and 25 with an image, about twice Clef 27B, at 3.2 points less accuracy on text and 1.1 on images. A run before it the same day gave the same figures within half a point (journal
2026-12-20).

## Settings that differ from the recipe

The recipe is SGLang's [Clef cookbook](https://docs.sglang.io/cookbook/autoregressive/Cloudflare/clef):
BF16 weights on one H200, B200 or B300, default settings.

- **BF16 weights, as the recipe.** At 19 GB the 9B model needs no quantization on this GPU.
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
shortened to `clef-flash-9b`.

On 2026-12-20, on platform 5.10.7, the decision benchmark ran twice on one GPU. The GPU memory
under load was above the first booking, so the hardware booking was raised to the measured peak
with headroom. The node's metrics did not arrive during the runs, so the GPU, CPU and host
memory were sampled on the machine during the second run with the node's own formula; the
host memory was far below the first limit, so the CPU and memory limits were set from the
measurement by the catalog's rules.

## License

Apache License 2.0 (`licenses/source-0-LICENSE.txt`).
