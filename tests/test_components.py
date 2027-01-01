"""Components: two or three drawings combined on one slide, and the rules that keep a composed
slide honest. Also the faults found when a real deck was built: the band under a one-line title
in a deck that mixes slide types, and a deck of look-alike slides. All content is made up."""
import copy
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "layouts"))
sys.path.insert(0, str(ROOT / "scripts"))

import build_layouts as bl  # noqa: E402
import checks  # noqa: E402
import components  # noqa: E402
import kit  # noqa: E402

SAMPLE = json.loads((Path(__file__).parent / "components_sample.json").read_text())


def composed(i=1):
    return copy.deepcopy(SAMPLE["slides"][i])


def test_three_compositions_pass_check_and_draw_in_both_versions(tmp_path):
    from pptx import Presentation
    assert not [p for p in bl.check(copy.deepcopy(SAMPLE)) if "advice" not in p]
    for mode in ("read", "present"):
        out, notes = bl.build_mode(copy.deepcopy(SAMPLE), tmp_path / f"{mode}.pptx", mode=mode)
        assert not [n for n in notes if "overflow" in n]
        slides = Presentation(str(out)).slides
        texts = [[sh.text_frame.text for sh in s.shapes if sh.has_text_frame] for s in slides]
        assert "50 a month" in texts[1] and "Monthly clinic review" in texts[2] and "Test at two clinics" in texts[3]
        for s in list(slides)[1:]:      # every component stays inside the slide's body area
            for sh in s.shapes:
                assert sh.left >= 0 and sh.left + sh.width <= (kit.X1 + 2) * kit.EMU_PER_PX


def test_the_main_component_takes_most_of_the_slide():
    d = kit.Deck()
    for c in SAMPLE["slides"][1:]:
        rects = components.areas(d, c, kit.X0, 112, kit.X1, kit.BODY_Y1)
        sizes = [w * h for _, _, w, h in rects]
        assert sizes[0] == max(sizes) and sizes[0] > 1.5 * max(sizes[1:])


def test_a_component_must_prove_part_of_the_title():
    c = composed()
    c["components"][1]["proves"] = "Staff like the new booking screens very much"
    assert any("names nothing that is in the title" in p for p in bl.validate(c, 1))
    c = composed()
    del c["components"][0]["proves"]
    assert any("proves: required" in p for p in bl.validate(c, 1))
    c = composed()
    c["components"][1]["proves"] = c["components"][0]["proves"]
    assert any("prove the same thing" in p for p in bl.validate(c, 1))


def test_places_count_and_repeats_are_checked():
    c = composed()
    c["components"].reverse()                  # a callout cannot be the main component
    assert any("a callout can only be" in p for p in bl.validate(c, 1))
    c = composed()
    c["components"].append(copy.deepcopy(c["components"][0]))
    assert any("takes 2 components" in p for p in bl.validate(c, 1))
    c = composed(3)
    c["components"][2] = {**copy.deepcopy(c["components"][0]), "proves": "Of 1,200 patients texted, 700 confirmed again"}
    assert any("same component twice" in p or "can only be" in p for p in bl.validate(c, 1))
    c = composed()
    c["arrangement"] = "grid"
    assert any("arrangement: one of" in p for p in bl.validate(c, 1))
    c = composed()
    c["components"][0]["bars"][1]["value"] = "140"
    assert any("numeric" in p for p in bl.validate(c, 1))
    c = composed()
    c["components"][0]["colour"] = "red"
    assert any("not used by this component" in p for p in bl.validate(c, 1))


def test_the_funnel_template_is_named_when_its_parts_are_composed():
    f = bl.gallery_slide("funnel_and_forecast")
    c = {"layout": "composed", "title": f["title"], "arrangement": "side_over_row", "components": [
        {"component": "funnel", "proves": "This year's pass rate was 40%", "stages": f["stages"]},
        {"component": "callout", "proves": "70 lakh next year needs about 175 lakh found", **f["next"]},
        {"component": "pipeline_row", "proves": "Where this year's 40% stands", "steps": f["steps"]}]}
    assert any("is the layout funnel_and_forecast" in p for p in bl.validate(c, 1))


def test_suggest_offers_the_funnel_template_only_for_its_scenario():
    ids = lambda q: [e["id"] for _, e in bl.suggest(q, top=8)]   # noqa: E731
    assert "funnel_and_forecast" in ids("what passed each filter and what does the pass rate imply for next year")
    assert "funnel_and_forecast" not in ids("how many leads passed each stage of the funnel")
    assert "composed" in ids("where does each clinic stand, and what meeting moves the rest")


