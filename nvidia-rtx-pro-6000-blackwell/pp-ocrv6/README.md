# PP-OCRv6 Medium (one RTX PRO 6000 Blackwell)

Baidu's [`PaddlePaddle/PP-OCRv6_medium_det`](https://huggingface.co/PaddlePaddle/PP-OCRv6_medium_det) and
[`PaddlePaddle/PP-OCRv6_medium_rec`](https://huggingface.co/PaddlePaddle/PP-OCRv6_medium_rec) text detection and
recognition models, served by a PaddleOCR 3.7.0 server on one RTX PRO 6000 Blackwell.

## The model

Baidu's PaddlePaddle team released PP-OCRv6 on 11 June 2026
[with PaddleOCR 3.7.0](https://github.com/PaddlePaddle/PaddleOCR/releases), as the sixth generation
of its text detection and recognition pipeline. The
[technical report](https://arxiv.org/html/2606.13108) describes three tiers from 1.5M to 34.5M
parameters; the medium tier used here
[reads 50 languages with one model (Chinese, English, Japanese and 46 Latin-script languages) and is improved on hard industrial text such as digital displays, dot-matrix characters and tire prints](https://github.com/PaddlePaddle/PaddleOCR/blob/main/docs/version3.x/algorithm/PP-OCRv6/PP-OCRv6.en.md).
On Baidu's in-house benchmark the medium tier
[reaches 83.2% recognition accuracy, ahead of Qwen3-VL-235B, GPT-5.5 and Gemini 3.1 Pro](https://arxiv.org/html/2606.13108).
For document layout, tables, formulas and Markdown output, PaddleOCR-VL is the better fit.

## License

Apache 2.0: `licenses/source-0-LICENSE.txt` and `licenses/source-1-LICENSE.txt`, one per model.
