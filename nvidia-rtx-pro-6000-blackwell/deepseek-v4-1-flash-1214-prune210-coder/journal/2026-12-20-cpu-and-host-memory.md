# 2026-12-20: CPU and host memory

Not measured on this profile: its `compose.yaml` differs from `deepseek-v4-1-flash-1017-prune210-coder`'s only in
the served model name, the expert set (`DSV41_EXPERT_KEEP_SET`) and comments; the weights (1214 instead of 1017)
have the same tensors by name, type and shape. By the platform guide "Measuring CPU and host memory" it takes that
profile's measurement (its journal `2026-12-20-cpu-and-host-memory.md`): 2.05 cores median and 3.09 highest under
client load, 13.98 GiB host memory at the peak, 0 % throttled; the 8 GiB Engram cache (`DSV41_CACHE_GIB`) is
inside the container's memory and the engine names no driver-mapped host memory.

| Value | Set | Rule |
|---|---|---|
| `reservations.cpus` | 3 | median under load 2.05, rounded up |
| `limits.cpus` | 5 | highest under load 3.09 × 1.5 = 4.6, rounded up |
| `reservations.memory` | 14G | peak 13.98 GiB, rounded up |
| `limits.memory` | 18G | 13.98 × 1.25 = 17.5, rounded up; 4.0 GiB above the peak |
| `hardware.memory.host_bytes` | 18 GiB | the sum of the memory limits |
