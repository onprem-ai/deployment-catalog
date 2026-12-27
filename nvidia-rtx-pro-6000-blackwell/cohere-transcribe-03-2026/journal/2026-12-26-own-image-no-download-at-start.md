# 2026-12-26 Own image, nothing downloaded at start

**Hardware:** one NVIDIA RTX PRO 6000 Blackwell Server Edition, Rocky Linux 10.3, Docker.

**Why:** the start command ran `pip install "vllm[audio]" librosa`, without versions, at every
start. It needed the internet, and each start could get other packages.

- `onpremai/vllm-audio:0.19.0`, built from `runtime/Dockerfile`: `vllm/vllm-openai:v0.19.0` with 15
  packages pinned by version and SHA-256, those the old command resolved to on this day. Pushed to
  Docker Hub and pinned by digest in `compose.yaml`. No engine option changed.

**Test:** the profile's own command from `compose.yaml` in a container with no network
(`docker run --network none`); requests sent from inside the container.

- Ready after 76 s. `smoke-test/hello.wav` gave "As for etchings, they are of two kinds.", which
  matches its transcript.
