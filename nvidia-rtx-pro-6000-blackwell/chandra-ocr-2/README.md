# Chandra OCR 2 (BF16, one RTX PRO 6000 Blackwell)

[`datalab-to/chandra-ocr-2`](https://huggingface.co/datalab-to/chandra-ocr-2), Datalab's OCR model
in its original 16-bit weights, on one RTX PRO 6000 Blackwell GPU with vLLM.

## The model

Datalab [released Chandra OCR 2 on 18 March 2026](https://www.datalab.to/blog/chandra-2) with
85.9% on AllenAI's olmOCR benchmark, which Datalab calls state of the art, and support for more
than 90 languages; its own multilingual benchmark gives 77.8% across 43 languages, against 67.6%
for Gemini 2.5 Flash. The [model card](https://huggingface.co/datalab-to/chandra-ocr-2) describes
output in Markdown, HTML and JSON that preserves the layout, compares it with Datalab's own
Marker converter, and has since adjusted the olmOCR score to 85.8%. The code is Apache 2.0; the
weights are under a modified OpenRAIL-M license that is free for research, personal use and
start-ups under $2M in funding or revenue.

## License

OpenRAIL-M Modified License (`licenses/source-0-LICENSE.txt`).
