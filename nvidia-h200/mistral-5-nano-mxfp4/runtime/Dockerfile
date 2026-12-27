# SPDX-License-Identifier: Apache-2.0
#
# vLLM for Mistral 5 Nano (NemoChonk, MXFP4) on H200 (SM90): Mistral's vLLM fork at 16916ca.
#
# 1. The upstream vLLM nightly of 5443de9e, the commit the fork is based on, pinned by digest.
# 2. The fork from GitHub's tarball, checked against its SHA-256 (the base image has no git),
#    installed by its precompiled path: source only, the compiled kernels of the upstream
#    wheel. The [runai] extra because the fork imports runai_model_streamer at start (fork
#    issue #17).
#
# No kernel cache is baked in: the kernels compile on each node at the first start.
#
# Build (amd64): docker build -t onpremai/vllm-mistral5:16916ca runtime/
FROM vllm/vllm-openai:nightly-5443de9e975463966b139b7d0432f074b3f0cfc2@sha256:dcf6956985060928409ca5a818d8de1a0e40a3c907231ed7ebab1806f15e31e2

RUN <<'SH'
set -eux
python3 - <<'PY'
import hashlib, io, tarfile, urllib.request
sha = "16916ca8d880553d3fa46e40715654c1b6d2f2c3"
data = urllib.request.urlopen("https://codeload.github.com/mistral/Mistral5-NemoChonk-Preview/tar.gz/" + sha, timeout=300).read()
assert hashlib.sha256(data).hexdigest() == "0dec3ad4ea08560fcd8283fc4952249267978dc712033d2f99f2f1d0f07729ea"
tarfile.open(fileobj=io.BytesIO(data)).extractall("/tmp")
PY
cd /tmp/Mistral5-NemoChonk-Preview-16916ca8d880553d3fa46e40715654c1b6d2f2c3
pip install --no-cache-dir --root-user-action ignore "setuptools>=78.1.1,<81.0.0" "setuptools-rust>=1.9.0,<1.14"
SETUPTOOLS_SCM_PRETEND_VERSION=0.1.dev0+g16916ca VLLM_USE_PRECOMPILED=1 \
  VLLM_PRECOMPILED_WHEEL_COMMIT=5443de9e975463966b139b7d0432f074b3f0cfc2 \
  pip install --no-cache-dir --root-user-action ignore ".[runai]" --no-build-isolation
cd / && rm -rf /tmp/Mistral5-NemoChonk-Preview-16916ca8d880553d3fa46e40715654c1b6d2f2c3
SH

LABEL org.opencontainers.image.title="vLLM (Mistral 5 fork at 16916ca) for Mistral 5 Nano on H200" \
      org.opencontainers.image.source="https://github.com/mistral/Mistral5-NemoChonk-Preview" \
      org.opencontainers.image.licenses="Apache-2.0"
