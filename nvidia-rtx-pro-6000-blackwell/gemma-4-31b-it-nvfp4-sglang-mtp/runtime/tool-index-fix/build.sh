#!/usr/bin/env bash
# Build the SGLang Gemma4 MTP image with the streaming tool-call index fix.
#
# Pure-Python overlay (sgl-project/sglang#25073) on the pinned
# onpremai/sglang-gemma4-mtp:bcf8d100 image. No GPU required.
#
# Usage:
#   ./build.sh                    # build locally
#   ./build.sh --push             # build and push to Docker Hub
#
# Output image: onpremai/sglang-gemma4-mtp:bcf8d100-toolidx

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

BASE_IMAGE="onpremai/sglang-gemma4-mtp:bcf8d100@sha256:fa603faf4f7d8b80be34e0f7b9c092bd6b255f2852aa737b60053d8d55091cdb"
IMAGE_NAME="onpremai/sglang-gemma4-mtp"
IMAGE_TAG="bcf8d100-toolidx"

PUSH=false
if [[ "${1:-}" == "--push" ]]; then
    PUSH=true
fi

echo "==> Building ${IMAGE_NAME}:${IMAGE_TAG}"
echo "    Base: ${BASE_IMAGE}"
echo ""

docker build \
    --build-arg BASE_IMAGE="${BASE_IMAGE}" \
    -t "${IMAGE_NAME}:${IMAGE_TAG}" \
    "${SCRIPT_DIR}"

echo ""
echo "==> Built ${IMAGE_NAME}:${IMAGE_TAG}"

if "${PUSH}"; then
    echo ""
    echo "==> Pushing to Docker Hub..."
    docker push "${IMAGE_NAME}:${IMAGE_TAG}"
    echo ""
    DIGEST=$(docker inspect --format='{{index .RepoDigests 0}}' "${IMAGE_NAME}:${IMAGE_TAG}" 2>/dev/null || true)
    if [ -n "${DIGEST}" ]; then
        echo "==> Pushed. Digest: ${DIGEST}"
        echo ""
        echo "Pin in catalog config:"
        echo "  image: \"${IMAGE_NAME}:${IMAGE_TAG}@${DIGEST#*@}\"  # :${IMAGE_TAG}"
    else
        echo "==> Pushed. Get digest with:"
        echo "  docker inspect --format='{{index .RepoDigests 0}}' ${IMAGE_NAME}:${IMAGE_TAG}"
    fi
else
    echo ""
    echo "Push manually:"
    echo "  docker push ${IMAGE_NAME}:${IMAGE_TAG}"
fi
