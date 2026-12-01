# Surya OCR 2.5 (0.7B, BF16, one H200)

Datalab's
[`datalab-to/surya-ocr-2.5`](https://huggingface.co/datalab-to/surya-ocr-2.5/tree/00c843e9cae45611dca0a6dc2c9bbbf2dadaaed3)
in its original BF16 weights, on one NVIDIA H200 GPU with vLLM.

## The model

Surya 2.5 is the OCR model of Datalab's open-source Surya toolkit, released on 2026-10-29
([Datalab's announcement](https://www.datalab.to/blog/surya-2-5),
[GitHub release](https://github.com/datalab-to/surya/releases/tag/v0.23.0)). Datalab calls it
the most accurate open OCR model under 1 billion parameters: 85.9 on its own OmniParseBench and
83.7 on olmOCR-Bench, 1.7 times as fast as Surya 2, and it almost never loops
([Datalab's announcement](https://www.datalab.to/blog/surya-2-5)). It reads a full page in one
pass and returns each block with its type and position, in reading order: text, tables as HTML
and equations as LaTeX, across 90+ languages
([GitHub releases](https://github.com/datalab-to/surya/releases)). The code is Apache 2.0, the
weights a modified OpenRAIL-M license that is free for research, personal use and startups
under 5M USD ([Datalab's announcement](https://www.datalab.to/blog/surya-2-5)).

## License

AI Pubs Open RAIL-M License (Modified): `licenses/source-0-LICENSE.txt`. Above 5M USD of revenue
or funding the weights need a paid license from Datalab.
