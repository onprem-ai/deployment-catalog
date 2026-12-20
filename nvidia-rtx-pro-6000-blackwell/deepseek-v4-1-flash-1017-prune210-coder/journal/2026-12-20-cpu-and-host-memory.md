# 2026-12-20 CPU and host memory

From the control plane's metrics store, replica 180bc3b6 on 2× RTX PRO 6000, container
`inference` (the only one), this profile's compose with thinking off by default (the one
change since, thinking on by default, changes output length, not the processes' CPU or host
memory). Client load: the agentic coding runs through the API gateway, 250 to 800 requests
per 10 minutes.

| Window (UTC) | Cores, median | Cores, highest | Throttled | Host memory, peak |
|---|---|---|---|---|
| start-up 2026-12-16 00:00-00:12 | 1.59 | 2.53 | 0 % | 5.58 GiB |
| client load 2026-12-16 00:12-07:35 | 2.05 | 3.09 | 0 % | 13.98 GiB |
| light load 2026-12-16 07:35-14:05 | 1.60 | 2.27 | 0 % | 13.98 GiB |

Memory limit hits and OOM kills: the metrics store has no series for this replica (the node
did not report these counters then). The same compose with the cyber expert set, measured on
2026-12-20, counted about 4,000 limit hits at a 32G limit with at most 9 GiB used and 0 OOM
kills: the page cache of the weight reads counts against the limit and is reclaimed. Host
memory includes the 8 GiB Engram cache (`DSV41_CACHE_GIB`).

Values by the table "From the measurement to the profile" of the platform guide "Measuring
CPU and host memory":

| Value | Set | Rule |
|---|---|---|
| `reservations.cpus` | 3 | median under load 2.05, rounded up |
| `limits.cpus` | 5 | highest under load 3.09 × 1.5 = 4.6, rounded up |
| `reservations.memory` | 14G | peak 13.98 GiB, rounded up |
| `limits.memory` | 18G | 13.98 × 1.25 = 17.5, rounded up; 4.0 GiB above the peak |
| `hardware.memory.host_bytes` | 18 GiB | the sum of the memory limits |
