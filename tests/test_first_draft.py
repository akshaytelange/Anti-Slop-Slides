"""Faults a person had to point out after a first draft, each as a general rule: figures nobody
gave, two periods on one picture, measures that lost their pair, a comparison with no common
measures, a deck with no named reader. All content is made up."""
import copy
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "layouts"))

import build_layouts as bl  # noqa: E402
import checks  # noqa: E402
import draft_checks as dc  # noqa: E402

BRIEF = """We surveyed 64 depots worth over 80 lakh of yearly saving. After the volume check and the floor check,
28 depots worth 32 lakh are left. Of those, 6 are fitted, 4 are being fitted and the rest wait for a signed plan.
Next year the board wants 70 lakh fitted. Fitted depots have saved 12 lakh so far."""

READER = {"who": "the operations director",
          "asks": [{"q": "How much of the saving is real today?", "slide": 1},
                   {"q": "What do we need to survey next year?", "slide": 2},
                   {"q": "Who signs the plans that are waiting?", "open": "The brief names no owner"}]}


def bars(**over):
    c = copy.deepcopy(bl.gallery_slide("rising_bars_ask"))
    c.pop("present", None)
    return {**c, **over}


def deck(tmp_path, slides, **top):
    (tmp_path / "brief.md").write_text(BRIEF)
    return {"brief_file": "brief.md", "reader": READER, "slides": slides, **top}


def test_working_is_read_as_arithmetic():
    assert round(dc.work_out("70 / (32 / 80)"), 1) == 175.0
    assert dc.work_out("28 - 6 - 4") == 18
    assert dc.work_out("32 lakh − 12 lakh − 5 lakh") == 15
    assert dc.work_out("40% x 80") == 32
    assert dc.work_out("the in-house team") is None


def test_a_figure_nobody_gave_must_be_declared(tmp_path):
    slide = {"layout": "big_number", "title": "Next year needs about 175 lakh surveyed", "number": "175 lakh",
             "context": "At this rate that is 140 depots", "working": [{"label": "Board target", "value": "70 lakh"}]}
    spec = deck(tmp_path, [slide])
    found = dc.figure_problems(spec, BRIEF)
    assert len(found) == 1 and "175" in found[0] and "140" in found[0] and "derived" in found[0]
    spec["derived"] = [{"figure": "about 175 lakh", "working": "70 / (32 / 80)", "assumes": "the same share passes both checks next year"},
                       {"figure": "140 depots", "working": "175 / (80 / 64)", "assumes": "every depot saves the same amount"}]
    assert not dc.figure_problems(spec, BRIEF)
    assert not [p for p in dc.derived_problems(spec, BRIEF) if "175 lakh" in p.split(":")[0]]


def test_a_working_that_does_not_give_the_figure_fails():
    spec = {"derived": [{"figure": "17 depots", "working": "28 - 6 - 4", "assumes": "nothing: it is the rest of the total"}]}
    found = dc.derived_problems(spec, BRIEF)
    assert len(found) == 1 and "gives 18, not 17" in found[0]
    spec["derived"][0]["figure"] = "18 depots"
    assert not dc.derived_problems(spec, BRIEF)
    spec["derived"][0]["assumes"] = ""
    assert any("assumes" in p for p in dc.derived_problems(spec, BRIEF))
    spec["derived"] = [{"figure": "17", "working": "about a third", "assumes": "nothing: it is the rest of the total"}]
    assert any("arithmetic" in p for p in dc.derived_problems(spec, BRIEF))


