"""Every deck is built twice from one spec: a pre-read and a presentation."""
import json
import sys
from pathlib import Path

import pytest
from pptx import Presentation

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "layouts"))

import build_layouts as bl  # noqa: E402
import modes  # noqa: E402
from library import REGISTRY  # noqa: E402

import audit_deck  # noqa: E402
import design_review  # noqa: E402


def sizes(path):
    out = set()
    for slide in Presentation(str(path)).slides:
        for sh in design_review.walk(slide.shapes):
            if sh.has_text_frame:
                out |= {r.font.size.pt for p in sh.text_frame.paragraphs for r in p.runs if r.font.size}
    return out


SIMPLE = {"presentation": "simple"}   # the whole deck in the simpler screen layouts


@pytest.mark.parametrize("lid", sorted(REGISTRY))
def test_presentation_version_of_every_layout_fits(lid, tmp_path):
    """By default the presentation keeps the slide's own picture and cuts the words inside it."""
    spec = {"slides": [bl.gallery_slide(lid)]}
    made, notes, problems = bl.present_spec(spec)
    assert problems == [] and {m["layout"] for m in made["slides"]} == {lid}
    out, warnings = bl.build_mode(spec, tmp_path / "p.pptx", "present")
    assert warnings == []
    prs = Presentation(str(out))
    assert min(sizes(out)) >= modes.P_CAPTION          # nothing smaller than the projected source line
    assert not {10, 12.5, 15} & sizes(out)             # no reading sizes left
    assert prs.slides[0].notes_slide.notes_text_frame.text.strip() or lid in ("section_divider",)


@pytest.mark.parametrize("lid", sorted(REGISTRY))
def test_same_slide_on_screen_keeps_every_word(lid):
    """A deck may ask for the pre-read slides whole: "presentation": "same"."""
    slide = {"layout": lid, **REGISTRY[lid]["example"]}
    made, _, _ = bl.present_spec({"presentation": "same", "slides": [slide]})
    assert made["slides"] == [{k: v for k, v in slide.items() if v not in (None, "", [])}]


@pytest.mark.parametrize("lid", sorted(REGISTRY))
def test_simple_screen_version_of_every_layout_fits(lid, tmp_path):
    """The simpler screen layouts stay available: asked for across a deck, they build clean."""
    spec = {**SIMPLE, "slides": [bl.gallery_slide(lid)]}
    assert bl.present_spec(spec)[2] == []
    out, warnings = bl.build_mode(spec, tmp_path / "p.pptx", "present")
    assert warnings == []


def test_presentation_holds_less_and_keeps_the_rest_in_the_notes(tmp_path):
    slide = bl.gallery_slide("numbered_takeaways")
    made = modes.to_simple(slide, REGISTRY["numbered_takeaways"])[0]
    assert made["layout"] == "stage_points" and made["title"] == slide["title"] and "lead" not in made
    assert all("detail" not in p and "text" not in p for p in made["points"])
    out, _ = bl.build_mode({"slides": [slide]}, tmp_path / "p.pptx", "present")
    notes = Presentation(str(out)).slides[0].notes_slide.notes_text_frame.text
    assert slide["points"][0]["detail"] in notes and slide["source"] in notes


@pytest.mark.parametrize("lid, stage", [("one_page_case", "from_to"), ("big_number", "stage_number"), ("chevron_flow", "stage_steps"),
                                        ("roadmap", "stage_steps"), ("next_steps", "stage_statement"), ("quote_evidence", "stage_quote"),
                                        ("three_pillars", "stage_points"), ("option_cards", "stage_points")])
def test_presentation_has_its_own_composition(lid, stage):
    made = modes.to_simple(bl.gallery_slide(lid), REGISTRY[lid])
    assert {m["layout"] for m in made} == {stage}


def test_the_decision_slide_shows_only_the_decision():
    made = modes.to_simple(bl.gallery_slide("next_steps"), REGISTRY["next_steps"])[0]
    assert "actions" not in made and made["statement"].startswith("Approve")


