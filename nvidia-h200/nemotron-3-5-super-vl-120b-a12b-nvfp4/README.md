# Nemotron 3.5 Super VL 120B (NVFP4, MTP, one H200)

[`nvidia/NVIDIA-Nemotron-3.5-Super-VL-120B-A12B-NVFP4`](https://huggingface.co/nvidia/NVIDIA-Nemotron-3.5-Super-VL-120B-A12B-NVFP4/tree/da5b2650a835292c678994a1fa3fb653250fb508),
NVIDIA's own NVFP4 release of Nemotron 3.5 Super VL, on one H200 GPU with vLLM.

## The model

NVIDIA
[released Nemotron 3.5 Super VL on 15 October 2026](https://developer.nvidia.com/blog/nvidia-nemotron-3-5-super-vl-powers-specialized-agents-with-multimodal-reasoning/)
as an open, customizable multimodal model for specialized agents. It
[combines interleaved Mamba-2, mixture-of-experts and attention layers with a C-RADIO vision
encoder](https://huggingface.co/nvidia/NVIDIA-Nemotron-3.5-Super-VL-120B-A12B-BF16), reasons over
text, images and video, and has a multi-token prediction head for native speculative decoding.
In its [technical report](https://arxiv.org/abs/2610.38095v1) NVIDIA reports 51.78% on SWE-bench
Pro, surpassing Nemotron 3 Ultra with about 4.6 times fewer active parameters. NVIDIA published
base, post-trained and quantized checkpoints together with
[model cards, cookbooks and training recipes](https://research.nvidia.com/labs/nemotron/Nemotron-3.5-Super-and-Lightning/).

## License

OpenMDW License Agreement 1.1 (`licenses/source-0-LICENSE.md`).
