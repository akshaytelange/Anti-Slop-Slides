"""Faults found when a smaller model was rerun on the skill: a long list of assumed figures that
pushed the ask off the last slide, a coverage check that trusted the author's own list, a process
step merged to fit the screen, a figure that lost its "over", a tag and tracker on a few slides
only, a footer that said "illustrative" twice, and a chart and a closing slide that did not show
what their titles said. All content here is made up."""
import sys
from pathlib import Path

import pytest
from pptx import Presentation

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "layouts"))
sys.path.insert(0, str(ROOT / "scripts"))

import build_layouts as bl  # noqa: E402
import checks  # noqa: E402
import kit  # noqa: E402

bl.load_custom()


def ex(lid, **over):
    return {"layout": lid, **bl.REGISTRY[lid]["example"], **over}


def texts(slide):
    return [sh.text_frame.text for sh in slide.shapes if sh.has_text_frame and sh.text_frame.text.strip()]


BRIEF = """# Brief: one returns desk
The deck is read alone before the meeting.

## Figures
- 14 repair desks in 5 regions. 9 of the 14 have no named owner.
- Outside fact: over 40% of returned furniture is resold at a loss.
- An option considered and rejected: one national depot (cheap to run but too far from customers).

## Process
Receive (scan at the door) → Inspect (grade it) → Clean (wipe) → Test (function tests) → Release (a supervisor signs) → Monitor (second returns)
"""

FLOW5 = {"layout": "chevron_flow", "title": "Every returned parcel passes the same steps before it is resold", "source": "Desk procedure",
         "steps": [{"name": n, "details": ["One thing happens here", "Then a second thing", "Then a third thing"]}
                   for n in ("Receive", "Inspect", "Clean", "Test and release", "Monitor")]}
FLOW6 = {**FLOW5, "steps": [{"name": n, "details": ["One thing happens here", "Then a second thing", "Then a third thing"]}
                            for n in ("Receive", "Inspect", "Clean", "Test", "Release", "Monitor")]}
TAKEAWAYS = {"layout": "numbered_takeaways", "title": "Returned furniture loses value, and most desks cannot say how much",
             "points": [{"headline": "Over 40% of returned furniture is resold at a loss", "detail": "Trade survey.", "number": "40%", "number_label": "at a loss"},
                        {"headline": "Nine of 14 repair desks have no named owner", "detail": "Five regions.", "number": "9 of 14", "number_label": "no owner"},
                        {"headline": "One national depot was considered and rejected", "detail": "Cheap to run, too far from customers."}],
             "source": "Trade survey"}


# ------------------------------------------------------------ assumed figures
def test_a_figure_repeated_on_three_slides_is_one_line_of_the_list():
    spec = {"assumed_figures": True, "assumed_appendix": True, "slides": [
        ex("big_number", assumed=[{"figure": "1,280", "what": "Staff hours saved a year"}]),
        ex("big_number", assumed=[{"figure": "1,280", "what": "Staff hours saved a year"}, {"figure": "160", "what": "Suppliers a year"}])]}
    assert bl.assumed_figures(spec) == [([1, 2], "1,280", "Staff hours saved a year"), ([2], "160", "Suppliers a year")]
    assert bl._figure_key("Nine of 14") == bl._figure_key("9 of 14")