def test_a_long_list_is_split_into_two_presentation_slides():
    slide = {"layout": "numbered_takeaways", "title": "Five points make the case for the roll-out",
             "points": [{"headline": f"Point number {i}"} for i in range(1, 6)]}
    made, notes, problems = bl.present_spec({**SIMPLE, "slides": [slide]})
    assert [len(m["points"]) for m in made["slides"]] == [3, 2] and problems == []
    assert all(m["title"] == slide["title"] for m in made["slides"])
    assert [m["part"] for m in made["slides"]] == ["1 of 2", "2 of 2"]
    assert len(bl.present_spec({"slides": [slide]})[0]["slides"]) == 1      # by default the pre-read slide stays whole


def test_the_author_can_choose_the_presentation_layout():
    slide = {**bl.gallery_slide("big_number"), "present": {"layout": "big_number"}}
    assert modes.to_simple(slide, REGISTRY["big_number"])[0]["layout"] == "big_number"


def test_present_block_replaces_fields_and_can_split_a_slide():
    slide = {"layout": "text_points", "title": "A full-sentence title for the slide",
             "points": [{"head": f"Point {i}", "text": "Detail."} for i in range(6)],
             "present": [{"points": [{"head": "Point 0"}, {"head": "Point 1"}]}, {"points": [{"head": "Point 2"}, {"head": "Point 3"}]}]}
    made, notes, problems = bl.present_spec({"slides": [slide]})
    assert len(made["slides"]) == 2 and problems == []
    assert all(m["title"] == slide["title"] for m in made["slides"])
    assert notes[1].startswith("(Continued")


def test_text_is_never_cut_mid_sentence():
    assert modes.first_sentence("Short first sentence. A much longer second sentence follows here.", 30) == "Short first sentence"
    long = "One sentence that is longer than the room there is for it"
    assert modes.first_sentence(long, 20) == long     # left whole, and reported by check


def test_a_number_only_in_the_presentation_is_reported():
    slide = {"layout": "big_number", **REGISTRY["big_number"]["example"], "present": {"number": "1,300"}}
    _, _, problems = bl.present_spec({"slides": [slide]})
    assert any("1300" in p and "same numbers" in p for p in problems)


def test_both_writes_two_files_that_pass_the_checks(tmp_path):
    spec = json.loads((ROOT / "examples" / "two_versions_spec.json").read_text())
    done = bl.build_both(spec, tmp_path / "deck.pptx", spec_dir=ROOT / "examples")
    read, present = done["read"][0], done["present"][0]
    assert read.name == "deck-pre-read.pptx" and present.name == "deck-presentation.pptx"
    assert done["present"][1] == []
    for path in (read, present):
        report = audit_deck.audit_pptx(path)
        assert report["gate_counts"]["FLOOR"] == 0 and report["gate_counts"]["REFLEX"] == 0
    below_display = lambda p: {s for s in sizes(p) if s < 30}  # noqa: E731
    assert below_display(present) <= {modes.P_CAPTION, modes.P_BODY, modes.P_HEAD, modes.P_TITLE}
    assert max(below_display(read)) <= 24
    titles = lambda p: [min((sh for sh in s.shapes if sh.has_text_frame and sh.text_frame.text), key=lambda sh: sh.top).text_frame.text  # noqa: E731
                        for s in Presentation(str(p)).slides][1:]
    assert set(titles(present)) == set(titles(read))   # the same claims; a split slide repeats its title


def test_pre_read_ignores_the_present_block(tmp_path):
    slide = {**bl.gallery_slide("chevron_flow")}
    assert "present" in slide and bl.validate(slide, 1) == []
    out, notes = bl.build_mode({"slides": [slide]}, tmp_path / "r.pptx", "read")
    assert notes == [] and "Supplier fills one online form" in "".join(
        sh.text_frame.text for sh in Presentation(str(out)).slides[0].shapes if sh.has_text_frame)


@pytest.mark.parametrize("lid", ["marimekko", "share_bars", "tornado", "scatter_bubble", "heat_table", "issue_tree"])
def test_suggest_finds_the_added_layouts(lid):
    assert bl.suggest(REGISTRY[lid]["answers"])[0][1]["id"] == lid


NEW = ["column_line", "histogram", "range_bars", "flow_bands", "venn", "tile_map", "team"]


