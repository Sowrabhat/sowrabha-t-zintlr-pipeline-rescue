"""Opt in with REPORT_SCALE_DATA pointing at make_data.py's million-line export."""

import json
import os
from pathlib import Path
import subprocess
import sys

import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.skipif("REPORT_SCALE_DATA" not in os.environ, reason="needs generated million-line input")
def test_million_rows_within_a_minute(tmp_path):
    subprocess.run(
        [sys.executable, str(ROOT / "run_report.py"), os.environ["REPORT_SCALE_DATA"],
         "--out", str(tmp_path)], timeout=60, check=True,
    )
    result = json.loads((tmp_path / "summary.json").read_text())
    assert result["rows_read"] >= 1_000_000
    assert result["lines_counted"] + result["lines_not_counted"] == result["lines"]
