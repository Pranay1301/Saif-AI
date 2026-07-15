from __future__ import annotations

import time

import numpy as np
import torch

from voicebench.models.base import SynthesisResult, TTSPipeline


class MMSPipeline(TTSPipeline):
    model_name = "mms"
    license_name = "CC-BY-NC-4.0"

    def __init__(self, language: str, config: dict, device: str = "cpu") -> None:
        from transformers import AutoTokenizer, VitsModel

        language_config = config["languages"][language]
        self.language = language
        self.model_id = language_config["model_id"]
        self.revision = language_config["revision"]
        self.device = device
        self.tokenizer = AutoTokenizer.from_pretrained(self.model_id, revision=self.revision)
        self.model = VitsModel.from_pretrained(self.model_id, revision=self.revision)
        self.model.to(device).eval()

    def synthesize(self, text: str) -> SynthesisResult:
        started = time.perf_counter()
        inputs = self.tokenizer(text, return_tensors="pt")
        inputs = {key: value.to(self.device) for key, value in inputs.items()}
        with torch.inference_mode():
            audio = self.model(**inputs).waveform.squeeze().detach().cpu().numpy()
        finished = time.perf_counter()
        return SynthesisResult(
            audio=np.asarray(audio, dtype=np.float32),
            sample_rate=int(self.model.config.sampling_rate),
            generation_s=finished - started,
            first_audio_s=None,
            delivery_mode="batch",
            metadata={"model_id": self.model_id},
        )

