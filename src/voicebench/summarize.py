from __future__ import annotations

import argparse
import csv
import json
import math
import statistics
from collections import defaultdict
from pathlib import Path

from jiwer import wer

from voicebench.evaluate import load_generation_records
from voicebench.io import load_jsonl


def percentile(values: list[float], quantile: float) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    index = (len(ordered) - 1) * quantile
    lower = math.floor(index)
    upper = math.ceil(index)
    if lower == upper:
        return ordered[lower]
    return ordered[lower] * (upper - index) + ordered[upper] * (index - lower)


def rounded(value: float | None) -> str:
    return "" if value is None else f"{value:.4f}"


def target_status(value: float | None, threshold: float, *, minimum: bool = False) -> str:
    if value is None:
        return "not_applicable"
    passed = value >= threshold if minimum else value < threshold
    return "pass" if passed else "fail"


def load_human_ratings(root: Path) -> list[dict]:
    return load_jsonl(root / "results" / "human" / "ratings.jsonl")


def summarize(root: Path) -> tuple[list[dict], list[dict]]:
    generations = load_generation_records(root)
    asr_by_audio = {
        item["audio_path"]: item
        for item in load_jsonl(root / "results" / "evaluations" / "asr.jsonl")
    }
    speaker_by_audio = {
        item["audio_path"]: item
        for item in load_jsonl(root / "results" / "evaluations" / "speaker.jsonl")
    }
    ratings_by_audio: dict[str, list[dict]] = defaultdict(list)
    for rating in load_human_ratings(root):
        ratings_by_audio[rating["audio_path"]].append(rating)

    grouped: dict[tuple[str, str], list[dict]] = defaultdict(list)
    domain_grouped: dict[tuple[str, str, str], list[dict]] = defaultdict(list)
    for generation in generations:
        grouped[(generation["model"], generation["language"])].append(generation)
        domain_grouped[
            (generation["model"], generation["language"], generation["domain"])
        ].append(generation)

    summary = []
    for (model, language), items in sorted(grouped.items()):
        asr_items = [asr_by_audio[item["audio_path"]] for item in items if item["audio_path"] in asr_by_audio]
        speaker_values = [
            speaker_by_audio[item["audio_path"]]["cosine_similarity"]
            for item in items
            if item["audio_path"] in speaker_by_audio
        ]
        ratings = [rating for item in items for rating in ratings_by_audio[item["audio_path"]]]
        corpus_wer = None
        if asr_items:
            corpus_wer = float(
                wer(
                    " ".join(item["normalized_reference"] for item in asr_items),
                    " ".join(item["normalized_transcript"] for item in asr_items),
                )
            )
        first_audio_values = [
            item["first_audio_s"] for item in items if item["first_audio_s"] is not None
        ]
        latency_items = [item for item in items if item["domain"] == "latency"]
        latency_asr_items = [
            asr_by_audio[item["audio_path"]]
            for item in latency_items
            if item["audio_path"] in asr_by_audio
        ]
        latency_first_audio_values = [
            item["first_audio_s"]
            for item in latency_items
            if item["first_audio_s"] is not None
        ]
        latency_first_audio_median = (
            statistics.median(latency_first_audio_values)
            if latency_first_audio_values
            else None
        )
        latency_full_clip_median = (
            statistics.median(item["full_clip_latency_s"] for item in latency_items)
            if latency_items
            else None
        )
        latency_corpus_wer = None
        if latency_asr_items:
            latency_corpus_wer = float(
                wer(
                    " ".join(item["normalized_reference"] for item in latency_asr_items),
                    " ".join(item["normalized_transcript"] for item in latency_asr_items),
                )
            )
        delivery_mode = items[0]["delivery_mode"]
        measured_latency = (
            latency_first_audio_median
            if delivery_mode == "streaming_chunks"
            else latency_full_clip_median
        )
        latency_threshold = 0.5 if delivery_mode == "streaming_chunks" else 2.0
        human_mos = statistics.fmean(float(r["mos"]) for r in ratings) if ratings else None
        speaker_min = min(speaker_values) if speaker_values else None
        summary.append(
            {
                "model": model,
                "language": language,
                "successful_trials": len(items),
                "human_listener_count": len({r.get("listener_id") for r in ratings}),
                "human_mos_mean": rounded(human_mos),
                "human_mos_target_status": (
                    target_status(human_mos, 4.0, minimum=True) if ratings else "pending"
                ),
                "human_same_speaker_rate": rounded(
                    statistics.fmean(bool(r["same_speaker"]) for r in ratings if "same_speaker" in r)
                    if any("same_speaker" in r for r in ratings)
                    else None
                ),
                "speaker_cosine_mean": rounded(
                    statistics.fmean(speaker_values) if speaker_values else None
                ),
                "speaker_cosine_min": rounded(speaker_min),
                "speaker_target_status": target_status(speaker_min, 0.75, minimum=True),
                "delivery_mode": delivery_mode,
                "first_audio_median_s": rounded(
                    statistics.median(first_audio_values) if first_audio_values else None
                ),
                "full_clip_median_s": rounded(
                    statistics.median(item["full_clip_latency_s"] for item in items)
                ),
                "full_clip_p95_s": rounded(
                    percentile([item["full_clip_latency_s"] for item in items], 0.95)
                ),
                "rtf_median": rounded(statistics.median(item["rtf"] for item in items)),
                "rtf_p95": rounded(percentile([item["rtf"] for item in items], 0.95)),
                "rtf_target_status": target_status(
                    statistics.median(item["rtf"] for item in items), 0.5
                ),
                "latency_case_first_audio_median_s": rounded(latency_first_audio_median),
                "latency_case_full_clip_median_s": rounded(latency_full_clip_median),
                "latency_target_status": target_status(measured_latency, latency_threshold),
                "latency_case_round_trip_wer": rounded(latency_corpus_wer),
                "round_trip_corpus_wer": rounded(corpus_wer),
                "wer_target_status": target_status(corpus_wer, 0.10),
            }
        )

    domains = []
    for (model, language, domain), items in sorted(domain_grouped.items()):
        asr_items = [asr_by_audio[item["audio_path"]] for item in items if item["audio_path"] in asr_by_audio]
        domain_wer = None
        if asr_items:
            domain_wer = float(
                wer(
                    " ".join(item["normalized_reference"] for item in asr_items),
                    " ".join(item["normalized_transcript"] for item in asr_items),
                )
            )
        domains.append(
            {
                "model": model,
                "language": language,
                "domain": domain,
                "trial_count": len(items),
                "first_audio_median_s": rounded(
                    statistics.median(
                        item["first_audio_s"]
                        for item in items
                        if item["first_audio_s"] is not None
                    )
                    if any(item["first_audio_s"] is not None for item in items)
                    else None
                ),
                "full_clip_median_s": rounded(
                    statistics.median(item["full_clip_latency_s"] for item in items)
                ),
                "rtf_median": rounded(statistics.median(item["rtf"] for item in items)),
                "round_trip_corpus_wer": rounded(domain_wer),
            }
        )
    return summary, domains


def write_csv(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        return
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def build_clip_manifest(root: Path) -> list[dict]:
    return [
        {
            "audio_path": item["audio_path"],
            "audio_sha256": item["audio_sha256"],
            "model": item["model"],
            "model_revision": item["model_revision"],
            "model_license": item["model_license"],
            "language": item["language"],
            "case_id": item["case_id"],
            "domain": item["domain"],
            "trial": item["trial"],
            "input_text": item["input_text"],
        }
        for item in load_generation_records(root)
    ]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Aggregate generation and evaluation metrics")
    parser.add_argument("--root", type=Path, default=Path.cwd())
    return parser.parse_args()


def main() -> None:
    root = parse_args().root.resolve()
    summary, domains = summarize(root)
    write_csv(root / "results" / "summary.csv", summary)
    write_csv(root / "results" / "by_domain.csv", domains)
    write_csv(root / "results" / "clip_manifest.csv", build_clip_manifest(root))
    with (root / "results" / "summary.json").open("w", encoding="utf-8") as handle:
        json.dump(summary, handle, ensure_ascii=False, indent=2)
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
