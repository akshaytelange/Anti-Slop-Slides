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


def test_grouping_does_not_hide_a_row_of_tiles():
    from pptx import Presentation
    from pptx.enum.shapes import MSO_SHAPE
    from pptx.util import Inches
    from audit_deck import find_stat_tile_rows

    p = Presentation()
    s = p.slides.add_slide(p.slide_layouts[6])
    for i in range(4):
        sh = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(i * 2), Inches(2),
                                Inches(1.8), Inches(1))
        sh.text = f"{i}%"
    s.shapes.add_group_shape(list(s.shapes))
    assert find_stat_tile_rows(s) == [4]
