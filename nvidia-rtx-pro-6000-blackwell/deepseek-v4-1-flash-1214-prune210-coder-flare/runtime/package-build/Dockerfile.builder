# Build environment for exporting a Flare core: CUDA 13.2 toolkit (nvcc, CUPTI), Rust, uv, Python 3.12.
FROM nvidia/cuda:13.2.1-devel-ubuntu24.04
ENV DEBIAN_FRONTEND=noninteractive CUDA_HOME=/usr/local/cuda PATH=/root/.cargo/bin:/root/.local/bin:$PATH
RUN apt-get update && apt-get install -y --no-install-recommends \
      build-essential cmake ninja-build nasm pkg-config protobuf-compiler libssl-dev python3-dev liburing-dev \
      git curl ca-certificates && rm -rf /var/lib/apt/lists/*
RUN curl -sSf https://sh.rustup.rs | sh -s -- -y --profile minimal --default-toolchain 1.94.1 \
 && curl -LsSf https://astral.sh/uv/install.sh | sh
WORKDIR /work
