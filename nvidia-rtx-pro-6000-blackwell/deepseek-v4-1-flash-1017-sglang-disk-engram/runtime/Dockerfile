# DeepSeek V4.1 Flash 1017 on SGLang with the Engram tables on local disk (4x RTX PRO 6000).
#
# Base: the upstream SGLang image the deploy profile used before, pinned by digest
# (lmsysorg/sglang, built 2026-09-10, flashinfer 0.6.18, CUDA 13.0.3).
# Adds what the profile used to copy in at every container start:
#   - adapter/: the disk-Engram adapter (sybil-solutions, MIT), byte-identical with
#     soloptimizer/deepseek-v4.1-flash-4x-rtx-pro-6000@34047e42, and its AIO row reader
#     compiled here (librow_store.so) instead of at every start
#   - patches/flash_mla_sm120.py: SGLang's SM120 FlashMLA wrapper with sybil-solutions PR #4
#     and the onprem.ai prefill switch DSV41_SM120_PREFILL_BACKEND (dec64 default)
#   - bin/: dsv41-start (builds the checkpoint view, then runs the engine), make_view.py,
#     warmup.py, and the debug tools selftest.py / tcp_forward.py (off unless called)
# build.sh then runs a GPU warmup and commits the kernel caches into the final image.
# Do not `docker build` this file alone for production: the result has no warmed caches.

ARG BASE_IMAGE=lmsysorg/sglang@sha256:c4ca651192e57e91989b5176c3665148131b9a171e53861dee87f5e57cef25b5
FROM ${BASE_IMAGE}

ARG FLASH_MLA_TARGET=/sgl-workspace/sglang/python/sglang/kernels/ops/attention/flash_mla_sm120.py

COPY adapter/ /opt/dsv41/adapter/
COPY patches/ /opt/dsv41/patches/
COPY bin/ /opt/dsv41/bin/
COPY licenses/ /opt/dsv41/licenses/

# Fail the build if the image layout differs from what the patch replaces.
RUN test -f "${FLASH_MLA_TARGET}" \
 && cp /opt/dsv41/patches/flash_mla_sm120.py "${FLASH_MLA_TARGET}" \
 && g++ -O2 -std=c++17 -shared -fPIC -pthread \
        /opt/dsv41/adapter/row_store.cpp -o /opt/dsv41/adapter/librow_store.so \
 && chmod 0755 /opt/dsv41/bin/dsv41-start /opt/dsv41/bin/warmup.sh

# Defaults of the deploy profile; its compose.yaml states them again.
ENV PYTHONPATH=/opt/dsv41/adapter \
    PYTHONUNBUFFERED=1 \
    TQDM_DISABLE=1 \
    DSV41_SOURCE=/models/model \
    DSV41_MODEL_VIEW=/opt/model-view \
    OFFLOAD_MODE=nvme \
    DSV41_CACHE_GIB=8 \
    DSV41_ENGRAM_IO_DEPTH=64 \
    DSV41_SM120_PREFILL_BACKEND=dec64

ENTRYPOINT ["/opt/dsv41/bin/dsv41-start"]
