# 2026-12-19: an agentic share in the CODER ranking

The card's keep set is ranked on single-turn coding corpora (prompt and decode) with a reasoning floor.
Agentic coding (multi-turn tool use: terminal output, file listings, error logs read back, many small
steps) routes differently, so the keep set gets an agentic share as well. In the card since the end of this day.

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
| Aider Polyglot 225 | 225 (223 with routing) | 117 |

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

## Solved and failed tasks route alike

Each task scaled to the same total, decode routing: Spearman per layer between solved and failed tasks 0.872
(Terminal-Bench), 0.981 (Aider), 0.951 (Cybench), 0.995 (ExCyTIn-Bench). The best 210 for the solved tasks keep
95.9-99.9 % (mean) of what the best 210 for the failed tasks would. A task does not fail for running through
other experts; ranking on solved tasks only is kept, but it changes little.

## Agentic work across domains

Decode routing, Spearman per layer (solved tasks, each task scaled equally):

| | Terminal-Bench | SWE-bench | Aider | Cybench | ExCyTIn | coding corpus | security corpus |
|---|---|---|---|---|---|---|---|
| Terminal-Bench | 1 | 0.79 | 0.57 | 0.90 | 0.76 | 0.71 | 0.63 |
| Aider | 0.57 | 0.58 | 1 | 0.59 | 0.50 | 0.65 | 0.66 |
| Cybench | 0.90 | 0.75 | 0.59 | 1 | 0.73 | 0.67 | 0.64 |

Terminal-Bench and Cybench (the same terminal agent, terminus-2) route more alike than either routes like its own
domain's corpus. Aider (another agent program, file edits) stands apart. Only about 8 experts per layer (1-20) are
used clearly more by all agentic benchmarks than by the single-turn corpora: agentic work shifts the whole routing
rather than calling a small group of experts.

## An agentic floor

So every keep set gets an agentic floor, like the reasoning floor: `agentic-all.pt` mixes the solved tasks of
Terminal-Bench, SWE-bench, Aider, Cybench, ExCyTIn-Bench and CyberGym, each benchmark with the same share, and
the kept mass must reach 92 % of the best possible 210 in every layer, prompt and decode. On top, a third of the
weight goes to the card's own agentic benchmarks (here Terminal-Bench, SWE-bench, Aider), two thirds to its corpus.

| Set (kept share of the best possible, mean / worst layer) | Coding prompt | Coding decode | All agentic, decode |
|---|---|---|---|
| Card's set | 95.6 / 88.5 % | 97.2 / 94.4 % | 92.1 / 86.5 % |
| One third agentic, no floor | 94.8 / 87.6 % | 97.0 / 94.3 % | 94.8 / 91.3 % |
| One third agentic, floor 92 % | 94.7 / 85.8 % | 96.8 / 92.5 % | 94.9 / 92.0 % |
| One third agentic, floor 95 % | 93.9 / 83.0 % | 96.2 / 90.5 % | 95.7 / 94.5 % |

A 95 % floor costs the corpus up to 7 points in its worst layer; 92 % costs at most 3.

| Check | Card's set | Half agentic (TB + SWE) | One third agentic | One third, floor 92 % |
|---|---|---|---|---|
| GSM8K, first 250, thinking | 96.8 % | 97.6 % | 96.0 % | 96.4 % |
| HumanEval pass@1 | 97.0 % | 96.3 % | 96.3 % | 96.3 % |
| Tool calls | 8 of 8 | 8 of 8 | 8 of 8 | 8 of 8 |
| Needle, credential wording | 12 of 12 | 9 of 12 | 10 of 12 | 10 of 12 |
| Needle, neutral wording | 8 of 12 | 5 of 12 | 8 of 12 | 7 of 12 |

The one-third share keeps the needle loss small; the half share was too much.

## The agentic benchmarks against the pruned card

Two GPUs, the keep set put in at deploy time, the bench app at 6 tasks at once, thinking off. A timeout is the
agent running out of time (scored 0).

| Keep set | Terminal-Bench (40) | SWE-bench polyglot (60) |
|---|---|---|
| Full model, 4 GPUs (the ranking run) | 26 (65 %) | 59 (98 %) |
| One third agentic, floor 92 % | 30 (75 %), 5 timeouts | 50 (83 %), 0 timeouts, 1 error |
| Card's set (no agentic share) | 29 (72 %), 5 timeouts | 39 (65 %), 2 timeouts |

