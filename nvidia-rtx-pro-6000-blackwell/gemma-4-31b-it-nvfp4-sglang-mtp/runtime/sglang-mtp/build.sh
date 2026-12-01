#!/usr/bin/env bash
# Build SGLang image with working Frozen-KV MTP speculative decoding.
#
# Fixes sglang#24912 by overlaying the working Python code from commit
# bcf8d100 onto the v0.5.12 base image. No GPU required -- pure Python overlay.
#
# Usage:
#   ./build.sh                    # build locally
#   ./build.sh --push             # build and push to GHCR
#
# Output image: onpremai/sglang-gemma4-mtp:bcf8d100

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

SGLANG_COMMIT="bcf8d100"
BASE_IMAGE="lmsysorg/sglang:v0.5.12"
REGISTRY="onprem-ai"
IMAGE_NAME="${REGISTRY}/sglang-gemma4-mtp"
IMAGE_TAG="${SGLANG_COMMIT}"

PUSH=false
if [[ "${1:-}" == "--push" ]]; then
    PUSH=true
fi

echo "==> Building ${IMAGE_NAME}:${IMAGE_TAG}"
echo "    Base: ${BASE_IMAGE}"
echo "    Commit: ${SGLANG_COMMIT}"
echo ""

docker build \
    --build-arg BASE_IMAGE="${BASE_IMAGE}" \
    --build-arg SGLANG_COMMIT="${SGLANG_COMMIT}" \
    -t "${IMAGE_NAME}:${IMAGE_TAG}" \
    "${SCRIPT_DIR}"

echo ""
echo "==> Built ${IMAGE_NAME}:${IMAGE_TAG}"

if "${PUSH}"; then
    echo ""
    echo "==> Pushing to GHCR..."
    docker push "${IMAGE_NAME}:${IMAGE_TAG}"
    echo ""
    DIGEST=$(docker inspect --format='{{index .RepoDigests 0}}' "${IMAGE_NAME}:${IMAGE_TAG}" 2>/dev/null || true)
    if [ -n "${DIGEST}" ]; then
        echo "==> Pushed. Digest: ${DIGEST}"
        echo ""
        echo "Pin in catalog config:"
        echo "  image: ${DIGEST}  # :${IMAGE_TAG}"
    else
        echo "==> Pushed. Get digest with:"
        echo "  docker inspect --format='{{index .RepoDigests 0}}' ${IMAGE_NAME}:${IMAGE_TAG}"
    fi
else
    echo ""
    echo "Push manually:"
    echo "  docker push ${IMAGE_NAME}:${IMAGE_TAG}"
fi
