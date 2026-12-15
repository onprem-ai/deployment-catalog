# 2026-12-15 - Memory Limits, a Shared GPU, and a Second Profile for 2048x2048

**Goal:** Make the profile start and stay inside its booking on a GPU that other replicas use,
book only what it needs in GPU memory, CPU and host memory, and split off a profile for images up
to 2048x2048.

## Why

The first deployment through a control plane, on one H200 that already ran another model, did not
start: `RuntimeError: Not enough GPU memory for hybrid (mamba/linear-attention) state cache` in the
`upsampler` container. The profile booked 120 GiB of the H200's 140.4 GiB, so by the bookings both
replicas fit.

## Setup

- One rented H200 (143,771 MiB by `nvidia-smi`, driver 580.196.07, 16 vCPU, 200 GiB host memory),
  Docker 29.10 with Compose 5.8, plain Docker Compose with a second file that only bound the two
  weight directories and published the ports. No control plane.
- Another replica on the GPU was stood in for by a process that holds a fixed amount of GPU
  memory.
- GPU memory per process from `nvidia-smi` every 2 seconds. CPU and host memory from each
  container's kernel counters (cgroup v2: `cpu.stat`, `memory.current` less the file cache,
  `memory.events`) every 2 seconds, because no metrics store ran. Start-up and load were read
  separately.
- The request set of every measured run: 1024x1024 with and without the upsampler, edits with 1, 2
  and 10 references, 2048x2048 images and edits, 16 to 32 requests at 1, 4 and 8 at once, then
  the large sizes. Every answer was checked for its HTTP status, and pictures of each kind were
  looked at.

## The cause

SGLang 1.0.0 sizes the upsampler's caches from
`free memory after the weights are loaded - (free memory before the load) * (1 - mem_fraction_static)`
(`kv_cache_configurator.py`). `--mem-fraction-static 0.18` is therefore 0.18 of the memory that is
free at the start, not of the GPU.

| GPU memory taken at the start | Result with the profile as it was |
|---|---|
| 0 | starts; the upsampler takes 27,122 MiB, 105,484 tokens, 11 requests at once |
| 20 GiB | starts; the upsampler takes 23,302 MiB and shrinks to 4 requests at once, without a message |
| 40 GiB | does not start: `total_rest_memory=-1.21 GB`, with 80.9 GB of the GPU free |

## The upsampler: fixed cache sizes

Its 27,122 MiB on an empty GPU were 17.62 GB of weights, 7.74 GB of CUDA graphs, 3.22 GB of KV
cache and 2.88 GB of state cache.

| Round | Result |
|---|---|
| `--mem-fraction-static 0.9 --max-total-tokens 65536 --max-mamba-cache-size 40 --max-running-requests 8` | starts with 40 GiB and with 60 GiB taken; 24,926 MiB; 0.60 images per second at 8 requests at once |
| `--max-total-tokens 32768 --max-mamba-cache-size 20 --max-running-requests 4` | kept: 22,914 MiB, 0.59 images per second; the image model sent the upsampler at most 3 requests at once |

0.9 does not size anything now: it only keeps the engine's start check positive. The largest
prompt of the session, an edit with 10 references, was 3,183 tokens.

## The image model: a memory limit

