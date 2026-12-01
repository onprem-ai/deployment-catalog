# GLM 5.2 (EXL3 3.5bpw, 4× GPU, four RTX PRO 6000 Blackwell)

[`brandonmusic/GLM-5.2-EXL3-TR3v4-3.5bpw-MTP78`](https://huggingface.co/brandonmusic/GLM-5.2-EXL3-TR3v4-3.5bpw-MTP78/tree/9ab9579774cc432df91567a36f6e9e863e0d4c9f),
a community EXL3 quantization of Z.ai's [`zai-org/GLM-5.2`](https://huggingface.co/zai-org/GLM-5.2),
served from onprem-ai's mirror on four RTX PRO 6000 Blackwell GPUs with vLLM.

## The model

GLM-5.2 is the flagship of Z.ai, the Chinese AI lab formerly known as Zhipu AI, built for
[long-horizon tasks such as coding agents](https://z.ai/blog/glm-5.2), with a 1M-token context
and an MIT license. Z.ai gave it to its coding-plan subscribers first and
[released the open weights on 2026-06-16](https://simonwillison.net/2026/jun/17/glm-52/), a
mixture of experts with about 40B parameters active per token. The US Center for AI Standards
and Innovation (CAISI) at NIST
[found GLM-5.2 was probably the most capable open-weight AI model when it was released](https://www.nist.gov/news-events/news/2026/07/caisi-assessment-zais-glm-52),
with overall capabilities similar to GPT-5.2.

At the release of its weights it was [the leading open-weight model on Artificial Analysis' Intelligence Index](https://artificialanalysis.ai/articles/glm-5-2-is-the-new-leading-open-weights-model-on-the-artificial-analysis-intelligence-index).

## License

MIT License, in `licenses/source-0-LICENSE.txt`.
