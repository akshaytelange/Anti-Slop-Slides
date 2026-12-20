import subprocess
import sys
from pathlib import Path

import pytest


@pytest.mark.parametrize("script", ["audit_deck", "fix_deck"])
def test_invalid_package_is_a_cli_error(tmp_path, script):
    bad = tmp_path / "Δ review.pptx"
    bad.write_bytes(b"PK broken")
    out = tmp_path / "fixed.pptx"
    args = ["--json"] if script == "audit_deck" else ["--out", out]
    path = Path(__file__).resolve().parents[1] / "scripts" / (script + ".py")
    result = subprocess.run([sys.executable, path, bad, *args], capture_output=True)
    assert result.returncode == 2
    assert b"unencrypted" in result.stderr and b"Traceback" not in result.stderr
    assert not out.exists()
