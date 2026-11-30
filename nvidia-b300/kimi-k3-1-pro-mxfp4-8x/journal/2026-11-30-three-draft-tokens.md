# 2026-11-30 Benchmark with 3 draft tokens, GPU memory, CPU, host memory and GPU power

**Hardware:** one machine with eight NVIDIA B300 SXM6 PC (275,040 MiB each, CUDA compute capability
10.3), 192 vCPUs, 2,724 GiB of RAM, Ubuntu 24.04; the same disk as on 2026-11-29, another machine.
All eight GPUs. **Engine:** vLLM's Kimi K3.1 build, image
`vllm/vllm-openai:kimi-k31@sha256:904520f3…`. Deployed through the control plane's development stack
from the `drafts` catalog, inference service `802d238e-3af2-448f-a4ab-633321df5064`; the inference
node ran release 5.7.0 and reached the control plane through an SSH tunnel. The control plane knew
the B300 from its hardware catalog this time.

**Precision:** weights as Moonshot AI ships them (routed experts MXFP4 with MXFP8 activations, the
rest 16-bit); KV cache FP8 (`--kv-cache-dtype fp8`); the DSpark drafter 16-bit.

**Goal:** the profile's benchmark with 3 draft tokens instead of 5, after the probe of 2026-11-29
(journal `2026-11-29-first-start-on-eight-b300.md`). The benchmark file with 5 draft tokens named the
earlier `compose.yaml` and leaves the profile; its figures stay in that journal. `display.maturity`
is now `stable`. 05:59 to 07:37 UTC.

## Time to ready

The weights were read into the machine's file cache first (about 35 minutes after the machine came
up). From the deploy request to the replica serving: **10.4 minutes** (06:39:14 to 06:49:39 UTC).

- `Started 8 API server processes`.
- `Model loading took 195.04 GiB memory and 159.771170 seconds` on each GPU.
- `Graph capturing finished in 86 secs, took 7.59 GiB`, then, after the KV cache was sized,
  `Graph capturing finished in 64 secs, took 5.37 GiB`.
- `Free memory on device (265.08/267.69 GiB) on startup. Desired GPU memory utilization is (0.9488,
  253.98 GiB). Actual usage is 200.3 GiB for consumed memory (weights + non-torch), 17.97 GiB for
  peak activation, and 5.37 GiB for CUDAGraph memory`; `--kv-cache-memory=32425872857 (30.2 GiB)`.
- `GPU KV cache size: 2,102,892 tokens, Maximum concurrency for 1,048,576 tokens per request: 2.01x`.
- `init engine (profile, create kv cache, warmup model) took 269.55 s`.

## Answer checks (through the API gateway)

| Check | Result |
|---|---|
| Image: left half red, right half blue | correct |
| 8 questions with known answers, 3 times each, temperature 0.7 | 24 / 24 |
| Reasoning: default, `reasoning_effort` low and high | correct; 92, 15 and 42 reasoning tokens |
| `chat_template_kwargs: {"enable_thinking": false}` | reasoning off: 0 reasoning tokens, correct answer |
| Two tool calls in one turn; answer from both results | yes; yes |
| Hidden code at 213,827 / 427,521 / 858,249 prompt tokens | found; 13.4 / 22.2 / 49.1 s |

## Benchmark

`benchmarks/2026-11-30-0651Z-llmperfbench.yaml`, 06:51:52 to 07:34:16 UTC, load generator `dev-892868be` from a local registry. No request
failed.

| Workload | 1 request | Plateau | Best |
|---|---|---|---|
| `max-prefill/1.0.0` | 11,301 prefill tok/s, first token after 0.37 s | 20 | 22,553 prefill tok/s at 32 |
| `max-decode/1.1.0` | 223 decode tok/s, 4.1 ms per token | 80 | 3,674 decode tok/s at 80 |
| `mixed-load/1.1.0` | 189 decode tok/s | 64 | 1,800 decode tok/s at 80 |

**3 against 5 draft tokens** (5: the benchmark of 2026-11-29, the same image and settings otherwise):

| `max-decode`, requests in flight | 1 | 8 | 32 | 48 | 64 | 80 | 96 |
|---|---|---|---|---|---|---|---|
| 3 tokens, decode tok/s | 223 | 1,027 | 2,198 | 2,879 | 3,365 | 3,674 | 3,674 |
| 5 tokens, decode tok/s | 221 | 1,056 | 2,345 | 2,824 | 2,807 | 2,812 | |
| 3 tokens, first token p50 | 0.07 s | | | 0.17 s | 0.19 s | 0.54 s | 3.7 s |
| 5 tokens, first token p50 | 0.08 s | | | 0.41 s | 6.4 s | 12.0 s | |

