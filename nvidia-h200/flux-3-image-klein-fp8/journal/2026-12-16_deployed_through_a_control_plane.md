# 2026-12-16 - Deployed Through a Control Plane

**Goal:** Deploy the profile the way an operator does, through a control plane and its API
gateway, after a replica failed after 30 minutes in model loading.

## Setup and change

The same session, machine and control plane as the entry of the same day in
`../flux-3-image-klein-fp8-2k/journal/`, which also holds the cause: with `engine: sglang` the
inference node waits for SGLang's text runtime line `Load weight end.`, which the SGLang Diffusion
image server never prints (https://github.com/onprem-ai/platform/issues/87). The profile now
names its image server as `engine: sglang-diffusion`, and the replica leaves model loading when
the containers' health checks pass.

## Results

Deployed with `ai-deploy.yaml` replaced for the one service, the same file as in this change.

| Step | Time (UTC) |
|---|---|
| Containers started, model loading | 10:33:01 |
| Ready | 10:35:03 |

| Request through the API gateway | Result |
|---|---|
| The smoke test's request, sent by hand (1024x1024, prompt upsampler on) | HTTP 200, 2.9 s |
| Generate 4096x4096 | HTTP 200, 57.1 s, a correct picture |
| Edit of that picture at 4096x4096 | HTTP 200, 80.4 s, see below |

The pictures were looked at. The 4096x4096 edit kept the fox and the scene, but added no scarf and
left a red patch on the fur; the 4096x4096 edit of 2026-12-15 on the same engine gave only a small
scarf. The model edits well up to 2048x2048 and poorly at 4096x4096; this profile does not change
that.

The control plane did not run the smoke test itself: it runs a passthrough API's smoke test
only when the API declares exactly one endpoint, and this API declares two (generations and
edits). The playground has no request example for the profile for the same reason.
