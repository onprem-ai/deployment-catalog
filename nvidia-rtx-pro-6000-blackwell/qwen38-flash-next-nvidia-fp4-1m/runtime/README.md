# vllm-qwen38-flash-next: images of the Qwen3.8 Flash Next profiles, with their kernel caches baked in

Docker Hub, experimental (see the registry rules in [`../README.md`](../README.md)):

| Image | For | Layers |
|---|---|---|
| `onpremai/vllm-qwen38-flash-next:20261121-base` | no profile: the base of the two below | one layer, 7.578 GiB |
| `onpremai/vllm-qwen38-flash-next:20261121-1gpu` | the one-GPU profile `qwen38-flash-next-nvidia-fp4-1m`, and `qwen38-flash-next-nvidia-fp4-1m-disk` (same image; its start script swaps in a native-AIO PLE reader, which b12x compiles at start) | the base + one cache layer, 0.128 GiB |
| `onpremai/vllm-qwen38-flash-next:20261121-2gpu-v2` | the two-GPU profile `qwen38-flash-next-nvidia-fp4-1m-tp2` | the base + one cache layer, 0.239 GiB |

The base is the pinned image of the profiles of `onprem-ai/deployment-catalog` (`ghcr.io/local-inference-lab/vllm:release-10152026`) **without
the files this model never loads** (list in `build.sh`), copied into **one layer** (a `RUN rm` leaves the files in the layers below and the
image no smaller; the image's own `ENV`, `WORKDIR`, `ENTRYPOINT` and `CMD` are written again from the pinned image). It holds no caches.

Each profile's image adds **one layer with the kernel caches a warmed replica of that profile holds** (`/root/.cache/b12x`,
`/root/.triton/cache`, `/root/.nv/ComputeCache`). The replica starts without compiling kernels. The compose file of a profile changes in one
line: `image:`. The command, the environment and the resources do not.

A machine that runs both profiles downloads the base once: 7.578 + 0.128 + 0.239 GiB, about 7.9 GiB, instead of about 15.5 GiB for two
separately flattened images. A change to one profile's caches rebuilds and uploads one small layer.

The `-v2` in the last tag is not a version of the image. A machine that already ran an image under a tag and is then given the same tag with
a different digest kept asking for the old digest and reported "download failed"; a rebuilt image gets a fresh tag.

## What it gives

Measured on RTX PRO 6000 Blackwell Server Edition, driver 595.71.05, `iommu=pt` for two GPUs, with each profile's settings. Container start
to "Application startup complete":

| Profile | pinned image | with its caches baked in |
|---|---|---|
| one GPU (`--tensor-parallel-size 1`, `--max-num-seqs 16`, `--max-model-len 1048576`) | about 22 minutes: every start compiles the kernels | 5 min 35 s to 5.8 minutes, `0 compilations` |
| two GPUs (`--tensor-parallel-size 2`, `--max-num-seqs 32`) | not measured | 7 min 9 s, `304 cached, 0 compilations` (16 min 33 s with an empty cache for this tensor-parallel size) |

One-GPU download (compressed layers) 12.0 GiB -> 7.71 GiB; unpacked about 44 GB -> 29.6 GB; GPU memory at the peak 93.32 GiB (the profile's
card) -> 93.23 GiB: unchanged (measured on the earlier single-layer image, which holds the same files). The remaining start time is the
weights read from disk (about 1.7 minutes for 95 GB on one GPU, about 2.5 minutes on two), the engine's start and the CUDA graph capture.

## Build

The caches depend on the model's weights, the engine's settings (tensor-parallel size, `--max-num-seqs`, `--max-model-len`, the speculative
decoding settings), the engine's code and the GPU. After a change to any of them, warm again and rebuild that profile's layer. A cache that
does not match is not an error: the kernels are compiled at the start, as with the pinned image.

1. **The base, once:** `NO_CACHE=1 ./build.sh <tag>` (about 25 minutes, the only step that flattens).
2. **Warm a profile:** deploy its replica from the base image (or any image of the same engine), wait until it is ready and send the requests
   it will serve: a text request, one with an image, one with a tool call. A kernel that was never needed is not in the cache. Then
   `./export-cache.sh <the replica's container>` copies the three cache directories to `./cache/root/`.
3. **The profile's image:** `BASE=<the base image> ./build.sh <warmed tag>` builds an image holding those caches (this flattens again: about 25
   minutes), then `./add-cache-layer.sh <the base image> <warmed tag> <final tag>` builds `FROM <the base>` plus **one layer with the cache
   files of the warmed image** (about a minute). The warmed image is only a source of files; only the final image is pushed, and only its new
   layer is uploaded (0.1 to 0.2 GiB, seconds).
4. Test it (below), push it, and pin its digest in the profile.

Two things learned building it:

- **The layer holds every cache file the profile uses, not only the ones that differ from another profile's caches.** The two-GPU
  start-up reuses cache files it shares with the one-GPU profile: a layer with only the differences started in 9 min 43 s with 121
  compilations (`304 cached`), the complete layer in 7 min 9 s with none. `add-cache-layer.sh` takes an optional fourth argument for
  the image to diff against; leave it out for a complete layer.
- **Build `FROM` the local tag of the base, not its digest, until the base is pushed:** with a digest in `FROM` the builder looks the
  digest up on the registry and fails ("failed to resolve source metadata"). Pin the digests of the final images in the catalog.

Step 3 was run in this form (with scripts that held the same commands) for both profiles; `build.sh` and `add-cache-layer.sh` as committed
here have not been run end to end. A shorter way to get the files of step 3 (`docker diff` of the warmed replica against its image) is
not tried. Build on the machine that holds the pinned image; the build copies about 30 GB.

## What was removed, and why

NVIDIA PyTorch container leftovers (`/opt/pytorch`, a source tree and its docs), Nsight Systems, NVSHMEM's performance tests, manual
pages and documentation, TransformerEngine, apex's extensions, NVIDIA DALI, TensorRT and torch-TensorRT, and Intel's SYCL math library.
The list comes from a warmed one-GPU replica: none of these files was mapped or open in any of the engine's processes, and none is
something the engine's JIT needs. The two-GPU profile ran on the same list: text, image and tool-call requests answer and the log holds no
missing-library error. **Kept on purpose:** `flash_attn_2_cuda` (it is loaded), cuDNN, cuSOLVER, the CUDA compilers and the LLVM libraries
(the vision encoder may load cuDNN at the first image, and the compilers are what a kernel that is not in the cache needs).

The list is specific to this model, this engine build and this base image. For another, take it again from `/proc/<pid>/maps` of a warmed
replica.

## Test

Before an image is pushed, start it on free GPUs with the profile's command and environment (nothing else loading a model: a replica of the
one-GPU profile holds about 31 GiB of host RAM), then:

- the start reaches "Application startup complete", and the log has no `b12x compiling` line and `0 compilations`;
- a text request, a request with an image and a tool call all answer (the image test is the one that would notice a removed library);
- the peak GPU memory is the card's (`measuring-gpu-memory`): the image changes no memory use.

## Registry

Experimental, so Docker Hub (`onpremai/`). When a catalog profile of the official catalog names it for good, it moves to
`platform.registry.onprem.ai/inference/<gpu>/` as `../README.md` says, and the profile pins the new digest.
