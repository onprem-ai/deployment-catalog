# SGLang Gemma4 MTP + streaming tool-call index fix

**Image:** `onpremai/sglang-gemma4-mtp:bcf8d100-toolidx`
**Base:** `onpremai/sglang-gemma4-mtp:bcf8d100` (digest-pinned, see `../sglang-mtp/`)

## Why this image exists

SGLang's `Gemma4Detector` (`--tool-call-parser gemma4`) streams the OpenAI
`tool_calls[].index` as the tool's position in the request's `tools` list
instead of the call's position in the response. Strict clients such as the
official openai SDK then:

- crash (`IndexError`) when two different tools are called in parallel
  (e.g. index `0, 4` instead of `0, 1`);
- merge two calls of the same tool into one (index `0, 0`), producing
  `get_weatherget_weather` with concatenated arguments.

Non-streaming responses are correct (serving_chat renumbers them). Seen on
`gemma-4-31b-it`. Upstream: issue
[sglang#25073](https://github.com/sgl-project/sglang/issues/25073) (closed as
inactive), fix PRs [#23081](https://github.com/sgl-project/sglang/pull/23081)
(closed stale) and [#38198](https://github.com/sgl-project/sglang/pull/38198)
(open). The bug is still present on SGLang `main` as of 2026-10-27.

## What this image does

Patches one file, `sglang/srt/function_call/gemma4_detector.py`, with
`patch_gemma4_tool_index.py`: `tool_index` becomes `self.current_tool_id`
(streaming) / the call's enumeration position (non-streaming) -- the same
change as upstream PR #23081 and the behaviour of SGLang's other detectors.
The patch fails the build if the source does not match exactly.

Tests (no GPU, no sglang install; `pytest` and `pydantic`): `pytest test_patch_gemma4_tool_index.py`
in this directory runs the vendored upstream detector (`fixtures/sglang_bcf8d100/`) before and
after the patch.
End-to-end check on a node: stream a chat completion that calls two tools
and check that the streamed `tool_calls[].index` values are `0, 1`.

## Build

```bash
./build.sh          # build locally
./build.sh --push   # build and push to Docker Hub, prints the digest to pin
```

## When to retire this image

When an SGLang release contains the fix (PR #38198 or equivalent) and the
Gemma4 MTP catalog entry moves to that release, drop this overlay.
