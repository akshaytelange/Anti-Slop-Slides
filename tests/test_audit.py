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


def test_bracketed_xx_is_a_draft_gap_only(tmp_path):
    from pptx import Presentation
    from pptx.util import Inches
    from audit_deck import audit_pptx

    p = Presentation()
    slide = p.slides.add_slide(p.slide_layouts[6])
    slide.shapes.add_textbox(0, 0, Inches(9), Inches(1)).text = "Plan for region XX needs [XX] orders"
    path = tmp_path / "ghost.pptx"
    p.save(path)
    draft = audit_pptx(path)
    assert draft["open_items"] == [{"slide": 1, "text": "[XX]"}]
    assert draft["ship_status"].startswith("DRAFT") and draft["score"] == 100
    final = audit_pptx(path, final=True)
    assert final["ship_status"] == "BLOCKED (FLOOR)"
    assert final["gate_counts"]["FLOOR"] == 1


@pytest.mark.parametrize("kind,tell", [
    ("tracker", 19), ("sticker", 19), ("appendix", 7), ("rag", 25), ("dashboard", 28)
])
def test_convention_requires_content_and_position(tmp_path, kind, tell):
    from audit_deck import audit_pptx
    from pptx import Presentation
    from pptx.dml.color import RGBColor
    from pptx.enum.shapes import MSO_SHAPE
    from pptx.util import Inches, Pt

    def label(text, x, y, w=3, size=12):
        sh = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(.35))
        sh.text = text
        sh.text_frame.paragraphs[0].runs[0].font.size = Pt(size)

    for valid in (True, False):
        p = Presentation()
        slide = p.slides.add_slide(p.slide_layouts[6])
        label("We need more capacity", .5, .6, 8, 22)
        if kind == "tracker":
            label("Review / Capacity" if valid else "OUR STRATEGY", .5, .02)
        elif kind == "sticker":
            label("Draft for discussion" if valid else "Key insights", .5, .02)
        elif kind == "appendix":
            if valid:
                table = slide.shapes.add_table(10, 2, 0, Inches(1.5), Inches(9), Inches(5)).table
                for cell in table.iter_cells():
                    cell.text = "The team reviews each open order every week"
            else:
                label("open order " * 80, 0, 2, 8)
        elif kind == "rag":
            label("Workstream", .5, 1.5)
            label("Status" if valid else "Design", 5, 1.5)
            for i, color in enumerate(("C12834", "D59A16", "1E8252")):
                label(["Sales", "Product", "Operations"][i], .5, 2+i)
                dot = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(5), Inches(2+i),
                                             Inches(.3), Inches(.3))
                dot.fill.solid()
                dot.fill.fore_color.rgb = RGBColor.from_string(color)
        else:
            label("Monthly service levels" if valid else "Impact estimates", .5, 1.2)
            for i in range(4):
                tile = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(2*i), Inches(2),
                                              Inches(1.8), Inches(1))
                tile.text = f"Site {i}%"
        path = tmp_path / "case.pptx"
        p.save(path)

        def flagged(report):
            findings = report["deck_findings"] + report["slides"][0]["findings"]
            return any(f["tell"].startswith(f"#{tell} ") for f in findings)

        assert flagged(audit_pptx(path))
        result = audit_pptx(path, allow=(kind,))
        assert flagged(result) != valid
        assert bool(result["exceptions"]) == valid


@pytest.mark.parametrize("collision", ["rule", "text", "background"])
def test_cover_collision_and_reminder(tmp_path, collision, capsys):
    from audit_deck import audit_pptx, print_report
    from pptx import Presentation
    from pptx.enum.shapes import MSO_SHAPE
    from pptx.util import Inches, Pt

    p = Presentation()
    slide = p.slides.add_slide(p.slide_layouts[6])
    p.slides.add_slide(p.slide_layouts[6])
    if collision == "background":
        slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, p.slide_width, p.slide_height)
    title = slide.shapes.add_textbox(Inches(.65), Inches(2.75), Inches(9), Inches(1.1))
    title.text = "Shift weekend dispatch to West within the current budget"
    title.text_frame.paragraphs[0].runs[0].font.size = Pt(36)
    if collision == "rule":
        slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(.65), Inches(3.72), Inches(1.4), Pt(2.5))
    elif collision == "text":
        slide.shapes.add_textbox(Inches(.65), Inches(3.55), Inches(4), Inches(.5)).text = "Review"
    path = tmp_path / "case.pptx"
    p.save(path)
    report = audit_pptx(path)
    assert report["ship_status"] == ("READY" if collision == "background" else "BLOCKED (FLOOR)")
    print_report(report)
    assert capsys.readouterr().out.rstrip().endswith("Render and look at every slide before sending.")


def test_launch_gridline_does_not_block_dates():
    from audit_deck import audit_pptx

    path = Path(__file__).resolve().parents[1] / "examples_pptx" / "launch_dependencies_redesign.pptx"
    report = audit_pptx(path)
    assert (report["score"], report["ship_status"]) == (94, "READY")


@pytest.mark.parametrize("color,thickness,blocked", [
    ("E2E8F0", .007, False), ("0F4C81", .007, True), ("E2E8F0", .03, True)
])
@pytest.mark.parametrize("connector", [False, True])
def test_rules_crossing_a_title(tmp_path, color, thickness, blocked, connector):
    from audit_deck import audit_pptx
    from pptx import Presentation
    from pptx.dml.color import RGBColor
    from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
    from pptx.util import Inches

    p = Presentation()
    s = p.slides.add_slide(p.slide_layouts[6])
    s.shapes.add_textbox(0, 0, Inches(8), Inches(1)).text = "A wrapped title crosses the rule"
    if connector:
        line = s.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, 0, Inches(.5), Inches(5), Inches(.5))
        line.line.width = Inches(thickness)
        line.line.color.rgb = RGBColor.from_string(color)
    else:
        rect = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, Inches(.5), Inches(5), Inches(thickness))
        rect.fill.solid()
        rect.fill.fore_color.rgb = RGBColor.from_string(color)
        rect.line.fill.background()
    path = tmp_path / "rule.pptx"
    p.save(path)
    assert bool(audit_pptx(path)["gate_counts"]["FLOOR"]) == blocked


@pytest.mark.parametrize("error", [KeyError, ValueError])
@pytest.mark.parametrize("script,hook", [
    ("audit_deck", "detect_title_and_eyebrow"),
    ("fix_deck", "strip_shadows_from_element"),
])
def test_processing_errors_are_not_reported_as_corrupt_input(tmp_path, monkeypatch, script, hook, error):
    import importlib
    from pptx import Presentation
    from pptx.util import Inches

    module = importlib.import_module(script)
    src = tmp_path / "valid.pptx"
    p = Presentation()
    slide = p.slides.add_slide(p.slide_layouts[6])
    slide.shapes.add_textbox(0, 0, Inches(8), Inches(1)).text = "Check the release date"
    p.save(src)
    args = ["--out", str(tmp_path / "fixed.pptx")] if script == "fix_deck" else []

    def fail(*args, **kwargs):
        raise error("processing bug")

    monkeypatch.setattr(module, hook, fail)
    monkeypatch.setattr(sys, "argv", [script, str(src), *args])
    with pytest.raises(error, match="processing bug"):
        module.main()