| `mixed-load`, requests in flight | 1 | 24 | 48 | 64 | 80 | 96 |
|---|---|---|---|---|---|---|
| 3 tokens, decode tok/s | 189 | 1,204 | 1,519 | 1,719 | 1,800 | 1,769 |
| 5 tokens, decode tok/s | 178 | 1,189 | 1,408 | 1,360 | | |
| 3 tokens, first token p50 | 0.10 s | 0.29 s | 0.33 s | 0.44 s | 2.0 s | 5.3 s |
| 5 tokens, first token p50 | 0.10 s | 0.37 s | 1.27 s | 5.27 s | | |

- `max-prefill` is the same within the scatter (22,553 against 22,640 at best).
- DSpark under the benchmark's load: 1,534,879 drafts, acceptance by position 0.81, 0.62, 0.48; 1.91
  of 3 draft tokens accepted on average (2.39 of 5 with 5 tokens).
- The engine counted 17 preemptions in the run (6 with 5 tokens): at the highest levels the KV cache
  still runs short at moments.

## GPU memory

Read every 30 s during the run (`inference_services_read` `get`, `vram_used_bytes`): 86 samples,
the highest of the eight GPUs.

| Part | Bytes | GiB | Source |
|---|---|---|---|
| `model_weights` | 209,422,605,353 | 195.04 | `Model loading took 195.04 GiB memory` (the drafter included) |
| `cuda_graphs` | 5,765,993,595 | 5.37 | `Graph capturing finished in 64 secs, took 5.37 GiB` |
| `kv_cache` | 32,425,872,857 | 30.20 | `--kv-cache-memory=32425872857 (30.2 GiB)` in the engine's own account |
| `runtime_overhead` | 28,408,480,131 | 26.46 | the peak minus the parts above; the engine names 17.97 GiB of it as peak activation |
| **Peak** | 276,022,951,936 | 257.07 | at 07:32:59 UTC; 257.06 GiB right after the start |

- The engine's budget from the log is 253.98 GiB, the engine booking. The peak is 3.07 GiB above it.
- Hardware booking 264 GiB: 6.93 GiB of headroom.

## CPU and host memory

