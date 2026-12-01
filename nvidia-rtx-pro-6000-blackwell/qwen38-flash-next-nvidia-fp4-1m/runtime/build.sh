#!/usr/bin/env bash
# Builds onpremai/vllm-qwen38-flash-next:<tag>: the one-GPU profile's pinned image, plus this profile's warmed
# kernel caches, minus libraries this model never loads, flattened to one layer. See README.md.
#
#   ./export-cache.sh <running-replica-container>     # once, from a replica that is ready and has answered requests
#   ./build.sh <tag>
set -euo pipefail

BASE=${BASE:-ghcr.io/local-inference-lab/vllm:release-10152026@sha256:745feb916ee816f5409fd58386114be4f22fbede7f9c0e0a7b8c4fe8dac0fb29}
TAG=${1:?usage: build.sh <tag>}
IMAGE=${IMAGE:-onpremai/vllm-qwen38-flash-next}:$TAG

DP=/usr/local/lib/python3.12/dist-packages
# Not loaded by a warmed replica of this profile (checked in /proc/<pid>/maps of the engine processes), and not
# needed by its JIT: NVIDIA PyTorch container leftovers, TransformerEngine, apex, DALI, TensorRT, MKL SYCL.
# Kept on purpose: flash_attn_2_cuda (it is loaded), cuDNN, cuSOLVER, the CUDA compilers and LLVM.
PRUNE="/opt/pytorch /usr/local/cuda-13.4/NsightSystems-cli-2026.5.1 /usr/bin/nvshmem_13/perftest \
/usr/share/doc /usr/share/man /usr/share/info /var/lib/apt/lists/* /var/cache/apt/* \
$DP/transformer_engine $DP/transformer_engine-*.dist-info \
$DP/group_norm_cuda.cpython-312-x86_64-linux-gnu.so $DP/group_norm_v2_cuda.cpython-312-x86_64-linux-gnu.so \
$DP/apex $DP/apex_C.cpython-312-x86_64-linux-gnu.so $DP/apex-0.1.dist-info \
$DP/nvidia/dali $DP/nvidia_dali_cuda130-*.dist-info \
$DP/torch_tensorrt $DP/torch_tensorrt-*.dist-info $DP/tensorrt $DP/tensorrt-*.dist-info \
/usr/lib/x86_64-linux-gnu/libnvinfer* /usr/lib/x86_64-linux-gnu/libnvonnxparser* /usr/local/lib/libmkl_sycl*"

# NO_CACHE=1 builds the neutral base: the pinned image without the files this model never loads, in one layer, and no caches.
# Each profile's caches are then added as one thin layer on top (add-cache-layer.sh).
NO_CACHE=${NO_CACHE:-}
if [ -z "$NO_CACHE" ]; then
  [ -d cache/root/.cache/b12x ] || { echo "STOP: ./cache/root/ is missing; run ./export-cache.sh <container> first (README), or set NO_CACHE=1"; exit 1; }
fi

docker pull "$BASE"
docker image inspect "$BASE" > .base.json

# Stage 1 adds the caches and removes the unused files; stage 2 copies the result into one layer (a plain RUN rm
# leaves the files in the layers below, and the image no smaller), so the image's own settings are written again.
python3 - "$BASE" "$PRUNE" "$NO_CACHE" > Dockerfile <<'PY'
import json, sys
base, prune, no_cache = sys.argv[1], sys.argv[2].split(), sys.argv[3]
c = json.load(open('.base.json'))[0]['Config']
q = lambda v: '"' + v.replace('\\', '\\\\').replace('"', '\\"').replace('$', '\\$') + '"'
print(f'FROM {base} AS prune')
if not no_cache:
    print('COPY cache/root/ /root/')
print('RUN rm -rf ' + ' '.join(prune) + ' && ldconfig')
print('FROM scratch')
print('COPY --from=prune / /')
for e in c.get('Env') or []:
    k, v = e.split('=', 1)
    print(f'ENV {k}={q(v)}')
if c.get('WorkingDir'): print('WORKDIR', c['WorkingDir'])
if c.get('Entrypoint'): print('ENTRYPOINT', json.dumps(c['Entrypoint']))
if c.get('Cmd'): print('CMD', json.dumps(c['Cmd']))
PY
printf '.base.json\nDockerfile\n.dockerignore\nexport-cache.sh\nbuild.sh\nREADME.md\n' > .dockerignore

docker build -t "$IMAGE" -f Dockerfile .
docker images --format '{{.Repository}}:{{.Tag}} {{.ID}}' | grep "$IMAGE" || true
echo "built $IMAGE. Test it (README, \"Test\") before it is pushed."
