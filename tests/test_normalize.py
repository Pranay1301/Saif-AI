from voicebench.normalize import normalize_transcript, word_error_rate


def test_english_punctuation_and_case() -> None:
    assert normalize_transcript("Hello, WORLD!", "en") == "hello world"


def test_arabic_diacritics_and_alef() -> None:
    assert normalize_transcript("إِنَّ آلْعَرَبِيَّةَ", "ar") == "ان العربية"


def test_exact_wer_is_zero() -> None:
    assert word_error_rate("कृपया मेरा ऑर्डर", "कृपया मेरा ऑर्डर।", "hi") == 0.0


def test_wer_detects_substitution() -> None:
    assert word_error_rate("one two three", "one four three", "en") == 1 / 3