def _one(lid, tmp_path, mode="read", **change):
    out, problems = bl.build_mode({"slides": [{"layout": lid, **REGISTRY[lid]["example"], **change}]}, tmp_path / f"{lid}.pptx", mode)
    assert problems == []
    return Presentation(str(out)).slides[0]


@pytest.mark.parametrize("lid", NEW)
def test_suggest_finds_the_second_set_of_added_layouts(lid):
    assert bl.suggest(REGISTRY[lid]["answers"])[0][1]["id"] == lid


@pytest.mark.parametrize("mode", ["read", "present"])
def test_the_added_layouts_pass_the_audit_gates(mode, tmp_path):
    slides = [{"layout": lid, **REGISTRY[lid]["example"]} for lid in NEW]
    out, problems = bl.build_mode({"slides": slides}, tmp_path / "new.pptx", mode)
    assert problems == []
    report = audit_deck.audit_pptx(out)
    assert report["gate_counts"]["FLOOR"] == 0 and report["gate_counts"]["REFLEX"] == 0


def test_column_line_is_one_native_chart_with_a_scale_for_each_series(tmp_path):
    slide = _one("column_line", tmp_path)
    charts = [sh.chart for sh in slide.shapes if sh.has_chart]
    assert len(charts) == 1
    xml = charts[0]._chartSpace.xml
    assert xml.count("<c:barChart>") == 1 and xml.count("<c:lineChart>") == 1 and xml.count("<c:valAx>") == 2
    assert "<c:legend>" not in xml


def test_column_line_refuses_series_of_different_length(tmp_path):
    with pytest.raises(ValueError, match="must match"):
        _one("column_line", tmp_path, line=[1, 2, 3])


def test_histogram_counts_the_raw_values_and_states_the_marked_share(tmp_path):
    slide = _one("histogram", tmp_path)
    chart = next(sh.chart for sh in slide.shapes if sh.has_chart)
    assert list(chart.plots[0].series[0].values) == [6, 12, 12, 5, 3, 2]
    assert "25%" in [sh.text_frame.text for sh in slide.shapes if sh.has_text_frame]


def test_team_without_photos_shows_initials_and_no_missing_image_mark(tmp_path):
    slide = _one("team", tmp_path)
    words = [sh.text_frame.text for sh in slide.shapes if sh.has_text_frame]
    assert "PO" in words and not any("IMAGE NEEDED" in w for w in words)


def test_flow_bands_refuses_more_than_five_destinations(tmp_path):
    flows = [{"from": "A", "to": f"T{i}", "value": 1} for i in range(6)]
    with pytest.raises(ValueError, match="at most five"):
        _one("flow_bands", tmp_path, flows=flows, highlight="T0")


FRAMES = ["org_chart", "hub_spoke", "journey_map", "waffle", "nine_box", "strategy_house", "value_chain"]


@pytest.mark.parametrize("lid", FRAMES)
def test_suggest_finds_the_structure_layouts(lid):
    assert bl.suggest(REGISTRY[lid]["answers"])[0][1]["id"] == lid


@pytest.mark.parametrize("mode", ["read", "present"])
def test_the_structure_layouts_pass_the_audit_gates_and_the_exact_design_rules(mode, tmp_path):
    slides = [bl.gallery_slide(lid) for lid in FRAMES]
    out, problems = bl.build_mode({"slides": slides}, tmp_path / "frames.pptx", mode)
    assert problems == []
    report = audit_deck.audit_pptx(out)
    assert report["gate_counts"]["FLOOR"] == 0 and report["gate_counts"]["REFLEX"] == 0


def test_journey_map_marks_the_lowest_touchpoint_and_refuses_a_bad_score(tmp_path):
    slide = _one("journey_map", tmp_path)
    assert "Repeat request" in "".join(sh.text_frame.text for sh in slide.shapes if sh.has_text_frame)
    bad = [dict(t, score=9) if i == 0 else t for i, t in enumerate(REGISTRY["journey_map"]["example"]["touchpoints"])]
    with pytest.raises(ValueError):
        _one("journey_map", tmp_path, touchpoints=bad)


