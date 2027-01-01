"""Faults found when four decks were built from one brief. All content here is made up."""
import json
import subprocess
import sys
from pathlib import Path

import pytest
from pptx import Presentation

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "layouts"))
sys.path.insert(0, str(ROOT / "scripts"))

import build_layouts as bl  # noqa: E402
import modes  # noqa: E402
import audit_deck  # noqa: E402
from library import REGISTRY  # noqa: E402

PX = 9525


def ex(lid, **over):
    return {"layout": lid, **REGISTRY[lid]["example"], **over}


def texts(slide):
    return [sh.text_frame.text for sh in slide.shapes if sh.has_text_frame and sh.text_frame.text.strip()]


def arrows(slide):
    return sum(1 for sh in slide.shapes if sh.shape_type == 9 and b"tailEnd" in sh._element.xml.encode())


SIMPLE = {"presentation": "simple"}   # the simpler screen layouts, across the deck


def build(slides, tmp_path, mode="read", **deck):
    out, notes = bl.build_mode({**deck, "slides": slides}, tmp_path / f"{mode}.pptx", mode)
    return Presentation(str(out)), notes


def bar_fills(slide):
    ch = next(sh.chart for sh in slide.shapes if getattr(sh, "has_chart", False))
    # The full accent is the theme colour as it is; a context bar is a lighter shade of it (it carries a lumMod).
    return [(lambda c: c.get("val") if len(c) == 0 else "shade")(pt.find(".//{*}schemeClr")) for pt in ch._chartSpace.iter("{*}dPt")]


def test_chart_accents_the_bar_the_title_names_and_none_otherwise(tmp_path):
    named = ex("chart_callout")
    named.pop("highlight")
    plain = {**named, "title": "Queue time is spread over five steps, 31 days in all"}
    prs, _ = build([named, plain], tmp_path)
    assert bar_fills(prs.slides[0]).count("accent1") == 1      # "Legal review" is in the title
    assert bar_fills(prs.slides[1]).count("accent1") == 0


def test_screen_keeps_the_insight_with_the_title_figure(tmp_path):
    c = ex("chart_callout", title="Five steps hold a case, and 14 cases wait at any time",
           insights=[{"head": "Legal waits for finance", "text": "The check starts late."},
                     {"head": "14 cases wait at any time", "text": "Nobody owns the queue."}])
    made = modes.to_simple(c, REGISTRY["chart_callout"])
    assert made[0]["insights"][0]["head"].startswith("14 cases")


def test_roadmap_on_screen_shows_what_each_phase_delivers(tmp_path):
    for deck in ({"presentation": "same"}, {}, SIMPLE):   # kept whole, words cut inside the picture, and the simpler stage_steps
        prs, notes = build([ex("roadmap") if deck else bl.gallery_slide("roadmap")], tmp_path, "present", **deck)
        shown = " ".join(texts(prs.slides[0]))
        assert "Two categories" in shown and "Jan to Mar" in shown
        assert notes == []


def test_six_steps_make_two_numbered_slides_with_the_whole_row(tmp_path):
    steps = [{"name": f"Step {i}", "details": [f"First line {i}", f"Second line {i}"]} for i in range(1, 7)]
    kept, _ = build([ex("chevron_flow", steps=steps, branch=None)], tmp_path, "present", presentation="same")
    assert len(kept.slides) == 1 and "Second line 6" in " ".join(texts(kept.slides[0]))     # kept whole: one slide, everything on it
    cut, _ = build([ex("chevron_flow", steps=steps, branch=None)], tmp_path, "present")
    assert len(cut.slides) == 2 and "Second line 6" in " ".join(texts(cut.slides[1]))       # default: the same arrows over two slides
    prs, _ = build([ex("chevron_flow", steps=steps, branch=None)], tmp_path, "present", **SIMPLE)
    assert len(prs.slides) == 2
    first, second = (" ".join(texts(s)) for s in prs.slides)
    assert "(1 of 2)" in first and "(2 of 2)" in second
    assert all(f"Step {i}" in first and f"Step {i}" in second for i in range(1, 7))     # the row of all steps
    assert "First line 2" in first and "First line 5" in second and "Second line 5" in second


