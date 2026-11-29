# 2026-11-29 Initial catalog entry (nothing run yet)

**Hardware:** none used yet. The profile targets eight NVIDIA H200 (143,771 MiB each), one
machine.

## Sources

- vLLM's recipe, `recipes.vllm.ai/thinkingmachines/Inkling-2-Small` with hardware `h200`, and
  its source `recipes/models/thinkingmachines/Inkling-2-Small.yaml` in vLLM `main`: one
  variant (NVFP4), `h200: verified`, tensor parallel 4, `--max-model-len 131072`,
  `--max-num-seqs 256`, 473 GB of GPU memory at least. Its comment: "4x H200: 43.5 GiB KV per
  GPU. 262144 fits (297K-token cache), but a 255K-token request looped in one of two runs, so
  cap at 131072."
- The model card and `config.json`, `hf_quant_config.json`, `chat_template.jinja` of
  `thinkingmachines/Inkling-2-Small` at revision `885d78bf`: "We recommend the NVFP4
  checkpoint for all use-cases"; "at least 500GB of aggregated VRAM … 4x NVIDIA H200 GPUs".
- Inkling 2 Mini on one H200, measured on 2026-11-29 on the same image
  (`nvidia-h200/inkling-2-mini-nvfp4`, journal `2026-11-29-first-start-on-h200.md`).

## Decisions

- **Eight GPUs at tensor parallel 8 and the model's full context,** as asked for this
  profile. The recipe has no command for it: its layout for this checkpoint is four H200 with
  131,072 tokens, measured in the profile `inkling-2-small-nvfp4-4x`.
- **Checkpoint: the main repository,** the NVFP4 one.
- **Precision:** weights as shipped (experts NVFP4 and MXFP8, the rest 16-bit); KV cache
  16-bit, `--kv-cache-dtype bfloat16`, because this image accepts FP8 for Inkling 2 models
  only on GPUs of compute capability 12.x (seen on the Mini: the engine stops at start);
  the DSpark drafter 16-bit, in the checkpoint.
- **Speculative decoding on from the first start,** the recipe's DSpark with 7 draft tokens;
  the engine accepts no other count.
- **`max_cudagraph_capture_size` 2048 from the first start,** carried over from the Mini,
  where the engine's default of 512 tokens lost a third of the throughput above 64 requests
  in flight. Not measured on this model: a probe at 64, 80 and 96 requests checks it.
- **Bookings:** 139 GiB hardware and 134 GiB engine on each GPU, the values the four-GPU
  profile runs with.
- **CPU limit 32 and host memory limit 96G,** not measured: wide on purpose, to be measured
  and narrowed.
- **The model name is the published one, `inkling-2-small`,** also while it is tuned: no other
  service of this name runs on the control plane it is tuned on, and the benchmark file's
  compose hash then matches the profile.

## Not known

- The loading time, the KV cache size, the speed, the GPU memory at the peak.
- The host memory and CPU the engine needs.

## Not done

No start, no answer checks, no benchmark, no measured GPU memory.
