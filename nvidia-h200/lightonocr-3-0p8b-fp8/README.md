# LightOnOCR-3 0.8B (FP8, OCR, one H200)

LightOn's
[`lightonai/LightOnOCR-3-0.8B`](https://huggingface.co/lightonai/LightOnOCR-3-0.8B/tree/36d8636925327c671bd8e479c517a004f7566bd9),
quantized to FP8 when vLLM loads it, on one NVIDIA H200 GPU.

## The model

LightOnOCR-3-0.8B is the smallest model of LightOn's LightOnOCR-3 family, which LightOn released
from Paris on 2026-10-08 under the Apache 2.0 license
([LightOn's press release](https://www.eqs-news.com/news/fr-regulatory/lighton-releases-lightonocr-3-a-world-leading-model-family-for-document-intelligence/10cdc229-2d91-4876-b960-b2c6b342ca30)).
Besides transcribing a page, the models can return every block with a label and a bounding box,
short descriptions of images and the data of charts as tables, in a single model instead of a
document pipeline ([LightOn's technical article](https://huggingface.co/blog/lightonai/lightonocr-3)).
On ParseBench the 0.8B model scores 74.6, second only to its 4B sibling and ahead of the
35.1-billion-parameter Infinity Parser Pro (74.3); on olmOCR-Bench it scores 85.5
([LightOn's technical article](https://huggingface.co/blog/lightonai/lightonocr-3)).

## License

Apache License 2.0: `licenses/source-0-LICENSE.txt`.
