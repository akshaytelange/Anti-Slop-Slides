import json
import sys
from pathlib import Path

import pytest
from pptx import Presentation

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "layouts"))

import build_layouts as bl  # noqa: E402
from kit import H, W, Deck  # noqa: E402
from library import REGISTRY  # noqa: E402

import audit_deck  # noqa: E402


@pytest.mark.parametrize("lid", sorted(REGISTRY))
def test_example_fits_and_builds(lid, tmp_path):
    slide = {"layout": lid, **REGISTRY[lid]["example"]}
    assert bl.validate(slide, 1) == []
    out, notes = bl.build({"slides": [slide]}, tmp_path / "one.pptx")
    assert notes == []
    s = Presentation(str(out)).slides[0]
    d = Deck()
    for sh in s.shapes:
        assert sh.left >= 0 and sh.top >= 0
        assert sh.left + sh.width <= d.E(W) + 2 and sh.top + sh.height <= d.E(H) + 2
        assert not sh._element.xpath(".//a:outerShdw")


@pytest.mark.parametrize("theme", ["white_teal", "warm_teal", "neutral_slate"])
def test_gallery_passes_the_audit(theme, tmp_path):
    spec = {"theme": theme, "slides": [{"layout": k, **e["example"]} for k, e in REGISTRY.items()]}
    out, _ = bl.build(spec, tmp_path / "gallery.pptx")
    report = audit_deck.audit_pptx(out)
    assert report["ship_status"] == "READY"
    assert report["gate_counts"]["FLOOR"] == 0 and report["gate_counts"]["REFLEX"] == 0


def test_nothing_sits_above_the_title(tmp_path):
    out, _ = bl.build({"slides": [{"layout": "chevron_flow", **REGISTRY["chevron_flow"]["example"]}]}, tmp_path / "t.pptx")
    shapes = [sh for sh in Presentation(str(out)).slides[0].shapes if sh.has_text_frame and sh.text_frame.text]
    assert min(shapes, key=lambda sh: sh.top).text_frame.text.startswith("A supplier now moves")


def test_too_much_content_is_refused(tmp_path):
    slide = {"layout": "chevron_flow", **REGISTRY["chevron_flow"]["example"]}
    slide["steps"] = slide["steps"] + slide["steps"]
    assert any("holds at most 6" in p for p in bl.validate(slide, 1))
    with pytest.raises(SystemExit):
        bl.build({"slides": [slide]}, tmp_path / "x.pptx")


def test_unknown_layout_points_to_custom():
    assert "custom layout" in bl.validate({"layout": "nope", "title": "x"}, 1)[0]


def test_suggest_matches_the_users_picks():
    assert bl.suggest("how does the process work step by step", 5)[0][1]["id"] == "chevron_flow"
    assert bl.suggest("what is the one number and how is it worked out")[0][1]["id"] == "big_number"
    assert bl.suggest("zzz qqq") == []


def test_catalog_is_current():
    # A layout added under layouts/custom/ joins the catalog, so load those before comparing.
    bl.load_custom()
    saved = json.loads((ROOT / "layouts" / "catalog.json").read_text())
    assert saved == json.loads(json.dumps(bl.all_entries()))


def test_theme_from_one_colour(tmp_path, monkeypatch):
    import kit
    tmp = tmp_path / "themes.json"
    tmp.write_text((ROOT / "themes.json").read_text())
    monkeypatch.setattr(kit, "THEMES_PATH", tmp)
    bl.add_theme("demo", "#1F3A8A")
    assert kit.load_theme("demo")["accent"] == "1F3A8A"
    out, _ = bl.build({"theme": "demo", "slides": [{"layout": "big_number", **REGISTRY["big_number"]["example"]}]}, tmp_path / "d.pptx")
    assert out.exists()


def _theme_xml(path):
    import zipfile
    return zipfile.ZipFile(path).read("ppt/theme/theme1.xml").decode()


def test_colours_follow_the_powerpoint_theme(tmp_path):
    """Design > Variants > Colors must recolour the deck, so slides hold no fixed colour codes."""
    import re
    import zipfile
    spec = {"slides": [{"layout": k, **e["example"]} for k, e in REGISTRY.items()]}
    out, _ = bl.build(spec, tmp_path / "g.pptx")
    z = zipfile.ZipFile(out)
    fixed = set()
    for name in z.namelist():
        if re.match(r"ppt/(slides|charts)/[^/]+\.xml$", name):
            fixed |= set(re.findall(r'srgbClr val="([0-9A-Fa-f]{6})"', z.read(name).decode()))
    assert fixed <= {"991B1B", "B45309"}  # only the red and amber risk levels keep a fixed colour
    theme = _theme_xml(out)
    assert 'clrScheme name="white_teal"' in theme and '<a:accent1><a:srgbClr val="0F5A5E"/>' in theme
    assert 'typeface="Calibri"' in theme


