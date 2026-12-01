# 2026-12-01 Context length: why 262,144 and not 1M with YaRN (sources read, nothing run)

**Hardware:** none used. The question: the KV cache holds 1,759,036 tokens, the base model is
advertised as "extensible up to 1,000,000 tokens", so why does the profile serve 262,144?

## What the profile serves today

- **Context per request: 262,144 tokens.** `model.capabilities.max_context_length: 262144`.
  The engine command sets no `--max-model-len`, so vLLM takes the base model's
  `text_config.max_position_embeddings: 262144` (`unsloth/Qwen3.8-27B-NVFP4` `config.json` at
  `16b6615a`; `rope_type: default`, no YaRN).
- **KV cache: 1,759,036 tokens** (journal 2026-11-27, `GPU KV cache size`). This is the pool
  that all requests in flight share, not one request's limit: 6.7 requests of 262,144 tokens.
  It is this large because only some of the model's layers keep a KV cache (the others keep a
  fixed-size state) and the cache is FP8.

## What 1M would take

The model card of `Qwen/Qwen3.8-27B`: "262,144 natively and extensible up to 1,000,000 tokens"
with YaRN, `factor: 4.0`, `original_max_position_embeddings: 262144`. For vLLM:
`VLLM_ALLOW_LONG_MAX_MODEL_LEN=1`, `--hf-overrides` with the YaRN `rope_parameters` under
`text_config`, `--max-model-len 1000000`. Qwen's hosted service uses 1M by default.

## Reasons found not to serve 1M with this profile

1. **MTP loses the YaRN settings.** vLLM issue
   [#37435](https://github.com/vllm-project/vllm/issues/37435), open when read: the MTP draft
   model's configuration does not inherit `--hf-overrides`, so a YaRN extension applied at
   runtime reaches the target model but not the drafter. The reporter (Qwen3.5-397B, NVFP4, MTP
   with 2 tokens, 524,288 context) saw draft acceptance fall to about 0% on prompts well past the
   native length. This profile runs MTP with 4 draft tokens, and YaRN can only reach it through
   `--hf-overrides`.
2. **YaRN costs retrieval quality with a BF16 KV cache; with FP8 no loss was measured.**
   [Hugging Face discussion #182](https://huggingface.co/Qwen/Qwen3.8-27B/discussions/182) on
   `Qwen/Qwen3.8-27B`: OpenAI MRCR v2 (2, 4 and 8 needles), samples of about 212k to 227k
   tokens, vLLM nightly, one DGX Spark, 15 samples per configuration:

   | KV cache | 262,144, no YaRN | 512k, YaRN factor 2 | 1M, YaRN factor 4 |
   |---|---|---|---|
   | BF16 | 0.833 | 0.741 | 0.742 |
   | FP8 | 0.717 | 0.737 | 0.742 |

   This profile's cache is FP8. With 15 samples, differences of this size are within the noise.
3. **Retrieval past the native length is weak** (reported, not read at the source): the model
   card of `Mia-AiLab/Qwen3.8-27B-EXL3-3.5bpw`, as a search summarized it, says needles in the
   last ~30k tokens of a 300k-token prompt were not found, and treats 262k as the reliable
   limit and 1M as best effort.
4. **No published long-context results at 1M.** No RULER or other long-context score for
   Qwen3.8-27B at 1M was found, from Qwen or anyone else. Secondary write-ups say Qwen warns that
   static YaRN can lower quality on short prompts; Qwen's own card was not found to say so.
5. **The adapter was evaluated at 131,072 tokens** (journal 2026-11-26). Its quality beyond
   that is unknown, with or without YaRN.
6. **Fewer full-length requests at once:** 1,759,036 cached tokens hold 1.76 requests of
   1,000,000 tokens, against 6.7 of 262,144.

## Decision

The context stays at the native 262,144.

## Next, if 1M is wanted

A profile of its own (as `qwen38-flash-next-nvidia-fp4-1m` for Qwen3.8 Flash Next), most
likely on the `qwen38-27b-nvfp4` base profile rather than this one, because the adapter was
not evaluated past 131,072:

- MTP off, or MTP kept and its acceptance measured on prompts past 262,144 tokens (#37435);
- a long-context retrieval check (MRCR or needles at several depths, past 262,144 included)
  and a short-prompt check against this profile, to see whether static YaRN costs quality;
- a full benchmark on that compose file.

## Sources

- [Qwen/Qwen3.8-27B model card](https://huggingface.co/Qwen/Qwen3.8-27B)
- `unsloth/Qwen3.8-27B-NVFP4` `config.json` at `16b6615af3548b88e2d8e382457bc705b00479cf`
- [vLLM issue #37435](https://github.com/vllm-project/vllm/issues/37435)
- [Qwen/Qwen3.8-27B discussion #182, KV Cache Precision Benchmarks](https://huggingface.co/Qwen/Qwen3.8-27B/discussions/182)
- [Mia-AiLab/Qwen3.8-27B-EXL3-3.5bpw](https://huggingface.co/Mia-AiLab/Qwen3.8-27B-EXL3-3.5bpw)
- [vLLM docs: context extension](https://docs.vllm.ai/en/latest/features/context_extension/)
- [vLLM recipe: Qwen3.8 27B](https://recipes.vllm.ai/Qwen/Qwen3.8-27B)
