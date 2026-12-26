# 2026-12-26 Own image, nothing downloaded at start

**Why:** the start command installed the fork from GitHub, so a cut connection or an air-gapped
machine stopped the model.

- The fork (`16916ca`) is now in `onpremai/vllm-mistral5:16916ca`, built from `runtime/Dockerfile`,
  pushed to Docker Hub and pinned by digest in `compose.yaml`. No engine option changed.
- No kernel cache is in the image: a cache can hold code for the CPU it was made on. Each node
  compiles its own.

**Not started on an H200 yet.** Checked without a GPU and without network: vLLM
`0.1.dev0+g16916ca`, mistral-common 2.0.0rc1, runai-model-streamer 0.18.1 and torch 2.14.0+cu132
are installed and import, and the compiled parts are those of the base image. The RTX PRO 6000
image, built the same way, started and answered with no network.

**Next:** start it once on an H200, and measure the time to ready again.
