# Inkling 2 Small (NVFP4, DSpark, 16-bit KV cache, 131K context, 4× H200)

[`thinkingmachines/Inkling-2-Small`](https://huggingface.co/thinkingmachines/Inkling-2-Small)
on four H200 GPUs with vLLM, tensor parallel 4, following
[vLLM's recipe](https://recipes.vllm.ai/thinkingmachines/Inkling-2-Small), which lists four
H200 as verified for this checkpoint.

## This profile

| | |
|---|---|
| GPUs | 4× NVIDIA H200 (143,771 MiB each), tensor parallel 4 |
| GPU memory booked | 139 GiB on each GPU, 134 GiB of it for the engine |
| GPU memory at the benchmark's peak | 138.55 GiB on each GPU |
| KV cache | 31.43 GiB on each GPU, 142,428 tokens, 16-bit (BF16) |
| Tokens per request | 131,072 (1.09 such requests fit the KV cache) |
| Requests at once | at most 256 (`--max-num-seqs`) |
| Speculative decoding | DSpark, the drafter in the checkpoint, 7 draft tokens |
| Time to ready | 23 minutes from a network disk; the weights alone take 18.7 minutes |
| CPU limit | 32 (6.7 used at the benchmark's peak) |
| Host memory limit | 96G (57.7 GiB used) |

## The model

| | |
|---|---|
| Publisher | Thinking Machines Lab, weights released 2026-11-12, Apache 2.0 |
| Parameters | 594B total, 17B active; 384 experts, 8 for each token |
| Layers | 48: 40 with a 1,024-token attention window and 8 with full attention |
| Input / output | text and images / text |
| Context | the model takes up to 1,048,576 tokens; this profile serves 131,072 |
| Checkpoint | 24 safetensors files, 363 GiB: experts in NVFP4 (layers 0 to 39) and MXFP8 (layers 40 to 47), attention and embeddings in 16-bit; plus a 3.2 GiB `mtp.safetensors`, the DSpark drafter |
| Reasoning | `reasoning_effort` from `none` to `max`; the default is `high` |

The publisher recommends this checkpoint over its MXFP8 one for all uses. The H200 does not
compute NVFP4 or MXFP8 natively: vLLM runs the experts as weight-only quantization with 16-bit
activations.

Thinking Machines Lab, the start-up
[led by former OpenAI technology chief Mira Murati](https://machine.net/news/thinking-machines-inkling-2-small-open-weights-apache-standard-license-safety-tests-unpublished/),
[introduced Inkling 2 Small on 5 November 2026](https://thinkingmachines.ai/news/inkling-2-small/)
as its second model generation, with image input and variable reasoning effort, first on its
Tinker platform with closed weights. The lab released the weights under Apache 2.0
[on Hugging Face on 12 November](https://thinkingmachines.ai/news/inkling-2-small/), after what
it describes as external safety testing and red-teaming; the testers and their findings
[have not been published](https://machine.net/news/thinking-machines-inkling-2-small-open-weights-apache-standard-license-safety-tests-unpublished/).
By the lab's account the model scores 31 on the Artificial Analysis Intelligence Index, far
above its previous models, and the [model card](https://huggingface.co/thinkingmachines/Inkling-2-Small)
says it was pretrained, midtrained and post-trained in NVFP4.

## Does it fit

Yes, with a small KV cache. 366 GiB of weights across four GPUs is 93.2 GiB on each. With 134 GiB
for the engine, 31.43 GiB of each GPU is left for the KV cache: 142,428 tokens, one request of the
profile's 131,072 tokens and little beside it. With 128 GiB for the engine the KV cache is too
small for one such request, and the engine does not start. The model's full 1,048,576-token
context does not fit four H200.

The KV cache bounds how many requests run at once: about 17 prompts of 8,192 tokens, or about 110
requests of 1,300 tokens. More requests wait; they are not refused.

vLLM's recipe leaves the engine's share of GPU memory at its default and states 43.5 GiB of KV
cache on each GPU and a 297K-token cache, with a later vLLM build than this profile pins. It
serves 131,072 tokens for each request and says a 255K-token request looped in one of two runs.

## Speed on four H200

`benchmarks/2026-11-29-1448Z-llmperfbench.yaml`: 3 hours 3 minutes, no failed request at any of 69 levels.

| Workload | 1 request | Plateau | Best |
|---|---|---|---|
| `max-prefill/1.0.0` | 14,312 prefill tok/s | 8 | 24,732 prefill tok/s at 20 |
| `max-decode/1.1.0` | 337 decode tok/s, 2.9 ms per token | 256 | 6,495 decode tok/s at 256 |
| `mixed-load/1.1.0` | 271 decode tok/s | 160 | 2,607 decode tok/s at 160 |
| `coding-greedy/1.0.0` | 372 decode tok/s, 2.6 ms per token | 256 | 7,132 decode tok/s at 256 |

`coding-greedy` sends real coding requests, which the DSpark drafter guesses more often than the
random-word prompts of `max-decode` and `mixed-load`. Above 256 requests in flight the engine's
sequence limit makes requests wait: at 384 the first token of `coding-greedy` comes after 50
seconds.

## Settings that differ from the recipe

- **16-bit KV cache, named outright (`--kv-cache-dtype bfloat16`).** This vLLM build accepts an
  FP8 KV cache for Inkling 2 models only on GPUs of CUDA compute capability 12.x.
- **CUDA graphs up to 2,048 tokens (`max_cudagraph_capture_size`).** With 7 draft tokens a decode
  step is 8 tokens for each request, and the engine's default on an H200 captures graphs up to
  512 tokens, 64 requests. With 2,048 tokens `max-decode` keeps gaining above 64 requests in
  flight (3,515 decode tok/s at 64, 3,965 at 80, 4,403 at 96). The graphs take 3.21 GiB on each
  GPU.
- **An engine booking of 134 GiB** on each GPU, where the recipe sets no limit.

The checkpoint is NVFP4 and MXFP8, which the H200 does not compute natively: vLLM runs the
experts as weight-only quantization with 16-bit activations.

## Image

`vllm/vllm-openai:nightly-5aea30579ad672c3c35be43112b7a1f7b293a09e`, the nightly of 2026-11-26,
pinned by its multi-arch digest. The recipe requires vLLM 0.35.0 or newer, which is not
released. It ran on driver 580.196.07.

## License

Apache License 2.0 (`licenses/source-0-LICENSE.txt`; the repository carries no license file,
its card links apache.org). The publisher also names a
[Model Acceptable Use Policy](https://thinkingmachines.ai/model-acceptable-use-policy/).
