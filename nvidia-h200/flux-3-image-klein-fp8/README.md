# FLUX 3 Image Klein (FP8, prompt upsampler, up to 4096x4096, one H200)

[`black-forest-labs/flux-3-image-klein`](https://huggingface.co/black-forest-labs/flux-3-image-klein/tree/3b767ff9b5261d71645e2ec49d87d298d955238d),
Black Forest Labs' distilled 16-step checkpoint with its own FP8 transformer (`variants/fp8r`),
together with the prompt upsampler
[`black-forest-labs/flux-3-image-klein-pup`](https://huggingface.co/black-forest-labs/flux-3-image-klein-pup/tree/a57899549f8f6f64c6c4d88db30827d496ff76d0),
on one H200 GPU with SGLang Diffusion. This profile makes images up to 4096x4096. The profile [`flux-3-image-klein-fp8-2k`](../flux-3-image-klein-fp8-2k/README.md) is the same model for images up to 2048x2048 and books 70 GiB in place of 113 GiB.

## This profile

| | |
|---|---|
| GPUs | 1 x H200 |
| GPU memory booked | 113 GiB |
| GPU memory at the measured peak | 110.9 GiB (4096x4096 images and edits); 64.2 GiB up to 2048x2048 |
| Image size | up to 4096x4096 |
| GPU memory limits | the image model's allocator stops at 88 GiB; the upsampler's caches have fixed sizes |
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
while another process held 26.6 GiB of the same GPU:

| State | This replica | Image model | Upsampler |
|---|---|---|---|
| Idle after the start | 43.6 GiB | 20.6 GiB | 23.0 GiB |
| Peak up to 2048x2048: images, edits of 2048x2048 references, 10 references | 64.2 GiB | 40.8 GiB | 23.4 GiB |
| Peak with 4096x4096 images and edits of a 4096x4096 reference | 110.9 GiB | 87.5 GiB | 23.4 GiB |

Both services have a fixed limit. The image model's allocator stops at 88 GiB, so the replica
stays below its booking of 113 GiB whatever is requested. The upsampler's caches have fixed sizes,
so it takes the same 23 GiB on an empty GPU and on a GPU that other replicas use. The booking
leaves 27 GiB of the H200: a replica that books up to 27 GiB runs next to this one, and the test
above ran that way. After 4096x4096 requests the image model keeps about 79 GiB until it restarts.

Without the limit the image model does not stop at its first peak: it took 86.4 GiB for the first
4096x4096 image and grew to 111.5 GiB over the next four large requests. With the limit at 88 GiB the first 4096x4096 image
takes the same time, and the following ones take 12 to 20% longer. A limit of 100 GiB has no such
cost, and a limit of 76 GiB makes every 4096x4096 request 35 to 65% slower.

Not measured: requests larger than 4096x4096, and several 4096x4096 references in one edit.

## Speed on one H200

There is no benchmark file kind for image models, so these figures are in the journal
(`journal/2026-12-15_memory_limits_and_shared_gpu.md`), measured at the server's own port, with the
JPEG answer included, after a warm-up:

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
| 2048x4096 from a full caption | 16.8 s |
| 4096x4096, with the upsampler, the first one | 58 s |
| 4096x4096, a following one | 94 s |
| Edit of a 4096x4096 reference, with the upsampler | 113 s |

Under load the image model serves one request at a time: 1.09 to 1.10 images per second at every
concurrency from 1 to 8 (full captions), and 0.41 to 0.54 images per second with the upsampler. The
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
- **A GPU memory limit for the image model** (`SGLANG_DIFFUSION_TEST_CAP_DEVICE_MEMORY_GIB: "88"`).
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

2026-12-13: the profile was written from the publisher's model card and SGLang's recipe. SGLang
1.0.0, the engine's own released image, serves FLUX 3 Image Klein without a patch. The image
model's repository is gated on Hugging Face: an inference node downloads it only with an access
token of an account that accepted the license.

2026-12-14: first start on one rented H200, with plain Docker Compose. Generation, text in the
image, and edits with one, two and ten references answered correctly; the pictures were looked at.
One setting per round: request batching (dropped for its memory), `torch.compile` (every request
failed), the BF16 transformer (slower than FP8), the speed preset (kept).

2026-12-15: a first deployment through a control plane, on a GPU that already ran another model,
did not start: the upsampler's memory share was a share of the free memory, and too small there.
On a rented H200 the failure was reproduced with 40 GiB of the GPU taken. The upsampler got fixed
cache sizes and the image model a memory limit of 88 GiB, after runs at 76, 88 and 100 GiB. CPU
and host memory were measured for the first time: both services use about one core and 3.6 and
5.3 GiB, so the limits went from 8 cores and 40 GiB to 6 and 2 cores and 14 GiB. The final file
was measured next to a process that held 26.6 GiB of the GPU. A second profile for images up to
2048x2048 was split off.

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