def test_a_rate_or_average_needs_the_persons_own_ask(tmp_path):
    rate = {"figure": "12 depots a month", "working": "140 / 12", "assumes": "surveys are spread evenly over the year"}
    spec = deck(tmp_path, [], derived=[{"figure": "140", "working": "175 / (80 / 64)", "assumes": "every depot saves the same amount"}, rate])
    assert any("rate or an average" in p for p in dc.derived_problems(spec, BRIEF))
    rate["asked"] = "please show the monthly pace"          # not in the brief
    assert any("rate or an average" in p for p in dc.derived_problems(spec, BRIEF))
    rate["asked"] = "Next year the board wants 70 lakh fitted"
    assert not any("rate or an average" in p for p in dc.derived_problems(spec, BRIEF))
    slide = {"layout": "big_number", "title": "The team surveys 5 depots a month", "number": "5"}
    assert any("rate or an average" in p for p in dc.figure_problems(deck(tmp_path, [slide]), BRIEF))


def test_an_outside_source_or_an_assumed_figure_is_not_reported(tmp_path):
    slide = {"layout": "big_number", "title": "A rival fitted 300 depots in nine months", "number": "300", "source": "Trade press, March"}
    assert dc.figure_problems(deck(tmp_path, [slide]), BRIEF)
    assert not dc.figure_problems(deck(tmp_path, [{**slide, "researched": True}]), BRIEF)
    assert not dc.figure_problems(deck(tmp_path, [{**slide, "assumed": [{"figure": "300", "what": "Rival depots"}]}]), BRIEF)
    assert not bl.validate({**bl.gallery_slide("big_number"), "researched": True, "compares_periods": "x", "one_measure_ok": "y"}, 1)


def test_two_periods_on_one_picture_need_a_reason():
    c = bars(bars=[{"value": 12, "figure": "12 lakh", "label": "Saved so far", "group": "This year"},
                   {"value": 32, "figure": "32 lakh", "label": "Passed both checks", "group": "This year"},
                   {"value": 70, "figure": "70 lakh", "label": "Board target", "group": "Next year"}])
    found = dc.period_notes(c, 2)
    assert len(found) == 1 and "this period and next period" in found[0]
    assert not dc.period_notes({**c, "compares_periods": "The gap between this year and the target is the point"}, 2)
    one = bars(bars=[{"value": 12, "figure": "12 lakh", "label": "Saved so far"}, {"value": 32, "figure": "32 lakh", "label": "Passed this year"}])
    assert not dc.period_notes(one, 2)
    assert not dc.period_notes({"type": "line_chart", "title": "Savings rose from last year to this year", "values": [4, 6]}, 2)
    assert not dc.period_notes({"layout": "scr_summary", "title": "12 lakh this year and 70 lakh next year"}, 2)


def test_count_and_value_travel_together():
    c = {"layout": "stream_flow", "title": "28 depots worth 32 lakh are left",
         "stages": [{"label": "Surveyed", "value": 80, "note": "64 depots, over 80 lakh"}, {"label": "Left", "value": 32, "note": "28 depots, 32 lakh"}],
         "outlets": [{"label": "Fitted", "value": 12, "note": "6 depots, 12 lakh"}, {"label": "Being fitted", "value": 5, "note": "4 depots"},
                     {"label": "Waiting", "value": 15, "note": "18 depots, [DATA NEEDED: saving]"}]}
    found = dc.paired_notes(c, 3)
    assert len(found) == 1 and "Being fitted" in found[0] and "Waiting" not in found[0].split("and", 1)[1]
    c["outlets"][1]["note"] = "4 depots, 5 lakh"
    assert not dc.paired_notes(c, 3)
    c["outlets"][1]["note"] = "4 depots"
    assert not dc.paired_notes({**c, "one_measure_ok": "The saving per state is not known and is listed as open"}, 3)


def test_compare_rows_needs_the_readers_question_and_every_cell():
    c = copy.deepcopy(bl.gallery_slide("compare_rows"))
    assert not dc.compare_notes(c, 4) and not bl.validate(c, 4)
    assert "compare_rows" not in checks.TEXT_BOXES and any("compare_rows" in ids for _, _, ids in checks.SHAPES)
    c["rows"][0]["cells"] = c["rows"][0]["cells"][:2]
    c["rows"][1]["cells"][0] = ""
    c["rows"][2]["stage"] = 9
    c["reader_asks"] = "Depots"
    found = " ".join(dc.compare_notes(c, 4))
    assert "2 cells for 3 columns" in found and "a cell is empty" in found and "rows[2].stage" in found and "reader_asks" in found


