# Inkling 2 Small (NVFP4, DSpark, 16-bit KV cache, 1M context, 8× H200)

[`thinkingmachines/Inkling-2-Small`](https://huggingface.co/thinkingmachines/Inkling-2-Small)
on eight H200 GPUs with vLLM, tensor parallel 8.
[vLLM's recipe](https://recipes.vllm.ai/thinkingmachines/Inkling-2-Small) lists four H200 at
tensor parallel 4 for this checkpoint, with 131,072 tokens for each request; it has no layout
for eight. The profile `inkling-2-small-nvfp4-4x` beside this one is the recipe's.

## This profile

| | |
|---|---|
| GPUs | 8× NVIDIA H200 (143,771 MiB each), tensor parallel 8 |
| GPU memory booked | 139 GiB on each GPU, 134 GiB of it for the engine |
| GPU memory at the benchmark's peak | 138.88 GiB on each GPU |
| KV cache | 74.16 GiB on each GPU, 2,436,846 tokens, 16-bit (BF16) |
| Tokens per request | 1,048,576 (2.32 such requests fit the KV cache) |
| Requests at once | at most 256 (`--max-num-seqs`) |
| Speculative decoding | DSpark, the drafter in the checkpoint, 7 draft tokens |
| Time to ready | 5 minutes with the weights in the machine's file cache |
| CPU limit | 32 (11.1 used at the benchmark's peak) |
| Host memory limit | 96G (65.2 GiB used at the benchmark's peak) |

## The model

| | |
|---|---|
| Publisher | Thinking Machines Lab, weights released 2026-11-12, Apache 2.0 |
| Parameters | 594B total, 17B active; 384 experts, 8 for each token |
| Layers | 48: 40 with a 1,024-token attention window and 8 with full attention |
| Input / output | text and images / text |
| Context | up to 1,048,576 tokens |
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

Yes, with the full context. 366 GiB of weights across eight GPUs is 48 GiB on each, which leaves
74 GiB of each GPU for the KV cache: 2,436,846 tokens, 17 times what four H200 hold. At tensor
parallel 8 a token takes about 33 KB of KV cache on each GPU; at tensor parallel 4 it takes about
220 KB. A hidden fact was found at 250,305, 500,820 and 1,032,236 prompt tokens, each length asked
once. vLLM's recipe has no layout for this checkpoint on eight H200, and says that on four a
255K-token request looped in one of two runs.

The peak is 0.12 GiB below the hardware booking of 139 GiB, which is all an H200 has free.

## Speed on eight H200

`benchmarks/2026-11-29-1858Z-llmperfbench.yaml`: no failed request at any level. The file is built from two runs on the same engine
settings but for the number of API server processes: `max-prefill` and `max-decode` were measured
with 1, `mixed-load` with 8, the value the profile has (see the journal).

| Workload | 1 request | Plateau | Best |
|---|---|---|---|
| `max-prefill/1.0.0` | 18,014 prefill tok/s | 8 | 34,875 prefill tok/s at 32 |
| `max-decode/1.1.0` | 440 decode tok/s, 2.1 ms per token | 256 | 8,613 decode tok/s at 256 |
| `mixed-load/1.1.0` | 317 decode tok/s | 256 | 3,830 decode tok/s at 256 |

Against four H200 (`inkling-2-small-nvfp4-4x`): 337 decode tok/s for one request and 6,495 at best
in `max-decode`, 2,607 at best in `mixed-load`, 24,732 prefill tok/s at best.

## Settings that differ from the recipe

- **Eight GPUs at tensor parallel 8 and the full context (`--max-model-len 1048576`).** The recipe
  serves this checkpoint on four H200 with 131,072 tokens.
- **16-bit KV cache, named outright (`--kv-cache-dtype bfloat16`).** This vLLM build accepts an
  FP8 KV cache for Inkling 2 models only on GPUs of CUDA compute capability 12.x.
- **CUDA graphs up to 2,048 tokens (`max_cudagraph_capture_size`),** for more than 64 requests in
  flight with 7 draft tokens.
- **Eight API server processes (`--api-server-count 8`).** One is the engine's default.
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
