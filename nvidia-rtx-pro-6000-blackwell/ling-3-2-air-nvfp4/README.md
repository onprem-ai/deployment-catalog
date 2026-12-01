# Ling 3.2 Air (NVFP4, MTP, 256K context, 1× GPU)

[`inclusionAI/Ling-3.2-air`](https://huggingface.co/inclusionAI/Ling-3.2-air) in the NVFP4 build
[`primitive-ai/Ling-3.2-air-NVFP4`](https://huggingface.co/primitive-ai/Ling-3.2-air-NVFP4), on
one RTX PRO 6000 Blackwell with vLLM, the model's 262,144-token context, MTP speculative
decoding.

## The model

Ling-3.2-air was released on 23 November 2026 by
[inclusionAI, the Ant Ling team at Ant Group in China](https://plotly.com/blog/ling-3-2-air-plotly-data-analytics-bench/),
with [open weights under the MIT license](https://technode.com/2026/11/25/ant-releases-ling-3-2-air-multimodal-model-under-mit-license/)
for text, image and video input. Its [model card](https://huggingface.co/inclusionAI/Ling-3.2-air)
describes a hybrid-linear mixture-of-experts model with 124B total and 5.5B active parameters that
shares Ling-3.0-flash-VL's native multimodal architecture, and reports its AutomationBench-AA score
rising from 15.7% to 61% over that predecessor, with stronger reasoning over professional documents.
These are Ant's own numbers; on
[Plotly's independent data-analysis test](https://plotly.com/blog/ling-3-2-air-plotly-data-analytics-bench/)
the model often fell into repeated text before reaching an answer.

## Measured (1 × RTX PRO 6000 Blackwell Server Edition, 2026-11-27 and 2026-11-28)

| | One request | Plateau |
|---|---|---|
| Real coding prompts (`coding-greedy`, probe) | 174 tokens per second | 605 at 8 requests; 686 at 32 |
| Short prompts, long answers (`max-decode`) | 150 tokens per second | 598–619 at 12 to 32 requests |
| Mixed lengths (`mixed-load`) | 114 tokens per second | 511–531 at 12 to 40 requests |
| 8,192-token prompts (`max-prefill`) | 9,695 prefill tokens per second | 16,463–16,856 at 8 to 32 requests |

- No failed request in the benchmark (`benchmarks/2026-11-28-2115Z-llmperfbench.yaml`, this image).
  Another model was started on the host's other GPU during that run.
  `benchmarks/2026-11-27-0637Z-llmperfbench.yaml` is the same engine and flags with the
  processor code from a second download, on a quiet host: the same figures within a few
  percent, and 140 tokens per second for one `mixed-load` request.
- Ready 3.3 to 4.4 minutes after a deploy.
- Answers: image input, 24 of 24 known answers, thinking on and off, parallel tool calls and
  an answer from their results, a hidden code found in a 249,609-token prompt (31 s). The same
  checks pass through the API gateway.
- GPU memory: 72.90 GiB of weights and a 6.49 GiB KV cache of 421,486 tokens; peak 94.19 GiB.

**MTP is a choice.** With it, one request decodes 174 tokens per second instead of 105 and
eight requests 605 instead of 460. It costs KV cache: the pool holds 421,486 tokens (1.6
requests of the full context) instead of 1,430,200, and at 32 requests the throughput is 686
instead of 923. For many requests at once, or several long ones, delete the
`--speculative-config` line in `compose.yaml`.

## What is downloaded from where

| Download | Repository | Files |
|---|---|---|
| the weights | `primitive-ai/Ling-3.2-air-NVFP4` at `a01b9c21` | 44 `.safetensors`, 7 `.json`, `chat_template.jinja`. **No Python file.** |
| in the image | `inclusionAI/Ling-3.2-air` at `ff099487` (the publisher) | 4 of the model's 7 `.py` files: the image and chat processor |

- The model needs `--trust-remote-code` for its processor: `processing_bailingmm2.py`,
  `image_processing_bailingmm2.py` and the two helper files they import, `bailingmm_utils.py`
  and `bailingmm_utils_video.py`. Without them, or without the flag, the engine fails with
  `Failed to load the processor`. The other three (`modeling_bailing_moe_v3_vl.py`,
  `configuration_bailing_moe_v3_vl.py`, `tokenization_bailing.py`) are not used: with
  only these four the engine starts and passes every check, image input included.
- The four files are part of the image (`runtime/Dockerfile`: fetched from the publisher's
  repository at the pinned revision, each checked by SHA-256, in `/opt/ling-processor`), so
  the weights download holds nothing that can run code. The start command links them beside
  the checkpoint's `config.json`.
- They are the publisher's files, not the third party's. On 2026-11-26 they have the same
  git blob id in both repositories.
- Of primitive-ai's non-tensor files, `chat_template.jinja`, `tokenizer.json`,
  `tokenizer_config.json`, `generation_config.json`, `preprocessor_config.json` and
  `special_tokens_map.json` are also identical to the publisher's. `config.json` (the
  compressed-tensors quantization block) and `model.safetensors.index.json` differ, as a
  re-quantized build must.
- Safetensors files hold tensors only and cannot run code.
- The four Python files were read in full on 2026-11-28: image, video and chat
  preprocessing; no subprocess, `eval`, pickle, disk write, telemetry or credential read.
  Two things to know:
  - `bailingmm_utils.py` has helpers that fetch a URL (`requests.get`, no timeout or
    allowlist) or open a local path when they are given a string instead of an image
    (`fetch_image`, `fetch_audio`, the video loaders). The processor's own call does not use
    them, and vLLM hands it decoded images, not strings; nothing in the files enforces that.
  - `bailingmm_utils_video.py` reads tuning values from the environment when it is imported
    (`MAX_TOKENS`, `MAX_FPS`, `FRAME_FACTOR` and others) and parses them as numbers: a
    container environment that sets `MAX_TOKENS` to something else stops the start.

## The build, as primitive-ai reports it

- 77.9 GB against 129.3 GB for the FP8 release. The 512 routed experts of every MoE layer are
  NVFP4 (weights and, at runtime, activations); attention, shared experts, dense MLPs, routers,
  vision tower, embeddings and LM head are BF16.
- Made from the FP8 release (inclusionAI publishes no BF16), so its accuracy is measured
  against FP8: top-1 agreement 95.9%, and knowledge / tool-call / abstain scores of 89.9 / 79.8
  / 80.0 against FP8's 90.3 / 75.8 / 79.2, which it calls level within run-to-run noise.
- One RTX PRO 6000 Blackwell, 32,768-token window, `--gpu-memory-utilization 0.92`, no MTP: KV
  pool 1,022,829 tokens, 100.6 tokens per second for one request, 593 at 32 at once.

primitive-ai is a verified organisation on Hugging Face, which says who it is, not how good the
build is. Its accuracy comparison is not reproduced; its speed without MTP is (105–110 tokens
per second for one request here). The publisher's own FP8 release (120 GiB) fits two of
these GPUs and is the route without a third party.

## What the first runs showed

- **The image.** primitive-ai's card names a `nightly-a2bcb565…` tag that Docker Hub does not
  have; this profile pins `cu134-nightly-a2bcb565…`, the tag that exists for that vLLM commit.
  It serves the model.
- **The context needs `--max-num-seqs`.** With vLLM's default of 1,024 sequences the engine
  ran out of memory at 262,144 tokens and refused to start at 65,536; with 64 sequences the
  full context starts.
- **No FP8 KV cache.** With `--kv-cache-dtype fp8` the engine does not start on this GPU
  (a Triton kernel needs more shared memory than the GPU has).
- **The split model directory works, and the Python files are needed.** The two downloads are
  linked into one directory at start. Without the publisher's Python files and
  `--trust-remote-code` the engine fails to load the image processor.

## Before this profile is more than a draft

1. Compare its answers with inclusionAI's FP8 release (two GPUs): the build's accuracy
   figures are its maker's.
2. Decide MTP on or off for your load (see above).

## Checker

No errors, no warnings, no hints (33 rules passed).

## License

MIT, the base model's license, kept by the NVFP4 build. Neither repository carries a license
file; the cards state it.
