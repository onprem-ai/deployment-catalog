# LightOnOCR 2 (1B, BF16, one H200)

[`lightonai/LightOnOCR-2-1B`](https://huggingface.co/lightonai/LightOnOCR-2-1B/tree/be7c41313c30e940fe5571de59e5fabc779e00c8),
LightOn's 16-bit release, on one H200 GPU with vLLM.

## The model

LightOn released LightOnOCR-2-1B on
[2026-01-19](https://huggingface.co/blog/lightonai/lightonocr-2) as a 1B-parameter end-to-end
vision-language OCR model that turns document pages into clean, naturally ordered text without a
multi-stage pipeline, under the Apache 2.0 license. At release it scored 83.2 on olmOCR-Bench,
[the best of the systems LightOn evaluated and ahead of Chandra-9B while about nine times smaller](https://huggingface.co/blog/lightonai/lightonocr-2);
the [technical report](https://huggingface.co/papers/2601.14251) gives the training recipe.
LightOn, [founded in Paris in 2016, was the first European AI company listed on Euronext Growth](https://live.euronext.com/en/products/equities/company-news/2026-01-19-lighton-lighton-opens-new-field-ai-lightonocr-2-document).
Newer models have since passed its score on the
[olmOCR-Bench leaderboard](https://paperswithcode.co/benchmark/olmocr-bench).

## License

Apache License 2.0, in `licenses/source-0-LICENSE.txt`.
