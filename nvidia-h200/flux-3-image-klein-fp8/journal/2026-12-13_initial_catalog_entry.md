# 2026-12-13 - Initial Catalog Entry for One H200

**Goal:** An experimental card for `black-forest-labs/flux-3-image-klein` with its prompt upsampler
on one H200.

## Research

- Image model repository at `3b767ff9b5261d71645e2ec49d87d298d955238d`: FLUX Kommunity License
  v1.0, gated (the license must be accepted on Hugging Face; without a token every file but
  `LICENSE.md` answers 401). Released 2026-10-15
  ([blog](https://bfl.ai/blog/flux-3-image-klein)). The repository holds the BF16 transformer
  (11.1 GB), the FP8 (`variants/fp8r`, 6.3 GB) and NVFP4 variants, the autoencoder and the
  Qwen3-VL-4B-Instruct text encoder (8.9 GB).
- Upsampler repository at `a57899549f8f6f64c6c4d88db30827d496ff76d0`: Apache-2.0, not gated, one
  BF16 `model.safetensors` of 18.8 GB, a Qwen3.5-9B fine-tune. Its `system_prompts.json` holds the
  prompts for text-to-image and editing.
- The files the card lists are 34,334,188,555 bytes: 15,494,450,066 for the image model (root
  `config.json` and `manifest.json`, `ae.safetensors`, `text_encoder/`, `variants/fp8r/`) and
  18,839,738,489 for the upsampler.
- Engine: SGLang Diffusion. FLUX 3 Image Klein support came with v0.5.23; the card pins the
  released `lmsysorg/sglang:v1.0.0`. One server answers `POST /v1/images/generations` and
  `POST /v1/images/edits`; with `--prompt-enhancer-config` it calls the upsampler itself for a
  request with `enhance_prompt: true`
  ([cookbook](https://docs.sglang.io/cookbook/diffusion/FLUX/FLUX.3)).
- SGLang's own H200 figures are for the base checkpoint (50 steps): 7.09 s in BF16 and 5.15 s in
  FP8R for a 1024x1024 image. The publisher quotes about 3 s per 1 MP image for the distilled
  checkpoint on one H200.

## Decisions

- `experimental`: not deployed yet.
- Distilled checkpoint with the FP8 transformer: the checkpoint for serving, and FP8 runs on
  Hopper. NVFP4 needs a Blackwell GPU and is left out of the file list, as is the BF16 transformer.
- The upsampler is a second service of the replica on the same GPU, reached by the image model
  only. `enhance_prompt` stays the engine's default (off), so a client that sends full captions
  keeps control; the smoke test sets it and so checks both services.
- Bookings: hardware 72 GiB, host memory 40 GiB. Estimates for the first deployment, replaced
  by a measurement.

## Not verified

- Nothing ran. Open points for the first start: whether the image server needs a file the list
  leaves out (the root `model.safetensors`, `modular_model_index.json`), the health path of the
  image server, the upsampler's memory share, and the host memory of both services.

## Next

- First start on one H200 with the committed `compose.yaml`; answer checks for generation, an
  edit with one and with several references, and both with `enhance_prompt`.
- Measure GPU and host memory and replace the estimates.
