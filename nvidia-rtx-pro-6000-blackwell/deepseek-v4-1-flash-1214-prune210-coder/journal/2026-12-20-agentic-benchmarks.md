# 2026-12-20: agentic coding benchmarks

Rented servers with four NVIDIA RTX PRO 6000 Blackwell Server Edition. This profile's compose (thinking on by
default) on two GPUs; the unpruned 1214 with the settings of `deepseek-v4-1-flash-1214-sglang-disk-engram` on four.
The benchmark harness of [onprem-ai/model-benchmarks](https://github.com/onprem-ai/model-benchmarks):
`reasoning_effort` high, temperature 1.0, top-p 0.95, the same tasks, agent and time limit per task for every
model, four agents at once (eight where the table says so). "Over the limit" counts tasks whose agent ran out
of time; a few of them still passed their tests. The per-run data: <https://www.onprem.ai/assets/domain-focused-expert-pruning/results/benchmark-runs.json>.

| Benchmark | This profile, 2 GPUs | Unpruned 1214, 4 GPUs |
|---|---|---|
| Terminal-Bench (40) | 26 solved (65.0 %), 12 over the limit, 1 h 56 min | 24 solved (60.0 %), 20 over the limit, 2 h 28 min |
| Terminal-Bench, eight agents | 26 solved (65.0 %), 13 over the limit, 1 h 11 min | |
| SWE-bench polyglot (60) | 58 solved (96.7 %), 0 over the limit, 1 h 28 min | 59 solved (98.3 %, an earlier run with 12 agents) |
| Aider polyglot (225) | 125 solved (55.6 %), 0 over the limit, 2 h 17 min | 52.0 % (an earlier run with 12 agents) |

Terminal-Bench's time limit counts thinking time: for time-limited terminal work a lower `reasoning_effort`
leaves more tasks in time.

How the benchmark files were written: the outcome by the method's rule (reward 1 is passed, also after a
timeout); `agent_seconds` from Harbor's agent execution time; model calls and tokens from the bench app's
relay, which logs the engine's own usage report for every request of a task (`token_source: gateway`). SGLang
reports no reasoning or cached tokens apart, so those are null.

The file `benchmarks/2026-12-20-1815Z-agentbench-coding.yaml` holds the four-agent Terminal-Bench run,
SWE-bench polyglot and Aider. Terminal-Bench shared the replica with two stopped eight-agent runs for its first
25 minutes: up to 12 agents (`replica_agents_observed_max`). Aider's task lines carry no model calls or tokens:
Aider records none, and 222 of its 760 requests reached the relay without the task's name. Its 12 tasks
without a test result failed to compile (`compile_error`).
