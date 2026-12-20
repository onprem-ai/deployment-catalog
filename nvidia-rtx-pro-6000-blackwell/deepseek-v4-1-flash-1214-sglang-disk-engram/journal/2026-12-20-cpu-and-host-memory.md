# 2026-12-20: CPU and host memory, measurement in progress

The CPU and memory values in `compose.yaml` (reservations 4 CPUs and 16G, limits 24 CPUs and 40G) and
`hardware.memory.host_bytes` (40 GiB) were not measured. This entry measures them by the platform guide
"Measuring CPU and host memory"; the values are set when both windows are complete.

## Setup

A rented machine with four RTX PRO 6000 Blackwell Server Edition, 256 CPUs; the engine runs this profile's
`compose.yaml` settings (image, arguments, environment) as a plain container, not as a platform replica, so
there is no metrics store. Measured on the machine instead, as the guide allows: the container's own cgroup
(v1) counters every 5 seconds. The engine is the only workload in the container; the benchmark agents run
on another machine.

- Cores: the rate of `cpuacct.usage` over 30 s.
- Used host memory: `memory.usage_in_bytes` less the reclaimable page cache (`total_cache` less
  `total_shmem`), as the guide's `memory_used_bytes`; the page cache of the weight reads is not counted.
- The container has no CPU limit below the machine and a memory limit of 684 GiB, so throttling and limit
  hits here only show that nothing held the engine back.
- Driver-mapped host memory: the engine log names none (no `cpu_offload_gb`, `swap_space` or CUDA-mapped
  host memory line). The Engram cache (`DSV41_CACHE_GIB=8`, one 1 GiB budget per rank and Engram layer) is
  inside the container's memory.

## Load window (so far)

Agentic office benchmark (SpreadsheetBench, four agents at once, thinking on, effort high),
21:29 to 21:53 UTC.

| Window | Cores, median | Cores, highest | Throttled | Host memory, peak | Limit hits | OOM kills |
|---|---|---|---|---|---|---|
| load, office agents (4) | 4.3 | 4.4 | 0 % | 25.3 GiB | 0 | 0 |

## Still to measure

- Load at the highest concurrency: SGLang `bench_serving`, 1 to 32 concurrent requests, 1,000-token and
  8,000-token prompts.
- Start-up: a fresh start of the engine, from the start to ready.

The raw samples are kept with the benchmark data of this session.
