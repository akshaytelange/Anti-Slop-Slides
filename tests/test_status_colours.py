"""States follow the theme colour, a marked row says why, and an unknown count is not a zero (made-up content)."""
import pytest
import copy
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "layouts"))

import build_layouts as bl  # noqa: E402
import draft_checks  # noqa: E402
import kit  # noqa: E402
from library import REGISTRY  # noqa: E402

A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"


def sample(lid):
    return dict(copy.deepcopy(REGISTRY[lid]["example"]), layout=lid)


def build(tmp_path, slide):
    out = tmp_path / "d.pptx"
    bl.build({"layout_sample": True, "slides": [slide]}, out, strict=False)
    from pptx import Presentation
    return Presentation(str(out)).slides[0]


def fills(slide):
    """(theme colour, darker or lighter) of every filled shape that is linked to the theme."""
    out = []
    for sh in slide.shapes:
        for c in sh._element.iter(f"{A}solidFill"):
            for sc in c.iter(f"{A}schemeClr"):
                kinds = {ch.tag.split("}")[1] for ch in sc}
                out.append((sc.get("val"), "dark" if kinds == {"lumMod"} else ("light" if "lumOff" in kinds else "full")))
    return out


GANTT = {"layout": "gantt", "title": "Booking rules are late; go-live in June still holds", "unit_labels": ["Jan", "Feb", "Mar", "Apr", "May", "Jun"],
         "rows": [{"name": "Choose the supplier", "start": 1, "end": 2, "state": "done"},
                  {"name": "Set up booking rules", "start": 2, "end": 4, "state": "late"},
                  {"name": "Move patient records", "start": 3, "end": 6, "state": "in_progress", "done_until": 4},
                  {"name": "Write to patients", "start": 5, "end": 6, "state": "planned"}], "today": 4}


def test_states_are_shades_of_the_theme_colour_with_done_the_darkest(tmp_path):
    assert kit.STATE_STYLE["done"]["fill"] == ("accent", -0.25) and kit.STATE_STYLE["in_progress"]["fill"][1] > 0
    got = fills(build(tmp_path, GANTT))
    assert ("accent1", "dark") in got and ("accent1", "light") in got      # both follow a change of palette in PowerPoint
    assert ("accent1", "full") not in got                                    # the full accent is not spent on a state


def test_a_gantt_by_state_draws_a_key_and_the_finished_part_of_a_bar(tmp_path):
    slide = build(tmp_path, GANTT)
    words = [sh.text_frame.text for sh in slide.shapes if sh.has_text_frame]
    for word in ("Done", "In progress", "Planned", "Late"):
        assert word in words
    assert not bl.validate(copy.deepcopy(GANTT), 1, "read")


def test_a_gantt_by_state_needs_every_row_and_a_known_state():
    bad = copy.deepcopy(GANTT)
    bad["rows"][0]["state"] = "finished-ish"
    del bad["rows"][3]["state"]
    bad["rows"][2]["done_until"] = 9
    said = " ".join(bl.validate(bad, 1, "read"))
    assert "is not a state" in said and "Give every row its state" in said and "done_until" in said


def test_everyday_words_for_a_state_are_understood():
    assert kit.state_of("Completed") == "done" and kit.state_of("in progress") == "in_progress" and kit.state_of("Delayed") == "late"
    assert kit.state_of("green") is None


def test_a_count_nobody_reported_is_not_drawn_as_zero(tmp_path):
    sl = sample("progress_to_total")
    sl["items"][1].update(done=None, figure="Count not reported")
    sl["items"][2].update(done=0, figure="0 of 110 staff trained")
    assert not [p for p in bl.validate(copy.deepcopy(sl), 1, "read") if "items[" in p]
    words = [sh.text_frame.text for sh in build(tmp_path, sl).shapes if sh.has_text_frame]
    assert "Not reported" in words and "0%" in words
    assert words.count("0%") == 1                     # the unknown one shows no percentage at all


def test_whole_and_part_states_run_from_light_to_dark_in_the_order_of_the_work():
    first, _ = kit.ramp(0, 3, light=0.8, dark=0.25)
    last, ink = kit.ramp(2, 3, light=0.8, dark=0.25)
    assert first[1] > last[1] and first[0] == last[0] == "accent"
    assert kit.ramp(2, 3)[1] == "FFFFFF"              # white text on the darkest step
    parts = sample("whole_and_part")["parts"]
    assert parts[-1]["label"] == "Live"               # the sample itself ends on the finished state


def test_a_marked_row_must_say_why(tmp_path):
    sl = sample("compare_rows")
    assert not draft_checks.mark_notes(sl, 1)
    reason = sl.pop("highlight_reason")
    assert "does not say why" in draft_checks.mark_notes(sl, 1)[0]
    del sl["highlight"]
    assert not draft_checks.mark_notes(sl, 1)
    sl.update(highlight=4, highlight_reason=reason)
    words = [sh.text_frame.text for sh in build(tmp_path, sl).shapes if sh.has_text_frame]
    assert reason in words
    assert any(w.startswith("Circles show the stage reached: 1 ") for w in words)   # what the circles stand for


def test_a_plain_note_under_a_dashboard_figure_takes_no_dot(tmp_path):
    def small(slide):
        return len([sh for sh in slide.shapes if sh.width == sh.height and sh.width < 120000])
    plain, marked = sample("kpi_dashboard"), sample("kpi_dashboard")
    for a, b in zip(plain["tiles"], marked["tiles"]):
        a.pop("good", None)
        b["good"] = True
    (tmp_path / "a").mkdir()
    (tmp_path / "b").mkdir()
    assert small(build(tmp_path / "b", marked)) - small(build(tmp_path / "a", plain)) == len(plain["tiles"])


def test_arial_titles_are_measured_with_arial_widths():
    title = "Two of five depots already sort by machine, and ours has finished its pilot"
    assert kit.bold_lines(title, kit.BODY_W, 24, "Arial") == 1
    assert kit.bold_width(title, 24, "Arial") > kit.bold_width(title, 24) * 1.1


# ---- sections, agenda order and the thank-you slide ------------------------------------------
import checks  # noqa: E402

AGENDA = {"type": "agenda", "title": "Three parts lead from the plan to the ask",
          "items": [{"heading": "The plan"}, {"heading": "The people"}, {"heading": "The ask"}]}


def long_deck(marks=(2, 3)):
    body = [sample("gantt"), sample("progress_to_total"), sample("whole_and_part"), sample("coverage_marks"),
            sample("compare_rows"), sample("roles_along_flow"), sample("rising_bars_ask"), sample("funnel"), sample("next_steps")]
    slides = [sample("cover_hero"), copy.deepcopy(AGENDA)] + body[:3]
    for k in (2, 3):
        if k in marks:
            slides.append(dict(copy.deepcopy(AGENDA), current=k))
        slides += body[3:6] if k == 2 else body[6:]
    return {"layout_sample": True, "slides": slides}


