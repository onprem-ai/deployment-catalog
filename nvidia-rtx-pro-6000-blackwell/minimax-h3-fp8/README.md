# MiniMax H3 (one RTX PRO 6000 Blackwell)

[`MiniMaxAI/MiniMax-H3`](https://huggingface.co/MiniMaxAI/MiniMax-H3/tree/42ed227ee7df40d41602854ae760620d6eb651fe),
MiniMax's video model in its diffusers format, quantized to FP8 when it loads, on one RTX PRO 6000
Blackwell GPU.

## The model

[Shanghai-based MiniMax launched H3 on 2026-07-31](https://www.reuters.com/world/china/chinas-minimax-releases-h3-video-model-2026-07-31/),
a model that takes text, images, video and audio and generates video with native stereo sound,
and [open-sourced it on 2026-08-03](https://www.minimax.io/news/minimax-h3-open-source). It is
[MiniMax's third-generation video model, after Hailuo 01 and Hailuo 02, and the first the company
released with open weights](https://blog.comfy.org/p/minimax-h3-day-0-support-in-comfyui).
At its core is a
[33B-parameter dense, single-stream transformer that predicts video and audio latents together](https://www.minimax.io/news/minimax-h3-open-source),
for clips of 4 to 15 seconds.

## License

MiniMax H3 Community License Agreement (`licenses/source-0-LICENSE.txt`). It does not cover the
European Union, the United Kingdom, the Republic of Korea or the United States of America; use
there needs a separate license from MiniMax.
