# PaddleOCR-VL 1.6 (document parsing pipeline, one RTX PRO 6000 Blackwell)

[`PaddlePaddle/PaddleOCR-VL-1.6`](https://huggingface.co/PaddlePaddle/PaddleOCR-VL-1.6), Baidu's
document parsing model, in Baidu's PaddleOCR pipeline on one RTX PRO 6000 Blackwell GPU.

## The model

Baidu's PaddlePaddle team
[released PaddleOCR-VL-1.6 on 28 May 2026](https://huggingface.co/PaddlePaddle/PaddleOCR-VL-1.6),
an upgrade of PaddleOCR-VL-1.5 with the same compact architecture:
[a 0.9-billion-parameter vision-language model, a native-resolution visual encoder with the
ERNIE-4.5-0.3B language model, paired with the PP-DocLayoutV3 layout model](https://arxiv.org/html/2606.03264).
Its technical report gives a state-of-the-art 96.33% on OmniDocBench v1.6, the best overall
score among all evaluated models. [Baidu's announcement](https://ai.baidu.com/support/news?action=detail&id=3270)
lists 111 languages and stronger recognition of text, tables, formulas and charts, as well as
ancient documents, rare characters and seals.

## License

Apache License 2.0 (`licenses/source-0-LICENSE.txt`).