def test_compare_rows_draws_in_both_versions(tmp_path):
    spec = {"layout_sample": True, "slides": [bl.gallery_slide("compare_rows")]}
    assert not [p for p in bl.check(spec) if "advice" not in p]
    done = bl.build_both(spec, tmp_path / "d.pptx")
    assert all(Path(out).exists() for out, _ in done.values())


def test_a_deck_names_its_reader_and_their_questions(tmp_path):
    slides = [bl.gallery_slide("big_number"), bl.gallery_slide("chevron_flow")]
    assert any("no reader" in p for p in dc.handover_problems({"slides": slides}, True))
    assert any("no brief file" in p for p in dc.handover_problems({"slides": slides, "reader": READER}, False))
    assert not dc.handover_problems({"slides": slides, "reader": READER}, True)
    assert not dc.handover_problems({"slides": slides, "layout_sample": True}, False)
    thin = {"who": "the board", "asks": [{"q": "Why?", "slide": 1}]}
    assert any("at least three questions" in p for p in dc.reader_problems({"slides": slides, "reader": thin}))
    lost = copy.deepcopy(READER)
    lost["asks"][0]["slide"] = 7
    lost["asks"][2].pop("open")
    found = " ".join(dc.reader_problems({"slides": slides, "reader": lost}))
    assert "points to slide 7" in found and "names neither" in found


def test_a_short_form_is_spelled_out_once_or_listed():
    slides = [{"layout": "big_number", "title": "18 depots wait in the SPV stage", "number": "17"}]
    spec = {"reader": READER, "slides": slides}
    assert any("SPV (slide 1)" in p for p in dc.term_notes(spec))
    assert not dc.term_notes({"reader": {**READER, "knows": ["SPV"]}, "slides": slides})
    slides.append({"layout": "big_number", "title": "A signed plan visit takes two days", "number": "2"})
    assert not dc.term_notes(spec)
    assert not dc.term_notes({"reader": READER, "slides": [{"layout": "big_number", "title": "The CEO and HR agree on the KPI", "number": "1"}]})


def test_storyline_shows_what_the_author_added(tmp_path):
    slide = {"layout": "big_number", "title": "Next year needs about 175 lakh surveyed", "number": "175 lakh",
             "working": [{"label": "Still open", "value": "[DATA NEEDED: owner of the plans]"}]}
    spec = deck(tmp_path, [slide], structure="answer_first",
                derived=[{"figure": "about 175 lakh", "working": "70 / (32 / 80)", "assumes": "the same share passes both checks next year"}])
    text = dc.storyline(spec, BRIEF, {"big_number": "One figure with its working"})
    assert "1. Next year needs about 175 lakh surveyed  [One figure with its working]" in text
    assert "Worked out by me: about 175 lakh = 70 / (32 / 80). Holds if: the same share passes both checks next year" in text
    assert "Needed from you: owner of the plans" in text and dc._on_slide({"figure": "8 warehouses"}, {"title": "8 warehouses wait"}) and not dc._on_slide({"figure": "8 warehouses"}, {"title": "The next 8 million"}) and "What the operations director will ask:" in text
    assert "Figures you gave that are on no slide: 12, 28, 32, 64, 70, 80" in text