def test_hub_spoke_takes_four_five_or_six_parts(tmp_path):
    parts = REGISTRY["hub_spoke"]["example"]["parts"]
    extra = [{"name": "Contract", "text": "Standard terms accepted"}, {"name": "System access", "text": "Granted last"}]
    for n in (4, 5, 6):
        _one("hub_spoke", tmp_path, parts=(parts + extra)[:n])


def test_nine_box_refuses_a_crowded_cell(tmp_path):
    items = [{"name": f"Unit {i}", "x": 3, "y": 3} for i in range(5)]
    with pytest.raises(ValueError):
        _one("nine_box", tmp_path, items=items)


def test_org_chart_presentation_shows_the_teams_and_fills_the_slide(tmp_path):
    """On screen each report is one card down to the foot of the slide with its teams inside:
    the teams are not dropped and the lower half is not left blank."""
    out, notes = bl.build_mode({"slides": [bl.gallery_slide("org_chart")]}, tmp_path / "o.pptx", "present")
    slide = Presentation(str(out)).slides[0]
    shown = "".join(sh.text_frame.text for sh in slide.shapes if sh.has_text_frame)
    assert "Audit team" in shown and "Audit team" in slide.notes_slide.notes_text_frame.text
    assert max(sh.top + sh.height for sh in slide.shapes if sh.shape_type == 1) >= 660 * 9525
    assert notes == []


def test_a_two_line_title_keeps_a_top_margin_on_the_projected_slide(tmp_path):
    long = "Onboarding has no single owner, because four teams report to four different heads"
    slides = [{**bl.gallery_slide(lid), "title": long} for lid in ("org_chart", "hub_spoke", "chart_callout")]
    out, _ = bl.build_mode({"slides": slides}, tmp_path / "t.pptx", "present")
    for slide in Presentation(str(out)).slides:
        title = max((sh for sh in slide.shapes if sh.has_text_frame and sh.text_frame.text == long), key=lambda sh: sh.width)
        import kit
        assert title.text_frame.paragraphs[0].line_spacing == kit.TITLE_LEADING
        assert design_review.title_text_top(title, 24) == kit.TITLE_TOP >= design_review.TOP_MARGIN
    read, _ = bl.build_mode({"slides": slides}, tmp_path / "r.pptx", "read")
    tops = {round(sh.top / 9525) for path in (out, read) for s in Presentation(str(path)).slides
            for sh in s.shapes if sh.has_text_frame and sh.text_frame.text == long and sh.width > 9525 * 1000}
    assert tops == {kit.TITLE_TOP}                         # the same start in both versions


EXAMPLE_SPECS = sorted((ROOT / "examples").glob("*_spec.json"))


@pytest.mark.parametrize("path", EXAMPLE_SPECS, ids=lambda p: p.name)
def test_every_example_spec_builds_in_both_versions(path, tmp_path):
    spec = json.loads(path.read_text(encoding="utf-8"))
    done = bl.build_both(spec, tmp_path / "ex.pptx", spec_dir=path.parent)
    for mode, (out, notes) in done.items():
        assert notes == [], f"{path.name}, {mode}: {notes}"
        assert len(Presentation(str(out)).slides) >= len(spec["slides"])


def test_a_label_too_long_for_the_screen_is_named_and_the_deck_is_still_written(tmp_path):
    """Also in a deck that mixes chart slides and layouts, which is built by build_deck.py."""
    spec = json.loads((ROOT / "examples" / "layout_library_spec.json").read_text(encoding="utf-8"))
    number = next(sl for sl in spec["slides"] if sl.get("layout") == "big_number")
    number["present"]["working"][1]["label"] = "Staff hours per supplier, before"     # 32 characters, room for 30
    spec["presentation"] = "simple"
    assert any("type" in sl for sl in spec["slides"])
    done = bl.build_both(spec, tmp_path / "long.pptx", spec_dir=tmp_path)
    out, notes = done["present"]
    assert out.exists() and len(Presentation(str(out)).slides) >= len(spec["slides"])
    assert len(notes) == 1 and "working[1].label: 32 characters, room for 30" in notes[0] and '"present" block' in notes[0]


