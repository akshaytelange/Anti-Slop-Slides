"""Real-world test 1 gaps: page fill, line marks, waterfall highlight, decision facts, title numbers, claims in words."""
import json

import pytest
from pptx import Presentation
from pptx.util import Inches, Pt

import audit_deck
import build_deck
import claim_checks
import critic_storyline
import time_series


def build(tmp_path, *slides, **deck):
    src, out = tmp_path / "s.json", tmp_path / "s.pptx"
    src.write_text(json.dumps(dict({"title": "T", "default_source": "Source: synthetic", "slides": list(slides)}, **deck)), encoding="utf-8")
    build_deck.build_from_spec(src, out, None)
    return out, Presentation(out)


def tells(path, page=1):
    return [f["tell"] for f in audit_deck.audit_pptx(path, first_slide_is_cover=False)["slides"][page - 1]["findings"]]


def box(slide, start):
    return next(sh for sh in slide.shapes if sh.has_text_frame and sh.text_frame.text.startswith(start))


# --- moving content must not break drawn data -------------------------------------------------

def bridge(**kw):
    return dict({"type": "waterfall", "title": "One-off costs push the year to a $50k loss before savings recover it", "decimals": 0,
                 "steps": [{"label": "Start", "value": 100, "kind": "start"}, {"label": "Costs", "value": -150},
                           {"label": "Savings", "value": 80}, {"label": "End", "value": 30, "kind": "total"}]}, **kw)


@pytest.mark.parametrize("extra", [{}, {"lead": "The loss is temporary.", "footnote": "Unaudited."}])
def test_signed_waterfall_bars_reach_the_zero_line(tmp_path, extra):
    _, prs = build(tmp_path, bridge(**extra))
    shapes = [sh for sh in prs.slides[0].shapes if sh.shape_type == 1 and Inches(1.2) < sh.top < Inches(6.9)]
    zero = next(sh.top for sh in shapes if sh.height < Inches(0.03))
    start, costs, savings, end = [sh for sh in shapes if sh.height > Inches(0.2)]
    near = Pt(1)
    assert abs(start.top + start.height - zero) <= near and abs(end.top + end.height - zero) <= near
    assert abs(costs.top - start.top) <= near and abs(costs.top + costs.height - savings.top - savings.height) <= near
    assert abs(start.height / costs.height - 100 / 150) < 0.01


# --- waterfall highlight ----------------------------------------------------------------------

def test_highlight_accents_only_the_named_step(tmp_path):
    steps = [{"label": "Case", "value": 357, "kind": "start"}, {"label": "Volume", "value": -107}, {"label": "Pilot rate 52%", "value": -97},
             {"label": "Result", "value": 153, "kind": "total"}]
    theme = build_deck.load_theme("neutral_slate")
    _, prs = build(tmp_path, bridge(steps=steps, highlight="Pilot rate 52%"))
    drops = next(sh for sh in prs.slides[0].shapes if sh.has_chart).chart.series[3]
    assert drops.format.fill.fore_color.rgb == theme["muted"]  # every other step keeps the gray series fill
    assert drops.points[2].format.fill.fore_color.rgb == theme["accent"]
    with pytest.raises(ValueError, match="not a delta step"):
        build(tmp_path, bridge(steps=steps, highlight="Result"))


@pytest.mark.parametrize("extra", [{}, {"chart_layout": "full_width"}])
def test_highlight_on_a_signed_bridge(tmp_path, extra):
    theme = build_deck.load_theme("neutral_slate")
    _, prs = build(tmp_path, bridge(highlight="Savings", **extra))
    fills = [sh.fill.fore_color.rgb for sh in prs.slides[0].shapes
             if sh.shape_type == 1 and sh.height > Inches(0.2) and sh.width > Inches(0.8) and sh.fill.type == 1]
    assert fills.count(theme["accent"]) == 1


# --- decision facts ---------------------------------------------------------------------------

