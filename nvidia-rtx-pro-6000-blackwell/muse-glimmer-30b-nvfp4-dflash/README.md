# Muse Glimmer 30B (DFlash, one RTX PRO 6000 Blackwell)

[`RadixArk/Muse-Glimmer-NVFP4`](https://huggingface.co/RadixArk/Muse-Glimmer-NVFP4/tree/1416629950afdfb276618fd4810103681dd10f4a),
a mixed NVFP4/MXFP8 build of Meta's `meta-models/Muse-Glimmer-30B`, with Meta's DFlash drafter
[`meta-models/Muse-Glimmer-30B-assistant`](https://huggingface.co/meta-models/Muse-Glimmer-30B-assistant), on one
RTX PRO 6000 Blackwell with SGLang, text only.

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

Apache 2.0: `licenses/source-0-LICENSE.txt` for the weights, `licenses/source-1-LICENSE.txt` for
the drafter.
