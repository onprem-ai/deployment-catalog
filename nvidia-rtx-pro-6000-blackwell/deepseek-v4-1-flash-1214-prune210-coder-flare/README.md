# DeepSeek V4.1 Flash 1214 Coder (pruned 210/384 experts, Flare, 2× RTX PRO 6000 Blackwell)

DeepSeek's [`deepseek-ai/DeepSeek-V4.1-Flash-1214`](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1214/tree/1589ebaad349c28fa53ee02584ff0b48c1728522)
with the 210 of 384 routed experts of each layer that coding work uses most, at DeepSeek's own
4 bits (MXFP4), as a package built for the Flare runtime, across two RTX PRO 6000 Blackwell GPUs.
The keep set is the one of `deepseek-v4-1-flash-1214-prune210-coder`
(`runtime/package-build/keep210-coder.json`). Thinking is on by default.

An inference node cannot run this profile yet: the package is not published yet, and the runtime
needs io_uring and locked memory, which `compose.yaml` asks for with `security_opt` and `ulimits`
and an inference node runs from the platform release that reads these two fields
(`journal/2027-01-01-built-and-measured.md`). All numbers below were measured with plain Docker
on these GPUs; the start and speed table from `compose.yaml` as it is.

## This profile

| | |
|---|---|
| GPUs | 2× RTX PRO 6000 Blackwell, 96 GB each |
| GPU memory booked, each GPU | 95 GiB |
| GPU memory at the benchmark's peak, each GPU | 97,184 MiB in nvidia-smi (94.91 GiB) |
| KV cache | 13,806,208 tokens |
| Tokens for one request | up to 1,048,576 |
| Requests at once | 16 |
| CPU | 6 cores reserved, 9 at most |
| Host memory | 18 GiB reserved, 22 GiB at most |
| Disk | 350.81 GiB of weights, read during serving (the Engram tables stay on disk) |

## The model

