# 2026-11-28 Four Python files instead of seven

**Hardware:** 1 × NVIDIA RTX PRO 6000 Blackwell Server Edition. Image, weights and compose
file unchanged.

The deploy profile checker warns (`model.weights-executable-files`) that the `code` download
holds seven Python files, and asks to remove every one the engine does not need and to review
the rest.

## Which files the engine needs

Started as a plain container with the profile's command and a chosen subset of the files:

| Files beside `config.json` | `--trust-remote-code` | Result |
|---|---|---|
| none | yes | does not start: `Failed to load the processor` (2026-11-27) |
| `processing_bailingmm2.py`, `image_processing_bailingmm2.py`, `bailingmm_utils.py`, `bailingmm_utils_video.py` | yes | ready in 230 s; image input correct; 24 of 24 known answers; thinking on and off; two parallel tool calls and an answer from their results; a hidden code at 30,197 prompt tokens |
| the same four | no | does not start: `contains custom code which must be executed … pass trust_remote_code=True` |

- `preprocessor_config.json` names the two processor classes (`auto_map`); `processing_bailingmm2.py`
  imports the two `bailingmm_utils` files. That is the whole set.
- Not needed: `modeling_bailing_moe_v3_vl.py` (2,756 lines; vLLM has its own implementation
  of the model), `configuration_bailing_moe_v3_vl.py`, `tokenization_bailing.py` (the
  tokenizer is a `PreTrainedTokenizerFast`).

## The four files, read in full

Image, video and chat preprocessing. No subprocess, `eval` or `exec`, pickle, disk write,
telemetry or credential read; no code at import beyond definitions and the two points below.

- **Helpers that fetch.** `bailingmm_utils.py` `fetch_image` / `fetch_image_wo_resize`
  (lines 106-173) and `fetch_audio` (175-194), and the video loaders in
  `bailingmm_utils_video.py`, take a string and fetch it: `requests.get` for `http(s)://`
  (no timeout, no allowlist), `Image.open` for `file://` or a bare path. They are reached
  through `process_vision_info`, not through the processor's `__call__`, which the engine
  uses with decoded images. Nothing in the files enforces that the engine never passes a
  string.
- **Environment values parsed at import.** `bailingmm_utils_video.py` (lines 484-497) reads
  `FRAME_FACTOR`, `MAX_FPS`, `MAX_TOKENS`, `MIN_PATCHES_PER_FRAME`, `MAX_PATCHES_PER_FRAME`
  and others with `int()` / `float()`: a container environment that sets one of these names
  to a non-number stops the start.
- Third-party modules they import: `cv2`, `torchaudio`, `requests`, `tqdm`, `packaging`
  beside `torch`, `torchvision`, `transformers`, `numpy` and `PIL`; the image has them.

## Through the platform

`ai-deploy.yaml` lists the four files. Deployed from the drafts catalog: ready in 4.1 minutes,
`/tmp/model` holds exactly the four `.py` files; image input correct; 24 of 24 known answers;
tool calls; a hidden code at 61,462 prompt tokens.

The checker's warning stays, now for four files: the engine cannot load this model's
processor without them. The compose file is unchanged, so the benchmark files still describe
the profile.
