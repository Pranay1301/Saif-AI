from __future__ import annotations

import hashlib
import json
import platform
import subprocess
from pathlib import Path
from typing import Iterable

import yaml


def load_config(path: Path) -> dict:
    with path.open("r", encoding="utf-8") as handle:
        return yaml.safe_load(handle)


def load_jsonl(path: Path) -> list[dict]:
    if not path.exists():
        return []
    with path.open("r", encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def write_jsonl(path: Path, records: Iterable[dict], append: bool = False) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    mode = "a" if append else "w"
    with path.open(mode, encoding="utf-8") as handle:
        for record in records:
            handle.write(json.dumps(record, ensure_ascii=False, sort_keys=True) + "\n")


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def hardware_info() -> dict[str, str | int]:
    cpu = platform.processor() or platform.machine()
    memory_bytes = 0
    if platform.system() == "Darwin":
        cpu_result = subprocess.run(
            ["sysctl", "-n", "machdep.cpu.brand_string"],
            check=False,
            capture_output=True,
            text=True,
        )
        memory_result = subprocess.run(
            ["sysctl", "-n", "hw.memsize"],
            check=False,
            capture_output=True,
            text=True,
        )
        cpu = cpu_result.stdout.strip() or cpu
        if memory_result.stdout.strip().isdigit():
            memory_bytes = int(memory_result.stdout.strip())
    return {
        "system": platform.system(),
        "system_version": platform.mac_ver()[0] if platform.system() == "Darwin" else platform.release(),
        "machine": platform.machine(),
        "cpu": cpu,
        "logical_cpu_count": __import__("os").cpu_count() or 0,
        "memory_bytes": memory_bytes,
        "python": platform.python_version(),
    }

