"""Smoke test: bridge prints valid JSON for preflight."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
BRIDGE = REPO / "runtime" / "pi05_bridge.py"


def test_preflight_json():
    proc = subprocess.run(
        [sys.executable, str(BRIDGE), "preflight", "--state_dir", str(REPO / ".tmp_state")],
        cwd=str(REPO / "runtime"),
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr
    data = json.loads(proc.stdout.strip().splitlines()[-1])
    assert data.get("ok") is True
    assert "preflight" in data
    assert data["preflight"].get("status") == "ready"