def test_build_refuses_a_deck_with_no_reader(tmp_path):
    import json
    spec = {"slides": [bl.gallery_slide("big_number")]}
    (tmp_path / "s.json").write_text(json.dumps(spec))
    run = subprocess.run([sys.executable, str(ROOT / "layouts" / "build_layouts.py"), "build", str(tmp_path / "s.json"), str(tmp_path / "d.pptx")],
                         capture_output=True, text=True)
    assert run.returncode != 0 and "named reader" in run.stderr and not (tmp_path / "d.pptx").exists()
    out = subprocess.run([sys.executable, str(ROOT / "layouts" / "build_layouts.py"), "storyline", str(tmp_path / "s.json")], capture_output=True, text=True)
    assert out.returncode == 0 and "1. " in out.stdout


def test_options_need_a_recommendation_and_the_ask_names_it():
    opts = copy.deepcopy(bl.gallery_slide("who_serves_whom"))
    for o in opts["options"]:
        o.pop("chosen", None)
    ask = {"layout": "next_steps", "title": "We ask you to approve one of three approaches", "ask": "Approve one of the three approaches for next year."}
    found = " ".join(dc.ask_choice_notes({"slides": [opts, ask]}))
    assert "none is marked as chosen" in found and "names no choice" in found
    assert not dc.ask_choice_notes({"slides": [opts, ask], "no_recommendation": "The director wants the options left open"})
    opts["options"][2]["chosen"] = True
    ask["title"], ask["ask"] = "We ask you to approve two carriers", "Approve two carriers, split by region, from April."
    assert not dc.ask_choice_notes({"slides": [opts, ask]})
    assert not dc.ask_choice_notes({"slides": [bl.gallery_slide("next_steps"), bl.gallery_slide("option_cards")]})


def test_a_working_that_repeats_a_figure_and_a_summary_title_of_two_periods():
    c = {"layout": "big_number", "title": "Next year needs 175 lakh surveyed", "number": "175 lakh",
         "working": [{"label": "To fit", "value": "70 lakh"}, {"label": "To survey", "value": "175 lakh or more"}], "result": {"label": "Target", "value": "70 lakh"}}
    assert any("repeats a figure" in p for p in dc.working_notes(c, 4))
    assert not dc.working_notes(bl.gallery_slide("big_number"), 4)
    s = {"layout": "scr_summary", "title": "The desk has saved 12 lakh so far, and 70 lakh needs a faster search", "points": ["Next year the target is 70 lakh"]}
    assert dc.summary_title_notes(s, 2) and not dc.summary_title_notes({**s, "title": "A second crew is the fastest way to 70 lakh"}, 2)


def test_whole_and_part_adds_up_and_draws(tmp_path):
    c = copy.deepcopy(bl.gallery_slide("whole_and_part"))
    spec = {"layout_sample": True, "slides": [c]}
    assert not [p for p in bl.check(spec) if "advice" not in p]
    c["parts"][1]["value"] = 4
    assert any("add up to 31" in p for p in bl.validate(c, 1))
    assert "whole_and_part" not in checks.TEXT_BOXES


def test_storyline_lists_what_the_person_gave_as_a_guess(tmp_path):
    brief = "We need maybe 180 depots next year. About 64 were surveyed, and 12 or so failed."
    text = dc.storyline({"slides": []}, brief, {})
    assert "You gave these as a guess; confirm before they are shown as fact: 12, 180" in text


def test_notes_to_the_author_stay_off_the_slides():
    c = {"layout": "big_number", "title": "Next year needs 175 lakh surveyed", "number": "175", "note": "Target as given in the brief; roles are our draft."}
    assert any("note to the person" in p for p in dc.author_note_notes(c, 4))
    assert not dc.author_note_notes({**c, "note": "Surveyed means a signed floor plan."}, 4)


def test_assumed_list_goes_to_the_notes_not_to_a_slide(tmp_path):
    from pptx import Presentation
    spec = {"layout_sample": True, "assumed_figures": True,
            "slides": [{**bl.gallery_slide("big_number"), "assumed": [{"figure": "1,280", "what": "Hours saved"}]}, bl.gallery_slide("next_steps")]}
    out, _ = bl.build_mode(spec, tmp_path / "d.pptx", "read")
    prs = Presentation(str(out))
    assert len(prs.slides) == 2
    assert "Assumed figures in this deck" in prs.slides[1].notes_slide.notes_text_frame.text
    out, _ = bl.build_mode({**spec, "assumed_appendix": True}, tmp_path / "e.pptx", "read")
    assert len(Presentation(str(out)).slides) == 3


