#!/usr/bin/env bash
# Build SGLang v0.5.17 image with pre-compiled NVFP4 / DeepGEMM JIT kernels
# for Blackwell (SM120a).
#
# Three-step process (GPU required):
#   1. Preflight -- verify GPU, check memory
#   2. docker build + docker run --gpus all -- run sglang.compile_deep_gemm
#      to JIT-compile + autotune all the qwen NVFP4 kernels (~90-120 min)
#   3. docker commit -- bake the populated ~/.cache/sglang + ~/.cache/deep_gemm
#      into the final image
#
# v0.5.17 memory model differs from v0.5.11: the old per-container 16g cap
# was sized for the cicc CUTLASS blockwise MoE expansion. v0.5.17 uses
# DeepGEMM NVCC/NVRTC JIT which is lighter, but we keep the 16g cap for
# consistency and RAM safety (see 2026-05-13 incident guidance).
#
# Usage:
#   ./build.sh   # base: lmsysorg/sglang:v0.5.17
#
# Requirements:
#   - NVIDIA GPU (Blackwell / SM120a) on the build machine
#   - nvidia-container-toolkit (for --gpus all)
#   - Model weights at MODEL_HOST_PATH (default below)
#   - At least 18 GiB available RAM (compile peak + page-cache headroom)

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BASE_IMAGE="${1:-lmsysorg/sglang:v0.5.17}"

VERSION_TAG="${BASE_IMAGE##*:}"
IMAGE_NAME="onpremai/sglang-blackwell"
STAGE_TAG="${VERSION_TAG}-stage"
FINAL_TAG="${VERSION_TAG}"
CONTAINER_NAME="sglang-v0517-warmup"

# Compile container memory cap (GiB) and minimum available host RAM (GiB).
MEMORY_LIMIT="16g"
MIN_AVAILABLE_GIB=18

# Path to the qwen NVFP4 weights on the build host, mounted read-only into
# the warmup container so sglang can load the model and trigger compilation.
MODEL_HOST_PATH="${MODEL_HOST_PATH:-/persistent/models/RedHatAI--Qwen3.6-35B-A3B-NVFP4--model}"
MODEL_MOUNT_PATH="/models/qwen36"

# ---------------------------------------------------------------------------
# Preflight checks
# ---------------------------------------------------------------------------
preflight() {
    echo "==> Preflight checks..."

    # GPU
    if ! nvidia-smi --query-gpu=name --format=csv,noheader &>/dev/null; then
        echo "ERROR: No NVIDIA GPU detected. JIT compilation requires a Blackwell GPU."
        exit 1
    fi
    local gpu_name
    gpu_name=$(nvidia-smi --query-gpu=name --format=csv,noheader | head -1)
    local gpu_free_gib
    gpu_free_gib=$(nvidia-smi --query-gpu=memory.free --format=csv,noheader,nounits | awk '{printf "%.0f", $1/1024}')
    echo "    GPU: ${gpu_name} (${gpu_free_gib} GiB free)"

    if [ "${gpu_free_gib}" -lt 40 ]; then
        echo "WARNING: Only ${gpu_free_gib} GiB free on the GPU. The warmup loads"
        echo "         the 24 GiB qwen model + KV. Compilation needs free GPU."
        echo "         Stop inference pods so the GPU is fully available."
        read -r -p "Continue anyway? [y/N] " confirm
        if [[ ! "${confirm}" =~ ^[Yy]$ ]]; then
            echo "Aborted. Free the GPU and try again."
            exit 1
        fi
    fi

    # Memory
    local available_gib
    available_gib=$(awk '/MemAvailable/ {printf "%.0f", $2/1024/1024}' /proc/meminfo)
    echo "    RAM: ${available_gib} GiB available / $(awk '/MemTotal/ {printf "%.0f", $2/1024/1024}' /proc/meminfo) GiB total"
    if [ "${available_gib}" -lt "${MIN_AVAILABLE_GIB}" ]; then
        echo "WARNING: Only ${available_gib} GiB available (need ${MIN_AVAILABLE_GIB} GiB)."
        read -r -p "Continue anyway? [y/N] " confirm
        if [[ ! "${confirm}" =~ ^[Yy]$ ]]; then
            echo "Aborted. Free memory and try again."
            exit 1
        fi
    fi

    # Model weights
    if [ ! -d "${MODEL_HOST_PATH}" ]; then
        echo "ERROR: Model weights not found at ${MODEL_HOST_PATH}"
        exit 1
    fi
    echo "    Model weights: ${MODEL_HOST_PATH}"

    # Docker / nvidia-container-toolkit
    if ! docker info &>/dev/null; then
        echo "ERROR: Docker daemon not running."
        exit 1
    fi
}

