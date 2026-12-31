# 2026-12-31 Fork in the image, nothing downloaded at start

**Why:** the start command installed Mistral's fork from GitHub, so a cut connection or an
air-gapped machine stopped the model.

- `compose.yaml` now uses `onpremai/vllm-mistral5:16916ca`, pinned by digest: the image of the
  Mistral 5 Nano profile on H200 (`../../mistral-5-nano-mxfp4/runtime/Dockerfile`), the same vLLM
  nightly with the same fork commit installed by the same commands. No engine option changed.
- The start no longer needs access to GitHub and is about 60 s shorter.

**Not started with this model yet.** All figures of 2026-12-30 were measured with the fork installed in the start command;
`sitecustomize.py` patches the fork's modules as they are imported, wherever they were installed.
The benchmark files name the compose file as it ran.

**Next:** start it once from the image and measure the time to ready again.
