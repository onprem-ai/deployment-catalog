# DeepSeek V4.1 Flash 1214 (MXFP4 + FP8, DSpark, Engram on disk, 1M context, 4× RTX PRO 6000 Blackwell)

[`deepseek-ai/DeepSeek-V4.1-Flash-1214`](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1214/tree/1589ebaad349c28fa53ee02584ff0b48c1728522),
DeepSeek's own checkpoint, on four RTX PRO 6000 Blackwell GPUs with SGLang, the Engram tables on
local disk. Memory and speed figures were measured with the
[1017 weights](../deepseek-v4-1-flash-1017-sglang-disk-engram/), which have the same architecture.

## This profile

| | |
|---|---|
| GPUs | 4× NVIDIA RTX PRO 6000 Blackwell Server Edition (97,887 MiB each), tensor parallel 4, expert parallel 4 |
| GPU memory booked | 94 GiB on each GPU, 79.0 GiB of it for the engine (`--mem-fraction-static 0.832`) |
| GPU memory at the peak | 97,249 MiB on a GPU, the whole GPU, at a 1,041,766-token prompt with seven other requests decoding |
| KV cache | 3.5 GiB on each GPU, 1,848,320 tokens, FP8 (`fp8_e4m3`) |
| Tokens per request | 1,048,576 |
| Requests at once | at most 8 (`--max-running-requests`); more requests wait |
| Prefill chunk | 2,048 tokens (`--chunked-prefill-size`) |
| Speculative decoding | DSpark, block size 5 |
| Engram tables | read from the model volume with native AIO on O_DIRECT, 64 reads in flight, through an 8 GiB RAM cache (`DSV41_CACHE_GIB`) |
| CPU limit | 24 (4 reserved) |
| Host memory limit | 40G (16G reserved) |

## The model

| | |
|---|---|
| Publisher | DeepSeek, released 2026-12-14 |
| Parameters | 748B total, 16B active for each output token |
| Input / output | text / text in this profile |
| Context | up to 1,048,576 tokens |
| Checkpoint | 48 safetensors files, 475 GiB: experts in MXFP4, dense weights in FP8; the two Engram tables are in shards 47 and 48, 101.5 GB each |
| Reasoning | on by default (effort high); a request turns it off with `reasoning_effort: "none"` or `chat_template_kwargs: {"thinking": false}`; SGLang's `deepseek-v41` reasoning parser separates it from the answer |
| Tool use | yes, with SGLang's `deepseekv41` tool call parser |
| Sampling | not set in the engine command |

DeepSeek released V4.1 Flash on 2026-09-10 with open weights, retired its flagship V4-Pro for it and
[sent every V4-Pro request to it from 2026-09-14](https://www.deepseek.com/en/news/deepseek-v4-1-flash/).
Of its parameters, [196B are Engram](https://arxiv.org/abs/2609.19969v1),
[lookup tables that add knowledge without a matching rise in compute](https://www.theregister.com/ai-and-ml/2026/09/11/deepseeks-new-model-sets-a-template-for-powerful-llms-that-run-lean/5295715).

The 1214 checkpoint is
[the update of 2026-12-14, focused on long-horizon, complex agent tasks](https://api-docs.deepseek.com/updates/).
In [DeepSeek's own tests](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1214) it scores
61.1 on Terminal-Bench 4.1 (1017: 39.2) and 13.1 on SWE-sweep (1017: 4.9). The model also
[accepts images](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash); this profile serves text
only. DeepSeek
[recommends temperature 1.0 and top_p 1.0](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1214).

## Does it fit

Yes, with a thin margin at a full 1M prompt: on each GPU the main model takes 72.51 GiB, the DSpark
drafter 2.03 GiB, the CUDA graphs 0.85 GiB and the KV cache 3.5 GiB, and the prefill's working
memory reaches 16.08 GiB at the peak.

## Speed on four RTX PRO 6000 Blackwell

`benchmarks/2026-12-01-0125Z-llmperfbench.yaml`, from the 1017 profile, with the same engine
settings: no failed request at any level.

| Workload | 1 request | Plateau | Best |
|---|---|---|---|
| `max-prefill/1.0.0` | 1,603 prefill tok/s | 4 | 2,102 prefill tok/s at 32 |
| `max-decode/1.1.0` | 93 decode tok/s, 10.4 ms per token | 8 | 360 decode tok/s at 24 |
| `mixed-load/1.1.0` | 66 decode tok/s | 12 | 193 decode tok/s at 8 |

Decode also depends on how many drafted tokens the 1214 weights accept.

## Settings that differ from the recipe

The settings and their reasons are those of the 1017 profile, against the sybil-solutions adapter
setup:

- **Prefill through FlashInfer's decode kernel in 64-token slices** (`DSV41_SM120_PREFILL_BACKEND=dec64`),
  because FlashInfer's prefill kernel served wrong answers in some processes on this hardware.
- **An 8 GiB Engram cache** where the adapter's own sweep used 64 GiB, which would not fit a
  40 GiB container.
- **A view of the checkpoint without the two Engram tables, and single-threaded loading**
  (`enable_multithread_load: false`), because mapping a 101.5 GB shard fails on a host with less RAM.
- **Native AIO instead of io_uring**, which Docker's default seccomp profile refuses.
- **`--mem-fraction-static 0.832`** instead of 0.85, so a 1M prompt fits next to the KV cache.

## How we deployed it

On 2026-12-15, one day after the release, we derived this profile from the one for DeepSeek V4.1
Flash 1017 on the same GPUs. We compared the two checkpoints first: the same `config.json`,
tokenizer and reference model code, and the same 96,085 tensors by name, type and shape. Only the
vision tensors moved to other weight files, and the two Engram tables are still in shards 47 and
48, where the disk adapter finds them through the index. The engine image and the engine command
are therefore unchanged, and only the weights repository and its revision differ.

The memory values and the speed benchmark are carried over from the 1017 profile. The profile had
not been started with the 1214 weights when it was written; the first start and its own benchmark
come next.

## Image

`onpremai/sglang-dsv41-disk-engram:c4ca651-20261122`, pinned by digest: upstream SGLang
(`lmsysorg/sglang@sha256:c4ca6511…`, built 2026-09-10, FlashInfer 0.6.18) with the sybil-solutions
disk Engram adapter, a patched `flash_mla_sm120.py` and kernel caches from a checked warmup. It is
the 1017 profile's image; the build source is in
[that profile's `runtime/`](../deepseek-v4-1-flash-1017-sglang-disk-engram/runtime/).

## License

MIT License (`licenses/source-0-LICENSE.txt`), copyright DeepSeek, for the weights and the model
code. The image adds SGLang under Apache-2.0 and the adapter under MIT
([license files](../deepseek-v4-1-flash-1017-sglang-disk-engram/runtime/licenses/)).
