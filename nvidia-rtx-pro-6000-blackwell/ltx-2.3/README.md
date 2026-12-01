# LTX-2.3 22B (distilled 1.1, text to video and audio, one RTX PRO 6000 Blackwell)

The `ltx-2.3-22b-distilled-1.1` checkpoint of Lightricks'
[`Lightricks/LTX-2.3`](https://huggingface.co/Lightricks/LTX-2.3/tree/6b5a83e3045eaf8e46cfa0acce512412aa2b9cce),
on one NVIDIA RTX PRO 6000 Blackwell GPU with Lightricks' `ltx-pipelines`.

## The model

LTX-2.3 comes from Lightricks and is an update of LTX-2, a diffusion-transformer foundation model
that [generates synchronized video and audio within a single model](https://huggingface.co/Lightricks/LTX-2.3).
Lightricks published the weights on Hugging Face with its launch on 2026-03-05
([LTX newsroom](https://ltx.io/newsroom/ltx-2-3-offers-creative-intelligence-without-the-cloud-costs));
Lightricks' [release blog post](https://ltx.io/blog/ltx-2-3-release) carries the date
2026-02-23, before the Hugging Face repository existed, so we use the launch date. Lightricks
describes it as generating production-quality video at up to 4K, with a new VAE for finer
detail, better prompt adherence, native portrait video and cleaner audio; the weights are free
to use, and companies with more than 10 million USD in annual revenue need a commercial license
([LTX newsroom](https://ltx.io/newsroom/ltx-2-3-offers-creative-intelligence-without-the-cloud-costs)).
This profile serves the distilled 1.1 checkpoint, an 8-step version of the full model
([model card](https://huggingface.co/Lightricks/LTX-2.3)).

## License

LTX-2 Community License Agreement: `licenses/source-0-LICENSE.txt`.
