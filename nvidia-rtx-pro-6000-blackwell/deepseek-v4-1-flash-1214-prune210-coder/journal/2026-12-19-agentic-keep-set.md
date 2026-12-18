# 2026-12-19: an agentic share in the CODER ranking

The card's keep set is ranked on single-turn coding corpora (prompt and decode) with a reasoning floor.
Agentic coding (multi-turn tool use: terminal output, file listings, error logs read back, many small
steps) routes differently, so the keep set gets an agentic share as well. Not yet in the card.

## Routing per task

The second run of the three agentic coding benchmarks counted routing per task as well as per benchmark
(the bench app's relay sends `rid=<run>:<task>:<call>`; the engine adds each request's routing to its task
when the request ends; counts per task and in total agree exactly, `smoke_tasks.py`). One request of a
Terminal-Bench task that ended after the switch to SWE-bench landed in the SWE-bench file; the statistics
take only the tasks of each file's own run.

| Benchmark | Tasks | Solved |
|---|---|---|
| Terminal-Bench 40 | 40 | 26 |
| SWE-bench polyglot 60 | 60 | 59 |
| Aider Polyglot 225 | running | |

Weighting barely matters: per token against each task scaled to the same total, Spearman per layer 0.968
(Terminal-Bench) and 0.990-0.996 (SWE-bench); solved tasks only against all tasks 0.955 (Terminal-Bench).
What matters is the kind of work: Terminal-Bench against SWE-bench 0.766, SWE-bench against the coding
corpus 0.747.

The first Aider run looped every task into the 32-minute agent timeout: Aider answers its own "Attempt to fix
lint errors?" with yes, and a lint report on a C++ header it could not clear never ended (fixed in the bench
app: auto-lint and URL detection off, as Aider's own benchmark harness runs it; onprem-ai/model-benchmarks
commit 6afb219). Its partial routing is set aside.

## A provisional set: Terminal-Bench and SWE-bench

`build_keep_set.py`: coding prompt 0.25, coding decode 0.25, and for each of Terminal-Bench and SWE-bench
prompt 0.125 and decode 0.125 (solved tasks only, each task scaled to the same total), reasoning decode at
least 95 % of the best possible in every layer. 195.5 of 210 experts per layer in common with the card's
set (579 of 8,400 swapped).

Kept mass as a share of the best possible 210 (mean / worst layer):

| Routing | Card's set | Agentic set |
|---|---|---|
| Terminal-Bench, decode | 91.0 / 86.1 % | 95.6 / 92.7 % |
| Terminal-Bench, prompt | 88.4 / 81.2 % | 94.2 / 88.6 % |
| SWE-bench, decode | 91.5 / 85.5 % | 95.4 / 92.8 % |
| SWE-bench, prompt | 90.5 / 84.6 % | 95.4 / 89.8 % |
| Coding corpus, prompt | 95.6 / 88.5 % | 93.9 / 85.5 % |
| Coding corpus, decode | 97.2 / 94.4 % | 96.1 / 93.4 % |
| Reasoning, decode | 95.0 / 95.0 % | 95.0 / 95.0 % |

Measured as a pruned card on two GPUs (same platform deployment, the keep set put in at deploy time):

| Check | Card's set | Agentic set |
|---|---|---|
| GSM8K, first 250, thinking | 96.8 % | 97.6 % |
| HumanEval pass@1 | 97.0 % | 96.3 % |
| Tool calls | 8 of 8 | 8 of 8 |
| Needle, "secret access code" wording | 12 of 12 | 9 of 12 |
| Needle, neutral wording | 8 of 12 | 5 of 12 |

The needle check puts one fact into Alpaca prose (instructions and answers) at 8k-102k tokens. With the
"secret access code" wording, the agentic set's three misses are refusals ("I can't help with that
request"). With a neutral fact (the year a library opened) both sets often answer one of the instructions in
the filler text instead of the question; the agentic set does so three times more. Same prompts for both
sets. Small numbers, but the same direction in both wordings: the experts the agentic share swaps out may
carry part of picking one fact out of a long instruction-like context.

## Next

- The final set with Aider's routing, and a lighter agentic share (one third instead of half), checked on the
  needle test above.
- The agentic benchmarks themselves on the pruned card, to see whether the coverage gain turns into solved
  tasks.
