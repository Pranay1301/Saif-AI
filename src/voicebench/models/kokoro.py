from __future__ import annotations

import time

import numpy as np
import torch

from voicebench.models.base import SynthesisResult, TTSPipeline


class KokoroPipeline(TTSPipeline):
    model_name = "kokoro"
    license_name = "Apache-2.0"

    def __init__(self, language: str, config: dict, device: str = "cpu") -> None:
        from huggingface_hub import hf_hub_download
        from kokoro import KModel, KPipeline

        language_config = config["languages"][language]
        self.language = language
        self.revision = config["revision"]
        self.model_id = config["model_id"]
        self.voice_name = language_config["voice"]
        self.lang_code = language_config["lang_code"]
        model_path = hf_hub_download(
            self.model_id, "kokoro-v1_0.pth", revision=self.revision
        )
        config_path = hf_hub_download(self.model_id, "config.json", revision=self.revision)
        voice_path = hf_hub_download(
            self.model_id, f"voices/{self.voice_name}.pt", revision=self.revision
        )
        model = KModel(repo_id=self.model_id, config=config_path, model=model_path).to(device).eval()
        self.pipeline = KPipeline(
            lang_code=self.lang_code,
            repo_id=self.model_id,
            model=model,
            device=device,
        )
        self.voice = torch.load(voice_path, map_location="cpu", weights_only=True)

    def synthesize(self, text: str) -> SynthesisResult:
        started = time.perf_counter()
        first_audio_s = None
        chunks = []
        for result in self.pipeline(text, voice=self.voice, speed=1.0):
            if first_audio_s is None:
                first_audio_s = time.perf_counter() - started
            chunks.append(result.audio.detach().cpu().numpy())
        finished = time.perf_counter()
        if not chunks:
            raise RuntimeError("Kokoro returned no audio chunks")
        return SynthesisResult(
            audio=np.concatenate(chunks).astype(np.float32),
            sample_rate=24_000,
            generation_s=finished - started,
            first_audio_s=first_audio_s,
            delivery_mode="streaming_chunks",
            metadata={"model_id": self.model_id, "voice": self.voice_name},
        )
