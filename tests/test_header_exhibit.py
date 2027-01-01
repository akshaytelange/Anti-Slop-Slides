"""Tight header (content starts just under the rule) and the options exhibit: sublabels, bracket, takeaways."""
import json

import pytest
from pptx import Presentation
from pptx.util import Inches

import audit_deck
import build_deck

BARS = [{"label": "Bot + cleanup", "value": 241, "value_label": "241", "sublabel": "$250k build, 1.3-yr payback"},
        {"label": "Bot alone", "value": 158, "value_label": "158", "sublabel": "$160k build, 1.3-yr payback"},
        {"label": "Agent alone", "value": 94, "value_label": "94", "sublabel": "$220k build, 1.7-yr payback"},
        {"label": "Cleanup alone", "value": -40, "value_label": "-40", "sublabel": "$90k build, no payback"}]
TAKEAWAYS = [{"heading": "Cleanup pays through the bot", "body": "Alone it loses $40k; with the bot it adds $83k."},
             {"heading": "It fits", "body": "$250k of $400k and 11 of 15 developer-months."}]


def exhibit(**kw):
    s = {"type": "chart_table", "title": "Bot plus cleanup returns $241k, $83k more than the bot alone",
         "chart_heading": "3-year NPV, USD k", "highlight": "Bot + cleanup", "max_value": 260, "bars": BARS,
         "bracket": {"from": "Bot + cleanup", "to": "Bot alone", "label": "+$83k\nfrom cleanup"},
         "takeaways": TAKEAWAYS, "source": "Synthetic"}
    s.update(kw)
    return s


def build(tmp_path, *slides, **deck):
    src, out = tmp_path / "s.json", tmp_path / "s.pptx"
    src.write_text(json.dumps(dict({"title": "T", "slides": list(slides)}, **deck)), encoding="utf-8")
    build_deck.build_from_spec(src, out, None)
    return out, Presentation(out)


def body(slide):
    return [sh for sh in slide.shapes if build_deck.TITLE_RULE_Y + Inches(0.04) <= sh.top < build_deck.CONTENT_BOTTOM]


def box(slide, start):
    return next(sh for sh in slide.shapes if sh.has_text_frame and sh.text_frame.text.startswith(start))


@pytest.mark.parametrize("slide", [
    exhibit(),
    {"type": "comparison_table", "title": "Vendor A leads on three of four criteria",
     "columns": [{"label": "Option", "width": 2}, {"label": "Cost", "width": 1}], "rows": [["A", "Low"], ["B", "High"]]},
    {"type": "timeline", "title": "Three waves, each starting when the last proves out",
     "steps": [{"when": "Y1", "headline": "Tools", "detail": "Drafts."}, {"when": "Y2", "headline": "Model", "detail": "Teams."}]},
])
def test_content_starts_under_the_rule(tmp_path, slide):
    _, prs = build(tmp_path, slide)
    assert min(sh.top for sh in body(prs.slides[0])) == build_deck.BODY_TOP


def test_hero_metric_starts_where_other_slides_start(tmp_path):
    # It used to be centred in the exhibit area, which left a band under the title that no other slide has.
    hero = {"type": "hero_metric", "title": "$1.1M funds year one", "metric": "$1.1M", "metric_label": "Year-one cost",
            "blocks": [{"heading": "What it buys", "body": "A platform."}]}
    _, prs = build(tmp_path, hero)
    assert min(sh.top for sh in body(prs.slides[0])) == build_deck.BODY_TOP


def test_one_line_titles_keep_24pt_under_a_tracker(tmp_path):
    # 83 characters: one line in Calibri at 24 pt; the old estimate called it two and shrank it
    title = "Fixing the four late sites takes the network from 7.4% to 4.9%, starting with North"
    s = exhibit(title=title, section="Options")
    _, prs = build(tmp_path, s, sections=["Options", "Decision"])
    run = box(prs.slides[0], title).text_frame.paragraphs[0].runs[0]
    assert run.font.size == build_deck.SZ_TITLE


def test_exhibit_draws_sublabels_bracket_and_takeaways(tmp_path):
    out, prs = build(tmp_path, exhibit())
    slide = prs.slides[0]
    label = box(slide, "Bot + cleanup")
    assert label.text_frame.text == "Bot + cleanup\n$250k build, 1.3-yr payback"
    tag = box(slide, "+$83k")
    assert tag.text_frame.text == "+$83k\nfrom cleanup"
    # Bracket label sits between the two bars it joins, right of both value labels
    v1, v2 = box(slide, "241"), box(slide, "158")
    assert v1.top < tag.top + tag.height // 2 < v2.top + v2.height
    assert tag.left > max(v1.left + v1.width, v2.left + v2.width)
    # Takeaways in a right column, past the chart and the bracket
    head = box(slide, "Cleanup pays")
    assert head.left > tag.left + tag.width - Inches(0.1)
    assert head.left + head.width == build_deck.SLIDE_W - build_deck.M_RIGHT
    rep = audit_deck.audit_pptx(out, first_slide_is_cover=False)
    assert rep["ship_status"] == "READY", rep["top_issues"]


def test_exhibit_rejects_bad_options(tmp_path):
    with pytest.raises(ValueError, match="two bar labels"):
        build(tmp_path, exhibit(bracket={"from": "Bot + cleanup", "to": "Nope", "label": "x"}))
    with pytest.raises(ValueError, match="either a table or takeaways"):
        build(tmp_path, exhibit(table_heading="T", table_columns=[{"label": "A", "width": 1}], table_rows=[["1"]]))
    with pytest.raises(ValueError, match="one to three"):
        build(tmp_path, exhibit(takeaways=TAKEAWAYS * 2))


def test_title_size_does_not_depend_on_installed_fonts(monkeypatch):
    # CI and many laptops have neither Calibri nor Carlito: the line count must not change there
    from PIL import ImageFont

    def no_font(*_a, **_k):
        raise OSError("font not installed")
    monkeypatch.setattr(ImageFont, "truetype", no_font)
    one = "Fixing the four late sites takes the network from 7.4% to 4.9%, starting with North"
    for family in ("Calibri", "Arial"):
        assert len(build_deck._BOLD_WIDTHS[family.lower()]) == len(build_deck._WIDTH_CHARS)
    assert build_deck._title_lines(one, "Calibri", 12.0) == 1
    assert build_deck._title_lines(one + ", then the two sites in the South", "Calibri", 12.0) == 2
