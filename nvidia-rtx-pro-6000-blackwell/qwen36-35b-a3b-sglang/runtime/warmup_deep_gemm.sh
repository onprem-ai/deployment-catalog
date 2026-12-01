#!/usr/bin/env bash
# Warm up SGLang v0.5.17 JIT kernel caches for the Qwen3.6 35B-A3B NVFP4 model.
#
# Runs sglang.compile_deep_gemm (the official v0.5.17 precompile CLI), which
# launches a real server on the GPU, sends one request to force all NVFP4 /
# DeepGEMM / FlashInfer kernels to JIT-compile + autotune, then exits.
#
# Running with the SAME server args as the runtime deployment (see the qwen
# inference.yaml) is what makes the baked cache actually hit at pod startup --
# the kernel caches are keyed by model + arch + server config.
#
# Called by build.sh inside a GPU-enabled container. The model weights must be
# mounted read-only at MODEL_MOUNT_PATH.
#
# Environment (set by build.sh):
#   MODEL_MOUNT_PATH   path to the qwen NVFP4 weights inside this container
#   MODEL_ID           served model name (cache key uses model config)
#   GPU_MEM_UTIL       mem-fraction-static (fraction of VRAM; 0.5 is safe here)
#   CONTEXT_LEN        --context-length for the compile request
#   MAX_RUNNING        --max-running-requests
set -euo pipefail

MODEL_MOUNT_PATH="${MODEL_MOUNT_PATH:?MODEL_MOUNT_PATH required}"
MODEL_ID="${MODEL_ID:-qwen36-35b-a3b}"
GPU_MEM_UTIL="${GPU_MEM_UTIL:-0.5}"
CONTEXT_LEN="${CONTEXT_LEN:-262144}"
MAX_RUNNING="${MAX_RUNNING:-4}"

# v0.5.17 natively carries the mamba radix-cache LRU leak fix, so no overlay patch is
# applied in this image.

exec python3 -m sglang.compile_deep_gemm \
    --model-path "${MODEL_MOUNT_PATH}" \
    --served-model-name "${MODEL_ID}" \
    --host 127.0.0.1 --port 8080 \
    --trust-remote-code \
    --mem-fraction-static "${GPU_MEM_UTIL}" \
    --context-length "${CONTEXT_LEN}" \
    --max-running-requests "${MAX_RUNNING}" \
    --quantization compressed-tensors \
    --kv-cache-dtype fp8_e5m2 \
    --json-model-override-args '{"rope_scaling":{"type":"yarn","factor":4.0,"original_max_position_embeddings":262144}}' \
    --mamba-scheduler-strategy extra_buffer \
    --page-size 64 \
    --speculative-algorithm EAGLE \
    --speculative-num-steps 3 \
    --speculative-eagle-topk 1 \
    --speculative-num-draft-tokens 4 \
    --reasoning-parser qwen3 \
    --tool-call-parser qwen3_coder
