# 2026-12-01 Host RAM per replica, measured for the limit

**Goal:** a limit and a booking that hold, for four replicas of this card on a 64 GB host. The card
was merged with a 24G limit, which was only the limit the first test ran with, not a measurement.

**Result:** with the image the card pins, one replica needs at most **10.6 GiB** at startup and
**7.4 GiB** while serving, 1M-token prompts included. A 12G limit holds with about 1.4 GiB to spare.
The startup peak comes from b12x's preparation workers, not from the PLE table. Without the baked
kernel caches a cold start compiles for well over 20 minutes and runs at a 12G limit.

## Method

Same host as `2026-12-01-disk-ple-native-aio.md`: one RTX PRO 6000 Blackwell per replica, 30 GB RAM,
NVMe RAID0, Docker's default seccomp profile, weights `b9ce18a` from a local directory.

- `2026-12-01-memtest.py.txt` starts replicas with `docker run`, one GPU each, from this card's own
  resolved `compose.yaml` (`docker compose config`): image, entrypoint, command, environment, mounts,
  `shm_size`. Only the memory limit, the GPU and optional overrides (`IMAGE`, `EXTRA_ENV`) are set
  from outside. `--memory-swap` equals the limit, so nothing goes to swap.
- `2026-12-01-memsample.sh.txt` reads each container's cgroup every second: `memory.stat` (anon,
  file, shmem, kernel), `memory.current`, `memory.peak` and `memory.events` (max, oom, oom_kill).
- `2026-12-01-memrun.sh.txt` waits for "Application startup complete", then runs prefill (8k
  prompts, 64 out) and decode (300 in, 1024 out) at 16 concurrent requests with
  `2026-12-01-bench.py.txt`, then the hidden-number test at 400k and 1.04M tokens
  (`../../qwen38-flash-next-nvidia-fp4-1m/journal/2026-11-15-needle.py.txt`).

**What counts against the limit:** anonymous memory, shmem and kernel memory. Page cache counts in
`memory.current` too, but the kernel reclaims it at the limit instead of killing the container, so
`memory.peak` (which includes cache) reads as the full limit in every run below and says nothing
about need. The tables use anon + shmem + kernel.

## Runs

| Run | Image | Compile workers | Limit | Startup peak (anon + shmem + kernel) | Serving peak | Ready after | Outcome |
|---|---|---|---|---|---|---|---|
| 1 | card's (`20261121-1gpu`, baked caches) | 8 (default) | 10G, **2 replicas started at once** | 10.0 GiB, at the limit | — | — | **both OOM-killed** at startup |
| A | card's | 8 (default) | 16G | **10.6 GiB** (anon 10.0) | **7.4 GiB** | 240 s | ok |
| B | card's | 2 (`B12X_COMPILE_WORKERS=2`) | 16G | 8.8 GiB (anon 8.7) | 7.2 GiB | 230 s | ok |
| C | `20261121-base` (no baked caches) | 4 (`B12X_COMPILE_WORKERS=4`) | 12G | 12.0 GiB, at the limit | — | not ready after 22 min | stopped by hand |

### Run 1: two replicas at 10G

Both replicas started at the same moment on the two GPUs. Anonymous memory rose twice: to about
9.6 GiB while InstantTensor loaded the weights (`INSTANTTENSOR_BACKEND=BUFFERED`), back to 5.2 GiB,
and again during b12x's weights preparation ("8 compiler workers"). In this run b12x **compiled**:
"124 cached, 62 compilations" out of 173. At about 9.7 GiB anon plus shmem and kernel the containers
reached 10G and the kernel killed them (oom_kill 1 each). Runs A and B, with the same image, compiled
nothing (157 groups, "0 compilations"); why run 1 compiled is not known. Candidates: two replicas
starting at once, or memory pressure changing what b12x plans. Not tested.

### Run A: the card as it is

Peaks by phase:

| Phase | anon + shmem + kernel |
|---|---|
| Startup (peak 25 s before ready, b12x preparation) | 10.6 GiB |
| Prefill 8k, 16 concurrent | 7.0 GiB |
| Decode, 16 concurrent | 7.0 GiB |
| Hidden number 400k and 1.04M | 7.4 GiB |

Anonymous memory at the end: 6.7 GiB. Prefill 10,592 tok/s (TTFT p50 3.2 s); decode 66.3 tok/s per
request at 16 concurrent; hidden number 6/6 (400k: 33.4 s, 1.04M: 112.7 s).

### Run B: two compile workers

b12x starts its preparation workers even when every kernel is cached; each costs about 0.3 GiB.
With 2 instead of 8 the startup peak falls by 1.8 GiB, to 8.8 GiB. Startup time was the same
(230 s against 240 s). Serving peaks, prefill (10,557 tok/s) and the hidden-number results (6/6,
same times) are unchanged; decode per request at 16 concurrent was 65.0 against 66.3 tok/s. The
cost of fewer workers when b12x does compile is not measured, and the setting is a change to
NVIDIA's environment, so the card keeps the default.

### Run C: no baked caches

The image `onpremai/vllm-qwen38-flash-next:20261121-base` is the card's image without the cache layer
(`../../qwen38-flash-next-nvidia-fp4-1m/runtime/README.md`); its PLE reader is the one
`container-files/ple-disk-setup.sh` expects. Every kernel compiles at start. With 4 workers and a 12G
limit, after 22 minutes b12x was still at "sequence.gdn_prefill: 7/157 ready, 1757 compilations".
Memory held at the limit (peak 12,279 of 12,288 MiB) and the cgroup hit it about 30.8 million times
(`memory.events` max), with no OOM kill: the kernel kept reclaiming, which slows the compile further.
Stopped by hand. A start without the baked caches therefore needs more than 12G or a long time, and
the card's image must keep its cache layer.

## For the limit

| | per replica | 4 replicas |
|---|---|---|
| Serving | 7.4 GiB | 29.6 GiB |
| Startup, card as it is | 10.6 GiB | 42.4 GiB if all four start at once |

Proposed, not yet applied to `compose.yaml` and `ai-deploy.yaml`: limit 12G, booking 10 GiB.

## Open

- Why run 1 compiled 62 kernels with the baked image, and whether four replicas starting at once on
  one host do the same (then the startup peak is higher than 10.6 GiB).
- Four replicas on the 64 GB target host: startup together, and disk contention with one weights
  volume.
