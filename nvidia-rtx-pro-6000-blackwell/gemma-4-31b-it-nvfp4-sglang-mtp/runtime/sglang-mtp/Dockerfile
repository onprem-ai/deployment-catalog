# SGLang v0.5.12 with working Frozen-KV MTP speculative decoding
#
# Fixes sglang#24912: the EAGLE refactor PRs (#24724, #24735, #24859) broke
# FrozenKVMTP by renaming fields and splitting classes without updating the
# frozen_kv_mtp_* files. This image replaces the sglang Python package with
# the last known-working version (commit bcf8d100 from gemma4-mtp-fin branch).
#
# The C/Rust extensions (.so files from sgl_kernel, gRPC PyO3, etc.) and all
# system dependencies come from v0.5.12. Only the Python source is rolled back.
#
# No GPU required for this build — it's a pure Python file overlay.
#
# Build:
#   ./build.sh
#
# Working commit: bcf8d100 (gemma4-mtp-fin branch, merged as PR #24436)
# Base image: lmsysorg/sglang:v0.5.12 (2026-05-16)

ARG BASE_IMAGE=lmsysorg/sglang:v0.5.12

FROM ${BASE_IMAGE}

ARG SGLANG_COMMIT=bcf8d100

# Replace the sglang Python package with the working version.
#
# Strategy:
#   1. Download source tarball from GitHub at the working commit
#   2. Backup compiled .so extensions from v0.5.12 (gRPC PyO3, etc.)
#   3. Clean-install Python files from bcf8d100
#   4. Restore compiled .so extensions
#
# The EAGLE refactor (PRs #24724, #24735, #24859) was purely Python-level —
# the C/Rust extension APIs didn't change, so bcf8d100 Python code is
# compatible with v0.5.12's compiled extensions.
RUN set -e && \
    SGLANG_PATH=$(python3 -c "import sglang; print(sglang.__path__[0])") && \
    echo "sglang installed at: $SGLANG_PATH" && \
    \
    echo "Downloading sglang@${SGLANG_COMMIT}..." && \
    curl -sL "https://github.com/sgl-project/sglang/archive/${SGLANG_COMMIT}.tar.gz" \
        -o /tmp/sglang.tar.gz && \
    tar xzf /tmp/sglang.tar.gz -C /tmp && \
    SRC_DIR=$(ls -d /tmp/sglang-*/python/sglang) && \
    \
    echo "Backing up compiled extensions..." && \
    mkdir -p /tmp/so_backup && \
    cd "$SGLANG_PATH" && \
    find . \( -name "*.so" -o -name "*.pyd" \) -exec sh -c \
        'mkdir -p "/tmp/so_backup/$(dirname "$1")" && cp "$1" "/tmp/so_backup/$1"' _ {} \; && \
    \
    echo "Replacing Python source with ${SGLANG_COMMIT}..." && \
    rm -rf "$SGLANG_PATH"/* && \
    cp -a "$SRC_DIR"/* "$SGLANG_PATH/" && \
    \
    echo "Restoring compiled extensions..." && \
    cd /tmp/so_backup && \
    find . \( -name "*.so" -o -name "*.pyd" \) -exec sh -c \
        'mkdir -p "'"$SGLANG_PATH"'/$(dirname "$1")" && cp "$1" "'"$SGLANG_PATH"'/$1"' _ {} \; && \
    \
    rm -rf /tmp/sglang.tar.gz /tmp/sglang-* /tmp/so_backup && \
    echo "Done. sglang Python package replaced with ${SGLANG_COMMIT}"

# Patch _resolve_speculative_algorithm_alias to read config.json directly
# instead of AutoConfig.from_pretrained(). The drafter model's 'gemma4_assistant'
# model_type isn't in transformers CONFIG_MAPPING (not even in 5.6.0), so
# AutoConfig raises ValueError. Direct JSON parsing sidesteps this entirely.
COPY patch_server_args.py /tmp/patch_server_args.py
RUN python3 /tmp/patch_server_args.py && rm /tmp/patch_server_args.py

# Register 'gemma4_assistant' model type in transformers so ALL
# AutoConfig.from_pretrained() calls work (there are ~10 call sites in sglang).
# Installed as a site-packages module imported via .pth file on Python startup.
COPY register_gemma4_assistant.py /tmp/register_gemma4_assistant.py
RUN SITE_DIR=$(python3 -c "import site; print(site.getsitepackages()[0])") && \
    cp /tmp/register_gemma4_assistant.py "$SITE_DIR/register_gemma4_assistant.py" && \
    echo "import register_gemma4_assistant" > "$SITE_DIR/register_gemma4_assistant.pth" && \
    rm /tmp/register_gemma4_assistant.py && \
    echo "Registered gemma4_assistant in $SITE_DIR"
