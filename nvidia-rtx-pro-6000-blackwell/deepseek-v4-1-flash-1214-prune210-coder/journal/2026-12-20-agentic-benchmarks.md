# 2026-12-20: agentic coding benchmarks

Rented servers with four NVIDIA RTX PRO 6000 Blackwell Server Edition. This profile's compose (thinking on by
default) on two GPUs; the unpruned 1214 with the settings of `deepseek-v4-1-flash-1214-sglang-disk-engram` on four.
The benchmark harness of [onprem-ai/model-benchmarks](https://github.com/onprem-ai/model-benchmarks):
`reasoning_effort` high, temperature 1.0, top-p 0.95, the same tasks, agent and time limit per task for every
model, four agents at once (eight where the table says so). "Over the limit" counts tasks that ran out of time
(scored 0). The per-run data: <https://www.onprem.ai/assets/domain-focused-expert-pruning/results/benchmark-runs.json>.

| Benchmark | This profile, 2 GPUs | Unpruned 1214, 4 GPUs |
|---|---|---|
| Terminal-Bench (40) | 26 solved (65.0 %), 12 over the limit, 1 h 56 min | running |
| Terminal-Bench, eight agents | 26 solved (65.0 %), 13 over the limit, 1 h 11 min | |
| SWE-bench polyglot (60) | 58 solved (96.7 %), 0 over the limit, 1 h 28 min | 59 solved (98.3 %, an earlier run with 12 agents) |
| Aider polyglot (225) | running | 52.0 % (an earlier run with 12 agents) |

Terminal-Bench's time limit counts thinking time: for time-limited terminal work a lower `reasoning_effort`
leaves more tasks in time.
