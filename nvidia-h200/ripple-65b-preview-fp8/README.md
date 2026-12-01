# Ripple 65B Preview (FP8, DFlash2, one H200)

Ricursive's [`ricursiveAI/Ripple-65B-Preview`](https://huggingface.co/ricursiveAI/Ripple-65B-Preview/tree/b172323ffd63e62de9ce1ba3830dfffe493c7671),
quantized to FP8 at load, with Ricursive's DFlash2 drafter
[`ricursiveAI/Ripple-65B-Preview-DFlash2`](https://huggingface.co/ricursiveAI/Ripple-65B-Preview-DFlash2/tree/35609b3be3dd08a822b3ba1257c1ea5dd6f87632),
on one H200 GPU with vLLM.

## The model

Ripple-65B Preview was released on 4 November 2026 by
[Ricursive Intelligence](https://www.ricursive.com/ripple), a Palo Alto lab
[founded by Anna Goldie and Azalia Mirhoseini, who pioneered AI for chip design with AlphaChip](https://www.prnewswire.com/news-releases/ricursive-intelligence-launches-frontier-ai-lab-to-transform-semiconductor-design-and-accelerate-path-toward-artificial-superintelligence-302630776.html)
as [former Google researchers](https://www.wsj.com/tech/this-ai-startup-wants-to-remake-the-800-billion-chip-industry-f43f8241).
It is [Ricursive's first model](https://huggingface.co/ricursiveAI/Ripple-65B-Preview), and
[a general-purpose variant of the model behind its chip design platform, trained from scratch on 12 trillion tokens for a full R&D cost of $32 million](https://www.ricursive.com/ripple).
Ricursive reports [80.5 on Terminal-Bench 2.1, the best score among U.S. open-weight models](https://www.ricursive.com/ripple);
[VentureBeat notes](https://venturebeat.com/technology/ex-googlers-new-apache-2-0-model-ripple-65b-preview-claims-the-u-s-open-coding-lead-on-two-major-benchmarks)
that the lead is over selected U.S. rivals and that the model trails others on some tests. The
[model card](https://huggingface.co/ricursiveAI/Ripple-65B-Preview) describes a dense 65B
transformer with a context of up to 1,048,576 tokens, under Apache 2.0.

## License

Apache 2.0: `licenses/source-0-LICENSE.txt` for the weights, `licenses/source-1-LICENSE.txt` for
the drafter.
