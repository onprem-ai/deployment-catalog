# Nemotron Parse 2.0 (BF16, one H200)

[`nvidia/NVIDIA-Nemotron-Parse-2.0`](https://huggingface.co/nvidia/NVIDIA-Nemotron-Parse-2.0/tree/4e021c03edc92e715d5d788921a927d0cbb4b4d1),
NVIDIA's 16-bit release, on one H200 GPU with vLLM.

## The model

NVIDIA Nemotron Parse 2.0 turns document images (scanned or rendered PDFs, slides, forms,
reports) into structured text with layout classes, bounding boxes and reading order; its
[model card](https://huggingface.co/nvidia/NVIDIA-Nemotron-Parse-2.0) gives the Hugging Face
release as 2026-08-03 and says it is ready for commercial use under the OpenMDW 1.1 license.
Compared with version 1.2 it adds chart-to-table parsing, better handwriting and table handling,
and a larger vocabulary for multilingual documents
([model card](https://huggingface.co/nvidia/NVIDIA-Nemotron-Parse-2.0)). It is a vision encoder
based on NVIDIA's C-RADIO with an mBART decoder,
[905M parameters](https://docs.api.nvidia.com/nim/reference/nvidia-nemotron-parse-2_0) in all.

## License

OpenMDW License Agreement 1.1, in `licenses/source-0-LICENSE.txt`; the tokenizer is under
CC-BY-4.0, in `licenses/tokenizer-CC-BY-4.0.txt`.
