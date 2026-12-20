# SPDX-License-Identifier: Apache-2.0
#
# vLLM for Mistral 5 Nano (NemoChonk, MXFP4) on RTX PRO 6000 Blackwell (SM120): the same
# software compose.yaml installs at each start, baked into an image. NOT BUILT YET: the
# Docker Hub token for onpremai had expired (journal/2026-12-20-bring-up-and-tuning.md).
#
# 1. The upstream vLLM nightly of 5443de9e, the commit Mistral's vLLM fork for the Mistral 5
#    models is based on, pinned by digest.
# 2. The fork with its pull request #7 (SM12x through the Hopper paths) at 961a335, from
#    GitHub's tarball checked against its SHA-256 (the base image has no git), installed by
#    the fork's precompiled path: source only, the compiled kernels of the upstream wheel.
#    The [runai] extra because the fork imports runai_model_streamer at start (issue #17).
# 3. The files of the open SM120 pull requests #18, #23, #25 and #26, each at its head
#    commit, SHA-256 checked.
#
# No kernel cache is baked in: Triton, Humming, CuTeDSL and b12x compile on each node at the
# first start.
#
# Build (amd64): podman build --format docker -t docker.io/onpremai/vllm-mistral5:961a335-sm120-pr18-23-25-26 runtime/
FROM vllm/vllm-openai:nightly-5443de9e975463966b139b7d0432f074b3f0cfc2@sha256:dcf6956985060928409ca5a818d8de1a0e40a3c907231ed7ebab1806f15e31e2

RUN <<'SH'
set -eux
python3 - <<'PY'
import hashlib, io, tarfile, urllib.request
sha = "961a33537c7d7a41c9e11303f4cc7f331a185ec7"
data = urllib.request.urlopen("https://codeload.github.com/GaetanLepage/Mistral5-NemoChonk-Preview/tar.gz/" + sha, timeout=300).read()
assert hashlib.sha256(data).hexdigest() == "f7b0af6fa5ab4753f1f6c2eacd0eef0e0b5d29e9b10c44c38c1e70890bc46f43"
tarfile.open(fileobj=io.BytesIO(data)).extractall("/tmp")
PY
cd /tmp/Mistral5-NemoChonk-Preview-961a33537c7d7a41c9e11303f4cc7f331a185ec7
pip install --no-cache-dir --root-user-action ignore "setuptools>=78.1.1,<81.0.0" "setuptools-rust>=1.9.0,<1.14"
SETUPTOOLS_SCM_PRETEND_VERSION=0.1.dev0+g961a335 VLLM_USE_PRECOMPILED=1 \
  VLLM_PRECOMPILED_WHEEL_COMMIT=5443de9e975463966b139b7d0432f074b3f0cfc2 \
  pip install --no-cache-dir --root-user-action ignore ".[runai]" --no-build-isolation
cd / && rm -rf /tmp/Mistral5-NemoChonk-Preview-961a33537c7d7a41c9e11303f4cc7f331a185ec7
python3 - <<'PY'
import hashlib, os, urllib.request, vllm
root = os.path.dirname(os.path.dirname(vllm.__file__))
for repo, sha, path, digest in [
    ("moritzscheele/Mistral5-NemoChonk-Preview", "58c9d1a6a872e5ba474204088b584bd7a2cd9c80", "vllm/model_executor/layers/logits_processor.py", "861b2281a447b28ba929d18859f7c5d4f13088223f129578896d37a09653755d"),
    ("moritzscheele/Mistral5-NemoChonk-Preview", "58c9d1a6a872e5ba474204088b584bd7a2cd9c80", "vllm/v1/worker/gpu/spec_decode/dspark/config.py", "7d4174867e24ee2d7e4c121d2e5df40191af5de3179dd39c452bd3f275997198"),
    ("moritzscheele/Mistral5-NemoChonk-Preview", "58c9d1a6a872e5ba474204088b584bd7a2cd9c80", "vllm/v1/worker/gpu/spec_decode/eagle/config.py", "ec688c4ac459453d51c6c2df8c31ac41c66f3230b81c50232b0eac78b519b80e"),
    ("shisa-ai/Mistral5-NemoChonk-Preview", "c57018e3fac36dcb7895e09055ff36ed22c58cc6", "vllm/model_executor/layers/fused_moe/router/gate_linear.py", "bcc64539292a8d67361a94053cdf9133f1ef6fa4c7c529bdc4c722d47b4c3f2a"),
    ("shisa-ai/Mistral5-NemoChonk-Preview", "c57018e3fac36dcb7895e09055ff36ed22c58cc6", "vllm/models/mistral/mistral_large5/nvidia/gdp.py", "12bab4812806edb11212aebb6be7605370e0880ce078775b4012bb8ffb21e22a"),
    ("shisa-ai/Mistral5-NemoChonk-Preview", "9e73836e07a34c34861bf89f7056f63699d1ed8b", "vllm/model_executor/kernels/linear/cute_dsl/skinny_gemm_plans.py", "2c2e88dc00a8d9acbe9776ac3bace81106b0373d12ff552858c5544f9a85e700"),
    ("shisa-ai/Mistral5-NemoChonk-Preview", "37419ef364febed46a72e0c26f6a7fb93b352048", "vllm/third_party/flash_linear_attention/ops/fused_recurrent.py", "49e10d56871b18de488e95d0802884df43417158068dc8363be60c587d76642b"),
]:
    data = urllib.request.urlopen(f"https://raw.githubusercontent.com/{repo}/{sha}/{path}", timeout=120).read()
    assert hashlib.sha256(data).hexdigest() == digest, path
    open(os.path.join(root, path), "wb").write(data)
PY
grep -q 'capability.major in (9, 10, 12)' "$(python3 -c 'import vllm,os;print(os.path.dirname(vllm.__file__))')/models/mistral/mistral_large5/nvidia/sparse_mqa.py"
test ! -e /root/.triton
SH

LABEL org.opencontainers.image.title="vLLM (Mistral 5 fork + SM12x PR #7 + SM120 PRs #18 #23 #25 #26) for Mistral 5 Nano on SM120" \
      org.opencontainers.image.source="https://github.com/mistral/Mistral5-NemoChonk-Preview/pull/7" \
      org.opencontainers.image.licenses="Apache-2.0"
