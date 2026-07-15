from __future__ import annotations

import argparse
import json
import secrets
from pathlib import Path

from voicebench.evaluate import load_generation_records


def main() -> None:
    parser = argparse.ArgumentParser(description="Create a blinded human MOS/A-B manifest")
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--trial", type=int, default=1)
    args = parser.parse_args()
    root = args.root.resolve()
    samples = []
    for record in load_generation_records(root):
        if record["trial"] != args.trial:
            continue
        reference_audio = record.get("reference_audio")
        if reference_audio:
            reference_path = Path(reference_audio)
            if reference_path.is_absolute():
                reference_audio = reference_path.resolve().relative_to(root).as_posix()
        samples.append(
            {
                "sample_id": secrets.token_hex(6),
                "audio_path": record["audio_path"],
                "audio_sha256": record["audio_sha256"],
                "language": record["language"],
                "case_id": record["case_id"],
                "domain": record["domain"],
                "model": record["model"],
                "reference_audio": reference_audio,
            }
        )
    output = root / "human_eval" / "manifest.json"
    with output.open("w", encoding="utf-8") as handle:
        json.dump({"schema_version": 1, "samples": samples}, handle, ensure_ascii=False, indent=2)
    print(f"Wrote {len(samples)} blinded samples to {output}")


if __name__ == "__main__":
    main()
