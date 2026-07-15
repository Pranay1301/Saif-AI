import json
from collections import Counter
from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[1]


def test_five_domains_per_language() -> None:
    cases = [
        json.loads(line)
        for line in (ROOT / "data" / "test_cases.jsonl").read_text().splitlines()
        if line.strip()
    ]
    counts = Counter(case["language"] for case in cases)
    assert counts == {"en": 5, "ar": 5, "hi": 5}
    for language in counts:
        domains = {case["domain"] for case in cases if case["language"] == language}
        assert domains == {"latency", "finance", "healthcare", "travel", "technology"}


def test_configured_benchmark_matrix() -> None:
    config = yaml.safe_load((ROOT / "configs" / "models.yaml").read_text())
    assert set(config["kokoro"]["languages"]) == {"en", "hi"}
    assert set(config["mms"]["languages"]) == {"ar", "hi"}
    assert set(config["xtts"]["languages"]) == {"en", "ar", "hi"}
    assert set(config["chatterbox"]["languages"]) == {"en", "ar", "hi"}
    assert config["chatterbox"]["benchmark_languages"] == ["en", "ar"]
