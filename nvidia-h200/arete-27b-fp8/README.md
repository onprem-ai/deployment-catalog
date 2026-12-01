# Arete 27B (FP8, DFlash2, one H200)

Nous Research's
[`NousResearch/Arete-27B`](https://huggingface.co/NousResearch/Arete-27B/tree/108f0afbdcfaa1ceeda4a635004304dfff6d4da2),
quantized to FP8 by vLLM when it loads the official BF16 weights, with the DFlash2 drafter of
Qwen3.8-27B,
[`z-lab/Qwen3.8-27B-DFlash2`](https://huggingface.co/z-lab/Qwen3.8-27B-DFlash2/tree/50307d4c4cde6860d4eee73e2547cd786fe8e8a4),
on one NVIDIA H200 GPU.

## The model

Arete-27B is Nous Research's post-training of Alibaba's Qwen3.8-27B, released on 2026-11-06
([Nous Research releases](https://nousresearch.com/releases)). Nous saw refusals, deflections and
answers framed the way the Chinese Communist Party frames them on politically sensitive topics in
Qwen3.8-27B, and fine-tuned it with supervised training only, using the open model Inkling as
teacher, to reinforce Western values
([Nous Research](https://nousresearch.com/arete)). On Nous' own evaluation of 803 prompts in
seven value categories, judged by an LLM, the share of answers that adopt the Chinese state's
account fell from 22% to 0.9% and the fact score rose from 2.32 to 2.98 out of 5, with no
meaningful regression on the general-capability and agentic benchmarks Nous ran
([model card](https://huggingface.co/NousResearch/Arete-27B)). These are Nous' own figures; it
published the evaluation, with all 803 prompts and the grading scripts, alongside the model
([Nous Research](https://nousresearch.com/arete)).

## License

The model: Apache License 2.0, `licenses/source-0-LICENSE.txt`. The drafter:
`licenses/source-1-LICENSE.txt` (Apache License 2.0).
