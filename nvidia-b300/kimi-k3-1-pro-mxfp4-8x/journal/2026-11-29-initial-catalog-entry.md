# 2026-11-29 Initial catalog entry (nothing run yet)

**Hardware:** none used yet. The profile targets eight NVIDIA B300 (275,040 MiB each, as the
driver reports one; driver 580.196.07).

## Sources

- vLLM's recipe, `recipes.vllm.ai/moonshotai/Kimi-K3.1-Pro` with hardware `b300`: B300 is in
  its supported hardware and has no verified entry; its baseline is marked "Throughput was
  not tuned"; its B300 presets (`b300_agentx`, `b300_agentx_mixed_graphs`, `b300_agentx_ep`)
  come from InferenceX pull request 4871.
- Moonshot's model card and `config.json`, `moonshotai/Kimi-K3.1-Pro` at revision `80aff651`.
- The drafter's card, `Inferact/Kimi-K3.1-Pro-DSpark` at revision `50f5a10c`.
- NVIDIA's NIM documentation ("Model-Specific Deployment Considerations", Kimi K3.1 Pro): an
  experimental model-free NIM serves this checkpoint on eight B300 with the recipe
  `kimi-k3.1-pro-mxfp4-b300-8gpu-nn1-tp8-pp1.yaml`. It pins the checkpoint's first commit,
  `6d0a0202`; the two later commits change only `encoding_k3.py`.

## Decisions

- **Checkpoint: Moonshot's own,** the one vLLM's recipe, SGLang's cookbook and NVIDIA's NIM
  recipe for B300 all use. Routed experts MXFP4 with MXFP8 activations; the rest 16-bit.
- **Precision:** weights as above; KV cache FP8 (`--kv-cache-dtype fp8`); drafter 16-bit as
  published, not quantized (vLLM's `draft_lm_head_quantization` is written for a drafter's
  copy of the head; not tried).
- **Speculative decoding on from the first start,** the recipe's DSpark drafter with its 5
  draft tokens.
- **`--max-num-seqs 128` and `--no-enable-flashinfer-autotune`,** the recipe's B300 values:
  it says the engine's default number of sequences does not fit the KV cache on B300, and
  that the autotune adds about two hours to the start.
- **Bookings:** 264 GiB hardware and 254 GiB engine on each GPU, estimates: 1,454 GiB of
  weights is about 182 GiB on each GPU.
- **CPU limit 96 and host memory limit 512G,** not measured: wide on purpose, to be measured
  and narrowed.
- **The model name is the published one, `kimi-k3.1-pro`,** also while it is tuned: no other
  service of this name runs on the control plane it is tuned on, and the benchmark file's
  compose hash then matches the profile.
- **`hardware.gpu.product: nvidia-b300`:** the control plane's hardware catalog has no B300
  entry yet, so the profile check reports the product as unknown.
- **No logo:** the checkpoint's logo is a PNG, which the catalog's text commit route does not
  take.

## Not known

- The loading time (the recipe sets a one-hour limit for it), the KV cache size, the speed.
- The host memory and CPU the engine needs.

## Not done

No start, no answer checks, no benchmark, no measured GPU memory.
