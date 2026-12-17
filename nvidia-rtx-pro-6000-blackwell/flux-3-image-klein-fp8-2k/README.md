# FLUX 3 Image Klein (FP8, prompt upsampler, up to 2048x2048, one RTX PRO 6000)

[`black-forest-labs/flux-3-image-klein`](https://huggingface.co/black-forest-labs/flux-3-image-klein/tree/3b767ff9b5261d71645e2ec49d87d298d955238d),
Black Forest Labs' distilled 16-step checkpoint with its own FP8 transformer (`variants/fp8r`),
together with the prompt upsampler
[`black-forest-labs/flux-3-image-klein-pup`](https://huggingface.co/black-forest-labs/flux-3-image-klein-pup/tree/a57899549f8f6f64c6c4d88db30827d496ff76d0),
on one RTX PRO 6000 Blackwell GPU with SGLang Diffusion. This profile makes images up to 2048x2048 and leaves 26 GiB of the GPU to other models. The profile [`flux-3-image-klein-fp8`](../flux-3-image-klein-fp8/README.md) is the same model for images up to 4096x4096 and books 92 GiB in place of 70 GiB.

## This profile

| | |
|---|---|
| GPUs | 1 x RTX PRO 6000 Blackwell (96 GiB) |
| GPU memory booked | 70 GiB |
| GPU memory at the measured peak | 68.5 GiB (a 4096x4096 request at the limit); 66.5 GiB up to 2048x2048 |
| Image size | up to 2048x2048 at full speed; a 4096x4096 request is refused |
| GPU memory limits | the image model's allocator stops at 44 GiB; the upsampler's caches have fixed sizes |
| Services | `inference` (the image model) and `upsampler` (the caption writer), on the same GPU |
| Endpoints | `POST /v1/images/generations`, `POST /v1/images/edits` (1 to 10 reference images) |
| Steps | 16, no guidance |
| Requests at once | one image at a time; more requests wait in the queue |
| CPU limits | 6 cores (`inference`), 2 cores (`upsampler`); measured 1.1 and 1.1 cores under load |
| Host memory limits | 6 GiB (`inference`), 8 GiB (`upsampler`); measured peaks 2.2 GiB and 4.0 GiB |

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

Measured on 2026-12-17 through a control plane (release 5.10.5), on one RTX PRO 6000 Blackwell
Server Edition (95.6 GiB) of an inference node whose other GPU served another model. The GPU
memory of each container was read with `inference_nodes_compute_devices_read` (`inspect_processes`)
every few seconds:

| State | This replica | Image model | Upsampler |
|---|---|---|---|
| Images and edits up to 2048x2048 (one and two references), with and without the upsampler | 66.5 GiB | 43.0 GiB | 23.7 GiB |
| A 4096x4096 request, at the limit | 68.5 GiB | 44.8 GiB | 23.7 GiB |

The image model's allocator stops at 44 GiB, so the replica stays below its booking of 70 GiB
whatever is requested, and 26 GiB of the GPU stay free for other replicas. A 4096x4096 request
reaches the limit and fails with HTTP 500 after about 2 minutes; the next requests are served
normally. For such sizes use [`flux-3-image-klein-fp8`](../flux-3-image-klein-fp8/README.md).

Not measured on this GPU: edits of 10 references, and sizes between 2048x2048 and 4096x4096.

## Speed on one RTX PRO 6000

There is no benchmark file kind for image models, so these figures are in the journal
(`journal/2026-12-17_rtx_pro_6000_through_a_control_plane.md`). They are measured through the
control plane's API gateway, one request at a time, with the JPEG answer included:

| Request | Time |
|---|---|
| 1024x1024 from a full caption | 1.8 s |
| 1024x1024, with the upsampler | 6.0 s |
| 2048x1024, with the upsampler | 7.7 s |
| 2048x2048 from a full caption | 10.6 s |
| 2048x2048, with the upsampler | 14.5 s |
| Edit of two references to 2048x2048 | 19.0 s |
| Edit of one reference to 2048x2048, with the upsampler | 33.5 s |
| 4096x4096 | refused with HTTP 500 after 120 s |

The start takes about 2 minutes with the weights on the machine's disk.

## Settings that differ from the recipe

The recipe is SGLang's [FLUX.3 cookbook](https://docs.sglang.io/cookbook/diffusion/FLUX/FLUX.3).
The rounds behind these settings ran on the H200; the figures below are from there.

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

2026-12-13 to 2026-12-16: the profile was written and tuned on one rented H200, as
[`nvidia-h200/flux-3-image-klein-fp8-2k`](../../nvidia-h200/flux-3-image-klein-fp8-2k/README.md) (its
journal has every round). SGLang 1.0.0, the engine's own released image, serves FLUX 3 Image Klein
without a patch. The image model's repository is gated on Hugging Face: an inference node downloads
it only with an access token of an account that accepted the license.

2026-12-17: this copy for the RTX PRO 6000 was deployed through a control plane on an inference
node with two RTX PRO 6000 Blackwell Server Edition GPUs, on the GPU that no other model used. It
started in about 2 minutes, and every request up to 2048x2048 answered correctly; the pictures were
looked at. The H200 profile's GPU memory limit of 44 GiB and booking of 70 GiB fit unchanged. CPU
and host memory were read from the metrics store on the profile for 4096x4096, which runs the same
containers: the H200 profile's limits fit and stay.

The profile stays `experimental` until it has run for a customer.

## License

- `licenses/source-0-LICENSE.txt`: the FLUX Kommunity License v1.0, for the image model's weights.
  It allows non-commercial use, and commercial use of the outputs by Qualifying Users with less than
  US$5M in gross annualized revenue, affiliates included; every other commercial use needs a license
  from Black Forest Labs. Read the license before production use.
- `licenses/source-1-LICENSE.txt`: the Apache License 2.0, for the prompt upsampler and for the
  Qwen3-VL-4B-Instruct text encoder.
