# 2026-12-30 Idea: fewer bits for rarely used experts instead of leaving them out

Not built here. Written down while Mistral 5 Flash was pruned for two H200
(`nvidia-h200/mistral-5-flash-mxfp4-prune460-2x`). A published package that goes the whole way,
every expert at 2 to 4 bits and none left out, was measured against this profile on 2026-12-31:
`2026-12-31-all-experts-at-2-35-bits-measured.md`.

## The idea

This profile keeps 210 of the 384 routed experts of each layer and leaves the other 174
out. The routing statistics that chose the 210 also rank the 174. Three groups instead of
two:

- the experts that carry most of the routing weight stay at 4 bits (MXFP4), as published;
- the experts used now and then are stored at fewer bits (2 to 3);
- only the experts no corpus picked are left out.

A request then no longer meets a missing expert where a rarely used one would have been
picked; it meets one that is less precise.

## Others do it

- A community checkpoint of Mistral 5 Flash stores the experts of one layer at four
  different bit widths; the engine that loads it had to learn more than one width for each
  layer (https://github.com/turbo-tan/tqllm/issues/306).
- For NVIDIA's Flare runtime there are published packages of this very checkpoint with all 384
  experts of each layer on two RTX PRO 6000: each expert at 2, 3 or 4 bits, 2.35 bits on average,
  the widths chosen by how much an expert is routed to and how sensitive its layer is, then
  trained against the original model's outputs
  (https://huggingface.co/local-inference-lab/DeepSeek-V4.1-Flash-1214-TrellisMX-2.35bpw-FLARE;
  2.54, 2.60 and 2.65 bits exist as well). The package's card states 11.27 million tokens of KV
  cache and 325 tok/s for one user.
- The tools are public: the quantizer and its trainer
  (https://github.com/brandonmmusic-max/TrellisMX-v2), and the builder that turns a checkpoint
  into a package for that runtime, with a recipe for this model
  (https://github.com/local-inference-lab/hyperflare-blackwell-recipes/blob/main/docs/models/deepseek.md).
  The recipe accepts 384 experts in a layer and nothing else, and no rate means "left out".

## What it needs here

- **A second expert kernel.** This profile runs the experts with
  `--moe-runner-backend flashinfer_mxfp4`: one format for every expert of a layer. Experts
  at another width need a kernel for that width and a runner that sends each selected
  expert to the kernel of its group. `container-files/expert_keep.py` only drops and
  renumbers tensors before the engine sees them; it cannot change how they are computed.
- **Converted weights.** DeepSeek publishes the experts at 4 bits only. Fewer bits means
  quantizing quantized weights again, with calibration data for each expert, and rarely
  used experts see little of any corpus.
- **A measurement.** Leaving experts out is exact for every token that stays within the
  kept ones. Fewer bits add a small error each time such an expert is used. Which costs
  less on the graded coding benchmark of `journal/2026-12-20-agentic-benchmarks.md`: for all
  experts at 2.35 bits on average, about the same
  (`2026-12-31-all-experts-at-2-35-bits-measured.md`). For a mix of MXFP4 and fewer bits it
  is not known.

## How much routing weight the profile leaves out

Checked from the routing statistics of `journal/2026-12-20-keep-set.md`: the share of the
gate-weight sum of each layer that falls on the 174 experts `keep210-coder.json` leaves
out, over the 40 layers, prompt and answer tokens together.

| Routing | Left out, mean | Worst layer | Best layer | Left out by the best 210 for that corpus alone, mean |
|---|---|---|---|---|
| Coding prompts | 15.2 % | 31.6 % | 9.7 % | 8.7 % |
| Coding answers | 14.9 % | 31.3 % | 9.2 % | 8.3 % |
| Terminal-Bench | 12.6 % | 20.9 % | 6.8 % | 4.7 % |
| Aider polyglot | 11.0 % | 21.6 % | 6.2 % | 5.2 % |
| Reasoning | 13.0 % | 22.1 % | 8.1 % | 2.3 % |

About one seventh of the routing weight on coding requests goes to experts this profile
does not load, and close to a third in the worst layer. With 460 of 512 experts on Mistral
5 Flash the same share is 0.2 to 0.9 % (its journal). The idea has room here.

## What would fit in the same memory

Arithmetic, not a measurement. One expert as published (MXFP4) costs 4.25 bits for each
weight: 4 bits and one 8-bit scale for each block of 32. An expert at 3 bits then takes
0.71 of that memory and one at 2.35 bits 0.55. The memory of this profile's 210 experts
holds, with the best experts of the coding-answer routing in each group:

| MXFP4 / 3 bit / 2.35 bit | Experts kept | Memory, in published experts | Routing weight on MXFP4 | On 3 bit | On 2.35 bit | Left out, mean (worst layer) |
|---|---|---|---|---|---|---|
| 210 / 0 / 0 | 210 | 210.0 | 91.7 % | 0 % | 0 % | 8.3 % (15.5 %) |
| 150 / 0 / 108 | 258 | 209.7 | 83.4 % | 0 % | 12.4 % | 4.2 % (8.3 %) |
| 128 / 58 / 74 | 260 | 209.9 | 79.1 % | 9.7 % | 7.1 % | 4.0 % (8.1 %) |
| 128 / 0 / 148 | 276 | 209.8 | 79.1 % | 0 % | 17.8 % | 3.0 % (6.3 %) |
| 93 / 93 / 92 | 278 | 209.5 | 69.8 % | 19.0 % | 8.2 % | 2.9 % (6.1 %) |
| 100 / 0 / 198 | 298 | 209.5 | 72.0 % | 0 % | 26.1 % | 1.9 % (4.3 %) |
| 0 / 0 / 379 | 379 | 209.6 | 0 % | 0 % | 100 % | 0.0 % |

128 / 128 / 128 keeps every expert with 79.1 % of the weight on MXFP4, but needs the
memory of 289 published experts, 38 % more than two GPUs give.

The first row is the best 210 experts for coding answers alone; this profile's keep set
serves several corpora and leaves out 14.9 % of that weight. A mixed set would make the
same compromise.

Memory not spent on experts goes to the KV cache: by this profile's measured weights and
the size of the full checkpoint, one published expert less frees about 0.33 GiB on each
GPU, room for about 150,000 tokens.

## Two candidates

Both use one extra width only (2.35 bits), so one extra kernel, and both leave more than
1,000,000 tokens of KV cache (this profile: 994,560).

| | C1, the main candidate: 100 MXFP4 + 198 at 2.35 bits | C2: 128 MXFP4 + 148 at 2.35 bits |
|---|---|---|
| Experts kept of 384 | 298 | 276 |
| Routing weight on MXFP4 experts | 72.0 % | 79.1 % |
| Routing weight on 2.35-bit experts | 26.1 % | 17.8 % |
| Routing weight left out, mean (worst layer) | 1.9 % (4.3 %) | 3.0 % (6.3 %) |
| KV cache, from the rate above | about 1.07 million tokens | about 1.02 million tokens |
| Estimated error share (210 MXFP4 experts: 8.3 %) | 3.0 to 4.0 % | 3.8 to 4.5 % |

The routing shares are counted from the coding-answer statistics. The error share is an
estimate: the weight left out counts in full, and the weight on 2.35-bit experts counts with
the noise share of a weight at 2.35 bits, 4 % (Shannon's limit for bell-shaped weights,
2^(-2 x bits)) to 8 % (a plain quantizer for each weight, between 11.8 % at 2 bits and 3.5 %
at 3 bits). It sets noise in the weights equal to lost routing weight, which nothing here
has shown.

- **C1** is within half a point of the best split for every noise share from 4 to 12 %
  (the best split moves from 54 + 282 at 4 % to 106 + 188 at 12 %).
- **C2** has a third less routing weight on 2.35-bit experts and is ahead of C1 only if
  the noise share is above about 13 %.

**Next:** convert the experts of one layer to 2.35 bits and measure, without a GPU, the
error of the weights and of the layer's output on recorded inputs. That number replaces the
4 to 8 %. The measurement of 2026-12-31 lowers what a mix can still gain: with every expert
at 2.35 bits on average the graded coding results already match this profile's.
