# 2026-12-20: CPU and host memory

Measured by the platform guide "Measuring CPU and host memory". The values set from it in `compose.yaml`:
reservations 5 CPUs and 26G, limits 8 CPUs and 32G; `hardware.memory.host_bytes` 32 GiB, the sum of the
container limits (one container).

## Setup

A rented machine with four RTX PRO 6000 Blackwell Server Edition and 256 CPUs. The engine runs this
profile's `compose.yaml` settings (image, arguments, environment) as a plain container, not as a platform
replica, so there is no metrics store. Measured on the machine instead, as the guide allows: the
container's own cgroup (v1) counters every 5 seconds. The engine is the only workload in the container; the
benchmark agents run on another machine.

- Cores: the rate of `cpuacct.usage` over 30 s.
- Used host memory: `memory.usage_in_bytes` less the reclaimable page cache (`total_cache` less
  `total_shmem`), as the guide's `memory_used_bytes`; the page cache of the weight reads (about 277 GB) is
  not counted, shared memory is.
- The container's own limits were far above the engine's use: a CPU quota of 122.9 cores and 684 GiB of
  memory.
- Driver-mapped host memory: the engine log names none (no `cpu_offload_gb`, `swap_space` or CUDA-mapped
  host memory line). The Engram cache (`DSV41_CACHE_GIB=8`, one 1 GiB budget per rank and Engram layer) is
  inside the container's memory.

## Windows

| Window | Samples | Cores, median | Cores, highest | Throttled | Host memory, peak | Limit hits | OOM kills |
|---|---|---|---|---|---|---|---|
| load: agentic office and coding benchmarks, 4 agents (8 at times), 2026-12-20 21:29 to 2026-12-21 03:33 UTC | 4,329 | 4.3 | 4.4 | 0 % | 25.3 GiB | 0 | 0 |
| start-up: the same engine and weights started fresh, with the abliterated variant's settings (its refusal direction applied at load time), 03:34 to 03:43 UTC | 119 | 4.2 | 5.0 | 0.3 % | 25.3 GiB | 0 | 0 |
| load: the abliterated variant, 4 agents, 03:44 to 04:34 UTC | 602 | 4.3 | 4.4 | 0 % | 25.1 GiB | 0 | 0 |

The load windows cover six hours of agent work: SpreadsheetBench, OfficeBench, Terminal-Bench and the
security benchmarks, thinking on, `reasoning_effort` high. At peak, 24.5 GiB of the used memory is the
engine's processes and 0.6 GiB shared memory.

## Values, by the guide's rules

- `reservations.cpus`: the median under load, 4.3, rounded up: 5.
- `limits.cpus`: the highest, 5.0 (start-up), times 1.5, rounded up: 8.
- `reservations.memory`: the peak, 25.3 GiB, rounded up: 26G.
- `limits.memory`: the peak times 1.25 (31.6 GiB), rounded up, at least 2 GiB above the peak: 32G.
- `hardware.memory.host_bytes`: the sum of the limits: 32 GiB (34359738368).

Not measured: more than 8 requests at once. The profile's `--max-running-requests 8` lets the engine work on
at most 8, so the agent load with up to 8 agents is the highest load it runs.

The raw samples are kept with the benchmark data of this session.
