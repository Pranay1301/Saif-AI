from __future__ import annotations

import argparse
import json
import os
import shutil
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path

import soundfile as sf

from voicebench.io import file_sha256, hardware_info, load_config, load_jsonl, write_jsonl
from voicebench.models.registry import create_pipeline, validate_pair


HEAVY_MODELS = {"chatterbox", "xtts"}
MIN_HEAVY_MODEL_FREE_BYTES = 12 * 1024**3


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run reproducible warm TTS benchmarks")
    parser.add_argument(
        "--model", required=True, choices=["chatterbox", "kokoro", "mms", "xtts"]
    )
    parser.add_argument("--language", required=True, choices=["en", "ar", "hi"])
    parser.add_argument("--trials", type=int, default=3)
    parser.add_argument("--warmups", type=int, default=1)
    parser.add_argument("--device", default="cpu")
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--case", action="append", dest="case_ids")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--append", action="store_true")
    parser.add_argument(
        "--allow-low-disk",
        action="store_true",
        help="Run a heavyweight model with less than 12 GiB free (may exhaust swap)",
    )
    return parser.parse_args()


def check_resource_headroom(
    model: str,
    root: Path,
    *,
    allow_low_disk: bool = False,
) -> None:
    """Prevent heavyweight local models from exhausting macOS swap space."""
    if model not in HEAVY_MODELS or allow_low_disk:
        return

    free_bytes = shutil.disk_usage(root).free
    if free_bytes < MIN_HEAVY_MODEL_FREE_BYTES:
        free_gib = free_bytes / 1024**3
        raise RuntimeError(
            f"Refusing to start {model}: only {free_gib:.1f} GiB is free. "
            "This model can create several GiB of swap and crash Codex on an 8 GiB Mac. "
            "Free at least 12 GiB, run it on a larger machine, or intentionally override "
            "the guard with --allow-low-disk."
        )


def run(args: argparse.Namespace) -> list[dict]:
    if args.trials < 1 or args.warmups < 0:
        raise ValueError("trials must be positive and warmups cannot be negative")
    root = args.root.resolve()
    check_resource_headroom(
        args.model,
        root,
        allow_low_disk=getattr(args, "allow_low_disk", False),
    )
    os.environ.setdefault("HF_HOME", str(root / ".cache" / "huggingface"))
    os.environ.setdefault("TTS_HOME", str(root / ".cache" / "tts"))
    if args.model == "xtts" and os.environ.get("COQUI_TOS_AGREED") != "1":
        raise RuntimeError(
            "Read the Coqui Public Model License, then set COQUI_TOS_AGREED=1 to run XTTS."
        )

    config = load_config(root / "configs" / "models.yaml")
    validate_pair(args.model, args.language, config)
    cases = [
        case
        for case in load_jsonl(root / "data" / "test_cases.jsonl")
        if case["language"] == args.language
        and (not args.case_ids or case["id"] in args.case_ids)
    ]
    if not cases:
        raise ValueError("No matching test cases")

    load_started = time.perf_counter()
    pipeline = create_pipeline(args.model, args.language, config, root, args.device)
    load_s = time.perf_counter() - load_started

    for _ in range(args.warmups):
        pipeline.synthesize(cases[0]["text"])

    benchmark_id = (
        datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ") + "-" + uuid.uuid4().hex[:8]
    )
    system = hardware_info()
    records = []
    for case in cases:
        for trial in range(1, args.trials + 1):
            generated_at = datetime.now(timezone.utc).isoformat()
            try:
                result = pipeline.synthesize(case["text"])
                audio_dir = root / "outputs" / "audio" / args.model / args.language
                audio_path = audio_dir / f"{case['id']}_trial{trial}.wav"
                audio_dir.mkdir(parents=True, exist_ok=True)
                sf.write(audio_path, result.audio, result.sample_rate, subtype="PCM_16")
                duration_s = len(result.audio) / result.sample_rate
                relative_audio = audio_path.relative_to(root).as_posix()
                record = {
                    "benchmark_id": benchmark_id,
                    "generated_at": generated_at,
                    "status": "ok",
                    "model": args.model,
                    "model_revision": pipeline.revision,
                    "model_license": pipeline.license_name,
                    "language": args.language,
                    "case_id": case["id"],
                    "domain": case["domain"],
                    "difficulty": case["difficulty"],
                    "input_text": case["text"],
                    "expected_transcript": case["expected_transcript"],
                    "trial": trial,
                    "warmup_count": args.warmups,
                    "device": args.device,
                    "model_load_s": load_s,
                    "delivery_mode": result.delivery_mode,
                    "first_audio_s": result.first_audio_s,
                    "full_clip_latency_s": result.generation_s,
                    "audio_duration_s": duration_s,
                    "rtf": result.generation_s / duration_s,
                    "sample_rate": result.sample_rate,
                    "audio_path": relative_audio,
                    "audio_sha256": file_sha256(audio_path),
                    "reference_audio": result.metadata.get("reference_audio"),
                    "model_metadata": result.metadata,
                    "hardware": system,
                }
            except Exception as error:  # preserve failed trials as benchmark evidence
                record = {
                    "benchmark_id": benchmark_id,
                    "generated_at": generated_at,
                    "status": "error",
                    "model": args.model,
                    "language": args.language,
                    "case_id": case["id"],
                    "trial": trial,
                    "error_type": type(error).__name__,
                    "error": str(error),
                    "hardware": system,
                }
            print(json.dumps(record, ensure_ascii=False), flush=True)
            records.append(record)
    return records


def main() -> None:
    args = parse_args()
    root = args.root.resolve()
    output = args.output or root / "results" / "raw" / f"{args.model}_{args.language}.jsonl"
    records = run(args)
    write_jsonl(output, records, append=args.append)
    print(f"Wrote {len(records)} records to {output}")


if __name__ == "__main__":
    main()