def test_a_long_deck_with_an_agenda_marks_where_each_part_begins():
    assert not checks.section_notes(long_deck())
    said = checks.section_notes(long_deck(marks=(2,)))
    assert len(said) == 1 and "part 3 (\"The ask\")" in said[0] and "\"current\"" in said[0]
    waived = dict(long_deck(marks=()), no_section_slides="Read as one run in ten minutes")
    assert not checks.section_notes(waived)
    short = long_deck(marks=())
    short["slides"] = short["slides"][:8]
    assert not checks.section_notes(short)            # a short deck needs none


def test_section_slides_and_lists_of_parts_follow_the_agenda_order():
    deck = long_deck()
    a, b = [i for i, c in enumerate(deck["slides"]) if c.get("current")]
    deck["slides"][a]["current"], deck["slides"][b]["current"] = 3, 2
    assert any("order [3, 2]" in p for p in checks.section_notes(deck))
    deck = long_deck()
    deck["slides"].insert(2, {"layout": "scr_summary", "title": "The ask is a second crew from April",
                              "columns": [{"heading": "The ask"}, {"heading": "The plan"}, {"heading": "The people"}]})
    assert any("another order" in p for p in checks.section_notes(deck))


def test_a_thank_you_slide_does_not_take_the_place_of_the_closing_slide(tmp_path):
    sys.path.insert(0, str(ROOT / "scripts"))
    import critic_storyline
    deck = long_deck()
    plain = tmp_path / "plain.json"
    plain.write_text(__import__("json").dumps(deck))
    deck["slides"].append(sample("thank_you"))
    thanks = tmp_path / "thanks.json"
    thanks.write_text(__import__("json").dumps(deck))
    issues = lambda p: sorted((i.get("slide"), i.get("rule") or i.get("check") or i.get("title")) for i in critic_storyline.critique_storyline(p)["issues"])   # noqa: E731
    assert issues(plain) == issues(thanks)
    assert "thank_you" in bl.QUIET and "thank_you" in checks.NOT_CONTENT


def test_stages_written_finished_first_are_sent_back():
    sl = sample("compare_rows")
    assert not draft_checks.stage_order_notes(sl, 1)
    sl["stages"] = list(reversed(sl["stages"]))
    assert "order of the work" in draft_checks.stage_order_notes(sl, 1)[0]
    wp = sample("whole_and_part")
    wp["parts"] = list(reversed(wp["parts"]))
    assert draft_checks.stage_order_notes(wp, 1)
    wp["furthest"] = "first"
    assert not draft_checks.stage_order_notes(wp, 1)


def test_table_rows_must_follow_the_agenda_order_too():
    deck = long_deck()
    deck["slides"].insert(2, {"type": "rag_matrix", "title": "The plan is on track and the people part is late",
                              "columns": ["Status"], "rows": [["The ask", "green"], ["The people", "red"], ["The plan", "green"]]})
    assert any("another order" in p for p in checks.section_notes(deck))


def test_in_a_red_brand_the_state_scale_leaves_red_to_late_alone():
    assert kit.red_like("C8102E") and not kit.red_like("0F4C81") and not kit.red_like("F2B705")

    class Fake(kit.Deck):
        def __init__(self, accent):
            self.t = {"accent": accent}
    assert Fake("C8102E").state_style("done")["fill"] == "ink" and Fake("C8102E").state_style("late")["fill"] == "alert"
    assert Fake("0F4C81").state_style("done")["fill"] == ("accent", -0.25)


def test_text_on_a_pale_brand_colour_is_dark():
    assert kit.contrast_ratio("F2B705", "FFFFFF") < 3 < kit.contrast_ratio("0F4C81", "FFFFFF")
    assert kit.ramp(2, 3, light=0.8, dark=-0.2, accent="F2B705")[1] == "ink"
    assert kit.ramp(2, 3, light=0.8, dark=-0.2, accent="0F4C81")[1] == "FFFFFF"


def test_the_audit_takes_agenda_and_thank_you_slides_as_signposts(tmp_path):
    sys.path.insert(0, str(ROOT / "scripts"))
    import audit_deck
    from pptx import Presentation
    out = tmp_path / "d.pptx"
    bl.build({"layout_sample": True, "slides": [sample("section_divider"), sample("thank_you")]}, out, strict=False)
    assert all(audit_deck.is_signpost(s) for s in Presentation(str(out)).slides)


def test_a_chart_slide_text_that_would_wrap_on_screen_keeps_its_reading_size(tmp_path):
    from pptx import Presentation
    from pptx.oxml.ns import qn
    from pptx.util import Inches, Pt
    prs = Presentation()
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    texts = {"short": ("Fits", 12.5), "long": ("This sentence fills its box at reading size.", 12.5), "head": ("Heading", 15)}
    for i, (txt, size) in enumerate(texts.values()):
        tb = slide.shapes.add_textbox(Inches(1), Inches(2 + i * 0.32), Inches(3.2), Inches(0.3))    # one right under the other
        tb.text_frame.word_wrap = True
        run = tb.text_frame.paragraphs[0].add_run()
        run.text, run.font.size = txt, Pt(size)
    assert bl._grow_chart_text(slide, qn) == 1
    sizes = [sh.text_frame.paragraphs[0].runs[0].font.size.pt for sh in slide.shapes]
    assert sizes[0] == sizes[1] == 12.5          # one kind of text keeps one size
    assert sizes[2] > 15                         # the heading still grows
    roomy = prs.slides.add_slide(prs.slide_layouts[6])
    tb = roomy.shapes.add_textbox(Inches(1), Inches(2), Inches(3.2), Inches(1.0))     # a cell in a tall row
    tb.text_frame.word_wrap = True
    run = tb.text_frame.paragraphs[0].add_run()
    run.text, run.font.size = "This sentence fills its box at reading size.", Pt(12.5)
    assert bl._grow_chart_text(roomy, qn) == 0 and run.font.size.pt > 12.5           # it wraps inside its own box: it grows
    free = prs.slides.add_slide(prs.slide_layouts[6])
    tb = free.shapes.add_textbox(Inches(1), Inches(2), Inches(3.2), Inches(0.3))      # a low box with nothing under it
    tb.text_frame.word_wrap = True
    run = tb.text_frame.paragraphs[0].add_run()
    run.text, run.font.size = "This sentence fills its box at reading size.", Pt(12.5)
    assert bl._grow_chart_text(free, qn) == 0 and run.font.size.pt > 12.5             # it leaves its box into empty space: it grows
    narrow = prs.slides.add_slide(prs.slide_layouts[6])
    tb = narrow.shapes.add_textbox(Inches(1), Inches(2), Inches(0.9), Inches(1.0))    # an axis label in a narrow box
    tb.text_frame.word_wrap = True
    run = tb.text_frame.paragraphs[0].add_run()
    run.text, run.font.size = "Judgement required", Pt(12.5)
    assert bl._grow_chart_text(narrow, qn) == 1 and run.font.size.pt == 12.5          # a word would be cut in two: it stays


