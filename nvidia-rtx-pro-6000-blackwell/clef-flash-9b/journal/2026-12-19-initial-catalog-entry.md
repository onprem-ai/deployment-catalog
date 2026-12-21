# 2026-12-19 - Initial catalog entry

**Goal:** an experimental RTX PRO 6000 Blackwell card for Cloudflare's Clef decision models,
chosen by the operator: Clef 27B as FP8 (Level5Tech/clef-FP8), Clef-Flash 9B as BF16
(Cloudflare/clef-flash).

## Research

- Checkpoints: Cloudflare/clef at `171287b2571042abec9e7b99752aee58216b0ed0` (weights unchanged
  since `1292a46`, 2026-09-30; later commits add eval results and docs), Cloudflare/clef-flash at
  `22b75507981345858dd152fbd9a6f8c0c4068b0a`, Level5Tech/clef-FP8 at
  `3031c4cb113e9d3901d7343dafc0b0a04641e00a`. `Qwen3_5ForConditionalGeneration`, one
  full-attention layer in four (4 KV heads of 256), Gated DeltaNet layers between, 262,144-token
  native context. Clef: 64 layers, hidden 5120; Clef-Flash: 32 layers, hidden 4096. KV cache per
  token at FP8: 32 KiB (Clef), 16 KiB (Clef-Flash).
- Level5Tech/clef-FP8 against the publisher: tokenizer, chat template, processor config and the
  joint head are byte-identical (same blob ids); its `clef_quant_recipe.json` names release
  `0b331204` of Cloudflare/clef and the head's sha256 `a010ac04...`, which is the current one.
  Scheme `FP8_DYNAMIC`, data-free; ignored: `lm_head` (the joint head reads its rows as option
  embeddings), the vision tower, `linear_attn.in_proj_a/b`. The head sits under `clef_head/`.
- Not selected: `joint_schema_model.py` (the reference code; SGLang has its own
  implementation), README, LICENSE/NOTICE (copied into `licenses/`), `.eval_results/`, recipes.
- Engine: SGLang serves Clef natively since 0.5.22 (cookbook
  https://docs.sglang.io/cookbook/autoregressive/Cloudflare/clef, BF16 on H200/B200/B300, TP 1,
  default settings). It detects `joint_head_config.json` at the model root, enables embedding mode
  and disables radix cache, chunked prefill and CUDA graphs. It answers only `/v1/systemone`
  and refuses `/v1/decisions` and chat (`docs/docs/supported-models/decision_models.mdx`,
  `python/sglang/srt/entrypoints/systemone/` at v1.0.0). Pinned: `lmsysorg/sglang:v1.0.0`
  (CUDA 13), digest `sha256:02dea624...`. FP8 compressed-tensors on this model class in SGLang
  is not covered by the cookbook (Level5 served it with vLLM and their own plugin); it loads and
  serves in SGLang v1.0.0 (answer checks below).
- Speculative decoding: none applies; a decision is one prefill, no tokens are generated.
- The platform's decision benchmark and smoke test send `POST /v1/decisions` (OpenAI
  Decisions API). Hence `container-files/decisions_adapter.py` beside the engine: one
  `/v1/systemone` request per decision request, every question of it in the one prefill.

## Decisions

- Precision of the weights: see README. KV cache `fp8_e4m3` (the default rule). No drafter.
- `--context-length 16384`: Clef's own prompt cap (reference `encode_record` max_length), which
  SGLang enforces by truncating the state.
- GPU, host memory and CPU: measured on 2026-12-20 (that day's entry).
- Routing name `clef-flash-9b`; System One passthrough under `/clef-flash-9b`.

## Known platform gap

A profile whose only OpenAI endpoint is `/v1/decisions` gets no smoke test: the decisions check
is skipped when the main API has no chat, embeddings or messages endpoint
(https://github.com/onprem-ai/platform/issues/98).

## Answer checks

On control plane 5.10.6, one RTX PRO 6000, through the API gateway: eight text cases (two
predicates, three choices including a boolean and an arithmetic one, two scores), each three
times; one request with all three question kinds; two images (shape and colour); one
`/v1/systemone` request with all three question kinds; a choice with duplicate options and a
chat request, both answered 400. All 11 checks right, every repeat with the same answer and
probability, 110 to 300 ms per decision.
