# 2026-12-20: agentic office and legal benchmarks

Rented servers with four NVIDIA RTX PRO 6000 Blackwell Server Edition. This profile's compose (thinking on by
default) on two GPUs; the unpruned 1214 with the settings of `deepseek-v4-1-flash-1214-sglang-disk-engram` on four.
The benchmark harness of [onprem-ai/model-benchmarks](https://github.com/onprem-ai/model-benchmarks):
`reasoning_effort` high, temperature 1.0, top-p 0.95, the same tasks, agent and time limit per task for every
model, four agents at once (eight where the table says so). "Over the limit" counts tasks that ran out of time
(scored 0). The per-run data: <https://www.onprem.ai/assets/domain-focused-expert-pruning/results/benchmark-runs.json>.

| Benchmark | This profile, 2 GPUs | Unpruned 1214, 4 GPUs |
|---|---|---|
| LegalBench-RAG (100) | 59.0 %, 4 over the limit, 1 h 36 min | 56.4 %, 19 over the limit, 2 h 52 min |
| LegalBench-RAG, eight agents | 58.6 %, 7 over the limit, 1 h 03 min | 53.8 %, 22 over the limit, 1 h 54 min |
| OfficeBench (100) | 23.0 %, 1 over the limit, 58 min | 21.0 %, 3 over the limit, 1 h 39 min |
| OfficeBench, eight agents | 22.0 %, 4 over the limit, 48 min | |
| SpreadsheetBench (150) | running | running |

The scores are within the noise of one run (about ±4 points over 100 tasks). The time is not: on half the GPUs
this profile finishes the same work in 55 to 60 % of the unpruned model's time, and fewer of its tasks run out
of time.
