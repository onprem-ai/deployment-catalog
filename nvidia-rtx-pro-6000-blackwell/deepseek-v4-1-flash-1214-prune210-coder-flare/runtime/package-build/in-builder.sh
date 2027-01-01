#!/usr/bin/env bash
# Runs inside the builder container. $1: sync | help | export [extra flags]
set -euo pipefail
cd /work/src/hyperflare-blackwell-recipes
mkdir -p /root/.config/flare
[ -f /root/.config/flare/config.toml ] || printf '[paths]\ncore_cache = "/work/cores"\nexport_staging = "/work/staging"\nkernel_cache = "/work/kernels"\n' > /root/.config/flare/config.toml
case "$1" in
  sync)   uv sync --extra test ;;
  help)   .venv/bin/ignition export /work/pruned --help ;;
  export) shift; .venv/bin/ignition export /work/pruned --gpus 0,1 --tp 2 --verbose "$@" ;;
esac