def test_arrows_only_where_there_is_an_order(tmp_path):
    cause = ex("cause_chain")
    flow = ex("chevron_flow")
    flow["branch"] = {k: v for k, v in flow["branch"].items() if k != "sequence"}
    prs, _ = build([cause, {**cause, "linked": True}, flow, ex("chevron_flow")], tmp_path)
    a = [arrows(s) for s in prs.slides]
    assert a[1] == a[0] + len(cause["chain"]) - 1
    assert a[2] == 0 and a[3] == len(flow["branch"]["items"]) - 1


def test_short_process_is_drawn_without_boxes_in_the_middle_of_the_slide(tmp_path):
    """A line or two under each step: large arrows with the words beneath, no card under each arrow, and
    the same space above the picture as below it (never a row of tall, mostly empty boxes)."""
    steps = [{"name": f"Step {i}", "details": ["One line"]} for i in range(1, 6)]
    for mode in ("read", "present"):
        prs, notes = build([ex("chevron_flow", steps=steps, branch=None, title="Five steps in one order")], tmp_path, mode)
        drawn = [sh for sh in prs.slides[0].shapes if 100 < sh.top / PX < 660]
        cards = [sh for sh in drawn if sh.height / PX > 200]
        assert not cards and not [n for n in notes if "empty" in n]
        top, foot = min(sh.top for sh in drawn) / PX, max(sh.top + sh.height for sh in drawn) / PX
        assert abs((top - 72) - (668 - foot)) <= 40 and top - 72 >= 64


def test_org_chart_pre_read_reaches_down_the_slide(tmp_path):
    prs, _ = build([ex("org_chart")], tmp_path)
    assert max(sh.top + sh.height for sh in prs.slides[0].shapes if sh.shape_type == 1) / PX > 600


def test_funnel_and_next_steps_keep_short_labels_on_one_line(tmp_path):
    acts = [{"action": "Name the lead", "owner": "Director", "due": "31 Mar 2027"}, {"action": "Open the form", "owner": "Lead", "due": "30 Apr 2027"}]
    prs, notes = build([ex("next_steps", actions=acts)], tmp_path)
    due = next(sh for sh in prs.slides[0].shapes if sh.has_text_frame and sh.text_frame.text == "31 Mar 2027")
    assert due.text_frame.word_wrap is False and notes == []
    prs, _ = build([ex("funnel")], tmp_path, "present")
    prev = [sh for sh in prs.slides[0].shapes if sh.has_text_frame and "of previous" in sh.text_frame.text]
    assert prev and all(sh.text_frame.word_wrap is False for sh in prev)


def test_cover_keeps_its_step_text_and_meta_on_screen(tmp_path):
    c = ex("cover_split", meta="Operations review, March 2027. Figures are illustrative.")
    prs, notes = build([c], tmp_path, "present")
    shown = " ".join(texts(prs.slides[0]))
    assert "Figures are illustrative." in shown and "One intake form and one owner" in shown and notes == []


def test_source_is_never_shortened_on_screen(tmp_path):
    src = "Process timing study, 120 cases. The 2027 figures are a forecast. Rounded to whole days."
    prs, _ = build([ex("funnel", source=src)], tmp_path, "present")
    assert any(src in t for t in texts(prs.slides[0]))


def test_long_note_and_source_together_are_reported():
    c = ex("funnel", note="N" * 120, source="S" * 130)
    assert any("note and source" in p for p in bl.validate(c, 1))


def test_plain_table_builds_in_both_versions_and_marks_one_column(tmp_path):
    c = ex("plain_table")
    assert bl.validate(c, 1) == [] and bl.validate(modes.to_simple(c, REGISTRY["plain_table"])[0], 1, "present") == []
    for mode in ("read", "present"):
        prs, notes = build([c], tmp_path, mode)
        assert "Central budget" in " ".join(texts(prs.slides[0])) and notes == []


def test_choice_layout_builds_in_both_versions(tmp_path):
    for mode in ("read", "present"):
        prs, notes = build([bl.gallery_slide("separate_or_joined")], tmp_path, mode)
        assert notes == [] and "Recommended" in " ".join(texts(prs.slides[0]))


# ------------------------------------------------------------ assumed figures
ASSUMED = [{"figure": "240", "what": "Suppliers invited in a year"}, {"figure": "131", "what": "Suppliers with complete documents"}]


