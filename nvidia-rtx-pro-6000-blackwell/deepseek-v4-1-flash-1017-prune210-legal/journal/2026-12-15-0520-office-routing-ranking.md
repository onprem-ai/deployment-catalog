# 2026-12-15 05:20 UTC Keep set ranked on agentic office work

**Goal:** the legal counterpart of `deepseek-v4-1-flash-1017-prune210-coder`: 210 of 384 routed experts
per layer, chosen for work on documents the model is given (contracts, spreadsheets, office files, long
reports), not for knowledge stored in the weights.

**Status:** the keep set is built and its coverage measured. The pruned model has not been started yet.
Nothing here says how well it answers.

## Method

As in the coder card (`runtime/expert-pruning/README.md` there), with two differences:

- **Domain traffic is graded agent work.** The unpruned 1017 ran the four office benchmarks of
  onprem-ai/model-benchmarks through the terminus-2 agent, one routing suite per benchmark. This
  deviates on purpose from that repository's rule that a keep set is never ranked on graded tasks:
  scores of this card on these four benchmarks are in-sample.
- **The counters were read through the platform's gateway**, as passthrough routes of a profiling card
  (`runtime/expert-pruning/profiling-card/`), instead of an SSH tunnel.

Profiling card: the official 1017 card on four GPUs, without speculative decoding, at most 16 requests, a
CUDA graph for every batch size 1 to 16, `ABL_ROUTING=1`. Rank 0's file is the statistic.

## Runs

| Suite | Tasks | Score | Prompt tokens counted, layers 0-20 / 21-39 | Generated tokens counted |
|---|---|---|---|---|
| reasoning (GSM8K train 1,000, MATH train 1,000), thinking on | 2,000 prompts, 0 errors | not graded | 215,567 / 192,424 | 702,585 |
| LegalBench-RAG | 100, 5 never started | 0.555 (average F1) | 878,340 / 156,131 | 277,626 |
| OfficeBench | 100 | 0.19 | 424,347 / 93,022 | 188,440 |
| SpreadsheetBench | 150, 1 never started | 0.773 | 650,705 / 123,217 | 367,019 |
| OfficeQA Pro | 133 | 0.429 | 3,526,307 / 377,580 | 864,452 |

The scores belong to the profiling card without thinking, on a benchmark host shared with another run.
They are not a baseline.

The keep set: `build_keep_set.py --keep 210`, prompt and generated-token mass of each office benchmark at
weight 0.125, reasoning decode mass at least 95 % of the best any 210 experts carry.

## Coverage

Share of each suite's routing mass that the kept experts carry, mean over layers / worst layer:

| Suite | This keep set | Without the floor | `keep210-coder` |
|---|---|---|---|
| LegalBench-RAG, prompt | 90.6 % / 83.9 % | 91.5 % / 84.6 % | 72.7 % / 57.3 % |
| LegalBench-RAG, generated | 92.6 % / 86.2 % | 93.4 % / 86.7 % | 79.6 % / 72.0 % |
| OfficeBench, prompt | 91.4 % / 80.9 % | 92.5 % / 83.6 % | 83.5 % / 76.6 % |
| OfficeBench, generated | 92.4 % / 85.6 % | 93.1 % / 86.4 % | 83.9 % / 78.7 % |
| SpreadsheetBench, prompt | 92.5 % / 80.9 % | 93.1 % / 82.0 % | 84.0 % / 71.7 % |
| SpreadsheetBench, generated | 92.7 % / 85.6 % | 93.0 % / 85.9 % | 87.9 % / 74.7 % |
| OfficeQA Pro, prompt | 92.6 % / 84.5 % | 93.2 % / 86.1 % | 68.2 % / 46.8 % |
| OfficeQA Pro, generated | 93.2 % / 87.0 % | 93.1 % / 86.6 % | 77.5 % / 68.1 % |
| reasoning, generated | 92.9 % / 87.7 % | 74.4 % / 60.0 % | 93.0 % / 87.6 % |

This set and `keep210-coder` share 161 of 210 experts per layer on average (147 to 180). The floor costs
about one point of office mass or less on average; without it the reasoning mass falls to the level that
broke the coder card's first keep set.

## Limits

- **The office traffic is thinking-off.** The agent dropped the reasoning setting before the request
  (https://github.com/onprem-ai/model-benchmarks/issues/7): 0 reasoning tokens in all four runs. Only the
  reasoning suite covers thinking.
- **English only**, and mostly US material.
- **Not explained:** on the office suites, layers 21 to 39 counted far fewer prompt tokens than layers 0
  to 20 (a factor of 5 to 9; about 10 % on the short reasoning prompts). The ranking is normalized per
  layer, but the upper layers' prompt ranking rests on fewer tokens, and which ones were left out is not
  known.
- **Not explained:** LegalBench-RAG's counters hold 17 % more generated tokens than its calls reported
  (277,626 against 237,296). The other three suites agree within 2 %.

## Open

- Start the card on two GPUs; measure GPU memory and KV cache tokens (left out of `ai-deploy.yaml` until
  then).
- GSM8K, tool calls, needle and the office benchmarks against the unpruned model.
- A thinking-on pass, and document traffic in other languages, as further `--stats` files.
