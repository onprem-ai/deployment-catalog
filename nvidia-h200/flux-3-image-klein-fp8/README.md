# FLUX 3 Image Klein (FP8, prompt upsampler, one H200)

[`black-forest-labs/flux-3-image-klein`](https://huggingface.co/black-forest-labs/flux-3-image-klein/tree/3b767ff9b5261d71645e2ec49d87d298d955238d),
Black Forest Labs' distilled 16-step checkpoint with its own FP8 transformer (`variants/fp8r`),
together with the prompt upsampler
[`black-forest-labs/flux-3-image-klein-pup`](https://huggingface.co/black-forest-labs/flux-3-image-klein-pup/tree/a57899549f8f6f64c6c4d88db30827d496ff76d0),
on one H200 GPU with SGLang Diffusion.

## This profile

| | |
|---|---|
| GPUs | 1 x H200 |
| GPU memory booked | 120 GiB |
| GPU memory at the measured peak | 114.4 GiB (one 4096x4096 image); 67.9 GiB up to 2048x2048 |
| Services | `inference` (the image model) and `upsampler` (the caption writer), on the same GPU |
| Endpoints | `POST /v1/images/generations`, `POST /v1/images/edits` (1 to 10 reference images) |
| Steps | 16, no guidance |
| Requests at once | one image at a time; more requests wait in the queue |
| CPU limits | 8 cores for each service |
| Host memory limits | 24 GiB (`inference`), 16 GiB (`upsampler`); measured 3.4 GiB and 5.0 GiB once running |

A request sets `"enhance_prompt": true` to send its prompt through the upsampler first. It is off
by default, so a prompt that already is a full scene caption is sent as typed. Set it for every
short prompt: the model is trained on the upsampler's captions. The answer carries the caption
the image model received as `revised_prompt`. Images come back as JPEG.

## The model

Black Forest Labs [released FLUX 3 Image Klein on 15 October 2026](https://bfl.ai/blog/flux-3-image-klein):
a 5.6-billion-parameter open-weight model for text-to-image generation, image editing and
compositions from up to 10 reference images, with bounding boxes in the prompt to place elements.
The parameter count is the image transformer's; the text encoder, Qwen3-VL-4B-Instruct, is separate
([model card](https://huggingface.co/black-forest-labs/flux-3-image-klein)). In
[the company's own evaluations](https://bfl.ai/blog/flux-3-image-klein) it ranks first among open
models in text-to-image, multi-reference generation and image editing, as the smallest model of the
comparison. This profile runs the step-distilled checkpoint, which samples in 16 steps without
guidance and is, by the model card, the checkpoint behind the company's API.

The model is trained on full scene captions, so the publisher says to
[always run a prompt upsampler](https://huggingface.co/black-forest-labs/flux-3-image-klein):
a 9-billion-parameter vision-language model, fine-tuned from Qwen3.5-9B, that expands a short
request and its reference images into the caption the image model takes
([upsampler model card](https://huggingface.co/black-forest-labs/flux-3-image-klein-pup)).

Black Forest Labs was
[founded in 2024 by Robin Rombach, Patrick Esser and Andreas Blattmann, the original creators of Stable Diffusion](https://venturebeat.com/ai/black-forest-labs-launches-flux-2-ai-image-models-to-challenge-nano-banana),
and is [based in Freiburg, Germany](https://salesforceventures.com/perspectives/welcome-black-forest-labs/).

## Does it fit

Measured with `nvidia-smi` on one H200 (140.4 GiB) on 2026-12-14, on the committed `compose.yaml`:

| State | Whole GPU | Image model | Upsampler |
|---|---|---|---|
| Idle after the start | 47.7 GiB | 21.2 GiB | 26.5 GiB |
| Peak up to 1024x1024, 8 requests waiting | 48.0 GiB | 21.3 GiB | 26.6 GiB |
| Peak with 2048x2048 images, edits of a 2048x2048 reference, 10 references | 67.9 GiB | 41.2 GiB | 26.6 GiB |
| Peak with one 4096x4096 image | 114.4 GiB | 87.6 GiB | 26.6 GiB |

The image model keeps the memory of its largest request, so the booking covers the largest image
the model makes: 120 GiB, which leaves about 20 GiB of the H200. A second replica does not fit on
the same GPU. An installation that never asks for more than 2048x2048 uses 68 GiB.

Not measured: requests larger than 4096x4096, and several 4096x4096 references in one edit.

## Speed on one H200

There is no benchmark file kind for image models, so these figures are in the journal
(`journal/2026-12-14_first_deployment_and_tuning.md`), measured at the server's own port, with the
JPEG answer included, after a warm-up:

| Request | Time |
|---|---|
| 1024x1024 from a full caption | 0.94 s |
| 1024x1024 from a short prompt, with the upsampler | 2.32 s |
| Edit of one 1024x1024 reference, full caption | 2.00 s |
| Edit of one reference, with the upsampler | 4.07 s |
| Edit of two references, with the upsampler | 4.96 s |
| 2048x2048, with the upsampler | 7.2 s |
| Edit of a 2048x2048 reference, with the upsampler | 16.7 s |
| Edit of 10 references, with the upsampler | 28.2 s |
| 4096x4096, with the upsampler | 58 s |

Under load the image model serves one request at a time: 1.06 images per second at every
concurrency from 1 to 8 (full captions), and 0.43 to 0.61 images per second with the upsampler. The
start takes about 2 minutes with the weights on the machine's disk.

## Settings that differ from the recipe

The recipe is SGLang's [FLUX.3 cookbook](https://docs.sglang.io/cookbook/diffusion/FLUX/FLUX.3).

- **One GPU for both models.** The recipe starts the upsampler on a second GPU with
  `--mem-fraction-static 0.90`. Here it shares the GPU with the image model and takes 0.18
  (26.6 GiB, room for 81,000 tokens of context across its requests); 0.25 was not faster.
- **`--performance-mode speed`.** Every part of the image model stays on the GPU: 0.94 s instead of
  1.03 s for a 1024x1024 image, for about 6 GiB more GPU memory. It changes no arithmetic.
- **No request batching.** `--batching-max-size 4` gave 9% more images per second, but a batch of
  four 2048x2048 images took 112 GiB instead of 68 GiB, and two 4096x4096 images in one batch do
  not fit the GPU.
- **The upsampler's prompts are read from the mounted weights** (`protocol_source:
  /models/upsampler` in `container-files/flux3_pup.json`), so the image model's container needs no
  connection to Hugging Face.
- **`--enable-metrics`**, for the Prometheus figures at `/metrics`.

## How we deployed it

2026-12-13: the profile was written from the publisher's model card and SGLang's recipe. SGLang
1.0.0, the engine's own released image, serves FLUX 3 Image Klein without a patch. The image
model's repository is gated on Hugging Face: an inference node downloads it only with an access
token of an account that accepted the license.

2026-12-14: first start on one rented H200, with plain Docker Compose and exactly the listed files
(34,334,188,555 bytes). Both services were healthy on the first start. Generation, text in the
image, edits with one, two and ten references, and all of them with the upsampler answered
correctly; the pictures were looked at. Then one setting per round: request batching (9% more
throughput, dropped for its memory), `torch.compile` (every request failed inside PyTorch with the
FP8 transformer), the BF16 transformer (1.35 s per image against 1.03 s, so FP8 stays), the speed
preset (kept), attention autotune (no change), and a smaller memory share for the upsampler (kept).
The memory and the times in this README are from a clean start of the final compose file.

Still open: the profile has not run through a control plane, so the smoke test through the API
gateway and the download with the stored access token are not checked. This is why it stays
`experimental`.

## License

- `licenses/source-0-LICENSE.txt`: the FLUX Kommunity License v1.0, for the image model's weights.
  It allows non-commercial use, and commercial use of the outputs by Qualifying Users with less than
  US$5M in gross annualized revenue, affiliates included; every other commercial use needs a license
  from Black Forest Labs. Read the license before production use.
- `licenses/source-1-LICENSE.txt`: the Apache License 2.0, for the prompt upsampler and for the
  Qwen3-VL-4B-Instruct text encoder.
