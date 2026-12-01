# Runtime examples

The `runtime` section says how the inference node runs the profile: the inference server
inside the containers (`engine`) and the profile's Docker Compose file that runs them
(`compose`). Both are required.

## Container runtime: vLLM

```yaml
runtime:
  engine: vllm
  compose: compose.yaml
```

`engine` is the inference server inside the containers, such as `vllm` or `sglang`: the
catalog shows it, and the platform reads the server's log lines by it. The platform does
not start it; the compose file does. It is not a second copy of the Compose
configuration.

`compose` is the profile's Docker Compose file, relative to the profile directory, which
the inference node runs: `compose.yaml` or `compose.<name>.yaml`. It is authoritative for
images, commands, environment, mounts, ports, health checks, resources, and topology. A
node runs one container system, chosen when it is installed.

A multi-container pipeline still names the inference server that presents the public
service:

```yaml
runtime:
  engine: paddleocr
  compose: compose.yaml
```

Its Compose file may also contain a private vLLM sidecar. The profile does not need an
exhaustive list of every library or cooperating process merely to support catalog
filtering.

## The files the containers read

Files the engine reads at start, such as a chat template or a tool parser, live under the
profile's `container-files/` directory. The compose file mounts that directory with one
read-only bind mount and names the files through the engine's own options:

```yaml
services:
  inference:
    command:
      - --chat-template
      - /opt/profile-files/chat_template.jinja
    volumes:
      - model:/models/model:ro
      - ./container-files:/opt/profile-files:ro
```

The container path is the publisher's choice; the built-in catalog uses
`/opt/profile-files`. The files appear at the root of the mount, as a Compose bind mount
of the directory shows them. Every file under `container-files/` is sent to the inference
node with the deployment plan (each at most 1 MiB, at most 4 MiB together), so files the
containers do not use live elsewhere in the profile. The marker names none of them.

## Speculative decoding

The speculative decoding technique a profile runs with is stated under `model`, because
it describes the model for the catalog (MTP heads in its weights, a draft model, or
n-gram lookup):

```yaml
model:
  quantization: nvfp4
  speculative_decoding: mtp
```

The engine's own flags in the compose file enable it; the platform adds none.

## The engine booking and the measured GPU memory

```yaml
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

`engine_memory_booking_bytes_per_device` is the GPU memory the engine is told to use on
each GPU; the engine's own memory option is held to it. It sits under `runtime` because
it belongs to the engine. `hardware.gpu.memory_bytes_per_device` is the hardware booking:
what the replica holds, the engine's overshoot under load included.

`measured_gpu_memory_bytes_per_device` is where the memory went at the peak, while the
profile was benchmarked; every part changes with the engine's options in the compose
file. It is information only: it configures nothing, and deployment never acts on it.
The format document says why there are two bookings, what each part holds and the rules
that check them ([`format.md`](../format.md), "The two GPU memory bookings").

## Alternatives

An alternative replaces the complete runtime definition. Compose alternatives point to
complete files; Compose files are never merged:

```yaml
runtime:
  engine: vllm
  compose: compose.yaml

alternatives:
  minimal:
    runtime:
      engine: vllm
      compose: compose.minimal.yaml
```

## Runtime ownership and versioning

A profile pins its executable runtime through every image digest in its Compose file.
The exact version used for qualification belongs in the tested-system record.

## Resulting convention

```yaml
runtime:
  engine: vllm
  compose: compose.yaml
```

Rules:

- `engine` is required and uses one canonical value per inference server.
- `compose` is required and names `compose.yaml` or `compose.<name>.yaml`, relative to
  the profile directory.
- Beside them, `runtime` holds only the engine booking and the measured GPU memory
  (above); images, commands, mounts, and resources live in the Compose file.
- The platform injects downloaded model paths, ports, and GPU selection.
- Engines never download model weights.