def test_a_highlight_is_understood_in_every_form():
    rows = sample("compare_rows")
    rows.pop("highlight")
    rows["rows"][3]["highlight"] = True                      # the row flag, where the layout reads a number
    assert not [p for p in bl.validate(rows, 1) if "highlight" in p.split(":")[0]]
    assert rows["highlight"] == 4 and "highlight" not in rows["rows"][3]
    by_name = sample("compare_rows")
    by_name["highlight"] = "west"
    bl.validate(by_name, 1)
    assert by_name["highlight"] == 4
    plan = sample("progress_to_total")
    for it in plan["items"]:
        it.pop("highlight", None)
    plan["highlight"] = 2                                    # a number, where the layout reads a row flag
    bl.validate(plan, 1)
    assert plan["items"][1]["highlight"] is True and "highlight" not in plan
    bars = sample("range_bars")
    bars["highlight"] = 2                                    # a number, where the layout reads a name
    bl.validate(bars, 1)
    assert bars["highlight"] == bl._item_name(bars["rows"][1])


def test_a_highlight_that_points_at_nothing_is_reported():
    sl = sample("compare_rows")
    sl["highlight"] = 9
    assert any("points at no item" in p for p in bl.validate(sl, 1))
    sl["highlight"] = "Atlantis"
    assert any("name of no item" in p for p in bl.validate(sl, 1))
    sl["highlight"] = True
    assert any("not which one" in p for p in bl.validate(sl, 1))


def test_wrong_data_is_reported_and_not_drawn_in_silence():
    f = sample("funnel")
    f["stages"][2]["value"] = f["stages"][1]["value"] + 10
    assert any("only narrows" in p for p in bl.validate(f, 1))
    f = sample("funnel")
    f["stages"][2]["value"] = None
    assert any("drawn as a blank" in p for p in bl.validate(f, 1))
    s = sample("share_bars")
    s["rows"][0]["shares"][0] += 20
    assert any("not 100" in p for p in bl.validate(s, 1))
    r = sample("range_bars")
    r["rows"][0]["low"], r["rows"][0]["high"] = r["rows"][0]["high"], r["rows"][0]["low"]
    assert any("above high" in p for p in bl.validate(r, 1))
    for lid in ("funnel", "share_bars", "range_bars", "marimekko", "whole_and_part", "progress_to_total"):
        assert not bl.validate(sample(lid), 1), lid


def test_limits_answers_for_chart_and_table_layouts():
    said = bl.chart_limits("chart_table")
    assert '"type": "chart_table"' in said and "holds:" in said


def test_suggest_reads_plain_questions():
    first = lambda q: bl.suggest(q)[0][1]["id"]
    assert first("how have van loans grown") == "line_chart"
    assert first("what are the next steps and who owns them") == "next_steps"
    assert first("what is the plan for the next six months") == "gantt"
    assert first("what could go wrong") == "risk_pairs"
    for q in ("how do we split the budget", "how have van loans grown", "what is the plan for the next six months"):
        assert not {e["id"] for _, e in bl.suggest(q)} & bl.FURNITURE, q
    assert bl.suggest("which cover for the opening slide")[0][1]["id"] in bl.FURNITURE


def test_a_title_word_meets_a_label_by_the_word_not_by_four_letters():
    from library import points_to
    assert points_to("Grading takes nine days", "Grade")
    assert points_to("Suppliers wait longest", "Supplier checks")
    assert not points_to("Two million parcels a year", "Mill Lane")


def test_gantt_milestone_on_the_last_day_stands_at_the_end_and_has_a_key(tmp_path):
    from pptx import Presentation
    c = sample("gantt")
    c.pop("milestone_label")
    c["rows"][5].update(start=18, end=20, milestone=20)
    c["unit_name"] = "Week"
    out = tmp_path / "g.pptx"
    bl.build({"title": "t", "layout_sample": True, "slides": [c]}, out)
    slide = Presentation(str(out)).slides[0]
    texts = [sh.text_frame.text for sh in slide.shapes if sh.has_text_frame]
    assert "Milestone" in texts and "Week" in texts
    diamond = next(sh for sh in slide.shapes if sh.shape_type == 1 and "Diamond" in sh.name)
    bars = [sh for sh in slide.shapes if sh.shape_type == 1 and abs(sh.height / 9525 - 24) < 1 and sh.width > sh.height]
    centre = (diamond.left + diamond.width / 2) / 9525
    assert any(abs((b.left + b.width) / 9525 - centre) < 1 for b in bars)
    c["rows"][5]["milestone_at"] = "soon"
    assert any("milestone_at" in p for p in bl.validate(c, 1))


def test_leftover_highlights_and_empty_figures_are_reported():
    assert any("name of no item" in p for p in bl.validate(dict(sample("share_bars"), highlight="Zed"), 1))
    assert any("points at no item" in p for p in bl.validate(dict(sample("share_bars"), highlight=7), 1))
    assert any("not a whole number" in p for p in bl.validate(dict(sample("chart_callout"), highlight=2.5), 1))
    assert any("no source or destination" in p for p in bl.validate(dict(sample("flow_bands"), highlight="Zed"), 1))
    c = sample("chart_callout")
    c["values"][1] = None
    assert any("drawn as a blank" in p for p in bl.validate(c, 1))


def test_a_table_row_written_as_a_list_is_read_and_a_short_one_is_named():
    c = sample("plain_table")
    c["rows"][1] = list(c["rows"][1]["cells"])
    assert not bl.validate(c, 1)
    c = sample("plain_table")
    c["rows"][1] = list(c["rows"][1]["cells"])[:-1]
    said = bl.validate(c, 1)
    assert any("cells for" in p for p in said)


def test_two_options_keeps_both_values_and_is_offered_for_a_choice_of_two():
    c = sample("two_options")
    assert not bl.validate(c, 1) and not bl.validate(c, 1, "present")
    c["measures"][0]["values"] = ["410,000"]
    assert any("two values" in p for p in bl.validate(c, 1))
    c = sample("two_options")
    c["recommended"] = 3
    assert any("recommended" in p for p in bl.validate(c, 1))
    assert bl.suggest("should we lease or buy the vans")[0][1]["id"] == "two_options"
    assert bl.suggest("how do the two plans differ")[0][1]["id"] == "two_options"
    assert "two_options" not in [e["id"] for _, e in bl.suggest("which of the five suppliers should we choose")][:1]
    assert bl.suggest("who does what in the project")[0][1]["id"] == "raci"


