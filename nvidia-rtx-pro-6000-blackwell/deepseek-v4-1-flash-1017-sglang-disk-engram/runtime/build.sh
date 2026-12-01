#!/usr/bin/env bash
# Build onpremai/sglang-dsv41-disk-engram: SGLang + disk-Engram adapter for DeepSeek V4.1
# Flash 1017 on 4x RTX PRO 6000 Blackwell, with warmed kernel caches.
#
# Three steps (needs the 4 GPUs and the model weights on this machine):
#   1. docker build: the stage image (adapter, patch, librow_store.so; no GPU)
#   2. docker run --gpus all: start the engine, send checked warmup requests (bin/warmup.py),
#      stop it. Triton, FlashInfer autotune and FlashInfer JIT caches are written. A wrong
#      answer fails the build.
#   3. docker commit: the final image with these caches (about 2 minutes less start time and
#      no 18 s kernel compile on the first request)
#
# Usage (as root, for example `sudo ./build.sh`):
#   ./build.sh [--push] [WEIGHTS_DIR]
#   WEIGHTS_DIR: the DeepSeek-V4.1-Flash-1017 checkpoint directory (config.json and the 48
#   shards). Default: found under /var/lib/onprem-ai/inference-node.
#   TAG=<tag> ./build.sh   overrides the image tag (default: c4ca651-<UTC date>).
#
# Before: stop every model on the 4 GPUs (undeploy it in the control plane). The warmup
# needs all four GPUs and about 26 GB of host RAM.
#
# Safety (host RAM): the container is limited to 40 GiB (no extra swap), like the deploy
# profile, and a watchdog kills it when the host's MemAvailable falls below 6 GiB, because
# memory the GPU driver maps is not always charged to the container.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
IMAGE_NAME="onpremai/sglang-dsv41-disk-engram"
TAG="${TAG:-c4ca651-$(date -u +%Y%m%d)}"
STAGE_TAG="${TAG}-stage"
CONTAINER_NAME="dsv41-disk-engram-warmup"
MEMORY_LIMIT="40g"
MIN_AVAILABLE_GIB=50
KILL_BELOW_MIB=6144
LOG_FILE="${SCRIPT_DIR}/warmup-${TAG}.log"

PUSH=0
WEIGHTS_DIR=""
for arg in "$@"; do
    case "$arg" in
        --push) PUSH=1 ;;
        -h|--help) sed -n '2,24p' "$0"; exit 0 ;;
        *) WEIGHTS_DIR="$arg" ;;
    esac
done

mem_available_mib() { awk '/MemAvailable/ {printf "%d", $2/1024}' /proc/meminfo; }

preflight() {
    echo "==> Preflight"
    docker info >/dev/null 2>&1 || { echo "ERROR: cannot reach the Docker daemon (run as root)."; exit 1; }

    local gpus busy
    gpus=$(nvidia-smi --query-gpu=index --format=csv,noheader | wc -l)
    if [ "$gpus" -lt 4 ]; then
        echo "ERROR: ${gpus} GPUs found; the warmup needs 4."
        exit 1
    fi
    busy=$(nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits | awk '$1 > 2048' | wc -l)
    if [ "$busy" -gt 0 ]; then
        echo "ERROR: ${busy} GPU(s) use more than 2 GiB. Undeploy the models on this machine first."
        nvidia-smi --query-gpu=index,memory.used --format=csv
        exit 1
    fi
    echo "    GPUs: ${gpus} free"

    local avail_gib=$(( $(mem_available_mib) / 1024 ))
    echo "    RAM: ${avail_gib} GiB available"
    if [ "$avail_gib" -lt "$MIN_AVAILABLE_GIB" ]; then
        echo "ERROR: ${avail_gib} GiB available, need ${MIN_AVAILABLE_GIB} GiB. Stop other workloads first."
        exit 1
    fi

    if [ -z "$WEIGHTS_DIR" ]; then
        local index
        index=$(find /var/lib/onprem-ai/inference-node -maxdepth 8 -name model.safetensors.index.json \
                     -path '*DeepSeek-V4.1-Flash-1017*' 2>/dev/null | head -1)
        [ -n "$index" ] || { echo "ERROR: weights not found; give WEIGHTS_DIR."; exit 1; }
        WEIGHTS_DIR=$(dirname "$index")
    fi
    local shards
    shards=$(find "$WEIGHTS_DIR" -maxdepth 1 -name 'model-*-of-00048.safetensors' | wc -l)
    if [ ! -f "$WEIGHTS_DIR/config.json" ] || [ "$shards" -ne 48 ]; then
        echo "ERROR: ${WEIGHTS_DIR} is not a complete checkpoint (config.json, 48 shards; found ${shards})."
        exit 1
    fi
    echo "    Weights: ${WEIGHTS_DIR}"
}

