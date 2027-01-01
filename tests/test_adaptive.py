"""Build through the public spec path so page furniture and templates are covered."""
import json
from pathlib import Path

import pytest
from pptx import Presentation
from pptx.util import Pt

import build_deck
import chart_layout
import evidence_checks
import storyboard


def example(name="adaptive"):
    path = Path(__file__).resolve().parents[1] / "examples" / "charts" / (name + ".json")
    return json.loads(path.read_text(encoding="utf-8"))


def build(tmp_path, deck):
    source, output = tmp_path / "input.json", tmp_path / "output.pptx"
    source.write_text(json.dumps(deck), encoding="utf-8")
    build_deck.build_from_spec(source, output, None)
    return Presentation(output)


def native(slide):
    return next(s for s in slide.shapes if s.has_chart)


def test_line_geometry_and_values(tmp_path):
    spec = example()
    prs = build(tmp_path, spec)
    assert prs.slide_width * 9 == prs.slide_height * 16
    assert prs._element.sldSz.get("type") == "screen16x9"
    for i, width in enumerate([588, 872]):
        frame = native(prs.slides[i])
        assert frame.left == Pt(44)
        assert frame.width == pytest.approx(Pt(width), abs=2)
        assert frame.top + frame.height <= Pt(500)
        chart = frame.chart
        assert tuple(chart.series[1].values) == tuple(spec["slides"][i]["series"][1]["values"])
        assert (chart.value_axis.minimum_scale, chart.value_axis.maximum_scale) == (60, 100)
        assert chart.value_axis.major_unit == 10
        assert not chart.value_axis.has_major_gridlines
    for i in (0, 2, 4):
        right = [s for s in prs.slides[i].shapes if s.left >= Pt(664) and s.top < Pt(500)]
        assert len(right) == 4
        for s in right:
            assert s.left == Pt(664) and s.width == Pt(252)
            assert s.top + s.height <= Pt(500)
            assert s.text_frame.paragraphs[0].runs[0].font.size >= Pt(18)
        for s in prs.slides[i].shapes:
            if Pt(80) < s.top < Pt(485) and s.left < Pt(664):
                assert s.left + s.width <= Pt(632) + 2
        assert not any(s.left == Pt(664) for s in prs.slides[i+1].shapes)


def test_signed_bridge_and_ranked_bars(tmp_path):
    prs = build(tmp_path, example())
    for i in (2, 3):
        values = {s.text for s in prs.slides[i].shapes if s.has_text_frame}
        assert {"+$83.88k", "-$90.00k", "-$6.12k", "0"} <= values
        assert 'val="dash"' not in prs.slides[i]._element.xml
    for i in (4, 5):
        positions = {s.text: s.top for s in prs.slides[i].shapes if s.has_text_frame}
        assert positions["Park"] < positions["Mill"] < positions["Quay"]
        assert positions["18%"] == positions["Park"]


def test_positive_bridge_and_native_bar(tmp_path):
    _, _, bridge, _, bars, _ = example()["slides"]
    for step, value in zip(bridge["steps"], [100, 20, 120]):
        step["value"] = value
    bars["native_chart"] = True
    for row in bars["bars"]:
        row.pop("value_label")
    prs = build(tmp_path, {"slides": [bridge, bars]})
    for slide in prs.slides:
        assert native(slide).width == Pt(588)


def test_fit_reserves_copy_and_footer(tmp_path):
    s = example()["slides"][1]
    s["title"] = "Pine nearly caught Cedar"
    with_copy = dict(s, lead="The same teams reported each month.", footnote="Reporting dates vary.",
                     source="Quarterly review", sticker="Draft")
    prs = build(tmp_path, {"slides": [s, with_copy]})
    short, long = [native(slide) for slide in prs.slides]
    assert short.height > long.height
    for key in ("note", "footnote", "source"):
        box = next(sh for sh in prs.slides[1].shapes if sh.has_text_frame
                   and " ".join(sh.text.split()) == ("Source: " if key == "source" else "") + with_copy[key])
        assert box.top >= long.top + long.height


