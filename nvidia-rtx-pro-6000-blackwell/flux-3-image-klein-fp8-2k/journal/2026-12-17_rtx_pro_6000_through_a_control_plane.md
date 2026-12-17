# 2026-12-17 - RTX PRO 6000 Through a Control Plane

**Goal:** Run FLUX 3 Image Klein on one RTX PRO 6000 Blackwell with the smallest GPU, CPU and
host memory bookings for images up to 2048x2048 at full speed, find out whether 4096x4096 fits on
one such GPU, and find the cause of a 4096x4096 request that failed on an earlier test.

## Setup

An inference node with two RTX PRO 6000 Blackwell Server Edition GPUs (95.6 GiB each), 24 CPUs and
62 GiB of RAM, joined to a control plane of release 5.10.5. The other GPU served another model the
whole time. Every step went through the control plane's MCP endpoint: the deploys, the replica's
phases, the GPU memory per container (`inference_nodes_compute_devices_read`, `inspect_processes`,
every few seconds), the CPU and host memory (`time_series_read`). Requests went through the API
gateway with an API gateway key, one at a time; the times include the JPEG answer.

The test service used the routing name `flux-3-image-klein-tuning` and the H200 profiles' files,
with `hardware.gpu.product` and the booking replaced at deploy time. Writing the profile into a
catalog on the control plane failed (git exit status -6, platform issue
https://github.com/onprem-ai/platform/issues/86), so the files came in as deploy-time
replacements.

## Round 1: the 2048x2048 profile as it is (limit 44 GiB, booking 70 GiB)

Ready about 2 minutes after the deploy.

| Request | HTTP | Time |
|---|---|---|
| 1024x1024 | 200 | 1.8 s |
| 1024x1024, with the upsampler | 200 | 6.0 s |
| 2048x2048 | 200 | 10.6 s |
| 2048x2048, with the upsampler | 200 | 14.5 s |
| 2048x1024, with the upsampler | 200 | 7.7 s |
| Edit of two references to 2048x2048 | 200 | 19.0 s |
| Edit of one reference to 2048x2048, with the upsampler | 200 | 33.5 s |
| 4096x4096 | 500 | 119.5 s |
| 2048x2048, with the upsampler, right after | 200 | 14.4 s |

GPU memory peak up to 2048x2048: 66.5 GiB (image model 43.0 GiB, upsampler 23.6 GiB). At the
4096x4096 request: 68.5 GiB (image model 44.8 GiB, at its limit of 44 GiB plus the CUDA context).
The answer was a plain "Internal Server Error".

The cause of the 500 is the image model's memory limit, as the compose file says: the request
needs more than 44 GiB and the allocator refuses it. It is no timeout: neither the API gateway
(600 s for a request that is not streamed), the inference node nor SGLang Diffusion (no deadline by
default) has a limit near 120 s, and the GPU memory reached the limit at the moment of the answer.
The server kept serving. The engine's own error line could not be read: the control plane keeps a
replica's output only until the replica is ready, and a running replica's output reaches only the
browser.

An earlier test on 2026-12-16 saw a 4096x4096 request with no answer for 16 minutes and a 2048x2048
request after it with no answer for 10 minutes. It did not come back on a fresh service; that
service was undeployed by another person during the requests.

## Round 2: limit 66 GiB, booking 92 GiB

66 GiB is what the GPU leaves beside the upsampler (23.6 GiB) and the CUDA contexts, below the
95.6 GiB of the GPU. Ready about 2 minutes after the deploy.

| Request | HTTP | Time | GPU memory, replica | Image model |
|---|---|---|---|---|
| 1024x1024 | 200 | 1.8 s | | |
| 4096x4096 | 200 | 135.4 s | 77.9 GiB | 54.4 GiB |
| 2048x2048, with the upsampler | 200 | 14.9 s | | |
| Edit of a 4096x4096 reference to 4096x4096 | 200 | 180.0 s | 89.1 GiB | 65.5 GiB |
| 4096x4096, a second one | 200 | 134.8 s | | |
| 2048x2048 | 200 | 10.6 s | | |

The pictures were looked at: a lighthouse at sunset, the same lighthouse turned into a snowy
winter night with a full moon, and a night market in the rain. The edit reached the limit and
answered correctly. Images up to 2048x2048 take the same time as in round 1.

## CPU and host memory

Measured from the metrics store, replica of round 2, start-up 03:29:50 to 03:31:31 UTC, the
requests of round 2 03:31:40 to 03:40:10 UTC.

| Container | Window | Cores, median | Cores, highest | Throttled | Host memory, peak |
|---|---|---|---|---|---|
| inference | start-up | 1.04 | 1.15 | 13 % | 2.2 GiB |
| upsampler | start-up | 1.00 | 1.28 | 23 % | 3.3 GiB |
| inference | requests | 1.04 | 1.06 | 0 % | 2.1 GiB |
| upsampler | requests | 1.06 | 1.10 | 0 % | 4.0 GiB |

No out-of-memory kills in either window. The memory limit counters rose during the start-up (2055
and 5910) and 9 times for `inference` under load, while the memory the containers needed stayed at
a third to a half of their limits: the counter also counts the kernel reclaiming the page cache
that reading the weight files fills. The throttling at the start-up comes from short bursts above
the limit; the start took the same 2 minutes as on the H200.

Kept: the H200 profiles' limits, 6 cores and 6 GiB (`inference`), 2 cores and 8 GiB (`upsampler`),
`host_bytes` 14 GiB. They were measured on the H200 with edits of 10 references, which this session
did not repeat, and they fit this node's 24 CPUs.

## Result

- `flux-3-image-klein-fp8-2k`: unchanged from the H200 profile except the GPU product. 70 GiB
  booked, 66.5 GiB at the peak up to 2048x2048; 26 GiB of the GPU stay free.
- `flux-3-image-klein-fp8`: limit 66 GiB in place of 88 GiB, 92 GiB booked, 89.1 GiB at the peak.

## Open

- The control plane does not run this profile's smoke test: it runs a passthrough API's smoke test
  only when the API declares one endpoint, and this one declares two.
- Not measured on this GPU: edits of 10 references, several 4096x4096 references in one edit, and
  4096x4096 without a memory limit.
