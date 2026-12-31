# 2026-12-21 Initial catalog entry: research and draft

Mistral 5 Flash Preview on four H200, written from the Mistral 5 Nano profile on one H200
(`nvidia-h200/mistral-5-nano-mxfp4`): the same publisher, engine fork and GPU product.
Nothing is started or measured in this entry.

## The checkpoint

- `mistralai/NemoChonk-Flash-422B-A24B-Preview` at revision `5941d16`, Mistral's own
  checkpoint, public, not gated: 13 safetensors files, 240.6 GiB with its index, `params.json`
  and `tekken.json`.
- 422.1B parameters in total, 24.1B active for each token (model card). 92 sublayers, 512
  routed experts with 10 active plus 1 shared, a vision encoder of 30 layers for images up to
  1540 px (`params.json`).
- The same hybrid as Nano: Gated DeltaProduct linear attention layers and sparse MQA
  attention layers (`hybrid_layer_pattern`), one KV head, native context 1,048,576 tokens.
- Precision: routed experts in MXFP4, the trunk in BF16 (the fork README names the scheme
  `mistral_bf16_mxfp4_mxfp8_routed_experts`; Nano's trunk is MXFP8). The publisher offers no
  other precision, and MXFP4 is its recommendation for every GPU it names.
- KV cache: FP8 (`params.json` sets `fp8_kv_cache` and `fp8_indexer`; the fork's default is
  `fp8_ds_mla`). The profile names it outright.
- Speculative decoding: the checkpoint's own MTP layer (`mtp` in `params.json`, depth 3), in
  the main weight files. The model card serves it with 3 draft tokens.

## The GPUs

The model card's required hardware: 8× H100, 4× H200, 2× B200 or 2× B300. Four H200 with
tensor parallel 4 is the publisher's own Hopper setting. The 240.6 GiB checkpoint is about
60 GiB for each of the four GPUs, of the 140.4 GiB an H200 reports.

## The engine

Mistral's vLLM fork (`github.com/mistral/Mistral5-NemoChonk-Preview`) at `16916ca`, still
its only commit, installed by its precompiled path over the vLLM nightly of `5443de9e`, as on
the Nano profile on one H200. On Hopper it runs the MXFP4 experts on the Humming kernels and
the sparse MQA attention on Triton kernels. The fork's README: tensor parallel only; data,
expert and decode-context parallel are not validated.

## The first settings

The model card's serve command for four H200: `--tensor-parallel-size 4`, `--load-format
runai_streamer` with distributed loading, MTP with 3 draft tokens, the mistral reasoning and
tool-call parsers, `--max-model-len 1048576`. Added, as on the Nano profiles: the FP8 KV
cache named, prefix caching written out, at most 128 requests at once, four API servers.

Bookings until measured: Nano's on one H200, 136 GiB for each GPU, 120 GiB of it for the
engine. CPU and host memory limits are generous first values (32 CPUs, 64G), to be set from
the measurement.

## Next

First start on four H200, the answer checks, the full benchmark with `coding-greedy` as a
second run, GPU memory, CPU and host memory.
