from __future__ import annotations

import re
import unicodedata


ARABIC_DIACRITICS = re.compile(r"[\u0610-\u061a\u064b-\u065f\u0670\u06d6-\u06ed]")


def normalize_transcript(text: str, language: str) -> str:
    """Normalize only orthographic variants; do not hide lexical ASR errors."""
    value = unicodedata.normalize("NFKC", text).casefold()
    if language == "ar":
        value = ARABIC_DIACRITICS.sub("", value)
        value = value.replace("ـ", "")
        value = re.sub("[إأآٱ]", "ا", value)
    value = "".join(
        " " if unicodedata.category(character)[0] in {"P", "S"} else character
        for character in value
    )
    return " ".join(value.split())


def word_error_rate(reference: str, hypothesis: str, language: str) -> float:
    from jiwer import wer

    normalized_reference = normalize_transcript(reference, language)
    normalized_hypothesis = normalize_transcript(hypothesis, language)
    if not normalized_reference:
        raise ValueError("Reference transcript is empty after normalization")
    return float(wer(normalized_reference, normalized_hypothesis))