def test_one_spec_mixes_chart_and_visual_layouts(tmp_path):
    import build_deck
    out = tmp_path / "mixed.pptx"
    build_deck.build_from_spec(ROOT / "examples" / "layout_library_spec.json", out, None)
    prs = Presentation(str(out))
    assert len(prs.slides) == 7
    chart_slide = prs.slides[3]
    xml = chart_slide._element.xml + "".join(sh.chart._chartSpace.xml for sh in chart_slide.shapes if getattr(sh, "has_chart", False))
    assert "0F5A5E" not in xml and 'schemeClr val="accent1"' in xml
    assert audit_deck.audit_pptx(out)["ship_status"] == "READY"


def test_the_step_the_title_names_can_carry_the_accent(tmp_path):
    """The accent marks the step the title is about: `highlight`, else the one step the title names,
    else no step at all. No step is coloured by default."""
    import library
    import modes
    assert "accent" not in library._ramp(None, 4)
    steps = [{"name": n} for n in ("Intake", "Score", "Approve", "Build")]
    assert library._hot({"title": "Scoring is where most ideas stop", "steps": steps}, 4) == 1      # "Score" meets "Scoring"
    assert library._hot({"title": "An idea moves through four steps in two weeks", "steps": steps}, 4) == -1
    assert library._ramp(None, 4, library._hot({"highlight": 2}, 4)).index("accent") == 1
    assert "accent" not in library._ramp(None, 4, library._hot({"highlight": 0}, 4))
    for lid in ("chevron_flow", "roadmap"):
        c = {"layout": lid, **REGISTRY[lid]["example"], "highlight": 2}
        assert bl.validate(c, 1) == []
        shown = modes._steps(c)
        assert [s.get("highlight") for s in shown] == [2]
        out, _ = bl.build({"slides": [c]}, tmp_path / f"{lid}.pptx")
        assert out.exists()
    six = {"layout": "chevron_flow", "title": "Six steps, and the title names the fifth", "highlight": 5,
           "steps": [{"name": f"Step {i}", "details": ["Detail"]} for i in range(1, 7)]}
    assert [s["highlight"] for s in modes._steps(six)] == [0, 2]


def test_a_twelve_month_column_line_builds_in_both_versions(tmp_path, monkeypatch):
    months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    c = {"layout": "column_line", "title": "The rate rose in the second half while the size stood still",
         "categories": months, "columns": list(range(100, 112)), "line": [3.0 + i / 10 for i in range(12)],
         "column_label": "Size", "line_label": "Rate", "source": "Placeholder data"}
    c = {**REGISTRY["column_line"]["example"], **c}
    spec = {"slides": [c]}
    assert bl.validate(c, 1) == [] and bl.validate(c, 1, "present") == []
    spec["presentation"] = "simple"
    shown, _, _ = bl.present_spec(spec)
    assert len(shown["slides"][0]["categories"]) == len(shown["slides"][0]["columns"]) == len(shown["slides"][0]["line"]) == 12
    # A lower screen limit cuts all three lists together (it used to cut the labels only and crash).
    import modes
    monkeypatch.setitem(modes.PRESENT["column_line"], "categories", {"max_items": 8, "item_chars": 10})
    cut = bl.present_spec(spec)[0]["slides"][0]
    assert len(cut["categories"]) == len(cut["columns"]) == len(cut["line"]) == 8
    out, _ = bl.build_mode(spec, tmp_path / "c.pptx", mode="present", strict=False)
    assert out.exists()


