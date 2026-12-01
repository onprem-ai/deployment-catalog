# Mistral Large 4 (NVFP4, DSpark, FP8 KV cache, 262K context, 4× B300)

[`mistralai/Mistral-Large-4-1T-A52B-NVFP4`](https://huggingface.co/mistralai/Mistral-Large-4-1T-A52B-NVFP4),
the NVFP4 checkpoint of [Mistral Large 4](https://huggingface.co/mistralai/Mistral-Large-4-1T-A52B),
on four B300 GPUs with vLLM, tensor parallel 4, following
[vLLM's recipe](https://recipes.vllm.ai/mistralai/Mistral-Large-4-1T-A52B).

## This profile

| | |
|---|---|
| GPUs | 4× NVIDIA B300 (275,040 MiB each), tensor parallel 4 |
| GPU memory booked | 267 GiB on each GPU, 254 GiB of it for the engine |
| GPU memory at the benchmark's peak | 265.54 GiB on a GPU |
| KV cache | 90.98 GiB on each GPU, 1,930,880 tokens, FP8 (`fp8_ds_mla`) |
| Tokens per request | 262,144 (7.37 such requests fit the KV cache) |
| Requests at once | at most 128 (`--max-num-seqs`) |
| Speculative decoding | DSpark, the drafter in the checkpoint, 3 draft tokens |
| Time to ready | 16.5 minutes with the weights in the machine's file cache |
| CPU limit | 64 (9.1 used at the benchmark's peak) |
| Host memory limit | 256G (30.4 GiB used at the benchmark's peak) |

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
| Context | the checkpoint takes 1,048,576 tokens; vLLM's recipe validated up to 256k, and this profile serves 262,144 |
| Checkpoint | 32 safetensors files, 568 GiB: experts in NVFP4, attention and shared experts in FP8 |
| Reasoning | `reasoning_effort` is `low`, `medium` or `high` |
| Sampling | temperature 1.0 and top_p 0.95, from the checkpoint's `generation_config.json` |

## Does it fit

Yes. 568 GiB of weights across four GPUs is 147.6 GiB on each. vLLM's recipe validated this
checkpoint on eight B300 at tensor parallel 8 and on four GB300 at tensor parallel 4; this
profile's four B300 started on the first try and answered every check.

The engine holds more than its booking under load: 265.54 GiB at the peak, 11.6 GiB above the
254 GiB it is given and 2.1 GiB below what a B300 has free. A smaller engine booking gives
more headroom and a smaller KV cache.

## Speed on four B300

`benchmarks/2026-11-29-1614Z-llmperfbench.yaml`: no failed request at any level. The run was stopped during
`coding-greedy`; its three other workloads are complete.

| Workload | 1 request | Plateau | Best |
|---|---|---|---|
| `max-prefill/1.0.0` | 7,480 prefill tok/s | 16 | 16,522 prefill tok/s at 32 |
| `max-decode/1.1.0` | 228 decode tok/s, 4.0 ms per token | 128 | 5,231 decode tok/s at 160 |
| `mixed-load/1.1.0` | 150 decode tok/s | 96 | 1,967 decode tok/s at 112 |
| `coding-greedy/1.0.0` (10 levels) | 246 decode tok/s | | 2,869 decode tok/s at 40, the last level measured |

On real coding prompts a probe of four levels measured 242 decode tok/s for one request, 1,083
at 8, 2,712 at 32 and 5,760 at 128 requests in flight.

## Settings that differ from the recipe

- **Four GPUs at tensor parallel 4.** The recipe's B300 layout is eight GPUs.
- **Four API server processes (`--api-server-count 4`).** With one, 128 coding requests in
  flight kept it too busy to answer the inference node's health check, and the node restarted
  the engine.

## Image

`vllm/vllm-openai:v0.34.0`, a vLLM release, pinned by its multi-arch digest.

## License

Mistral Ecosystem Open-Weight License (`licenses/source-0-LICENSE.txt`), a modified MIT
license for commercial and non-commercial use. Operating a model-as-a-service business with
the model requires a separate commercial license with Mistral.
