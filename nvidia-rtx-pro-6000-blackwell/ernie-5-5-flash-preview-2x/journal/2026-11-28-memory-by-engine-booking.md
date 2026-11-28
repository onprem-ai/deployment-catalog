# 2026-11-28 Engine sized by the engine booking; tokenizer code in the image

**Hardware:** 2 × NVIDIA RTX PRO 6000 Blackwell Server Edition (97,887 MiB each), nothing
else on the host. **Engine:** vLLM 0.32.0 with Baidu's plugin and the SM120 port "V2", image
`onpremai/vllm-ernie55:0.32.0-ba322a5-sm120v2-tok1`. Weights, KV cache (FP8) and drafter
(DSpark, 4 draft tokens) as before.

The deploy profile checker reported three warnings on the profile as merged. They were known
and left in as "expected"; that was wrong. All three are resolved: 33 rules passed, nothing
else.

## `engine.kv-cache-size-fixed` and `engine.gpu-memory-limit`

The profile fixed the KV cache with the port's `--kv-cache-memory-bytes 9680446000`, on the
port author's statement that vLLM over-allocates this model's KV cache from a share and then
faults in a long prefill. Tried here instead of repeated:

| Setting | Engine's figures | KV pool | Long prompts | Peak per GPU |
|---|---|---|---|---|
| `--kv-cache-memory-bytes 9680446000` (as merged) | no memory profile | 1,213,175 tokens | correct | 97,027 MiB |
| `--gpu-memory-utilization 0.97` (plain container) | 80.88 GiB weights and non-torch, 4.17 GiB peak activation, 1.67 GiB CUDA graphs, 7.06 GiB KV | 950,638 tokens | one 242,496-token prompt and four 186,856-token prompts at once: correct, no fault | 96,481 MiB |
| engine booking 92 GiB (platform, share 0.9687) | | 934,011 tokens | not run | |
| **engine booking 92.6 GiB** (platform, share 0.975) | the same, 7.54 GiB KV | **1,014,536 tokens** | the same prompts: correct, no fault | **97,057 MiB** |

- With a share the engine measures its own activation peak (4.17 GiB) and takes the KV cache
  from what is left; the fixed setting skipped that measurement and gave the cache 1.5 GiB
  more. No over-allocation and no fault was seen with the share.
- 92.6 GiB is as far as the booking goes: the peak is 97,057 MiB, an idle GPU has 97,251 MiB
  free. The hardware booking stays 97,152 MiB.
- The pool holds 3.38 requests of 300,000 tokens (4.04 before).

## `model.weights-executable-files`

The chat tokenizer is Python code: `tokenization_ernie.py` (`tokenizer_config.json`
`auto_map`), which imports `encoding_ernie.py` and `decoding_ernie.py`; all three are needed.

- Read in full on 2026-11-28: string, JSON and regex handling on `tokenizers` and
  `transformers`. No network, file or environment access, no subprocess, `eval` or pickle. At
  import: an optional `fastokens` import, `register_for_auto_class("AutoTokenizer")`, compiled
  regexes. `tokenization_ernie.py` (lines 36-42) passes `trust_remote_code=True` on to the
  transformers call that loads `tokenizer.json`.
- They are now part of the image: `runtime/Dockerfile` fetches them from the weights
  repository at the pinned revision, checks each by SHA-256 and puts them in
  `/opt/ernie-tokenizer`. The image is the image of 2026-11-27 plus three layers (its first 42
  layers are identical); no kernel cache is in it.
- The weights download lists no Python file. The start command links the checkpoint and the
  three files into `/tmp/model`; `--trust-remote-code` stays, because the tokenizer is still
  custom code.

## Full benchmark on the new compose file

`benchmarks/2026-11-28-2010Z-llmperfbench.yaml` (compose `01407153a78a…`), 56 minutes, no failed request at
any of 27 levels.

| Workload | 1 request | Plateau concurrency | Best |
|---|---|---|---|
| `max-prefill/1.0.0` | 3,835 prefill tok/s | 8 | 4,746 |
| `max-decode/1.1.0` | 136.8 decode tok/s | 12 | 618 |
| `mixed-load/1.1.0` | 105.9 decode tok/s | 20 | 413 |

After it: 24 of 24 known answers; thinking default, off, and `reasoning_effort` low and high
correct; two parallel tool calls and an answer from both results; a hidden code at 217,543
prompt tokens (54.9 s). No engine error in the log. Ready 11.2 minutes after the deploy (the
weights were not in the page cache).

## GPU memory

| Part | Bytes | GiB | Source |
|---|---|---|---|
| `model_weights` | 86,844,238,725 | 80.88 | the engine's "consumed memory (weights + non-torch)"; `Model loading took 79.66 GiB` |
| `kv_cache` | 8,096,013,353 | 7.54 | `Available KV cache memory: 7.54 GiB`, 1,014,536 tokens |
| `cuda_graphs` | 1,793,148,846 | 1.67 | the engine's "CUDAGraph memory" |
| `runtime_overhead` | 5,038,239,908 | 4.69 | the peak minus the parts above |
| **Peak** | 101,771,640,832 | 94.78 | 97,057 MiB, `nvidia-smi` every 30 s during the benchmark (97,025 MiB in the stress test) |

## Not done

- (Done on 2026-11-29: the image `…-tok1` is on Docker Hub; the registry answers the digest
  `compose.yaml` pins, `sha256:84d22d84…`.)
- The API gateway path was not repeated; nothing on that path changed.
- The benchmark ran with `measure_while_serving_clients`: the service had no other caller,
  but the control plane counts every ready replica as serving clients.
