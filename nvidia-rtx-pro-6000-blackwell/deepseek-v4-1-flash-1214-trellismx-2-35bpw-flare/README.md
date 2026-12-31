# DeepSeek V4.1 Flash 1214 (TrellisMX 2.35 bpw, all 384 experts, Flare, 2× RTX PRO 6000 Blackwell)

[`local-inference-lab/DeepSeek-V4.1-Flash-1214-TrellisMX-2.35bpw-FLARE`](https://huggingface.co/local-inference-lab/DeepSeek-V4.1-Flash-1214-TrellisMX-2.35bpw-FLARE/tree/41a528b85c6770efbc7ac4ad46d53ba7a280fc6c),
Local Inference Lab's requantization of DeepSeek's
[`deepseek-ai/DeepSeek-V4.1-Flash-1214`](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1214/tree/1589ebaad349c28fa53ee02584ff0b48c1728522)
to 2.35 bits for an expert weight on average, across two RTX PRO 6000 Blackwell GPUs with the
Flare runtime. All 384 routed experts of each layer are on the GPUs. Thinking is on by default.

An inference node cannot run this profile yet: the runtime needs io_uring and locked memory,
which `compose.yaml` asks for with two fields outside the compose subset
(`journal/2026-12-31-measured-outside-the-platform.md`). All numbers below were measured with
plain Docker on these GPUs.

## This profile

| | |
|---|---|
| GPUs | 2× RTX PRO 6000 Blackwell, 96 GB each |
| GPU memory booked, each GPU | 95 GiB |
| GPU memory at the benchmark's peak, each GPU | 97,110 MiB in nvidia-smi (94.83 GiB) |
| KV cache | 11,141,120 tokens |
| Tokens for one request | up to 1,048,576 |
| Requests at once | 16 |
| CPU | 6 cores reserved, 9 at most |
| Host memory | 22 GiB reserved, 27 GiB at most |
| Disk | 358.83 GiB of weights, read during serving (the Engram tables stay on disk) |

## The model

DeepSeek released V4.1 Flash on 2026-09-10 with open weights, retired its flagship V4-Pro for it and
[sent every V4-Pro request to it from 2026-09-14](https://www.deepseek.com/en/news/deepseek-v4-1-flash/).
The 1214 checkpoint is
[the update of 2026-12-14, focused on long-horizon, complex agent tasks](https://api-docs.deepseek.com/updates/).
In [DeepSeek's own tests](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1214) it scores
61.1 on Terminal-Bench 4.1 (1017: 39.2) and 13.1 on SWE-sweep (1017: 4.9).

DeepSeek publishes the routed experts at 4 bits (MXFP4). This package stores
[each expert at 2, 3 or 4 bits, chosen by how much the expert is used and how sensitive its layer is, and was then trained against the original model's outputs](https://huggingface.co/local-inference-lab/DeepSeek-V4.1-Flash-1214-TrellisMX-2.35bpw-FLARE/blob/41a528b85c6770efbc7ac4ad46d53ba7a280fc6c/README.md):
10,781 experts at 2 bits, 3,782 at 3 bits and 797 at 4 bits. In the publisher's own tests the
requantized model picks the same next token as the original in about 90 % of the positions.

## Does it fit

Each GPU, from the engine's start-up lines:

| Part | Memory |
|---|---|
| Weights, kernels and graphs loaded | 85.78 GiB |
| KV cache | 8.5 GiB, and pages in 0.8 GiB of the engine's scratch memory |
| Everything, in nvidia-smi | 94.83 GiB |

The engine gives the KV cache all the memory the weights leave, so the GPUs are full from the
start. At 4 bits the same 384 experts do not fit on two of these GPUs: the profile
`deepseek-v4-1-flash-1214-prune210-coder` keeps 210 of them and has 994,560 tokens of KV cache.

The host needs 27 GiB of memory with the Engram tables on disk. With the tables in host memory
the package's card names 320 GiB as the mark.

## Speed on two RTX PRO 6000 Blackwell

Measured on 2026-12-31 (`journal/2026-12-31-measured-outside-the-platform.md`); the profile has
no benchmark file yet.

| Workload | Result |
|---|---|
| One user, 3,000-token coding answers, thinking on | 343 tok/s at the median (300 to 443), first token after 0.02 s |
| 16 requests at once, 4,000-token coding answers, thinking on | 1,169 and 1,194 tok/s in all, 79 and 82 tok/s for one request |
| Four coding agents, Terminal-Bench | 165 tok/s for a call at the median |
| Four coding agents, SWE-bench polyglot | 259 tok/s for a call at the median, first token after 0.17 s |
| Four coding agents, Aider polyglot | 252 tok/s for a call at the median |

Graded coding benchmarks, four agents, reasoning effort high, against
`deepseek-v4-1-flash-1214-prune210-coder` on the same GPUs:

| Suite | This profile | Coder profile (210 of 384 experts, MXFP4) |
|---|---|---|
| Terminal-Bench (40) | 28 | 26 |
| SWE-bench polyglot (60) | 57 | 58 |
| Aider polyglot (225) | 119 | 125 |

One run on each side: the differences are within what a second run changes. The start bypasses
the runtime's host check, so the speed is what an unchanged host gives.

## Settings that differ from the recipe

The recipe is the package's card,
[section "Quick Start"](https://huggingface.co/local-inference-lab/DeepSeek-V4.1-Flash-1214-TrellisMX-2.35bpw-FLARE/blob/41a528b85c6770efbc7ac4ad46d53ba7a280fc6c/README.md).

- **Deployment `gb202-tp2`, not `gb202-tp2-dcp2`.** The card recommends the second for many users
  (22.28 million KV tokens by the card). This profile measured the first.
- **Engram tables on disk with an 8 GiB cache**, where the card uses host memory, and 32 GiB of
  cache for hosts below 320 GiB. The measured host has 62 GiB.
- **Prefix cache 4 GiB** instead of 12 GiB, for the same reason.
- **The package as a directory with `--offline`**, where the card lets the runtime download it at
  start. A replica starts without access to outside sources.
- **No volume for the runtime's home directory**, so the runtime keeps nothing between starts.
- **`--bypass-performance-check`.** The runtime asks for six NVIDIA driver settings on a host
  with two GPUs on PCIe; the host was left as it is.
- **No `--init`.** It is outside the compose subset and the start works without it.

## How we deployed it

On 2026-12-30 the question was whether DeepSeek V4.1 Flash could keep more of its experts on two
GPUs with fewer bits for each, instead of leaving 174 of 384 out as the Coder profile does. A
package that does exactly this was already published, for another runtime, so on 2026-12-31 it
was measured as it is. The download of 358.83 GiB took 1 h 53 min. The first start stopped
because the runtime wants a person to confirm the publisher's signing key; with the key's
fingerprint and the publisher named in the command it served after 17 seconds, with 11.1 million
tokens of KV cache. The graded coding benchmarks then ran for 5 h 24 min with four agents and
ended at 204 of 325 tasks, against 209 for the Coder profile, with calls two and a half to three
times as fast. Test starts afterwards showed that the runtime reads the package from a read-only
directory without any outside contact, and that it stops under Docker's default permissions: its
table reads need io_uring and locked memory. That is why the profile cannot be deployed on an
inference node yet. `compose.yaml` itself was then started with plain Docker Compose: serving
after 16.5 seconds, and 16 requests at once at 1,169 to 1,194 tok/s within the CPU and memory
limits the profile sets.

## Image

`ghcr.io/local-inference-lab/flare:0.7.5-lil-dcp`, pinned by digest: the publisher's build of
NVIDIA's Flare runtime ([`NVIDIA/hyperflare-inference`](https://github.com/NVIDIA/hyperflare-inference),
Apache 2.0), the image the package's card recommends. Nothing is patched in it. The runtime loads
only packages signed by a publisher it was told to trust: `container-files/publisher.json` is the
publisher's public key as the package's repository holds it.

## License

MIT, for DeepSeek's weights and for the requantized package: `licenses/source-0-LICENSE.txt`.
