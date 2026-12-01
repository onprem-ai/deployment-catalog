"""Tests for the SGLang gemma4 tool-call index patch baked into our image.

Bug (sgl-project/sglang#25073): SGLang's Gemma4Detector sets
ToolCallItem.tool_index to the tool's position in the request's `tools` list.
serving_chat streams that value as the OpenAI `tool_calls[].index`, which must
instead count the calls in the response (0, 1, 2, ...). Strict clients (openai
SDK) then crash (case A: index 0, 4) or merge two calls into one (case B:
index 0, 0).

These tests run the REAL upstream detector source (vendored, unmodified, from
the commit our image ships) against minimal stand-ins for the sglang modules it
imports, before and after applying the patch script. No GPU, no sglang install.
"""

import importlib.util
import json
import sys
import types
from pathlib import Path

import pytest
from pydantic import BaseModel, ConfigDict, Field

PATCH_SCRIPT = Path(__file__).resolve().parent / "patch_gemma4_tool_index.py"
UPSTREAM_DETECTOR = Path(__file__).resolve().parent / "fixtures/sglang_bcf8d100/gemma4_detector.py"

TOOLS_IN_REQUEST = ["get_weather", "get_population", "get_country", "get_mayor", "get_time"]


# ---------------------------------------------------------------------------
# Minimal stand-ins for the sglang modules gemma4_detector.py imports
# ---------------------------------------------------------------------------


class ToolCallItem(BaseModel):
    model_config = ConfigDict(strict=True)

    tool_index: int
    name: str | None = None
    parameters: str = ""


class StreamingParseResult(BaseModel):
    model_config = ConfigDict(strict=True)

    normal_text: str = ""
    calls: list[ToolCallItem] = Field(default_factory=list)


class BaseFormatDetector:
    """The parts of sglang's BaseFormatDetector that Gemma4Detector relies on."""

    def __init__(self) -> None:
        self._buffer = ""
        self.prev_tool_call_arr: list = []
        self.current_tool_id = -1
        self.current_tool_name_sent = False
        self.streamed_args_for_tool: list = []

    def _get_tool_indices(self, tools: list) -> dict:
        return {tool.function.name: i for i, tool in enumerate(tools) if tool.function.name}

    def _ends_with_partial_token(self, buffer: str, bot_token: str) -> int:
        for i in range(1, min(len(buffer) + 1, len(bot_token))):
            if bot_token.startswith(buffer[-i:]):
                return i
        return 0


def _install_sglang_stubs(monkeypatch: pytest.MonkeyPatch) -> None:
    modules = {
        name: types.ModuleType(name)
        for name in (
            "sglang",
            "sglang.srt",
            "sglang.srt.entrypoints",
            "sglang.srt.entrypoints.openai",
            "sglang.srt.entrypoints.openai.protocol",
            "sglang.srt.function_call",
            "sglang.srt.function_call.base_format_detector",
            "sglang.srt.function_call.core_types",
        )
    }
    modules["sglang.srt.entrypoints.openai.protocol"].Tool = object
    modules["sglang.srt.function_call.base_format_detector"].BaseFormatDetector = BaseFormatDetector
    core_types = modules["sglang.srt.function_call.core_types"]
    core_types.StreamingParseResult = StreamingParseResult
    core_types.ToolCallItem = ToolCallItem
    core_types._GetInfoFunc = object
    for name, module in modules.items():
        monkeypatch.setitem(sys.modules, name, module)


def _load_module_from_path(name: str, path: Path) -> types.ModuleType:
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _load_detector_class(monkeypatch: pytest.MonkeyPatch, source_path: Path) -> type:
    _install_sglang_stubs(monkeypatch)
    return _load_module_from_path("gemma4_detector_under_test", source_path).Gemma4Detector


@pytest.fixture
def patch_script() -> types.ModuleType:
    return _load_module_from_path("patch_gemma4_tool_index", PATCH_SCRIPT)


@pytest.fixture
def patched_detector_path(tmp_path: Path, patch_script: types.ModuleType) -> Path:
    target = tmp_path / "gemma4_detector.py"
    target.write_text(UPSTREAM_DETECTOR.read_text())
    patch_script.patch_gemma4_detector_file(target)
    return target


def _tools() -> list:
    return [types.SimpleNamespace(function=types.SimpleNamespace(name=n)) for n in TOOLS_IN_REQUEST]


def _gemma4_call(name: str, city: str) -> str:
    return f'<|tool_call>call:{name}{{city:<|"|>{city}<|"|>}}<tool_call|>'


