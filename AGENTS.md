# Instructions for coding agents

This repository is the official catalog of deploy profiles ("model cards") for the
onprem.ai platform. Each directory with an `ai-deploy.yaml` is one profile.

## Before you add, change, tune or benchmark a profile

The method is not in this repository. It is in the guides of the platform repository
(https://github.com/onprem-ai/platform, folder `docs/guides/models-and-deployments/`).
Read them first, also when you are only asked to explain how a profile is made:

1. [`tuning-model-performance.md`](https://github.com/onprem-ai/platform/blob/main/docs/guides/models-and-deployments/tuning-model-performance.md):
   the research, the answer checks, the rounds with a short probe, the full benchmark,
   the journal. It applies to a new profile's first start as much as to tuning one.
2. [`catalogs.md`](https://github.com/onprem-ai/platform/blob/main/docs/guides/models-and-deployments/catalogs.md):
   catalogs without an upstream, drafts, duplicating a profile, the profile checks.
3. [`measuring-gpu-memory.md`](https://github.com/onprem-ai/platform/blob/main/docs/guides/models-and-deployments/measuring-gpu-memory.md):
   the measured memory values in `ai-deploy.yaml`.
4. [`deploying-models.md`](https://github.com/onprem-ai/platform/blob/main/docs/guides/models-and-deployments/deploying-models.md)
   and [`model-logs.md`](https://github.com/onprem-ai/platform/blob/main/docs/guides/models-and-deployments/model-logs.md):
   the deploy and the engine's start-up log.

The platform repository also holds the agent skills that run these steps against a
control plane: `optimize-model` and `measure-gpu-memory`, in
`planes/control/backend/agent-skills/`.

## The format

[`spec/README.md`](spec/README.md) specifies a profile's directory, `ai-deploy.yaml`, the
compose subset and the benchmark files. Every existing profile is a complete example;
start a new one from the closest existing profile (the same model family, engine and GPU).

## Rules of this repository

- One profile per directory, below the directory of its GPU product, for example
  `nvidia-rtx-pro-6000-blackwell/<profile>/`.
- Pin every image by digest and every weight repository by revision.
- Numbers are measured, never estimated: the memory values, the KV cache tokens and the
  benchmark files come from a run of exactly the committed `compose.yaml`.
- A benchmark file is committed as the run wrote it. Never edit its figures, and never
  replace another run's file.
- Every session writes a dated entry in the profile's `journal/`, failed attempts included.
- No names of machines, customers or people in any file.
- `display.short_description` tells the model's story (who made it, when, what it is).
  The hardware, the context length, the quantization and the engine belong in the
  subtitle and the README.
- A new profile starts with `maturity: experimental`.