def test_screen_version_keeps_the_drawings_and_drops_spoken_lines():
    spec, _, problems = bl.present_spec(copy.deepcopy(SAMPLE))
    assert not problems
    funnel = spec["slides"][3]["components"][0]
    assert all("sub" not in t for t in funnel["stages"]) and len(funnel["stages"]) == 3


def test_components_command_lists_every_component():
    text = components.listing()
    assert all(name in text for name in components.COMPONENTS) and all(a in text for a in components.ARRANGEMENTS)
    assert set(components.DRAW) == set(components.COMPONENTS)


# ---- the band under a one-line title, in a deck that mixes slide types ------------------------
def _first_content_top(slide) -> float:
    tops = [sh.top / kit.EMU_PER_PX for sh in slide.shapes if sh.top / kit.EMU_PER_PX > 80 and sh.top / kit.EMU_PER_PX < 600]
    return min(tops)


def test_mixed_deck_starts_content_where_a_layout_only_deck_does(tmp_path):
    from pptx import Presentation
    body = []
    for lid in ("next_steps", "compare_rows", "funnel"):
        c = copy.deepcopy(bl.gallery_slide(lid))
        c.pop("lead", None), c.pop("present", None)
        c["title"] = "A short title on one line"
        body.append(c)
    tops = {}
    for name, first in (("mixed", {"type": "cover", "title": "Sample deck", "subtitle": "Made-up content"}),
                        ("layouts", {"layout": "cover_hero", "title": "Sample deck", "subtitle": "Made-up content"})):
        spec = {"layout_sample": True, "slides": [first] + copy.deepcopy(body)}
        out, _ = bl.build_mode(spec, tmp_path / f"{name}.pptx", strict=False, spec_dir=tmp_path)
        tops[name] = [round(_first_content_top(s)) for s in list(Presentation(str(out)).slides)[1:]]
    assert tops["mixed"] == tops["layouts"]
    assert all(t <= bl.BODY_TOP_ONE_LINE + 2 for t in tops["mixed"])


def test_custom_layouts_are_registered_for_the_higher_start(tmp_path, monkeypatch):
    src = (ROOT / "layouts" / "custom" / "_template.py").read_text().replace("my_layout", "zz_test_layout")
    custom = tmp_path / "custom"
    custom.mkdir()
    (custom / "zz_test_layout.py").write_text(src)
    monkeypatch.setattr(bl, "HERE", tmp_path)
    try:
        bl.load_custom()
        assert "custom_zz_test_layout" in sys.modules
        with bl.body_from(112):
            assert sys.modules["custom_zz_test_layout"].BODY_Y0 == 112
    finally:
        bl.REGISTRY.pop("zz_test_layout", None)
        sys.modules.pop("custom_zz_test_layout", None)


def test_review_has_a_fixed_limit_for_the_gap():
    import design_review as dr
    assert 60 <= dr.GAP_MAX <= 72


# ---- a deck of look-alike slides -------------------------------------------------------------
def _deck(layouts):
    return {"slides": [{"layout": "cover_hero"}] + [{"layout": lid, "title": f"Slide {i}"} for i, lid in enumerate(layouts)]}


def test_three_look_alike_slides_in_a_row_fail():
    found = checks.variety_notes(_deck(["compare_rows", "plain_table", "heat_table", "funnel"]))
    assert len(found) == 1 and "3 in a row drawn as rows and tables" in found[0]
    assert not checks.variety_notes(_deck(["compare_rows", "funnel", "plain_table", "chart_callout"]))
    spec = _deck(["compare_rows"] * 3)
    spec["similar_slides_ok"] = "Three regions, the same table for each, as the reader asked"
    assert not checks.variety_notes(spec)


def test_one_look_on_more_than_a_third_of_the_deck_fails():
    mix = ["compare_rows", "funnel", "plain_table", "big_number", "heat_table", "roadmap", "compare_rows", "waffle"]
    found = checks.variety_notes(_deck(mix))
    assert len(found) == 1 and "4 of 8 content slides" in found[0]
    assert not checks.variety_notes(_deck(["compare_rows", "funnel", "plain_table", "big_number", "chart_callout", "roadmap", "waffle"]))
