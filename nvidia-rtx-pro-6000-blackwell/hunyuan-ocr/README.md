# Hunyuan OCR (one RTX PRO 6000 Blackwell)

[`tencent/HunyuanOCR`](https://huggingface.co/tencent/HunyuanOCR/tree/449e7d471a8a1ef5bd5d652e4881183d7252cbc7),
Tencent's OCR model, on one RTX PRO 6000 Blackwell GPU with vLLM.

## The model

Tencent Hunyuan
[open-sourced HunyuanOCR on 2025-11-25](https://github.com/Tencent-Hunyuan/HunyuanOCR), a
1B-parameter vision-language model for OCR: a native-resolution vision encoder connected to a
0.5B Hunyuan language model, which handles text spotting, document parsing, information
extraction, question answering and text-image translation end to end, without a separate layout
or detection stage
([MarkTechPost](https://www.marktechpost.com/2025/11/26/tencent-hunyuan-releases-hunyuanocr-a-1b-parameter-end-to-end-ocr-expert-vlm/)).
Tencent reports 94.1 on OmniDocBench and first place in the small-model track of the ICDAR 2025
end-to-end document translation competition
([IT之家](https://www.ithome.com/0/900/056.htm)). Since 2026-07-07 the repository's root holds
HunyuanOCR-1.5; this profile pins a revision of the first release.

## License

Tencent Hunyuan Community License (`licenses/source-0-LICENSE.txt`). It does not apply in the
European Union, the United Kingdom and South Korea.