def test_assumed_figures_need_the_deck_to_say_the_person_asked(tmp_path):
    slide = ex("funnel", assumed=ASSUMED)
    with pytest.raises(SystemExit, match="assumed_figures"):
        bl.build_mode({"slides": [slide]}, tmp_path / "a.pptx", "read")
    assert any("not on the slide" in p for p in bl.assumed_problems(
        {"assumed_figures": True, "slides": [ex("funnel", assumed=[{"figure": "999", "what": "Not shown"}])]}))


def test_assumed_figures_are_marked_on_the_slide_and_listed_once_in_both_versions(tmp_path):
    spec = {"assumed_figures": True, "assumed_appendix": True, "slides": [ex("funnel", assumed=ASSUMED), ex("before_after")]}
    for mode in ("read", "present"):
        out, notes = bl.build_mode(spec, tmp_path / f"{mode}.pptx", mode)
        prs = Presentation(str(out))
        assert notes == []
        assert any("Assumed, not measured: " in t for t in texts(prs.slides[0]))   # the mark names the figures
        assert not any("ssumed, not measured" in t for t in texts(prs.slides[1]))
        last = " ".join(texts(prs.slides[-1]))
        if mode == "read":   # the pre-read lists them in an appendix after its last slide
            assert "2 figures in this deck are assumed" in last and "240" in last and "Suppliers with complete documents" in last
        else:                # the presentation ends on its own last slide; the list is in that slide's notes
            assert len(prs.slides) == 2 and "figures in this deck" not in last
            said = prs.slides[-1].notes_slide.notes_text_frame.text
            assert "Assumed figures in this deck" in said and "240" in said and "Suppliers with complete documents" in said
    assert [r[1] for r in bl.assumed_rows(spec)] == ["240", "131"]


def test_audit_counts_assumed_figures_and_notes_as_open_items(tmp_path):
    import audit_deck
    spec = {"assumed_figures": True, "assumed_appendix": True, "slides": [ex("cover_split"), ex("funnel", assumed=True),
            ex("next_steps", actions=[{"action": "Name the owner", "owner": "[DATA NEEDED: owner]", "due": "15 Apr"},
                                      {"action": "Open the form", "owner": "Pilot lead", "due": "22 Apr"}])]}
    out, _ = bl.build_mode({**SIMPLE, **spec}, tmp_path / "p.pptx", "present")
    rep = audit_deck.audit_pptx(out)
    items = [i["text"] for i in rep["open_items"]]
    assert any("assumed, not measured" in i for i in items)
    assert any("speaker notes" in i and "DATA NEEDED" in i for i in items)       # the action list is spoken on screen
    assert rep["ship_status"].startswith("DRAFT")


def test_audit_does_not_call_a_fitting_ask_an_overflow(tmp_path):
    import audit_deck
    ask = "Approve the second shift at the northern warehouse from 1 March and release the overtime budget for the quarter."
    out, _ = bl.build_mode({"slides": [ex("cover_split"), ex("next_steps", ask=ask)]}, tmp_path / "n.pptx", "read")
    rep = audit_deck.audit_pptx(out)
    assert not [f for s in rep["slides"] for f in s["findings"] if "overflow" in f["tell"]]


# ------------------------------------------------------------------- checks
def test_check_names_present_wording_the_screen_does_not_draw():
    c = ex("option_cards", title="Option B costs 60 thousand less a year than the others")
    c["present"] = {"options": [{**o, "points": ["Saves 60 thousand a year"]} for o in c["options"]]}
    c["present"]["simple"] = True
    probs = bl.present_spec({"slides": [c]})[2]
    assert any("present.options[].points" in p and "not drawn" in p for p in probs)
    del c["present"]["simple"]                      # kept in the pre-read layout, the points are drawn
    assert not any("not drawn" in p for p in bl.present_spec({"slides": [c]})[2])


