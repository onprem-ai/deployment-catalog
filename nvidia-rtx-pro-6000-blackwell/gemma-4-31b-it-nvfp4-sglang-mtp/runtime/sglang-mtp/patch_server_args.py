"""Patch _resolve_speculative_algorithm_alias in server_args.py.

Replaces the AutoConfig.from_pretrained() call with direct JSON parsing of
config.json. This avoids the transformers CONFIG_MAPPING lookup which fails
for custom model types like 'gemma4_assistant' that aren't registered in
transformers (even 5.6.0 doesn't include it).

Run at Docker build time:
    python3 patch_server_args.py
"""

import re
import sys
from pathlib import Path


def find_server_args() -> Path:
    import sglang.srt.server_args as mod
    return Path(mod.__file__)


OLD_FUNCTION = '''    is_gemma4_draft = False
    if speculative_draft_model_path:
        from transformers import AutoConfig

        cfg = AutoConfig.from_pretrained(
            speculative_draft_model_path, trust_remote_code=trust_remote_code
        )
        is_gemma4_draft = "Gemma4AssistantForCausalLM" in (
            getattr(cfg, "architectures", None) or []
        )'''

NEW_FUNCTION = '''    is_gemma4_draft = False
    if speculative_draft_model_path:
        import json
        from pathlib import Path as _Path

        # Read config.json directly instead of AutoConfig.from_pretrained.
        # AutoConfig fails for custom model_types like 'gemma4_assistant'
        # that aren't in transformers CONFIG_MAPPING.
        _cfg_path = _Path(speculative_draft_model_path) / "config.json"
        if _cfg_path.exists():
            _cfg_dict = json.loads(_cfg_path.read_text())
        else:
            from huggingface_hub import hf_hub_download
            _dl = hf_hub_download(speculative_draft_model_path, "config.json")
            _cfg_dict = json.loads(_Path(_dl).read_text())
        is_gemma4_draft = "Gemma4AssistantForCausalLM" in (
            _cfg_dict.get("architectures") or []
        )'''


def main() -> None:
    path = find_server_args()
    src = path.read_text()

    if OLD_FUNCTION not in src:
        if "Gemma4AssistantForCausalLM" in src and "json.loads" in src:
            print("Already patched.")
            return
        print(f"ERROR: Could not find expected code block in {path}", file=sys.stderr)
        sys.exit(1)

    patched = src.replace(OLD_FUNCTION, NEW_FUNCTION, 1)
    path.write_text(patched)
    print(f"Patched {path}")


if __name__ == "__main__":
    main()
