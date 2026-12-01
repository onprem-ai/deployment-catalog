# JEV 27B VL (BF16, System 1 decisions, vision, one RTX PRO 6000 Blackwell)

[`autotrust/JEV-27B-VL`](https://huggingface.co/autotrust/JEV-27B-VL/tree/fee8c1d19d60216f8e9bcbb348141c0aa87ee2cc),
AutoTrust AI's decision model on Qwen3.8-27B, on one RTX PRO 6000 Blackwell GPU with vLLM. On
Hugging Face the repository is now listed as `autotrust/AutoTrust-Decider-Pro-Vision-27B`.

## The model

AutoTrust [released JEV-27B-VL on 30 September 2026](https://huggingface.co/blog/autotrust/autotrustjev-27b-vl-a-decision-model-that-learned),
the vision version of JEV-27B: in one forward pass it answers a yes/no, pick-one or 0-to-5
question about text and images with a calibrated probability for every option, and the same
weights serve the unmodified Qwen3.8-27B for step-by-step reasoning. Its decision head was
trained on text only, so its image decisions are zero-shot. AutoTrust AI is
[a Singapore-based applied AI research lab](https://autotrust.ai/blog/jev-27b-vl-hugging-face-trending);
the model ranked first of 20 vision decision models on the community
[Jev Decision Index 0.3 vision board](https://huggingface.co/autotrust/AutoTrust-Decider-Pro-Vision-27B)
(updated 7 October 2026) and, by AutoTrust's account, first on Hugging Face's trending list on
8 October.

## License

Apache License 2.0 (`licenses/source-0-LICENSE.txt`).
