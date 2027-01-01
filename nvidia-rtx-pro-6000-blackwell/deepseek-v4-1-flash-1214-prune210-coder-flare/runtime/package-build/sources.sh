#!/usr/bin/env bash
# Fetch the three sources at fixed commits, apply the 210-expert patch, pin the dependencies to those commits.
set -euo pipefail
cd "$(dirname "$0")"; mkdir -p src; cd src
get() { # name url commit
  [ -d "$1/.git" ] || git clone --quiet "$2" "$1"
  git -C "$1" fetch --quiet origin "$3" 2>/dev/null || true
  git -C "$1" checkout --quiet --force "$3"
}
get hyperflare-inference https://github.com/NVIDIA/hyperflare-inference 87112af5058fff929171071d3d732151eda344d5
get hyperflare-blackwell-recipes https://github.com/local-inference-lab/hyperflare-blackwell-recipes 4e9beaa91ce0af0892a8ff8f0794dcf947c8d864
FI=2aedcc95d37a518792762a38cb3b4ab0b090b892
git -C hyperflare-blackwell-recipes apply "$(cd .. && pwd)/recipe-210-experts.patch"
sed -i "s|^ignition = { git = .*|ignition = { path = \"../hyperflare-inference\" }|; s|\(flashinfer-python = { git = \"[^\"]*\", \)branch = \"main\"|\1rev = \"$FI\"|" hyperflare-blackwell-recipes/pyproject.toml
sed -i "s|\(flashinfer-python = { git = \"[^\"]*\", \)branch = \"main\"|\1rev = \"$FI\"|" hyperflare-inference/pyproject.toml
grep -n "ignition = {\|flashinfer-python = {" hyperflare-blackwell-recipes/pyproject.toml hyperflare-inference/pyproject.toml
git -C hyperflare-blackwell-recipes diff --stat
