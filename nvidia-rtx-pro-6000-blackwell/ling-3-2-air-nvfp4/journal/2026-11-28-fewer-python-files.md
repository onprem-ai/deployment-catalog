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

With the four files in the weights download the checker's warning stayed, for four files.

## The four files in the image

`runtime/Dockerfile`: the vLLM nightly of this profile, by digest, plus the four files fetched
from `inclusionAI/Ling-3.2-air` at `ff099487`, each checked by SHA-256, in
`/opt/ling-processor`. Nothing is compiled or warmed; no kernel cache is in the image. The
image is `onpremai/vllm-ling32:cu134-nightly-a2bcb56-proc1`.

- `ai-deploy.yaml` has one download, primitive-ai's weights; the `code` download is gone.
- The start command links `/opt/ling-processor/*.py` beside the checkpoint's files in
  `/tmp/model`. `--trust-remote-code` stays: the processor is still custom code.
- The checker: 33 rules passed, no warning, no hint.

Deployed through the platform: ready in 4.1 minutes; `/tmp/model` holds the four files from
`/opt/ling-processor`. Image input correct; 24 of 24 known answers; thinking default, off, and
`reasoning_effort` low and high; two parallel tool calls and an answer from both results;
hidden codes at 61,462 and 249,608 prompt tokens (4.3 s and 30.7 s). The same checks through
the API gateway (hidden code at 61,462 tokens).

## Full benchmark on the new compose file

`benchmarks/2026-11-28-2115Z-llmperfbench.yaml` (compose `ef4e48bffb1d…`), 41 minutes, no failed request at
any of 28 levels. **Not a quiet host:** nine minutes into the run another model
(`chandra-ocr-2`) was started on the host's other GPU by someone else and was busy until the
end.

| Workload | 1 request | Plateau concurrency | Best | Quiet host, `0637Z` |
|---|---|---|---|---|
| `max-prefill/1.0.0` | 9,695 prefill tok/s | 8 | 16,856 | 9,758; 8; 17,156 |
| `max-decode/1.1.0` | 150.1 decode tok/s | 12 | 619 | 150; 12; 616 |
| `mixed-load/1.1.0` | 114.0 decode tok/s | 24 | 531 | 140; 12; 553 |

- The figures agree with the quiet-host run within a few percent, except `mixed-load` for one
  request (114 against 140), the workload that ran while the other GPU was busy.
- GPU memory: peak 96,445 MiB (96,453 MiB before); the bookings are unchanged.
- No engine error in the log.

## Not done

- (Done on 2026-11-29: the image is on Docker Hub; the registry answers the digest
  `compose.yaml` pins, `sha256:15119e45…`.)
- The benchmark on a quiet host with this image.
