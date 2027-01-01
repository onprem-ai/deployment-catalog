# Seccomp filters a deploy profile may ship

A service of a deploy profile may run its container under one of the filter files in
this folder, named in its compose file as Compose names a file beside it
([compose subset](../docs/compose-subset.md#more-than-a-replica-container-normally-has)).
Copy the file into the profile's `container-files/` unchanged: the platform compares it
byte for byte.

| File | What it is | SHA-256 |
| --- | --- | --- |
| [`docker-0.3.0-io-uring.json`](docker-0.3.0-io-uring.json) | Docker's default seccomp filter (`seccomp/default.json` of [moby/profiles](https://github.com/moby/profiles) at the tag `seccomp/v0.3.0`, the one Docker Engine 29 runs containers under) with one rule appended, the last in the file, which allows `io_uring_enter`, `io_uring_register` and `io_uring_setup` | `c597f3d5cf32d0bca8dd5d728ceb1e279d3953be533e87db200554ad35b2b276` |

The files are Docker's, under the Apache License 2.0
([LICENSE-Apache-2.0.txt](../LICENSE-Apache-2.0.txt)), changed as the table says.

To see exactly what a file adds, compare it with Docker's own:

```bash
curl -sL https://raw.githubusercontent.com/moby/profiles/refs/tags/seccomp/v0.3.0/seccomp/default.json \
  | diff - docker-0.3.0-io-uring.json
```
