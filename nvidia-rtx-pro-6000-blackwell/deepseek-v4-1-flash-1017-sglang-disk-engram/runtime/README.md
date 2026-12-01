# onpremai/sglang-dsv41-disk-engram

DeepSeek V4.1 Flash 1017 on upstream SGLang with the two Engram tables (183 GiB) on local
disk instead of in RAM, for 4x RTX PRO 6000 Blackwell on hosts with little RAM (the deploy
profile books 40 GiB). Used by the deployment-catalog profile
`nvidia-rtx-pro-6000-blackwell/deepseek-v4-1-flash-1017-sglang-disk-engram`; its journal
holds the bring-up, the measurements and the reasons behind the settings.

## What is in the image

| Path | What |
|---|---|
| base | `lmsysorg/sglang@sha256:c4ca6511…` (built 2026-09-10, flashinfer 0.6.18), pinned by digest |
| `/opt/dsv41/adapter/` | disk-Engram adapter (sybil-solutions, MIT), byte-identical with soloptimizer/deepseek-v4.1-flash-4x-rtx-pro-6000@34047e42; `librow_store.so` compiled at build time |
| SGLang's `flash_mla_sm120.py` | replaced by `patches/flash_mla_sm120.py`: sybil-solutions PR #4 plus `DSV41_SM120_PREFILL_BACKEND` (`dec64` default: prefill through FlashInfer's decode kernel in 64-token slices; FlashInfer's prefill kernel gives garbage in some processes) |
| `/opt/dsv41/bin/dsv41-start` | entrypoint: builds the checkpoint view (`make_view.py`), then runs its arguments |
| `/opt/dsv41/bin/` | `warmup.py`, `warmup.sh`, `serve-args` (build only); `selftest.py`, `tcp_forward.py` (debug tools, off unless called) |
| `/opt/dsv41/licenses/` | MIT and Apache-2.0 texts, `THIRD_PARTY_NOTICES.md` |
| `/root/.triton`, `/root/.cache/…` | kernel caches from the warmup (Triton, FlashInfer autotune and JIT) |

The kernel caches fit only this setup: SM120 GPUs, TP4 + EP4, the arguments in `bin/serve-args`.
With other arguments the engine still works, but autotunes and compiles again at start.

## Why the warmed caches

Start of the profile with the upstream image (request to READY 5 min 51 s): weights 131 s,
FlashInfer autotune 84 s, CUDA graph capture 61 s, warmup request 27 s, and after READY the
first request waits 18 s for a Triton kernel compile. The caches remove the autotune and most
compile time; loading the weights and capturing the CUDA graphs stay.

## Build (GPU, on the machine with the 4 GPUs and the weights)

Undeploy the models on the 4 GPUs first. Then, as root:

```bash
cd nvidia-rtx-pro-6000-blackwell/deepseek-v4-1-flash-1017-sglang-disk-engram/runtime/
./build.sh                 # build, warm up (checked answers), commit
./build.sh --push          # the same, then push to Docker Hub and print the digest
TAG=c4ca651-20261122 ./build.sh --push
```

`build.sh` finds the weights under `/var/lib/onprem-ai/inference-node` or takes the
checkpoint directory as argument. The warmup container gets 40 GiB of memory (no extra swap),
and a watchdog kills it when the host's MemAvailable falls below 6 GiB. A wrong warmup answer
fails the build. Pushing needs `docker login` for the `onpremai` organization.

After the push, pin the digest in the deploy profile (`image: onpremai/sglang-dsv41-disk-engram:<tag>@sha256:…`).
