# 2026-12-20 - Decision benchmark and measured memory

Control plane and inference node 5.10.7, one RTX PRO 6000 Blackwell (Server Edition), the
profile at the drafts catalog's revision of this morning (`compose.yaml` as committed, with the
CPU and memory resources of this entry applied afterwards). Loading: 4.3 s weights, about 30 s to the first answer.

## Decision benchmark

`decide-text/1.0.1` and `decide-image/1.0.1`, run twice (20:55 and 21:12 UTC); the second run's
file is `benchmarks/2026-12-20-2112Z-decisionperfbench.yaml`, as the run wrote it.

| Workload | Run (UTC) | Plateau concurrency | Decisions/s (full pass) | Accuracy | Calibration error | Failed |
|---|---|---|---|---|---|---|
| decide-text/1.0.1 | 20:55 | 12 | 45.21 | 80.43 % | 0.0423 | 0 |
| decide-text/1.0.1 | 21:12 | 12 | 44.76 | 80.48 % | 0.0416 | 0 |
| decide-image/1.0.1 | 20:55 | 8 | 24.87 | 88.28 % | 0.0357 | 0 |
| decide-image/1.0.1 | 21:12 | 8 | 25.01 | 88.68 % | 0.0293 | 0 |

Groups (second run): aegis2 83.2 %, aegis2_response 79.4 %, atbench500 75.8 %, banking77-16 98.4 %, jailbreak_classification 92.8 %, medmcqa 71.8 %, medqa_usmle 76.2 %, mmlu_pro 68.7 %, prompt_injections 52.6 %, pubmedqa 70.0 %, scienceqa_text 92.4 %, scienceqa_image 94.0 %, vqa_rad 78.1 %. Text, seconds per decision at concurrency 1: p50 0.025, p95 0.045.

## GPU memory

From SGLang's start-up lines: `Load weight end ... mem usage=17.85 GB`; the memory pool
(KV cache at `fp8_e4m3` and the Gated DeltaNet state, from `Load weight end` to `Memory pool
end`) 7.48 GiB, `max_total_num_tokens=258,493`. No CUDA graphs (SGLang disables them
for this model). Peak of the replica's processes on its GPU during the second run:
31.20 GiB, so `runtime_overhead` is 5.87 GiB (activations of 16,384-token prefills and
the vision encoder, CUDA context). Hardware booking 33 GiB; the engine booking stays
26 GiB (`--mem-fraction-static 0.27`).

The node's metrics stopped arriving when the first run started
(https://github.com/onprem-ai/platform/issues/133), so the peak, the CPU and the host memory
were sampled on the machine every 3 s during the second run (277 samples): GPU memory per
process from `nvidia-smi`, and the container's cgroup files with the node's own formula
(`memory.current` less the page cache without shmem, less reclaimable slab; CPU from
`cpu.stat`).

## CPU and host memory

| Container | Window | Cores, median | Cores, highest | Throttled | Host memory, peak |
|---|---|---|---|---|---|
| inference | start-up (metrics store) | | 1.46 | 0 % | 3.69 GiB |
| inference | benchmark (sampled) | 1.02 | 2.75 | 0 % | 4.91 GiB |

Limit hits: 0.

Set: reservations 2 CPUs and 5G; limits 5 CPUs and 7G; `host_bytes` 7 GiB.

With these limits (revision `4b24d2a`) the replica loaded and answered the 11 answer checks
right. The container's `memory.events` after the start: `oom 0`, `oom_kill 0`, `max 11,834`: the
kernel reclaimed the page cache of the weight files at the limit while they loaded, which the
limit-hit counter counts (https://github.com/onprem-ai/platform/issues/119).