Read every 30 s on the machine during the run (`docker stats` for the replica's container): 93
samples. CPU at most 9.4 CPUs (median 9.4); host memory of the container 72.7 to 73.2 GiB; host
memory in use on the machine at most 92.4 GiB. The limits are 96 CPUs and 512G.

## GPU power

Each level's window is its end, read every 5 s from the benchmark's progress, minus its
`window_seconds`; the power is the sum of the eight GPUs from `nvidia-smi` on the machine, every 5 s.
The energy figures divide that power by the level's rate. A window can be up to 5 s late. The power
limit is 1,100 W for each GPU, the default and the maximum.

| Workload | Requests in flight | GPU power, 8 GPUs (W) | Rate | Energy |
|---|---|---|---|---|
| max-prefill/1.0.0 | 1 | 6,565 | 11,301 prefill tok/s | 580.9 J per 1,000 prompt tokens |
| max-prefill/1.0.0 | 2 | 7,285 | 14,441 prefill tok/s | 504.5 J per 1,000 prompt tokens |
| max-prefill/1.0.0 | 4 | 7,607 | 17,928 prefill tok/s | 424.3 J per 1,000 prompt tokens |
| max-prefill/1.0.0 | 8 | 8,244 | 19,803 prefill tok/s | 416.3 J per 1,000 prompt tokens |
| max-prefill/1.0.0 | 12 | 7,579 | 19,907 prefill tok/s | 380.7 J per 1,000 prompt tokens |
| max-prefill/1.0.0 | 16 | 8,413 | 21,183 prefill tok/s | 397.2 J per 1,000 prompt tokens |
| max-prefill/1.0.0 | 20 | 8,114 | 21,927 prefill tok/s | 370.0 J per 1,000 prompt tokens |
| max-prefill/1.0.0 | 24 | 8,340 | 21,909 prefill tok/s | 380.7 J per 1,000 prompt tokens |
| max-decode/1.1.0 | 1 | 4,479 | 223 decode tok/s | 20.07 J per output token |
| max-decode/1.1.0 | 2 | 4,607 | 389 decode tok/s | 11.85 J per output token |
| max-decode/1.1.0 | 4 | 5,222 | 643 decode tok/s | 8.12 J per output token |
| max-decode/1.1.0 | 8 | 5,640 | 1,027 decode tok/s | 5.49 J per output token |
| max-decode/1.1.0 | 12 | 5,990 | 1,320 decode tok/s | 4.54 J per output token |
| max-decode/1.1.0 | 16 | 6,063 | 1,516 decode tok/s | 4.00 J per output token |
| max-decode/1.1.0 | 20 | 6,049 | 1,668 decode tok/s | 3.63 J per output token |
| max-decode/1.1.0 | 24 | 6,247 | 1,933 decode tok/s | 3.23 J per output token |
| max-decode/1.1.0 | 32 | 6,457 | 2,198 decode tok/s | 2.94 J per output token |
| max-decode/1.1.0 | 40 | 6,870 | 2,591 decode tok/s | 2.65 J per output token |
| max-decode/1.1.0 | 48 | 7,074 | 2,879 decode tok/s | 2.46 J per output token |
| max-decode/1.1.0 | 64 | 6,156 | 3,365 decode tok/s | 1.83 J per output token |
| max-decode/1.1.0 | 80 | 7,515 | 3,674 decode tok/s | 2.05 J per output token |
| max-decode/1.1.0 | 96 | 7,300 | 3,674 decode tok/s | 1.99 J per output token |
| mixed-load/1.1.0 | 1 | 4,751 | 189 decode tok/s | 25.18 J per output token |
| mixed-load/1.1.0 | 2 | 5,018 | 303 decode tok/s | 16.59 J per output token |
| mixed-load/1.1.0 | 4 | 4,989 | 529 decode tok/s | 9.43 J per output token |
| mixed-load/1.1.0 | 8 | 6,266 | 762 decode tok/s | 8.22 J per output token |
| mixed-load/1.1.0 | 12 | 6,192 | 902 decode tok/s | 6.86 J per output token |
| mixed-load/1.1.0 | 16 | 7,656 | 982 decode tok/s | 7.80 J per output token |
| mixed-load/1.1.0 | 20 | 6,389 | 1,120 decode tok/s | 5.71 J per output token |
| mixed-load/1.1.0 | 24 | 6,562 | 1,204 decode tok/s | 5.45 J per output token |
| mixed-load/1.1.0 | 32 | 6,706 | 1,321 decode tok/s | 5.08 J per output token |
| mixed-load/1.1.0 | 40 | 7,452 | 1,424 decode tok/s | 5.23 J per output token |
| mixed-load/1.1.0 | 48 | 7,464 | 1,519 decode tok/s | 4.91 J per output token |
| mixed-load/1.1.0 | 64 | 7,512 | 1,719 decode tok/s | 4.37 J per output token |
| mixed-load/1.1.0 | 80 | 7,582 | 1,800 decode tok/s | 4.21 J per output token |
| mixed-load/1.1.0 | 96 | 7,683 | 1,769 decode tok/s | 4.34 J per output token |

| Run | Mean GPU power, 8 GPUs | Highest 10 s point | Points |
|---|---|---|---|
| 3 draft tokens, 06:51:52 to 07:34:16 UTC | 6,928 W | 8,477 W | 255 |

The second table is the mean over the run from the control plane's metrics store
(`onprem_ai_gpu_power_usage_watts`, summed over the eight GPUs, a point every 10 s).

Against `kimi-k3-1-pro-mxfp4-8x-nim` (same weights and GPUs, no drafter): 20 against 40 J for each
output token for one request in `max-decode`, 2.0 against 2.3 J at 96, 4.2 J at the best level of
`mixed-load` against 5.4 J.

## Next

- The Python files of the weights (`model.weights-executable-files`): find the ones the engine needs,
  put them in the image, and leave them out of the download.
- 2 draft tokens, and vLLM's draft schedule by load (`num_speculative_tokens_per_batch_size`, with
  `VLLM_USE_V2_MODEL_RUNNER=1`).
- A larger engine booking: the peak leaves 6.9 GiB below the hardware booking.
- CPU limit and host memory limit nearer the measured use (9.4 CPUs, 73 GiB).