def test_two_options_never_loses_a_value_on_screen_and_the_band_follows_the_title():
    import modes
    c = sample("two_options")
    c["measures"][0]["values"] = ["410,000", "470,000 with two drivers hired again"]
    screen = modes.present_content(c) if hasattr(modes, "present_content") else None
    said = bl.validate(dict(c), 1, "present")
    assert any("values" in p and "characters" in p for p in said), said
    assert not any("two values" in p for p in said)
    c = sample("two_options")
    c["measures"][0]["values"] = ["4", None]
    assert any("two values" in p for p in bl.validate(c, 1))
    c = sample("two_options")
    c["title"] = "We recommend buying the vans"
    assert any("the band is on" in p for p in bl.validate(c, 1))
    assert not bl.validate(sample("two_options"), 1)


def test_a_slide_whose_words_cannot_fit_is_refused_with_what_to_change(tmp_path):
    long = "Confirm each delivery before noon and report delays to the desk"
    c = sample("chevron_flow")
    c["steps"] = [{"name": f"Step {i}", "number": "12", "number_label": "days", "details": [long[:60]] * 3} for i in range(1, 7)]
    c["branch"] = c.get("branch") or {"label": "If a check fails", "steps": ["Ask once", "Pause", "Escalate"]}
    with pytest.raises(Exception, match="does not fit"):
        bl.build({"title": "t", "layout_sample": True, "slides": [c]}, tmp_path / "a.pptx")
    w = sample("who_serves_whom")
    for o in w["options"]:
        o["pros"], o["cons"] = [long[:44]] * 3, [long[:44]] * 2
    assert any("holds about 6" in p for p in bl.validate(w, 1)) or len(w["options"]) < 3
    f = sample("funnel_and_forecast")
    f["steps"][0]["sub"] = long[:44]
    with pytest.raises(Exception, match="does not fit"):
        bl.build({"title": "t", "layout_sample": True, "slides": [f]}, tmp_path / "b.pptx")
    for lid in ("chevron_flow", "who_serves_whom", "funnel_and_forecast", "roles_along_flow"):
        bl.build({"title": "t", "layout_sample": True, "slides": [sample(lid)]}, tmp_path / f"{lid}.pptx")


def test_the_review_counts_a_highlighted_series_as_one_place_on_a_chart_slide(tmp_path):
    from pptx import Presentation
    spec = {"title": "t", "layout_sample": True, "slides": [
        {"type": "waterfall", "title": "Four sites bring late orders down from 2,530 to 1,670",
         "chart_heading": "Late orders, Q2 actual to all sites at target",
         "steps": [{"label": "Q2 late orders", "value": 2530, "type": "total"}, {"label": "North", "value": -360, "highlight": True},
                   {"label": "South", "value": -260}, {"label": "Central", "value": -160}, {"label": "East", "value": -80},
                   {"label": "At target", "value": 1670, "type": "total"}],
         "source": "Order log (made-up data)"}]}
    out = tmp_path / "d.pptx"
    bl._build_mixed(spec, out, None, tmp_path, False)
    slide = Presentation(str(out)).slides[0]
    assert slide.name == "chart:waterfall"
    assert "waterfall" in sys.modules["build_deck"].DATA_DRAWN and "comparison_table" not in sys.modules["build_deck"].DATA_DRAWN


def _bar_slide(move=None, all_accent=False, name="chart:chart_table"):
    """A drawn bar chart of five bars from one baseline, 24 px thick and 40 px apart; bar 2 carries the accent."""
    from PIL import Image
    from pptx import Presentation
    from pptx.dml.color import RGBColor
    from pptx.util import Emu
    sys.path.insert(0, str(ROOT / "scripts"))
    import design_review
    prs = Presentation()
    prs.slide_width, prs.slide_height = Emu(1280 * 9525), Emu(720 * 9525)
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    slide.name = name
    for i, w in enumerate((500, 410, 333, 251, 187)):
        x, y = 300, 200 + i * 40
        if move and i == 2:
            x, y = x + move[0], y + move[1]
        bar = slide.shapes.add_shape(1, Emu(x * 9525), Emu(y * 9525), Emu(w * 9525), Emu(24 * 9525))
        bar.fill.solid()
        bar.fill.fore_color.rgb = RGBColor.from_string("0F5A5E" if all_accent or i == 1 else "A9B2B2")
        bar.line.fill.background()
    return design_review.review_slide(slide, Image.new("RGB", (1280, 720), "white"), "0F5A5E")["rules"]


def test_review_leaves_only_bar_length_and_step_to_the_data():
    # Bars end where their value puts them and stand 16 px apart: neither is a fault on a chart slide.
    assert not [r for r in _bar_slide() if r.startswith(("chart", "grid", "alignment", "accent"))]


@pytest.mark.parametrize("move", [(3, 0), (9, 0), (0, 3), (0, 9)])
def test_review_reports_a_bar_moved_off_its_baseline_or_step(move):
    rules = _bar_slide(move=move)
    assert any(r.startswith("chart:") for r in rules), rules


def test_review_reports_a_chart_where_every_bar_is_highlighted():
    assert any(r.startswith("accent:") for r in _bar_slide(all_accent=True))


def test_review_holds_diagram_slides_to_the_grid():
    # Only true charts are named for the review; boxes placed by a layout (swimlane, driver tree) are not.
    sys.path.insert(0, str(ROOT / "scripts"))
    import build_deck
    assert not {"swimlane", "driver_tree", "timeline", "matrix_2x2"} & build_deck.DATA_DRAWN


def test_gaps_between_stacked_boxes_return_to_the_grid_after_a_squeeze():
    from pptx import Presentation
    from pptx.util import Emu
    sys.path.insert(0, str(ROOT / "scripts"))
    import build_deck
    prs = Presentation()
    prs.slide_width, prs.slide_height = Emu(1280 * 9525), Emu(720 * 9525)
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    for i in range(4):                                       # 80 px boxes 18 px apart, as a squeeze leaves them
        slide.shapes.add_shape(1, Emu(300 * 9525), Emu((200 + i * 98) * 9525), Emu(200 * 9525), Emu(80 * 9525))
    build_deck._snap_gaps(slide)
    boxes = sorted(slide.shapes, key=lambda s: s.top)
    gaps = {round((b.top - a.top - a.height) / 9525) for a, b in zip(boxes, boxes[1:])}
    assert gaps == {16}
    assert len({b.height for b in boxes}) == 1               # the last box changes with the rest