def test_check_reports_a_title_figure_the_screen_dropped():
    c = ex("numbered_takeaways", title="Four findings, and the last one is worth 480 hours a year")
    c["points"] = [{**p} for p in c["points"]]
    c["points"][-1]["detail"] = "It frees 480 hours a year."
    for p in c["points"]:
        p.pop("number", None), p.pop("number_label", None)
    probs = bl.present_spec({**SIMPLE, "slides": [c]})[2]
    assert any("title quotes 480" in p for p in probs)
    assert not any("title quotes" in p for p in bl.present_spec({"presentation": "same", "slides": [c]})[2])   # kept whole, nothing is dropped
    dated = ex("next_steps", title="We ask for approval by 30 April 2027")
    assert not any("title quotes" in p for p in bl.present_spec({"slides": [dated]})[2])


def test_deck_that_leans_on_one_look_is_reported():
    same = [ex("numbered_takeaways") for _ in range(4)]
    spec = {"slides": [ex("cover_split")] + same + [ex("funnel"), ex("before_after"), ex("chart_callout")]}
    assert any("same look (numbered_takeaways)" in p for p in bl.one_look(spec["slides"], "pre-read"))
    assert any("same look (stage_points)" in p for p in bl.present_spec({**SIMPLE, **spec})[2])
    assert bl.one_look([ex("funnel"), ex("before_after"), ex("roadmap"), ex("chart_callout")], "pre-read") == []


def test_check_command_builds_and_reports(tmp_path):
    spec = {"slides": [ex("scr_summary", columns=[{"label": f"L{i}", "headline": "A headline", "points": ["x"]} for i in range(3)])]}
    f = tmp_path / "s.json"
    f.write_text(json.dumps(spec))
    r = subprocess.run([sys.executable, str(ROOT / "layouts" / "build_layouts.py"), "check", str(f)], capture_output=True, text=True)
    assert r.returncode == 1 and "empty" in r.stdout and "pre-read" in r.stdout


def test_limits_prints_both_capacities():
    out = bl.limits("chart_callout")
    assert "up to 1 items" in out and "1-3 items" in out and "not shown" in out and "simpler screen version" in out
    assert "stage_steps" in bl.limits("roadmap") and "Milestones" in bl.limits("roadmap")
    cat = (ROOT / "layouts" / "CATALOG.md").read_text()
    assert "Simpler screen version" in cat and "`plain_table`" in cat and "`separate_or_joined`" in cat


# ------------------------------------------------- the presentation follows the pre-read
def test_presentation_keeps_the_picture_and_cuts_the_words(tmp_path):
    """Organisation chart, process, chart and action table keep their own layout on screen; the words are fewer and larger."""
    lids = ("org_chart", "chevron_flow", "chart_callout", "next_steps", "roadmap", "funnel", "scr_summary", "numbered_takeaways")
    slides = [bl.gallery_slide(lid) for lid in lids]
    shown, _, problems = bl.present_spec({"slides": slides})
    assert problems == [] and [s["layout"] for s in shown["slides"]] == list(lids)
    assert all("lead" not in s for s in shown["slides"])
    present, notes = build(slides, tmp_path, "present")
    assert notes == [] and len(present.slides) == len(lids)
    sizes = {r.font.size.pt for s in present.slides for sh in s.shapes if sh.has_text_frame
             for p in sh.text_frame.paragraphs for r in p.runs if r.font.size}
    assert min(sizes) == modes.P_CAPTION and {x for x in sizes if x < 30} <= {modes.P_CAPTION, modes.P_BODY, modes.P_HEAD, modes.P_TITLE}
    for slide, src in zip(present.slides, slides):                   # what left the slide is in the speaker notes
        if src.get("lead"):
            assert src["lead"] in slide.notes_slide.notes_text_frame.text


def test_the_pre_read_slide_can_be_kept_whole_on_screen():
    slides = [ex(lid) for lid in ("org_chart", "chevron_flow", "next_steps")]
    shown, _, problems = bl.present_spec({"presentation": "same", "slides": slides})
    assert problems == [] and shown["slides"] == [{k: v for k, v in s.items() if v not in (None, "", [])} for s in slides]


