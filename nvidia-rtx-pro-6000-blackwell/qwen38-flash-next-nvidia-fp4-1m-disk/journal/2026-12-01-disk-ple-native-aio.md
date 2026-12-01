# 2026-12-01 PLE table on disk with a native-AIO reader (issue #33)

**Goal:** serve `qwen38-flash-next-nvidia-fp4-1m` with the 26.8 GiB PLE n-gram table kept on disk
instead of in host memory, so a replica fits small hosts and several replicas share a host.

**Result:** it works under Docker's default seccomp profile. Host RAM per replica is 5.5 GiB
anonymous memory instead of about 32 GiB. Decode runs at the speed of the host-memory profile,
prefill is 22-28 % slower, and the hidden-number test passes 12/12 up to 1.04M tokens.

## Why a patch is needed

NVIDIA's engine (`onpremai/vllm-qwen38-flash-next:20261121-1gpu`) supports
`VLLM_PLE_TABLE_MEMORY=disk`: b12x keeps no table, and each step reads the rows it needs from the
checkpoint's safetensors files with O_DIRECT. Its reader uses io_uring, though, and b12x has no other
transport besides GDS. Docker's default seccomp profile refuses `io_uring_setup`/`enter`/`register`,
and the platform refuses `SecurityOpt` (platform-alpha #193). On the test host the kernel even sets
`kernel.io_uring_disabled = 2`. The stock reader therefore fails in the container:

```
RuntimeError: io_uring initialization failed: Operation not permitted; enable io_uring in the kernel/container policy
```

The DeepSeek V4.1 disk-Engram profiles had the same problem and read with Linux native AIO on O_DIRECT,
which the default seccomp profile allows.

## The patch

`container-files/_ple_reader.c` replaces b12x's `loader/_ple_reader.c`
(`flashinfer/experimental/b12x/loader/` in the image). Only the I/O loop changes: the io_uring ring,
registered buffers and files, `read_fixed` and CQE drain become `io_setup` / `io_submit` /
`io_getevents` (raw syscalls, no libaio) on the same O_DIRECT descriptors that `_row_plan.h` opens.
Planning (row-to-block mapping, dedup, coalescing into reads of up to 64 KiB), the Python API, the
error semantics (short reads and I/O errors fail the step; a failed submit poisons the reader) and the
stats keys are unchanged. The image's file is b12x 1.5.1's apart from clang-format, so the patch is
written against both.

No image rebuild: b12x compiles `loader/_storage.c`, which `#include`s `_ple_reader.c`, with `cc` when
the engine starts, and caches the build by a hash of the sources. `container-files/ple-disk-setup.sh`
copies the reader in before `vllm serve` and refuses to start if the image's reader is not the one the
patch was written against (sha256 `36bcce65…`).

The same script raises the PLE read queue depth. b12x hard-codes it as the default `queue_depth: int = 64`
of `DiskTable` (`sequence/ple_embedding/_disk.py`) and vLLM passes none; the script rewrites it to
`PLE_QUEUE_DEPTH` (256).

## Checks

**Reader, byte-exact** (`2026-12-01-test_reader.py.txt`, inside the image on one GPU, default seccomp):
a synthetic three-shard table with 80-byte rows and a 10-byte scale plane (the NVFP4 row shape), an
unaligned file offset, a short last shard, random IDs with duplicates and out-of-range values (which
must come back as zeros), full and partial TP ranges, queue depths 1, 7 and 64, and shards of 1,000 and
100,000 rows (about 1,250 reads per batch, so the refill loop runs hundreds of times). Every batch is
compared byte for byte with a direct read. A file truncated after registration must fail with
"short PLE read". **PASS.**

**Weights:** `nvidia/Qwen3.8-Flash-Next-FP4-Local@b9ce18a`, the card's revision; all 21 shard
sha256 values match Hugging Face's.

**Serving:** the engine maps one AIO ring, holds PLE shards 15-21 open with `O_DIRECT`
(flags `02144000`), pins no host memory (`VmPin 0`), and loads 71.71 GiB of weights to the GPU, the
same as the host-memory profile, so the table is on neither GPU nor host. KV cache: 1,093,873 tokens
(15.83 GiB), about 2 % less than the host-memory profile's 1,114,309.

## Benchmark

One RTX PRO 6000 Blackwell Server Edition, host with 30 GB RAM, weights on two WD SN7100 NVMe in
RAID0 (XFS), container limit 24G. Workloads from `2026-12-01-bench.py.txt`, shaped like the catalog's
`max-prefill` (8k prompt, 64 out) and `max-decode` (300 in, 1024 out); every prompt is random, so
neither the prefix cache nor recently read rows help. The host-memory column is this card's
predecessor (`qwen38-flash-next-nvidia-fp4-1m`, 2026-11-15) on another host, with an older image
and the platform load generator: indicative, not like for like.

| | disk, queue depth 64 | **disk, queue depth 256** | host memory (2026-11-15) |
|---|---|---|---|
| Prefill 8k/64, 1 request | 6,081 tok/s, TTFT p50 0.89 s | **7,092 tok/s, TTFT p50 0.79 s** | 9,031 tok/s, 0.54 s |
| Prefill 8k/64, 16 concurrent | 8,670 tok/s, TTFT p50 3.9 s | **10,190 tok/s, TTFT p50 3.1 s** | 14,082 tok/s, 1.7 s |
| Decode 300/1024, 1 request | 193 tok/s | **228 tok/s** | 214 tok/s |
| Decode 300/1024, 16 concurrent, per request | 54.6 tok/s | **63.1 tok/s** | ~66 tok/s (ITL p50 15 ms) |

- Disk reads: about 490 MB per 8k prompt, or about 61 KB per prompt token, because a row lookup
  touches two 4 KiB pages (80 weight bytes and 10 scale bytes in separate tensors). Decode reads
  40-220 MB/s.
- Prefill is where the table costs: each step's rows are read before its forward, and a prompt
  chunk needs tens of thousands of them. Decode needs few rows per step.

**Long context**, the card's hidden-number script (`../../qwen38-flash-next-nvidia-fp4-1m/journal/2026-11-15-needle.py.txt`),
queue depth 64, YaRN to 1M:

| Prompt tokens | Result | Time to answer | Host memory profile (2026-11-15) |
|---|---|---|---|
| 31,761 | 3 of 3 | 2.6-6.7 s (first request cold) | 2.2 s |
| 127,900 | 3 of 3 | 10.6-11.0 s | 8.8 s |
| 399,664 | 3 of 3 | 34.7-40.6 s | 32 s |
| 1,038,746 | 3 of 3 | 115-120 s | 113 s |

## Host memory

| | disk (this card) | host memory (predecessor) |
|---|---|---|
| Anonymous memory at rest | 5.5 GiB (engine RSS 3.4-4.4 GiB) | 31.6 GiB resident |
| Pinned host memory | 0 | 26.8 GiB (the table) |
| Anonymous memory, startup peak | 8.3 GiB | 33.9 GiB |
| cgroup peak while loading | 16.5-17.3 GiB, mostly page cache | 33.9 GiB |

The cgroup's usage beyond the anonymous memory is page cache from the weight load, which the kernel
reclaims. Booking 12 GiB (startup peak 8.3 GiB plus headroom), limit 24G (the tested limit).

## Card validation

This directory as committed, started with `docker compose -f compose.yaml` on the same host (only the
`model` volume bound to the local weights; default seccomp, no `SecurityOpt`, 24G limit, 8G shm):

- `ple-disk-setup: native-AIO PLE reader 15a1583b8709, queue depth 256`, ready after 270 s;
  71.71 GiB weights, KV cache 1,093,873 tokens.
- The card's smoke test request: HTTP 200.
- Anonymous memory: 8.3 GiB at the startup peak, 4.7 GiB after the runs below (cgroup peak 16.6 GiB with page cache).
- Prefill 8k/64, 1 request: 7,206 tok/s, TTFT p50 0.77 s. Decode 300/1024, 1 request: 206 tok/s.

## Open

- A like-for-like host-memory baseline: same image, same bench, a host with at least 40 GB RAM.
- Prefill: queue depth 512; overlapping each step's reads with the previous step's compute.
- Two replicas on one host (one per GPU, one weights volume): disk contention and RAM.
- Upstream: offer the AIO transport to b12x as a `B12X_DISK_BACKEND` option, so the copy can go.
