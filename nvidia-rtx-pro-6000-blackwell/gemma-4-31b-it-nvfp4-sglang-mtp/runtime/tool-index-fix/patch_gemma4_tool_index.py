"""Fix the streamed tool_calls[].index of SGLang's Gemma4Detector.

Bug: Gemma4Detector fills ToolCallItem.tool_index with the tool's position in
the request's `tools` list (self._tool_indices.get(name)). serving_chat sends
that value as the OpenAI streaming `tool_calls[].index`, which must count the
calls in the response (0, 1, 2, ...). The openai SDK then crashes (two
different tools -> index 0, 4) or merges two calls of the same tool into one
(index 0, 0). Seen on gemma-4-31b-it; upstream issue
sgl-project/sglang#25073, unmerged fix PRs #23081 / #38198.

Fix (the same change as upstream PR #23081): use the detector's own call
counter self.current_tool_id, which it already increments once per
`call:name{`, for both the name chunk and the arguments chunk; use the call's
enumeration position in the non-streaming path. This matches how SGLang's
other detectors (BaseFormatDetector, qwen3_coder, pythonic, lfm2, ...) already
behave. Unknown-tool handling is unchanged: gemma4 never filtered unknown
names, and the old -1 sentinel only reached the client as an invalid index.

Each replacement must match exactly once, otherwise the build fails loudly so a
base-image bump that changes the detector cannot silently ship without the fix.

Usage (Docker build time):
    python3 patch_gemma4_tool_index.py            # patches the installed sglang
    python3 patch_gemma4_tool_index.py FILE.py    # patches the given file
"""

import sys
from pathlib import Path

PATCH_MARKER = "# onprem-ai: tool_index counts calls in the response (sglang#25073)"

# (old, new) pairs, applied in order; each `old` must occur exactly once.
SOURCE_REPLACEMENTS: list[tuple[str, str]] = [
    (
        "            tool_indices = self._get_tool_indices(tools)\n"
        "            for func_name, args_str in matches:\n"
        "                arguments = _parse_gemma4_args(args_str)\n"
        "                calls.append(\n"
        "                    ToolCallItem(\n"
        "                        tool_index=tool_indices.get(func_name, -1),\n",
        f"            {PATCH_MARKER}\n"
        "            for call_position, (func_name, args_str) in enumerate(matches):\n"
        "                arguments = _parse_gemma4_args(args_str)\n"
        "                calls.append(\n"
        "                    ToolCallItem(\n"
        "                        tool_index=call_position,\n",
    ),
    (
        "                                calls.append(\n"
        "                                    ToolCallItem(\n"
        "                                        tool_index=self._tool_indices.get(\n"
        "                                            func_name, -1\n"
        "                                        ),\n",
        f"                                {PATCH_MARKER}\n"
        "                                calls.append(\n"
        "                                    ToolCallItem(\n"
        "                                        tool_index=self.current_tool_id,\n",
    ),
    (
        "                            calls.append(\n"
        "                                ToolCallItem(\n"
        "                                    tool_index=self._tool_indices.get(\n"
        "                                        self.current_func_name, -1\n"
        "                                    ),\n",
        f"                            {PATCH_MARKER}\n"
        "                            calls.append(\n"
        "                                ToolCallItem(\n"
        "                                    tool_index=self.current_tool_id,\n",
    ),
]


class UnexpectedDetectorSourceError(Exception):
    """The detector source does not look like the version this patch targets."""


def patch_gemma4_detector_source(source: str) -> str:
    """Return the patched source; already-patched source is returned unchanged."""
    if PATCH_MARKER in source:
        return source
    for old, new in SOURCE_REPLACEMENTS:
        occurrences = source.count(old)
        if occurrences != 1:
            raise UnexpectedDetectorSourceError(
                f"expected exactly 1 occurrence of the block starting "
                f"{old.strip().splitlines()[0]!r}, found {occurrences}"
            )
        source = source.replace(old, new, 1)
    return source


def patch_gemma4_detector_file(path: Path) -> bool:
    """Patch the file in place. Returns True if it changed, False if already patched."""
    original = path.read_text()
    patched = patch_gemma4_detector_source(original)
    if patched == original:
        return False
    path.write_text(patched)
    return True


def find_installed_gemma4_detector() -> Path:
    import sglang.srt.function_call.gemma4_detector as detector_module

    return Path(detector_module.__file__)


def main() -> None:
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else find_installed_gemma4_detector()
    try:
        changed = patch_gemma4_detector_file(path)
    except UnexpectedDetectorSourceError as exc:
        print(f"ERROR: cannot patch {path}: {exc}", file=sys.stderr)
        sys.exit(1)
    print(f"{'Patched' if changed else 'Already patched'}: {path}")


if __name__ == "__main__":
    main()
