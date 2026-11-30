# 2026-11-29 GPU memory: the engine booking leaves room for the overshoot

The replica held more GPU memory than its hardware booking (`hardware.gpu.memory_bytes_per_device`,
96,256 MiB per GPU, the 94 GiB target of the RTX PRO 6000 Blackwell Server Edition): the control
plane's `ModelVramAboveAllocated` alert fired, and the 3-day peak was 97,086 MiB per GPU.

Why: the deploy writes SGLang's `--mem-fraction-static` from the engine booking
(`runtime.engine_memory_booking_bytes_per_device`). That share covers the weights and the KV
pool; the CUDA context, NCCL, the CUDA graphs and the prefill working buffers (the sparse-attention
indexer's included) come on top and grow under load, and SGLang keeps what it grew to. Measured
overshoot over the engine booking under agentic load: 4,485 MiB per GPU. The earlier
`measured_gpu_memory_bytes_per_device` was read at start, before the overshoot built up, so the
checker's `runtime.measured-gpu-memory-sum` rule could not see it.

Fix: the hardware booking stays at 94 GiB (an idle GPU shows at most about 94.97 GiB free, so it
cannot grow), and the engine booking moves down so that the measured overshoot plus a 512 MiB
margin fits: `--mem-fraction-static 0.946` -> `0.932` (the first estimate; the measurement below took it to `0.928`), engine booking
95,662,305,706 bytes. Expected peak about 95,716 MiB per GPU.
Cost: the KV pool, 2,082,304 -> about 1.35M tokens. The context (200k) is unchanged.

## Measured after the fix (2026-11-29 21:20 UTC)

Engine booking `--mem-fraction-static 0.928` (95,251,737,870 bytes), prefill chunk 2,048, context
204,800, on two GPUs. Load: one fresh 188,499-token prompt (no prefix-cache hit), then 8 fresh prompts
of 46,191 tokens at once; all answers correct (long prompt 43 s, parallel 55-62 s).

| Engine booking | Peak per GPU | Margin to the 96,256 MiB hardware booking |
|---|---|---|
| 0.946 (before) | 97,086 MiB under agentic load, 97,214 MiB at most | -830 to -958 MiB (over) |
| 0.932 | 95,847 MiB | 409 MiB |
| **0.928** | **95,443 MiB** | **813 MiB** |

Under the agentic polyglot load at 0.932 the peak was 93,314 MiB; the long prompt is what sets the peak.
KV pool at 0.928: 994,560 tokens (2.15 GiB per GPU), about five full 200k requests. The measured
breakdown in ai-deploy.yaml is this run's: weights 84.96 GiB, KV 2.15 GiB, CUDA graphs 0.31 GiB, and the
rest of the peak as runtime overhead (prefill and indexer buffers, CUDA context, NCCL).

## Re-measured with a 10 Hz sampler (2026-11-30 09:15 UTC)

The earlier figures came from `nvidia-smi` read every few seconds, which another card showed to miss
short peaks during a long prefill. Re-measured on the coder card (the cyber card has the same size and
settings) with `nvidia-smi` streaming ten readings per second per GPU on the node, same load (one fresh
188,499-token prompt, then 8 parallel 46,191-token prompts, all answers correct):

| Phase | Peak per GPU | Margin to 96,256 MiB |
|---|---|---|
| After the long prompt | 95,439 MiB | 817 MiB |
| During the 8 parallel prompts | 95,443 MiB | 813 MiB |

Unchanged: the long prefill has no short spike on this card. The engine booking stays at 0.928.
