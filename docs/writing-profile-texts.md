# Writing a profile's texts

A profile has texts that people read: `display.short_description` and `released_at` in
`ai-deploy.yaml`, and the profile's `README.md`. The platform shows them in its model list,
and the public website builds its model pages from them. This page says how this catalog
writes them. It is this catalog's style, not a part of the profile format: the format is in
[`spec/`](../spec/README.md).

## The short description

`display.short_description` tells the model's story to someone who decides which model to
use, not to the engineer who deploys it.

- **Say who made the model, when, and what it is known for.** Find the fact that makes the
  model worth a look: a first, an independent ranking, a memorable property. Search the web
  for it; do not write from memory.
- **Leave every deployment detail out:** the GPU and the number of GPUs, the context length
  of the profile, the quantization, the engine, memory, speculative decoding. These are in
  `display.subtitle` and in the README.
- **Write one or two plain sentences, about 150 to 250 characters.** Catchy, and true.
- **Claim "first", "largest" or "best" only when a source says so,** and say when: "when its
  weights came out in June 2026". A result the vendor measured is called the vendor's ("in
  Baidu's own tests").
- **Use the same text for every profile of one model.** The profiles differ in the subtitle.
- **Keep the modality keywords.** The platform derives its modality filters from words in
  this text: `rerank`, `audio`, `transcription`, `ocr`. A text for such a model contains its
  word, and an edit does not add or drop one by accident.
- **No list of the license's territory exclusions.** They are in the README's license
  section.

Examples from this catalog:

> Moonshot AI's 2.8-trillion-parameter flagship: the highest-ranked open-weight model on
> Artificial Analysis' Intelligence Index when its weights came out in November 2026, and
> within a point of Claude Opus 5.5 on coding-agent tasks.

> Switzerland's own AI model, built by EPFL, ETH Zurich and CSCS on the Alps supercomputer:
> one of the world's largest fully open language models, with public weights, data and code,
> trained on more than 1,000 languages including Swiss German and Romansh.

> Baidu's compact OCR and document parsing model: at 0.9 billion parameters it set a
> state-of-the-art 96.33% on OmniDocBench v1.6 in May 2026, reading text, tables, formulas,
> charts and seals in 111 languages.

Not like this: "NVFP4 quantization with a 1M context on one GPU, served by SGLang with MTP."
Every part of it is a deployment detail.

## Sources

- Every fact in the short description has a link to its source in the README's "The model"
  section.
- Every fact about the model in the README has its link in the sentence that states it.
- A claim with no source stays out.
- Every number about the deployment comes from the profile's own files: `ai-deploy.yaml`,
  the benchmark files, the journal.

## `released_at`

The day the original weights became public, with its source in the README. It is not the
day the repository was created, and not the day of a quantization or of this profile.

## The README

A new profile has all of these sections, in this order. The journal is fresh when a profile
is new, so the sections that summarise it are written then. Full examples:
[`nvidia-rtx-pro-6000-blackwell/apertus-v1p5-70b-nvfp4`](../nvidia-rtx-pro-6000-blackwell/apertus-v1p5-70b-nvfp4/README.md)
and
[`nvidia-b300/kimi-k3-1-pro-mxfp4-8x`](../nvidia-b300/kimi-k3-1-pro-mxfp4-8x/README.md).

| Section | What it holds |
|---|---|
| Title | The model's name, then in brackets what marks this profile, ending with the GPUs: `# Apertus v1.5 8B (NVFP4, one RTX PRO 6000 Blackwell)`. |
| Opening paragraph | The checkpoint as a link pinned to its revision, whose quantization of whose model it is, the GPUs with their number, the engine. |
| `## This profile` | A table: GPUs, GPU memory booked and at the benchmark's peak, KV cache, tokens per request, requests at once, CPU and host memory limits. |
| `## The model` | The model's story with its sources: publisher and date, size and architecture, inputs and outputs, what independent tests and the vendor's own tests say. |
| `## Does it fit` | The memory in parts, what is left, and what does not fit. |
| `## Speed on <the GPUs>` | The benchmark file by name, one row per workload, a short comment. |
| `## Settings that differ from the recipe` | The recipe by link, then one bullet per difference with its reason. |
| `## How we deployed it` | The journal's story in 150 to 300 words, in the order of time, with dates: what was tried, what failed, what made the difference. |
| `## Image` | The pinned image and what is patched in it. Only when the image is not the engine's own. |
| `## License` | The license files in `licenses/` and what they allow. |

A section for something only this profile has (for example "The n-gram table on disk") goes
after "The model".

Many older profiles have the short form only: title, opening paragraph, "The model" and
"License". A session that measures such a profile again adds the other sections.

Not in a README:

- A warning box or an "Experimental" box. `display.maturity` states the maturity.
- Names of machines, customers or people.
- Words of praise that no source backs.
- Em dashes and en dashes in the text.
- "See above" for something the website does not show: the website shows "The model" and
  "How we deployed it" without the other sections, so each of the two reads alone.

## Language

The catalog is in English. Translations are kept by the website, not here.
