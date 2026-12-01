# GLM 5.2 (NVFP4, SGLang, four RTX PRO 6000 Blackwell)

[`nvidia/GLM-5.2-NVFP4`](https://huggingface.co/nvidia/GLM-5.2-NVFP4), NVIDIA's NVFP4
quantization of Z.ai's
[`zai-org/GLM-5.2`](https://huggingface.co/zai-org/GLM-5.2/tree/b4734de4facf877f85769a911abafc5283eab3d9),
on four NVIDIA RTX PRO 6000 Blackwell GPUs with SGLang.

## The model

GLM-5.2 is the flagship of the Chinese lab Z.ai (formerly Zhipu AI), released with open weights
under the MIT license on 2026-06-16
([VentureBeat](https://venturebeat.com/technology/z-ais-open-weights-glm-5-2-beats-gpt-5-5-on-multiple-long-horizon-coding-benchmarks-for-1-6th-the-cost),
[Simon Willison](https://simonwillison.net/2026/jun/17/glm-52/)). Z.ai built it for long-horizon
coding-agent work, with for the first time a solid 1M-token context and IndexShare, which reuses
one sparse-attention indexer across every four layers
([Z.ai's announcement](https://z.ai/blog/glm-5.2)). Z.ai reports it as the strongest open-source
model on standard coding benchmarks, within a few points of Claude Opus 4.8 on Terminal-Bench
2.1 ([Z.ai's announcement](https://z.ai/blog/glm-5.2)). The US Center for AI Standards and
Innovation (CAISI) at NIST concluded that GLM-5.2 was
[probably the most capable open-weight AI model when it was released](https://www.nist.gov/news-events/news/2026/07/caisi-assessment-zais-glm-52),
with overall capabilities similar to GPT-5.2.

At the release of its weights it was [the leading open-weight model on Artificial Analysis' Intelligence Index](https://artificialanalysis.ai/articles/glm-5-2-is-the-new-leading-open-weights-model-on-the-artificial-analysis-intelligence-index).

## License

MIT License: `licenses/source-0-LICENSE.txt`.
