"""The designer review: accent discipline in the layouts and the review helper's measures."""
import sys
from pathlib import Path

import pytest
from PIL import Image, ImageDraw
from pptx import Presentation

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "layouts"))
sys.path.insert(0, str(ROOT / "scripts"))

import build_layouts as bl  # noqa: E402
import design_review as dr  # noqa: E402
from library import REGISTRY  # noqa: E402


def _accent_places(lid, tmp_path):
    out, _ = bl.build({"slides": [{"layout": lid, **REGISTRY[lid]["example"]}]}, tmp_path / "one.pptx")
    prs = Presentation(str(out))
    accent = dr.accent_hex(prs)
    return sum(dr.uses_accent(sh._element, accent) for sh in dr.walk(prs.slides[0].shapes))


@pytest.mark.parametrize("lid", ["one_page_case", "big_number", "chevron_flow", "cause_chain", "next_steps"])
def test_accent_marks_the_proof_only(lid, tmp_path):
    assert _accent_places(lid, tmp_path) <= 3


def test_title_ends_at_the_same_place_on_every_layout(tmp_path):
    slides = [{"layout": lid, **REGISTRY[lid]["example"]} for lid in sorted(REGISTRY) if "title" in REGISTRY[lid]["example"]
              and lid not in ("cover_split", "section_divider")]
    out, _ = bl.build({"slides": slides}, tmp_path / "all.pptx")
    ends = {round((s.shapes[0].top + s.shapes[0].height) / 9525) for s in Presentation(str(out)).slides}
    assert ends == {93}


def test_heavy_regions_sees_one_or_two_blocks():
    img = Image.new("RGB", (1280, 720), "white")
    d = ImageDraw.Draw(img)
    d.rectangle((100, 200, 400, 500), fill=(15, 90, 94))
    assert len(dr.heavy_regions(img, 100, 668)) == 1
    d.rectangle((800, 200, 1100, 500), fill=(15, 90, 94))
    two = dr.heavy_regions(img, 100, 668)
    assert len(two) == 2 and two[1][0] >= 0.6 * two[0][0]


def test_contrast_and_empty_tail():
    assert dr.contrast((255, 255, 255), (0, 0, 0)) == pytest.approx(21, abs=0.1)
    img = Image.new("RGB", (1280, 720), "white")
    d = ImageDraw.Draw(img)
    d.rectangle((120, 120, 380, 180), fill=(30, 30, 30))
    assert dr.empty_tail(img, (100, 100, 300, 400)) > 0.7
    assert dr.near_misses([62, 64, 200, 300.2]) == [(62, 64)]