SUMMARY = {"type": "exec_summary", "title": "Start packaging and swatches now, then build the room-fit checker",
           "items": [{"question": "How big is the problem?", "headline": "Returns reached 15.0% of orders and cost £2.57m.",
                      "detail": "27,900 returns at £92 each. The budget assumes 12%; in 2024 the rate was 11.2%.",
                      "number": "£2.57m", "number_label": "cost of returns"},
                     {"question": "What causes it?", "headline": "Damage, fit and colour cause 71% of returns.",
                      "detail": "Arrived damaged 29%, does not fit the room or doorway 24%, colour not as shown 18%.",
                      "number": "71%", "number_label": "of returns"},
                     {"question": "What do we do first?", "headline": "Packaging and swatches remove about 3,950 returns.",
                      "detail": "They cost £165k a year. The return rate falls from 15.0% to about 12.9%.",
                      "number": "£363k", "number_label": "a year, estimate"},
                     {"question": "What waits, and why?", "headline": "The room-fit checker follows in autumn.",
                      "detail": "Its effect is not yet estimated. The head of stores expects complaints about charging."}],
           "ask": "Approve £165k a year and £210k one-off.", "source": "Placeholder data"}


def _overlaps(slide):
    """Pairs of text boxes on a slide whose text areas run into each other."""
    boxes = [sh for sh in slide.shapes if sh.has_text_frame and sh.text_frame.text.strip() and sh.width and sh.height]
    hit = []
    for i, a in enumerate(boxes):
        for b in boxes[i + 1:]:
            if (a.left < b.left + b.width and b.left < a.left + a.width and a.top < b.top + b.height and b.top < a.top + a.height
                    and not (a.width * a.height > 4 * b.width * b.height or b.width * b.height > 4 * a.width * a.height)):
                hit.append((a.text_frame.text[:30], b.text_frame.text[:30]))
    return hit


def test_the_summary_slide_has_a_screen_version_of_its_own(tmp_path):
    """The read ledger, enlarged, ran its rows into each other. On screen it is the claims, large."""
    spec = {"slides": [{"type": "cover", "title": "Cutting product returns"}, SUMMARY]}
    kept = bl.present_spec(spec)[0]["slides"][1]
    assert kept["type"] == "exec_summary"                  # by default the ledger stays, in larger type
    out, problems = bl.build_mode(spec, tmp_path / "k.pptx", "present")
    assert problems == [] and _overlaps(Presentation(out).slides[1]) == []
    spec = {**SIMPLE, **spec}
    shown, notes, problems = bl.present_spec(spec)
    summary = shown["slides"][1]
    assert summary["layout"] == "stage_points" and len(summary["points"]) == 4
    assert [p.get("number") for p in summary["points"]][:3] == ["£2.57m", "71%", "£363k"]     # figures keep their units
    assert "Approve £165k a year" in notes[1] and "27,900 returns" in notes[1]                 # what left the screen is spoken
    assert problems == []
    out, problems = bl.build_mode(spec, tmp_path / "s.pptx", "present")
    assert problems == [] and _overlaps(Presentation(out).slides[1]) == []


def test_a_long_summary_and_an_authors_choice(tmp_path):
    six = {**SUMMARY, "items": SUMMARY["items"] + [{"headline": "Fifth claim"}, {"headline": "Sixth claim"}]}
    shown, _, _ = bl.present_spec({**SIMPLE, "slides": [six]})
    assert [len(s["points"]) for s in shown["slides"]] == [3, 3]
    own = {**SUMMARY, "present": {"layout": "stage_statement", "statement": "Start packaging and swatches now."}}
    shown, _, problems = bl.present_spec({"slides": [own]})
    assert shown["slides"][0]["layout"] == "stage_statement" and problems == []
    kept = {**SUMMARY, "present": {"items": SUMMARY["items"][:2]}}     # shorter rows by hand: the ledger stays
    assert bl.present_spec({"slides": [kept]})[0]["slides"][0]["type"] == "exec_summary"


def test_a_heat_table_is_not_read_as_stat_tiles(tmp_path):
    out, _ = bl.build({"slides": [{"layout": "heat_table", **REGISTRY["heat_table"]["example"]}]}, tmp_path / "h.pptx")
    # The first slide is the table itself here, so it must not be skipped as a cover.
    report = audit_deck.audit_pptx(out, first_slide_is_cover=False)
    assert "#28 Dashboard" not in json.dumps(report, default=str)
