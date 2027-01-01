# Inference Deployment Profiles: the specification

A **deploy profile** is one tested way to run a model: the model's weights, the containers
that serve it, the hardware it was tested on, and the APIs clients reach it by. A **catalog**
is a git repository of profile directories. This folder specifies both, so that anyone can
publish a catalog of their own, and anyone can build a program that reads one.

The rest of this repository is the official catalog: every card in it is a complete
example of the format.

## What is here

| Path | What it holds |
|---|---|
| [`docs/format.md`](docs/format.md) | The format: a profile's directory, the marker file `ai-deploy.yaml`, the rules every field follows, the benchmark files. Start here. |
| [`docs/compose-subset.md`](docs/compose-subset.md) | The compose file of a profile: what runs, what is ignored, what is refused. |
| [`docs/examples/`](docs/examples/) | Each section of `ai-deploy.yaml` with examples: [`model`](docs/examples/model.md), [`hardware`](docs/examples/hardware.md), [`runtime`](docs/examples/runtime.md), [`api`](docs/examples/api.md). |
| [`seccomp/`](seccomp/) | The seccomp filter files a profile may ship for an engine that needs io_uring. |
| [`docs/versioning.md`](docs/versioning.md) | How the format changes without making a catalog's profiles unreadable to the programs that read it. |
| [`schemas/ai-deploy-profiles/`](schemas/ai-deploy-profiles/) | The JSON Schemas: the format's definition. |

## The schemas

The schema is the definition of the format; the documents explain it. Every schema is
JSON Schema draft 2020-12, and its `$id` names its path in this folder:
`https://schemas.onprem.ai/ai-deploy-profiles/v1.1.0/ai-deploy.schema.json` is
[`schemas/ai-deploy-profiles/v1.1.0/ai-deploy.schema.json`](schemas/ai-deploy-profiles/v1.1.0/ai-deploy.schema.json).
A profile names the version it is written for in its first line:

```yaml
$schema: https://schemas.onprem.ai/ai-deploy-profiles/v1.1.0/ai-deploy.schema.json
```

| Schema | Versions | Validates |
|---|---|---|
| `ai-deploy.schema.json` | `v1` (1.0.0), `v1.1.0` | a profile's `ai-deploy.yaml` |
| `benchmark.schema.json` | `v1` (1.0.0), `v1.1.0` | a text generation benchmark file in a profile's `benchmarks/` (performance) |
| `ocr-benchmark.schema.json` | `v1.0.0`, `v1.1.0` | an OCR benchmark file (performance; accuracy from a full pass) |
| `embedding-benchmark.schema.json` | `v1.0.0` | an embedding benchmark file (performance) |
| `decision-benchmark.schema.json` | `v1.0.0` | a decision benchmark file (performance; accuracy from a full pass) |
| `agentic-benchmark.schema.json` | `v1.0.0` | an agentic benchmark file (accuracy) |

A published version never changes; a change is a new version
([`docs/versioning.md`](docs/versioning.md)). The schemas carry `errorMessage` keywords with
readable messages for validators that support them (Ajv with `ajv-errors`); validators that
do not ignore them, as draft 2020-12 allows, and validate the same.

## Implementations

The onprem-ai platform (https://github.com/onprem-ai/platform) is the reference
implementation: its control plane imports catalogs, checks every profile against these
schemas and its own deploy profile checker, and deploys profiles on its inference nodes. It
ships a copy of every schema version it reads.

## License

- The JSON Schemas in [`schemas/`](schemas/) are licensed under the Apache License 2.0
  ([`LICENSE-Apache-2.0.txt`](LICENSE-Apache-2.0.txt)).
- The documents in [`docs/`](docs/) and this README are licensed under the Creative Commons
  Attribution 4.0 International license ([`LICENSE-CC-BY-4.0.txt`](LICENSE-CC-BY-4.0.txt)).

Both let anyone use, change and redistribute the specification, also commercially, and
build a catalog or a program on it. The rest of this repository is not covered by these two
licenses.
