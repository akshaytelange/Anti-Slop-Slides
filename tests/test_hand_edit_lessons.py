"""Lessons from a deck its author finished by hand: what they had to correct is now drawn right, or refused.

The page number and the title stand in one place on every slide, whichever part of the skill drew the slide.
Figures of equal rank share one size. A deck can carry a logo, and the title keeps clear of it. Backup slides
stand behind an appendix divider. A scale of bare numbers says what it counts. Source lines can be left off.
All content here is made up."""
import copy
import json
import sys
from pathlib import Path

import pytest
from PIL import Image
from pptx import Presentation
from pptx.util import Pt

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "layouts"))
sys.path.insert(0, str(ROOT / "scripts"))

import audit_deck  # noqa: E402
import build_deck  # noqa: E402
import build_layouts as bl  # noqa: E402
import checks  # noqa: E402
import kit  # noqa: E402

PX = 9525
AGENDA = {"type": "agenda", "title": "This review has three parts",
          "items": [{"heading": "Where we stand"}, {"heading": "What is late"}, {"heading": "What we need"}]}


def sample(lid):
    return copy.deepcopy(bl.gallery_slide(lid))


def mixed(tmp_path, extra=None, **deck):
    spec = {"layout_sample": True, "slides": [AGENDA, sample("big_number"), dict(AGENDA, current=2), sample("gantt")] + (extra or []), **deck}
    out, _ = bl.build_mode(spec, tmp_path / "deck.pptx", "read", strict=False, spec_dir=tmp_path)
    return Presentation(str(out))


def page_number(slide, n):
    return next(sh for sh in slide.shapes if sh.has_text_frame and sh.text_frame.text.strip() == str(n) and sh.top > 6300000)


def box(sh):
    return sh.left, sh.top, sh.width, sh.height


# ------------------------------------------------------------------ one place for the page number and the title
def test_both_builders_draw_the_page_number_title_and_source_in_the_same_boxes():
    assert tuple(int(v) for v in build_deck.PAGE_NUM_BOX) == tuple(int(v * PX) for v in (kit.X1 - 60, 684, 60, 16))
    assert int(build_deck.CHROME_X) == kit.X0 * PX and int(build_deck.CHROME_W) == kit.BODY_W * PX
    assert tuple(int(v) for v in build_deck.FOOTER_BOX) == tuple(int(v * PX) for v in (kit.X0, 680, kit.BODY_W - 80, 28))


def test_the_page_number_and_title_do_not_move_between_agenda_and_library_slides(tmp_path):
    prs = mixed(tmp_path)
    numbers = [page_number(s, n) for n, s in enumerate(prs.slides, 1)]
    assert len({box(sh) for sh in numbers}) == 1
    assert len({r.font.size for sh in numbers for p in sh.text_frame.paragraphs for r in p.runs}) == 1
    titles = [s.shapes[0] for s in prs.slides]
    assert len({(t.left, t.top, t.width) for t in titles}) == 1
    assert audit_deck.page_number_findings(prs, 7.5) == []


def test_the_audit_names_the_slides_whose_page_number_moved(tmp_path):
    prs = mixed(tmp_path)
    page_number(prs.slides[2], 3).top -= Pt(3)
    found = audit_deck.page_number_findings(prs, 7.5)
    assert len(found) == 1 and "slide(s) 3 " in found[0]["detail"] and audit_deck.gate_tier(found[0]) == "REFLEX"


# ------------------------------------------------------------------ equal figures, one size
def _figure_row(sizes, texts):
    prs = Presentation()
    s = prs.slides.add_slide(prs.slide_layouts[6])
    for i, (z, t) in enumerate(zip(sizes, texts)):
        tb = s.shapes.add_textbox(Pt(60 + 200 * i), Pt(200), Pt(180), Pt(60))
        r = tb.text_frame.paragraphs[0].add_run()
        r.text, r.font.size, r.font.bold = t, Pt(z), True
    return s


def test_figures_side_by_side_at_different_sizes_are_reported():
    found = audit_deck.equal_figure_findings(_figure_row((36, 15, 24), ("£410k", "About £95k", "About £180k")))
    assert len(found) == 1 and "15, 24, 36 pt" in found[0]["detail"]
    assert len(audit_deck.equal_figure_findings(_figure_row((36, 36, 24), ("14 May", "310", "No date")))) == 1


def test_equal_sizes_and_a_heading_beside_a_figure_are_not_reported():
    assert audit_deck.equal_figure_findings(_figure_row((36, 36, 36), ("14 May", "310", "No date"))) == []
    assert audit_deck.equal_figure_findings(_figure_row((20, 28), ("Hours each, before", "41"))) == []


def test_whole_and_part_sets_its_figures_in_one_size(tmp_path):
    c = sample("whole_and_part")
    c["parts"] = [{"figure": "£410k", "label": "Spent", "value": 410}, {"figure": "About £95k", "label": "Committed", "value": 95},
                  {"figure": "About £180k", "label": "Remaining", "value": 180}]
    c["total"], c["kept"] = {"figure": "£685k", "value": 685, "sub": "budget"}, {"label": "£685k", "value": 685}
    out, _ = bl.build({"layout_sample": True, "slides": [c]}, tmp_path / "w.pptx", strict=False)
    assert audit_deck.equal_figure_findings(Presentation(str(out)).slides[0]) == []


