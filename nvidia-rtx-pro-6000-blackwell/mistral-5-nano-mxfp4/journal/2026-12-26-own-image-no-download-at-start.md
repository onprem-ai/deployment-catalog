# 2026-12-26 Own image, nothing downloaded at start

**Hardware:** one NVIDIA RTX PRO 6000 Blackwell Server Edition, Rocky Linux 10.3, Docker.

**Why:** the start command installed the fork from GitHub. A user's start failed when that
connection was cut (`ConnectionResetError` at the first `urlopen`), and an air-gapped machine
could never start the model.

- The fork (`961a335`) and the files of pull requests #18, #23, #25 and #26 are now in
  `onpremai/vllm-mistral5:961a335-sm120-pr18-23-25-26`, built from `runtime/Dockerfile`, pushed to
  Docker Hub and pinned by digest in `compose.yaml`. No engine option changed.
- The change is 65 small files, 1.8 MiB, and a newer `mistral_common` (6.4 MiB): above the 1 MB
  this catalog allows for a profile, so it is an image and not `container-files/`.
- No kernel cache is in the image: a cache can hold code for the CPU it was made on. Each node
  compiles its own.

**Test:** the profile's own command from `compose.yaml` in a container with no network
(`docker run --network none`); requests sent from inside the container.

- Ready after 174 s: weights 26.6 s, engine init 110.5 s (kernels and CUDA graphs included).
- Two questions with known answers and one tool call: all correct.
- The benchmarks were not repeated. Their `compose_sha256` is that of the compose file with the
  install at start; the software versions and the engine options are the same.
