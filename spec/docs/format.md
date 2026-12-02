# The deploy profile format

A **deploy profile** is one tested way to run a model: the model's weights, the
containers that serve it, the hardware it was tested on, and the APIs clients reach it
by. Its formal name is *Inference Deployment Profile*. A catalog is a set of profile
directories in a git repository; the official one is this repository,
https://github.com/onprem-ai/deployment-catalog, and anyone may publish their own.

This document and the documents beside it describe the format as the onprem-ai control
plane, its reference implementation, reads it today. What the format may become is in
[`docs/proposals/ai-deploy-profiles/`](https://github.com/onprem-ai/platform-alpha/blob/main/docs/proposals/ai-deploy-profiles/README.md).

| Document | What it covers |
|---|---|
| this page | the directory, the marker file, the rules every field follows |
| [`compose-subset.md`](compose-subset.md) | the compose file: what the inference node runs, ignores and refuses |
| [`examples/model.md`](examples/model.md) | the `model` section: weights by role, licenses, capabilities |
| [`examples/hardware.md`](examples/hardware.md) | the `hardware` section: GPUs, MIG slices, CPU, host and unified memory |
| [`examples/runtime.md`](examples/runtime.md) | the `runtime` section and the files the containers read |
| [`examples/api.md`](examples/api.md) | the `api` section: OpenAI, Anthropic and passthrough APIs, the smoke test |
| the cards of this catalog, for example [`nvidia-rtx-pro-6000-blackwell/`](../../nvidia-rtx-pro-6000-blackwell/) | complete profiles |
| [`cold-reads.md`](https://github.com/onprem-ai/platform-alpha/blob/main/docs/architecture/ai-deploy-profiles/cold-reads.md) | the cold reads behind each shape of the format |
| [`versioning.md`](versioning.md) | how the format changes without making a catalog's profiles unreadable to older control planes |

## The schema is the definition

The marker names the JSON Schema it is written against in its first line, with the
format's semantic version in the ID:

```yaml
$schema: https://schemas.onprem.ai/ai-deploy-profiles/v1.1.0/ai-deploy.schema.json
```

That schema is the one definition of a valid marker. The control plane ships every
version it reads
([`v1.1.0`](../schemas/ai-deploy-profiles/v1.1.0/ai-deploy.schema.json),
and [`v1`](../schemas/ai-deploy-profiles/v1/ai-deploy.schema.json),
the ID of 1.0.0, released before the IDs carried a version) and resolves them locally,
never over the network. Every field's meaning is its `description`, every rule's
operator-facing wording is its `errorMessage`, and the value a left-out field means is
its `default`. This page does not repeat them. A control plane reads a marker of its own
major version whatever its minor version, leaving out the fields it does not know, and
refuses one of a newer major version; [`versioning.md`](versioning.md) says how the
format changes and what the checker says about a version.

## The directory

A profile is a directory with exactly one marker file: `ai-deploy.yaml` (the usual
name), `ai-deploy.yml` or `ai-deploy.json`. A directory with more than one is refused,
naming all of them. A profile is named in its catalog by its deploy profile path: its
directory's path from the repository's root, the catalog's subdirectory included, with
its slashes (`nvidia-rtx-pro-6000-blackwell/qwen38-27b-nvfp4`), the path git and its
hosting sites show for the same directory. The control plane's pages address it the same
way, with the model catalog in place of owner/repo: `/models/<catalog>/tree/<deploy
profile path>` for the profile and `/models/<catalog>/blob/<path of a file>` for one of
its files. A marker at the catalog root is refused, because it has no directory to be
listed under.

| Entry | What it holds | Sent to the inference node |
|---|---|---|
| `ai-deploy.yaml` | the marker | yes, with the deployment plan |
| `compose.yaml` | the containers (`runtime.compose`; `compose.<name>.yaml` for an alternative) | yes, rendered into the plan |
| `container-files/` | small files the containers read: chat templates, tool parsers, middleware | yes, when the compose file mounts it |
| `api/` | local OpenAPI documents an API names | no |
| `smoke-test/` | sample files a smoke test's multipart form sends, at most 1 MiB each | no |
| `licenses/` | license texts `model.license.file` names | no |
| `journal/` | dated notes of the bring-up work, including what failed; a benchmark file's `journal` names the entry of its measurement | no |
| `benchmarks/` | one file per benchmark of the profile, on one set of GPUs; see "The benchmarks" below | no |
| `runtime/` | sources of a modified runtime image (Dockerfile, patches) | no; never built by an import |
| `assets/` | files for people: the card's logo (`assets/logo.svg`), pictures the README shows | no |

Other files are kept with the profile and not read. An import never runs anything in a
profile: not a Dockerfile under `runtime/`, not a script, not a downloaded binary. A
profile names the image built from `runtime/` by its digest.

A `journal/` entry starts its filename with its date (`2026-08-23-kv-cache-sweep.md`) and
records the hardware, the commands or parameter changes, what was seen and what is next,
failed attempts included: they explain why a surprising setting exists. Redact
credentials, bearer tokens, signed URLs and license keys before committing one.

A file's path in its catalog
(`nvidia-rtx-pro-6000-blackwell/qwen38-27b-nvfp4/journal/2026-08-23-notes.md`) is at
most 864 bytes in UTF-8. The control plane stores every file of a catalog revision in
object storage under its path, and object storage takes keys of at most 1024 bytes; the
rest of the key is the catalog's place, sized for the longest catalog id and revision id,
so a path within 864 bytes fits whatever the catalog is called:

| Part of the object key | Longest | Bytes |
|---|---|---|
| `model-catalogs/` | | 15 |
| the catalog id, and `/` | 64 characters (the registry's limit) | 65 |
| `revisions/` | | 10 |
| the revision id, and `/` | `tree-` and a SHA-256 for a pushed catalog (a git commit is 40) | 70 |
| the file's path in the catalog | what remains | 864 |

The deploy profile checker reports a longer path as an error (`catalog.path-length`),
naming the file, at push (a dry run included) and in the listing; the import refuses
the revision with the same reason, whatever the source, and the catalog keeps the
revision it had. A deploy profile path is its directory's path, so it is never longer
than 864 bytes either; the columns that hold one are 1024 characters, the marker path's
length, and never the bound that bites first. With a git catalog's subdirectory, the
path counts from the subdirectory, the catalog's root.

`container-files/` is mounted by a compose service with exactly
`./container-files:<container path>:ro`. Every file under it is then sent to the
inference node with the deployment plan: each at most 1 MiB, and at most 4 MiB together;
the deploy profile checker reports a profile over either limit as an error
(`compose.container-files`), naming the file, and a deploy of it is refused, because
the control plane cannot send the files.

## The marker

```yaml
$schema: https://schemas.onprem.ai/ai-deploy-profiles/v1.1.0/ai-deploy.schema.json

display:
  name: Qwen3.8 Flash Next
  subtitle: NVFP4 · MTP · 2× GPU
  logo: assets/logo.svg
  short_description: >-
    Qwen's 176B-total, 6B-active multimodal MoE preview of the Qwen4 architecture.
  maturity: stable
  author: onprem-ai

hardware: ...

runtime:
  engine: sglang
  compose: compose.yaml

api: ...

model: ...
```

- `display`: how the catalog shows the profile: text and pictures for people, and values
  the catalog view filters by. Deployment never acts on them. `display.name` is the
  model's name, the same on every profile of that model; what sets this profile apart
  (quantization, engine, speculative decoding, context length, GPU count) goes in
  `display.subtitle`.
  - `display.logo`: the card's logo, a file of the profile (by convention
    `assets/logo.svg`), so a catalog carries its own pictures and a copied profile keeps
    its logo. An SVG, PNG or WebP image of at most 256 KiB, its type read from its bytes.
    The control plane serves it to the browser from the catalog revision it imported
    (`GET /api/v1/model-catalog/deploy-profiles/read-logo`, at the URL the listing gives
    as `display.logo_url`), with a content security policy that lets an SVG run no
    script; the inference node never receives it. A missing or unusable file is a
    checker warning (`marker.logo-file`): the card shows no logo, and the profile stays
    deployable. There is no default file: leave the field out for no logo.
  - `display.maturity`: how far this profile is tested, not how mature the model is. The
    catalog view filters by it, and the deploy profile checker's message for an image
    without a digest says that a stable profile pins every image.
  - `display.author`: who wrote this profile and stands behind it; not the model's
    creator (`model.creator`).
- `hardware`, `runtime`, `api`, `model`: one section per concern, each in its example
  document above.
- `engine_events`: event streams the platform reads from the engine (vLLM's KV cache
  events); clients never reach them.
- `runtime.engine_memory_booking_bytes_per_device` and
  `runtime.measured_gpu_memory_bytes_per_device`: the engine booking and the measured
  peak GPU memory; see "The two GPU memory bookings" below.
- `alternatives`: part of the format, and refused by this control plane until it can
  list them.

### The benchmarks

The figures of a profile are not in the marker. Each benchmark is a file of its own in
`benchmarks/`, named `<YYYY-MM-DD>-<HHMM>Z-llmperfbench.yaml` after the UTC date, hour
and minute its run started (`2026-11-08-1000Z-llmperfbench.yaml`; `Z` says the time is
UTC), so the runs of one day sort in the order they ran (a second file of the same
minute adds a short id of its own: `2026-11-08-1000Z-llmperfbench-3f9a.yaml`), written against
[`benchmark.schema.json`](../schemas/ai-deploy-profiles/v1.1.0/benchmark.schema.json)
(version 1.1.0; a file of 1.0.0, `.../v1/benchmark.schema.json`, still reads):

```yaml
$schema: https://schemas.onprem.ai/ai-deploy-profiles/v1.1.0/benchmark.schema.json
measured_on: '2026-11-08T10:00:00Z'
measured_by: onprem-ai
subject:
  hardware:
    gpu:
      product: nvidia-rtx-pro-6000-blackwell
      count: 1
  engine:
    image: vllm/vllm-openai:v0.27.1@sha256:0a51ea5b...
  compose_sha256: 3c9f0e2a...
run:
  load_generator:
    image: platform.registry.onprem.ai/platform/control-plane/load-generator:v5.3.0@sha256:919da866...
    version: v2.0.0
results:
- workload: mixed-load/1.0.0
  stop_reason: plateau
  plateau_concurrency: 64
  levels:
    concurrency:                     [1,     2,     4]
    requests:                        [20,    20,    20]
    decode_tokens_per_second:        [103.0, 203.0, 377.0]
    time_to_first_token_seconds_p50: [0.09,  0.12,  0.12]
    # ... every series of the level, one value per level
journal: journal/2026-11-08-benchmark.md
```

- `measured_on` is the UTC time the run started, written `YYYY-MM-DDTHH:MM:SSZ`, the
  same moment the file name carries to the minute (1.1.0). A file that holds only the
  day (`'2026-11-08'`, the one form 1.0.0 takes) still reads; it sorts before every run
  of that day with a time.
- `subject` is what was measured: the GPUs, the engine image, and the sha256 of the
  compose file as it was deployed. A benchmark names its own GPUs, because it may run on
  other hardware than `hardware.gpu` qualifies the profile on: that is how a profile
  records how it runs elsewhere. A benchmark on other GPUs, or after a tuning change, is
  a file added beside the others, never an edit of one.
- `results` holds one entry per workload. A workload id is a name and a semantic version
  (`mixed-load/1.0.0`); results compare when name and major version match. The load
  generator (`planes/inference/load-generator`, its `WORKLOADS.md`) defines each workload, its
  ladder, its sample and every figure; the file names only the id.
- `levels` is columnar: each series is an array with one value per level, in the order
  of `concurrency`, null where a level measured none.
- The replica benchmark (`POST /api/v1/inference-services/replicas/benchmark/start`,
  then `.../get`) answers its run as such a file (`benchmark_file`, at
  `benchmark_file_path`); commit it as it is.
- A file that does not match its schema (`benchmark.file-schema`), or whose series do
  not have one value per level (`benchmark.series-length`), is the checker's warning; the
  model deploys the same.
- A file in a benchmark format of a later release is not broken: a catalog is read by
  control planes of many releases. It is the checker's hint
  (`benchmark.file-of-a-later-release`), which says that nothing is wrong with the file
  and names the update. A newer minor version of a kind the control plane ships is read
  without the fields it does not know, so the card keeps its figures; another kind or a
  newer major version is left off the card
  ([`versioning.md`](versioning.md)).

An embedding model's benchmark (`POST /v1/embeddings`) is a file of its own kind, named
`<YYYY-MM-DD>-<HHMM>Z-embedperfbench.yaml` and written against
[`embedding-benchmark.schema.json`](../schemas/ai-deploy-profiles/v1.0.0/embedding-benchmark.schema.json)
(version 1.0.0). Its `$schema`, not its name, decides its kind. It shares `measured_on`,
`measured_by`, `subject`, `run` and `journal` with the text generation file, in name and
meaning; its results hold what an embedding model is asked:

```yaml
$schema: https://schemas.onprem.ai/ai-deploy-profiles/v1.0.0/embedding-benchmark.schema.json
measured_on: '2026-11-20T10:40:00Z'
subject: {...}
run: {...}
results:
- workload: embed-text-indexing/1.1.0    # 32 inputs of 500 tokens per request
  vector_dimensions: 1024                # what the engine answered
  stop_reason: plateau
  plateau_concurrency: 8
  levels:
    concurrency:                 [1,     2,     4]
    inputs_per_second:           [610,   1150,  1980]
    input_tokens_per_second:     [312320, 588800, 1013760]
    request_latency_seconds_p50: [0.052, 0.056, 0.065]
    # ... window_seconds, requests, requests_failed, request_latency_seconds_p90 and _p95
not_run:
- workload: embed-image-query/1.0.0
  reason: the profile's model.capabilities.input has no image
```

- Each workload id fixes every input: its modality, its length, how many go in one
  request, and the model's full vector as floats. Results compare when name and major
  version match.
- `not_run` names every workload asked for that was not measured, and why (an input
  longer than the model's context is never cut: the workload is not run).
- The replica benchmark of a profile that declares `model.capabilities.embedding` runs
  the embeddings workloads by default and answers such a file.

An OCR model's benchmark (one page image per `POST /v1/chat/completions`) is a third kind
of file, named `<YYYY-MM-DD>-<HHMM>Z-ocrperfbench.yaml` and written against
[`ocr-benchmark.schema.json`](../schemas/ai-deploy-profiles/v1.1.0/ocr-benchmark.schema.json)
(version 1.1.0; a 1.0.0 file, which has no `full_pass`, still reads). It shares the same
envelope, and its results are pages:

```yaml
$schema: https://schemas.onprem.ai/ai-deploy-profiles/v1.1.0/ocr-benchmark.schema.json
measured_on: '2026-11-20T09:12:00Z'
subject: {...}
run: {...}
results:
- workload: ocr-pages/1.1.0              # the olmOCR-Bench pages, one per request
  stop_reason: plateau
  plateau_concurrency: 128
  levels:
    concurrency:          [1,    2,    4]
    pages_per_minute:     [11.2, 22.0, 43.1]
    seconds_per_page_p50: [5.1,  5.2,  5.3]
    pages_truncated:      [0,    0,    1]
    # ... window_seconds, requests, requests_failed, seconds_per_page_p90 and _p95,
    # time_to_first_token_seconds_p50 and _p95, prompt_tokens_mean, completion_tokens_mean
  full_pass:                             # every page once, at the plateau concurrency
    concurrency: 128
    window_seconds: 186.0
    requests: 1403
    requests_failed: 0
    pages_truncated: 3
    pages_per_minute: 452.6
    accuracy:                            # as the olmOCR-Bench checker scores the page texts
      score: 0.763                       # the mean of the groups' scores
      groups:
      - {name: arxiv_math, tests: 2927, score: 0.81}
      - {name: baseline, tests: 1394, score: 0.99}
      # ... headers_footers, long_tiny_text, multi_column, old_scans, old_scans_math, table_tests
```

- `ocr-pages/1.1.0` fixes the pages (the olmOCR-Bench pages at one pinned commit,
  rendered once into page images), the request and its limits. The run reads the page
  images from a cached file set the inference node downloads once and keeps.
- A page whose answer stops at the workload's token limit counts as answered and is
  counted in `pages_truncated`.
- `full_pass` is the outcome of reading every page once after the levels, and `accuracy`
  is inside it. The official olmOCR-Bench checker scores the page texts in the same job;
  `accuracy.score` is the mean of the checker's groups (the test definition files and
  `baseline`), from 0 to 1, the score olmOCR-Bench publishes as a percentage. A run
  whose checker could not score writes the pass without `accuracy`. The earlier
  `ocr-pages/1.0.0` makes no full pass.
- A profile whose model answers a page in a format of its own may hold
  `benchmarks/ocr-answer-to-markdown.py`, a Python file that defines
  `to_markdown(answer: str) -> str`: the checker converts every page's answer with it
  before it scores. The file is found by its name; it is no field of the format, and it
  is never sent to an engine.
- A profile whose model reads a page only when it is asked in its own words may hold
  `benchmarks/ocr-prompt.txt`: the text an OCR benchmark sends after every page image.
  Like the converter, it is found by its name, it is no field of the format, and it is
  never sent to an engine.
- The replica benchmark runs it only when it is named, on a model whose
  `model.capabilities.input` lists `image`, and answers such a file.
- The catalog card shows, beside the text generation figures, the seconds one page waits
  alone (`seconds_per_page_p50` at concurrency 1), the highest `pages_per_minute`, and
  the olmOCR-Bench score of the full pass. The listing carries every OCR benchmark file
  as `ocr_benchmarks`.

A decision model's benchmark (one typed decision per `POST /v1/decisions`) is a fourth
kind of file, named `<YYYY-MM-DD>-<HHMM>Z-decisionperfbench.yaml` and written against
[`decision-benchmark.schema.json`](../schemas/ai-deploy-profiles/v1.0.0/decision-benchmark.schema.json)
(version 1.0.0). It shares the same envelope. Its results are decisions, and each
result may hold a full pass over every case with the accuracy of the answers:

```yaml
$schema: https://schemas.onprem.ai/ai-deploy-profiles/v1.0.0/decision-benchmark.schema.json
measured_on: '2026-12-02T09:12:00Z'
subject: {...}
run: {...}
results:
- workload: decide-text/1.0.1            # the text cases, one per request
  stop_reason: plateau
  plateau_concurrency: 8
  levels:
    concurrency:              [1,     2,     4,     8]
    requests:                 [200,   200,   200,   200]
    decisions_correct:        [181,   179,   183,   180]
    decisions_per_second:     [11.9,  14.2,  16.1,  17.0]
    seconds_per_decision_p50: [0.083, 0.12,  0.21,  0.34]
    # ... window_seconds, requests_failed, seconds_per_decision_p90 and _p95,
    # prompt_tokens_mean
  full_pass:                             # every case once, at the plateau concurrency
    concurrency: 8
    window_seconds: 512.4
    requests: 7516
    requests_failed: 0
    decisions_per_second: 14.67
    accuracy:
      score: 0.842                       # the share of all 7,516 cases answered correctly
      expected_calibration_error: 0.021
      groups:
      - {name: aegis2, cases: 500, score: 0.8}
      - {name: banking77-16, cases: 1000, score: 0.884}
```

- `decide-text/1.0.1` and `decide-image/1.0.1` fix the cases (built from JevBench at one
  pinned revision), their gold answers, the request and the order. The run reads the
  cases from a cached file set the inference node downloads once and keeps.
- `decisions_correct` counts a level's answers that equal their gold answer, so a level
  that answered fast and wrong shows in the file.
- `full_pass` is the outcome of sending every case once, and `accuracy` is inside it: an
  accuracy is never written without the pass it came from. A score is a share from 0 to
  1: `accuracy.score` over all cases, each group's `score` over its own. A run whose levels ended for a failed request has no `full_pass`.
- The replica benchmark runs them only when they are named, on a model whose
  `model.capabilities.decisions` is declared, and answers such a file.
- The catalog card shows, beside the text generation figures, the time one decision waits
  alone (`seconds_per_decision_p50` at concurrency 1), the highest
  `decisions_per_second`, and the accuracy score of the first workload that made a full
  pass. The listing carries every decision benchmark file as `decision_benchmarks`.

The catalog card shows the newest benchmark on the GPUs the profile is qualified on (the
newest at all when there is none): the highest tokens per second of one request alone
in any workload (1 / inter-token latency p50 at concurrency 1), the highest prefill tokens
per second at concurrency 1 in any workload, and on hover when it ran, the GPUs and
`mixed-load`'s plateau concurrency. The profile's overview page takes its rates the same
way, the highest of any workload, and names the workload each one came from. A figure the benchmark does not hold shows `N/A`. The listing carries every
benchmark file as `benchmarks`. Deployment never reads them.

### The two GPU memory bookings

```yaml
hardware:
  gpu:
    product: nvidia-rtx-pro-6000-blackwell
    count: 1
    memory_bytes_per_device: 94489280512            # hardware booking: 88 GiB
runtime:
  engine: vllm
  compose: compose.yaml
  engine_memory_booking_bytes_per_device: 90194313216   # engine booking: 84 GiB
  measured_gpu_memory_bytes_per_device:             # at the peak, while benchmarked
    model_weights: 23761906565
    cuda_graphs: 762356695
    runtime_overhead: 5599983043
    kv_cache: 62513248993
  measured_kv_cache_tokens_per_replica: 1671168
```

A replica has two amounts of GPU memory on each GPU it runs on:

- **The hardware booking**, `hardware.gpu.memory_bytes_per_device` (required): the memory
  the replica holds. Planning places a replica only on GPUs with this much free; an alert
  fires when a replica uses more, and the replica keeps running.
- **The engine booking**, `runtime.engine_memory_booking_bytes_per_device` (optional):
  the memory the engine is told to use. The deploy writes the engine's own memory
  option from it and each chosen GPU's memory (vLLM `--gpu-memory-utilization`,
  PyTorch's `per_process_memory_fraction`); left out, the option is written from the
  hardware booking. SGLang's `--mem-fraction-static` runs as written and is checked
  against the booking (`docs/architecture/gpu-memory-allocation.md`, "The flag the
  deploy writes").

Two amounts, because engines take more than they are told. Under load, activations and
buffers outside the engine's own budget add to what it holds: vLLM told 83.58 GiB was
measured at 86.3 GiB at its peak, the same with an 84 GiB and an 88 GiB hardware booking
(`docs/learnings/261109-engines-exceed-their-gpu-memory-budget.md`). The hardware booking
covers that overshoot and a margin, so it is above the engine booking.

`runtime.measured_gpu_memory_bytes_per_device` is the measurement both are checked
against: where the memory went at the peak, on a running replica of the profile as
written, while it was benchmarked. It is information only and configures nothing.

| Part | What it holds |
|---|---|
| `model_weights` | the model's weights loaded on the GPU; its share under tensor parallelism. A drafter whose layers sit in the main weights' files is counted here |
| `drafters` | every speculative-decoding drafter together whose memory can be told apart (MTP layers in files of their own, EAGLE heads, a separate draft model): its weights, its own KV cache and its buffers |
| `cuda_graphs` | the captured CUDA graphs |
| `runtime_overhead` | the activation peak, the CUDA context, the communication buffers, and what the engine took beyond its booking |
| `kv_cache` | the KV cache pool the engine allocated, Mamba and linear-attention state included |

- The parts are a fixed vocabulary, one flat level. Each is optional and a whole number
  of bytes above 0; a part the profile does not have is left out, never written as 0.
  The block is present only when something was measured.
- The parts add up to the peak, which stays at or below the hardware booking. A peak
  above it is a warning of the checker (`runtime.measured-gpu-memory-sum`), never an
  error: the deploy books `memory_bytes_per_device` either way. A GPU profile without
  the block gets a hint (`runtime.measured-gpu-memory-missing`).
- The engine booking is below the hardware booking: one at or above it leaves no room for
  the overshoot, a warning of the checker (`runtime.engine-memory-booking`).
- The headroom (the hardware booking minus the peak) and the overshoot (the peak minus
  the engine booking) are computed, never written: a stored copy would drift from the
  numbers it comes from.
- `measured_kv_cache_tokens_per_replica` is how many tokens the KV cache holds across all
  the replica's GPUs, as the engine reported it. It is stated exactly when `kv_cache` is;
  the schema refuses one without the other.
- With more than one GPU, the block holds the GPU that uses the most memory.
- A change to the compose file needs a new measurement in the same commit, with its
  benchmark file and the journal entry that says which run it was.
- How to measure it, engine by engine, is the operator guide
  `docs_content/guides/measuring-gpu-memory.md`; the DevOps agent's `measure-gpu-memory`
  skill follows it.

The marker is written as the `$schema` line, a blank line, the header (`display`), and
then each section after a blank line. YAML ignores blank
lines; the checker gives a hint where one is missing (`marker.section-spacing`).

## Rules every field follows

- A field left out and a field written as `null` mean the same thing: not set. A string
  that is present is never empty.
- A field the format version does not define is left out by the control plane and named
  by the checker (`marker.unknown-fields`); the schema itself refuses it, so an editor
  flags it. Duplicate keys are refused.
- Paths are relative to the profile directory; an absolute path or `..` is refused.
- Sizes are whole bytes, in a field whose name says so (`memory_bytes_per_device`).
- What changes a deployment is pinned: weights by an immutable revision or digest,
  images by digest in a stable profile.

## Generic fields only

A field in `ai-deploy.yaml` names a concept that exists independently of any one model:
a runtime option, an API standard, a capability many models share. What only one model
or one publisher defines (its prompt protocol, its calibration data, its own server
code) ships as files under `container-files/`, wired up through the engine's own options
in `compose.yaml`. It is never a field of the format, nor a rule the control plane
checks.

Before adding a field, name a second, unrelated model that would use it with the same
meaning. If there is none, it is a container file.

We do not add model-specific fields, because the format is shared by every catalog, and
a field that only one model uses becomes a rule every other profile must ignore and every
reader must understand.

An example: the JEV decision models answer the OpenAI Decisions API with their
publisher's decision head and calibration. The format carries what is generic about
that: `model.capabilities.decisions` (the model answers typed decisions, for overview and
filtering) and `POST /v1/decisions` among the endpoints of the profile's `api.openai`.
The calibration file and the code that applies it are the profile's own container files
(`container-files/decision-head.json`, `container-files/decisions_middleware.py`),
loaded by vLLM's own `--middleware` option; the format names neither.

A benchmark file is generic: every model that generates tokens has a prefill and a decode
throughput, measured the same way for a 27B dense model on vLLM as for a 176B
mixture-of-experts model on SGLang.

The two GPU memory bookings and the measured GPU memory are generic: every engine that
runs a model on a GPU is told an amount and holds more under load, and a 31B dense model
with MTP on vLLM and a 744B mixture-of-experts model with EAGLE on SGLang split their
memory into the same parts with the same meaning. A part a model does not have (an image
model's KV cache) is left out.

A generic field, for comparison: the smoke test's `multipart` form
(`smoke_test.request.multipart`). multipart/form-data is the HTTP form encoding every
upload API shares; Cohere Transcribe's OpenAI audio transcriptions endpoint takes it, and
so do Whisper models served by vLLM and OpenAI-compatible image edit endpoints, with the
same meaning.

## Where a profile is checked

- **Import and push:** the control plane validates the marker against its schema, the
  compose file against the subset, and the rules between them (the GPU count in both
  files, the weights roles, the container file limits). A profile that fails is listed
  as not valid, with the complete reason; it never hides its sibling profiles.
- **The deploy profile checker:** every rule, with errors, warnings and hints, each
  with its file and line. It runs at push, import, listing and deploy, and as an MCP
  operation for agents writing profiles. Nothing it finds blocks a deploy
  ([`deploy-profile-checker.md`](https://github.com/onprem-ai/platform-alpha/blob/main/docs/architecture/deploy-profile-checker.md)).
- **The inference node:** validates the deployment plan before it runs it. That is the
  safety boundary.

## Changing the format

A change to the format must keep every profile a catalog publishes readable by every
control plane that may read it; [`versioning.md`](versioning.md) says how, and why an
optional field is not enough. A field is added only when it passes "Generic fields only"
and a cold read;
[`cold-reads.md`](https://github.com/onprem-ai/platform-alpha/blob/main/docs/architecture/ai-deploy-profiles/cold-reads.md) records each one. A change lands in the schema, the strict models in
`planes/control/backend/control_plane/ai_deploy_profiles.py`, every shipped profile, and
these documents in one change.
