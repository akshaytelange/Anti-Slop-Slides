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

BRIEF = """We surveyed 40 depots worth over 50 lakh of yearly saving. After the volume check and the floor check,
25 depots worth 15 lakh are left. Of those, 5 are fitted, 3 are being fitted and the rest wait for a signed plan.
Next year the board wants 50 lakh fitted. Fitted depots have saved 6 lakh so far."""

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
    assert round(dc.work_out("50 / (15 / 50)"), 1) == 166.7
    assert dc.work_out("25 - 5 - 3") == 17
    assert dc.work_out("15 lakh − 6 lakh − 2 lakh") == 7
    assert dc.work_out("30% x 50") == 15
    assert dc.work_out("the in-house team") is None


def test_a_figure_nobody_gave_must_be_declared(tmp_path):
    slide = {"layout": "big_number", "title": "Next year needs about 165 lakh surveyed", "number": "165 lakh",
             "context": "At this rate that is 130 depots", "working": [{"label": "Board target", "value": "50 lakh"}]}
    spec = deck(tmp_path, [slide])
    found = dc.figure_problems(spec, BRIEF)
    assert len(found) == 1 and "165" in found[0] and "130" in found[0] and "derived" in found[0]
    spec["derived"] = [{"figure": "about 165 lakh", "working": "50 / (15 / 50)", "assumes": "the same share passes both checks next year"},
                       {"figure": "130 depots", "working": "165 / (50 / 40)", "assumes": "every depot saves the same amount"}]
    assert not dc.figure_problems(spec, BRIEF)
    assert not [p for p in dc.derived_problems(spec, BRIEF) if "165 lakh" in p.split(":")[0]]


def test_a_working_that_does_not_give_the_figure_fails():
    spec = {"derived": [{"figure": "16 depots", "working": "25 - 5 - 3", "assumes": "nothing: it is the rest of the total"}]}
    found = dc.derived_problems(spec, BRIEF)
    assert len(found) == 1 and "gives 17, not 16" in found[0]
    spec["derived"][0]["figure"] = "17 depots"
    assert not dc.derived_problems(spec, BRIEF)
    spec["derived"][0]["assumes"] = ""
    assert any("assumes" in p for p in dc.derived_problems(spec, BRIEF))
    spec["derived"] = [{"figure": "17", "working": "about a third", "assumes": "nothing: it is the rest of the total"}]
    assert any("arithmetic" in p for p in dc.derived_problems(spec, BRIEF))


def test_a_rate_or_average_needs_the_persons_own_ask(tmp_path):
    rate = {"figure": "11 depots a month", "working": "130 / 12", "assumes": "surveys are spread evenly over the year"}
    spec = deck(tmp_path, [], derived=[{"figure": "130", "working": "165 / (50 / 40)", "assumes": "every depot saves the same amount"}, rate])
    assert any("rate or an average" in p for p in dc.derived_problems(spec, BRIEF))
    rate["asked"] = "please show the monthly pace"          # not in the brief
    assert any("rate or an average" in p for p in dc.derived_problems(spec, BRIEF))
    rate["asked"] = "Next year the board wants 50 lakh fitted"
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
    c = bars(bars=[{"value": 6, "figure": "6 lakh", "label": "Saved so far", "group": "This year"},
                   {"value": 15, "figure": "15 lakh", "label": "Passed both checks", "group": "This year"},
                   {"value": 50, "figure": "50 lakh", "label": "Board target", "group": "Next year"}])
    found = dc.period_notes(c, 2)
    assert len(found) == 1 and "this period and next period" in found[0]
    assert not dc.period_notes({**c, "compares_periods": "The gap between this year and the target is the point"}, 2)
    one = bars(bars=[{"value": 6, "figure": "6 lakh", "label": "Saved so far"}, {"value": 15, "figure": "15 lakh", "label": "Passed this year"}])
    assert not dc.period_notes(one, 2)
    assert not dc.period_notes({"type": "line_chart", "title": "Savings rose from last year to this year", "values": [4, 6]}, 2)
    assert not dc.period_notes({"layout": "scr_summary", "title": "6 lakh this year and 50 lakh next year"}, 2)


def test_count_and_value_travel_together():
    c = {"layout": "stream_flow", "title": "25 depots worth 15 lakh are left",
         "stages": [{"label": "Surveyed", "value": 50, "note": "40 depots, over 50 lakh"}, {"label": "Left", "value": 15, "note": "25 depots, 15 lakh"}],
         "outlets": [{"label": "Fitted", "value": 6, "note": "5 depots, 6 lakh"}, {"label": "Being fitted", "value": 2, "note": "3 depots"},
                     {"label": "Waiting", "value": 7, "note": "17 depots, [DATA NEEDED: saving]"}]}
    found = dc.paired_notes(c, 3)
    assert len(found) == 1 and "Being fitted" in found[0] and "Waiting" not in found[0].split("and", 1)[1]
    c["outlets"][1]["note"] = "3 depots, 2 lakh"
    assert not dc.paired_notes(c, 3)
    c["outlets"][1]["note"] = "3 depots"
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
    slides = [{"layout": "big_number", "title": "17 depots wait in the SPV stage", "number": "17"}]
    spec = {"reader": READER, "slides": slides}
    assert any("SPV (slide 1)" in p for p in dc.term_notes(spec))
    assert not dc.term_notes({"reader": {**READER, "knows": ["SPV"]}, "slides": slides})
    slides.append({"layout": "big_number", "title": "A signed plan visit takes two days", "number": "2"})
    assert not dc.term_notes(spec)
    assert not dc.term_notes({"reader": READER, "slides": [{"layout": "big_number", "title": "The CEO and HR agree on the KPI", "number": "1"}]})


def test_storyline_shows_what_the_author_added(tmp_path):
    slide = {"layout": "big_number", "title": "Next year needs about 165 lakh surveyed", "number": "165 lakh",
             "working": [{"label": "Still open", "value": "[DATA NEEDED: owner of the plans]"}]}
    spec = deck(tmp_path, [slide], structure="answer_first",
                derived=[{"figure": "about 165 lakh", "working": "50 / (15 / 50)", "assumes": "the same share passes both checks next year"}])
    text = dc.storyline(spec, BRIEF, {"big_number": "One figure with its working"})
    assert "1. Next year needs about 165 lakh surveyed  [One figure with its working]" in text
    assert "Worked out by me: about 165 lakh = 50 / (15 / 50). Holds if: the same share passes both checks next year" in text
    assert "Needed from you: owner of the plans" in text and dc._on_slide({"figure": "8 warehouses"}, {"title": "8 warehouses wait"}) and not dc._on_slide({"figure": "8 warehouses"}, {"title": "The next 8 million"}) and "What the operations director will ask:" in text
    assert "Figures you gave that are on no slide: 6, 15, 25, 40, 50" in text


def test_build_refuses_a_deck_with_no_reader(tmp_path):
    import json
    spec = {"slides": [bl.gallery_slide("big_number")]}
    (tmp_path / "s.json").write_text(json.dumps(spec))
    run = subprocess.run([sys.executable, str(ROOT / "layouts" / "build_layouts.py"), "build", str(tmp_path / "s.json"), str(tmp_path / "d.pptx")],
                         capture_output=True, text=True)
    assert run.returncode != 0 and "named reader" in run.stderr and not (tmp_path / "d.pptx").exists()
    out = subprocess.run([sys.executable, str(ROOT / "layouts" / "build_layouts.py"), "storyline", str(tmp_path / "s.json")], capture_output=True, text=True)
    assert out.returncode == 0 and "1. " in out.stdout