def test_compare_rows_refuses_a_name_and_note_the_row_cannot_hold():
    c = copy.deepcopy(REGISTRY["compare_rows"]["example"])
    c["rows"] = [dict(copy.deepcopy(c["rows"][0]), name="A name that takes two lines", sub="And a note that takes two lines as well") for _ in range(5)]
    d = kit.Deck("white_teal")
    with pytest.raises(ValueError, match="compare_rows: the name and note of row 1"):
        REGISTRY["compare_rows"]["fn"](d, d.slide(), c)


def test_option_cards_summary_of_four_lines_clears_the_rule_under_it():
    c = copy.deepcopy(REGISTRY["option_cards"]["example"])
    c["options"] = [dict(o, summary="Delays to the planning desk while managers review stock levels across northern stores with suppliers") for o in c["options"]]
    while len(c["options"]) < 4:
        c["options"].append(dict(copy.deepcopy(c["options"][0]), chosen=False))
    d = kit.Deck("white_teal")
    s = d.slide()
    REGISTRY["option_cards"]["fn"](d, s, c)
    box = next(sh for sh in s.shapes if sh.has_text_frame and sh.text_frame.text.startswith("Delays to the planning"))
    lines = kit.est_lines(box.text_frame.text, box.width / 9525, 12.5)
    assert lines >= 4 and box.height / 9525 >= lines * 12.5 * 1.6


def test_composed_refuses_bars_and_row_steps_whose_text_cannot_fit():
    base = copy.deepcopy(REGISTRY["composed"]["example"])
    d = kit.Deck("white_teal")
    REGISTRY["composed"]["fn"](d, d.slide(), copy.deepcopy(base))                  # the sample fits
    import components
    long = {"bars": [{"label": "Stock counts move to the night", "sub": "Counts move to the night team so", "value": v} for v in (5, 4, 3, 2, 1)]}
    with pytest.raises(ValueError, match="composed: the names and notes under the 5 bars"):
        components.bars(d, d.slide(), long, 800, 120, 300, 380)                       # five bars in the narrow side place
    components.bars(d, d.slide(), long, 64, 120, 1150, 380)                           # the same bars fit across the slide
    row = {"heading": "Where the work stands", "steps": [{"label": "Move to the night team so that", "figure": "12", "sub": "a note", "value": 1} for _ in range(6)]}
    with pytest.raises(ValueError, match="composed: the label of step 1 in the row"):
        components.pipeline_row(d, d.slide(), row, 64, 500, 1150, 136)


_DIV = {"type": "diverging_bar", "chart_heading": "Share who would consider each sector (%)",
        "pos_labels": ["Definitely", "Probably", "Might"], "neg_labels": ["Probably not", "Definitely not"]}
_DIV_ROWS = [{"label": n, "pos": p, "neg": q} for n, p, q in (
    ("North", [16, 19, 31], [21, 13]), ("South", [13, 22, 31], [21, 13]), ("East", [5, 14, 31], [32, 18]), ("West", [5, 9, 20], [29, 37]),
    ("Coast", [4, 7, 19], [28, 42]), ("Hills", [16, 19, 31], [21, 13]), ("Lake", [13, 22, 31], [21, 13]), ("Port", [5, 14, 31], [32, 18]))]
GOOD_CHARTS = {
    "a zero value": {"type": "grouped_column", "chart_heading": "Hours per week by task", "before_label": "Before", "after_label": "After",
                     "categories": [{"label": "North", "before": 9, "after": 4}, {"label": "South", "before": 7, "after": 5},
                                    {"label": "East", "before": 0, "after": 7}, {"label": "West", "before": 5, "after": 0}]},
    "several misses, one marked": {"type": "bullet", "chart_heading": "Performance against target", "unit": "%", "max_value": 100, "ranges": [60, 80, 100],
                                   "rows": [{"label": "North", "actual": 40, "target": 80, "highlight": True}, {"label": "South", "actual": 95, "target": 90},
                                            {"label": "East", "actual": 62, "target": 70}, {"label": "West", "actual": 5, "target": 60},
                                            {"label": "Coast", "actual": 88, "target": 85}]},
    "two rows": dict(_DIV, rows=_DIV_ROWS[:2]),
    "eight rows": dict(_DIV, rows=[dict(r, highlight=True) if r["label"] == "Coast" else r for r in _DIV_ROWS]),
}


@pytest.mark.parametrize("shape", list(GOOD_CHARTS))
def test_a_good_chart_of_any_data_shape_passes_the_review(shape, tmp_path):
    """Charts the author cannot correct further must not break a measured rule: the checking run found four that did."""
    from PIL import Image
    from pptx import Presentation
    sys.path.insert(0, str(ROOT / "scripts"))
    import design_review
    slide_spec = dict(GOOD_CHARTS[shape], title="Late orders fall in every region but one", source="Order log (made-up data)")
    out = tmp_path / "d.pptx"
    bl._build_mixed({"title": "t", "layout_sample": True, "slides": [slide_spec]}, out, None, tmp_path, False)
    prs = Presentation(str(out))
    slide = prs.slides[0]
    rules = design_review.review_slide(slide, Image.new("RGB", (1280, 720), "white"), design_review.accent_hex(prs))["rules"]
    assert not [r for r in rules if r.startswith(("chart", "grid", "alignment", "accent"))], rules
    bars = [sh for _, g in design_review.chart_marks(list(slide.shapes)) for sh in g]
    assert bars                                                    # the review found the bars it is checking
    build_deck = sys.modules["build_deck"]
    tops = [sh.top for sh in slide.shapes if sh.top is not None and build_deck.TITLE_RULE_Y + 36576 <= sh.top < build_deck.CONTENT_BOTTOM]
    assert min(tops) == build_deck.BODY_TOP - (76200 if slide_spec["type"] in build_deck.LIFT_MORE else 0)   # inside the 72 px limit


def test_a_word_unit_stands_apart_from_its_figure_and_thousands_are_separated():
    import library_extra
    import library_more
    assert library_more._fmt(9, "Nurses") == "9 Nurses" and library_more._fmt(7.5, "Minutes") == "7.5 Minutes"
    assert library_more._fmt(9, "%") == "9%" and library_more._fmt(9, "k") == "9k" and library_more._fmt(12450000) == "12,450,000"
    assert library_extra._number_format([1200, 3400], "calls") == '#,##0" calls"'


