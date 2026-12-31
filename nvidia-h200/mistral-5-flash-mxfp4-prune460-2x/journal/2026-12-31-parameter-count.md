# 2026-12-31 Parameter count of the pruned model

**Why:** `parameter_count` was the published model's 422.1B, although 52 of the 512 experts
of each of the 36 routed MoE sublayers are never loaded.

- Counted from the tensor shapes in the checkpoint's safetensors headers: an expert is two
  matrices of 1536 × 7168, 22.02M parameters. 36 × 52 experts are 41.22B, their router rows
  another 0.01B.
- `parameter_count` is now 380.9B, and the README names both figures.
- `active_parameter_count` stays 24.1B: a token still uses 10 routed experts and the shared
  one. `weights_disk_size_bytes` stays too: the whole checkpoint is stored, the experts are
  left out when it loads.

Nothing that runs has changed.
