# DeepSeek V4.1 Flash 1017 (MXFP4 + FP8, DSpark, Engram on disk, 1M context, 4× RTX PRO 6000 Blackwell)

[`deepseek-ai/DeepSeek-V4.1-Flash-1017`](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1017),
DeepSeek's own checkpoint, on four RTX PRO 6000 Blackwell GPUs with SGLang, tensor parallel 4 and
expert parallel 4, one replica on the whole machine. The two Engram tables (183 GiB) stay on local
disk and are read row by row, so the host needs little RAM.

## This profile

| | |
|---|---|
| GPUs | 4× NVIDIA RTX PRO 6000 Blackwell Server Edition (97,887 MiB each), tensor parallel 4, expert parallel 4 |
| GPU memory booked | 94 GiB on each GPU, 79.0 GiB of it for the engine (`--mem-fraction-static 0.832`) |
| GPU memory at the peak | 97,249 MiB on a GPU, the whole GPU, at a 1,041,766-token prompt with seven other requests decoding |
| KV cache | 3.5 GiB on each GPU, 1,848,320 tokens, FP8 (`fp8_e4m3`) |
| Tokens per request | 1,048,576 (the cache holds one such request and about 800K tokens for the others) |
| Requests at once | at most 8 (`--max-running-requests`); more requests wait |
| Prefill chunk | 2,048 tokens (`--chunked-prefill-size`) |
| Speculative decoding | DSpark, block size 5; drafter 2.03 GiB on each GPU |
| Engram tables | read from the model volume with native AIO on O_DIRECT, 64 reads in flight, through an 8 GiB RAM cache (`DSV41_CACHE_GIB`) |
| Time to ready | 3 min 40 s on the test host, measured 2026-11-22 with 128K context |
| CPU limit | 24 (4 reserved) |
| Host memory limit | 40G (16G reserved); about 26 GB of the test host's 63 GB in use at the 2026-11-22 benchmark peak |

## The model

| | |
|---|---|
| Publisher | DeepSeek, released 2026-10-17 |
| Parameters | 748B total, 16B active for each output token |
| Input / output | text / text in this profile |
| Context | up to 1,048,576 tokens |
| Checkpoint | 48 safetensors files, 475 GiB: experts in MXFP4, dense weights in FP8; the two Engram tables are in shards 47 and 48, 101.5 GB each |
| Reasoning | on by default (effort high); a request turns it off with `reasoning_effort: "none"` or `chat_template_kwargs: {"thinking": false}`; SGLang's `deepseek-v41` reasoning parser separates it from the answer |
| Tool use | yes, with SGLang's `deepseekv41` tool call parser |
| Sampling | not set in the engine command |

