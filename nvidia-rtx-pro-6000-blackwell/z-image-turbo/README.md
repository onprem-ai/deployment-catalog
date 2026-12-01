# Z-Image-Turbo (one RTX PRO 6000 Blackwell)

[`Tongyi-MAI/Z-Image-Turbo`](https://huggingface.co/Tongyi-MAI/Z-Image-Turbo), Alibaba's
text-to-image model, on one RTX PRO 6000 Blackwell GPU.

## The model

Alibaba's Tongyi-MAI team
[released Z-Image-Turbo on 2025-11-26](https://github.com/tongyi-mai/Z-Image), a distilled
version of its 6B-parameter Z-Image model that needs only 8 steps and renders English and Chinese
text. The [technical report](https://arxiv.org/html/2511.22699v2) says the full training took
314K H800 GPU hours, about $630K. Artificial Analysis named it
[the new #1 open-weights text-to-image model in its Image Arena](https://www.linkedin.com/posts/artificial-analysis_z-image-turbo-is-the-new-1-open-weights-activity-7408606579425652736-mX5R),
ahead of FLUX.2 [dev], HunyuanImage 3.0 and Qwen-Image, and the first model from the Tongyi-MAI
team.

## License

Apache License 2.0 (`licenses/source-0-LICENSE.txt`).