# ---------------------------------------------------------------------------
# Build
# ---------------------------------------------------------------------------
build() {
    echo ""
    echo "==> Building ${IMAGE_NAME}:${FINAL_TAG}"
    echo "    Base: ${BASE_IMAGE}"
    echo "    Memory limit: ${MEMORY_LIMIT}"
    echo ""

    # Step 1: Build stage image (no GPU needed, fast)
    echo "==> Step 1/3: Building stage image..."
    docker build \
        --build-arg BASE_IMAGE="${BASE_IMAGE}" \
        -t "${IMAGE_NAME}:${STAGE_TAG}" \
        "${SCRIPT_DIR}"

    # Step 2: JIT-compile + autotune kernels with GPU, using the real model
    # Compilation output lands in ~/.cache/sglang + ~/.cache/deep_gemm inside
    # the container (SGLANG_CACHE_DIR / DG_JIT_CACHE_DIR set in the Dockerfile).
    echo ""
    echo "==> Step 2/3: Compiling qwen NVFP4 kernels (90-120+ minutes)..."
    echo "    Monitor: docker logs -f ${CONTAINER_NAME}"

    # Fail loudly if a warmup container from a prior run is still around.
    docker rm -f "${CONTAINER_NAME}" 2>/dev/null || true

    docker run \
        --gpus all \
        --memory="${MEMORY_LIMIT}" \
        --memory-swap="${MEMORY_LIMIT}" \
        --name "${CONTAINER_NAME}" \
        -v "${MODEL_HOST_PATH}":"${MODEL_MOUNT_PATH}":ro \
        -e MODEL_MOUNT_PATH="${MODEL_MOUNT_PATH}" \
        "${IMAGE_NAME}:${STAGE_TAG}" \
        /opt/sglang/warmup_deep_gemm.sh

    local exit_code
    exit_code=$(docker inspect "${CONTAINER_NAME}" --format='{{.State.ExitCode}}')
    if [ "${exit_code}" != "0" ]; then
        local oom_killed
        oom_killed=$(docker inspect "${CONTAINER_NAME}" --format='{{.State.OOMKilled}}')
        echo ""
        echo "ERROR: Kernel warmup failed (exit=${exit_code}, oom=${oom_killed})."
        if [ "${oom_killed}" = "true" ]; then
            echo "Container was OOMKilled. Free host RAM (stop inference pods) and retry."
        fi
        echo "Logs:"
        docker logs --tail 60 "${CONTAINER_NAME}"
        cleanup_on_failure
        exit 1
    fi

    # Step 3: Commit container with baked-in JIT/autotune caches
    echo ""
    echo "==> Step 3/3: Committing image with pre-compiled kernels..."
    docker commit \
        --change 'ENV SGLANG_CACHE_DIR=/root/.cache/sglang' \
        --change 'ENV DG_JIT_CACHE_DIR=/root/.cache/deep_gemm' \
        "${CONTAINER_NAME}" \
        "${IMAGE_NAME}:${FINAL_TAG}"

    cleanup_on_success
    echo ""
    echo "==> Done! Built ${IMAGE_NAME}:${FINAL_TAG}"
    echo "    Push: docker push ${IMAGE_NAME}:${FINAL_TAG}"
}

# ---------------------------------------------------------------------------
# Cleanup
# ---------------------------------------------------------------------------
cleanup_on_success() {
    docker rm "${CONTAINER_NAME}" 2>/dev/null || true
    docker rmi "${IMAGE_NAME}:${STAGE_TAG}" 2>/dev/null || true
}

cleanup_on_failure() {
    docker rm "${CONTAINER_NAME}" 2>/dev/null || true
    docker rmi "${IMAGE_NAME}:${STAGE_TAG}" 2>/dev/null || true
}

# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
preflight
build
