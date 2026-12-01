#!/bin/bash
# Prepares the engine to read the PLE n-gram table from disk without io_uring.
# 1. Replaces b12x's io_uring PLE reader with the native-AIO one (_ple_reader.c here).
#    b12x compiles loader/_storage.c, which includes _ple_reader.c, with cc when the
#    engine starts, so the copy takes effect without rebuilding the image.
# 2. Raises b12x's hard-coded PLE read queue depth from 64 to PLE_QUEUE_DEPTH.
# Refuses to start if the image's files are not the ones this was written against.
set -euo pipefail
B=/opt/venv/lib/python3.12/site-packages/flashinfer/experimental/b12x
READER="$B/loader/_ple_reader.c"
DISK="$B/sequence/ple_embedding/_disk.py"
EXPECTED_READER=36bcce65d3e131a02749a21105eda1771f80ca0e55686f84c576240fa783f585
DEPTH="${PLE_QUEUE_DEPTH:-256}"

actual=$(sha256sum "$READER" | cut -d' ' -f1)
patched=$(sha256sum /opt/profile-files/_ple_reader.c | cut -d' ' -f1)
if [ "$actual" != "$patched" ]; then
  if [ "$actual" != "$EXPECTED_READER" ]; then
    echo "ple-disk-setup: $READER is $actual, expected $EXPECTED_READER; the image changed, check the patch" >&2
    exit 1
  fi
  cp /opt/profile-files/_ple_reader.c "$READER"
fi
if ! grep -q "queue_depth: int = 64" "$DISK" && ! grep -q "queue_depth: int = $DEPTH" "$DISK"; then
  echo "ple-disk-setup: no 'queue_depth: int = 64' in $DISK; the image changed" >&2
  exit 1
fi
sed -i "s/queue_depth: int = 64/queue_depth: int = $DEPTH/" "$DISK"
echo "ple-disk-setup: native-AIO PLE reader ${patched:0:12}, queue depth $DEPTH"
