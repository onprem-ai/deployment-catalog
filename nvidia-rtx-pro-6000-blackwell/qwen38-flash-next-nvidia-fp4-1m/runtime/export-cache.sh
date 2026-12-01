#!/usr/bin/env bash
# Copies the kernel caches of a warmed replica into ./cache/root/ (the build context of build.sh).
# The replica must be ready and have answered requests of the kinds it will serve (text, an image, a tool call):
# a kernel that was never needed is not in the cache and is compiled at the first start that needs it.
set -euo pipefail
C=${1:?usage: export-cache.sh <container>}
rm -rf cache && mkdir -p cache/root/.cache cache/root/.triton cache/root/.nv
docker cp "$C:/root/.cache/b12x" cache/root/.cache/b12x
docker cp "$C:/root/.triton/cache" cache/root/.triton/cache
docker cp "$C:/root/.nv/ComputeCache" cache/root/.nv/ComputeCache
echo "files: $(find cache -type f | wc -l)   size: $(du -sh cache | cut -f1)"