def test_every_refused_slide_is_named_in_one_run_and_in_its_version(tmp_path):
    ok = {"layout": "composed", **copy.deepcopy(REGISTRY["composed"]["example"])}
    bad = copy.deepcopy(ok)
    bad["arrangement"] = "side"
    bad["components"] = [bad["components"][1], {"component": "bars", "proves": bad["components"][0]["proves"], "bars": [
        {"label": "Stock counts move to the night", "sub": "Counts move to the night team so", "value": v} for v in (5, 4, 3, 2, 1)]}]
    spec = {"title": "t", "layout_sample": True, "slides": [bad, ok, copy.deepcopy(bad)]}
    with pytest.raises(bl.SpecError) as e:
        bl.build_both(spec, tmp_path / "d.pptx", strict=False, spec_dir=tmp_path)
    said = str(e.value)
    assert "In the pre-read:" in said and "slide 1 (composed) does not fit" in said and "slide 3 (composed) does not fit" in said
    assert "slide 2" not in said.split("In the presentation version")[0].split("On the slides")[0]


def test_composed_parts_refuse_text_that_leaves_its_arrow_band_or_panel():
    import components
    d = kit.Deck("white_teal")
    steps = {"steps": [{"label": "Stock counts move to", "text": "a note"} for _ in range(5)]}
    with pytest.raises(ValueError, match="composed: the name of step 1"):
        components.process_arrows(d, d.slide(), steps, 64, 120, 420, 300)
    components.process_arrows(d, d.slide(), steps, 64, 120, 1150, 300)
    band = {"name": "Weekly review", "agenda": [{"head": "Late orders by site", "text": "Each site lead brings the three oldest late orders and what holds them up this week"} for _ in range(5)]}
    with pytest.raises(ValueError, match="composed: point 1 of the meeting band"):
        components.meeting_band(d, d.slide(), band, 64, 500, 1150, 112)
    call = {"heading": "What it means", "lead": "Stock counts move to the night team so that shops open with full shelves and fewer calls reach the help desk every week",
            "figure": "1,200 calls", "working": "w"}
    with pytest.raises(ValueError, match="composed: the lead of the callout"):
        components.callout(d, d.slide(), call, 800, 120, 300, 300)


def test_texts_of_one_kind_take_one_size():
    d = kit.Deck("white_teal")
    s = d.slide()
    names = ["Short", "A much longer row name that has to shrink to stay inside its own small box here", "Other"]
    boxes = [d.text(s, 64, 200 + i * 40, 160, 32, n, size=15, bold=True) for i, n in enumerate(names)]
    other = d.text(s, 400, 200, 300, 32, "A different kind of text", size=15)
    sizes = [b.text_frame.paragraphs[0].runs[0].font.size.pt for b in boxes]
    assert len(set(sizes)) > 1                                 # each shrank alone
    assert d.level_text() == 2
    sizes = [b.text_frame.paragraphs[0].runs[0].font.size.pt for b in boxes]
    assert len(set(sizes)) == 1 and sizes[0] == min(sizes)
    assert other.text_frame.paragraphs[0].runs[0].font.size.pt == 15


def _accents(path):
    from pptx import Presentation
    return [[(x.left, x.top, x.text_frame.text if x.has_text_frame else "", x._element.xml.count("accent1")) for x in s.shapes]
            for s in Presentation(str(path)).slides]


@pytest.mark.parametrize("lid", ["compare_rows", "plain_table", "funnel", "chevron_flow", "roadmap", "range_bars", "stage_steps", "option_cards"])
def test_both_versions_built_together_match_each_built_alone(lid, tmp_path):
    """The pre-read build changed the shared spec, and the screen version of `both` lost its highlight."""
    c = {"layout": lid, **copy.deepcopy(REGISTRY[lid]["example"])}
    key = next((k for k, v in c.items() if isinstance(v, list) and len(v) > 1 and all(isinstance(r, dict) for r in v)), None)
    if key and lid != "option_cards":
        c.pop("highlight", None)
        for r in c[key]:
            r.pop("highlight", None)
        c[key][1]["highlight"] = True                      # the flag form, which drawing rewrites
        if "highlight_reason" in REGISTRY[lid]["slots"]:
            c["highlight_reason"] = "Named in the title"
    spec = {"title": "t", "layout_sample": True, "slides": [c]}
    before = copy.deepcopy(spec)
    done = bl.build_both(spec, tmp_path / "d.pptx", strict=False, spec_dir=tmp_path)
    assert spec == before                                    # building changes nothing in the author's spec
    for mode in ("read", "present"):
        alone = tmp_path / f"alone-{mode}.pptx"
        bl.build_mode(copy.deepcopy(before), alone, mode, False, tmp_path)
        assert _accents(done[mode][0]) == _accents(alone), mode


# ---- process cards lead with the date or number; dates stand in their own column ----
def test_a_process_card_leads_with_its_number_and_has_no_bullets(tmp_path):
    from pptx import Presentation
    sl = sample("chevron_flow")
    out = tmp_path / "p.pptx"
    bl.build({"title": "T", "slides": [sl]}, out)
    shapes = list(Presentation(str(out)).slides[0].shapes)
    tops = {sh.text_frame.text: sh.top for sh in shapes if sh.has_text_frame and sh.text_frame.text}
    first = sl["steps"][0]
    assert tops[first["number"]] < tops[first["details"][0]], "the key number stands above the details"
    assert not any(sh.has_text_frame and sh.text_frame.text.strip() in ("•", "·") for sh in shapes), "no bullet marks"


def test_steps_with_a_state_take_the_shade_of_that_state(tmp_path):
    from pptx import Presentation
    sl = sample("chevron_flow")
    sl.pop("branch", None)
    for st, state in zip(sl["steps"], ["done", "done", "in_progress", "planned", "planned"]):
        st["state"] = state
    out = tmp_path / "p.pptx"
    bl.build({"title": "T", "slides": [sl]}, out)
    texts = [sh.text_frame.text for sh in Presentation(str(out)).slides[0].shapes if sh.has_text_frame]
    assert "Done" in texts and "In progress" in texts and "Planned" in texts, "a key names the states"


def test_some_steps_with_a_number_and_some_without_is_reported():
    sl = sample("chevron_flow")
    assert draft_checks.step_number_notes(sl, 1) == []
    sl["steps"][1].pop("number")
    assert "Route" in draft_checks.step_number_notes(sl, 1)[0]
    for st in sl["steps"]:
        st.pop("number", None)
    assert draft_checks.step_number_notes(sl, 1) == []


def test_due_dates_get_a_column_and_a_missing_one_is_written_out(tmp_path):
    from pptx import Presentation
    sl = sample("progress_to_total")
    sl["columns"] = ["Due", "Owner"]
    for k, it in enumerate(sl["items"]):
        it["cells"] = [f"{k + 3} May" if k else "", "Pilot lead"]
    out = tmp_path / "p.pptx"
    bl.build({"title": "T", "slides": [sl]}, out)
    texts = [sh.text_frame.text for sh in Presentation(str(out)).slides[0].shapes if sh.has_text_frame]
    assert "Due" in texts and "Owner" in texts and "No date set" in texts and "4 May" in texts


