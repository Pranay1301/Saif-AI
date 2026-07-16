from __future__ import annotations

import csv
import json
import wave
from pathlib import Path

from voicebench.evaluate import load_generation_records
from voicebench.io import file_sha256, load_config, load_jsonl
from voicebench.summarize import summarize


ROOT = Path(__file__).resolve().parents[1]
TRIALS_PER_PAIR = 15


def main() -> None:
    config = load_config(ROOT / "configs" / "models.yaml")
    expected_pairs = {
        (model, language)
        for model in ("chatterbox", "kokoro", "mms", "xtts")
        for language in config[model].get(
            "benchmark_languages", config[model]["languages"]
        )
    }
    records = load_generation_records(ROOT)
    actual_pairs = {(item["model"], item["language"]) for item in records}
    assert actual_pairs == expected_pairs, (actual_pairs, expected_pairs)

    for pair in sorted(expected_pairs):
        pair_records = [
            item for item in records if (item["model"], item["language"]) == pair
        ]
        assert len(pair_records) == TRIALS_PER_PAIR, (pair, len(pair_records))

    assert len({item["audio_path"] for item in records}) == len(records)
    for item in records:
        audio = ROOT / item["audio_path"]
        assert audio.is_file(), audio
        assert file_sha256(audio) == item["audio_sha256"], audio
        with wave.open(str(audio), "rb") as wav:
            assert wav.getnchannels() == 1, audio
            assert wav.getsampwidth() == 2, audio
            assert wav.getnframes() > 0, audio

    asr = load_jsonl(ROOT / "results" / "evaluations" / "asr.jsonl")
    speaker = load_jsonl(ROOT / "results" / "evaluations" / "speaker.jsonl")
    assert len(asr) == len(records), (len(asr), len(records))
    assert len(speaker) == sum(bool(item.get("reference_audio")) for item in records)

    with (ROOT / "results" / "summary.csv").open(encoding="utf-8", newline="") as handle:
        summary = list(csv.DictReader(handle))
    assert {(row["model"], row["language"]) for row in summary} == expected_pairs
    assert all(int(row["successful_trials"]) == TRIALS_PER_PAIR for row in summary)
    summary_by_pair = {(row["model"], row["language"]): row for row in summary}

    computed_summary, _ = summarize(ROOT)
    saved_summary = json.loads(
        (ROOT / "results" / "summary.json").read_text(encoding="utf-8")
    )
    assert saved_summary == computed_summary

    manifest = json.loads(
        (ROOT / "human_eval" / "manifest.json").read_text(encoding="utf-8")
    )["samples"]
    expected_manifest_audio = {
        item["audio_path"] for item in records if item["trial"] == 1
    }
    assert {item["audio_path"] for item in manifest} == expected_manifest_audio
    assert len(manifest) == len(expected_manifest_audio) == 45
    for item in manifest:
        assert file_sha256(ROOT / item["audio_path"]) == item["audio_sha256"]

    failure = json.loads(
        (ROOT / "results" / "failures" / "chatterbox_hi.json").read_text(
            encoding="utf-8"
        )
    )
    assert failure["status"] == "attempted_no_retained_measurement"
    assert not any(
        item["model"] == "chatterbox" and item["language"] == "hi"
        for item in records
    )

    policy = load_config(ROOT / "configs" / "recommendations.yaml")
    assert policy["policy_status"] == "not_production_approved"
    assert set(policy["routes"]) == {"en", "ar", "hi"}
    for language, route in policy["routes"].items():
        pair = tuple(route["evidence_pair"])
        assert pair in summary_by_pair
        assert pair == (route["selected_model"], language)
        assert route["production_status"] == "blocked"
        commercial = route.get("commercial_candidate")
        if commercial:
            assert tuple(commercial["evidence_pair"]) in summary_by_pair
            assert commercial["production_status"] == "blocked"

    visual_paths = {
        "benchmark-hero.svg",
        "latency-comparison.svg",
        "rtf-comparison.svg",
        "speaker-similarity.svg",
        "wer-comparison.svg",
    }
    for filename in visual_paths:
        content = (ROOT / "docs" / "images" / filename).read_text(encoding="utf-8")
        assert content.startswith("<svg")
        assert "<title" in content and "<desc" in content
    human_ui = ROOT / "docs" / "images" / "human-eval-ui.jpg"
    assert human_ui.read_bytes().startswith(b"\xff\xd8\xff")

    print(
        f"Verified {len(records)} clips, {len(asr)} ASR rows, "
        f"{len(speaker)} speaker rows, {len(summary)} aggregate rows, "
        f"{len(manifest)} blinded listener samples, and {len(visual_paths) + 1} visuals."
    )


if __name__ == "__main__":
    main()
