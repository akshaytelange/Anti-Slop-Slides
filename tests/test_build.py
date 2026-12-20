import pytest
from pptx import Presentation
from pptx.util import Inches

import build_deck as b


def build(kind, **fields):
    p = Presentation()
    p.slide_width = b.SLIDE_W
    s = p.slides.add_slide(p.slide_layouts[6])
    b.RENDERERS[kind](s, b.load_theme("neutral_slate"),
                      {"title": "Review the pilot", **fields}, 1, "Source: Synthetic")
    return s.shapes


def test_two_line_cover_clears_rule():
    title, rule, subtitle = build("cover", title="Shift weekend dispatch to West within the current budget",
                                  subtitle="Monthly steering review")
    assert title.height > Inches(1.4)
    assert title.top + title.height < rule.top < subtitle.top


def test_hero_currency_keeps_minor_units():
    value = "$9,250,000,000.25"
    shapes = build("hero_metric", metric=value, metric_label="Revenue", blocks=[])
    number = next(s for s in shapes if s.has_text_frame and s.text == value)
    assert not number.text_frame.word_wrap
    assert 24 <= number.text_frame.paragraphs[0].runs[0].font.size.pt < 40


def test_negative_bars_extend_left_of_zero():
    args = dict(chart_heading="Change", bars=[dict(label="Loss", value=-3),
                                             dict(label="Gain", value=6)])
    shapes = build("chart_table", **args)
    bars = [s for s in shapes if s.shape_type == 1 and s.height > Inches(.25)
            and s.width > Inches(.1)]
    gain, loss = bars
    assert abs(loss.left + loss.width - gain.left) < 3
    assert abs(gain.width - 2 * loss.width) < 3
    native = build("chart_table", native_chart=True, **args)
    assert next(s.chart for s in native if s.has_chart).value_axis.minimum_scale <= -3


@pytest.mark.parametrize("value", [None, "", "unknown"])
def test_missing_value_identifies_category(value):
    with pytest.raises(ValueError, match="numeric bar value for 'West'"):
        build("chart_table", bars=[dict(label="West", value=value)], chart_heading="Sales")


def test_one_observation_is_visible():
    shapes = build("line_chart", categories=["June"], series=[dict(name="Net", values=[4])])
    series = next(s.chart for s in shapes if s.has_chart).series[0]
    assert series.marker.style == b.XL_MARKER_STYLE.CIRCLE
    assert series.values == (4.0,)


@pytest.mark.parametrize("case", range(1, 7))
def test_brief_numbers_and_rank_survive_build(tmp_path, case):
    import csv
    import json
    import re
    from pathlib import Path
    from audit_deck import audit_pptx

    root = Path(__file__).parent / "corpus" / "briefs" / str(case)
    with (root / "input.csv").open() as f:
        rows = list(csv.reader(f))[1:]
    values = sorted(((name, int(v)) for name, v in rows), key=lambda pair: -pair[1])
    spec = root / "spec.json"
    output = tmp_path / "brief.pptx"
    b.build_from_spec(spec, output, None)
    report = audit_pptx(output, final=True)
    assert report["ship_status"] == "READY"
    total = sum(v for _, v in values)
    titles = report["storyline"]
    assert list(map(int, re.findall(r"\d+", titles[1]))) == [values[0][1], total]
    if case <= 4:
        assert list(map(int, re.findall(r"\d+", titles[2]))) == [sum(v for _, v in values[:2]), total]
    actions = json.loads(spec.read_text())["slides"][-1]["actions"]
    assert actions[0]["due"] in titles[-1]
    assert all(action["due"] in (root / "prompt.txt").read_text() for action in actions)
    shapes = Presentation(output).slides[1].shapes
    items = sorted((s.top, s.text) for s in shapes if s.has_text_frame and s.text in dict(values))
    assert [name for _, name in items] == [name for name, _ in values]


def test_committed_starter_matches_generated_slides(tmp_path):
    from pathlib import Path
    from audit_deck import audit_pptx
    from build_starter_deck import build_deck
    from pptx import Presentation

    starter = Path(__file__).resolve().parents[1] / "examples_pptx" / "neutral_slate_starter.pptx"
    generated = tmp_path / "starter.pptx"
    build_deck(generated)

    def layout(path):
        return [[(sh.name, sh.left, sh.top, sh.width, sh.height, getattr(sh, "text", None))
                 for sh in slide.shapes] for slide in Presentation(path).slides]

    assert layout(starter) == layout(generated)
    report = audit_pptx(starter)
    assert (report["score"], report["ship_status"]) == (100, "DRAFT (3 open items)")
