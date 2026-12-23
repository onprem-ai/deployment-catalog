# 2026-12-20: agentic office and legal benchmarks

Rented servers with four NVIDIA RTX PRO 6000 Blackwell Server Edition. This profile's compose (thinking on by
default) on two GPUs; the unpruned 1214 with the settings of `deepseek-v4-1-flash-1214-sglang-disk-engram` on four.
The benchmark harness of [onprem-ai/model-benchmarks](https://github.com/onprem-ai/model-benchmarks):
`reasoning_effort` high, temperature 1.0, top-p 0.95, the same tasks, agent and time limit per task for every
model, four agents at once (eight where the table says so). "Over the limit" counts tasks whose agent ran out
of time; a few of them still passed their tests. The per-run data: <https://www.onprem.ai/assets/domain-focused-expert-pruning/results/benchmark-runs.json>.

| Benchmark | This profile, 2 GPUs | Unpruned 1214, 4 GPUs |
|---|---|---|
| LegalBench-RAG (100) | 59.0 %, 4 over the limit, 1 h 36 min | 56.4 %, 19 over the limit, 2 h 52 min |
| LegalBench-RAG, eight agents | 58.6 %, 7 over the limit, 1 h 03 min | 53.8 %, 22 over the limit, 1 h 54 min |
| OfficeBench (100) | 23.0 %, 1 over the limit, 58 min | 21.0 %, 3 over the limit, 1 h 39 min |
| OfficeBench, eight agents | 22.0 %, 4 over the limit, 48 min | |
| SpreadsheetBench (150) | 131 solved (87.3 %), 8 over the limit, 2 h 32 min | 124 solved (82.7 %), 23 over the limit, 3 h 34 min |

The scores are within the noise of one run (about ±4 points over 100 tasks). The time is not: on half the GPUs
this profile finishes the same work in 55 to 71 % of the unpruned model's time, and fewer of its tasks run out
of time.

How the benchmark files were written: the outcome by the method's rule (reward 1 is passed, also after a
timeout); `agent_seconds` from Harbor's agent execution time; model calls and tokens from the bench app's
relay, which logs the engine's own usage report for every request of a task (`token_source: gateway`). SGLang
reports no reasoning or cached tokens apart, so those are null.

The file `benchmarks/2026-12-20-1951Z-agentbench-office.yaml` holds the four-agent OfficeBench and
SpreadsheetBench runs. LegalBench-RAG scores each task by F1, and the method has not yet fixed the bar for a
passed task line; its results stay in this entry and in the per-run data.
