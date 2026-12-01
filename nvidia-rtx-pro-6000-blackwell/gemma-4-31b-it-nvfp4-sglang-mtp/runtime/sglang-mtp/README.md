# SGLang MTP Patched Image

**Image:** `onpremai/sglang-mtp:bcf8d100`
**Base:** `lmsysorg/sglang:v0.5.12`
**Working commit:** `bcf8d100` (gemma4-mtp-fin branch)

## Why this image exists

Upstream `lmsysorg/sglang` broke Frozen-KV MTP speculative decoding in v0.5.12.
Three EAGLE refactor PRs (#24724, #24735, #24859) renamed fields and split classes
across the speculative decoding infrastructure without updating the `frozen_kv_mtp_*`
files. The result: `FrozenKVMTPVerifyInput.merge_batch` AttributeError on batch merge.

Tracked as [sglang#24912](https://github.com/sgl-project/sglang/issues/24912).

The original working Docker tag (`lmsysorg/sglang:gemma4-mtp`) was overwritten by
upstream with the broken build. The original digest is gone from Docker Hub.

## What this image does

Takes the v0.5.12 base (with all compiled C/Rust extensions, CUDA 13.0, system deps)
and replaces the `sglang` Python package with the last known-working version from
commit `bcf8d100`. The EAGLE refactor was purely Python-level, so bcf8d100's Python
code is compatible with v0.5.12's compiled extensions.

### Key differences from v0.5.12

| v0.5.12 (broken) | bcf8d100 (working) |
|---|---|
| `bonus_tokens` | `verified_id` |
| `EagleDraftExtendInput` (split) | Unified `EagleDraftInput` |
| `num_correct_drafts` | `num_accepted_drafts` |
| No None guard in `select_last_verified_seed` | None guard present |

## Build

No GPU required — pure Python overlay.

```bash
./build.sh          # build locally
./build.sh --push   # build and push to Docker Hub
```

## When to retire this image

When upstream fixes sglang#24912 and releases a new version with working FrozenKVMTP,
rebuild from that release and retire this patched image.

## Related

- Incident writeup: `docs/learnings/260526-floating-image-tags-broke-sglang-mtp.md`
- Catalog config: `catalog/rtx6k/gemma-4-31b-it-nvfp4-sglang-mtp/inference.yaml`
- JIT kernel warmup (separate concern): `../sglang-blackwell/`
