# DeepSeek V4 Flash 0731 (DSpark, two RTX PRO 6000 Blackwell)

[`deepseek-ai/DeepSeek-V4-Flash-0731`](https://huggingface.co/deepseek-ai/DeepSeek-V4-Flash-0731/tree/7872f01b1d1fe23eabc4c98b48bffcef5a386062),
DeepSeek's official release of V4 Flash with its DSpark speculative decoding module attached, on
two RTX PRO 6000 Blackwell GPUs.

## The model

DeepSeek released the V4 preview with open weights on 2026-04-24: V4-Pro with 1.6T parameters and
[V4-Flash with 284B parameters, 13B of them active per token](https://www.deepseek.com/en/news/v4-preview/),
both with a one-million-token context. On 2026-07-31 it
[made DeepSeek-V4-Flash-0731 the official release](https://api-docs.deepseek.com/updates/): the
same architecture and size as the preview, only post-trained again, with much stronger agent
capabilities; the weights appeared on Hugging Face
[the same day](https://huggingface.co/blog/ResterChed/deepseek-v4-flash-official-release). In
DeepSeek's table it scores higher than the V4-Pro preview on all nine agent benchmarks
([model card](https://huggingface.co/deepseek-ai/DeepSeek-V4-Flash-0731)), a model with more than
five times its total parameters
([PC Watch](https://pc.watch.impress.co.jp/docs/news/2129680.html)), while staying behind Claude
Opus 4.8 on all nine.

## License

MIT License (`licenses/source-0-LICENSE.txt`), copyright DeepSeek.