def test_a_kept_slide_too_dense_for_a_room_is_simplified_and_reported():
    wordy = ex("text_points")
    wordy["points"] = [{"head": f"Point {i} has a head of several words", "text": " ".join(["word"] * 40)} for i in range(4)]
    shown, _, said = bl.present_spec({"presentation": "same", "slides": [wordy]})
    assert shown["slides"][0]["layout"] == "stage_points"
    assert any("too dense" in m and "slide 1" in m for m in said)
    kept = bl.present_spec({"presentation": "same", "slides": [{**wordy, "present": {"simple": False}}]})
    assert kept[0]["slides"][0]["layout"] == "text_points" and not any("too dense" in m for m in kept[2])
    calm = ex("text_points")
    assert bl.present_spec({"slides": [calm]})[0]["slides"][0]["layout"] == "text_points"    # never stage_points unless asked
    asked = {**bl.gallery_slide("text_points"), "present": {"simple": True}}
    assert bl.present_spec({"slides": [asked]})[0]["slides"][0]["layout"] == "stage_points"


def test_present_wording_is_checked_against_the_pre_read_capacity():
    c = ex("before_after")
    c["present"] = {"rows": [{**r, "left": "x" * 90} for r in c["rows"]]}
    probs = bl.present_spec({"presentation": "same", "slides": [c]})[2]
    assert any("presentation version" in p and "90 characters, room for 80" in p for p in probs)
    probs = bl.present_spec({"slides": [c]})[2]                      # the default has the screen's own, shorter limit
    assert any("90 characters, room for 40" in p for p in probs)


# ------------------------------------------------------------------- accent
def test_no_layout_adds_an_accent_the_title_did_not_ask_for(tmp_path):
    road = ex("roadmap", title="The plan runs in four phases over nine months")
    flow = ex("chevron_flow", title="A supplier moves through five parts in ten days")
    prs, _ = build([road, flow], tmp_path)
    for slide in prs.slides:
        fills = [sh.fill.fore_color.theme_color for sh in slide.shapes if sh.shape_type == 1 and sh.fill.type == 1
                 and sh.fill.fore_color.type == 2 and sh.fill.fore_color.brightness == 0]
        from pptx.enum.dml import MSO_THEME_COLOR
        assert MSO_THEME_COLOR.ACCENT_1 not in fills
    assert bl.accents(road) == [] and bl.accents(flow) == []
    assert bl.accents(ex("roadmap", title="The pilot phase proves the form before anything else")) == ["Pilot"]


def test_accent_review_names_the_element_and_warns():
    off = ex("chevron_flow", title="A supplier moves through five parts in ten days", highlight=4)
    notes = bl.accent_notes(off, 3)
    assert len(notes) == 1 and '"Approve"' in notes[0] and "slide 3" in notes[0] and "does not point to it" in notes[0]
    assert bl.accent_notes(ex("chevron_flow", title="The approve step is where cases wait", highlight=4), 1) == []
    two = ex("cause_chain")
    two["key_cause"] = two["chain"][0]["cause"]
    assert any("two elements carry the accent" in n for n in bl.accent_notes(two, 1))


def test_a_cause_can_carry_the_accent(tmp_path):
    c = ex("cause_chain")
    c.pop("key_effect")
    c["key_cause"] = c["chain"][2]["cause"]
    prs, notes = build([c], tmp_path)
    box = next(sh for sh in prs.slides[0].shapes if sh.has_text_frame and sh.text_frame.text.startswith(c["key_cause"]))
    from pptx.enum.dml import MSO_THEME_COLOR
    assert box.fill.fore_color.theme_color == MSO_THEME_COLOR.ACCENT_1 and notes == []


def test_status_table_colours_more_words_and_reports_the_rest():
    import build_deck
    f = build_deck._classify_rag_cell
    assert (f("Late"), f("Not started"), f("On track"), f("Not on track"), f("At risk")) == ("bad", "neutral", "good", "bad", "warn")
    assert f("Escalated") is None and f("Escalated", {"bad": ["escalated"]}) == "bad"
    spec = {"columns": [{"label": "Site"}, {"label": "Status", "is_status": True}], "rows": [["North", "Escalated"], ["South", "Late"]]}
    assert build_deck.rag_unread(spec) == ["Escalated"]
    entry = next(e for e in bl.builder_layouts() if e["id"] == "rag_matrix")
    assert entry["example"]["type"] == "rag_matrix" and "status_words" in entry["fields"]


def test_notes_of_a_table_slide_leave_out_how_it_is_drawn():
    entry = next(e for e in bl.builder_layouts() if e["id"] == "rag_matrix")
    notes = modes.notes_for(entry["example"])
    assert "width" not in notes and "1.4" not in notes and "Late" in notes


