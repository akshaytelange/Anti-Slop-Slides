"""Faults from two test decks: a presentation emptier than its pre-read, a deck of text boxes,
false alarms in the checks, and marks that said more than was true. All content is made up."""
import copy
import sys
from pathlib import Path

from pptx import Presentation

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "layouts"))
sys.path.insert(0, str(ROOT / "scripts"))

import build_layouts as bl  # noqa: E402
import checks  # noqa: E402
import claim_checks  # noqa: E402
import kit  # noqa: E402
import modes  # noqa: E402


def ex(lid, **over):
    return {**copy.deepcopy(bl.gallery_slide(lid)), **over}


def texts(slide):
    return [sh.text_frame.text for sh in slide.shapes if sh.has_text_frame and sh.text_frame.text.strip()]


OPTIONS = {"layout": "option_cards", "title": "Two carriers split by region spread the delivery risk", "chosen_label": "Recommended",
           "options": [{"name": "Own vans", "pros": ["No outside fee", "Drivers know the routes"], "cons": ["40 routes took eight months"], "verdict": "Too slow for 130 routes"},
                       {"name": "One carrier", "pros": ["Faster start", "One contract"], "cons": ["All delivery rests on one firm"], "verdict": "Fast, one point of failure"},
                       {"name": "Two carriers", "pros": ["One can cover for the other", "Results can be compared"], "cons": ["Two contracts to run"], "verdict": "Fast, with the risk spread", "chosen": True}],
           "source": "Made-up example"}


def test_screen_cards_hold_most_of_the_pre_read():
    caps = {lid: modes.present_slots(bl.REGISTRY[lid]) for lid in ("scr_summary", "option_cards", "strategy_house", "big_number")}
    assert caps["scr_summary"]["columns"]["sub"]["points"][0] == 3
    assert caps["option_cards"]["options"]["sub"]["points"][0] == 3
    assert caps["strategy_house"]["pillars"]["sub"]["points"][0] == 2
    assert caps["big_number"]["working"]["max_items"] == 4


def test_screen_keeps_the_lines_that_fit_and_speaks_the_long_ones():
    c = ex("scr_summary")
    c["columns"][0]["points"] = ["Target is 10 days", "A line far too long for a screen card, kept for the reader of the pre-read only", "Three walked away"]
    made = modes.to_present(c, bl.REGISTRY["scr_summary"], [])[0]
    assert made["columns"][0]["points"] == ["Target is 10 days", "Three walked away"]


def test_option_cards_label_pros_and_cons_in_both_versions(tmp_path):
    assert bl.validate(OPTIONS, 1) == []
    for mode in ("read", "present"):
        out, notes = bl.build_mode({"slides": [OPTIONS]}, tmp_path / f"{mode}.pptx", mode)
        shown = texts(Presentation(str(out)).slides[0])
        assert shown.count("Pros") == 3 and shown.count("Cons") == 3, mode
        assert "Recommended" in shown and not [n for n in notes if "overflow" in n], (mode, notes)
    both = copy.deepcopy(OPTIONS)
    both["options"][0]["points"] = ["Also a point"]
    assert any("not both" in p for p in bl.validate(both, 1))


def test_chosen_mark_stays_inside_its_card_on_screen(tmp_path):
    out, _ = bl.build_mode({"slides": [OPTIONS]}, tmp_path / "p.pptx", "present")
    slide = Presentation(str(out)).slides[0]
    pill = next(sh for sh in slide.shapes if sh.has_text_frame and sh.text_frame.text == "Recommended")
    cards = [sh for sh in slide.shapes if sh.shape_type == 1 and sh.height > pill.height * 6]
    assert any(c.left <= pill.left and pill.left + pill.width <= c.left + c.width and c.top <= pill.top for c in cards)


def test_both_limits_of_a_list_are_reported_in_one_line():
    c = ex("option_cards")
    c["options"][0]["points"] = ["x" * 70]
    line = next(p for p in bl.validate(c, 1) if "points[0]" in p)
    assert "room for 64" in line and "holds at most 3 items" in line


