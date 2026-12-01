#!/usr/bin/env bash
# Adds ONE thin layer with kernel-cache files to an image that is already baked, without flattening it again.
# The new image shares the base's large layer; only the cache files it adds are new.
#
#   ./add-cache-layer.sh <base-image> <warmed-image> <new-tag> [<diff-against-image>]
#
# <base-image>   the image the new one is built FROM, pinned by digest: the neutral base (build.sh with NO_CACHE=1)
# <warmed-image> an image whose cache directories hold the files to add (the kernels of a profile, warmed in a replica and
#                exported with export-cache.sh, built into an image with build.sh)
# <new-tag>      the tag of the result, e.g. onpremai/vllm-qwen38-flash-next:20261121-2gpu
# <diff-against-image> optional, default <base-image>: the files to add are those of the warmed image that are new or different
#                (path, size, modification time) compared with THIS image. Give another profile's image to add only this profile's
#                own files when the warmed image holds the caches of both.
#
# Run as a user that can use Docker. The base image's ENV/ENTRYPOINT/CMD are inherited.
set -euo pipefail
BASE=${1:?usage: add-cache-layer.sh <base-image> <warmed-image> <new-tag> [<diff-against-image>]}
WARMED=${2:?}
TAG=${3:?}
DIFF=${4:-$BASE}
DIRS="/root/.cache/b12x /root/.triton /root/.nv"
W=$(mktemp -d); trap 'rm -rf "$W"' EXIT; cd "$W"

list() { docker run --rm --entrypoint sh "$1" -c "find $DIRS -type f -printf '%p\t%s\t%T@\n' 2>/dev/null | sort"; }
list "$DIFF" > base.txt
list "$WARMED" > warmed.txt
comm -13 base.txt warmed.txt | cut -f1 > delta.txt
echo "cache files: base $(wc -l < base.txt), warmed $(wc -l < warmed.txt), to add: $(wc -l < delta.txt)"
[ -s delta.txt ] || { echo "nothing to add"; exit 1; }

docker run --rm --entrypoint tar -v "$W/delta.txt:/delta.txt:ro" "$WARMED" -cf - -T /delta.txt 2>/dev/null > delta.tar
printf 'FROM %s\nADD delta.tar /\n' "$BASE" > Dockerfile
docker build -t "$TAG" .
docker image inspect "$BASE" --format 'base layers: {{len .RootFS.Layers}}'
docker image inspect "$TAG" --format 'layers now: {{len .RootFS.Layers}}'
echo "built $TAG. Test it (README, \"Test\") before it is pushed; only the new layer is uploaded."