def test_funnel_bars_stay_in_proportion(tmp_path):
    f = ex("funnel")
    f["stages"] = [{"label": "Ideas raised", "value": 40}, {"label": "Shortlisted", "value": 12},
                   {"label": "Built", "value": 6}, {"label": "Live", "value": 3}]
    f.pop("highlight", None)
    prs, notes = build([f], tmp_path)
    bars = sorted((sh.width for sh in prs.slides[0].shapes if sh.shape_type == 1 and sh.height > 9525 * 60), reverse=True)
    assert len(bars) == 4 and notes == []
    for width, value in zip(bars, (40, 12, 6, 3)):
        assert abs(width / bars[0] - value / 40) < 0.01
    assert {"40", "12", "6", "3"} <= set(texts(prs.slides[0]))       # a thin bar still shows its figure, beside it


def test_accent_on_an_effect_is_reported_when_the_title_is_about_its_cause():
    c = {"layout": "cause_chain", "title": "Returns stall mainly because nobody is paid to clear them",
         "chain": [{"cause": "Clearing returns is in nobody's targets", "effects": ["The return waits until someone complains"]},
                   {"cause": "Stock is counted only at quarter end", "effects": ["Sellable stock sits in the cage"]}],
         "key_effect": "The return waits until someone complains"}
    notes = bl.accent_notes(c, 3)
    assert len(notes) == 1 and "about its cause" in notes[0] and "key_cause" in notes[0]
    c["key_cause"] = c["chain"][0]["cause"]
    del c["key_effect"]
    assert bl.accent_notes(c, 3) == []


def test_small_text_is_set_larger_on_screen(tmp_path):
    prs, _ = build([ex("org_chart"), ex("next_steps")], tmp_path, "present")
    for slide in prs.slides:
        sizes = [r.font.size.pt for sh in slide.shapes if sh.has_text_frame for p in sh.text_frame.paragraphs for r in p.runs if r.font.size]
        assert sizes.count(12) <= 5                       # only the source, the page number and column heads


# ------------------------------------------------- faults a clean-looking deck can carry
def test_audit_blocks_a_body_pasted_onto_a_second_slide(tmp_path):
    a = ex("text_points")
    b = {**a, "title": "Three reviews keep the roll-out on track each quarter"}
    prs_path = tmp_path / "d.pptx"
    bl.build({"slides": [ex("cover_split"), a, b, ex("funnel")]}, prs_path)
    report = audit_deck.audit_pptx(prs_path)
    assert report["ship_status"].startswith("BLOCKED")
    assert any(i["tell"] == "#32 Same body on two slides" for i in report["top_issues"])
    bl.build({"slides": [ex("cover_split"), a, ex("funnel")]}, prs_path)
    assert not any(i["tell"].startswith("#32") for i in audit_deck.audit_pptx(prs_path)["top_issues"])


def test_audit_notes_a_body_that_is_about_something_else_and_a_half_empty_slide(tmp_path):
    odd = ex("text_points", title="Budget cycles differ between Nordic subsidiaries annually")
    thin = ex("plain_table")
    thin["rows"] = thin["rows"][:1]
    out = tmp_path / "d.pptx"
    bl.build({"slides": [ex("cover_split"), odd, thin]}, out, strict=False)
    report = audit_deck.audit_pptx(out)
    tells = {i["tell"] for i in report["top_issues"]}
    assert "#33 Body does not match title" in tells and "#34 Large empty area" in tells and report["score"] < 100


def test_every_point_of_the_brief_must_land_on_a_slide(tmp_path):
    spec = {"slides": [ex("cover_split"), ex("funnel"), ex("next_steps")],
            "brief_points": [{"point": "Where suppliers drop out", "slides": [2]}, {"point": "How often the team reviews", "slides": []},
                             {"point": "What we ask for", "slides": [7]}]}
    probs = bl.brief_problems(spec)
    assert len(probs) == 2 and "How often the team reviews" in probs[0] and "on no slide" in probs[0] and "names slide 7" in probs[1]
    assert any("on no slide" in p for p in bl.check(spec))
    path = tmp_path / "s.json"
    path.write_text(json.dumps(spec))
    run = subprocess.run([sys.executable, str(ROOT / "layouts" / "build_layouts.py"), "coverage", str(path)], capture_output=True, text=True)
    assert run.returncode == 1 and "ON NO SLIDE" in run.stdout and "slide 2: " in run.stdout


