# 2026-12-20 - Decision benchmark and measured memory

Control plane and inference node 5.10.7, one RTX PRO 6000 Blackwell (Server Edition), the
profile at the drafts catalog's revision of this morning (`compose.yaml` as committed, with the
CPU and memory resources of this entry applied afterwards). Loading: 8.1 s weights, about 40 s to the first answer.

## Decision benchmark

`decide-text/1.0.1` and `decide-image/1.0.1`, run twice (20:55 and 21:12 UTC); the second run's
file is `benchmarks/2026-12-20-2112Z-decisionperfbench.yaml`, as the run wrote it.

| Workload | Run (UTC) | Plateau concurrency | Decisions/s (full pass) | Accuracy | Calibration error | Failed |
|---|---|---|---|---|---|---|
| decide-text/1.0.1 | 20:55 | 16 | 21.18 | 83.73 % | 0.0334 | 0 |
| decide-text/1.0.1 | 21:12 | 12 | 21.13 | 83.70 % | 0.0339 | 0 |
| decide-image/1.0.1 | 20:55 | 8 | 14.18 | 89.48 % | 0.0237 | 0 |
| decide-image/1.0.1 | 21:12 | 8 | 14.31 | 89.75 % | 0.0264 | 0 |

Groups (second run): aegis2 84.0 %, aegis2_response 80.6 %, atbench500 94.8 %, banking77-16 97.6 %, jailbreak_classification 96.2 %, medmcqa 72.5 %, medqa_usmle 84.8 %, mmlu_pro 68.0 %, prompt_injections 82.8 %, pubmedqa 68.4 %, scienceqa_text 94.2 %, scienceqa_image 95.0 %, vqa_rad 79.3 %. Text, seconds per decision at concurrency 1: p50 0.047, p95 0.090.

## GPU memory

From SGLang's start-up lines: `Load weight end ... mem usage=28.73 GB`; the memory pool
(KV cache at `fp8_e4m3` and the Gated DeltaNet state, from `Load weight end` to `Memory pool
end`) 9.78 GiB, `max_total_num_tokens=169,807`. No CUDA graphs (SGLang disables them
for this model). Peak of the replica's processes on its GPU during the second run:
50.81 GiB, so `runtime_overhead` is 12.30 GiB (activations of 16,384-token prefills and
the vision encoder, CUDA context). Hardware booking 53 GiB; the engine booking stays
40 GiB (`--mem-fraction-static 0.41`).

The node's metrics stopped arriving when the first run started
(https://github.com/onprem-ai/platform/issues/133), so the peak, the CPU and the host memory
were sampled on the machine every 3 s during the second run (277 samples): GPU memory per
process from `nvidia-smi`, and the container's cgroup files with the node's own formula
(`memory.current` less the page cache without shmem, less reclaimable slab; CPU from
`cpu.stat`).

## CPU and host memory

| Container | Window | Cores, median | Cores, highest | Throttled | Host memory, peak |
|---|---|---|---|---|---|
| inference | start-up (metrics store) | | 1.42 | 0 % | 3.38 GiB |
| inference | benchmark (sampled) | 1.06 | 2.11 | 0 % | 4.56 GiB |

Limit hits: 241 (at the earlier 32 GiB limit, while the 30.7 GB of weights passed through the page cache at load; no out-of-memory kill).

Set: reservations 2 CPUs and 5G; limits 4 CPUs and 7G; `host_bytes` 7 GiB.

With these limits (revision `4b24d2a`) the replica loaded and answered the 11 answer checks
right. The container's `memory.events` after the start: `oom 0`, `oom_kill 0`, `max 314`: the
kernel reclaimed the page cache of the weight files at the limit while they loaded, which the
limit-hit counter counts (https://github.com/onprem-ai/platform/issues/119).
