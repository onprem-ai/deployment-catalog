# Mistral Large 4 (NVFP4, DSpark, FP8 KV cache, 1M context, 8× B300)

[`mistralai/Mistral-Large-4-1T-A52B-NVFP4`](https://huggingface.co/mistralai/Mistral-Large-4-1T-A52B-NVFP4),
the NVFP4 checkpoint of [Mistral Large 4](https://huggingface.co/mistralai/Mistral-Large-4-1T-A52B),
on eight B300 GPUs with vLLM, tensor parallel 8, following
[vLLM's recipe](https://recipes.vllm.ai/mistralai/Mistral-Large-4-1T-A52B).

## This profile

| | |
|---|---|
| GPUs | 8× NVIDIA B300 (275,040 MiB each), tensor parallel 8 |
| GPU memory booked | 264 GiB on each GPU, 244 GiB of it for the engine |
| GPU memory at the benchmark's peak | 246.83 GiB on a GPU |
| KV cache | 152.13 GiB on each GPU, 3,228,800 tokens, FP8 (`fp8_ds_mla`) |
| Tokens per request | 1,048,576 (3.08 such requests fit the KV cache) |
| Requests at once | at most 128 (`--max-num-seqs`) |
| Speculative decoding | DSpark, the drafter in the checkpoint, 3 draft tokens |
| Time to ready | 16.8 minutes with the weights in the machine's file cache |
| CPU limit | 64 (13.3 used at the benchmark's peak) |
| Host memory limit | 256G (70 GiB used at the benchmark's peak) |

## The model

Mistral Large 4 comes from Mistral AI, the Paris AI company
([VentureBeat](https://venturebeat.com/technology/mistral-debuts-large-4-le-chonk-a-1-trillion-parameter-text-output-model-with-high-benchmarks-planned-for-open-weights-release)),
which nicknamed it Le Chonk and calls it its largest and most capable model to date, trained from
scratch on 3,800 NVIDIA Grace Blackwell GPUs in its own data centres in Europe
([model card](https://huggingface.co/mistralai/Mistral-Large-4-1T-A52B)). It accepts text and
images and produces text ([model card](https://huggingface.co/mistralai/Mistral-Large-4-1T-A52B)).
Mistral opened a public preview on 2026-10-06 and
[released the weights of an improved version on 2026-10-29](https://mistral.ai/news/mistral-large-4-oss/),
where it says the model "ranks as the best open-weight model for coding and among the world's most
capable open models overall".

| | |
|---|---|
| Publisher | Mistral AI, public preview 2026-10-06, [weights released 2026-10-29](https://mistral.ai/news/mistral-large-4-oss/) |
| Parameters | 1T total, 49B active for each token (52B with embeddings and output layers) |
| Input / output | text and images / text |
| Context | 1,048,576 tokens; vLLM's recipe validated up to 256k, this profile's measurement found a hidden fact at 1,029,971 prompt tokens |
| Checkpoint | 32 safetensors files, 568 GiB: experts in NVFP4, attention and shared experts in FP8 |
| Reasoning | `reasoning_effort` is `low`, `medium` or `high` |
| Sampling | temperature 1.0 and top_p 0.95, from the checkpoint's `generation_config.json` |

## Does it fit

Yes. 568 GiB of weights across eight GPUs is 77.6 GiB on each, which leaves 152 GiB of each GPU for
the KV cache: 3,228,800 tokens. vLLM's recipe validated this checkpoint on eight B300 at tensor
parallel 8, the layout of this profile, with 262,144 tokens for each request. This profile serves
the checkpoint's full 1,048,576 tokens: a hidden fact was found at 256,390, 512,903 and 1,029,971
prompt tokens, each length asked once. The profile `mistral-large-4-nvfp4-4x` beside this one
serves the same checkpoint on four of the GPUs.

## Speed on eight B300

`benchmarks/2026-11-29-1859Z-llmperfbench.yaml`: no failed request at any level. The file is built from two runs on the same engine
settings but for the number of API server processes: `max-prefill` and `max-decode` were measured
with 4, `mixed-load` with 16, the value the profile has (see the journal).

| Workload | 1 request | Plateau | Best |
|---|---|---|---|
| `max-prefill/1.0.0` | 7,713 prefill tok/s | 16 | 17,507 prefill tok/s at 32 |
| `max-decode/1.1.0` | 250 decode tok/s, 3.5 ms per token | 128 | 6,101 decode tok/s at 160 |
| `mixed-load/1.1.0` | 156 decode tok/s | 112 | 2,186 decode tok/s at 112 |

Against four B300 (`mistral-large-4-nvfp4-4x`): 228 decode tok/s for one request and 5,231 at best
in `max-decode`, 1,967 at best in `mixed-load`, 16,522 prefill tok/s at best.

## Settings that differ from the recipe

- **The full context (`--max-model-len 1048576`).** The recipe sets 262144.
- **Sixteen API server processes (`--api-server-count 16`).** With one, on four B300, 128 coding
  requests in flight kept it too busy to answer the inference node's health check, and the node
  restarted the engine; four fixed that. Sixteen measured the same as four in `mixed-load` up to
  24 requests in flight.
- **An engine booking of 244 GiB** on each GPU, where the recipe sets no limit.

## Image

`vllm/vllm-openai:v0.34.0`, a vLLM release, pinned by its multi-arch digest.

## License

Mistral Ecosystem Open-Weight License (`licenses/source-0-LICENSE.txt`), a modified MIT
license for commercial and non-commercial use. Operating a model-as-a-service business with
the model requires a separate commercial license with Mistral.