def test_content_starts_higher_when_the_title_has_no_subheader(tmp_path):
    """The title stays put on every slide; without a lead the content moves up and uses the height,
    and a lead under a one-line title sits close to it with the content 24 px higher than before."""
    plain = ex("chevron_flow", title="Asking in sequence made onboarding slow")   # a full picture, which starts at the top of the body
    plain.pop("lead", None)
    with_lead = {**plain, "lead": "Three causes, each with what it led to."}
    long = {**plain, "title": "Asking five teams in sequence made supplier onboarding slow and frustrated the suppliers who sent files again"}
    for mode in ("read", "present"):
        prs, notes = build([plain, with_lead, long], tmp_path, mode, presentation="same")
        tops = []
        for slide in prs.slides:
            shapes = sorted((sh for sh in slide.shapes if sh.top is not None), key=lambda sh: sh.top)
            assert round(shapes[0].top / 9525) == 28                      # the title, at the same place
            tops.append(min(round(sh.top / 9525) for sh in shapes if sh.shape_type == 1))
        # no lead; a lead under a one-line title; a two-line title, which is set larger on screen and so ends lower
        assert [v - tops[0] for v in tops] == [0, 24, 32 if mode == "read" else 48]
        assert notes == []


def test_audit_reads_the_sentence_at_the_top_as_the_title_not_the_figure_under_it(tmp_path):
    out = tmp_path / "d.pptx"
    bl.build({"slides": [ex("cover_split"), {k: v for k, v in ex("big_number").items() if k != "lead"},
                         {k: v for k, v in ex("kpi_dashboard").items() if k != "lead"}]}, out)
    report = audit_deck.audit_pptx(out)
    assert not any("Eyebrow" in i["tell"] for i in report["top_issues"])
    assert report["storyline"][1] == ex("big_number")["title"]


def test_chart_slides_start_just_under_the_title_rule(tmp_path):
    """Chart slides from build_deck.py have no lead on these slides, so the exhibit starts 27 px under the rule."""
    import subprocess, sys
    from pathlib import Path
    from pptx import Presentation
    root = Path(__file__).resolve().parents[1]
    out = tmp_path / "d.pptx"
    subprocess.run([sys.executable, str(root / "layouts" / "build_layouts.py"), "both",
                    str(root / "examples" / "q2_delivery_spec.json"), str(out)], check=True, capture_output=True)
    for name in ("d-pre-read.pptx", "d-presentation.pptx"):
        for slide in list(Presentation(str(tmp_path / name)).slides)[1:]:
            tops = sorted(round(sh.top / 9525) for sh in slide.shapes if sh.top is not None)
            assert tops[0] == 28
            # a two-line title on screen is larger, and the exhibit gives it 15 px more room
            assert [t for t in tops if t > 100][0] <= (126 if name == "d-pre-read.pptx" else 142)


def test_table_rows_reach_the_foot_of_the_slide_under_a_title_with_no_lead(tmp_path):
    import json, subprocess, sys
    from pathlib import Path
    from pptx import Presentation
    root = Path(__file__).resolve().parents[1]
    spec = {"title": "Made-up deck", "slides": [
        {"layout": "plain_table", "title": "Four made-up rows fill the slide",
         "columns": ["Item", "Owner"], "rows": [{"cells": c} for c in (["Alpha", "Desk"], ["Beta", "Depot"], ["Gamma", "Desk"], ["Delta", "Depot"])],
         "source": "Made-up example"}]}
    path = tmp_path / "s.json"
    path.write_text(json.dumps(spec))
    out = tmp_path / "d.pptx"
    subprocess.run([sys.executable, str(root / "layouts" / "build_layouts.py"), "build", str(path), str(out), "--loose"],
                   check=True, capture_output=True)
    slide = Presentation(str(out)).slides[-1]
    body = [sh for sh in slide.shapes if sh.top is not None and 100 < sh.top / 9525 < 660]
    assert min(sh.top for sh in body) / 9525 <= 113
    assert max(sh.top + sh.height for sh in body) / 9525 >= 600
