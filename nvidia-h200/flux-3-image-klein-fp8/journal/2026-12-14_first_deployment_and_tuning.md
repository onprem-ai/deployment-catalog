# 2026-12-14 - First Deployment and Tuning on One H200

**Goal:** Start the card as written, check its answers, tune it, and replace the estimates by
measurements.

## Setup

- One rented H200 (143,771 MiB by `nvidia-smi`, driver 580.196.07, 16 vCPU, 200 GiB host memory),
  Docker 29.10 with Compose 5.8. The card's `compose.yaml` ran with plain Docker Compose; a second
  file only bound the two weight directories and published the ports on the machine itself. No
  control plane.
- Weights: exactly the files `ai-deploy.yaml` lists, downloaded with a token of an account that
  accepted the license: 15,494,450,066 and 18,839,738,489 bytes, as the card says.
- Image `lmsysorg/sglang:v1.0.0` at the pinned digest: sglang 1.0.0, torch 2.14.1+cu130,
  transformers 5.19.0, flashinfer 0.7.4.

## First start

- Both services healthy on the first start, 2 minutes after `up`. None of the open points of the
  first entry was a problem: the listed files are enough (the root BF16 `model.safetensors` is not
  needed with `--model-variant fp8r`), and both servers answer `/health`.
- The image server chose the FlashAttention backend itself.

## Answer checks

All HTTP 200, and the pictures were looked at:

- Text to image from a full caption, and from a short prompt with and without `enhance_prompt`.
  With it, the answer's `revised_prompt` is the upsampler's caption (230 words for "A red fox
  standing in fresh snow").
- Text in the image: a sign reading "OPEN TILL MIDNIGHT" was rendered without an error.
- Edit of one reference (a scarf put on the fox): the rest of the picture stayed.
- Edit of two references: two of three prompts composed the fox in front of the shop window. One
  prompt at one seed returned the first reference unchanged.
- Edit of 10 references, an edit of a 2048x2048 reference, 2048x2048 and 4096x4096 images.
- Answers are JPEG, also with `response_format: b64_json`.

## Tuning, one setting per round

16 requests of 1024x1024 per level, full captions unless said, images per second at 1 / 4 / 8
requests at once:

| Round | 1 | 4 | 8 | With upsampler, 8 | Result |
|---|---|---|---|---|---|
| Baseline (card as first written) | 0.97 | 0.98 | 0.97 | 0.59 | one image at a time |
| `--batching-max-size 4` | 0.97 | 1.07 | 1.07 | 0.75 | dropped, see below |
| `--batching-max-size 8` | 0.97 | 1.07 | 1.07 | 0.80 | no gain over 4, 16 GiB more |
| `--enable-torch-compile` | failed | | | | every request: `RuntimeError: Expected !size_bytes_is_heap_allocated_ to be true` |
| BF16 transformer, batching 4 | 0.74 | 0.81 | 0.81 | 0.61 | slower than FP8: 1.35 s against 1.03 s per image |
| `--performance-mode speed`, batching 4 | 1.06 | 1.09 | 1.09 | 0.76 | kept: 0.94 s per image |
| `--enable-attention-backend-autotune`, batching 4 | 0.97 | 1.07 | 1.07 | 0.75 | no change |
| Upsampler `--mem-fraction-static 0.18` in place of 0.25 | | | | 0.76 | kept: same speed, 9.8 GiB less |
| Final: speed preset, no batching | 1.06 | 1.06 | 1.07 | 0.61 | the committed file |

Why batching was dropped: with `--batching-max-size 4`, four 2048x2048 requests at once peaked at
114,900 MiB on the whole GPU, against 69,518 MiB without batching, and one 4096x4096 image alone
takes 117,100 MiB, so two in one batch cannot fit. The gain was 9% on full captions.
`--batching-max-size 2` peaked at 96,444 MiB for the same four requests.

## Final measurement

A clean `down -v` and `up` of the committed `compose.yaml` (SHA-256 `eb5f2dc7...7ac7ba09`).

- Healthy after 116 s.
- GPU memory, `nvidia-smi`: idle 48,821 MiB (image server 21,062 + 616 MiB, upsampler 27,122 MiB).
  Peak with requests up to 2048x2048, an edit of a 2048x2048 reference and 10 references: 69,518
  MiB. Peak with one 4096x4096 image: 117,100 MiB (image server 88,932 + 722 MiB). The image
  server keeps its peak after the request.
- Times, median of 3 to 5 warmed requests: 0.94 s (1024x1024, full caption), 2.32 s (short prompt
  with the upsampler), 2.00 s (edit of one reference), 4.07 s and 4.96 s (edit of one and of two
  references with the upsampler), 7.2 s (2048x2048), 16.7 s (edit of a 2048x2048 reference),
  28.2 s (10 references), 58 s (4096x4096).
- Host memory once running: 3.4 GiB (`inference`), 5.0 GiB (`upsampler`). The peak while the
  weights load was not sampled, so the limits stay at the first values.

## Decisions

- Hardware booking 120 GiB: the 4096x4096 peak of 114.4 GiB and a margin.
- `experimental` stays: the profile has not run through a control plane.

## Findings for later

- The image server writes every output to `outputs/` and every upload to `inputs/uploads` in its
  container (134 files, 22 MB after this session). A replica that runs for long fills its
  container's disk; look for an engine option to turn it off.
- A way to refuse or cap very large sizes would let the profile book 68 GiB in place of 120 GiB.

## Next

- Deploy through a control plane with a stored Hugging Face access token; run the smoke test
  through the API gateway.
- Measure host memory during the start and lower the limits.
