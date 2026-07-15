from pathlib import Path
from unittest.mock import patch

import pytest

from voicebench.benchmark import MIN_HEAVY_MODEL_FREE_BYTES, check_resource_headroom


def test_heavy_model_is_blocked_without_safe_disk_headroom() -> None:
    with patch("voicebench.benchmark.shutil.disk_usage") as disk_usage:
        disk_usage.return_value.free = MIN_HEAVY_MODEL_FREE_BYTES - 1
        with pytest.raises(RuntimeError, match="Refusing to start chatterbox"):
            check_resource_headroom("chatterbox", Path.cwd())


def test_lightweight_model_does_not_require_extra_headroom() -> None:
    with patch("voicebench.benchmark.shutil.disk_usage") as disk_usage:
        check_resource_headroom("kokoro", Path.cwd())
        disk_usage.assert_not_called()


def test_explicit_override_allows_low_disk_run() -> None:
    with patch("voicebench.benchmark.shutil.disk_usage") as disk_usage:
        check_resource_headroom("chatterbox", Path.cwd(), allow_low_disk=True)
        disk_usage.assert_not_called()
