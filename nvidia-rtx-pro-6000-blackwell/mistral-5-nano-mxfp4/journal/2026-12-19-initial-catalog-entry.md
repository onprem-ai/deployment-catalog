# 2026-12-19 Initial catalog entry (nothing run yet)

**Hardware:** none used yet. The profile targets one NVIDIA RTX PRO 6000 Blackwell Server
Edition (SM120, 102,641,958,912 bytes as the driver reports one).

## Sources

- Model card at revision `8b1fcd46` (mistralai/NemoChonk-Nano-95B-A7B-Preview): 95.2B total,
  6.7B active, 1M context, MXFP4, "1x H100 or 1x H200", text and image in; serve command
  with `--tokenizer-mode/--config-format/--load-format mistral`, MTP with 3 speculative
  tokens, the mistral reasoning and tool-call parsers, `--max-model-len 1048576`; sampling
  temperature 1.0, top_p 1.0, min_p 0.005.
- `params.json`: 72 layers, hybrid of Gated DeltaProduct and sparse MQA (DSA top-k 2048)
  layers, 1 KV head of 256, 512 experts with 10 active and 1 shared, MXFP4 routed experts,
  FP8 (e4m3, block 32) linear layers, `fp8_kv_cache: true`, one MTP layer of depth 3, a
  vision encoder of 30 layers.
- Mistral's vLLM fork, github.com/mistral/Mistral5-NemoChonk-Preview at `16916ca`: supports
  SM90 and SM100/SM103 only; precompiled install path against upstream vLLM `5443de9e`.
- Fork issue #14: on RTX PRO 6000 Blackwell Server Edition the start stops with
  `NotImplementedError: ML5 MXFP4 CuTe experts: kernel does not support current device`.
- Fork pull request #7 (head `961a335`, open): routes SM12x to the Hopper paths. Reports on
  RTX PRO 6000 Server Edition, Workstation and Max-Q in #7 and #14: starts with
  `HummingIndexedExperts` and `MISTRAL_SPARSE_MQA [kv_cache=fp8_ds_mla]`, 58.2 to 59.1 GiB
  of weights, answer checks pass; one report on a Server Edition serves 1,048,576 tokens at
  `--gpu-memory-utilization 0.95` with MTP 1 (its own image, not #7's head).
- Fork issue #17: `runai_model_streamer` is imported at start even with
  `--load-format mistral`, so the image installs the `[runai]` extra.

## Decisions

- **Engine:** Mistral's fork with pull request #7, in an image of our own
  (`runtime/Dockerfile`), source only over the upstream nightly of the fork's base commit.
- **Precision:** weights as shipped (routed experts MXFP4, linear layers FP8); KV cache FP8,
  `--kv-cache-dtype fp8_ds_mla` named outright; the MTP layer is in the checkpoint.
- **Speculative decoding on from the first start:** MTP with 3 draft tokens, the publisher's
  value. One report used 1 and one 4; to be compared in the tuning rounds.
- **Context 1,048,576 tokens,** the checkpoint's native length; reported to fit on this GPU.
- **Bookings:** 92 GiB hardware, 88 GiB engine, estimates.
- **`--max-num-seqs 64`, CPU limit 16 and host memory limit 48G:** guesses, to be measured.
- **Logo:** Mistral AI's, copied from the Mistral Large 4 profile.

## Not known

- Whether the image builds as written, and starts on this GPU and driver (595.112.07,
  CUDA 13.2).
- The KV cache size, the speed, the MTP acceptance, the host memory and CPU.

## Not done

No image build, no start, no answer checks, no benchmark, no measured GPU memory.
