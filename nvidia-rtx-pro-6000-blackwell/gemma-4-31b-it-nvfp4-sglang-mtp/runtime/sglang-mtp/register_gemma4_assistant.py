"""Register 'gemma4_assistant' model type in transformers CONFIG_MAPPING.

Installed into site-packages so it runs on Python startup via .pth import.
This allows AutoConfig.from_pretrained() to handle drafter models with
model_type='gemma4_assistant' (e.g., google/gemma-4-31B-it-assistant).

The gemma4_assistant config is structurally identical to gemma4 -- it uses
the same config class (Gemma4Config) with different architectures.
"""

try:
    from transformers.models.auto.configuration_auto import CONFIG_MAPPING
    from transformers.models.gemma4.configuration_gemma4 import Gemma4Config

    if "gemma4_assistant" not in CONFIG_MAPPING:
        CONFIG_MAPPING._extra_content["gemma4_assistant"] = Gemma4Config
except Exception:
    pass
