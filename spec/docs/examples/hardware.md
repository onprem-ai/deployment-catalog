# Hardware requirement examples

These examples show how the `hardware` section covers dedicated device
memory, unified memory, CPU–GPU hybrid inference, CPU-only inference, and TPUs. They are
shape examples, not complete profiles or claims that a particular model was qualified on
the stated allocation.

The values in a profile are **requirements for that deployment**, not a copy of every
physical specification of the product. A hardware product catalog separately records the
product's physical capacities and machine-observable identity.

Dedicated memory is colocated with the device that owns it. Memory shared by the CPU,
GPU, and other integrated processors is represented once as `memory.unified_bytes`.
Ordinary CPU memory in a system with discrete devices is `memory.host_bytes`.

## Dedicated GPU: RTX PRO 6000 Blackwell Server Edition

NVIDIA specifies one RTX PRO 6000 Blackwell Server Edition GPU with 96 GB of GDDR7
memory. This example asks for 90 GiB of allocatable GPU memory and 32 GiB of host memory;
it does not claim that the deployment may consume every physical byte.

```yaml
hardware:
  gpu:
    product: nvidia-rtx-pro-6000-blackwell-server-edition-96gb
    count: 1
    memory_bytes_per_device: 96636764160  # 90 GiB

  cpu:
    architecture: amd64

  memory:
    host_bytes: 34359738368               # 32 GiB
```

