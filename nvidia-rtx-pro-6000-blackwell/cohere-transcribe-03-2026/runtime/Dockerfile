# SPDX-License-Identifier: Apache-2.0
#
# vLLM 0.19.0 with the audio packages Cohere Transcribe needs (librosa, soundfile, av and what
# they depend on). The upstream image lacks them. Each is pinned by version and SHA-256 in
# requirements.txt; --no-deps keeps pip from adding or changing any other package.
#
# Build (amd64): docker build -t onpremai/vllm-audio:0.19.0 runtime/
FROM vllm/vllm-openai:v0.19.0@sha256:d9a5c1c1614c959fde8d2a4d68449db184572528a6055afdd0caf1e66fb51504

COPY requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir --no-deps --require-hashes -r /tmp/requirements.txt \
 && rm /tmp/requirements.txt \
 && python3 -c "import av, librosa, soundfile"

LABEL org.opencontainers.image.title="vLLM 0.19.0 with audio packages" \
      org.opencontainers.image.source="https://github.com/onprem-ai/deployment-catalog" \
      org.opencontainers.image.licenses="Apache-2.0"
