# onpremai/sglang-gemma4-mtp:bcf8d100 + gemma4 streaming tool-call index fix
#
# Pure-Python overlay: patches one file, gemma4_detector.py, so the streamed
# OpenAI tool_calls[].index counts the calls in the response instead of
# repeating the tool's position in the request's `tools` list
# (sgl-project/sglang#25073, unfixed upstream; seen on
# gemma-4-31b-it). Everything else -- MTP overlay, .so extensions, CUDA --
# comes from the pinned base image untouched.
#
# NO GPU REQUIRED.
#
# Build:
#   ./build.sh                    # build locally
#   ./build.sh --push             # build and push to Docker Hub

ARG BASE_IMAGE=onpremai/sglang-gemma4-mtp:bcf8d100@sha256:fa603faf4f7d8b80be34e0f7b9c092bd6b255f2852aa737b60053d8d55091cdb

FROM ${BASE_IMAGE}

# Fails the build if the detector source does not match the version the patch
# targets, so a base-image bump cannot silently drop the fix.
COPY patch_gemma4_tool_index.py /tmp/patch_gemma4_tool_index.py
RUN python3 /tmp/patch_gemma4_tool_index.py && \
    python3 -c "import sglang.srt.function_call.gemma4_detector as m; \
src = open(m.__file__).read(); \
assert '_tool_indices.get(' not in src, 'patch not applied'; \
print('gemma4_detector import OK, patch verified')" && \
    rm /tmp/patch_gemma4_tool_index.py