Source: [NVIDIA RTX PRO 6000 Blackwell Server Edition](https://www.nvidia.com/en-us/data-center/rtx-pro-6000-blackwell-server-edition/).

A GPU requirement may add minimum versions the deploy checks on the inference node, on
top of the product. Each is a quoted string (YAML would read an unquoted `12.10` as the
number 12.1); an inference node below one still deploys, with a warning that says what
differs. The GPU's CUDA compute capability is not among them: it is a fact of the product
in the hardware catalog, and an architecture name rather than a version, so "this or
higher" has no meaning for it.

```yaml
hardware:
  gpu:
    product: nvidia-rtx-pro-6000-blackwell-server-edition-96gb
    count: 1
    memory_bytes_per_device: 96636764160  # 90 GiB
    min_driver_version: "580.65.06"       # NVIDIA driver
    min_cuda_version: "13.0"              # CUDA version the driver supports
```

## One NVIDIA MIG slice instead of whole GPUs

A model that needs only part of a large GPU names one MIG slice. `nvidia.mig_profile`
names the slice exactly as NVIDIA's driver lists it, and must be one the hardware catalog
lists for `product`. With it, `count` counts slices and must be 1 (a model cannot be split
across MIG slices), and `memory_bytes_per_device` is booked on the slice: at most the
slice's memory as the hardware catalog lists it in bytes, never the size in the slice's
name. The `nvidia` block holds what only NVIDIA GPUs have; without it, the model needs
whole GPUs.

```yaml
hardware:
  gpu:
    product: nvidia-rtx-pro-6000-blackwell
    count: 1                              # one slice
    memory_bytes_per_device: 21474836480  # 20 GiB, on the slice
    nvidia:
      mig_profile: 1g.24gb
```

The profile declares what the model needs; on which GPU and in which slice a replica
runs is the platform's decision. The hardware catalog's side is
`nvidia.mig_profiles` on the product: each profile's name, its memory in bytes as the
driver reports it on a GPU in MIG mode, its compute slices, and how many fit on one GPU
([`gpu-partitioning-mig.md`](https://github.com/onprem-ai/platform-alpha/blob/main/docs/proposals/gpu-partitioning-mig.md)).

## Unified memory: MacBook Pro with M4 Max

Apple's 2024 16-inch MacBook Pro can be configured with an M4 Max containing a 16-core
CPU, 40-core GPU, and 128 GB of unified memory. The CPU and GPU draw from one pool, so the
profile must not invent separate host-RAM and VRAM requirements.

```yaml
hardware:
  gpu:
    product: apple-m4-max-40-core-gpu
    count: 1

  cpu:
    architecture: arm64

  memory:
    unified_bytes: 103079215104            # 96 GiB required
```

Source: [MacBook Pro (16-inch, 2024) technical specifications](https://support.apple.com/en-us/121554).

## Unified memory: AMD Ryzen AI Max+ 395

There is no AMD product named **Ryzen AI Max+ 365**. The likely intended product is Ryzen
AI Max+ 395. AMD specifies 16 Zen 5 CPU cores, Radeon 8060S integrated graphics with 40
compute units, and configurations up to 128 GB of LPDDR5x. AMD describes this as unified
memory; its published AI guidance says up to 112 GB can be GPU-addressable on a 128 GB
system.

```yaml
hardware:
  gpu:
    product: amd-ryzen-ai-max-plus-395-radeon-8060s-128gb
    count: 1

  cpu:
    architecture: amd64
    instruction_sets: [avx2, avx512]

  memory:
    unified_bytes: 103079215104            # 96 GiB required
```

Sources:

- [AMD Ryzen AI Max+ 395 specifications](https://www.amd.com/en/products/processors/laptop/ryzen/ai-300-series/amd-ryzen-ai-max-plus-395.html)
- [AMD generative-AI memory description](https://www.amd.com/en/developer/resources/technical-articles/2025/amd-ryzen-ai-max-395--a-leap-forward-in-generative-ai-performanc.html)

If Ryzen AI **9 365** was intended instead, that is a different Strix Point product with a
10-core CPU, Radeon 880M GPU, and OEM-dependent system memory; it must have a different
hardware product ID.

## Unified memory: NVIDIA DGX Spark

DGX Spark combines a Blackwell GPU and 20-core Arm CPU in the GB10 Superchip and provides
128 GB of coherent unified LPDDR5x memory. It therefore uses the same memory shape as the
Apple and AMD integrated systems even though its runtime ecosystem is CUDA.

```yaml
hardware:
  gpu:
    product: nvidia-dgx-spark-gb10-128gb
    count: 1

  cpu:
    architecture: arm64

  memory:
    unified_bytes: 120259084288            # 112 GiB required
```

Source: [NVIDIA DGX Spark hardware overview](https://docs.nvidia.com/dgx/dgx-spark/hardware.html).

## CPU–GPU hybrid: KTransformers with two RTX 4090 GPUs

KTransformers performs heterogeneous inference by placing work and data in both GPU
memory and host memory. NVIDIA specifies 24 GB of GDDR6X on each RTX 4090. KTransformers'
DeepSeek-R1/V3 documentation reports a Q4_K_M configuration requiring at least 14 GB of
GPU memory and 382 GB of host DRAM, and supports multi-GPU configurations. The exact
per-GPU minimum for a two-GPU run must come from that run's qualification rather than be
inferred from the single-GPU result. This shape therefore allocates the full 24 GiB of
each RTX 4090 in a separately qualified two-GPU profile.

```yaml
hardware:
  gpu:
    product: nvidia-geforce-rtx-4090-24gb
    count: 2
    memory_bytes_per_device: 25769803776   # 24 GiB per GPU

  cpu:
    architecture: amd64
    instruction_sets: [avx512]

  memory:
    host_bytes: 410169376768               # 382 GiB
```

Sources:

- [NVIDIA GeForce RTX 4090](https://www.nvidia.com/en-us/geforce/graphics-cards/40-series/rtx-4090/)
- [KTransformers DeepSeek-R1/V3 tutorial](https://github.com/kvcache-ai/ktransformers/blob/747dc0596c24a67dd16518d8676c6595949b1514/doc/en/DeepseekR1_V3_tutorial.md)

The CPU instruction-set requirement belongs in the profile because it materially affects
whether the selected KTransformers kernel can run. CPU model, socket count, NUMA layout,
and memory bandwidth should be added only when the qualified deployment depends on them.

## CPU-only

A CPU-only llama.cpp-style deployment has no fake accelerator. This example uses the AMD
Ryzen Threadripper PRO 7995WX, which AMD specifies as a 96-core Zen 4 CPU with AVX2 and
AVX512 support. The profile states only the CPU and host-memory facts its deployment
requires.

```yaml
hardware:
  cpu:
    product: amd-ryzen-threadripper-pro-7995wx
    architecture: amd64
    minimum_cores: 64
    instruction_sets: [avx2]

  memory:
    host_bytes: 137438953472               # 128 GiB
```

Source: [AMD Ryzen Threadripper PRO 7995WX specifications](https://www.amd.com/en/support/downloads/drivers.html/processors/ryzen-threadripper-pro/amd-ryzen-threadripper-pro-7000-wx-series/amd-ryzen-threadripper-pro-7995wx.html).

`minimum_cores` is a deployment requirement. The hardware catalog still records that the
physical product has 96 cores.

## TPU: one Cloud TPU v5e chip

Google specifies 16 GB of HBM per TPU v5e chip. A one-chip v5e VM has 24 vCPUs and 48 GB
of host RAM. This example demonstrates that TPU-local HBM is colocated with `tpu`, while
host memory remains under `memory`.

```yaml
hardware:
  tpu:
    product: google-cloud-tpu-v5e
    count: 1
    memory_bytes_per_device: 17179869184   # 16 GiB HBM

  cpu:
    architecture: amd64
    minimum_cores: 24

  memory:
    host_bytes: 51539607552                # 48 GiB
```

Source: [Google Cloud TPU v5e documentation](https://cloud.google.com/tpu/docs/v5e).

TPU topology becomes material for profiles using more than one chip and should then be
stated explicitly. A different chip count is a different hardware configuration and
belongs in a separate profile.

## Resulting convention

The initial structure has explicit processor categories and no generic `accelerator`
object:

```yaml
hardware:
  gpu: ...       # optional
  tpu: ...       # optional
  npu: ...       # optional when a qualified NPU profile exists
  cpu: ...       # optional unless required by the deployment
  memory:
    host_bytes: ...
    unified_bytes: ...
```

Rules:

- Dedicated device memory is `memory_bytes_per_device` inside `gpu`, `tpu`, or `npu`;
  with `gpu.nvidia.mig_profile`, it is booked on the MIG slice and `count` counts slices.
- What only one vendor's devices have sits in a block named for the vendor
  (`gpu.nvidia`), never in the fields every vendor shares.
- Shared CPU/GPU/NPU memory is represented once as `memory.unified_bytes`.
- CPU memory used alongside discrete devices is `memory.host_bytes`.
- `host_bytes` and `unified_bytes` are not two names for the same pool and must not both
  describe one physical allocation.
- Requirements describe the deployment allocation; physical product capacity belongs to
  the hardware product catalog.
- Different device counts are separate profiles.
- New device categories should be added only with a real qualified deployment. The TPU
  example exercises the extension point; an invented NPU example would not add useful
  semantics yet.
