# Gemma 4 E4B IT (FP8, MTP, vision, one H200)

Google's [`google/gemma-4-E4B-it`](https://huggingface.co/google/gemma-4-E4B-it/tree/4ecc2ba63bcac23ba4a767fc87025b1450f84c9c),
quantized to FP8 at load, with Google's MTP drafter
[`google/gemma-4-E4B-it-assistant`](https://huggingface.co/google/gemma-4-E4B-it-assistant/tree/8d0031ea8c2109e2b1e86bb9368a4539b537f80a),
on part of one H200 GPU with vLLM.

## The model

Google DeepMind released Gemma 4 on 2 April 2026 as
[its most capable open model family, built from the same research and technology as Gemini 3](https://blog.google/innovation-and-ai/technology/developers-tools/gemma-4/),
and [switched it to the Apache 2.0 license](https://arstechnica.com/ai/2026/04/google-announces-gemma-4-open-ai-models-switches-to-apache-2-0-license/). E4B is one of the family's two edge models: it
[runs with an effective 4 billion parameters to save memory and battery, completely offline on phones, Raspberry Pi and NVIDIA Jetson Orin Nano](https://blog.google/innovation-and-ai/technology/developers-tools/gemma-4/),
built with Google's Pixel team, Qualcomm and MediaTek. The [Hugging Face launch post](https://huggingface.co/blog/gemma4) gives it
4.5B effective parameters (8B with embeddings) and a context of 128K tokens.

## License

Apache 2.0: `licenses/source-0-LICENSE.txt` for the weights, `licenses/source-1-LICENSE.txt` for
the drafter.