build_stage() {
    echo "==> Step 1/3: docker build ${IMAGE_NAME}:${STAGE_TAG}"
    docker build -t "${IMAGE_NAME}:${STAGE_TAG}" "${SCRIPT_DIR}"
}

warmup() {
    echo "==> Step 2/3: GPU warmup (about 8 minutes), log: ${LOG_FILE}"
    docker rm -f "$CONTAINER_NAME" >/dev/null 2>&1 || true
    docker run -d \
        --name "$CONTAINER_NAME" \
        --gpus all \
        --memory "$MEMORY_LIMIT" --memory-swap "$MEMORY_LIMIT" \
        --cpus 24 \
        --shm-size 16g \
        -e NCCL_IB_DISABLE=1 -e NCCL_P2P_LEVEL=SYS \
        -e PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True \
        -v "${WEIGHTS_DIR}:/models/model:ro" \
        --entrypoint /opt/dsv41/bin/warmup.sh \
        "${IMAGE_NAME}:${STAGE_TAG}" >/dev/null
    docker logs -f "$CONTAINER_NAME" > "$LOG_FILE" 2>&1 &
    local logger=$!

    while [ "$(docker inspect -f '{{.State.Running}}' "$CONTAINER_NAME")" = "true" ]; do
        local avail
        avail=$(mem_available_mib)
        if [ "$avail" -lt "$KILL_BELOW_MIB" ]; then
            echo "ERROR: host MemAvailable ${avail} MiB < ${KILL_BELOW_MIB} MiB: killing the warmup."
            docker kill "$CONTAINER_NAME" >/dev/null || true
            break
        fi
        grep -h '^WARMUP' "$LOG_FILE" 2>/dev/null | tail -n 1 | sed "s/^/    [MemAvailable ${avail} MiB] /" || true
        sleep 15
    done
    kill "$logger" 2>/dev/null || true

    local code oom
    code=$(docker inspect -f '{{.State.ExitCode}}' "$CONTAINER_NAME")
    oom=$(docker inspect -f '{{.State.OOMKilled}}' "$CONTAINER_NAME")
    grep -h '^WARMUP' "$LOG_FILE" | tail -n 30 || true
    if [ "$code" != "0" ]; then
        echo "ERROR: warmup failed (exit ${code}, OOMKilled ${oom}). See ${LOG_FILE}."
        docker rm "$CONTAINER_NAME" >/dev/null 2>&1 || true
        exit 1
    fi
}

commit_image() {
    echo "==> Step 3/3: docker commit ${IMAGE_NAME}:${TAG}"
    docker commit \
        --change 'ENTRYPOINT ["/opt/dsv41/bin/dsv41-start"]' \
        --change 'CMD []' \
        "$CONTAINER_NAME" "${IMAGE_NAME}:${TAG}" >/dev/null
    docker rm "$CONTAINER_NAME" >/dev/null
    docker rmi "${IMAGE_NAME}:${STAGE_TAG}" >/dev/null 2>&1 || true
    echo "    Built ${IMAGE_NAME}:${TAG}"
}

push_image() {
    echo "==> Push ${IMAGE_NAME}:${TAG}"
    docker push "${IMAGE_NAME}:${TAG}"
    echo "    Pin in the deploy profile:"
    docker inspect --format='{{index .RepoDigests 0}}' "${IMAGE_NAME}:${TAG}"
}

preflight
build_stage
warmup
commit_image
if [ "$PUSH" = "1" ]; then
    push_image
else
    echo "    Push: docker push ${IMAGE_NAME}:${TAG}"
fi
