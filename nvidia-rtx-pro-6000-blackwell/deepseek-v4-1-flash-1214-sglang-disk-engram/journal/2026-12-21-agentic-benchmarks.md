# 2026-12-21: agentic coding and office benchmarks

A rented server with four NVIDIA RTX PRO 6000 Blackwell Server Edition, this profile's image, arguments and
environment. The benchmark harness of [onprem-ai/model-benchmarks](https://github.com/onprem-ai/model-benchmarks)
(its bench app, Harbor 0.27.0, terminus-2): `reasoning_effort` high, temperature 1.0, top-p 0.95, the same
tasks, agent and time limit per task as the pruned profiles `deepseek-v4-1-flash-1214-prune210-coder` and
`-legal` it is compared with, four agents at once. "Over the limit" counts tasks whose agent ran out of time;
a few of them still passed their tests.

| Benchmark | Result | Over the limit | Time |
|---|---|---|---|
| Terminal-Bench (40) | 24 solved (60.0 %) | 20 | 2 h 28 min |
| SpreadsheetBench (150) | 124 solved (82.7 %) | 23 | 3 h 34 min |
| OfficeBench (100) | 21 solved (21.0 %) | 3 | 1 h 39 min |
| LegalBench-RAG (100) | 56.4 % (mean F1 of the cited characters) | 19 | 2 h 52 min |

The benchmark files: `benchmarks/2026-12-21-0106Z-agentbench-coding.yaml` (Terminal-Bench) and
`benchmarks/2026-12-20-1946Z-agentbench-office.yaml` (SpreadsheetBench, OfficeBench). LegalBench-RAG scores
each task by F1, and the method has not yet fixed the bar for a passed task line; its result stays in this
entry and in the per-run data:
<https://www.onprem.ai/assets/domain-focused-expert-pruning/results/benchmark-runs.json>.

How the files were written: the outcome by the method's rule (reward 1 is passed, also after a timeout);
`agent_seconds` from Harbor's agent execution time; model calls and tokens from the bench app's relay, which
logs the engine's own usage report for every request of a task (`token_source: gateway`). SGLang reports no
reasoning or cached tokens apart, so those are null. Terminal-Bench shared the replica with a stopped run for
its first half hour: up to 8 agents (`replica_agents_observed_max`).