def test_dates_hidden_in_notes_are_reported_until_they_have_a_column():
    sl = sample("progress_to_total")
    for k, it in enumerate(sl["items"]):
        it["note"] = f"Due {k + 3} May"
    assert "column of their own" in draft_checks.date_column_notes(sl, 1)[0]
    sl["columns"] = ["Due"]
    assert draft_checks.date_column_notes(sl, 1) == []
    plain = sample("progress_to_total")
    assert draft_checks.date_column_notes(plain, 1) == []


# ---- faults from a second real deck, each as a general rule (made-up content) ----
def test_a_setting_word_keeps_its_room_on_screen():
    import modes
    assert modes.present_slots(REGISTRY["whole_and_part"])["furthest"]["max_chars"] == 5


def test_the_critic_reads_a_custom_field_called_left_that_holds_a_number():
    sys.path.insert(0, str(ROOT / "scripts"))
    import critic_storyline
    assert critic_storyline._exhibit_signature({"left": 3, "right": 4.5}) is None


def test_a_named_phase_in_a_title_is_not_a_figure_and_part_labels_count_as_shown():
    sl = sample("whole_and_part")
    sl["title"] = "Phase 2 has 12 lakh live"
    made = [{k: v for k, v in sl.items() if k != "total"}]
    assert bl.title_figures(sl, made, 1) == []


def test_an_item_with_no_total_is_said_in_words_and_drawn_without_a_bar(tmp_path):
    from pptx import Presentation
    sl = sample("progress_to_total")
    sl["items"][1]["total"] = None
    sl["items"][2].update(done=None, total=None)
    assert bl.check({"title": "t", "layout_sample": True, "slides": [sl]}, tmp_path) == []
    out = tmp_path / "p.pptx"
    bl.build({"title": "T", "slides": [sl]}, out)
    texts = [sh.text_frame.text for sh in Presentation(str(out)).slides[0].shapes if sh.has_text_frame]
    assert "No total set" in texts and "Not reported" in texts


def test_a_narrow_part_writes_its_figure_with_its_label_and_five_parts_fit(tmp_path):
    from pptx import Presentation
    sl = sample("whole_and_part")
    sl["title"] = "Of 32 lakh of saving in scope, only 2 lakh is live so far"
    sl["parts"] = [{"value": 12, "figure": "12 lakh", "label": "Plan drafted"}, {"value": 9, "figure": "9 lakh", "label": "Plan to be signed"},
                   {"value": 6, "figure": "6 lakh", "label": "Being fitted"}, {"value": 3, "figure": "3 lakh", "label": "In testing"},
                   {"value": 2, "figure": "2 lakh", "label": "Live", "highlight": True}]
    out = tmp_path / "p.pptx"
    bl.build({"title": "T", "slides": [sl]}, out)
    shapes = [sh for sh in Presentation(str(out)).slides[0].shapes if sh.has_text_frame]
    texts = [sh.text_frame.text for sh in shapes]
    assert "2 lakh  Live" in texts and "12 lakh" in texts
    sizes = {sh.text_frame.paragraphs[0].runs[0].font.size.pt for sh in shapes if sh.text_frame.text in ("12 lakh", "9 lakh", "6 lakh")}
    assert len(sizes) == 1, "figures inside the bar take one size"


def test_gantt_takes_fourteen_rows_several_milestones_and_a_second_bar(tmp_path):
    sl = sample("gantt")
    base = sl["rows"][0]
    sl["rows"] = [dict(base, name=f"Task {i}", start=1 + i, end=3 + i) for i in range(14)]
    sl["rows"][0].update(milestone=[2, 3], more_bars=[{"start": 8, "end": 10}])
    assert not [p for p in bl.check({"title": "t", "layout_sample": True, "slides": [sl]}, tmp_path) if "gantt" in p and "rows" in p and "presentation" not in p]
    bl.build({"title": "T", "slides": [sl]}, tmp_path / "p.pptx", strict=False)
    sl["rows"][0]["more_bars"] = [{"start": 9, "end": 4}]
    assert any("more_bars" in p for p in bl.check({"title": "t", "layout_sample": True, "slides": [sl]}, tmp_path))


def test_the_presenters_own_notes_reach_both_versions(tmp_path):
    from pptx import Presentation
    sl = sample("chevron_flow")
    sl["speaker_notes"] = "Say that the fourteen-day estimate is ours."
    bl.build_both({"title": "T", "layout_sample": True, "slides": [sl]}, tmp_path / "d.pptx", strict=False)
    for f in bl.both_paths(tmp_path / "d.pptx"):
        slide = Presentation(str(f)).slides[0]
        assert slide.notes_slide.notes_text_frame.text.startswith("Say that the fourteen-day estimate is ours.")
        assert not any(sh.has_text_frame and "fourteen-day" in sh.text_frame.text for sh in slide.shapes)


def test_a_deck_whose_ask_the_person_removed_is_not_held_to_one():
    sys.path.insert(0, str(ROOT / "scripts"))
    import critic_storyline
    import inspect
    src = inspect.getsource(critic_storyline)
    assert "no_closing_ask" in src


def test_a_count_in_a_title_is_shown_by_that_many_like_things(tmp_path):
    from pptx import Presentation
    from pptx.util import Inches
    sys.path.insert(0, str(ROOT / "scripts"))
    import audit_deck
    prs = Presentation()
    s = prs.slides.add_slide(prs.slide_layouts[6])
    for i in range(14):
        s.shapes.add_textbox(Inches(1), Inches(1 + i * 0.3), Inches(3), Inches(0.25)).text_frame.text = f"Team {chr(65 + i)}"
    assert audit_deck.number_is_supported(14.0, audit_deck.collect_slide_evidence_numbers(s, None))


# ---- the summary panel and projects by stage ----
def test_the_summary_panel_leads_each_point_with_its_figure_on_one_filled_panel(tmp_path):
    from pptx import Presentation
    sl = sample("summary_panel")
    assert bl.check({"title": "t", "layout_sample": True, "slides": [sl]}, tmp_path) == []
    bl.build_both({"title": "T", "layout_sample": True, "slides": [sl]}, tmp_path / "d.pptx")
    for f in bl.both_paths(tmp_path / "d.pptx"):
        shapes = list(Presentation(str(f)).slides[0].shapes)
        tops = {sh.text_frame.text: sh.top for sh in shapes if sh.has_text_frame and sh.text_frame.text}
        for p in sl["points"]:
            assert tops[p["figure"]] < tops[p["head"]] < tops[p["text"]]
        assert sl["ask"] in tops and tops[sl["ask"]] > max(tops[p["text"]] for p in sl["points"])


