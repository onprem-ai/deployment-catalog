# LightOnOCR-3 4B (FP8, OCR, one H200)

[`lightonai/LightOnOCR-3-4B`](https://huggingface.co/lightonai/LightOnOCR-3-4B/tree/b71010f095dc3735de7ee6b9969bff8f8f50b39a),
LightOn's OCR model, quantized to FP8 when vLLM loads it, on one H200 GPU.

## The model

LightOn, an AI company based in Paris,
[released the LightOnOCR-3 family on 2026-10-08](https://www.eqs-news.com/news/fr-regulatory/lighton-releases-lightonocr-3-a-world-leading-model-family-for-document-intelligence/10cdc229-2d91-4876-b960-b2c6b342ca30)
under the Apache 2.0 license. The 4B is
[the largest and most accurate model of the family, built on the Qwen3.5 vision-language architecture](https://huggingface.co/lightonai/LightOnOCR-3-4B):
besides transcribing pages, it can return every block on the page with a label and a bounding
box, describe images and turn charts into tables of their data. LightOn reports that it
[leads open-weight models on ParseBench and ranks second on olmOCR-Bench](https://www.eqs-news.com/news/fr-regulatory/lighton-releases-lightonocr-3-a-world-leading-model-family-for-document-intelligence/10cdc229-2d91-4876-b960-b2c6b342ca30),
behind a model more than eight times its size, and
[first on ParseBench with 75.1 overall](https://huggingface.co/blog/lightonai/lightonocr-3).

## License

Apache License 2.0 (`licenses/source-0-LICENSE.txt`).