def test_an_ask_can_be_approved_today():
    c = copy.deepcopy(bl.gallery_slide("next_steps"))
    c["ask"], c["ask_detail"] = "Approve two carriers, split by region.", "Fees and firms are not yet set."
    assert any("Nobody can say yes" in p for p in dc.approvable_notes(c, 8))
    c["ask"] = "Agree in principle to two carriers; we return with fees and names by 15 March."
    assert not dc.approvable_notes(c, 8)
    assert not dc.approvable_notes(bl.gallery_slide("next_steps"), 8)


def test_the_amount_is_drawn_and_the_count_written():
    c = {"layout": "stream_flow", "stages": [{"label": "Surveyed", "value": 64, "note": "64 depots, over 80 lakh"}, {"label": "Left", "value": 28, "note": "28 depots, 32 lakh"}]}
    assert any("Draw the amount" in p for p in dc.amount_drawn_notes(c, 3))
    c["stages"] = [{"label": "Surveyed", "value": 80, "note": "64 depots, over 80 lakh"}, {"label": "Left", "value": 32, "note": "28 depots, 32 lakh"}]
    assert not dc.amount_drawn_notes(c, 3)
    part = copy.deepcopy(bl.gallery_slide("whole_and_part"))
    part["parts"][1].update(value=None, figure="[DATA NEEDED: lakh]")
    part["parts"][2].update(value=None, figure="[DATA NEEDED: lakh]")
    assert not bl.validate(part, 1)


def test_a_short_deck_has_no_text_summary_and_a_few_more_means_more_rows():
    slides = [bl.gallery_slide("scr_summary"), bl.gallery_slide("big_number"), bl.gallery_slide("next_steps")]
    assert any("text summary" in p for p in dc.short_deck_notes({"slides": slides}))
    assert not dc.short_deck_notes({"slides": slides, "summary_ok": "The director asked for a one-page summary"})
    assert not dc.short_deck_notes({"slides": slides[1:]})
    rows = copy.deepcopy(bl.gallery_slide("compare_rows"))
    rows["rows"] = rows["rows"][:4]
    brief = "Show how the other depots do it, like North, East and a few more."
    assert any("at least three beyond" in p for p in dc.few_more_notes({"slides": [rows]}, brief))
    assert not dc.few_more_notes({"slides": [bl.gallery_slide("compare_rows")]}, brief)
    assert not dc.few_more_notes({"slides": [rows]}, "Compare North and East.")
    rows.pop("stage_basis")
    assert any("stage_basis" in p for p in dc.compare_notes(rows, 5))


def test_suggest_offers_compare_rows_for_any_like_for_like_set_and_not_for_amounts():
    import build_layouts as bl
    first = lambda q: bl.suggest(q)[0][1]["id"]
    for q in ["Which of our eight automation projects are furthest along and what has each delivered",
              "How do the three vendors compare on price, support and delivery time",
              "Where does each department stand on adoption",
              "Which risks are open and who owns each"]:
        assert first(q) == "compare_rows", q
    for q in ["How has revenue grown over five years", "What are the steps to onboard a supplier",
              "Which region has the largest share of sales", "How much does each plant cost per unit",
              "How do sales compare over five years"]:
        assert first(q) != "compare_rows", q


