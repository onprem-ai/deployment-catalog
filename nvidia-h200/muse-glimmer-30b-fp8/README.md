# Muse Glimmer 30B (FP8, vision, DFlash, one H200)

[`RedHatAI/Muse-Glimmer-30B-FP8-block`](https://huggingface.co/RedHatAI/Muse-Glimmer-30B-FP8-block/tree/ada816a1a324aa9dfd6cb18b7fcb05106a1101a9),
Red Hat's FP8 build of Meta's
[`meta-models/Muse-Glimmer-30B`](https://huggingface.co/meta-models/Muse-Glimmer-30B/tree/cec94fcfd6512f2cfe708138c32533b346ea4f69),
with Meta's DFlash drafter
[`meta-models/Muse-Glimmer-30B-assistant`](https://huggingface.co/meta-models/Muse-Glimmer-30B-assistant/tree/c676cce91658f9568aaf264a416211e2782735b7),
on one H200 GPU with vLLM.

## The model

Muse Glimmer was released on 10 August 2026 by
[Meta Superintelligence Labs, with open weights under the Apache 2.0 license](https://research.meta.ai/blog/introducing-muse-glimmer-open-agentic-model),
[distilled from Meta's larger Muse Spark](https://research.meta.ai/blog/introducing-muse-glimmer-open-agentic-model)
to run always-on agents on a Mac or PC with a single consumer GPU. It is
[Meta's first fully open release since it succeeded its open-weight Llama family with the proprietary Muse Spark in April](https://venturebeat.com/technology/meta-returns-to-open-source-with-muse-glimmer-an-apache-2-0-licensed-30b-parameter-ai-model-optimized-for-agents-available-now);
the weights are open, the training data and code are not. The
[model card](https://huggingface.co/meta-models/Muse-Glimmer-30B) describes a dense 29.6B transformer
with a 1.8B-parameter vision encoder, text and image input, a context of 131,072 tokens, and a DFlash
drafter that Meta ships for faster generation.

## License

Apache 2.0: `licenses/source-0-LICENSE.txt`, `licenses/source-1-LICENSE.txt` and
`licenses/source-2-LICENSE.txt`, one per downloaded repository.
