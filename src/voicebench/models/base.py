from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any

import numpy as np


@dataclass(frozen=True)
class SynthesisResult:
    audio: np.ndarray
    sample_rate: int
    generation_s: float
    first_audio_s: float | None
    delivery_mode: str
    metadata: dict[str, Any]


class TTSPipeline(ABC):
    model_name: str
    language: str
    revision: str
    license_name: str

    @abstractmethod
    def synthesize(self, text: str) -> SynthesisResult:
        """Synthesize one utterance and return audio plus inference-only timings."""

