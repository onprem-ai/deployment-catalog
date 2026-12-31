# Instructions for coding agents

This repository is the official catalog of deploy profiles ("model cards") for the
onprem.ai platform. Each directory with an `ai-deploy.yaml` is one profile.

## Before you add, change, tune or benchmark a profile

The method is not in this repository. It is in the guides of the platform repository
(https://github.com/onprem-ai/platform, folder `docs/guides/models-and-deployments/`).
Read them first, also when you are only asked to explain how a profile is made:

1. [`adding-a-new-model.md`](https://github.com/onprem-ai/platform/blob/main/docs/guides/models-and-deployments/adding-a-new-model.md):
   a model no catalog holds yet. The research, a draft to work in, a copy of the closest
   profile as a template, the first start, the answer checks.
2. [`optimizing-model-deployments.md`](https://github.com/onprem-ai/platform/blob/main/docs/guides/models-and-deployments/optimizing-model-deployments.md):
   a faster profile. One engine option per round, a short probe at a few concurrency
   levels, the full benchmark once on the winner, the journal.
3. [`measuring-model-performance.md`](https://github.com/onprem-ai/platform/blob/main/docs/guides/models-and-deployments/measuring-model-performance.md)
   and [`measuring-gpu-memory.md`](https://github.com/onprem-ai/platform/blob/main/docs/guides/models-and-deployments/measuring-gpu-memory.md):
   the benchmark and its files, and the measured memory values in `ai-deploy.yaml`.
4. [`catalogs.md`](https://github.com/onprem-ai/platform/blob/main/docs/guides/models-and-deployments/catalogs.md):
   catalogs without an upstream, drafts, the profile checks, and how a profile is
   proposed to this repository as a pull request.
5. [`deploying-models.md`](https://github.com/onprem-ai/platform/blob/main/docs/guides/models-and-deployments/deploying-models.md)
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
- **Nothing is downloaded when a model starts.** A replica starts without access to any
  outside source, so that it runs air-gapped and every start runs the same files. Everything
  it needs is stored before: in the profile's directory, in the container image, or in the
  cached file sets (what is too large for an image: weights, large data).
  Outside sources are read only when the catalog, the image or the files are pulled.
  No `pip install`, `git clone`, `curl` or other download in a `command`, an `entrypoint` or
  a script they run, also with a pinned version and a checksum, also in an experimental
  profile. When the image cannot be built or pushed, stop and say what is missing; never
  install at start instead. Do not copy this pattern from an existing profile.
- **A profile's directory stays below 1 MB, all its files together.** This catalog will hold
  many profiles, and every control plane that follows it pulls all of them. What would take a
  profile over 1 MB (an engine overlay, a package, data) is pushed as an image. This limit is
  lower than the 3 MB of the platform's guide, and it is the one that counts here.
- Pin every image by digest and every weight repository by revision.
- Numbers are measured, never estimated: the memory values, the KV cache tokens and the
  benchmark files come from a run of exactly the committed `compose.yaml`.
- A benchmark file is committed as the run wrote it. Never edit its figures, and never
  replace another run's file.
- **One full benchmark, one file, all its workloads.** The platform shows the newest file only:
  a later file with one workload hides the others. A text generation model's file holds
  `max-prefill`, `max-decode`, `mixed-load` and `coding-greedy`, from one run that names all four.
- Every session writes a dated entry in the profile's `journal/`, failed attempts included.
- No names of machines, customers or people in any file.
- `display.short_description` tells the model's story (who made it, when, what it is known
  for), with no deployment detail, and the README has fixed sections with a source for
  every fact. Read [`docs/writing-profile-texts.md`](docs/writing-profile-texts.md) before
  you write or change a description, a `released_at` or a README.
- A new profile starts with `maturity: experimental`.
- An engine has a start limit of its own, apart from the compose health check's
  `start_period`: vLLM stops after 600 s without loaded weights
  (`VLLM_ENGINE_READY_TIMEOUT_S`). A profile whose weights are larger than about 100 GiB
  sets the engine's limit to the health check's `start_period`, because a disk that
  delivers 370 MiB/s needs more than 600 s for 240 GiB.
