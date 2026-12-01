# Gemma 4 31B IT (SGLang, MTP, vision, one RTX PRO 6000 Blackwell)

[`nvidia/Gemma-4-31B-IT-NVFP4`](https://huggingface.co/nvidia/Gemma-4-31B-IT-NVFP4), NVIDIA's
NVFP4 build of Google's `google/gemma-4-31B-it`, with Google's drafter
[`google/gemma-4-31B-it-assistant`](https://huggingface.co/google/gemma-4-31B-it-assistant) for
multi-token prediction, both from onprem-ai's mirror, on one RTX PRO 6000 Blackwell GPU with
SGLang, text and image input.

## The model

Gemma 4 was [released by Google DeepMind on 2 April 2026](https://blog.google/innovation-and-ai/technology/developers-tools/gemma-4/)
in four sizes, and Google calls it its most capable family of open models to date, built from the
same research and technology as Gemini 3. The 31B dense model is the largest of the four and at
launch [ranked as the #3 open model in the world on the Arena AI text leaderboard](https://blog.google/innovation-and-ai/technology/developers-tools/gemma-4/),
with a context of up to 256K tokens and training in more than 140 languages. Gemma 4 is
[the first Gemma generation released under the OSI-approved Apache 2.0 license](https://opensource.googleblog.com/2026/03/gemma-4-expanding-the-gemmaverse-with-apache-20.html).

## License

Apache License 2.0: `licenses/source-0-LICENSE.txt` (the model) and `licenses/source-1-LICENSE.txt`
(the drafter).
