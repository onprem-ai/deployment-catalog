# JEV 9B (BF16, System 1 decisions, one RTX PRO 6000 Blackwell)

[`autotrust/JEV-9B`](https://huggingface.co/autotrust/JEV-9B/tree/d7bf1c0051f78e3a7bd5bbb90add79bfd769079b),
AutoTrust AI's release with its decision adapter, on one RTX PRO 6000 Blackwell GPU with vLLM.
The repository has since been renamed `autotrust/AutoTrust-Decider-Mini-9B`; the old name
redirects.

## The model

AutoTrust AI, the company behind ScienceGuru,
[open-sourced the model on 2026-09-24](https://autotrust.ai/blog/jev-open-weights-calibrated-decisions)
as an independent student of TypeSafe Jev 1.13, a closed, hosted decision model by TypeSafe AI,
with which it is not affiliated. It keeps Qwen3.5-9B unchanged and adds a small trained block,
40.2M parameters, that answers yes/no, choice among 2 to 16 options and 0 to 5 rating questions
in one forward pass with calibrated probabilities, while the untouched base model still handles
text generation and reasoning ([model card](https://huggingface.co/autotrust/JEV-9B)). On
held-out questions labelled with Jev 1.13's own output distributions its answers differ from the
teacher's by a mean KL divergence of about 0.019; the card warns that it also copies the
teacher's mistakes ([model card](https://huggingface.co/autotrust/JEV-9B)).

## License

Apache License 2.0, in `licenses/source-0-LICENSE.txt`.
