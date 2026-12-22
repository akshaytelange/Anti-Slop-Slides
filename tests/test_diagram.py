"""The diagram layout (a diagram-design export in the standard page) and the diagram-design profile writer."""
import json

import pytest
from PIL import Image
from pptx import Presentation
from pptx.util import Inches

import audit_deck
import build_deck
import diagram_profile

TITLE = "Vendor record mismatches send 210 of 1,000 pilot invoices to staff"


def svg(path, w, h, size=16, title="Invoice flow", desc="Three checks route exceptions to staff."):
    path.write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}"><title>{title}</title><desc>{desc}</desc>'
        f'<rect width="100%" height="100%" fill="#FFFFFF"/>'
        f'<text x="10" y="40" font-size="{size}" font-weight="600">Check</text>'
        f'<text x="10" y="80" font-size="12">sublabel</text></svg>', encoding="utf-8")


def png(path, w, h):
    Image.new("RGB", (w, h), "white").save(path)


def build(tmp_path, slide):
    src, out = tmp_path / "s.json", tmp_path / "s.pptx"
    src.write_text(json.dumps({"title": "T", "slides": [slide]}), encoding="utf-8")
    build_deck.build_from_spec(src, out, None)
    return out, Presentation(out)


def pictures(slide):
    return [sh for sh in slide.shapes if sh.shape_type == 13]


@pytest.mark.parametrize("extra, size", [({}, (1152, 544)), ({"note": "n"}, (1152, 500)),
                                         ({"takeaways": [{"heading": "h", "body": "b"}]}, (760, 544))])
def test_viewbox_matches_frame(extra, size):
    assert build_deck.diagram_viewbox(extra) == size


def test_diagram_fills_exhibit_with_alt_text_and_audits_ready(tmp_path):
    w, h = build_deck.diagram_viewbox({"note": "n"})
    svg(tmp_path / "d.svg", w, h)
    png(tmp_path / "d.png", w * 2, h * 2)
    out, prs = build(tmp_path, {"type": "diagram", "title": TITLE, "image": "d.png", "svg": "d.svg",
                                "note": "Check order is illustrative.", "source": "Synthetic"})
    pic, = pictures(prs.slides[0])
    assert pic.top == build_deck.BODY_TOP
    assert abs(pic.width - build_deck.CONTENT_W) < Inches(0.02)
    assert pic.top + pic.height <= build_deck.CONTENT_BOTTOM - Inches(0.45) + Inches(0.01)
    cnv = pic._element.find(".//{http://schemas.openxmlformats.org/presentationml/2006/main}cNvPr")
    assert cnv.get("descr") == "Invoice flow. Three checks route exceptions to staff."
    rep = audit_deck.audit_pptx(out, first_slide_is_cover=False)
    assert rep["ship_status"] == "READY", rep["top_issues"]


def test_diagram_beside_takeaways(tmp_path):
    w, h = build_deck.diagram_viewbox({"takeaways": [1]})
    svg(tmp_path / "d.svg", w, h)
    png(tmp_path / "d.png", w * 2, h * 2)
    _, prs = build(tmp_path, {"type": "diagram", "title": TITLE, "image": "d.png", "svg": "d.svg", "source": "S",
                              "takeaways": [{"heading": "Vendor data first", "body": "210 of 480 exceptions."}]})
    pic, = pictures(prs.slides[0])
    assert abs(pic.width - int(build_deck.CONTENT_W * 0.66)) < Inches(0.02)
    head = next(sh for sh in prs.slides[0].shapes if sh.has_text_frame and sh.text_frame.text.startswith("Vendor data first"))
    assert head.left > pic.left + pic.width


@pytest.mark.parametrize("vb, px, size, match", [
    ((1000, 600), (2000, 1200), 16, "draw it at viewBox 0 0 1152 544"),   # diagram-design's default canvas
    ((1152, 544), (2304, 1088), 9, "presentation type ramp"),             # standard ramp prints at 7 pt
    ((1152, 544), (1152, 544), 16, "export the PNG at 2x"),               # 1x export
    ((1152, 544), (2000, 1200), 16, "different shapes"),
])
def test_diagram_refuses_bad_exports(tmp_path, vb, px, size, match):
    svg(tmp_path / "d.svg", *vb, size=size)
    png(tmp_path / "d.png", *px)
    with pytest.raises(ValueError, match=match):
        build(tmp_path, {"type": "diagram", "title": TITLE, "image": "d.png", "svg": "d.svg", "source": "S"})


def test_audit_flags_picture_without_alt_text(tmp_path):
    w, h = build_deck.diagram_viewbox({})
    png(tmp_path / "d.png", w * 2, h * 2)
    out, _ = build(tmp_path, {"type": "diagram", "title": TITLE, "image": "d.png", "source": "S"})
    rep = audit_deck.audit_pptx(out, first_slide_is_cover=False)
    tells = [f["tell"] for sl in rep["slides"] for f in sl["findings"]]
    assert "#29 Picture without alt text" in tells


GUIDE = """# Style Guide

### Semantic roles

| Role | Purpose | Light | Dark |
|---|---|---|---|
""" + "".join(f"| `{r}` | x | `#000000` | `#ffffff` |\n" for r in
              ["paper", "paper-2", "ink", "ink-strong", "muted", "soft", "rule", "rule-solid", "accent", "accent-tint", "link"]) + """
## Typography

| Role | Family | Size | Weight | Use |
|---|---|---|---|---|
| `title` | Instrument Serif | 1.75rem | 400 | H1 |
| `node-name` | Geist | 12px | 600 | Labels |
| `callout` | Instrument Serif *italic* | 14px | 400 | Asides |

### Font source

Font source: `web`

## Other
"""


def test_profile_maps_theme_and_goes_offline():
    themes = json.loads(build_deck.THEMES_PATH.read_text(encoding="utf-8"))
    slug, text = diagram_profile.build_profile(GUIDE, "neutral_slate", themes["neutral_slate"], "2026-12-22")
    assert slug == "anti-slop-neutral-slate"
    assert text.startswith("<!-- diagram-design-profile\n") and "slug: anti-slop-neutral-slate" in text
    assert "| `paper` | x | `#FFFFFF` |" in text and "| `accent` | x | `#0F4C81` |" in text
    assert "| `node-name` | Calibri |" in text and "| `callout` | Calibri *italic* |" in text
    assert "Font source: `system`" in text and "Geist" not in text and "Instrument" not in text


def test_every_theme_passes_diagram_design_contrast():
    themes = json.loads(build_deck.THEMES_PATH.read_text(encoding="utf-8"))
    for name, theme in themes.items():
        assert diagram_profile.check_contrast(diagram_profile.roles_for(theme)) == [], name


def test_profile_refuses_unknown_guide_shape():
    themes = json.loads(build_deck.THEMES_PATH.read_text(encoding="utf-8"))
    with pytest.raises(ValueError, match="Semantic roles"):
        diagram_profile.build_profile("# nothing here\n", "neutral_slate", themes["neutral_slate"], "2026-12-22")
