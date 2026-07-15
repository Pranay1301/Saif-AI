from __future__ import annotations

from pathlib import Path


def create_pipeline(model: str, language: str, config: dict, root: Path, device: str = "cpu"):
    if model == "kokoro":
        from voicebench.models.kokoro import KokoroPipeline

        return KokoroPipeline(language, config[model], device=device)
    if model == "mms":
        from voicebench.models.mms import MMSPipeline

        return MMSPipeline(language, config[model], device=device)
    if model == "xtts":
        from voicebench.models.xtts import XTTSPipeline

        return XTTSPipeline(language, config[model], root=root, device=device)
    if model == "chatterbox":
        from voicebench.models.chatterbox import ChatterboxPipeline

        return ChatterboxPipeline(language, config[model], root=root, device=device)
    raise ValueError(f"Unknown model: {model}")


def validate_pair(model: str, language: str, config: dict) -> None:
    if model not in config or "languages" not in config[model]:
        raise ValueError(f"No language configuration for model {model}")
    if language not in config[model]["languages"]:
        supported = ", ".join(sorted(config[model]["languages"]))
        raise ValueError(f"{model} does not support {language}; configured languages: {supported}")
