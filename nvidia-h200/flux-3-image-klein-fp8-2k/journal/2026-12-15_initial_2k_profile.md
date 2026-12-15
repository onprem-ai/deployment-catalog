# 2026-12-15 - Initial Profile for Images up to 2048x2048 on One H200

**Goal:** A profile of FLUX 3 Image Klein that books only what images up to 2048x2048 need, so
that half of an H200 stays free for other replicas.

## Where it comes from

The profile is `flux-3-image-klein-fp8` with one changed value: the image model's memory limit,
44 GiB in place of 88 GiB. The research, the first deployment and the tuning are in that profile's
journal (`../flux-3-image-klein-fp8/journal/`, entries of 2026-12-13, 2026-12-14 and 2026-12-15).
The entry of 2026-12-15 holds the method of this session, the rounds for the upsampler's fixed
cache sizes and the runs at other memory limits.

## Setup

One rented H200 (143,771 MiB by `nvidia-smi`, driver 580.196.07, 16 vCPU, 200 GiB host memory),
plain Docker Compose with a second file that only bound the two weight directories and published
the ports. No control plane. GPU memory per process from `nvidia-smi` and CPU and host memory from
each container's kernel counters (cgroup v2), both every 2 seconds.

## The limit

`SGLANG_DIFFUSION_TEST_CAP_DEVICE_MEMORY_GIB: "44"` sets PyTorch's memory limit for the image
server's process. Without a limit the image model peaked at 41,986 MiB for requests up to
2048x2048, so 44 GiB leaves these requests untouched: 7.3 s for a 2048x2048 image and 16.7 s for
an edit of a 2048x2048 reference, with and without the limit.

Requests above the limit:

| Request | Result |
|---|---|
| 4096x4096 | HTTP 500 after 89 s (`CUDA out of memory` in the log); the server stays healthy and the next request takes its usual 0.90 s |
| 3072x3072 | made in 42.1 s |
| 2048x4096 | made in 32.1 s, against 16.8 s with the limit at 88 GiB |

## Final measurement

A clean start of the committed `compose.yaml` (SHA-256 `c415fca6...ee4b4de5`) next to a process that
held 71,270 MiB of the GPU.

- Healthy after 112 s.
- GPU memory of this replica: idle 44,621 MiB (image model 21,062 MiB, upsampler 22,943 + 616
  MiB). Peak up to 2048x2048: 65,743 MiB. Peak of the whole run, with the requests above the
  limit: 69,935 MiB (image model 45,990 MiB, upsampler 23,182 + 732 MiB). The whole GPU stood at
  141,205 of 143,771 MiB, and no request up to 2048x2048 failed.
- Times, median of 3 where repeated: 0.90 s (1024x1024, full caption), 2.42 s (short prompt with
  the upsampler), 2.02 s and 3.40 s (edit of one reference without and with the upsampler), 4.88 s
  (two references), 7.3 s (2048x2048), 16.7 s and 11.5 s (edit of one and of two 2048x2048
  references), 28.0 s (10 references).
- Images per second at 1 / 4 / 8 requests at once: 1.09 / 1.10 / 1.10 from full captions, 0.41 /
  0.54 / 0.55 with the upsampler.
- Pictures of each kind were looked at.

## CPU and host memory

Measured on the machine from the containers' kernel counters.

| Container | Window | Cores, median | Cores, highest | Throttled | Host memory, peak |
|---|---|---|---|---|---|
| inference | start-up | 1.03 | 1.42 | 15.0 % | 3.29 GiB |
| inference | load | 1.11 | 1.25 | 0.84 % | 3.46 GiB |
| upsampler | start-up | 1.12 | 1.38 | 16.3 % | 5.29 GiB |
| upsampler | load | 1.01 | 1.03 | 0.08 % | 5.06 GiB |

No memory limit hits and no out-of-memory kills in either window.

Set: `inference` reservations 2 CPUs and 4G, limits 6 CPUs and 6G; `upsampler` reservations 2 CPUs
and 6G, limits 2 CPUs and 8G; `host_bytes` 14 GiB. The values are the same as in
`flux-3-image-klein-fp8`, whose 4096x4096 requests set the higher memory peak of the image model
(3.61 GiB). The image model's CPU limit is above the guide's rule because its use comes in bursts:
with 2 cores it was throttled for 17.9% of its CPU time under load, with 4 cores 1.3%.

## Decisions

- Hardware booking 70 GiB: the peak of 68.3 GiB and a margin of 1.7 GiB.
- The same `routing_model_id` as the profile for 4096x4096: one model, two sizes of replica.
- `experimental`: the profile has not served through a control plane.

## Next

- Deploy through a control plane next to another replica; run the smoke test through the API
  gateway.
