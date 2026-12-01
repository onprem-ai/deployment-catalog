# DeepSeek V4 Flash Vision (Experimental, DSpark, vision, 1M context, two RTX PRO 6000 Blackwell)

DeepSeek's
[`deepseek-ai/DeepSeek-V4-Flash-Vision-Exp`](https://huggingface.co/deepseek-ai/DeepSeek-V4-Flash-Vision-Exp/tree/6821d6ad3681a4b137b066b76094fa82ebd0a380)
in its original weights (FP4 experts, FP8 elsewhere), with its fused DSpark drafter, tensor-parallel
across two NVIDIA RTX PRO 6000 Blackwell GPUs with vLLM.

## The model

DeepSeek-V4-Flash-Vision-Exp is, in DeepSeek's words,
[its first experimental multimodal model in the DeepSeek-V4 family](https://huggingface.co/deepseek-ai/DeepSeek-V4-Flash-Vision-Exp):
the V4 Flash language model with added visual modules and continued training. The Hangzhou
company put it on its API on 2026-08-21, saying it
[brings multimodal agent performance close to Anthropic's Opus-4.8](https://thenextweb.com/news/deepseek-v4-flash-vision-exp-opus-benchmarks),
and published the weights under the MIT license on 2026-08-31
([NYU Shanghai RITS](https://rits.shanghai.nyu.edu/ai/deepseek-v4-flash-vision-exp-open-weights)).
In DeepSeek's own table it beats Opus-4.8 on three of eleven benchmarks; part of the gain over
the text-only V4 Flash comes from that model ignoring the images in two of the tests, which
DeepSeek itself footnotes, and no independent lab had reproduced the figures at release
([Tech Times](https://www.techtimes.com/articles/326132/20260901/deepseek-open-sources-first-v4-vision-model-benchmark-claims-need-independent-proof.htm)).

## License

MIT License: `licenses/source-0-LICENSE.txt`.
