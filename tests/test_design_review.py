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


def test_title_starts_at_the_same_place_on_every_layout(tmp_path):
    """Titles are anchored to the top of one fixed box, so one-line and two-line titles start level."""
    slides = [{"layout": lid, **REGISTRY[lid]["example"]} for lid in sorted(REGISTRY) if "title" in REGISTRY[lid]["example"]
              and lid not in ("cover_split", "cover_hero", "section_divider", "thank_you", "appendix_divider")]
    out, _ = bl.build({"slides": slides}, tmp_path / "all.pptx")
    from pptx.enum.text import MSO_ANCHOR
    prs = Presentation(str(out))
    assert {round(s.shapes[0].top / 9525) for s in prs.slides} == {28}
    assert {s.shapes[0].text_frame.vertical_anchor for s in prs.slides} == {MSO_ANCHOR.TOP}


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


def test_layouts_use_four_text_sizes_and_the_grid(tmp_path):
    slides = [{"layout": lid, **REGISTRY[lid]["example"]} for lid in sorted(REGISTRY)]
    out, _ = bl.build({"slides": slides}, tmp_path / "all.pptx")
    sizes, off_lattice = set(), 0
    for s in Presentation(str(out)).slides:
        boxes = [sh for sh in s.shapes if sh.shape_type == 1 and sh.width > 40 * 9525 and sh.height > 24 * 9525]
        assert dr.grid_gaps(boxes) == []
        for sh in boxes:
            for v in (sh.left - 62 * 9525, sh.top):
                off_lattice += abs(v / 9525 - round(v / 9525 / 4) * 4) > 0.6 and 0 < sh.left < 1270 * 9525
        for sh in s.shapes:
            sizes.update(dr.font_sizes(sh))
    assert {x for x in sizes if x < 30} == {10, 12.5, 15, 24}
    assert {x for x in sizes if x >= 30} <= {36, 48, 96}
    assert off_lattice == 0


def test_cover_hero_builds_with_and_without_a_photo(tmp_path):
    from PIL import Image as I
    photo = tmp_path / "p.jpg"
    I.new("RGB", (800, 1200), (90, 110, 120)).save(photo)
    base = REGISTRY["cover_hero"]["example"]
    out, notes = bl.build({"slides": [{"layout": "cover_hero", **base}, {"layout": "cover_hero", **base, "image": str(photo)},
                                      {"layout": "cover_hero", "title": base["title"]}]}, tmp_path / "c.pptx")
    assert notes == []
    a, b, c = Presentation(str(out)).slides
    assert not any(sh.shape_type == 13 for sh in a.shapes) and any(sh.shape_type == 13 for sh in b.shapes)
    pic = next(sh for sh in b.shapes if sh.shape_type == 13)
    assert pic.top == 0 and pic.left + pic.width == 12192000  # full bleed on the right
    assert len(list(c.shapes)) < len(list(a.shapes))


CHART_EXAMPLES = ["examples/q2_showcase_v2_spec.json", "examples/q2_delivery_spec.json", "examples/charts/adaptive.json",
                  "examples/charts/rollout.json", "examples/charts/visuals.json"]


@pytest.mark.parametrize("spec", CHART_EXAMPLES)
def test_chart_slides_follow_the_same_rules(spec, tmp_path):
    """The rules that need no rendering: four text sizes, no sentence under 12 pt, three accent places, grid."""
    import subprocess
    out = tmp_path / "deck.pptx"
    subprocess.run([sys.executable, str(ROOT / "scripts" / "build_deck.py"), str(ROOT / spec), "--out", str(out)],
                   check=True, capture_output=True, cwd=ROOT)
    prs = Presentation(str(out))
    accent = dr.accent_hex(prs)
    blank = Image.new("RGB", (1280, 720), "white")
    sizes = set()
    for n, slide in enumerate(prs.slides, 1):
        r = dr.review_slide(slide, blank, accent)
        broken = [x for x in r["rules"] if x.split(":")[0] in ("type", "accent", "grid", "lines", "alignment")]
        assert not broken, f"{spec} slide {n}: {broken}"
        sizes |= {s for s in r["font_sizes"] if s < dr.DISPLAY_FROM}
    assert len(sizes) <= dr.TEXT_SIZES, f"{spec}: text sizes {sorted(sizes)}"


def test_chart_exceptions_are_narrow():
    # bars of one chart: thin, equal, one start edge. Cards and unequal boxes stay on the grid.
    assert dr.is_bar_pair((178, 179, 576, 210), (178, 253, 466, 284))
    assert not dr.is_bar_pair((62, 120, 400, 300), (62, 343, 400, 523))
    assert not dr.is_bar_pair((178, 179, 576, 210), (190, 253, 466, 290))


# ---- the written review: one entry a slide, tied to the picture it was written about
def _pic(shade=255, mark=None):
    im = Image.new("RGB", (1280, 720), (shade, shade, shade))
    if mark:
        ImageDraw.Draw(im).rectangle(mark, fill=(20, 60, 60))
    return im


def test_a_blank_or_half_filled_entry_is_not_a_review():
    e = dr.blank_entry(1, "abc", "A title")
    assert "not reviewed" in dr.entry_problem(e)
    e["eye_goes_to"] = "the tall teal bar"
    assert "nothing_found" in dr.entry_problem(e)
    e["nothing_found"] = True
    assert dr.entry_problem(e) is None
    e["findings"] = [{"what": "the two cards are half empty", "fix": "balance the points"}]
    assert "keep one" in dr.entry_problem(e)
    e["nothing_found"] = False
    assert "still on the slide" in dr.entry_problem(e)
    e["findings"][0]["left_because"] = "the layout is shared, reported to the person"
    assert dr.entry_problem(e) is None


