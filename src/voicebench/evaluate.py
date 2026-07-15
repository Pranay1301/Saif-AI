from __future__ import annotations

import argparse
import time
from pathlib import Path

import numpy as np

from voicebench.io import load_config, load_jsonl, write_jsonl
from voicebench.normalize import normalize_transcript, word_error_rate


def load_generation_records(root: Path) -> list[dict]:
    records = []
    for path in sorted((root / "results" / "raw").glob("*.jsonl")):
        records.extend(record for record in load_jsonl(path) if record.get("status") == "ok")
    return records


def evaluate_asr(root: Path, records: list[dict]) -> list[dict]:
    try:
        import mlx_whisper
    except ImportError as error:
        raise RuntimeError("Install the apple-asr extra: uv sync --extra apple-asr") from error
    from huggingface_hub import snapshot_download

    config = load_config(root / "configs" / "models.yaml")["asr"]
    model_path = snapshot_download(
        repo_id=config["model_id"],
        revision=config["revision"],
        allow_patterns=["*.json", "*.npz", "*.txt", "*.tiktoken"],
    )
    results = []
    for index, record in enumerate(records, start=1):
        audio_path = root / record["audio_path"]
        started = time.perf_counter()
        output = mlx_whisper.transcribe(
            str(audio_path),
            path_or_hf_repo=model_path,
            language=record["language"],
            task="transcribe",
            temperature=0.0,
            condition_on_previous_text=False,
            verbose=False,
        )
        elapsed = time.perf_counter() - started
        transcript = output["text"].strip()
        result = {
            "audio_path": record["audio_path"],
            "audio_sha256": record["audio_sha256"],
            "model": record["model"],
            "language": record["language"],
            "case_id": record["case_id"],
            "domain": record["domain"],
            "trial": record["trial"],
            "asr_model": config["model_id"],
            "asr_revision": config["revision"],
            "reference": record["expected_transcript"],
            "transcript": transcript,
            "normalized_reference": normalize_transcript(
                record["expected_transcript"], record["language"]
            ),
            "normalized_transcript": normalize_transcript(transcript, record["language"]),
            "wer": word_error_rate(
                record["expected_transcript"], transcript, record["language"]
            ),
            "asr_latency_s": elapsed,
        }
        print(f"ASR {index}/{len(records)} {record['audio_path']}: WER={result['wer']:.3f}")
        results.append(result)
    return results


def evaluate_speaker(root: Path, records: list[dict]) -> list[dict]:
    from resemblyzer import VoiceEncoder, preprocess_wav

    clone_records = [record for record in records if record.get("reference_audio")]
    if not clone_records:
        return []
    by_reference: dict[str, np.ndarray] = {}
    encoder = VoiceEncoder("cpu")
    results = []
    for index, record in enumerate(clone_records, start=1):
        reference = Path(record["reference_audio"])
        if not reference.is_absolute():
            reference = root / reference
        reference_key = str(reference.resolve())
        if reference_key not in by_reference:
            by_reference[reference_key] = encoder.embed_utterance(preprocess_wav(reference))
        generated_embedding = encoder.embed_utterance(
            preprocess_wav(root / record["audio_path"])
        )
        similarity = float(
            np.dot(by_reference[reference_key], generated_embedding)
            / (
                np.linalg.norm(by_reference[reference_key])
                * np.linalg.norm(generated_embedding)
            )
        )
        result = {
            "audio_path": record["audio_path"],
            "audio_sha256": record["audio_sha256"],
            "model": record["model"],
            "language": record["language"],
            "case_id": record["case_id"],
            "trial": record["trial"],
            "reference_audio": reference.relative_to(root).as_posix(),
            "speaker_encoder": "resemblyzer-0.1.4",
            "cosine_similarity": similarity,
            "cross_language_caveat": record["language"] != "en",
        }
        print(
            f"Speaker {index}/{len(clone_records)} {record['audio_path']}: cosine={similarity:.3f}"
        )
        results.append(result)
    return results


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Evaluate generated TTS audio")
    parser.add_argument("metric", choices=["asr", "speaker", "all"])
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument(
        "--force", action="store_true", help="Recompute metrics instead of reusing matching rows"
    )
    return parser.parse_args()


def pending_records(records: list[dict], existing: list[dict]) -> list[dict]:
    completed = {(item["audio_path"], item["audio_sha256"]) for item in existing}
    return [
        record
        for record in records
        if (record["audio_path"], record["audio_sha256"]) not in completed
    ]


def ordered_results(records: list[dict], results: list[dict]) -> list[dict]:
    by_audio = {
        (item["audio_path"], item["audio_sha256"]): item
        for item in results
    }
    return [
        by_audio[(record["audio_path"], record["audio_sha256"])]
        for record in records
        if (record["audio_path"], record["audio_sha256"]) in by_audio
    ]


def main() -> None:
    args = parse_args()
    root = args.root.resolve()
    records = load_generation_records(root)
    if not records:
        raise RuntimeError("No successful generation records found in results/raw")
    if args.metric in {"asr", "all"}:
        output = root / "results" / "evaluations" / "asr.jsonl"
        existing = [] if args.force else load_jsonl(output)
        asr = existing + evaluate_asr(root, pending_records(records, existing))
        write_jsonl(output, ordered_results(records, asr))
    if args.metric in {"speaker", "all"}:
        output = root / "results" / "evaluations" / "speaker.jsonl"
        existing = [] if args.force else load_jsonl(output)
        speaker = existing + evaluate_speaker(root, pending_records(records, existing))
        clone_records = [record for record in records if record.get("reference_audio")]
        write_jsonl(output, ordered_results(clone_records, speaker))


if __name__ == "__main__":
    main()
