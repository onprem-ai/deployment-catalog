# Qwen4 35B-A3B (NVFP4, 1M context, MTP, one RTX PRO 6000 Blackwell)

[`RadixArk/Qwen4-35B-A3B-NVFP4`](https://huggingface.co/RadixArk/Qwen4-35B-A3B-NVFP4/tree/7d83fac3c8f038eebf69d6373e332853fb5001a7),
RadixArk's NVFP4 quantization of Alibaba's
[`Qwen/Qwen4-35B-A3B`](https://huggingface.co/Qwen/Qwen4-35B-A3B/tree/849378c8db0d4537b7c6731738147378729d8920),
on one NVIDIA RTX PRO 6000 Blackwell GPU with SGLang, at the model's native context of
1,048,576 tokens, with MTP speculative decoding.

## This profile

| | |
|---|---|
| GPUs | 1× NVIDIA RTX PRO 6000 Blackwell (96 GiB) |
| GPU memory booked | 94 GiB |
| GPU memory at the benchmark's peak | 91.54 GiB |
| KV cache | 1,647,168 tokens in 8.84 GiB (4-bit), and 23.50 GiB of state for the linear attention layers |
| Tokens per request | 1,048,576 (1.6 such requests fit the KV cache) |
| Requests at once | at most 96 (`--max-running-requests`) |
| Prefill chunk | 8,192 tokens (`--chunked-prefill-size`) |
| Speculative decoding | the model's MTP layer, 2 steps and 3 draft tokens |
| CPU limit | 16 (1.1 used at the benchmark's peak) |
| Host memory limit | 24G (5.4 GiB used at the benchmark's peak) |

## The model

Alibaba's Qwen team released Qwen4-35B-A3B on 4 December 2026 as
[the first open-weight model of its Qwen4 series](https://www.heise.de/en/news/Qwen4-opens-up-Alibaba-releases-model-with-open-weights-11549776.html),
under the Apache 2.0 license
([Hugging Face's announcement](https://huggingface.co/blog/qwen4)). Artificial Analysis gave
it 25 points on its Intelligence Index at xhigh reasoning,
[the highest score among models below 150 billion parameters according to the organization](https://neuralbrew.ai/en/articles/2026/12/alibaba-qwen4-35b-a3b-open-weights-apache-local/);
the same source notes that Alibaba's claim to match the three times larger Qwen3.8-Flash-Next
holds on six of Alibaba's twelve tests and not on the other six. The
[model card](https://huggingface.co/Qwen/Qwen4-35B-A3B) lists 35 billion parameters with 3
billion active per token, an n-gram embedding table of 20 billion parameters, an MTP layer
of 2 billion, a vision encoder, and a native context of 1,048,576 tokens. Three of every
four layers use linear attention (Gated DeltaNet) and the fourth uses Qwen Sparse Attention,
[which reads at most 2,048 selected tokens from anywhere in the context](https://huggingface.co/blog/qwen4).
The model takes text, images and video and answers in text, with four reasoning levels
(`xhigh`, `high`, `low`, `off`).

## Does it fit

Yes. 42.41 GiB of weights, 4.37 GiB for the MTP model, 6.51 GiB of CUDA graphs and 5.91 GiB
of other runtime memory leave 32.34 GiB for the caches: 23.50 GiB of state for 96 running
requests and a KV cache of 1,647,168 tokens. The replica's peak was 91.54 GiB against the
94 GiB booking. One request of the full 1,048,576 tokens fits, with about 600,000 tokens
for the requests beside it; two such requests at once do not fit. A hidden fact at
1,041,917 prompt tokens was found in 59 seconds.

## Speed on one RTX PRO 6000

`benchmarks/2026-12-06-1636Z-llmperfbench.yaml`: no failed request at any level.

| Workload | 1 request | Plateau | Best |
|---|---|---|---|
| `max-prefill/1.0.0` | 12,422 prefill tok/s | 16 | 21,962 prefill tok/s at 20 |
| `max-decode/1.1.0` | 224 decode tok/s, 4.45 ms per token | 96 | 3,275 decode tok/s at 96 |
| `mixed-load/1.1.0` | 203 decode tok/s | 80 | 1,877 decode tok/s at 96 |
| `coding-greedy/1.0.0` | 250 decode tok/s, 3.96 ms per token | 96 | 3,559 decode tok/s at 96 |

The median first token comes within 0.32 s up to 96 requests in flight in every workload
but `max-prefill`. Above 96 the requests wait for a free place: 2.6 s at 112 in
`max-decode`. With only 3 billion parameters active per token, one request decodes at more
than 200 tokens per second, and 96 requests still get 34 to 37 tokens per second each.

## Settings that differ from the recipe

The recipe is the command of
[SGLang's Qwen4-35B-A3B cookbook](https://docs.sglang.io/cookbook/autoregressive/Qwen/Qwen4-35B-A3B)
for this GPU and checkpoint.

- **An MTP draft of 2 steps and 3 draft tokens,** where the recipe has 3 and 4. Faster at
  every load on coding prompts: 8% at 8 requests, 9% at 32. The setting was chosen on coding
  prompts, where speculative decoding does best.
- **96 requests run at once (`--max-running-requests 96 --max-mamba-cache-size 480`),** where
  the engine's value with MTP is 48. Each running request needs 5 state slots of the linear
  attention layers, so the state cache grows with the limit. The KV cache then holds
  1,647,168 tokens: one request of the full context and about 600,000 tokens beside it.

## How we deployed it

On 2026-12-06 we started from the cookbook's command with RadixArk's checkpoint: the routed
experts in NVFP4, the n-gram table in FP8, the rest in 16 bits, 46.9 GB in place of 113.6 GB
([model card](https://huggingface.co/RadixArk/Qwen4-35B-A3B-NVFP4)). The first start failed:
we had named the KV cache type (`--kv-cache-dtype nvfp4`), and the sparse attention kernel
does not know it. Without the option the engine chooses a 4-bit KV cache by itself and was
ready in 6 minutes. Reasoning levels, known answers in three languages, parallel tool calls,
an image, and a hidden fact at 1,041,917 prompt tokens all came back right.

The tuning ran two settings at a time, one on each GPU of the machine, after a check that
both GPUs give the same figures within 1%. Another MoE backend was slower. A longer MTP
draft was 10 to 12% slower, a shorter one faster, and MTP switched off cost a single user
32%. With 96 requests in flight and the engine's limit of 48, the first token took 43
seconds; raising the limit alone did not help, because the state cache capped it at 65.
With the state cache sized for 96, throughput at 96 rose by 29% and the wait went away. A
limit of 128 left less KV cache than one full request needs, so it was dropped. The numbers
of every round are in [`journal/`](journal/).

## License

Apache License 2.0: `licenses/source-0-LICENSE.txt`.