def test_rows_the_screen_cannot_hold_are_never_dropped_silently():
    risks = {"layout": "risk_pairs", **REGISTRY["risk_pairs"]["example"]}
    risks["risks"] = [{"risk": f"Risk {i}", "level": "High", "mitigation": f"Plan {i}"} for i in range(1, 5)]
    kept = bl.present_spec({"slides": [risks]})[0]["slides"]
    assert [len(s["risks"]) for s in kept] == [4]                        # by default the screen keeps the pre-read slide whole
    shown, _, said = bl.present_spec({"presentation": "simple", "slides": [risks]})
    assert [len(s["risks"]) for s in shown["slides"]] == [2, 2]          # the simpler version continues on a second slide
    assert any("continue on 1 more slide" in m for m in said)
    heat = {"layout": "heat_table", **REGISTRY["heat_table"]["example"]}
    heat["rows"] = [{"name": f"r{i}", "values": heat["rows"][0]["values"]} for i in range(7)]
    shown, _, said = bl.present_spec({"presentation": "simple", "slides": [heat]})
    assert len(shown["slides"]) == 1 and any("first 6 of 7" in m and "speaker notes" in m for m in said)
    five = {"layout": "before_after", **REGISTRY["before_after"]["example"]}
    five["rows"] = five["rows"] + [{"aspect": "Audit", "left": "Every job", "right": "One in ten"}]
    shown, _, said = bl.present_spec({"presentation": "simple", "slides": [five]})
    assert len(shown["slides"][0]["rows"]) == 5 and said == []


def test_a_long_chosen_label_fits_its_pill(tmp_path):
    c = {"layout": "option_cards", **REGISTRY["option_cards"]["example"], "chosen_label": "Recommended"}
    out, _ = bl.build({"slides": [c]}, tmp_path / "o.pptx")
    pill = next(sh for sh in Presentation(out).slides[0].shapes if sh.has_text_frame and sh.text_frame.text == "Recommended")
    assert pill.width >= Deck().pill_w("Recommended") * 9525 * 0.99


def test_claim_basis_is_allowed_on_a_layout_slide():
    c = {"layout": "big_number", **REGISTRY["big_number"]["example"], "claim_basis": [{"claim": "None", "basis": "file"}]}
    assert bl.validate(c, 1) == []


def test_shared_checks_and_layouts_match_the_saved_list():
    """Fails when a script or shared layout changed without `check_skill_files.py --update`."""
    sys.path.insert(0, str(ROOT / "scripts"))
    import check_skill_files
    assert check_skill_files.changed() == []


FIGURES = ["£2.57m", "₹29.5 lakh", "₹1,20,000", "₹4.2 crore", "1,280", "38%"]


def _lines(shape):
    """Lines a one-paragraph figure needs in its box, by the kit's own width estimate."""
    import kit
    size = shape.text_frame.paragraphs[0].runs[0].font.size.pt
    return kit.figure_width(shape.text_frame.text, size) / (shape.width / kit.EMU_PER_PX), size


@pytest.mark.parametrize("figure", FIGURES)
def test_a_big_figure_keeps_its_unit_on_one_line(figure, tmp_path):
    """A figure is never broken from its unit or trimmed: it steps down a size instead."""
    import kit
    big = {"layout": "big_number", **REGISTRY["big_number"]["example"], "number": figure}
    cover = {"layout": "cover_hero", **REGISTRY["cover_hero"]["example"], "number": figure}
    spec = {"slides": [cover, big]}
    assert [p for c in spec["slides"] for p in bl.validate(c, 1)] == []
    for mode in ("read", "present"):
        out, problems = bl.build_mode(spec, tmp_path / f"{mode}.pptx", mode, strict=False)
        assert not [p for p in problems if " number" in p]
        for slide in Presentation(out).slides:
            shown = [sh for sh in slide.shapes if sh.has_text_frame and sh.text_frame.text == figure]
            assert shown, f"{figure} is not on the slide whole"
            share, size = _lines(shown[0])
            assert share <= 1.0, f"{figure} at {size} pt needs {share:.2f} of its box width"
            assert size in kit.T_DISPLAY
    assert kit.figure_size("38%", 376) == 96 and kit.figure_size("₹29.5 lakh", 376) < 96


def test_figures_stay_whole_beside_four_points(tmp_path):
    pts = [{"head": f"Point {i}", "number": n, "number_label": "a year"} for i, n in enumerate(FIGURES[:4], 1)]
    c = {"layout": "stage_points", "title": "Four points, each with its figure and unit", "points": pts, "source": "Placeholder"}
    assert bl.validate(c, 1) == []
    out, _ = bl.build_mode({"slides": [c]}, tmp_path / "p.pptx", "present")
    slide = Presentation(out).slides[0]
    for n in FIGURES[:4]:
        sh = next(s for s in slide.shapes if s.has_text_frame and s.text_frame.text == n)
        assert _lines(sh)[0] <= 1.0
