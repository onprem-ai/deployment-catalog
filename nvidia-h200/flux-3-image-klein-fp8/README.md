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
| GPU memory booked | 72 GiB, an estimate for the first deployment (see "Does it fit") |
| Services | `inference` (the image model) and `upsampler` (the caption writer), on the same GPU |
| Endpoints | `POST /v1/images/generations`, `POST /v1/images/edits` (1 to 10 reference images) |
| Steps | 16, no guidance |
| CPU limits | 8 cores for each service |
| Host memory limits | 24 GiB (`inference`), 16 GiB (`upsampler`) |

A request sets `"enhance_prompt": true` to send its prompt through the upsampler first. It is off
by default, so a prompt that already is a full scene caption is sent as typed. Set it for every
short prompt: the model is trained on the upsampler's captions.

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

Not measured yet. The values in `ai-deploy.yaml` are estimates for the first deployment and are
replaced by a measurement of exactly the committed `compose.yaml`.

- The image model: the publisher measured a peak of 26 GB in FP8 at 1024x1024 with its reference
  code on a B200, without the upsampler
  ([reference code, Memory](https://github.com/black-forest-labs/flux-3-image-klein#memory)).
- The upsampler: its weights are 18.8 GB on disk in BF16, and the compose file gives its engine a
  quarter of the GPU (`--mem-fraction-static 0.25`, about 35 GiB of an H200).
- Booked: 72 GiB, which leaves about 59 GiB of the H200 unbooked.

Larger outputs and large reference images need more memory than a 1024x1024 request.

## Settings that differ from the recipe

The recipe is SGLang's [FLUX.3 cookbook](https://docs.sglang.io/cookbook/diffusion/FLUX/FLUX.3).

- **One GPU for both models.** The recipe starts the upsampler on a second GPU with
  `--mem-fraction-static 0.90`. Here it shares the GPU with the image model and takes 0.25.
- **The upsampler's prompts are read from the mounted weights** (`protocol_source:
  /models/upsampler` in `container-files/flux3_pup.json`), so the image model's container needs no
  connection to Hugging Face.

## How we deployed it

2026-12-13: the profile was written from the publisher's model card and SGLang's recipe and has
not run yet. SGLang 1.0.0 is the engine's own released image and serves FLUX 3 Image Klein without
a patch. The image model's repository is gated on Hugging Face: an inference node downloads it only
with an access token of an account that accepted the license. The next step is the first start on
one H200, the answer checks for generation, editing and the upsampler, and the memory measurement.

## License

- `licenses/source-0-LICENSE.txt`: the FLUX Kommunity License v1.0, for the image model's weights.
  It allows non-commercial use, and commercial use of the outputs by Qualifying Users with less than
  US$5M in gross annualized revenue, affiliates included; every other commercial use needs a license
  from Black Forest Labs. Read the license before production use.
- `licenses/source-1-LICENSE.txt`: the Apache License 2.0, for the prompt upsampler and for the
  Qwen3-VL-4B-Instruct text encoder.
