"""Chart rules from the data-storytelling pass: words tied to data, labels on marks, one accent."""
import json
import zipfile
from pathlib import Path

import pytest

from pptx import Presentation
from pptx.dml.color import RGBColor

import build_deck

ROOT = Path(__file__).resolve().parents[1]


def build(tmp_path, slides, theme=None):
    source, output = tmp_path / "in.json", tmp_path / "out.pptx"
    source.write_text(json.dumps({"slides": slides}), encoding="utf-8")
    build_deck.build_from_spec(source, output, theme)
    return Presentation(output)


def runs(slide):
    return [r for sh in slide.shapes if sh.has_text_frame for p in sh.text_frame.paragraphs for r in p.runs]


def texts(slide):
    return [sh.text_frame.text for sh in slide.shapes if sh.has_text_frame]


def accent(theme="neutral_slate"):
    return build_deck.load_theme(theme)["accent"]


DUMBBELL = {"type": "dumbbell", "title": "South misses the target by 13 points", "before_label": "Actual",
            "after_label": "Target", "rows": [{"label": "South", "before": 18, "after": 5, "highlight": True},
                                              {"label": "North", "before": 8, "after": 5}]}


def test_focus_phrases_whole_words_only():
    spec = {"series": [{"name": "Pine", "highlight": True}, {"name": "Elm"}], "highlight": "Park"}
    assert build_deck.focus_phrases(spec, "Pine beat Elm at Park") == ["Park", "Pine"]
    assert build_deck.focus_phrases(spec, "Pineapple sales rose") == []
    assert build_deck.focus_phrases(dict(spec, title_accent=False), "Pine won") == []
    assert build_deck.focus_phrases({"title_accent": "21 points"}, "Atlas fell 21 points") == ["21 points"]


def test_title_names_highlight_in_accent(tmp_path):
    slide = build(tmp_path, [DUMBBELL]).slides[0]
    coloured = [r.text for r in runs(slide) if r.font.color.rgb == accent() and r.font.size == build_deck.SZ_TITLE]
    assert coloured == ["South"]


def test_dumbbell_labels_first_row_and_greys_other_rows(tmp_path):
    slide = build(tmp_path, [DUMBBELL]).slides[0]
    assert texts(slide).count("Actual") == 1 and texts(slide).count("Target") == 1
    dots = [sh for sh in slide.shapes if sh.shape_type == 1 and sh.auto_shape_type == build_deck.MSO_SHAPE.OVAL]
    assert sum(d.fill.fore_color.rgb == accent() for d in dots) == 1


def test_diverging_bar_uses_only_the_accent_hue(tmp_path):
    spec = {"type": "diverging_bar", "title": "Mining trails", "pos_labels": ["Yes", "Maybe"], "neg_labels": ["No", "Never"],
            "rows": [{"label": "Mining", "pos": [10, 20], "neg": [30, 40], "highlight": True}]}
    slide = build(tmp_path, [spec]).slides[0]
    theme = build_deck.load_theme("neutral_slate")
    allowed = {theme[k] for k in ("accent", "ink", "bar_total", "bar_ctx", "rule")} | {build_deck.lighter(theme["accent"], 0.45)}
    fills = {sh.fill.fore_color.rgb for sh in slide.shapes if sh.shape_type == 1 and sh.fill.type == 1}
    assert fills <= allowed and RGBColor(0xDC, 0x26, 0x26) not in fills


def test_line_chart_names_the_comparison_line_in_the_title(tmp_path):
    deck = json.loads((ROOT / "examples" / "charts" / "adaptive.json").read_text(encoding="utf-8"))
    chart = next(sh for sh in build(tmp_path, deck["slides"][:1]).slides[0].shapes if sh.has_chart).chart
    labels = {}
    for ser in chart.series:
        for i in range(len(list(ser.values))):
            point = ser.points[i]
            if point._element is not None and point.data_label.has_text_frame:
                labels.setdefault(ser.name, []).append(point.data_label.text_frame.text)
    assert any(t.startswith("Cedar") and "93" in t for t in labels.get("Cedar", []))
    assert any(t.startswith("Pine") and "91" in t for t in labels.get("Pine", []))
    assert "Elm" not in labels


def test_commentary_headings_are_not_accent(tmp_path):
    deck = json.loads((ROOT / "examples" / "charts" / "adaptive.json").read_text(encoding="utf-8"))
    slide = build(tmp_path, deck["slides"][:1]).slides[0]
    heading = next(r for r in runs(slide) if r.text.startswith("Cedar still"))
    assert heading.font.color.rgb != accent()


BRIDGE = {"type": "waterfall", "title": "Costs fall to 153", "steps": [
    {"label": "Case", "value": 357, "kind": "start"}, {"label": "Volume", "value": -107},
    {"label": "Rate", "value": -97}, {"label": "Result", "value": 153, "kind": "total"}]}


def test_waterfall_without_highlight_accents_only_the_largest_step(tmp_path):
    assert build_deck.waterfall_highlights(BRIDGE) == {"Volume"}
    assert build_deck.waterfall_highlights(dict(BRIDGE, highlight=[])) == set()
    drops = next(sh for sh in build(tmp_path, [BRIDGE]).slides[0].shapes if sh.has_chart).chart.series[3]
    assert drops.format.fill.fore_color.rgb == build_deck.load_theme("neutral_slate")["muted"]
    assert drops.points[1].format.fill.fore_color.rgb == accent()


@pytest.mark.theme_links
def test_chart_only_deck_follows_the_powerpoint_colour_menu(tmp_path):
    spec = {"type": "diverging_bar", "title": "Mining trails", "pos_labels": ["Yes", "Maybe"], "neg_labels": ["No", "Never"],
            "rows": [{"label": "Mining", "pos": [10, 20], "neg": [30, 40], "highlight": True}]}
    build(tmp_path, [DUMBBELL, spec, BRIDGE])
    hexcode = str(accent())
    with zipfile.ZipFile(tmp_path / "out.pptx") as z:
        parts = {n: z.read(n).decode("utf-8") for n in z.namelist() if n.endswith(".xml")}
    theme_xml = next(v for n, v in parts.items() if "/theme/theme" in n)
    assert hexcode in theme_xml  # the palette is stored as the file's theme
    for name, xml in parts.items():
        if "/slides/slide" in name or "/charts/chart" in name:
            assert f'srgbClr val="{hexcode}"' not in xml, name
    assert 'schemeClr val="accent1"><a:satMod' in parts["ppt/slides/slide2.xml"]  # lighter accent steps too
