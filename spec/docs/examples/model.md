# Model examples

These examples exercise the `model` shape with real entries from the existing catalog.
`weights` maps each download's **role** to its acquisition instructions. The role is the
name the compose file binds the download by: `main` for the served model, `draft` for a
speculative-decoding draft model, `detection` and `recognition` for an OCR pipeline's two
parts. Map keys are unique, so one role names exactly one download by construction.
`provider` is the discriminator that determines which other download fields are valid:
it names the party and protocol the weights are acquired through (`onprem-ai` is the
platform's own model storage, `huggingface` and `oci` are external). Where a repository in OnPrem AI model storage was copied from is provenance, not a
field of the format: the profile's `README.md` or a comment in the marker says it.

`format` and `quantization` are normalized properties of the primary served model. They
are deliberately not repeated inside each weights entry: this keeps catalog filtering
simple and avoids two competing declarations of the same fact. Auxiliary weights such as
a speculative draft model do not create additional catalog quantization values.

The complete, self-contained container topology is selected separately under `runtime`.

## Simple LLM: Apertus v1.5 8B

One model and one immutable revision. A single download is the `main` role.

```yaml
display:
  name: Apertus v1.5 8B
  subtitle: NVFP4
  logo: assets/logo.svg
  short_description: >-
    Mixed NVFP4, FP8, and BF16 Apertus deployment for multimodal chat.

  maturity: stable
  author: onprem-ai

model:
  creator: Swiss AI Initiative
  homepage: https://www.swiss-ai.org/apertus
  released_at: "2026-07-24"
  parameter_count: 8300000000
  architecture: dense

  license:
    expression: Apache-2.0
    name: Apache License 2.0
    url: https://huggingface.co/onprem-ai/Apertus-v1.5-8B-NVFP4/raw/ac39f47d3672b4e10be215dd47b7ace4f0c290db/LICENSE.txt
    file: licenses/model-license.txt

  format: safetensors
  quantization: nvfp4-fp8

  capabilities:
    input: [text, image]
    output: [text]
    max_context_length: 131072
    reasoning: true
    tool_use: true

  weights:
    main:
      provider: onprem-ai
      repository: onprem-ai--Apertus-v1.5-8B-NVFP4--model

  # The node downloads from OnPrem AI model storage by repository name. A
  # huggingface weight (`provider: huggingface` with repository and revision)
  # downloads from the Hugging Face hub instead:

  # weights:
  #   main:
  #     provider: huggingface
  #     repository: onprem-ai/Apertus-v1.5-8B-NVFP4
  #     revision: ac39f47d3672b4e10be215dd47b7ace4f0c290db

runtime:
  engine: vllm
  compose: compose.yaml
```

Source catalog entry:
[`apertus-v1p5-8b-nvfp4`](../../../nvidia-rtx-pro-6000-blackwell/apertus-v1p5-8b-nvfp4/ai-deploy.yaml).

## LLM with draft model: Gemma 4 31B IT with MTP

The `main` weights are the primary served model. The `draft` weights are an additional
download used for speculative decoding. The top-level `format` and `quantization`
describe the primary Gemma model, not the BF16 draft model.

```yaml
display:
  name: Gemma 4 31B IT
  subtitle: NVFP4 · MTP
  logo: assets/logo.svg
  short_description: >-
    Gemma 4 31B with NVIDIA NVFP4 weights and an MTP draft model.

  maturity: stable
  author: onprem-ai

model:
  creator: Google DeepMind
  homepage: https://deepmind.google/models/gemma/
  released_at: "2026-04-22"
  parameter_count: 31000000000
  architecture: dense

  license:
    expression: Apache-2.0
    name: Apache License 2.0
    url: https://ai.google.dev/gemma/apache_2.md.txt
    file: licenses/model-license.txt

  format: safetensors
  quantization: nvfp4
  speculative_decoding: mtp

  capabilities:
    input: [text, image]
    output: [text]
    max_context_length: 131072
    reasoning: true
    tool_use: true

  weights:
    main:
      provider: huggingface
      repository: nvidia/Gemma-4-31B-IT-NVFP4
      revision: 4135a98a9b728a548947683219633b25682223ac
      files:
        - model-00001-of-00004.safetensors
        - model-00002-of-00004.safetensors
        - model-00003-of-00004.safetensors
        - model-00004-of-00004.safetensors
        - model.safetensors.index.json
        - config.json
        - tokenizer.json
        - tokenizer_config.json
        - generation_config.json
        - hf_quant_config.json
        - processor_config.json
        - chat_template.jinja

    draft:
      provider: huggingface
      repository: google/gemma-4-31B-it-assistant
      revision: 627c5ec1458b9086b841a91e0512fd31fd2fbbf1
      files:
        - model.safetensors
        - config.json
        - tokenizer.json
        - tokenizer_config.json
        - generation_config.json

runtime:
  engine: sglang
  compose: compose.yaml
```

The complete Compose file determines where both downloads are mounted and how the draft
model is passed to SGLang. `role` is a locally meaningful binding name, not a global ID.
`model.speculative_decoding` names the speculative decoding technique the profile runs
with, for the catalog; the engine's own flags in the compose file enable it, and the
platform adds none. The presence of `draft` weights alone does not prove that the engine
uses them.

Source catalog entry:
[`gemma-4-31b-it-nvfp4-sglang-mtp`](../../../nvidia-rtx-pro-6000-blackwell/gemma-4-31b-it-nvfp4-sglang-mtp/ai-deploy.yaml).

## OCR pipeline: PP-OCRv6 Medium

A traditional OCR deployment needs separate detection and recognition weights. Both are
parts of the one served OCR model and use the same normalized format.

```yaml
display:
  name: PP-OCRv6 Medium
  logo: assets/logo.svg
  short_description: Fast text detection and recognition for document images.

  maturity: stable
  author: onprem-ai

model:
  creator: PaddlePaddle
  homepage: https://github.com/PaddlePaddle/PaddleOCR
  released_at: "2026-06-11"
  parameter_count: 34500000
  architecture: ocr-pipeline

  license:
    expression: Apache-2.0
    name: Apache License 2.0
    url: https://www.apache.org/licenses/LICENSE-2.0.txt
    file: licenses/model-license.txt

  format: paddle-static
  quantization: none

  capabilities:
    input: [image]
    output: [text]
    ocr: true          # made to read documents (format 1.2.0)

  weights:
    detection:
      provider: huggingface
      repository: PaddlePaddle/PP-OCRv6_medium_det
      revision: 8e0f56fb2ef86b461d99cfc7ac5c137738985f61
      files:
        - inference.json
        - inference.pdiparams
        - inference.yml

    recognition:
      provider: huggingface
      repository: PaddlePaddle/PP-OCRv6_medium_rec
      revision: e5a92bcbc5cc1b494628e458d267778f0704fd7c
      files:
        - inference.json
        - inference.pdiparams
        - inference.yml

runtime:
  engine: paddleocr
  compose: compose.yaml
```

The roles are intentionally concrete—`detection` and `recognition`—rather than generic
artifact names. Compose binds each download to its corresponding model directory.

Source catalog entry:
[`pp-ocrv6`](../../../nvidia-rtx-pro-6000-blackwell/pp-ocrv6/ai-deploy.yaml).

## Generative media pipeline: FLUX.2-dev NF4

FLUX demonstrates that one repository can contain several cooperating weight components:
a transformer, text encoder, and VAE. They remain one download entry because Hugging Face
versions and distributes them as one immutable repository snapshot.

```yaml
display:
  name: FLUX.2-dev
  subtitle: NF4
  logo: assets/logo.svg
  short_description: NF4-quantized FLUX.2 text-to-image generation.

  maturity: stable
  author: onprem-ai

model:
  creator: Black Forest Labs
  homepage: https://bfl.ai/models/flux-2
  released_at: "2025-04-01"
  parameter_count: 32000000000
  architecture: rectified-flow-transformer

  license:
    expression: LicenseRef-FLUX-Non-Commercial-2.1
    name: FLUX Non-Commercial License 2.1
    url: https://huggingface.co/black-forest-labs/FLUX.2-dev/blob/main/LICENSE.md
    file: licenses/model-license.txt

  format: safetensors
  quantization: bitsandbytes-nf4

  capabilities:
    input: [text]
    output: [image]

  weights:
    main:
      provider: huggingface
      repository: diffusers/FLUX.2-dev-bnb-4bit
      revision: c30ad107542e63f222f864a8de510204394fb18a
      files:
        - transformer/diffusion_pytorch_model-00001-of-00002.safetensors
        - transformer/diffusion_pytorch_model-00002-of-00002.safetensors
        - transformer/diffusion_pytorch_model.safetensors.index.json
        - transformer/config.json
        - text_encoder/model-00001-of-00004.safetensors
        - text_encoder/model-00002-of-00004.safetensors
        - text_encoder/model-00003-of-00004.safetensors
        - text_encoder/model-00004-of-00004.safetensors
        - text_encoder/model.safetensors.index.json
        - text_encoder/config.json
        - text_encoder/generation_config.json
        - vae/diffusion_pytorch_model.safetensors
        - vae/config.json
        - tokenizer/tokenizer.json
        - tokenizer/tokenizer_config.json
        - tokenizer/special_tokens_map.json
        - tokenizer/preprocessor_config.json
        - tokenizer/processor_config.json
        - tokenizer/chat_template.jinja
        - scheduler/scheduler_config.json
        - model_index.json

runtime:
  engine: diffusers
  compose: compose.yaml
```

Here `quantization: bitsandbytes-nf4` is the useful deployment-level classification: the
transformer and text encoder are NF4 while the small VAE is not quantized. The profile
should not reproduce every tensor's storage type merely to make this summary mechanically
perfect. The profile author is responsible for the normalized claim, and tooling may check it
against repository metadata where practical.

Source catalog entry:
[`flux2-dev-bnb4bit`](../../../nvidia-rtx-pro-6000-blackwell/flux2-dev-bnb4bit/ai-deploy.yaml).

## Source-specific parsing

The initial discriminated forms are intentionally small:

```yaml
weights:
  # OnPrem AI model storage: download a published repository
  main:
    provider: onprem-ai
    repository: organization--repository--model
    files: [...] # optional: only these paths of the repository

  # Hugging Face: download the complete immutable repository snapshot
  main:
    provider: huggingface
    repository: organization/repository
    revision: 40-character-commit-sha

  # Hugging Face: download only selected files
  main:
    provider: huggingface
    repository: organization/repository
    revision: 40-character-commit-sha
    files: [...]

  # OCI (defined by the format; the control plane cannot acquire it yet)
  main:
    provider: oci
    reference: registry.example.com/models/example@sha256:...
```

(The alternatives above share the role `main` only to compare them; one profile names
each role once.)

`files` has the same two meanings for every provider. Left out, every file of the
repository is downloaded; the deploy profile checker warns about it
(`model.weights-file-list`), because a list names exactly the files that reach the
inference node. Present, exactly the listed paths are downloaded; an empty list downloads
none, which the checker also warns about. A list that names files that run code (Python
modules, native libraries, scripts, pickle files) is warned about as well
(`model.weights-executable-files`). There is no other way to select files.

For `provider: huggingface`, `repository` and an immutable `revision` are required. For
`provider: onprem-ai`, `repository` is required: the published name of the repository in
OnPrem AI model storage, not a directory on the inference node. Every listed path must
be one the repository's signed `SHA256SUMS` names, and the inference node keeps that
`SHA256SUMS` and its signature unchanged beside the files. How providers work, and how to add one, is in
[`model-weight-providers.md`](https://github.com/onprem-ai/platform/blob/main/docs/architecture/model-weight-providers.md). For `provider: oci`, a
digest-pinned `reference` is required and Hugging Face fields are invalid. Future source
values add their own strict field set rather than a bag of optional provider-specific
properties.

## Resulting convention

```yaml
display:
  name: ...
  subtitle: ... # optional
  logo: ... # optional
  short_description: ...
  maturity: ...
  author: ...

hardware: ...

runtime:
  engine: ...
  compose: compose.yaml

api: ...

model:
  creator: ...
  homepage: ...
  released_at: ...
  parameter_count: ...
  active_parameter_count: ... # optional for sparse/MoE models
  architecture: ...
  license:
    expression: ...
    name: ...
    url: ...
    file: licenses/model-license.txt
  format: ...
  quantization: ...
  speculative_decoding: ... # optional
  capabilities: ...
  weights:
    <role>:
      provider: ...
      # provider-specific download fields

alternatives: ... # optional
```

Rules:

- `weights` is always a map from role to download, including when it has one entry; a
  single download is the `main` role.
- `files` is optional. Omission downloads the complete immutable source snapshot; when
  present, it is always a list, including when it has one item.
- `weights` describes acquisition only.
- `display` holds how the catalog shows the profile: `name`, `subtitle`, `logo` (an
  image file of the profile, by convention `assets/logo.svg`), `short_description` (concise
  catalog-card text), `maturity` and `author`. Optional `README.md` is the long-form
  profile page for rationale, usage, qualification summary, and known limitations; it
  cannot override structured fields.
- `display.maturity` and `display.author` describe the profile and its claims, not the
  model; the catalog view filters by them, and deployment never acts on them.
- `creator`, `homepage`, and `released_at` are optional model attribution fields.
- `parameter_count`, optional `active_parameter_count`, and `architecture` are normalized
  discovery facts, not acquisition instructions.
- `license` is an object; `expression` uses SPDX or `LicenseRef-*`, and `file` may point
  to a vendored license text.
- `capabilities` describes what this deployment exposes, not every theoretical capability
  of the upstream model. Alternatives may override it.
- The catalog's Capability filter reads only `capabilities` and the endpoints the APIs
  declare, never the name or the description: `input` names `image` or `video` (Vision)
  and `audio` (Audio); `output` names `image`, `video` or `audio` (Image Gen, Video Gen,
  Audio Gen); `tool_use` (Tools), `embedding` (Embeddings), `decisions` (Decisions) and
  `ocr` (OCR, a deployment made to read page images into text; format 1.2.0); and the
  standard endpoints `POST /v1/audio/transcriptions` (Transcription),
  `POST /v1/images/generations` (Image Gen) and `POST /v1/rerank` (Reranking).
- `format` and `quantization` occur once and classify the primary served model.
- A role is a lowercase name (`main`, `draft`, `detection`) the compose file binds the
  download by; being a map key, it is unique by construction.
- `speculative_decoding` is optional and names the technique the profile runs with
  (`mtp`, `dflash`, `dspark`, `ngram`); the engine's own flags in the compose file enable
  it.
- Container images, commands, mounts, and topology live only in the complete Compose
  file selected by `runtime.compose`.
- `compose.yaml` is the primary configuration; an alternative selects its complete
  `compose.<alternative>.yaml` file through `runtime.compose`.
