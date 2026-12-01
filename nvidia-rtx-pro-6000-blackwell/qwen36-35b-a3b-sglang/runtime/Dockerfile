# SGLang v0.5.17 with pre-compiled NVFP4 / DeepGEMM JIT kernels for Blackwell (SM120a)
#
# The upstream lmsysorg/sglang:v0.5.17 image JIT-compiles its NVIDIA kernels
# (DeepGEMM MoE, CUTLASS NVFP4, FlashInfer autotune) on first server start.
# v0.5.13+ natively includes the mamba radix-cache LRU reference-cycle leak
# fix (sgl-project/sglang#25770), so no overlay patch is required.
#
# This image bakes the populated kernel/autotune caches into the image so
# pod starts are instant (compilation happens once here, not on every pod).
#
# The kernel compile cache locations changed in v0.5.17 vs v0.5.11:
#   v0.5.11:  TVM FFI JIT cache      -> /root/.cache/tvm-ffi
#   v0.5.17:  DeepGEMM JIT cache     -> ~/.cache/deep_gemm  (DG_JIT_CACHE_DIR)
#             FlashInfer autotune    -> ~/.cache/sglang     (SGLANG_CACHE_DIR)
#
# Warmup mechanism: sglang.compile_deep_gemm.py (official precompile CLI)
# launches a real server on the GPU, sends one request to force all kernels
# to compile, fills the caches, then exits. See build.sh.
#
# Build requires GPU access -- use build.sh (docker build + GPU run + commit).
#
# NOTE: v0.5.17 is NOT a drop-in for the v0.5.11 warmup script. The old
# warmup_jit_kernels.py imported sglang.jit_kernel.nvfp4 which no longer
# exists in v0.5.17 -- the compile-deep-gemm CLI is the supported path.
#
# Build:
#   ./build.sh   # base: lmsysorg/sglang:v0.5.17

ARG BASE_IMAGE=lmsysorg/sglang:v0.5.17

FROM ${BASE_IMAGE}

# Warmup launcher runs sglang.compile_deep_gemm with the qwen server args.
# Called by build.sh in a GPU-enabled container -- not during `docker build`.
COPY warmup_deep_gemm.sh /opt/sglang/warmup_deep_gemm.sh
RUN chmod +x /opt/sglang/warmup_deep_gemm.sh

# Points sglang's JIT kernel + autotune caches at deterministic locations that
# build.sh bakes into the image via docker commit after the GPU warmup run.
ENV SGLANG_CACHE_DIR=/root/.cache/sglang \
    DG_JIT_CACHE_DIR=/root/.cache/deep_gemm
