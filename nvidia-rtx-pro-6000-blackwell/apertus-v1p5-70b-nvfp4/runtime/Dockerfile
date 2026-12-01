# vllm-apertus-swissai-patched: official swiss-ai Apertus 1.5 vLLM image
# (ghcr.io/swiss-ai/vllm_apertus_1.5_release, built from
# github.com/swiss-ai/vllm branch apertus-in-tree-parsers) with one file
# patched to fix a streaming tool-call leak.
#
# Bug: in streaming mode, when Apertus emits a direct tool call with no
# preceding deliberation block, ApertusReasoningParser.is_reasoning_end_streaming
# (inherited, unoverridden) only checks for the deliberation END token, which
# never arrives if there was no START token either -- so
# DelegatingParser.parse_delta() (vllm/parser/abstract_parser.py) never
# transitions out of "reasoning phase", the already-correct ApertusToolParser
# never runs, and the raw <|tools_prefix|>[...] text leaks into the
# client-visible content field. Root-caused and reproduced live 2026-08-07
# via app/backend/scripts/capability_test.py TEST_TYPE=tools in stream mode.
# Confirmed present at the swiss-ai fork's current HEAD too, not just our
# pinned commit.
#
# Fix: adds ApertusReasoningParser.is_reasoning_end_streaming(), see
# patches/apertus_reasoning_parser.py for the full diff context.

# NOTE: this image installs vLLM as an editable/dev checkout at
# /workspace/vllm (pip show vllm -> Location: /workspace/vllm), and
# /workspace/vllm is FIRST on sys.path -- ahead of the site-packages
# /opt/venv/.../vllm directory, which contains only metadata/compiled
# extensions for this install. `import vllm` resolves to
# /workspace/vllm/vllm/, so the patched .py file must be copied there, not
# into site-packages (verified live: copying to site-packages only had the
# patch silently unused, root-caused 2026-08-07 via
# ReasoningParserManager.get_reasoning_parser('apertus').__module__.__file__
# in a fresh python3 process inside the running container).
FROM ghcr.io/swiss-ai/vllm_apertus_1.5_release@sha256:d85533f251c8272218ae2e519510836376e5a335b44f2204f193018e37753bc6

COPY patches/apertus_reasoning_parser.py /workspace/vllm/vllm/reasoning/apertus_reasoning_parser.py

# Sanity check: confirm the class actually resolved via vLLM's own registry
# (the same lazy-import path the running server uses) carries the override,
# not just that some importable module defines the method name (the base
# ReasoningParser class already defines is_reasoning_end_streaming, so a
# plain hasattr() check passes even on the unpatched file -- this bit us in
# the first build).
RUN python3 -c "\
from vllm.reasoning import ReasoningParserManager; \
cls = ReasoningParserManager.get_reasoning_parser('apertus'); \
assert 'is_reasoning_end_streaming' in cls.__dict__, f'patch did not apply -- resolved class is {cls.__module__}'; \
print('OK: patch applied, resolved from', cls.__module__)"
