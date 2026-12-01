# GLM 5.2 (NVFP4, 8× RTX PRO 6000 Blackwell)

[`lukealonso/GLM-5.2-NVFP4`](https://huggingface.co/lukealonso/GLM-5.2-NVFP4/tree/49cd31b758371719e0a1e0988ca08867fe303c55),
Luke Alonso's NVFP4 build of Z.ai's `zai-org/GLM-5.2`, across eight RTX PRO 6000 Blackwell
GPUs with vLLM.

## The model

Z.ai, the Chinese AI company
[formerly known as Zhipu AI](https://venturebeat.com/technology/z-ais-open-weights-glm-5-2-beats-gpt-5-5-on-multiple-long-horizon-coding-benchmarks-for-1-6th-the-cost),
released GLM-5.2 [as its flagship for long-horizon tasks](https://z.ai/blog/glm-5.2), with a
one-million-token context, and
[published the full weights under the MIT license on 16 June 2026](https://simonwillison.net/2026/jun/17/glm-52/).
That day [Artificial Analysis named it the leading open weights model on its Intelligence Index, at 51, and effectively level with GPT-5.5 on GDPval-AA v2, its main measure of real-world agentic performance](https://artificialanalysis.ai/articles/glm-5-2-is-the-new-leading-open-weights-model-on-the-artificial-analysis-intelligence-index).
It is [a mixture-of-experts model with 744B total and 40B active parameters](https://artificialanalysis.ai/articles/glm-5-2-is-the-new-leading-open-weights-model-on-the-artificial-analysis-intelligence-index),
text in and text out.

NIST's Center for AI Standards and Innovation found that it [was probably the most capable open-weight AI model when it was released](https://www.nist.gov/news-events/news/2026/07/caisi-assessment-zais-glm-52).

## License

MIT: `licenses/source-0-LICENSE.txt`.
