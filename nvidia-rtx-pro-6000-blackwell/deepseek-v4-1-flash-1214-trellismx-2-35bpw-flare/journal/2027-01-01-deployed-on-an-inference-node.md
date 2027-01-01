# 2027-01-01 Deployed on an inference node

The profile as it is, deployed through a control plane on an inference node, on the two RTX PRO
6000 Blackwell and the host of `journal/2026-12-31-measured-outside-the-platform.md` (62 GiB of
host memory). Until this day a deploy was refused, because the runtime needs io_uring and locked
memory. `compose.yaml` now asks for both in the way the compose subset allows
(`spec/docs/compose-subset.md`, "More than a replica container normally has").

## What ran

- `compose.yaml` (SHA-256 `c974762e2819ad3b6bcfa0dd0a554db18b42a0432dfd5390d948cd4c3e7eca22`)
  with `container-files/seccomp-io-uring.json` (SHA-256
  `c597f3d5cf32d0bca8dd5d728ceb1e279d3953be533e87db200554ad35b2b276`, the published
  `spec/seccomp/docker-0.3.0-io-uring.json`).
- Control plane and inference node of platform 5.10.10 from a development checkout with the
  change that reads the two fields (https://github.com/onprem-ai/platform/issues/309). Docker
  29.10.2, `kernel.io_uring_disabled = 0`.
- The profile was sent whole with the check and the deploy, through the control plane's MCP
  endpoint. The node downloaded the package itself: 358.8 GiB.

## Check and deploy

| | |
|---|---|
| Profile check | 34 rules passed, no error, no warning, two hints of `compose.container-permissions` (the seccomp filter, the locked-memory limit) |
| Dry run | deployment plan format 8; the filter file is named with its size and SHA-256 |
| The same profile with one more call in the filter file | refused at the check (error) and at the deploy (422), with the address of the published files |
| Start of the engine | 17.9 s ("Startup complete") |
| KV cache | 11,141,120 tokens |
| nvidia-smi | 97,110 MiB and 97,108 MiB |
| Host memory when serving | 21.17 GiB of the 27 GiB limit |

The dry run warns that each GPU has a little less free memory than the 95 GiB the profile books
(95.6 GiB in all, 0.6 GiB counted as used by other programs). The engine took 94.83 GiB.

The container as the node created it: one security option, equal to the shipped filter file
byte for byte; the kernel reports seccomp mode 2 (filtered); locked memory without a limit; not
privileged; the image's own user.

## Answers through the inference API

With an API gateway key, as a client reaches the model:

| | |
|---|---|
| A question with a known answer | correct, with thinking, 0.12 s |
| A tool call | `get_weather` with `{"city": "Basel"}`, finish reason `tool_calls` |

## Speed through the inference API

Streamed coding answers, thinking on, the same requests as on 2026-12-31:

| Requests at once | Output of all requests | One request, median | First token, median |
|---|---|---|---|
| 1 (four answers of 3,000 tokens) | 324 tok/s (306 to 382) | 324 tok/s | 0.07 s |
| 16 (16 answers of 4,000 tokens), first round | 1,077 tok/s | 77 tok/s | 0.23 s |
| 16, second round | 1,155 tok/s | 78 tok/s | 0.25 s |

Under 16 requests the container used 5.43 cores at the median and 5.69 at the highest, and
21.2 GiB of host memory (`docker stats` every second, 58 samples).

## Where the kernel refuses io_uring

With `kernel.io_uring_disabled = 2` on the host and the replica restarted, the replica failed
after 12 seconds with "Container did not start": the message names the setting, its value and
the fix (`kernel.io_uring_disabled = 0` in `/etc/sysctl.d/90-io-uring.conf`, then
`sudo sysctl --system`, then retry the replica). No container was created. With the setting at 0
again and the replica retried, it served.

## Through the container admission control

An installed inference node reaches Docker only through the container admission control. With it
in front of Docker here, the replica was restarted: its container was created again with the same
security option and limit, and served 35 seconds after the restart. A request made by hand with
`seccomp=unconfined` was refused by it.

## What was different from an installed inference node

- **The reader group.** The runtime's image runs as its own user. An installed node gives a
  replica's container its reader group for the cached package and the container files. A
  development node has no such group, so both were made readable for other users by hand. The
  start with the reader group was not run.
- **No benchmark file.** The development control plane has no load generator image, so the
  platform's benchmark did not run. The speed above was measured with the requests of the
  earlier entry.
- **Podman** was not run with this profile. Where SELinux confines the containers, as Podman
  does on a Red Hat family system, the container policy refuses io_uring whatever the seccomp
  filter says (https://github.com/onprem-ai/platform/issues/319).

## Next

- The platform's benchmark on an installed inference node, so the profile gets its benchmark
  file.