def test_a_review_goes_stale_when_the_slide_looks_different(tmp_path):
    a, b = dr.picture_id(_pic()), dr.picture_id(_pic(mark=(200, 200, 600, 500)))
    assert a != b and a == dr.picture_id(_pic())
    path = tmp_path / "review_notes.json"
    entries, changed = dr.merge_notes(path, [(a, "One"), (a + "x", "Two")])
    assert not changed and all(dr.entry_problem(e) for e in entries)
    for e in entries:
        e["eye_goes_to"], e["nothing_found"] = "the bar on the right", True
    import json
    path.write_text(json.dumps({"slides": entries}))
    entries, changed = dr.merge_notes(path, [(b, "One"), (a + "x", "Two")])   # slide 1 was rebuilt, slide 2 was not
    assert len(changed) == 1 and "Slide 1" in changed[0]
    assert dr.entry_problem(entries[0]) and entries[0]["earlier"][0]["nothing_found"] is True
    assert dr.entry_problem(entries[1]) is None


def test_ready_fails_until_every_slide_is_reviewed(tmp_path):
    import json
    import subprocess
    spec = {"layout_sample": True, "slides": [{"layout": lid, **REGISTRY[lid]["example"]} for lid in ("big_number", "next_steps")]}
    out, _ = bl.build(spec, tmp_path / "d.pptx")
    cmd = [sys.executable, str(ROOT / "scripts" / "design_review.py"), str(out), "--out", str(tmp_path / "r"), "--ready"]
    first = subprocess.run(cmd, capture_output=True, text=True)
    if "No renderer found" in first.stderr:
        pytest.skip("no renderer")
    assert first.returncode == 1 and "NOT READY" in first.stdout and "Slide 2: not reviewed" in first.stdout
    notes = tmp_path / "r" / "review_notes.json"
    data = json.loads(notes.read_text())
    for e in data["slides"]:
        e["eye_goes_to"], e["nothing_found"] = "the large figure first", True
    notes.write_text(json.dumps(data))
    second = subprocess.run(cmd, capture_output=True, text=True)
    assert "NOT READY" not in second.stdout and "Written review: 2 of 2" in second.stdout
    assert ("REVIEWED" in second.stdout) == (second.returncode == 0)


def test_a_title_figure_written_three_times_is_named_and_twice_is_not():
    title = "Of 32 lakh in scope, 12 lakh is live"
    assert dr.repeated_figures(title, ["32 lakh in scope, 28 depots", "Where the 32 lakh stands", "12 lakh"]) == [("32 lakh", 3)]
    assert dr.repeated_figures(title, ["32 lakh in scope", "12 lakh", "5 lakh"]) == []
    assert dr.repeated_figures("Cost fell 12% in a year", ["12%", "12 %", "112%"]) == [("12%", 3)]


def test_an_empty_band_is_measured_on_the_picture():
    full = _pic(mark=(60, 130, 1200, 640))
    assert dr.ink_rows(full, 120, dr.FOOT_Y) == (130.0, 641.0)
    assert dr.ink_rows(_pic(), 120, dr.FOOT_Y) is None
    low = dr.ink_rows(_pic(mark=(60, 320, 1200, 640)), 120, dr.FOOT_Y)
    assert low[0] - 120 >= dr.BAND_TOP


# ---- the gap under the title
def test_a_long_title_that_prints_on_one_line_is_one_line():
    import kit
    t74 = "Each role acts at every stage, and a weekly review keeps the depots moving"
    assert len(t74) > 66 and kit.bold_lines(t74, kit.BODY_W, 24) == 1       # 66 characters was the old, wrong limit
    assert kit.bold_lines(t74 + " and the plants on plan too", kit.BODY_W, 24) == 2
    assert kit.bold_lines("W" * 50, kit.BODY_W, 24) == 1 and kit.bold_width("W" * 50, 24) > kit.BODY_W   # one unbroken word cannot wrap
    assert kit.bold_lines("i" * 80, kit.BODY_W, 24) == 1                    # narrow letters: by width, not by count


def test_body_starts_under_a_long_one_line_title(tmp_path):
    t74 = "Each role acts at every stage, and a weekly review keeps the depots moving"
    spec = {"layout_sample": True, "slides": [{"layout": "big_number", **REGISTRY["big_number"]["example"], "title": t}
                                              for t in ("A short title that fits easily on one line", t74)]}
    out, _ = bl.build(spec, tmp_path / "d.pptx")
    prs = Presentation(str(out))
    firsts = [min(sh.top for sh in list(s.shapes)[1:] if sh.top / 9525 > 90) for s in prs.slides]
    assert firsts[0] == firsts[1]


def test_title_gap_is_read_from_the_picture():
    im = Image.new("RGB", (1280, 720), "white")
    d = ImageDraw.Draw(im)
    d.rectangle((62, 34, 900, 62), fill=(30, 30, 30))       # one printed title line
    d.rectangle((62, 140, 1200, 600), fill=(240, 240, 240))  # a pale panel under it
    lines, end, start = dr.title_gap(im, 24)
    assert lines == 1 and round(start - end) == 77
    d.rectangle((62, 68, 700, 96), fill=(30, 30, 30))       # a second title line
    assert dr.title_gap(im, 24)[0] == 2