def test_long_result_and_open_owner_stay_on_one_line(tmp_path):
    num = ex("big_number", result={"label": "160 x (11.5 - 3.5)", "value": "About 1,280 hours/year"})
    ask = ex("next_steps")
    ask.pop("present", None)
    ask["actions"] = [{**a, "action": a["action"][:40]} for a in ask["actions"]]
    for a in ask["actions"]:
        a.update(owner="[DATA NEEDED: owner]", due="[DATA NEEDED]")
    for mode in ("read", "present"):
        out, notes = bl.build_mode({"slides": [num, ask]}, tmp_path / f"{mode}.pptx", mode)
        assert not [n for n in notes if "overflow" in n], (mode, notes)
        prs = Presentation(str(out))
        value = next(sh for sh in prs.slides[0].shapes if sh.has_text_frame and sh.text_frame.text == "About 1,280 hours/year")
        size = value.text_frame.paragraphs[0].runs[0].font.size.pt
        assert kit.figure_width("About 1,280 hours/year", size) <= value.width / kit.EMU_PER_PX, mode
        gap = next(sh for sh in prs.slides[1].shapes if sh.has_text_frame and sh.text_frame.text == "[DATA NEEDED: owner]")
        gsize = gap.text_frame.paragraphs[0].runs[0].font.size.pt
        assert kit.est_lines("[DATA NEEDED: owner]", gap.width / kit.EMU_PER_PX, gsize) == 1, mode


def test_half_empty_boxes_are_reported():
    thin = ex("scr_summary")
    for col in thin["columns"]:
        col["points"] = col["points"][:1]
    assert any("half empty" in p or "is empty" in p for p in bl.check({"slides": [thin]}))
    assert not any("empty" in p for p in bl.check({"slides": [ex("scr_summary")]}))
    house = ex("strategy_house")
    assert not any("empty" in p for p in bl.check({"slides": [house]}))


def test_org_chart_of_names_only_is_reported():
    chart = ex("org_chart")
    chart.pop("highlight", None)
    for r in chart["reports"]:
        r.pop("team", None)
    assert any("org_chart" in p and "empty" in p for p in bl.check({"slides": [chart]}))
    assert not any("empty" in p and "pre-read" in p for p in bl.check({"slides": [ex("org_chart")]}))


def test_line_repeated_in_every_box_is_reported():
    c = ex("four_box")
    for b in c["boxes"]:
        b["points"] = b["points"][:1] + ["Status today: to be confirmed"]
    assert any("written 4 times" in p for p in checks.padding_notes(c, 1))
    assert checks.padding_notes(ex("four_box"), 1) == []


def test_deck_of_words_in_boxes_is_reported():
    boxes = [ex("scr_summary"), ex("option_cards"), ex("strategy_house"), ex("plain_table")]
    deck = [ex("cover_hero")] + boxes + [ex("funnel"), ex("big_number"), ex("next_steps")]
    notes = checks.boxes_notes(deck, "pre-read")
    assert len(notes) == 1 and "4 of 6 content slides are words in boxes" in notes[0]
    assert any("words in boxes" in p for p in bl.check({"slides": deck}))
    assert not any("content slides are words in boxes" in p for p in bl.check({"slides": deck, "words_in_boxes_ok": "a list of policies"}))
    assert checks.boxes_notes([ex("funnel"), ex("chevron_flow"), ex("big_number"), ex("scr_summary"), ex("option_cards")], "pre-read") == []


def test_dictated_brief_gives_no_false_alarm():
    spec = {"slides": [{"layout": "text_points", "title": "40 depots handle 3,000 parcels a week on a budget of ₹2 Cr",
                        "points": [{"head": "We looked at 40 depots"}, {"head": "The survey budget is ₹2 Cr"}]}]}
    brief = ("So basically I want to show where the desk stands. Initially we looked at around 40 depots, like roughly 3,000 parcels a week.\n"
             "The budget for the survey is 2 crore.")
    assert checks.brief_text_problems(spec, brief)[0] == []
    assert checks.brief_text_problems(spec, "The warehouse roof needs urgent repair before winter.")[0]