def decision(n, action="Name an owner for the vendor master"):
    return {"type": "decision_ask", "title": "Approve $250k for the bot", "ask": "Fund the bot at $250k.",
            "actions": [{"tag": "Next", "action": action, "owner": f"Owner {i}", "due": "7 January"} for i in range(n)],
            "facts": [{"value": "$250k", "label": "of $400k"}, {"value": "11 of 15", "label": "months"}]}


@pytest.mark.parametrize("n", [2, 4, 5])
def test_facts_are_always_drawn(tmp_path, n):
    out, prs = build(tmp_path, decision(n))
    assert box(prs.slides[0], "11 of 15") and box(prs.slides[0], "What the decision rests on")
    assert not [t for t in tells(out) if "Overlap" in t or "overlaps" in t or "overflow" in t]


def test_facts_that_cannot_fit_stop_the_build(tmp_path):
    with pytest.raises(ValueError, match="'facts' do not fit under 9 actions"):
        build(tmp_path, decision(9))


# --- page fill and the empty-area check -------------------------------------------------------

def table(n):
    return {"type": "comparison_table", "title": "Freight is the largest of the levers at $3.0M",
            "columns": [{"label": "Lever", "width": 2}, {"label": "Saving", "width": 1, "align": "right"}],
            "rows": [[f"Lever {i}", "$3.0M"] for i in range(n)]}


TIMELINE = {"type": "timeline", "title": "Change arrives in three waves over the next three years",
            "steps": [{"when": f"Year {i}", "headline": "Tools in use", "detail": "Drafts move first."} for i in (1, 2, 3)]}


def test_few_rows_fill_the_page_and_stay_aligned(tmp_path):
    out, prs = build(tmp_path, table(3))
    left, right = box(prs.slides[0], "Lever 2"), [sh for sh in prs.slides[0].shapes if sh.has_text_frame and sh.text_frame.text == "$3.0M"][2]
    assert left.top == right.top and left.top > Inches(4.6)
    assert "#29 Empty lower area" not in tells(out)


def test_action_keeps_its_owner_close(tmp_path):
    s = decision(2)
    del s["facts"]
    _, prs = build(tmp_path, s)
    owner, action = box(prs.slides[0], "Owner: Owner 0"), box(prs.slides[0], "Name an owner")
    assert owner.top - action.top < Inches(0.5)


def test_audit_flags_a_sparse_page_but_not_a_hero_number(tmp_path):
    hero = {"type": "hero_metric", "title": "$1.1M funds year one", "metric": "$1.1M", "metric_label": "Year-one cost",
            "blocks": [{"heading": "What it buys", "body": "A platform."}]}
    out, _ = build(tmp_path, TIMELINE, hero)
    assert "#29 Empty lower area" in tells(out, 1)
    assert "#29 Empty lower area" not in tells(out, 2)


# --- line marks -------------------------------------------------------------------------------

def line(**kw):
    return dict({"type": "line_chart", "title": "Cleanup pays above a 26% fix rate", "categories": ["0%", "20%", "40%"], "min_value": 0, "max_value": 300,
                 "series": [{"name": "With cleanup", "values": [117.8, 148.5, 179.2], "highlight": True}, {"name": "Bot alone", "values": [158, 158, 158]}],
                 "marks": [{"x": "26.2%", "label": "Break-even at 26%"}]}, **kw)


def test_mark_reads_its_value_off_the_line():
    s = line()
    values, _, _ = time_series.validate(s)
    (slot, value, _), = time_series.resolve_marks(s, values)
    assert slot == pytest.approx(1.31) and value == pytest.approx(158.0, abs=0.05)


