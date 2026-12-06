<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/onprem_logo_text_white.svg">
    <img alt="onprem.ai" src="docs/onprem_logo_text_black.svg" width="320">
  </picture>
</p>

<p align="center">
  <b>Deployment catalog</b>
</p>

<p align="center">
  Deploy AI with confidence: hardware-specific, declarative AI deployment recipes, optimized
  for production performance and reliability.
</p>

<p align="center">
  Reproducible in every step: every image, weight revision and engine setting pinned,
  deployed independently or in 1 click on the <a href="https://onprem.ai">onprem.ai</a> platform.
</p>

## Layout

Each top-level directory holds the deploy profiles for one GPU, for example
`nvidia-rtx-pro-6000-blackwell/`. Each directory with an `ai-deploy.yaml` is one deploy
profile: the model, the engine and the GPUs it is qualified for, with its `compose.yaml`
and the files its containers read. `journal/` holds the dated notes of its bring-up.

## Usage

The profiles are read by the onprem.ai control plane. Add this repository under
**Configuration → Catalogs** with a branch, tag or commit, and optionally a subdirectory
such as `nvidia-rtx-pro-6000-blackwell`.

## Adding Deployment Profiles

A new profile, or a change to an existing one, is written and measured on an onprem.ai
control plane and then proposed here as a pull request. The method is described in the
guides of the [platform repository](https://github.com/onprem-ai/platform); read them
before you start:

- [Catalogs](https://github.com/onprem-ai/platform/blob/main/docs/guides/models-and-deployments/catalogs.md): a catalog is a git based collection of model deployment
  profiles, like this one. How to keep one of your own on the control plane, try changes in
  a draft, and propose a profile to an upstream repository such as this one.
- [Adding a new model](https://github.com/onprem-ai/platform/blob/main/docs/guides/models-and-deployments/adding-a-new-model.md): the research, a draft to work in, a copy
  of the closest profile as a template, the first start and the answer checks.
- [Optimizing model deployments](https://github.com/onprem-ai/platform/blob/main/docs/guides/models-and-deployments/optimizing-model-deployments.md): one engine option per
  round, measured with a short probe at a few concurrency levels; the full benchmark once
  on the winner; the journal.
- [Measuring model performance](https://github.com/onprem-ai/platform/blob/main/docs/guides/models-and-deployments/measuring-model-performance.md): the benchmark, its
  workloads and the benchmark files a profile keeps.
- [Measuring GPU memory](https://github.com/onprem-ai/platform/blob/main/docs/guides/models-and-deployments/measuring-gpu-memory.md): the measured memory values a
  profile's `ai-deploy.yaml` states.
- [Deploying models](https://github.com/onprem-ai/platform/blob/main/docs/guides/models-and-deployments/deploying-models.md): deploying the profile under test, and reading
  what its replica does.

The format of a profile is specified in [`spec/`](spec/README.md). How this catalog writes a
profile's description and README is in
[`docs/writing-profile-texts.md`](docs/writing-profile-texts.md). Coding agents find the
same pointers, and this repository's own rules, in [`AGENTS.md`](AGENTS.md).

## Attribution

Built by humans with support of agentic coding tools like OpenCode, Pi, or Claude.
