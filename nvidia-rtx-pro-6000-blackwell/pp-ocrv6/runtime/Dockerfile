# PP-OCRv6 medium PaddleX serving runtime for NVIDIA Blackwell.
#
# The base image provides the official PaddlePaddle 3.3.1 CUDA 12.9 runtime.
# PaddleOCR and PaddleX are pinned to the 3.7 release that introduced PP-OCRv6.

FROM paddlepaddle/paddle@sha256:64fe5891cb9d8f114bcdf00375db652e8b211eaedfb1893fb806412cf4f053a7

RUN python -m pip install --no-cache-dir \
    "paddleocr==3.7.0" \
    "paddlex[ocr,serving]==3.7.0"

ENV PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK=True

EXPOSE 8080
