# FLUX.2-dev (NF4, one RTX PRO 6000 Blackwell)

[`diffusers/FLUX.2-dev-bnb-4bit`](https://huggingface.co/diffusers/FLUX.2-dev-bnb-4bit/tree/c30ad107542e63f222f864a8de510204394fb18a),
a 4-bit bitsandbytes quantization of Black Forest Labs'
[`black-forest-labs/FLUX.2-dev`](https://huggingface.co/black-forest-labs/FLUX.2-dev), on one RTX
PRO 6000 Blackwell GPU with Diffusers.

## The model

Black Forest Labs [released FLUX.2 on 25 November 2025](https://bfl.ai/blog/flux-2), with FLUX.2
[dev] as its 32-billion-parameter open-weight model: text-to-image generation and image editing
with up to 10 reference images in one checkpoint, coupling a Mistral-3 24B vision-language model
with a rectified flow transformer. The company was
[founded in 2024 by Robin Rombach, Patrick Esser and Andreas Blattmann, the original creators of Stable Diffusion](https://venturebeat.com/ai/black-forest-labs-launches-flux-2-ai-image-models-to-challenge-nano-banana),
and is [based in Freiburg, Germany](https://salesforceventures.com/perspectives/welcome-black-forest-labs/);
it calls the predecessor FLUX.1 [dev] [the most popular open image model globally](https://bfl.ai/blog/flux-2).
FLUX.2 [dev] is under a non-commercial license; commercial use needs a license from Black Forest
Labs.

## License

FLUX Non-Commercial License 2.1 (`licenses/source-0-LICENSE.txt`).
