# 2026-11-29 Initial catalog entry (nothing run yet)

**Hardware:** none used yet. The profile targets four NVIDIA B300 (275,040 MiB each, as the
driver reports one; driver 580.196.07) of an eight-GPU machine.

## Sources

- vLLM's recipe, `recipes.vllm.ai/mistralai/Mistral-Large-4-1T-A52B-NVFP4` with hardware
  `b300` and strategy `single_node_tp`: variant NVFP4, at least 733 GB of GPU memory,
  supported on GB300, B300 and B200, "validated on NVIDIA GB300 (one 4-GPU tray with NVFP4,
  or 8 GPUs as two trays with NVFP4 and FP8), 8x B300 (NVFP4 and FP8)". Its B300 command is
  tensor parallel 8; its GB300 command is tensor parallel 4. "The speculative depth is fixed
  at 3 by the checkpoint." "FlashMLA sparse attention and an FP8 latent KV cache
  (`fp8_ds_mla`) by default". "The checkpoint advertises 1,048,576 positions; we validated up
  to 256k."
- Mistral's model card for the NVFP4 checkpoint at revision `b8897f6f`: `--kv-cache-dtype
  fp8_ds_mla` "needed for this checkpoint"; "NVFP4 MoE experts with FP8 linears".

## Decisions

- **Four GPUs at tensor parallel 4,** as asked for this profile, although the recipe's B300
  layout is eight GPUs: the weights are about 142 GiB on each of four B300, and the recipe
  runs the same checkpoint on four GB300 of 288 GB.
- **Precision:** weights as shipped (experts NVFP4, attention and shared experts FP8); KV
  cache FP8, `--kv-cache-dtype fp8_ds_mla`; the DSpark drafter is in the checkpoint.
- **Speculative decoding on from the first start,** DSpark with 3 draft tokens, greedy
  drafting (the recipe's default; it reports the same acceptance as probabilistic drafting at
  temperature 1.0 with top_p 0.95).
- **Sampling** is the checkpoint's `generation_config.json` (temperature 1.0, top_p 0.95).
- **Bookings:** 264 GiB hardware and 254 GiB engine on each GPU, estimates.
- **CPU limit 64 and host memory limit 256G,** not measured: wide on purpose, to be measured
  and narrowed.
- **`hardware.gpu.product: nvidia-b300`:** the control plane's hardware catalog has no B300
  entry yet, so the profile check reports the product as unknown.
- **No logo yet.**

## Not known

- Whether tensor parallel 4 on four B300 starts and serves 262,144 tokens.
- The loading time (the recipe sets a 6000 s limit), the KV cache size, the speed, the host
  memory and CPU.

## Not done

No start, no answer checks, no benchmark, no measured GPU memory.
