# SPDX-License-Identifier: Apache-2.0
#
# vLLM for Ling 3.2 Air: the stock vLLM nightly this profile was measured on, plus the four
# Python files of the model's processor.
#
# The model's image and chat processor is custom code (preprocessor_config.json auto_map):
# processing_bailingmm2.py and image_processing_bailingmm2.py, which import
# bailingmm_utils.py and bailingmm_utils_video.py. They are part of this image, fetched from
# the publisher's repository (inclusionAI/Ling-3.2-air, MIT) at the pinned revision and
# checked by SHA-256, so the weights download holds no file that can run code. The start
# command links them beside the checkpoint's config. The publisher's model, configuration
# and tokenizer files are not needed and not included.
#
# Read in full on 2026-11-28: image, video and chat preprocessing. bailingmm_utils.py has
# helpers that fetch a URL or open a local path when given a string; the processor call the
# engine uses does not reach them. bailingmm_utils_video.py parses environment values such as
# MAX_TOKENS and MAX_FPS as numbers at import.
#
# Nothing is compiled or warmed: no kernel cache is baked in.
#
# Build: docker build -t onpremai/vllm-ling32:cu134-nightly-a2bcb56-proc1 runtime/
FROM vllm/vllm-openai@sha256:76a533475156ffdb3656ccc389d0c71f5cec16897c0f490ac43e4f379c4b4f0d

ARG LING=https://huggingface.co/inclusionAI/Ling-3.2-air/resolve/ff099487f6f57165e6fa9386ad61fddfafc78b76
ADD --chmod=644 --checksum=sha256:36583da9130158af78f3b98bcc8834dbbb121742bb31e008da231e4f400a65ab \
    ${LING}/processing_bailingmm2.py /opt/ling-processor/processing_bailingmm2.py
ADD --chmod=644 --checksum=sha256:8a9d98a542b8173cb5cf35922e0724cb9cc40a4094b3cae170e3c48508bdc051 \
    ${LING}/image_processing_bailingmm2.py /opt/ling-processor/image_processing_bailingmm2.py
ADD --chmod=644 --checksum=sha256:6b2ad6f64ec44fe2703f381ce01c12495aefc51d49a0d5061f8db5cd7d735792 \
    ${LING}/bailingmm_utils.py /opt/ling-processor/bailingmm_utils.py
ADD --chmod=644 --checksum=sha256:37e1c995afe822b2dbfbe13474b1560599219afb8b4ff0eb4092405966e5eb49 \
    ${LING}/bailingmm_utils_video.py /opt/ling-processor/bailingmm_utils_video.py

LABEL org.opencontainers.image.title="vLLM for Ling 3.2 Air with the model's processor code" \
      org.opencontainers.image.licenses="Apache-2.0 AND MIT"
