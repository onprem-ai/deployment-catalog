# 2026-12-16 - Deployed Through a Control Plane

**Goal:** Deploy the profile the way an operator does, through a control plane and its API
gateway, and find why a replica failed after 30 minutes in model loading.

## Setup

One rented H200 (143,771 MiB, driver 580.196.07, Ubuntu 24.04, Docker 29.10.0), installed as an
inference node with the control plane's install command and joined to a control plane of release
5.10.5. Every step went through the control plane's MCP endpoint: the deploy, the downloads, the
replica's phases. Requests went through the API gateway with an API gateway key.

## The failure

With `engine: sglang` the image server was ready about 2 minutes after its start ("The server is
fired up and ready to roll!"), but the replica stayed in model loading with "Loading model
weights: inference: loading" and failed at the 1800 s limit. The inference node waits there for
the log line it knows for the engine, and for `sglang` that is `Load weight end.`. SGLang prints
that line only in its text runtime (`python/sglang/srt/`); the SGLang Diffusion server
(`python/sglang/multimodal_gen/`) never prints it. Platform issue:
https://github.com/onprem-ai/platform/issues/87.

## The change

`runtime.engine: sglang-diffusion`. The platform reads an engine's log lines by this name, and
SGLang Diffusion is a different server with different log lines. The platform knows no line for
this name, so the replica leaves model loading when the containers' health checks pass. The
control plane's check that asked for `--mem-fraction-static` on the image server is gone too: it
applies to SGLang's text runtime, and the image server has its own memory limit.

## Results

The profile was deployed with `ai-deploy.yaml` replaced for the one service
(`deploy_profile_file_replacements`), the same file as in this change.

| Step | Time (UTC) |
|---|---|
| Containers started, model loading | 10:27:58 |
| Ready | 10:30:00 |

| Request through the API gateway | Result |
|---|---|
| The smoke test's request, sent by hand (1024x1024, prompt upsampler on) | HTTP 200, 3.1 s |
| Edit of that picture at 2048x2048 | HTTP 200, 8.2 s, the scarf is there and the rest is kept |

The pictures were looked at.

## Also seen

- The image model's repository is gated: a Hugging Face token without access gave "Hugging Face
  lists ae.safetensors ... with an LFS id that is not a SHA-256", and the control plane refused a
  retry after a working token was stored (https://github.com/onprem-ai/platform/issues/88). The
  way out was to remove the failed download and request it again.
- The control plane warns that `--max-total-tokens` caps the upsampler's KV cache. The cap is on
  purpose: it keeps the upsampler at the same size whatever else runs on the GPU.

The control plane did not run the smoke test itself: it runs a passthrough API's smoke test
only when the API declares exactly one endpoint, and this API declares two (generations and
edits). The playground has no request example for the profile for the same reason.