DeepSeek released V4.1 Flash on 2026-09-10 as
[the smallest model of its new architecture family](https://www.deepseek.com/en/news/deepseek-v4-1-flash/),
with open weights under the MIT license. DeepSeek retired its flagship V4-Pro for it and
[sent every V4-Pro request to V4.1 Flash from 2026-09-14](https://www.deepseek.com/en/news/deepseek-v4-1-flash/).
Its Engram parameters work as
[large lookup tables that add knowledge without a matching rise in compute](https://www.theregister.com/ai-and-ml/2026/09/11/deepseeks-new-model-sets-a-template-for-powerful-llms-that-run-lean/5295715),
which is why this profile can read them from disk. The
[technical report](https://arxiv.org/abs/2609.19969v1) describes 552B backbone parameters plus
196B parameters of Engram, a conditional memory looked up by token, with 8B parameters active per
token in prefill and 16B in decode, and a context of up to one million tokens. The 1017 checkpoint
is [an updated post-training release from 2026-10-17](https://api-docs.deepseek.com/updates/)
that DeepSeek reports as stronger on reasoning, coding and agent benchmarks, with shorter outputs.
The model also [accepts images](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash); this
profile serves text only.

The model's code runs from the checkpoint (`--trust-remote-code`), pinned by the weights
repository's revision. DeepSeek
[recommends temperature 1.0 and top_p 1.0](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1017);
the profile leaves sampling to the client.

## Does it fit

Yes, with a thin margin at a full 1M prompt. On each GPU the main model takes 72.51 GiB and the
DSpark drafter 2.03 GiB, the CUDA graphs 0.85 GiB and the KV cache 3.5 GiB. What is left is the
prefill's working memory, which is not reserved at start and grows with chunk size times prompt
position: 16.08 GiB at the measured peak. A 1,036,302-token prompt had at most 664 MiB to spare,
and a 1,041,766-token prompt with seven requests decoding next to it filled the GPU without a
failure. A hidden passphrase was found in both. The Engram tables never enter GPU memory or the
full host RAM; only the 8 GiB cache does.

## Speed on four RTX PRO 6000 Blackwell

`benchmarks/2026-12-01-0125Z-llmperfbench.yaml`, with the 1M settings above: no failed request at
any level.

| Workload | 1 request | Plateau | Best |
|---|---|---|---|
| `max-prefill/1.0.0` | 1,603 prefill tok/s | 4 | 2,102 prefill tok/s at 32 |
| `max-decode/1.1.0` | 93 decode tok/s, 10.4 ms per token | 8 | 360 decode tok/s at 24 |
| `mixed-load/1.1.0` | 66 decode tok/s | 12 | 193 decode tok/s at 8 |

The first token comes within 0.50 s up to 8 requests in `max-decode` (p50) and within 0.64 s up
to 4 requests in `mixed-load`. With about 8,170-token prompts in `max-prefill` it takes 4.26 s for
one request. Above 8 requests only the queue grows. The `coding-greedy/1.0.0` workload did not run
(onprem-ai/platform-alpha#440).

The two earlier files were measured at 128K context with an earlier build of the stack:
`2026-11-22-0137Z` with all attention on Triton (64.6 decode tok/s for one request, 158 at 8), and
`2026-11-22-0956Z` with the current attention setup (98 and 401 decode tok/s, 2,028 prefill tok/s
at best). Decode at 8 requests is about 12% lower at 1M context.

## Settings that differ from the recipe

Measured against the sybil-solutions adapter setup that the faster reports in the journal use:

- **Prefill through FlashInfer's decode kernel in 64-token slices** (`DSV41_SM120_PREFILL_BACKEND=dec64`).
  FlashInfer's prefill kernel served wrong answers in some processes on this hardware. The slices
  are correct in every test and 2.5 to 3 times faster than the Triton fallback, but slower than
  the prefill others report with FlashInfer.
- **An 8 GiB Engram cache** where the adapter's own sweep used 64 GiB. 16 GiB gave no faster
  decode, and 64 GiB would not fit a 40 GiB container.
- **A view of the checkpoint without the two Engram tables, and single-threaded loading**
  (`enable_multithread_load: false`). Mapping a 101.5 GB shard fails on a host with less RAM.
- **Native AIO instead of io_uring.** Docker's default seccomp profile refuses io_uring, and the
  disk does not limit decode here.
- **`--mem-fraction-static 0.832`** instead of 0.85, so a 1M prompt fits next to the KV cache.

## How we deployed it

On 2026-11-22 we brought the profile up on a test host with four RTX PRO 6000 Server Edition GPUs
and 61 GB of RAM. Upstream SGLang can keep the Engram tables only in GPU or CPU memory, and the CPU
path needs about 189 GiB of pinned RAM. Setups that read the tables with io_uring were ruled out
because Docker's default seccomp profile refuses it and the platform grants no exceptions. We
chose the sybil-solutions adapter, which reads rows from disk with native AIO.

Three problems came first: hidden tracebacks, an out-of-memory error when mapping a 101.5 GB shard
(solved with a checkpoint view and single-threaded loading), and garbage output for prompts over
64 tokens. Running all attention on Triton made the output correct but slow: 64.6 decode tok/s for
one request. We suspected the disk, but doubling the Engram cache to 16 GiB cut read latency from
about 900 to 200 µs with no gain in decode. The fault was FlashInfer's prefill kernel alone; one
build with it served wrong answers for about 15 minutes before it was replaced. FlashInfer for
decode lifted 8 requests from 158 to 380 decode tok/s, and prefill through the decode kernel in
64-token slices added 40% prefill. An own image with warmed kernel caches cut start to ready from
5 min 51 s to 3 min 40 s.

On 2026-12-01 we raised the context from 128K to 1M. With the old settings the prefill ran out of
GPU memory at about 913K tokens. 1024-token chunks fit but made a 512K prompt take 192 s instead
of 118 s, so we shrank the KV cache instead and kept 2048-token chunks.

## Image

`onpremai/sglang-dsv41-disk-engram:c4ca651-20261122`, pinned by digest: upstream SGLang
(`lmsysorg/sglang@sha256:c4ca6511…`, built 2026-09-10, FlashInfer 0.6.18) with the sybil-solutions
disk Engram adapter, a patched `flash_mla_sm120.py` and kernel caches from a checked warmup. The
build source is in `runtime/`.

## License

MIT License (`licenses/source-0-LICENSE.txt`), copyright DeepSeek, for the weights and the model
code. The image adds SGLang under Apache-2.0 and the adapter under MIT (`runtime/licenses/`).