def test_the_summary_panel_takes_icons_only_on_every_point_and_only_without_figures(tmp_path):
    import icons
    sl = sample("summary_panel")
    for p, kind in zip(sl["points"], ("screen", "person", "people")):
        p.pop("figure"), p.pop("figure_label")
        p["icon"] = kind
    assert icons.icon_notes(sl, 1) == []
    bl.build({"title": "T", "slides": [sl]}, tmp_path / "p.pptx")
    sl["points"][0].pop("icon")
    assert "every one an icon or none" in icons.icon_notes(sl, 1)[0]


def test_projects_by_stage_draws_every_item_and_names_one_with_no_amount(tmp_path):
    from pptx import Presentation
    sl = sample("projects_by_stage")
    sl["groups"][0]["items"][0]["value"] = None
    assert bl.check({"title": "t", "layout_sample": True, "slides": [sl]}, tmp_path) == []
    bl.build_both({"title": "T", "layout_sample": True, "slides": [sl]}, tmp_path / "d.pptx")
    for f in bl.both_paths(tmp_path / "d.pptx"):
        texts = [sh.text_frame.text for sh in Presentation(str(f)).slides[0].shapes if sh.has_text_frame]
        assert all(it["name"] in texts for g in sl["groups"] for it in g["items"])
        assert "No amount yet" in texts and "Live" in texts


def test_no_small_line_is_drawn_under_the_highlighted_part(tmp_path):
    """A reader asked what the line under the marked part stood for: the coloured label alone marks it."""
    from pptx import Presentation
    sl = sample("whole_and_part")
    assert any(p.get("highlight") for p in sl["parts"])
    bl.build_both({"title": "T", "layout_sample": True, "slides": [sl]}, tmp_path / "d.pptx")
    for f in bl.both_paths(tmp_path / "d.pptx"):
        bars = [sh for sh in Presentation(str(f)).slides[0].shapes if sh.shape_type == 1]
        assert bars and not [sh for sh in bars if sh.height / 9525 <= 8]


def test_number_journey_draws_figures_gaps_and_the_line(tmp_path):
    """One figure over dated steps: a bar for each step with a figure, none for a step without, and the line named."""
    from pptx import Presentation
    sl = sample("number_journey")
    plain = {k: v for k, v in sl.items() if k not in ("mark", "mark_label")}
    spec = {"title": "T", "layout_sample": True, "slides": [sl, plain]}
    assert bl.check(copy.deepcopy(spec), tmp_path) == []
    bl.build_both(spec, tmp_path / "d.pptx")
    for f in bl.both_paths(tmp_path / "d.pptx"):
        with_line, without = [list(s.shapes) for s in Presentation(str(f)).slides]
        for shapes in (with_line, without):
            texts = [sh.text_frame.text for sh in shapes if sh.has_text_frame]
            assert all(t["date"] in texts and t["name"] in texts for t in sl["steps"])
            tall = [sh for sh in shapes if sh.shape_type == 1 and sh.width > 8e5 and sh.height > 5e5 and not sh.text_frame.text]
            assert len(tall) == 4
            heights = [sh.height for sh in sorted(tall, key=lambda sh: sh.left)]
            assert heights == sorted(heights, reverse=True) and abs(heights[-1] / heights[0] - 19 / 42) < 0.03
        said = lambda shapes: " ".join(sh.text_frame.text for sh in shapes if sh.has_text_frame)
        assert "Target:" in said(with_line) and "Target:" not in said(without)


@pytest.mark.parametrize("edit, says", [
    (lambda c: c.pop("mark_label"), "go together"),
    (lambda c: c["steps"][0].pop("figure"), 'no \\"figure\\"|no "figure"'),
    (lambda c: c["steps"][0].update(value=-3), "from 0 up"),
    (lambda c: c["steps"][0].update(look="old"), "is one of"),
    (lambda c: [t.pop("value") and t.pop("figure") for t in c["steps"][:2]], "fewer than three"),
])
def test_number_journey_says_what_is_wrong_with_its_input(tmp_path, edit, says):
    sl = sample("number_journey")
    edit(sl)
    assert re.search(says, " ".join(bl.check({"title": "t", "layout_sample": True, "slides": [sl]}, tmp_path)))


def test_suggest_finds_the_number_journey_and_leaves_bridges_and_trends_alone():
    top = lambda q: bl.suggest(q)[0][1]["id"]
    assert top("How did the cost estimate change from the first quote to now?") == "number_journey"
    assert top("How did the quote move after each review?") == "number_journey"
    assert top("How has revenue changed over time?") == "line_chart"
    assert "number_journey" not in [e["id"] for _, e in bl.suggest("How do we get from last year's cost to this year's?")[:3]]


def _few(lid, key=None, n=3):
    sl = sample(lid)
    if key:
        sl[key] = sl[key][:n]
    for k in ("lead", "highlight", "highlight_reason", "branch"):
        sl.pop(k, None)
    sl["title"] = "Three items are open"
    return sl


@pytest.mark.parametrize("lid, key, n", [("compare_rows", "rows", 3), ("progress_to_total", "items", 3), ("gantt", "rows", 4),
                                         ("risk_pairs", "risks", 2), ("cause_chain", "chain", 2), ("chevron_flow", None, 0),
                                         ("issue_tree", None, 0), ("two_options", None, 0)])
def test_short_content_starts_under_the_title_in_both_versions(tmp_path, lid, key, n):
    """A reader of a real deck: with little content, start from the top and leave the bottom blank."""
    from pptx import Presentation
    bl.build_both({"title": "T", "layout_sample": True, "slides": [_few(lid, key, n)]}, tmp_path / "d.pptx", strict=False)
    for f in bl.both_paths(tmp_path / "d.pptx"):
        shapes = list(Presentation(str(f)).slides[0].shapes)
        tops = sorted(sh.top / 9525 for sh in shapes if sh.top / 9525 > 80)
        assert tops[0] <= bl.BODY_TOP_ONE_LINE + 16, (f.name, tops[0])


def test_the_review_takes_a_centred_table_for_a_gap_and_a_centred_big_figure_for_a_choice():
    sys.path.insert(0, str(Path(bl.__file__).resolve().parents[1] / "scripts"))
    import design_review as dr
    assert not dr.centred_on_purpose([12.5, 15, 24], 110, 110)
    assert dr.centred_on_purpose([15, 24, 72], 110, 110)
    assert not dr.centred_on_purpose([15, 24, 72], 110, 20)
