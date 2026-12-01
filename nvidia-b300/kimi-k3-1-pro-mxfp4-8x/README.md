# Kimi K3.1 Pro (MXFP4, DSpark, FP8 KV cache, 1M context, 8× B300)

[`moonshotai/Kimi-K3.1-Pro`](https://huggingface.co/moonshotai/Kimi-K3.1-Pro), Moonshot's own
checkpoint, on eight B300 GPUs with vLLM, tensor parallel 8, one replica on the whole machine.

## This profile

| | |
|---|---|
| GPUs | 8× NVIDIA B300 (275,040 MiB each), tensor parallel 8 |
| GPU memory booked | 264 GiB on each GPU, 254 GiB of it for the engine |
| GPU memory at the benchmark's peak | 257.07 GiB on a GPU |
| KV cache | 30.2 GiB on each GPU, 2,102,892 tokens, FP8 |
| Tokens per request | 1,048,576 (2.01 such requests fit the KV cache) |
| Requests at once | at most 128 (`--max-num-seqs`); requests wait above 80 |
| Prefill chunk | 16,384 tokens (`--max-num-batched-tokens`) |
| Speculative decoding | DSpark, drafter `Inferact/Kimi-K3.1-Pro-DSpark`, 3 draft tokens |
| API server processes | 8 |
| Time to ready | 10.4 minutes with the weights in the machine's file cache |
| CPU limit | 96 (9.4 used at the benchmark's peak) |
| Host memory limit | 512G (73 GiB used at the benchmark's peak) |

## The model

Kimi K3.1 Pro comes from Moonshot AI, a Chinese AI lab
([The Next Web](https://thenextweb.com/news/moonshot-kimi-k3-1-pro-open-weight-cyber)). Moonshot
describes it as an open-weight, natively multimodal agentic model, post-trained from Kimi K3 and
the first model of its K3.1 series, with its gains in coding, 3D creation, financial research and
factual accuracy ([model card](https://huggingface.co/moonshotai/Kimi-K3.1-Pro)). Moonshot made it
available in its Kimi apps and API first and published the weights afterwards
([Moonshot's announcement](https://www.kimi.ai/blog/kimi-k3-1-pro)). The independent evaluator
Artificial Analysis ranked it fourth on its Intelligence Index at launch and the highest-ranked
open-weight model once the weights were out
([China Daily](https://www.chinadaily.com.cn/a/202610/27/WS6adff3c1e4b06d4aa0564e78.html));
Moonshot published them on 2026-11-04
([GPUJournal](https://gpujournal.ai/story/kimi-k3-1-pro-weights-released-nov-4)). On Terminal-Bench
4.0 Moonshot reports 65.7%, against 66.4% for Claude Opus 5.5 and 58.2% for GPT-6 Astra
([Moonshot's announcement](https://www.kimi.ai/blog/kimi-k3-1-pro)).

| | |
|---|---|
| Publisher | Moonshot AI, announced 2026-10-23, [weights released 2026-11-04](https://gpujournal.ai/story/kimi-k3-1-pro-weights-released-nov-4) |
| Parameters | 2.8T total, 104B active; mixture of experts with 896 experts, 16 per token |
| Layers | 93: 69 with Kimi Delta Attention (linear, a fixed-size state for each request) and 24 with sparse attention that keep the context |
| Input / output | text and images / text |
| Context | up to 1,048,576 tokens |
| Checkpoint | 96 safetensors files, 1,454 GiB: routed experts in MXFP4 with MXFP8 activations, trained that way; attention, shared experts, the output head and the image encoder in 16-bit |
| Drafter | 4.6 GiB, 16-bit, 5 dense layers; it uses the model's embedding and output head |
| Reasoning | on by default; `reasoning_effort` is `low`, `high` or `max` (the default); `chat_template_kwargs: {"enable_thinking": false}` switches it off |
| Sampling | temperature 1.0, top_p 0.95, set in the engine command |

The model's code runs from the checkpoint (`--trust-remote-code`): the tokenizer, the prompt
encoding and the image processing are Python files in the weights repository, pinned by its
revision.

## Does it fit

Yes. 1,454 GiB of weights across eight GPUs is 195 GiB on each; with 18 GiB for the engine's peak
activation and 5.4 GiB of CUDA graphs, 30.2 GiB of each GPU are left for the KV cache: 2,102,892
tokens, 2.01 requests of the full context. The model's linear attention layers keep a fixed-size
state for each request, and DSpark keeps copies of it for its draft steps, so the number of draft
tokens sets how much cache each request takes. A hidden fact was found at 213,827, 427,521 and
858,249 prompt tokens, each length asked once.

## Speed on eight B300

`benchmarks/2026-11-30-0651Z-llmperfbench.yaml`: no failed request at any level.

| Workload | 1 request | Plateau | Best |
|---|---|---|---|
| `max-prefill/1.0.0` | 11,301 prefill tok/s | 20 | 22,553 prefill tok/s at 32 |
| `max-decode/1.1.0` | 223 decode tok/s, 4.1 ms per token | 80 | 3,674 decode tok/s at 80 |
| `mixed-load/1.1.0` | 189 decode tok/s | 64 | 1,800 decode tok/s at 80 |

The first token comes within 0.44 s up to 64 requests in flight in `mixed-load` and 0.54 s up to 80
in `max-decode`. Energy for each output token, all eight GPUs: 20 J for one request in
`max-decode`, about 2 J from 64 requests on, 4.2 J at the best level of `mixed-load` (the journal
has every level).

Against `kimi-k3-1-pro-mxfp4-8x-nim` (NVIDIA's NIM, same weights and GPUs, no speculative
decoding): 223 against 107 decode tok/s for one request, 3,674 against 2,809 at best in
`max-decode`, 1,800 against 1,243 at best in `mixed-load`, 22,553 against 20,110 at best in
`max-prefill`.

## Settings that differ from the recipe

- **3 draft tokens where the recipe names 5.** With 5, each request's drafter state left less KV
  cache (1,794,314 tokens) and requests waited above 48 in flight: 2,824 decode tok/s at best in
  `max-decode`, 1,408 in `mixed-load`. With 3, one request is as fast (223 against 221 decode
  tok/s in `max-decode`).
- **vLLM's default weight loader.** The recipe sets `--load-format fastsafetensors`; with it the
  same weights loaded for about 33 minutes on this hardware (in NVIDIA's NIM), longer than the
  inference node lets a replica load. The default loader needed 160 s.
- **The prefill chunk named outright (`--max-num-batched-tokens 16384`),** the value this vLLM build
  chooses for the model by itself.
- **Eight API server processes (`--api-server-count 8`).** One is the engine's default.
- **An engine booking of 254 GiB** on each GPU, where the recipe sets no limit.

## How we deployed it

The profile started on 2026-11-29 as a catalog entry built from vLLM's recipe, whose B300 setup
had no verified entry and was marked as not tuned for throughput. We took Moonshot's own
checkpoint, the one vLLM, SGLang and NVIDIA's NIM use, and the recipe's DSpark drafter with its
5 draft tokens. The GPU bookings were estimates, and the CPU and host memory limits were set wide on
purpose.

Before the first start that evening we dropped the recipe's weight loader: in NVIDIA's NIM on the
same machine it would have needed about 33 minutes, and the inference node ends a replica that
loads for more than 30. The first start, with 16 API server processes, was stopped after 3 minutes
for the settings listed above; the second came up in 10.05 minutes. It passed every answer check,
from an image to tool calls and a hidden fact at 858,249 prompt tokens. A dropped SSH tunnel
cost one benchmark start; the replica was not affected.

The benchmark then showed decode stalling at 2,824 tok/s from 48 requests in flight, with the
first token waiting 6.4 s at 64. A probe with 3 draft tokens the same night found the cause: the
drafter keeps state for each request, and with 5 tokens that state filled the KV cache pool. With 3
the pool held 2,102,892 tokens instead of 1,794,314.

On 2026-11-30 we benchmarked 3 draft tokens on another machine with the same disk: ready in 10.4
minutes, the answer checks passed, 3,674 decode tok/s at best and no failed request. The
engine still counted 17 preemptions at the highest levels, and the GPU peak stayed 6.93 GiB below
the hardware booking. Open next: 2 draft tokens, a larger engine booking, and CPU and memory limits
nearer the measured use.

## Image

`vllm/vllm-openai:kimi-k31`, vLLM's Kimi K3.1 build, the image vLLM's recipe names, pinned by
its multi-arch digest. vLLM's recipe requires vLLM 0.35.0 or
newer, which is not released.

## License

Kimi K3.1-Pro License (`licenses/source-0-LICENSE.txt`), an MIT-style license with two added conditions: operators
who sell the model as a service above 20 million USD of revenue in 12 months need an agreement
with Moonshot AI, and products above 100 million monthly active users or 20 million USD of
monthly revenue must display "Kimi K3.1-Pro". Internal use is exempt from both.