The server has no option to refuse a large image. Without a limit it took 88,460 MiB after the
first 4096x4096 image and 114,180 MiB after four more large requests; the whole GPU stood at
137,950 MiB, above the booking of 120 GiB. `SGLANG_DIFFUSION_TEST_CAP_DEVICE_MEMORY_GIB` sets
PyTorch's memory limit for the server's process (the engine's hook for its own tests).

| Limit | 4096x4096 first / next | Edit of a 4096x4096 reference | Image model at the peak |
|---|---|---|---|
| none | 58.5 s / 78.1 s | 100.7 s | 114,180 MiB |
| 100 GiB | 58.5 s / 78.1 s | 100.8 s | 96,640 MiB |
| 88 GiB | 58.6 s / 94.9 s | 113.4 s | 90,198 MiB |
| 76 GiB | 95.6 s / 113.1 s | 137.4 s | 73,814 MiB |
| 44 GiB | HTTP 500 after 89 s; the server stays healthy and serves the next request | | 45,990 MiB |

Up to 2048x2048 the times at 44 GiB are the times without a limit. 88 GiB is kept for this profile:
the first 4096x4096 image costs nothing, the following ones 12 to 20%, and the booking leaves room
for a replica of up to 27 GiB. 44 GiB is the profile `flux-3-image-klein-fp8-2k`.

## Final measurement

A clean start of the committed `compose.yaml` next to a process that held 27,238 MiB of the GPU.
The measured file (SHA-256 `cc229484...d8fb9c56`) and the committed one (`942016c5...7bdf97be`)
differ in the wording of one comment line.

- Healthy after 112 s.
- GPU memory of this replica: idle 44,619 MiB (image model 21,062 MiB, upsampler 22,941 + 616
  MiB). Peak up to 2048x2048: 65,741 MiB. Peak with 4096x4096 images and edits: 113,537 MiB
  (image model 89,592 MiB, upsampler 23,182 + 732 MiB). The whole GPU stood at 140,775 of 143,771
  MiB, and no request failed. The upsampler's own peak was 24,106 + 616 MiB while it started.
- Times, median of 3 where repeated: 0.90 s (1024x1024, full caption), 2.42 s (short prompt with
  the upsampler), 2.02 s and 3.40 s (edit of one reference without and with the upsampler), 4.88 s
  (two references), 7.3 s (2048x2048), 16.7 s and 11.4 s (edit of one and of two 2048x2048
  references), 28.0 s (10 references), 16.8 s (2048x4096), 58.2 s and 93.8 s (4096x4096, first and
  next), 112.6 s (edit of a 4096x4096 reference), 100.4 s (edit of a 4096x4096 and a 2048x2048
  reference).
- Images per second at 1 / 4 / 8 requests at once: 1.09 / 1.10 / 1.10 from full captions, 0.41 /
  0.53 / 0.54 with the upsampler.

## CPU and host memory

Measured on the machine from the containers' kernel counters; the earlier limits (8 cores each,
24 and 16 GiB) were not measured.

| Container | Window | Cores, median | Cores, highest | Throttled | Host memory, peak |
|---|---|---|---|---|---|
| inference | start-up | 1.03 | 1.43 | 14.2 % | 3.29 GiB |
| inference | load | 1.04 | 1.25 | 0.57 % | 3.61 GiB |
| upsampler | start-up | 1.12 | 1.38 | 16.8 % | 5.33 GiB |
| upsampler | load | 1.01 | 1.03 | 0.10 % | 5.04 GiB |

No memory limit hits and no out-of-memory kills in either window.

Set: `inference` reservations 2 CPUs and 4G, limits 6 CPUs and 6G; `upsampler` reservations 2 CPUs
and 6G, limits 2 CPUs and 8G; `host_bytes` 14 GiB. The memory values and the upsampler's CPUs follow
the guide's rules. The image model's CPU limit is above the rule's 2 cores, because its use comes
in bursts of many threads: with a limit of 2 cores it was throttled for 12.8 to 17.9% of its CPU
time under load and made 1.05 images per second in place of 1.09; with 4 cores 1.3%; with 6 cores
0.6 to 0.8%; with 8 cores 0.3 to 0.5%. The start is throttled at every limit and takes 112 s with
these limits, 125 s with the earlier ones.

## Decisions

- Hardware booking 113 GiB: the peak of 110.9 GiB and a margin of 2.1 GiB.
- `experimental` stays: the profile has not served through a control plane.

## Findings for later

- A request above the image model's limit answers `Internal Server Error` after about 90 seconds,
  with `CUDA out of memory` in the log only. An engine option that refuses a size at once, with a
  message, would be the clean way.
- The image server still writes every output and upload into its container.

## Next

- Deploy both profiles through a control plane next to another replica; run the smoke test
  through the API gateway.