# ------------------------------------------------------------------ a logo, and a title that keeps clear of it
def _logo(tmp_path, w=300, h=120):
    f = tmp_path / "mark.png"
    Image.new("RGB", (w, h), (40, 90, 160)).save(f)
    return f


def test_a_deck_logo_stands_in_one_box_on_every_titled_slide_and_the_title_ends_before_it(tmp_path):
    _logo(tmp_path)
    prs = mixed(tmp_path, logo="mark.png")
    for s in prs.slides:
        logo = next(sh for sh in s.shapes if sh.name == "logo")
        title = s.shapes[0]
        assert title.left + title.width <= logo.left - 20 * PX
        assert logo.left + logo.width == kit.X1 * PX and logo.height == 40 * PX
    assert len({box(next(sh for sh in s.shapes if sh.name == "logo")) for s in prs.slides}) == 1
    assert len({(s.shapes[0].left, s.shapes[0].width) for s in prs.slides}) == 1


def test_a_long_title_wraps_before_the_logo_instead_of_running_into_it(tmp_path):
    d = kit.Deck()
    title = {"title": "The new booking system costs 410k and pays for itself in two years; undecided so far"}
    assert d.title_lines(title) == 1
    d.settings({"logo": str(_logo(tmp_path))})
    assert d.title_w() == kit.BODY_W - 100 - kit.LOGO_GAP and d.title_lines(title) == 2


def test_a_wide_logo_is_held_to_its_box_and_a_missing_file_is_named(tmp_path):
    wide = kit.logo_of({"logo": str(_logo(tmp_path, 1200, 100))})
    assert wide["w"] == kit.LOGO_MAX_W and wide["h"] == pytest.approx(14)
    with pytest.raises(bl.SpecError, match="no picture at"):
        bl.build({"layout_sample": True, "logo": "nowhere.png", "slides": [sample("big_number")]}, tmp_path / "x.pptx", strict=False)


# ------------------------------------------------------------------ backup slides behind a divider
def _deck_with_backup(divider):
    tail = [sample("thank_you")] + ([sample("appendix_divider")] if divider else []) + [sample("big_number")]
    return {"slides": [sample("cover_hero"), sample("big_number"), sample("next_steps")] + tail}


def test_a_slide_after_the_thank_you_needs_an_appendix_divider():
    notes = checks.backup_notes(_deck_with_backup(False))
    assert len(notes) == 1 and "slide 5 (big_number) follows the thank-you slide" in notes[0] and "appendix_divider" in notes[0]
    assert checks.backup_notes(_deck_with_backup(True)) == []


def test_a_slide_marked_backup_needs_the_divider_and_a_divider_needs_slides_after_it():
    spec = {"slides": [sample("big_number"), dict(sample("big_number"), backup=True)]}
    assert "is marked as backup" in checks.backup_notes(spec)[0]
    spec["slides"].insert(1, sample("appendix_divider"))
    assert checks.backup_notes(spec) == []
    assert "last slide" in checks.backup_notes({"slides": [sample("big_number"), sample("appendix_divider")]})[0]


def test_the_appendix_divider_is_a_signpost_with_the_page_number_in_its_usual_box(tmp_path):
    out, _ = bl.build({"layout_sample": True, "slides": [sample("big_number"), sample("appendix_divider"), sample("big_number")]},
                      tmp_path / "a.pptx", strict=False)
    prs = Presentation(str(out))
    assert audit_deck.is_signpost(prs.slides[1])
    assert len({box(page_number(s, n)) for n, s in enumerate(prs.slides, 1)}) == 1
    assert "appendix_divider" in bl.QUIET and "appendix_divider" in checks.NOT_CONTENT


# ------------------------------------------------------------------ a scale of bare numbers says what it counts
def test_a_gantt_with_numbered_steps_needs_a_unit_name():
    c = sample("gantt")
    assert bl.validate(c, 1) == []
    del c["unit_name"]
    assert any("unit_name" in p and "bare numbers" in p for p in bl.validate(c, 1))
    c.pop("periods")
    c["unit_labels"] = [f"W{i}" for i in range(1, 25)][:24]
    c["rows"] = [dict(r, start=min(r["start"], 24), end=min(r["end"], 24), **({"milestone": min(r["milestone"], 24)} if "milestone" in r else {})) for r in c["rows"]]
    c["today"] = 9
    assert not any("unit_name" in p for p in bl.validate(c, 1))


# ------------------------------------------------------------------ source lines are the person's choice
def test_source_lines_can_be_left_off_and_notes_stay(tmp_path):
    c = sample("big_number")
    c["source"], c["note"] = "Finance ledger (placeholder)", "Figures are estimates."
    chart = {"type": "agenda", "title": "Two parts", "items": [{"heading": "One"}, {"heading": "Two"}], "source": "Plan (placeholder)"}
    for flag, shown in ((None, True), (False, False)):
        spec = {"layout_sample": True, "slides": [chart, copy.deepcopy(c)]}
        if flag is False:
            spec["source_lines"] = False
        out, _ = bl.build_mode(spec, tmp_path / f"s{shown}.pptx", "read", strict=False, spec_dir=tmp_path)
        text = "\n".join(sh.text_frame.text for s in Presentation(str(out)).slides for sh in s.shapes if sh.has_text_frame)
        assert ("Source:" in text) is shown and "Figures are estimates." in text


def test_the_audit_takes_a_deck_without_source_lines_when_told():
    assert "no_sources" in audit_deck.ALLOWANCES
