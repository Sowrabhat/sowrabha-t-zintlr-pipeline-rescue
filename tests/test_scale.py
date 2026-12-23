import json
import os
from pathlib import Path
import subprocess
import sys

import pytest


ROOT = Path(__file__).resolve().parents[1]


def test_million_lines_under_60_seconds(tmp_path):

    data = os.getenv("REPORT_SCALE_DATA")

    if not data:
        pytest.skip("Set REPORT_SCALE_DATA to the generated big folder")

    subprocess.run(
        [
            sys.executable,
            str(ROOT / "run_report.py"),
            data,
            "--out",
            str(tmp_path),
        ],
        check=True,
        timeout=60,
    )

    summary = json.loads(
        (tmp_path / "summary.json").read_text()
    )

    assert summary["rows_read"] >= 1_000_000

    assert (
        summary["lines_counted"]
        + summary["lines_not_counted"]
        == summary["lines"]
    )