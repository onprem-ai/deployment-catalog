# Gemma 4 26B-A4B IT (NVFP4, one RTX PRO 6000 Blackwell)

[`RedHatAI/gemma-4-26B-A4B-it-NVFP4`](https://huggingface.co/RedHatAI/gemma-4-26B-A4B-it-NVFP4), Red Hat's
NVFP4 build of Google's `google/gemma-4-26B-A4B-it`, on one RTX PRO 6000 Blackwell with vLLM.

## The model

Google DeepMind released Gemma 4 on 2 April 2026 as
[its most capable open model family, built from the same research and technology as Gemini 3](https://blog.google/innovation-and-ai/technology/developers-tools/gemma-4/),
and [switched it to the Apache 2.0 license](https://arstechnica.com/ai/2026/04/google-announces-gemma-4-open-ai-models-switches-to-apache-2-0-license/). The 26B A4B is the family's mixture-of-experts
model: it [activates only 3.8 billion of its parameters for each token](https://blog.google/innovation-and-ai/technology/developers-tools/gemma-4/) to answer fast,
and at launch Google reported it as
[the #6 open model on the Arena AI text leaderboard, outcompeting models 20 times its size](https://blog.google/innovation-and-ai/technology/developers-tools/gemma-4/).
The [Hugging Face launch post](https://huggingface.co/blog/gemma4) lists it with 26B total parameters, text and image input and a
context of up to 256K tokens.

## License

Apache 2.0: `licenses/source-0-LICENSE.txt`.