Pruning costs SWE-bench most (59 of 60 on the full model); the agentic share wins back 11 of the 20 tasks lost,
Terminal-Bench is even. In-sample: the ranking used these benchmarks' solved tasks. The error is one agent exit
(`NonZeroAgentExitCodeError`), not a model failure.

**Decision (2026-12-19):** the set with one third agentic share and the 92 % agentic floor is the card's
`container-files/keep210-coder.json` (GSM8K 96.4 %, HumanEval 96.3 %, tools 8 of 8, needle 10 of 12 / 7 of 12).

## Correction (2026-12-20): the full model thought on SWE-bench, the pruned card did not

The table above does not compare like with like. The call timing the bench app stores (the first token before the
first answer text) shows which runs thought:
- The full model's bench entry has `reasoning_effort` high. mini-swe-agent passes it on, so its SWE-bench runs
  thought in 82 to 86 % of calls. terminus-2 drops it (model-benchmarks issue 7), so its Terminal-Bench runs did
  not think.
- The pruned cards' bench entries had no reasoning setting, so none of their runs thought.

So SWE-bench, full 59 against pruned 50, sets thinking against no thinking; Terminal-Bench is without thinking on
both sides. The bench app's relay now puts the model's settings into every call that lacks them.

The set of the decision is running again with thinking (`reasoning_effort` high, temperature 1.0, top-p 0.95,
the sampling of ERNIE 5.5 Flash Preview's runs): Terminal-Bench, SWE-bench, Aider. The first Terminal-Bench calls
think in 85 % of cases.

### With thinking (2026-12-20)

The decision's set, two GPUs, 6 tasks at once, `reasoning_effort` high, temperature 1.0, top-p 0.95, every call
through the fixed relay (85 to 99 % of calls thought). Next to the full model (4 GPUs, 12 at once, recording
routing statistics, so slower per request) and ERNIE 5.5 Flash Preview (12 at once):

| Run | Terminal-Bench (40) | SWE-bench polyglot (60) | Aider polyglot (225) |
|---|---|---|---|
| Pruned, thinking | 26 (65 %), 15 timeouts | 57 (95 %), 0 timeouts | 53.8 %, 11 errors |
| Pruned, no thinking | 30 (75 %), 5 timeouts | 50 (83 %), 0 timeouts | |
| Full model (thinking on SWE and Aider only) | 25 and 26 (63, 65 %), 12 to 13 timeouts | 55 and 59 (92, 98 %) | 52.0 %, 12 errors |
| ERNIE 5.5 Flash Preview (thinking) | 31 (78 %), 6 timeouts | 55 (92 %) | 42.2 %, 16 errors |

Output tokens per task and minutes per run, pruned with thinking / full / ERNIE: Terminal-Bench 39k / 11k / 21k
tokens, 86 / 43 to 52 / 50 min; SWE-bench 11k / 11k / 18k, 63 / 91 to 100 / 77 min; Aider 5.6k / 5.6k / 6.1k,
92 / 117 / 127 min.

- With thinking the pruned card matches the full model on SWE-bench and Aider (57 of 60 against 55 and 59;
  53.8 against 52.0 %) and beats ERNIE on both. So the SWE-bench loss of the first table was thinking, not
  pruning.
- Terminal-Bench gets worse with thinking: the card thinks long (39k tokens per task) and 15 of 40 tasks run
  out of time, against 5 without thinking. Terminal-Bench's time limit counts thinking time; on two GPUs at 6
  tasks at once the card is too slow for it. ERNIE thinks less per task (21k) and times out on 6.
- The Aider errors are the harness's (similar counts for every model), not the model's.

**The decision stands.** The set of the agentic floor is the card's set; for Terminal-Bench-like work with a time
limit, thinking off or a lower `reasoning_effort` is the better setting on this card.

## Next

- The tool-call floor (legal card journal 2026-12-19-ranked-on-1214.md): the set with that floor is being
  checked; if it passes, it replaces this one (and the benchmarks run again).
- GPU memory not re-measured (the 1017 figures).
