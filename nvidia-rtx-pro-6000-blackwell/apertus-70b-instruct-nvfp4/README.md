# Apertus 70B Instruct (NVFP4, one RTX PRO 6000 Blackwell)

[`bg-digitalservices/Apertus-70B-Instruct-2509-NVFP4`](https://huggingface.co/bg-digitalservices/Apertus-70B-Instruct-2509-NVFP4/tree/58da8e79635b4ac8f8c0800210292a78a442c33e),
an NVFP4 quantization of Swiss AI's `swiss-ai/Apertus-70B-Instruct-2509`, on one RTX PRO 6000
Blackwell GPU with vLLM.

## The model

On 2 September 2025,
[EPFL, ETH Zurich and the Swiss National Supercomputing Centre (CSCS) released Apertus](https://ethz.ch/en/news-and-events/eth-news/news/2025/09/press-release-apertus-a-fully-open-transparent-multilingual-language-model.html),
which they call Switzerland's first large-scale, open, multilingual language model, in sizes of
8B and 70B parameters. Its architecture, weights, training data and methods are all openly
accessible, and it was trained on 15 trillion tokens across more than 1,000 languages
([ETH Zurich](https://ethz.ch/en/news-and-events/eth-news/news/2025/09/press-release-apertus-a-fully-open-transparent-multilingual-language-model.html)).
The [model card](https://huggingface.co/swiss-ai/Apertus-70B-Instruct-2509) lists 1,811 natively
supported languages and says the training respected data owners' opt-outs, even retroactively.

## License

Apache License 2.0 (`licenses/source-0-LICENSE.txt`), copyright the Swiss AI team.
