from __future__ import annotations

import time
from pathlib import Path

import numpy as np

from voicebench.models.base import SynthesisResult, TTSPipeline


class ChatterboxPipeline(TTSPipeline):
    model_name = "chatterbox"
    license_name = "MIT"

    def __init__(
        self,
        language: str,
        config: dict,
        root: Path,
        device: str = "mps",
    ) -> None:
        from chatterbox.mtl_tts import ChatterboxMultilingualTTS
        from huggingface_hub import snapshot_download

        self.language = language
        self.model_id = config["model_id"]
        self.revision = config["revision"]
        self.code_revision = config["code_revision"]
        self.checkpoint = config["checkpoint"]
        self.max_new_tokens = int(config["max_new_tokens"])
        self.generation = config["generation"]
        self.reference_audio = root / config["reference_audio"]
        if not self.reference_audio.exists():
            raise FileNotFoundError(f"Reference audio not found: {self.reference_audio}")

        checkpoint_dir = snapshot_download(
            repo_id=self.model_id,
            revision=self.revision,
            allow_patterns=[
                "Cangjie5_TC.json",
                "conds.pt",
                "grapheme_mtl_merged_expanded_v1.json",
                "s3gen.pt",
                self.checkpoint,
                "ve.pt",
            ],
        )
        self.tts = ChatterboxMultilingualTTS.from_local(
            checkpoint_dir,
            device=device,
            t3_model=self.checkpoint,
        )
        original_inference = self.tts.t3.inference

        def capped_inference(*args, **kwargs):
            kwargs["max_new_tokens"] = min(
                int(kwargs.get("max_new_tokens", self.max_new_tokens)),
                self.max_new_tokens,
            )
            return original_inference(*args, **kwargs)

        self.tts.t3.inference = capped_inference
        self.tts.prepare_conditionals(
            str(self.reference_audio),
            exaggeration=self.generation["exaggeration"],
        )

    def synthesize(self, text: str) -> SynthesisResult:
        started = time.perf_counter()
        audio = self.tts.generate(
            text,
            language_id=self.language,
            audio_prompt_path=None,
            **self.generation,
        )
        finished = time.perf_counter()
        return SynthesisResult(
            audio=np.asarray(audio.squeeze(0).detach().cpu(), dtype=np.float32),
            sample_rate=int(self.tts.sr),
            generation_s=finished - started,
            first_audio_s=None,
            delivery_mode="batch",
            metadata={
                "model_id": self.model_id,
                "checkpoint": self.checkpoint,
                "code_revision": self.code_revision,
                "max_new_tokens": self.max_new_tokens,
                "reference_audio": str(self.reference_audio),
                "generation": self.generation,
            },
        )