def test_compare_rows_draws_without_a_stage_column(tmp_path):
    c = copy.deepcopy(bl.gallery_slide("compare_rows"))
    for k in ("stages", "stage_label", "stage_basis"):
        c.pop(k)
    for r in c["rows"]:
        r.pop("stage")
    c["title"] = "Three of five vendors meet the delivery time, and one of them is cheapest"
    spec = {"layout_sample": True, "slides": [c]}
    assert not [p for p in bl.check(spec) if "advice" not in p]
    for mode in ("read", "present"):
        out, notes = bl.build_mode(spec, tmp_path / f"{mode}.pptx", mode=mode)
        assert out.exists()


# ---- icons: rare, recorded for every layout
def test_every_layout_in_the_catalog_has_one_icon_decision():
    import icons
    ids = [e["id"] for e in bl.all_entries()]
    listed = list(icons.WITH_ICONS) + [i for g in icons.WITHOUT_ICONS.values() for i in g]
    assert sorted(listed) == sorted(ids)            # each once, none missing, none left over
    assert set(icons.WITH_ICONS) == set(icons.ICON_LAYOUTS)


def test_icons_are_refused_where_they_would_be_decoration():
    import icons
    roles = copy.deepcopy(bl.gallery_slide("roles_along_flow"))
    assert not icons.icon_notes(roles, 1)
    roles["lanes"][0].pop("icon")
    assert any("every one an icon or none" in p for p in bl.validate(roles, 1))
    roles["lanes"][0]["icon"] = "rocket"
    assert any("unknown icon" in p for p in bl.validate(roles, 1))
    rows = copy.deepcopy(bl.gallery_slide("compare_rows"))
    rows["rows"][0]["icon"] = "building"
    assert any("draws no icons" in p for p in bl.validate(rows, 1))


def test_a_new_layout_needs_an_icon_decision():
    import icons
    assert any("no icon decision" in p for p in icons.undecided_notes([{"layout": "made_up_layout"}]))
    icons.decide("made_up_layout", "none: the bars are the picture")
    assert not icons.undecided_notes([{"layout": "made_up_layout"}])
    import pytest
    with pytest.raises(ValueError):
        icons.decide("other", "no")


def test_roles_layout_draws_plain_words_a_meeting_band_and_no_joined_dots(tmp_path):
    from pptx import Presentation
    c = copy.deepcopy(bl.gallery_slide("roles_along_flow"))
    spec = {"layout_sample": True, "slides": [c]}
    assert not [p for p in bl.check(spec) if "advice" not in p]
    out, _ = bl.build_mode(spec, tmp_path / "r.pptx", mode="read")
    texts = [sh.text_frame.text for sh in Presentation(str(out)).slides[0].shapes if sh.has_text_frame]
    assert "Depot review, every week" in texts and "Blocked depots\nDecided in the room" in texts
    assert sum(t == "Checks the depot" for t in texts) == 1
    c2 = copy.deepcopy(c)
    c2["acts"].append({"lane": 1, "stage": 1, "text": "Again"})
    assert any("second entry" in p for p in bl.validate(c2, 1))


def test_funnel_and_forecast_draws_to_scale_in_both_versions(tmp_path):
    from pptx import Presentation
    c = copy.deepcopy(bl.gallery_slide("funnel_and_forecast"))
    spec = {"layout_sample": True, "slides": [c]}
    assert not [p for p in bl.check(spec) if "advice" not in p]
    for mode in ("read", "present"):
        out, _ = bl.build_mode(spec, tmp_path / f"{mode}.pptx", mode=mode)
        texts = [sh.text_frame.text for sh in Presentation(str(out)).slides[0].shapes if sh.has_text_frame]
        assert "175 lakh" in texts and "More by March" in texts
    bad = copy.deepcopy(c)
    bad["stages"][2]["value"] = 70
    assert any("fall or stay level" in p for p in bl.validate(bad, 1))
    bad = copy.deepcopy(c)
    bad["steps"][0]["dotted"] = True
    assert any("only the last step" in p for p in bl.validate(bad, 1))
    bad = copy.deepcopy(c)
    bad["steps"][1].pop("value")
    assert any("numeric" in p for p in bl.validate(bad, 1))
