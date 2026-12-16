# FLUX 3 Image Klein (FP8, prompt upsampler, up to 2048x2048, one H200)

[`black-forest-labs/flux-3-image-klein`](https://huggingface.co/black-forest-labs/flux-3-image-klein/tree/3b767ff9b5261d71645e2ec49d87d298d955238d),
Black Forest Labs' distilled 16-step checkpoint with its own FP8 transformer (`variants/fp8r`),
together with the prompt upsampler
[`black-forest-labs/flux-3-image-klein-pup`](https://huggingface.co/black-forest-labs/flux-3-image-klein-pup/tree/a57899549f8f6f64c6c4d88db30827d496ff76d0),
on one H200 GPU with SGLang Diffusion. This profile makes images up to 2048x2048 and leaves half of the GPU to other models. The profile [`flux-3-image-klein-fp8`](../flux-3-image-klein-fp8/README.md) is the same model for images up to 4096x4096 and books 113 GiB in place of 70 GiB.

## This profile

| | |
|---|---|
| GPUs | 1 x H200 |
| GPU memory booked | 70 GiB |
| GPU memory at the measured peak | 68.3 GiB (a 2048x4096 image at the limit); 64.2 GiB up to 2048x2048 |
| Image size | up to 2048x2048 at full speed; a 4096x4096 request is refused |
| GPU memory limits | the image model's allocator stops at 44 GiB; the upsampler's caches have fixed sizes |
| Services | `inference` (the image model) and `upsampler` (the caption writer), on the same GPU |
| Endpoints | `POST /v1/images/generations`, `POST /v1/images/edits` (1 to 10 reference images) |
| Steps | 16, no guidance |
| Requests at once | one image at a time; more requests wait in the queue |
| CPU limits | 6 cores (`inference`), 2 cores (`upsampler`); measured 1.3 and 1.0 cores under load |
| Host memory limits | 6 GiB (`inference`), 8 GiB (`upsampler`); measured peaks 3.6 GiB and 5.3 GiB |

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

Measured with `nvidia-smi` on one H200 (140.4 GiB) on 2026-12-15, on the committed `compose.yaml`,
while another process held 69.6 GiB of the same GPU:

| State | This replica | Image model | Upsampler |
|---|---|---|---|
| Idle after the start | 43.6 GiB | 20.6 GiB | 23.0 GiB |
| Peak up to 2048x2048: images, edits of 2048x2048 references, 10 references | 64.2 GiB | 40.8 GiB | 23.4 GiB |
| Peak with larger requests at the limit (3072x3072, 2048x4096) | 68.3 GiB | 44.9 GiB | 23.4 GiB |

Both services have a fixed limit. The image model's allocator stops at 44 GiB, so the replica
stays below its booking of 70 GiB whatever is requested. The upsampler's caches have fixed sizes,
so it takes the same 23 GiB on an empty GPU and on a GPU that other replicas use. The booking
leaves 70 GiB of the H200 to other replicas, and the test above ran with 69.6 GiB taken.

Images up to 2048x2048 run at the same speed as without the limit. A larger request reaches the
limit: a 4096x4096 image fails with HTTP 500 after about 90 seconds, and the server keeps serving
the next requests. A 2048x4096 image is made in 32 s (17 s on the profile for 4096x4096), a 3072x3072 image in 42 s.
For such sizes use [`flux-3-image-klein-fp8`](../flux-3-image-klein-fp8/README.md).

## Speed on one H200

There is no benchmark file kind for image models, so these figures are in the journal
(`journal/2026-12-15_initial_2k_profile.md`), measured at the server's own port, with the JPEG
answer included, after a warm-up:

| Request | Time |
|---|---|
| 1024x1024 from a full caption | 0.90 s |
| 1024x1024 from a short prompt, with the upsampler | 2.42 s |
| Edit of one 1024x1024 reference, full caption | 2.02 s |
| Edit of one reference, with the upsampler | 3.40 s |
| Edit of two references, with the upsampler | 4.88 s |
| 2048x2048, with the upsampler | 7.3 s |
| Edit of a 2048x2048 reference, with the upsampler | 16.7 s |
| Edit of two 2048x2048 references, with the upsampler | 11.4 s |
| Edit of 10 references, with the upsampler | 28.0 s |
| 3072x3072 from a full caption, at the memory limit | 42 s |
| 2048x4096 from a full caption, at the memory limit | 32 s |
| 4096x4096 | refused with HTTP 500 after 89 s |

Under load the image model serves one request at a time: 1.09 to 1.10 images per second at every
concurrency from 1 to 8 (full captions), and 0.41 to 0.55 images per second with the upsampler. The
start takes about 2 minutes with the weights on the machine's disk.

## Settings that differ from the recipe

The recipe is SGLang's [FLUX.3 cookbook](https://docs.sglang.io/cookbook/diffusion/FLUX/FLUX.3).

- **One GPU for both models.** The recipe starts the upsampler on a second GPU with
  `--mem-fraction-static 0.90`. Here it shares the GPU with the image model.
- **Fixed cache sizes for the upsampler.** SGLang takes `--mem-fraction-static` as a share of the
  memory that is free when the engine starts, so a share alone gives a different size on every
  GPU, and with 40 GiB of the GPU taken the upsampler did not start at all. `--max-total-tokens
  32768`, `--max-mamba-cache-size 20` and `--max-running-requests 4` fix the sizes (23 GiB with
  the weights). Twice these sizes was not faster.
- **A GPU memory limit for the image model** (`SGLANG_DIFFUSION_TEST_CAP_DEVICE_MEMORY_GIB: "44"`).
  The engine has no option to refuse a large image, and without a limit the image model grows
  with every larger request. The variable is the engine's own hook for its tests; it sets
  PyTorch's memory limit for the process.
- **`--performance-mode speed`.** Every part of the image model stays on the GPU: 0.94 s instead of
  1.03 s for a 1024x1024 image, for about 6 GiB more GPU memory. It changes no arithmetic.
- **No request batching.** `--batching-max-size 4` gave 9% more images per second, but a batch of
  four 2048x2048 images took 112 GiB instead of 68 GiB.
- **The upsampler's prompts are read from the mounted weights** (`protocol_source:
  /models/upsampler` in `container-files/flux3_pup.json`), so the image model's container needs no
  connection to Hugging Face.
- **`--enable-metrics`**, for the Prometheus figures at `/metrics`.

## How we deployed it

2026-12-13 and 2026-12-14: the profile for images up to 4096x4096,
[`flux-3-image-klein-fp8`](../flux-3-image-klein-fp8/README.md), was written from the publisher's
model card and SGLang's recipe and tuned on one rented H200. SGLang 1.0.0, the engine's own
released image, serves FLUX 3 Image Klein without a patch. The image model's repository is gated
on Hugging Face: an inference node downloads it only with an access token of an account that
accepted the license.

2026-12-15: that profile booked 120 GiB of the H200 for its largest image, and its upsampler did
not start on a GPU that another model already used. This profile was split off for installations
that never need more than 2048x2048. On a rented H200 the upsampler got fixed cache sizes, so it
starts and takes 23 GiB whatever else runs on the GPU, and the image model got a memory limit of
44 GiB: every request up to 2048x2048 runs at the same speed as without it, and a 4096x4096
request is refused while the server keeps serving. CPU and host memory were measured: both
services use about one core and 3.6 and 5.3 GiB. The final file was measured next to a process
that held 69.6 GiB of the GPU, with every answer checked and the pictures looked at.

2026-12-16: deployed through a control plane (release 5.10.5) on a rented H200 joined as an
inference node. The profile now names its image server as `engine: sglang-diffusion`: with
`engine: sglang` the inference node waited for a log line this server never prints, and the
replica failed after 30 minutes in model loading. With the new name the replica was ready about 2
minutes after its containers started, and the smoke test's request, sent by hand through the API
gateway, passed. The control plane does not run this smoke test itself yet: it runs a passthrough
API's smoke test only when the API declares one endpoint, and this one declares two.

The profile stays `experimental` until it has run for a customer.

## License

- `licenses/source-0-LICENSE.txt`: the FLUX Kommunity License v1.0, for the image model's weights.
  It allows non-commercial use, and commercial use of the outputs by Qualifying Users with less than
  US$5M in gross annualized revenue, affiliates included; every other commercial use needs a license
  from Black Forest Labs. Read the license before production use.
- `licenses/source-1-LICENSE.txt`: the Apache License 2.0, for the prompt upsampler and for the
  Qwen3-VL-4B-Instruct text encoder.