def test_density_and_room():
    frame = chart_layout.plot_frame
    assert frame("line_chart", True, 100, 500, 8).height > frame("line_chart", True, 100, 500, 16).height
    assert frame("chart_table", True, 100, 500, 2).height < frame("chart_table", True, 100, 500, 6).height
    with pytest.raises(ValueError, match="full_width"):
        frame("line_chart", True, 100, 500, 24)
    assert frame("line_chart", False, 100, 500, 24).width == 872
    with pytest.raises(ValueError, match="height"):
        frame("waterfall", True, 330, 500, 3)


@pytest.mark.parametrize("index,patch,message", [
    (0, {"chart_layout": "half"}, "chart_layout"),
    (0, {"chart_layout": "full_width"}, "Remove commentary"),
    (1, {"chart_layout": "commentary"}, "one to three"),
    (0, {"commentary": [{"heading": "Only"}]}, "heading and body"),
    (0, {"commentary": [{"heading": "Test", "body": "too long " * 130}]}, "18 pt"),
    (2, {"axis_from": 10}, "original waterfall"),
    (4, {"table_columns": ["Rate"]}, "original chart_table"),
    (4, {"max_value": 9}, "clips"),
])
def test_reject_instead_of_dropping_content(tmp_path, index, patch, message):
    slide = dict(example()["slides"][index], **patch)
    with pytest.raises(ValueError, match="Slide 1: .*" + message):
        build(tmp_path, {"slides": [slide], "sticker": "Draft"})
    assert not build_deck._PAGE["furniture"]
    assert not build_deck._PAGE.get("deck")


def test_reveal_keeps_coordinates(tmp_path):
    spec = example("rollout")
    line = next(s for s in spec["slides"] if s["type"] == "line_chart")
    line["chart_layout"] = "full_width"
    live, *_ = storyboard.compile_pair(spec)
    a, b = min(evidence_checks.transitions(live))
    live["slides"][a-1]["title"] += "\nSecond headline line"
    live["slides"][b-1]["note"] += "\nSecond note line"
    prs = build(tmp_path, live)
    frames = [native(prs.slides[i-1]) for i in (a, b)]
    assert len({(f.left, f.top, f.width, f.height) for f in frames}) == 1
    live["slides"][b-1]["chart_layout"] = "commentary"
    assert (a, b) not in evidence_checks.transitions(live)


def test_legacy_path_is_still_default(tmp_path, monkeypatch):
    def unexpected(*args):
        pytest.fail("Legacy slide reached adaptive renderer")
    monkeypatch.setattr(chart_layout, "render", unexpected)
    s = example()["slides"][1]
    s.pop("chart_layout")
    s.pop("chart_subheading")
    assert native(build(tmp_path, {"slides": [s]}).slides[0]).has_chart


@pytest.mark.parametrize("cutoff", [{"forecast_from": 6}, {"first_forecast": 7}])
def test_projection_starts_in_august_in_both_formats(tmp_path, cutoff):
    slide = dict(example()["slides"][0], **cutoff)
    chart = native(build(tmp_path, {"slides": [slide]}).slides[0]).chart
    assert [c.label for c in chart.plots[0].categories][-2:] == ["Jul", "Aug (F)"]
    assert list(chart.series[1].values)[-2:] == [83, 93]
    assert 'val="dash"' not in chart._chartSpace.xml


def test_template_size_guard(tmp_path):
    path = tmp_path / "template.pptx"
    template = Presentation()
    template.save(path)
    spec = {"template": str(path), "slides": [example()["slides"][0]]}
    with pytest.raises(ValueError, match="widescreen"):
        build(tmp_path, spec)
    template.slide_width, template.slide_height = Pt(959.8), Pt(540)
    template.save(path)
    prs = build(tmp_path, spec)
    assert (prs.slide_width, prs.slide_height) == (Pt(960), Pt(540))
    assert prs._element.sldSz.get("type") == "screen16x9"