DeepSeek released V4.1 Flash on 2026-09-10 with open weights, retired its flagship V4-Pro for it and
[sent every V4-Pro request to it from 2026-09-14](https://www.deepseek.com/en/news/deepseek-v4-1-flash/).
The 1214 checkpoint is
[the update of 2026-12-14, focused on long-horizon, complex agent tasks](https://api-docs.deepseek.com/updates/).
In [DeepSeek's own tests](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1214) it scores
61.1 on Terminal-Bench 4.1 (1017: 39.2) and 13.1 on SWE-sweep (1017: 4.9).

Each of the model's 40 layers has 384 routed experts, and a token uses six of them. This profile
keeps the 210 of each layer that carry most of the routing of coding work, with floors for
reasoning, agentic work and tool calls. How the set was ranked:
`deepseek-v4-1-flash-1214-prune210-coder/journal/2026-12-20-keep-set.md` and
[Domain-focused expert pruning](https://www.onprem.ai/en/knowhow/domain-focused-expert-pruning/).

## The package

The Flare runtime serves a prepared, signed package, not a checkpoint. Its published recipe for
this model builds packages with all 384 experts and offers two GPUs only for experts at fewer
bits. For this profile the checkpoint was first written anew with the 210 kept experts, and the
recipe changed in four files to read the expert count from the checkpoint; the build then took
35 minutes on the two GPUs. Script, patch and build files are in `runtime/package-build/`.

## Does it fit

Each GPU, from the engine's start-up lines:

| Part | Memory |
|---|---|
| Weights, kernels and graphs loaded | 82.85 GiB |
| KV cache | 11.50 GiB |
| Everything, in nvidia-smi | 94.91 GiB |

The engine gives the KV cache all the memory the weights leave, so the GPUs are full from the
start. The same keep set on the other engine, `deepseek-v4-1-flash-1214-prune210-coder`, has
994,560 tokens of KV cache; all 384 experts at 2.35 bits on this engine,
`deepseek-v4-1-flash-1214-trellismx-2-35bpw-flare`, have 11,141,120.

The host needs 22 GiB of memory with the Engram tables on disk.

## Speed on two RTX PRO 6000 Blackwell

Measured on 2027-01-01 (`journal/2027-01-01-built-and-measured.md`); the profile has no benchmark
file yet.

| Workload | Result |
|---|---|
| One user, 3,000-token coding answers, thinking on | 302 tok/s at the median (262 to 317), first token after 0.06 s |
| 16 requests at once, 4,000-token coding answers, thinking on | 1,078 and 1,069 tok/s in all, 80 and 78 tok/s for one request |
| Four coding agents, Terminal-Bench | 110 tok/s for a call at the median |
| Four coding agents, SWE-bench polyglot | 229 tok/s for a call at the median, first token after 0.14 s |
| Four coding agents, Aider polyglot | 175 tok/s for a call at the median |

Graded coding benchmarks, four agents, reasoning effort high, on the same GPUs.

| Suite | This profile | Coder profile (same experts, SGLang) | All 384 experts at 2.35 bits, Flare |
|---|---|---|---|
| Terminal-Bench (40) | 28 | 26 | 28 |
| SWE-bench polyglot (60) | 56 | 58 | 57 |
| Aider polyglot (225) | 123 | 125 | 119 |

One run on each side: the differences are within what a second run changes. A call is 1.7 to 2.4
times as fast as on the Coder profile. The start bypasses the runtime's host check, so the speed
is what an unchanged host gives.

## Settings that differ from the recipe

The recipe is
[`docs/models/deepseek.md`](https://github.com/local-inference-lab/hyperflare-blackwell-recipes/blob/4e9beaa91ce0af0892a8ff8f0794dcf947c8d864/docs/models/deepseek.md)
of the runtime's recipes.

- **210 experts in each layer instead of 384**, so that 4-bit experts fit on two GPUs. The recipe
  is patched for it (`runtime/package-build/recipe-210-experts.patch`).
- **Engram tables on disk with an 8 GiB cache**, where the recipe uses host memory. The measured
  host has 62 GiB.
- **Prefix cache 4 GiB**, for the same reason.
- **The package as a directory with `--offline`**, where the recipe lets the runtime download it
  at start. A replica starts without access to outside sources.
- **No volume for the runtime's home directory**, so the runtime keeps nothing between starts.
- **`--bypass-performance-check`.** The runtime asks for six NVIDIA driver settings on a host
  with two GPUs on PCIe; the host was left as it is.
- **A development signing key**, accepted by its fingerprint in `compose.yaml`.

## How we deployed it

On 2026-12-31 the published 2.35-bit package of this model had shown what the Flare runtime does
on two GPUs: calls two and a half to three times as fast as the Coder profile, with all 384
experts. The question for this profile was what the same runtime does with the Coder profile's
own weights, 210 experts at 4 bits. The runtime's recipe has no such package: it asks for 384
experts and rules two GPUs out at 4 bits. So the checkpoint was written anew with the 210 kept
experts, 379 GB instead of 510 GB, and the recipe patched. The first build stopped at a second
copy of the two-GPU rule, the second at a buffer still sized for 384 experts; the third ran
through in 35 minutes. The package started in 16 seconds with 13.8 million tokens of KV cache,
answered lookups in prompts of up to 603,000 tokens, and ran the graded coding benchmarks for
six and a half hours with four agents without a failed call: 207 of 325 tasks, against 209 for the
Coder profile and 204 for the 2.35-bit package. On 2027-01-01 `compose.yaml` was started with
the published runtime image, under the seccomp filter the profile ships: serving after 16.2
seconds, 16 requests at once at about 1,070 tok/s within the limits the profile sets. An
inference node cannot run it yet: the package is not published, and the node needs the platform
release that reads the profile's `security_opt` and `ulimits`.

## Image

`ghcr.io/local-inference-lab/flare:0.8.1`, pinned by digest: the community build of NVIDIA's
Flare runtime ([`NVIDIA/hyperflare-inference`](https://github.com/NVIDIA/hyperflare-inference),
Apache 2.0), release 0.8.1. Nothing is patched in it. The runtime loads only packages signed by
a publisher it was told to trust: `container-files/publisher.json` is the public key the package
was signed with.

## License

MIT, for DeepSeek's weights: `licenses/source-0-LICENSE.txt`.
