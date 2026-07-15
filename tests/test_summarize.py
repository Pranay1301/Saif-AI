from voicebench.evaluate import ordered_results, pending_records
from voicebench.summarize import percentile, target_status


def test_percentile_interpolates() -> None:
    assert percentile([1.0, 2.0, 3.0], 0.5) == 2.0
    assert percentile([], 0.95) is None


def test_target_status_handles_upper_and_lower_bounds() -> None:
    assert target_status(0.49, 0.5) == "pass"
    assert target_status(0.5, 0.5) == "fail"
    assert target_status(0.75, 0.75, minimum=True) == "pass"
    assert target_status(None, 0.75, minimum=True) == "not_applicable"


def test_incremental_evaluation_matches_audio_and_checksum() -> None:
    records = [
        {"audio_path": "a.wav", "audio_sha256": "same"},
        {"audio_path": "b.wav", "audio_sha256": "new"},
    ]
    existing = [{"audio_path": "a.wav", "audio_sha256": "same", "wer": 0.0}]
    assert pending_records(records, existing) == [records[1]]
    assert ordered_results(records, existing) == existing