def _stream_tool_indices(detector_class: type, model_output: str, chunk_size: int) -> list[tuple]:
    """Feed the output in chunks; return (tool_index, name, arguments) per emitted item."""
    detector = detector_class()
    tools = _tools()
    emitted = []
    for start in range(0, len(model_output), chunk_size):
        result = detector.parse_streaming_increment(model_output[start : start + chunk_size], tools)
        emitted.extend((c.tool_index, c.name, c.parameters) for c in result.calls)
    return emitted


CASE_A = _gemma4_call("get_weather", "Berlin") + _gemma4_call("get_time", "Berlin")
CASE_B = _gemma4_call("get_weather", "Berlin") + _gemma4_call("get_weather", "Paris")


class TestUpstreamBugIsReproduced:
    """Guards the test itself: the unpatched source must show the customer's bug."""

    def test_case_a_streams_tools_list_position(self, monkeypatch):
        detector_class = _load_detector_class(monkeypatch, UPSTREAM_DETECTOR)
        indices = [i for i, name, _ in _stream_tool_indices(detector_class, CASE_A, 7) if name]
        assert indices == [0, 4]

    def test_case_b_streams_same_index_twice(self, monkeypatch):
        detector_class = _load_detector_class(monkeypatch, UPSTREAM_DETECTOR)
        indices = [i for i, name, _ in _stream_tool_indices(detector_class, CASE_B, 7) if name]
        assert indices == [0, 0]


class TestPatchedDetector:
    @pytest.mark.parametrize("chunk_size", [1, 3, 7, 1000])
    def test_case_a_indices_count_calls(self, monkeypatch, patched_detector_path, chunk_size):
        detector_class = _load_detector_class(monkeypatch, patched_detector_path)
        emitted = _stream_tool_indices(detector_class, CASE_A, chunk_size)
        assert [(i, n) for i, n, _ in emitted if n] == [(0, "get_weather"), (1, "get_time")]

    @pytest.mark.parametrize("chunk_size", [1, 3, 7, 1000])
    def test_case_b_arguments_stay_with_their_call(self, monkeypatch, patched_detector_path, chunk_size):
        detector_class = _load_detector_class(monkeypatch, patched_detector_path)
        emitted = _stream_tool_indices(detector_class, CASE_B, chunk_size)
        arguments_by_index = {i: json.loads(p) for i, n, p in emitted if n is None}
        assert [(i, n) for i, n, _ in emitted if n] == [(0, "get_weather"), (1, "get_weather")]
        assert arguments_by_index == {0: {"city": "Berlin"}, 1: {"city": "Paris"}}

    def test_single_call_to_a_later_tool_is_index_zero(self, monkeypatch, patched_detector_path):
        detector_class = _load_detector_class(monkeypatch, patched_detector_path)
        emitted = _stream_tool_indices(detector_class, _gemma4_call("get_time", "Rome"), 5)
        assert {i for i, _, _ in emitted} == {0}

    def test_non_streaming_indices_count_calls(self, monkeypatch, patched_detector_path):
        detector_class = _load_detector_class(monkeypatch, patched_detector_path)
        result = detector_class().detect_and_parse(CASE_A, _tools())
        assert [(c.tool_index, c.name) for c in result.calls] == [(0, "get_weather"), (1, "get_time")]

    def test_parser_state_resets_between_requests(self, monkeypatch, patched_detector_path):
        """serving_chat builds a new detector per request; indices restart at 0."""
        detector_class = _load_detector_class(monkeypatch, patched_detector_path)
        first = _stream_tool_indices(detector_class, CASE_B, 1000)
        second = _stream_tool_indices(detector_class, CASE_B, 1000)
        assert [i for i, n, _ in first if n] == [i for i, n, _ in second if n] == [0, 1]


class TestPatchScript:
    def test_patch_is_idempotent(self, patch_script, patched_detector_path):
        before = patched_detector_path.read_text()
        patch_script.patch_gemma4_detector_file(patched_detector_path)
        assert patched_detector_path.read_text() == before

    def test_unknown_source_fails_loudly(self, tmp_path, patch_script):
        """A base-image bump that changes the detector must break the build, not skip the fix."""
        target = tmp_path / "gemma4_detector.py"
        target.write_text("class Gemma4Detector:\n    pass\n")
        with pytest.raises(patch_script.UnexpectedDetectorSourceError):
            patch_script.patch_gemma4_detector_file(target)

    def test_patched_source_no_longer_uses_tools_list_position(self, patched_detector_path):
        assert "_tool_indices.get(" not in patched_detector_path.read_text()
        assert "tool_indices.get(func_name" not in patched_detector_path.read_text()