def test_assumed_mark_names_the_figures_and_whole_slides_are_counted():
    assert kit.assumed_mark([{"figure": "32", "what": "x"}, {"figure": "30", "what": "y"}]) == "Assumed, not measured: 32, 30."
    assert kit.assumed_mark(True) == kit.ASSUMED_MARK
    whole = ex("funnel", assumed=True)
    spec = {"assumed_figures": True, "assumed_appendix": True, "slides": [whole, ex("big_number", assumed=[{"figure": "1,280", "what": "Hours saved"}])]}
    n = len(bl.figures_on(whole))
    assert n > 1 and bl.assumed_count(spec) == n + 1
    assert bl.assumed_rows(spec)[0][1] == f"All {n} figures"
    assert bl.with_assumed(spec)["slides"][-1]["title"].startswith(f"{n + 1} figures")


def test_computed_rate_in_a_title_is_a_claim_to_trace():
    bare = {"layout": "text_points", "title": "Only 30% of ideas pass both filters, so we need twice the intake", "points": [{"head": "Intake is too small"}]}
    kinds = [(k, w) for k, w, _ in claim_checks.claims_on(bare)]
    assert ("computed figure", "30%") in kinds and ("computed figure", "twice") in kinds
    shown = {**bare, "points": [{"head": "12 of 40 ideas passed, which is 30%"}, {"head": "Intake must be twice as large"}]}
    assert not [k for k, _, _ in claim_checks.claims_on(shown) if k == "computed figure"]


def test_takeaways_colour_only_the_figure_the_title_is_about():
    c = ex("numbered_takeaways")
    assert bl.accents(c) == []                      # the title covers all four points
    assert bl.accents({**c, "highlight": 1}) == [c["points"][0]["headline"]]


# ---- three layouts that draw the message --------------------------------------------------
def test_picture_layouts_check_what_cannot_be_drawn():
    who = ex("who_serves_whom")
    who["options"][1]["fails"] = 0        # 0 would silently draw no failure
    assert any("fails" in p and "1 to 1" in p for p in bl.validate(who, 1))
    roles = ex("roles_along_flow")
    roles["acts"][0]["stage"] = 9
    assert any("acts[0].stage" in p for p in bl.validate(roles, 1))
    bars = ex("rising_bars_ask")
    bars["bars"][0]["value"] = 80
    assert any("must be the largest" in p for p in bl.validate(bars, 1))
    stream = ex("stream_flow")
    stream["stages"][1]["value"] = 45
    assert any("must fall" in p for p in bl.validate(stream, 1))
    stream = ex("stream_flow")
    stream["gates"].pop()
    assert any("one filter between" in p for p in bl.validate(stream, 1))
    for lid in ("rising_bars_ask", "who_serves_whom", "roles_along_flow", "stream_flow"):
        assert not [p for p in bl.check({"layout_sample": True, "slides": [ex(lid)]}) if "advice" not in p], lid


def test_gap_part_of_the_target_bar_carries_the_accent_only_when_asked(tmp_path):
    for label, want in (("35 to fit", 1), (None, 0)):
        c = ex("rising_bars_ask")
        c.pop("present", None)
        c["gap_label"] = label
        out, _ = bl.build_mode({"slides": [{k: v for k, v in c.items() if v is not None}]}, tmp_path / "b.pptx", "read")
        assert texts(Presentation(str(out)).slides[0]).count("35 to fit") == want


def test_grouped_bars_name_each_group_once(tmp_path):
    c = ex("rising_bars_ask")
    c.pop("present", None)
    c.pop("gap_label", None)
    for b, g in zip(c["bars"], ("This year", "This year", "Next year")):
        b["group"] = g
    assert not bl.validate(c, 1)
    out, _ = bl.build_mode({"slides": [c]}, tmp_path / "g.pptx", "read")
    got = texts(Presentation(str(out)).slides[0])
    assert got.count("This year") == 1 and got.count("Next year") == 1


def test_custom_layout_gets_the_higher_body_start():
    import types
    mod = types.ModuleType("custom_probe")
    mod.BODY_Y0, mod.BODY_H = kit.BODY_Y0, kit.BODY_H
    sys.modules["custom_probe"] = mod
    try:
        with bl.body_from(112):
            assert mod.BODY_Y0 == 112 and mod.BODY_H == kit.BODY_Y1 - 112
        assert mod.BODY_Y0 == kit.BODY_TOP
    finally:
        del sys.modules["custom_probe"]


