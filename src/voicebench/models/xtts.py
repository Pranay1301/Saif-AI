from __future__ import annotations

import time
import os
import hashlib
from pathlib import Path

import numpy as np

from voicebench.models.base import SynthesisResult, TTSPipeline


class XTTSPipeline(TTSPipeline):
    model_name = "xtts"
    license_name = "Coqui-Public-Model-License"

    def __init__(
        self,
        language: str,
        config: dict,
        root: Path,
        device: str = "cpu",
    ) -> None:
        from TTS.api import TTS

        self.language = language
        self.model_id = config["model_id"]
        self.model_card_revision = config["model_card_revision"]
        self.reference_audio = root / config["reference_audio"]
        if not self.reference_audio.exists():
            raise FileNotFoundError(f"Reference audio not found: {self.reference_audio}")
        self.tts = TTS(self.model_id, progress_bar=False).to(device)
        checkpoint_candidates = sorted(
            Path(os.environ.get("TTS_HOME", root / ".cache" / "tts")).rglob("model.pth")
        )
        if not checkpoint_candidates:
            raise FileNotFoundError("Could not locate the downloaded XTTS model.pth")
        digest = hashlib.sha256()
        with checkpoint_candidates[-1].open("rb") as handle:
            for block in iter(lambda: handle.read(1024 * 1024), b""):
                digest.update(block)
        self.checkpoint_sha256 = digest.hexdigest()
        self.revision = f"sha256:{self.checkpoint_sha256}"

    def synthesize(self, text: str) -> SynthesisResult:
        started = time.perf_counter()
        audio = self.tts.tts(
            text=text,
            speaker_wav=str(self.reference_audio),
            language=self.language,
            split_sentences=False,
        )
        finished = time.perf_counter()
        return SynthesisResult(
            audio=np.asarray(audio, dtype=np.float32),
            sample_rate=int(self.tts.synthesizer.output_sample_rate),
            generation_s=finished - started,
            first_audio_s=None,
            delivery_mode="batch",
            metadata={
                "model_id": self.model_id,
                "model_card_revision": self.model_card_revision,
                "checkpoint_sha256": self.checkpoint_sha256,
                "reference_audio": str(self.reference_audio),
            },
        )