@pytest.mark.parametrize("extra", [{}, {"end_labels": True}, {"chart_layout": "full_width"}])
def test_mark_lands_on_the_plotted_point(tmp_path, extra):
    from pptx.oxml.ns import qn
    out, prs = build(tmp_path, line(**extra))
    slide = prs.slides[0]
    frame = next(sh for sh in slide.shapes if sh.has_chart)
    manual = frame.chart._chartSpace.find(".//" + qn("c:plotArea")).find(qn("c:layout")).find(qn("c:manualLayout"))
    x, y, w, h = (float(manual.find(qn(f"c:{k}")).get("val")) for k in "xywh")
    dot = next(sh for sh in slide.shapes if sh.shape_type == 1 and sh.width == Pt(9))
    assert dot.left + dot.width / 2 == pytest.approx(frame.left + frame.width * (x + w * 1.81 / 3), abs=Pt(1))
    assert dot.top + dot.height / 2 == pytest.approx(frame.top + frame.height * (y + h * (300 - 158) / 300), abs=Pt(1))
    assert not [t for t in tells(out) if "verlap" in t]


@pytest.mark.parametrize("mark, message", [
    ({"x": "55%", "label": "Off"}, "outside the axis"), ({"x": "soon", "label": "Off"}, "not a category"),
    ({"x": "20%"}, "needs an x and a label"), ({"x": "20%", "label": "A", "series": "Nobody"}, "unknown series")])
def test_bad_marks_are_rejected(tmp_path, mark, message):
    with pytest.raises(ValueError, match=message):
        build(tmp_path, line(marks=[mark]))


# --- title numbers in chart categories --------------------------------------------------------

def test_title_number_found_in_a_chart_category(tmp_path):
    steps = [{"label": "Case", "value": 357, "kind": "start"}, {"label": "Pilot rate 52%", "value": -204}, {"label": "Result", "value": 153, "kind": "total"}]
    out, _ = build(tmp_path, bridge(steps=steps, title="A 52% pilot rate cuts the case to $153k"), TIMELINE)
    assert "#29 Verify title number" not in tells(out)
    out, _ = build(tmp_path, bridge(steps=steps, title="A 71% pilot rate cuts the case to $153k"), TIMELINE)
    assert "#29 Verify title number" in tells(out)


# --- claims made in words ---------------------------------------------------------------------

def options(cell="None", **kw):
    return dict({"type": "comparison_table", "title": "The bot costs $160k, the agent $220k", "columns": [{"label": "Question"}, {"label": "Bot"}],
                 "rows": [["Errors a year", cell]]}, **kw)


def test_unmeasured_none_is_listed_without_a_penalty(tmp_path):
    src = tmp_path / "s.json"
    scores = []
    for cell in ("None", "Not measured"):
        src.write_text(json.dumps({"slides": [options(cell)]}), encoding="utf-8")
        rep = critic_storyline.critique_storyline(src)
        scores.append(rep["partner_score"])
        assert [c["claim"] for c in rep["claims_to_trace"]] == (["None"] if cell == "None" else [])
    assert scores[0] == scores[1]


def test_claim_basis_closes_a_claim_and_turns_scoring_on():
    done = options(claim_basis=[{"claim": "None", "basis": "ap_pilot.csv, error column"}])
    assert claim_checks.review({"slides": [done]}) == ([], [])
    todo, issues = claim_checks.review({"slides": [done, options("High")]})
    assert [t["claim"] for t in todo] == ["High"] and [i["check"] for i in issues] == ["Claim without a basis"]


@pytest.mark.parametrize("basis, check", [
    ([{"claim": "Never", "basis": "x.csv"}], "Claim basis"), ([{"claim": "None"}], "Claim basis"),
    ([{"claim": "None", "basis": "Team judgement"}], "Unlabelled judgement"), ("x.csv", "Claim basis")])
def test_weak_bases_are_reported(basis, check):
    _, issues = claim_checks.review({"slides": [options(claim_basis=basis)]})
    assert check in [i["check"] for i in issues]


def test_numbers_and_plain_text_are_not_claims():
    s = {"type": "chart_table", "title": "The bot pays back fastest, in 1.3 years", "note": "Most invoices are posted by the ERP.",
         "bars": [{"label": "None of the above", "value": 3}]}
    assert claim_checks.claims_on(s) == []
