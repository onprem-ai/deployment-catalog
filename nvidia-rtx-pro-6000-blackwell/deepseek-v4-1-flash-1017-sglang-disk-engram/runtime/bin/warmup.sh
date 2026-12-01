#!/usr/bin/env bash
# warmup.sh — runs inside build.sh's GPU container. Starts the engine with bin/serve-args,
# sends the checked warmup requests (warmup.py), stops the engine, and removes everything
# derived from the weights, so that only the kernel caches remain for `docker commit`.
set -uo pipefail

mapfile -t ARGS < <(grep -v -e '^[[:space:]]*#' -e '^[[:space:]]*$' /opt/dsv41/bin/serve-args)

/opt/dsv41/bin/dsv41-start python3 -m sglang.launch_server "${ARGS[@]}" &
server=$!

python3 /opt/dsv41/bin/warmup.py 8080
status=$?

kill -TERM "$server" 2>/dev/null || true
for _ in $(seq 1 60); do
    kill -0 "$server" 2>/dev/null || break
    sleep 2
done
if kill -0 "$server" 2>/dev/null; then
    echo "WARMUP engine did not stop after 120 s, killing it"
    pkill -KILL -f sglang || true
fi
wait "$server" 2>/dev/null || true

# No weights in the image: the checkpoint view holds links and 300 MiB of copied tensors.
rm -rf "${DSV41_MODEL_VIEW:-/opt/model-view}"
echo "WARMUP caches:"
du -sh /root/.triton /root/.cache/* /tmp/torchinductor_* 2>/dev/null || true
exit "$status"
