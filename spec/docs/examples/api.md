# API examples

The `api` domain describes how clients reach the deployed model through the API gateway.
It is an object: one name the model is routed by, and the APIs the model answers, each
under the key that names its kind.

```yaml
api:
  routing_model_id: qwen3.8-flash-next   # the name clients send as `model`
  openai:                                 # the OpenAI-compatible API
    container: inference                  # the compose service that answers it
    port: 8080                            # the port inside it the API gateway connects to
  anthropic:                              # the Anthropic Messages API
    container: inference
    port: 8080
  passthrough:                            # HTTP APIs forwarded as they are, by path
    - path_prefix: /{routing_model_id}/ocr
      upstream_path_prefix: /api/v2
      container: parser
      port: 9000
```

`routing_model_id` is required, and so is at least one of `openai`, `anthropic` and
`passthrough`. The JSON Schema
([`ai-deploy.schema.json`](../../schemas/ai-deploy-profiles/v1.1.0/ai-deploy.schema.json),
`$defs` `api`, `apiOpenai`, `apiAnthropic`, `apiPassthrough`) is the one definition of
every field.

`routing_model_id` is a name for routing only: the `model` value of an OpenAI or
Anthropic request, and the `{routing_model_id}` in a passthrough `path_prefix`. It is
neither the weights' name nor the model's official name, and it does not have to match
either.

Use the plain model name, the same in every profile of that model: `mistral-5-nano`. A
client asks for a model and does not choose how it is served, so the name never says the
quantization, the bits for a weight, the engine, the GPU or the number of GPUs; the
profile's directory name and `display.subtitle` say that. A suffix is right where the model
itself answers differently: a variant made for a field (`-coder`, `-legal`) or a fine-tune
(`-facts`).

`container` and `port` name what answers the API: `container` is the name of a service
in the profile's compose file (under `services:`), and `port` is a port inside that
container, one the service lists in `expose`, that the API gateway connects to. Every API
needs both. An `engine_events` entry names its `container` and `port` the same way: the
port the platform reads the event stream from, which clients never reach.

`openapi` points to the machine-readable contract. `endpoints` is optional. For `openai`
and `anthropic`, its omission means the API's standard endpoints; for a passthrough API,
its omission means the supported subset is not declared. It never means that the
deployment supports the entire OpenAPI document.

## OpenAI chat and responses

```yaml
api:
  routing_model_id: gemma-4-31b-it
  openai:
    container: inference
    port: 8080
    openapi: https://raw.githubusercontent.com/openai/openai-openapi/38170fdddbb6a1813eae6c6587ee17cf2987185b/openapi.yaml
    endpoints:
      - POST /v1/chat/completions
      - POST /v1/responses
      - GET /v1/models
```

OpenAI publishes its API as an official OpenAPI 3.1 document. The commit embedded in the
URL makes this reference immutable, so a separate revision field is unnecessary.

Sources:

- [OpenAI OpenAPI repository](https://github.com/openai/openai-openapi)
- [OpenAI OpenAPI JSON](https://raw.githubusercontent.com/openai/openai-openapi/main/openapi.json)

## OpenAI and Anthropic APIs together

Some engines answer both the OpenAI-compatible and the Anthropic Messages API. Clients
name the model by the same `routing_model_id` on both:

```yaml
api:
  routing_model_id: gemma-4-31b-it
  openai:
    container: inference
    port: 8080
    openapi: https://raw.githubusercontent.com/openai/openai-openapi/38170fdddbb6a1813eae6c6587ee17cf2987185b/openapi.yaml
    endpoints:
      - POST /v1/chat/completions
      - POST /v1/responses
      - GET /v1/models
  anthropic:
    container: inference
    port: 8080
    openapi: api/anthropic-messages.yaml
    endpoints:
      - POST /v1/messages
```

Anthropic documents `POST /v1/messages` and versions its API through the
`anthropic-version` header, but does not currently publish its internal OpenAPI document
in an official public repository. `api/anthropic-messages.yaml` is therefore a bounded,
publisher-maintained description of the supported contract. Its provenance must not imply
that Anthropic published or endorsed it.

Source: [Anthropic Messages API](https://platform.claude.com/docs/en/api/messages).

## OpenAI embeddings

```yaml
api:
  routing_model_id: nomic-embed-v2
  openai:
    container: inference
    port: 8080
    openapi: https://raw.githubusercontent.com/openai/openai-openapi/38170fdddbb6a1813eae6c6587ee17cf2987185b/openapi.yaml
    endpoints:
      - POST /v1/embeddings
      - GET /v1/models
```

This states the externally reachable API only. Embedding dimensions, accepted
modalities, and similar model behavior belong in a later capability/limits design, not
in endpoint strings.

Catalog example:
[`nomic-embed-v2-moe-q8`](../../../nvidia-rtx-pro-6000-blackwell/nomic-embed-v2-moe-q8/ai-deploy.yaml).

## OpenAI decisions

```yaml
api:
  routing_model_id: jev-27b-vl
  openai:
    container: inference
    port: 8080
    openapi: https://raw.githubusercontent.com/openai/openai-openapi/38170fdddbb6a1813eae6c6587ee17cf2987185b/openapi.yaml
    endpoints:
      - POST /v1/chat/completions
      - POST /v1/decisions
      - GET /v1/models
model:
  capabilities:
    decisions: true
```

A model that answers typed decisions (a question about some input, answered with a
probability for every answer) declares the capability and the endpoint together; the
deploy profile checker reports one without the other as an error (`marker.decisions`). How the model answers them is the profile's own:
the JEV cards ship their publisher's calibration and the code that applies it as
container files, loaded by vLLM's `--middleware`, and the format names neither (see "Generic fields only"
in [`format.md`](../format.md#generic-fields-only)).

The API is OpenAI's Decisions API as its SDKs call it (`client.decisions.create`): a
`model`, an `input` (a string, or user messages with text and inline images) and typed
`questions` (`predicate` for yes or no, `choice` with its values, `score` with labelled
levels); the answer carries one entry per question with the probability of every value
or level. We answer that published shape rather than a model publisher's own, because
the platform already follows the OpenAI conventions for chat, embeddings and messages,
the official SDKs call it unchanged, and its names (`predicate`, `score`, each
probability paired with its value) read correctly without the model's documentation.

The JEV cards' middleware (`container-files/decisions_middleware.py`, with the
publisher's decision head and calibration in `container-files/decision-head.json`)
answers `POST /v1/decisions` by sending one request per question to the same vLLM
server's decision module, in parallel, and passes every other request to vLLM
untouched. A `choice` has at most 16 values, the labels the decision head scores; a
`score` has 2 to 6 levels, asked as the first points of the model's 0 to 5 scale with
the probabilities renormalized over them; more of either is refused with the reason.
The request stores and changes nothing, so it is safe to retry. The API gateway routes
`/v1/decisions` by the `model` in its body like every other `/v1` path, and holds no
decision arithmetic: that arithmetic is one model's, and the gateway serves every
model.

A profile that declares `decisions` gets a second smoke test, `default:decisions` (the
Status page's "Decisions API"): one fixed yes or no question whose answer is not in
doubt, passing when the answer carries a probability of yes of at least 0.9; a 2xx
answer below that, or not shaped as a predicate answer, fails with `wrong_decision`. The main API's check stays the availability
check. The playground offers a Chat / Decisions switch for such a model: the decision
panel asks one question (yes or no, choice or score) about text and attached images,
draws a bar per value with its probability, and shows the raw request and response.

Catalog example:
[`jev-27b-vl`](../../../nvidia-rtx-pro-6000-blackwell/jev-27b-vl/ai-deploy.yaml).

## A passthrough API: OCR

An HTTP API that is neither OpenAI's nor Anthropic's is a passthrough API. The API
gateway forwards its requests as they are (any method, any body), routed by their path
rather than by a `model` field, and checks the API gateway key as on every other path:

```yaml
api:
  routing_model_id: pp-ocrv6
  passthrough:
    - path_prefix: /{routing_model_id}
      container: inference
      port: 8080
      openapi: api/ocr.yaml
      endpoints:
        - POST /ocr
```

A client calls `POST /pp-ocrv6/ocr`. The API gateway matches `path_prefix` by whole path
segments, removes it, and forwards `/ocr` to the container. `{routing_model_id}` is the
only variable a `path_prefix` takes; it is filled in with the name the model is deployed
under, so two deployments of one profile under two names answer on two paths. A literal
`path_prefix` (`/ocr`) is allowed; the checker warns that every deployment of the profile
then asks for the same URL (rule `api.passthrough-path-variable`).

`endpoints` of a passthrough API are relative to `path_prefix`, as the client sends them
after it. `upstream_path_prefix` puts a prefix in place of the removed one: with
`upstream_path_prefix: /api/v2`, a client's `/pp-ocrv6/ocr` reaches the container as
`/api/v2/ocr`. Left out, it is `/`.

The `openapi` path is relative to the profile root and fixed by the Git source revision.
API files live under the reserved `api/` directory and have no semantics unless the
marker explicitly references them.

Catalog example:
[`pp-ocrv6`](../../../nvidia-rtx-pro-6000-blackwell/pp-ocrv6/ai-deploy.yaml).

## A passthrough API with an OpenAI-shaped body

An engine whose endpoint looks like an OpenAI one but that does not route by `model` is
a passthrough API too:

```yaml
api:
  routing_model_id: flux2-dev
  passthrough:
    - path_prefix: /{routing_model_id}
      container: inference
      port: 8000
      openapi: api/v1-images-generations.yaml
      endpoints:
        - POST /v1/images/generations
```

A client calls `POST /flux2-dev/v1/images/generations`. Compatibility may still be
narrower than the endpoint's full upstream schema: the FLUX.2 runtime supports
`response_format: b64_json` but not `url`. Endpoint declaration is therefore coarse
discovery information, while conformance evidence records the tested request shapes and
limitations.

Catalog examples:
[`flux2-dev-bnb4bit`](../../../nvidia-rtx-pro-6000-blackwell/flux2-dev-bnb4bit/ai-deploy.yaml),
[`cohere-transcribe-03-2026`](../../../nvidia-rtx-pro-6000-blackwell/cohere-transcribe-03-2026/ai-deploy.yaml).

## The smoke test

Every API may declare a `smoke_test`: the request the control plane sends through the
API gateway to check that the model serves. The control plane checks one API, the main
one: the first of `openai`, `anthropic`, and then each passthrough API in its order.
Without a declared `smoke_test`, the OpenAI and Anthropic APIs get a default one-token
completion. An OpenAI API that declares `POST /v1/embeddings` and not
`POST /v1/chat/completions` (an embedding model) gets a default embedding of one short
text instead, and passes when the answer carries a vector at `data[0].embedding`. A
passthrough API without a `smoke_test` is not checked. A declared smoke test of the
OpenAI or Anthropic API targets the first of `/v1/chat/completions`, `/v1/messages` and
`/v1/embeddings` the API declares. A passthrough API's smoke test targets its one
declared endpoint under its `path_prefix`, with the routing model id filled in.

The request sends exactly one of `body`, a JSON object, or `multipart`, a
multipart/form-data form; `headers` is optional and empty when left out. The status the
answer must have is `expect.status`.

```yaml
smoke_test:
  request:
    multipart:
      - name: file                  # the form field name
        file: smoke-test/hello.wav  # a file of the profile, sent as the part's content
        content_type: audio/wav
      - name: language
        value: en                   # a text field
  expect:
    status: 200
```

- A part has a `name` and exactly one of `value` (a text field) or `file` (a plain path
  relative to the profile directory: no leading `/`, no `..`, no `//`, no trailing `/`,
  no control characters). `content_type` is allowed only with `file`; left out, the
  file is sent as `application/octet-stream`.
- The parts are sent in their order. A file part's filename is the base name of `file`
  (`hello.wav`).
- The file comes from the profile as the control plane stores it, never from the
  model's container, and it is never sent to the inference node. It is at most 1 MiB:
  the import and the deploy profile checker refuse a file that is missing or larger.
- With `multipart`, `headers` must not contain `Content-Type` in any case: the platform
  sets it, with the form's boundary.
- The model name is added to a JSON `body` of the OpenAI and Anthropic APIs when the
  body has none; a multipart form is sent as the profile declares it.

`multipart` is a generic field: multipart/form-data (RFC 7578) is the HTTP form
encoding that OpenAI's audio transcriptions and translations and its image edits take,
and many other upload APIs too. Catalog example:
[`cohere-transcribe-03-2026`](../../../nvidia-rtx-pro-6000-blackwell/cohere-transcribe-03-2026/ai-deploy.yaml).

## Directory convention

```text
profile-root/
├── ai-deploy.yaml
├── compose.yaml
└── api/
    ├── openapi.yaml
    └── anthropic-messages.yaml
```

Allow `.yaml`, `.yml`, and `.json`. YAML is preferred for human review. The directory
name is `api`, not `openapi`, so it remains useful if another machine-readable API
contract format is needed later.

## Rules

- `api.routing_model_id` is required: the routing name clients send, not profile
  identity, and not the weights' or the model's official name.
- A suffix in `api.routing_model_id` names a variant for a field or a fine-tune, never a
  quantization, an engine, a GPU or a number of GPUs.
- `api` declares at least one of `openai`, `anthropic` and `passthrough`.
- `openai` and `anthropic` each appear once; a model answers each of them on one
  container and port.
- `passthrough` is a non-empty list; each item needs `path_prefix`, `container` and
  `port`, and two path prefixes of one profile never overlap.
- A `path_prefix` never starts with one of the API gateway's own first segments (`v1`,
  `_debug`, `healthz`).
- `openapi` is optional and is either a safe profile-relative path under `api/` or an
  immutable HTTPS URL. Mutable branch URLs such as `/main/openapi.yaml` are invalid for a
  validated profile.
- A local OpenAPI document is fixed by the profile's Git source revision.
- `endpoints` is an optional list of exact `METHOD /path` strings.
- An explicit endpoint list supports discovery but does not by itself prove complete
  conformance with every request and response feature at that endpoint.
- The API is the externally reachable interface. Whether the engine provides it natively
  or the API gateway translates it does not change the declaration.
- Internal health, metrics, and sidecar endpoints are not listed here.