def test_thirty_assumed_figures_take_three_pre_read_pages_and_the_presentation_still_ends_on_the_ask(tmp_path):
    import audit_deck
    rows = [{"figure": str(100 + i), "what": f"Made-up quantity {i}"} for i in range(30)]
    lines = [f"Item {r['figure']}" for r in rows]
    body = [ex("text_points"), ex("three_pillars"), ex("four_box")]
    for i, sl in enumerate(body):
        sl["note"] = " ".join(lines[i * 10:(i + 1) * 10])[:150]
        sl["assumed"] = [r for r in rows[i * 10:(i + 1) * 10] if r["figure"] in sl["note"]]
    spec = {"assumed_figures": True, "assumed_appendix": True, "slides": [ex("cover_split"), *body, ex("next_steps")]}
    n = len(bl.assumed_figures(spec))
    assert n >= 20
    read, _ = bl.build_mode(spec, tmp_path / "r.pptx", "read")
    show, _ = bl.build_mode(spec, tmp_path / "p.pptx", "present")
    pages = len(Presentation(str(read)).slides) - 5
    assert pages == -(-n // bl.ASSUMED_PER_SLIDE) and pages <= 3
    last = " ".join(texts(Presentation(str(show)).slides[-1]))
    assert "Decision needed" in last and "figures in this deck" not in last
    rep = audit_deck.audit_pptx(read)
    tells = [f["tell"] for s in rep["slides"] for f in s["findings"]] + [f["tell"] for f in rep.get("deck_findings", [])]
    assert not [t for t in tells if "Same body" in t or "Closing lacks" in t or "Long title" in t]


def test_the_footer_says_illustrative_once(tmp_path):
    assert kit.without_assumed_echo("Internal desk inventory, 2026. Illustrative figures, not yet measured.") == "Internal desk inventory, 2026."
    assert kit.without_assumed_echo("Desk inventory, 2026 (illustrative figures).") == "Desk inventory, 2026."
    assert kit.without_assumed_echo("Our own experience. An assumption, not a survey finding.") == "Our own experience. An assumption, not a survey finding."
    spec = {"assumed_figures": True, "assumed_appendix": True, "slides": [ex("big_number", assumed=True, source="Timing study. Figures are internal and illustrative.")]}
    out, _ = bl.build_mode(spec, tmp_path / "f.pptx", "read")
    foot = " ".join(texts(Presentation(str(out)).slides[0]))
    assert foot.lower().count("illustrative") == 1 and "Timing study" in foot


# ------------------------------------------------------------ tag and tracker
def test_a_deck_with_library_slides_has_no_tag_or_tracker_and_every_title_starts_at_one_place(tmp_path, capsys):
    chart = {"type": "chart_table", "section": "Today", "title": "North has the most desks, four of the 14 in the five regions",
             "chart_heading": "Desks by region", "bars": [{"label": "North", "value": 4}, {"label": "South", "value": 3}, {"label": "East", "value": 7}],
             "source": "Desk inventory"}
    spec = {"sticker": "Preliminary", "sections": ["Today", "Next"], "slides": [ex("cover_split"), chart, ex("big_number")]}
    out, _ = bl.build_mode(spec, tmp_path / "m.pptx", "read", spec_dir=tmp_path)
    assert "tag and the section tracker are left out" in capsys.readouterr().out
    prs = Presentation(str(out))
    assert not any(t in ("Preliminary",) or "Today   |" in t for s in prs.slides for t in texts(s))
    tops = {min(sh.top for sh in s.shapes if sh.has_text_frame and sh.text_frame.text.strip()) for s in list(prs.slides)[1:]}
    assert len(tops) == 1


# ------------------------------------------------------------ what the slides say
def test_a_figure_that_lost_its_qualifier_is_named():
    notes = checks.qualifier_notes(TAKEAWAYS, 3)
    assert len(notes) == 1 and "Over 40%" in notes[0]
    fixed = {**TAKEAWAYS, "points": [{**TAKEAWAYS["points"][0], "number": "Over 40%"}, *TAKEAWAYS["points"][1:]]}
    assert checks.qualifier_notes(fixed, 3) == []
    # the same number without a qualifier elsewhere on the slide is another claim and is left alone
    other = {"layout": "numbered_takeaways", "title": "t", "points": [{"headline": "40% of firms are scaling", "number": "40%"}]}
    assert checks.qualifier_notes(other, 1) == []


def test_a_chart_must_show_the_figure_its_title_states():
    chart = {"type": "chart_table", "title": "Each region runs its own repair desk, and nine of 14 have no owner",
             "chart_heading": "Repair desks by region, 14 in total",
             "bars": [{"label": r, "value": v} for r, v in (("North", 4), ("South", 3), ("East", 3), ("West", 2), ("Centre", 2))]}
    notes = checks.title_proof_notes(chart, 2)
    assert len(notes) == 1 and "9" in notes[0] and "big_number" in notes[0]
    assert checks.title_proof_notes({**chart, "title": "North runs four of the 14 repair desks, the most of any region"}, 2) == []
    assert checks.title_proof_notes(ex("chart_callout"), 1) == []
    assert checks.title_proof_notes(ex("big_number"), 1) == []


def test_three_actions_with_one_owner_and_one_date_are_one_decision():
    acts = [{"action": a, "owner": "Operations director", "due": "31 Mar 2027"} for a in ("One shared desk", "A budget", "One shared log")]
    old = {"type": "decision_ask", "title": "We ask you to approve three things by 31 March 2027", "actions": acts}
    notes = checks.ask_notes(old, 5, library_deck=True)
    assert any("parts of one" in n for n in notes) and any("next_steps" in n for n in notes)
    assert checks.ask_notes(old, 5, library_deck=False)[1:] == []       # a chart-only deck keeps its own closing slide
    assert checks.ask_notes(ex("next_steps"), 5, library_deck=True) == []
    assert checks.ask_notes({**old, "criteria": [{"heading": "h", "text": "t"}], "actions": acts[:2]}, 5, True) == []


# ------------------------------------------------------------ the brief against the deck
def test_coverage_reads_the_brief_and_not_only_the_authors_list():
    deck = {"slides": [ex("cover_split"), FLOW5, {**TAKEAWAYS, "points": TAKEAWAYS["points"][:2]}],
            "brief_points": [{"point": "How a returned parcel is handled", "slides": [2]}]}
    assert bl.brief_problems(deck) == []                                  # the author's own list passes
    probs, _ = checks.brief_text_problems(deck, BRIEF)
    assert any("national depot" in p for p in probs)                      # the rejected option is on no slide
    assert any("6 steps" in p and "Test and release" in p for p in probs)  # two steps were merged
    assert any("over 40%" in p for p in probs)                            # the qualifier was dropped
    assert any("read alone" in p for p in probs)                          # an instruction, to be listed as such

    good = {"slides": [ex("cover_split"), FLOW6, {**TAKEAWAYS, "points": [{**TAKEAWAYS["points"][0], "number": "Over 40%"}, *TAKEAWAYS["points"][1:]]}],
            "brief_not_on_slides": ["The deck is read alone before the meeting."]}
    probs, _ = checks.brief_text_problems(good, BRIEF)
    assert probs == []


def test_a_brief_point_must_name_a_slide_that_says_something_about_it():
    deck = {"slides": [ex("cover_split"), FLOW6], "brief_points": [{"point": "Funding rule and budget", "slides": [2]}]}
    assert any("shares no word" in p for p in bl.brief_problems(deck))
    deck["brief_points"] = [{"point": "How a returned parcel is handled", "slides": [2]}]
    assert bl.brief_problems(deck) == []


def test_check_reads_the_brief_file_named_in_the_spec(tmp_path):
    (tmp_path / "brief.md").write_text(BRIEF, encoding="utf-8")
    deck = {"brief_file": "brief.md", "versions": "pre-read", "slides": [ex("cover_split"), FLOW5, TAKEAWAYS]}
    found = bl.check(deck, tmp_path)
    assert any("6 steps" in p for p in found) and any("Over 40%" in p for p in found)
    assert not any("presentation version" in p for p in found)            # only the pre-read was asked for


def test_pre_read_only_builds_one_file(tmp_path):
    done = bl.build_both({"versions": "pre-read", "slides": [ex("cover_split"), FLOW6]}, tmp_path / "d.pptx")
    assert list(done) == ["read"] and not (tmp_path / "d-presentation.pptx").exists()


def test_six_steps_split_on_screen_is_reported_as_a_note_and_fills_the_slide(tmp_path):
    found = bl.check({"slides": [FLOW6]}, tmp_path)
    split = [p for p in found if "do not fit one presentation slide" in p]
    assert split and all(p.endswith(bl.INFO) for p in split)
    assert not any("is empty" in p for p in found)


def test_a_full_date_and_an_open_owner_fit_the_closing_slide_on_screen():
    acts = [{"action": "Name the desk lead", "owner": "[DATA NEEDED: owner]", "due": "30 Apr 2027"},
            {"action": "Open the shared log", "owner": "Operations director", "due": "31 May 2027"}]
    assert bl.validate(ex("next_steps", actions=acts), 1, "present") == []


def test_feedback_to_the_maker_is_not_a_point_of_the_brief():
    brief = ("The portal went live on 8 March and 64 of 90 buyers are trained.\n"
             "I liked slide 18 in version 1 because it looked natural. Please remove the bullet points.\n"
             "Finance must confirm the budget of 12 lakh by April.\n"
             "You have mentioned a date column, so maybe that date column adds specificity.")
    items = checks.brief_items(brief)
    assert len(items) == 2 and items[0].startswith("The portal") and items[1].startswith("Finance")