# ---- a text box is the last resort ----------------------------------------------------------
RECORD = {"shows": "A list of four house rules with nothing to measure or order",
          "tried": [{"layout": "chevron_flow", "why_not": "The rules have no order to follow"},
                    {"layout": "heat_table", "why_not": "There is no scale to place the rules on"}],
          "new_layout": "Icons beside each rule were considered; they would decorate the words and prove nothing"}


def test_text_box_slide_needs_a_record_of_the_pictures_tried():
    c = ex("three_pillars")
    assert any("no record of the pictures tried" in p for p in bl.check({"slides": [c]}))
    assert not any("no_picture" in p or "no record" in p for p in bl.check({"slides": [{**c, "no_picture": RECORD}]}))
    assert not any("no record" in p for p in bl.check({"slides": [ex("stream_flow"), ex("next_steps"), ex("big_number")]}))


def test_record_must_name_real_picture_layouts_and_a_new_drawing():
    known = {e["id"] for e in bl.all_entries()}
    def said(rec):
        return " ".join(checks.no_picture_problems([{**ex("three_pillars"), "no_picture": rec}], known))
    assert "not a picture layout" in said({**RECORD, "tried": [{"layout": "option_cards", "why_not": "It is also a set of cards"}, RECORD["tried"][0]]})
    assert "at least two" in said({**RECORD, "tried": RECORD["tried"][:1]})
    assert "repeat" in said({**RECORD, "tried": [{**t, "why_not": "It does not fit this slide"} for t in RECORD["tried"]]})
    assert "new_layout" in said({**RECORD, "new_layout": "none"})
    two = [{**ex("three_pillars"), "no_picture": RECORD}, {**ex("four_box"), "no_picture": RECORD}]
    assert "same as slide 1" in " ".join(checks.no_picture_problems(two, known))


def test_every_layout_named_under_a_shape_exists_and_is_a_picture():
    known = {e["id"] for e in bl.all_entries()}
    for _, _, ids in checks.SHAPES:
        assert set(ids) <= known - checks.TEXT_BOXES - checks.NOT_CONTENT


def test_build_refuses_a_text_box_without_its_record(tmp_path):
    import json, subprocess
    spec = tmp_path / "s.json"
    spec.write_text(json.dumps({"slides": [ex("three_pillars")]}))
    cmd = [sys.executable, str(ROOT / "layouts" / "build_layouts.py"), "build", str(spec), str(tmp_path / "d.pptx")]
    r = subprocess.run(cmd, capture_output=True, text=True)
    assert r.returncode != 0 and "last resort" in r.stderr
    assert subprocess.run(cmd + ["--loose"], capture_output=True).returncode == 0


def test_no_slide_is_built_around_a_missing_quote():
    c = ex("quote_evidence")
    assert not any("placeholder" in p for p in bl.validate(c, 1))
    c["quote"] = "[DATA NEEDED: two customer complaints, word for word]"
    assert any("main content is a placeholder" in p for p in bl.validate(c, 1))


def test_chart_keeps_one_callout_panel_and_roadmap_draws_no_cards(tmp_path):
    from pptx.util import Emu
    c = ex("chart_callout")
    c.pop("present", None)
    c["insights"] = c["insights"][:1] * 3
    r = ex("roadmap")
    r.pop("present", None)
    out, _ = bl.build_mode({"slides": [c, r]}, tmp_path / "c.pptx", "read")
    chart, road = Presentation(str(out)).slides
    px = lambda v: v / 9525   # noqa: E731
    panels = [sh for sh in chart.shapes if sh.shape_type == 1 and px(sh.left) > 800 and px(sh.height) > 60]
    assert len(panels) == 1
    tall = [sh for sh in road.shapes if sh.shape_type == 1 and px(sh.height) > 100 and px(sh.width) > 150]
    assert not tall                                   # no card under an arrow
    bars = sorted((px(sh.left), px(sh.top)) for sh in road.shapes if sh.shape_type == 1 and 10 <= px(sh.height) <= 14 and px(sh.width) > 150)
    assert len(bars) == len(r["phases"]) and [b[1] for b in bars] == sorted(b[1] for b in bars)
