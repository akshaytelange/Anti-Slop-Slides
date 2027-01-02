"""Faults found when a real 23-slide deck was built with the skill, each as a general rule.
All content here is made up."""
import copy
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "layouts"))
sys.path.insert(0, str(ROOT / "scripts"))

import build_layouts as bl  # noqa: E402
import draft_checks as dc  # noqa: E402
import design_review as dr  # noqa: E402

READER = {"who": "the clinic director", "knows": "the booking system",
          "asks": [{"question": "How many visits are missed?", "slide": 1}, {"question": "What does it cost?", "open": "not known"},
                   {"question": "What do you need from me?", "open": "nothing yet"}]}


def _spec(tmp_path, slide, **top):
    (tmp_path / "brief.md").write_text("Show the director how many visits were missed last month.")
    return {"brief_file": "brief.md", "reader": READER, "slides": [slide], **top}


def test_a_data_file_gives_figures_without_adding_points_to_cover(tmp_path):
    slide = {"layout": "big_number", "title": "Patients missed 140 visits last month", "number": "140", "context": "visits missed last month"}
    spec = _spec(tmp_path, slide)
    assert any("shows 140" in p for p in bl.check(copy.deepcopy(spec), tmp_path))
    (tmp_path / "extract.csv").write_text("clinic,missed\n" + "\n".join(f"Clinic {i} had a long note about its month.,{n}" for i, n in enumerate((60, 45, 35))) + "\ntotal,140\n")
    spec["data_files"] = ["extract.csv"]
    found = bl.check(copy.deepcopy(spec), tmp_path)
    assert not any("shows 140" in p for p in found)
    assert not any("Clinic 1" in p or "long note" in p for p in found)       # the extract's lines are not points to cover
    spec["data_files"] = ["missing.csv"]
    try:
        bl.check(copy.deepcopy(spec), tmp_path)
        assert False, "a missing data file must stop the check"
    except SystemExit as e:
        assert "data_files" in str(e)


def test_an_unconfirmed_fact_is_shown_with_a_record():
    c = {"layout": "text_points", "title": "The new booking system goes live in July", "points": [{"head": "Go-live in July, to be confirmed"}]}
    assert any("note to the person" in p and "\"unconfirmed\"" in p for p in dc.content_notes(c, 2))
    c["unconfirmed"] = [{"fact": "Go-live in July", "confirm_with": "the supplier"}]
    assert not [p for p in dc.content_notes(c, 2) if "confirm" in p]
    assert not any("not used by this layout" in p for p in bl.validate(c, 2))
    c["unconfirmed"] = [{"fact": "Go-live in August", "confirm_with": "the supplier"}]
    assert any("is not written on the slide" in p for p in dc.content_notes(c, 2))
    c["unconfirmed"] = [{"fact": "Go-live in July"}]
    assert any("confirm_with" in p for p in dc.content_notes(c, 2))
    quiet = {"layout": "text_points", "title": "The new booking system goes live in July", "points": [{"head": "Go-live in July"}],
             "unconfirmed": [{"fact": "Go-live in July", "confirm_with": "the supplier"}]}
    assert any("does not say so" in p for p in dc.content_notes(quiet, 2))
    text = dc.storyline({"slides": [c | {"unconfirmed": [{"fact": "Go-live in July", "confirm_with": "the supplier"}]}]}, None, {})
    assert "Shown as not yet confirmed: Go-live in July (to confirm with the supplier)" in text


def test_the_review_follows_a_slide_that_only_moved(tmp_path):
    path = tmp_path / "review_notes.json"
    entries, _ = dr.merge_notes(path, [("aaa", "One"), ("bbb", "Two"), ("ccc", "Three")])
    for e in entries:
        e["eye_goes_to"], e["findings"] = "the bar on the right", [{"what": "label too small", "fix": "set at 12 pt"}]
        e["findings"][0]["left_because"] = "shared layout"
    path.write_text(json.dumps({"slides": entries}))
    # Slide "One" was removed; "Two" and "Three" moved up and their page numbers changed, so their pictures have new ids.
    same = lambda old, new: (old, new) in {("bbb", "bbb2"), ("ccc", "ccc2")}   # noqa: E731
    entries, changed = dr.merge_notes(path, [("bbb2", "Two"), ("ccc2", "Three")], same)
    assert not changed and [e["slide"] for e in entries] == [1, 2]
    assert all(e["eye_goes_to"] and "earlier" not in e for e in entries) and entries[0]["picture"] == "bbb2"
    # A slide that did change is compared with its own earlier picture, never with the slide that had its number.
    entries, changed = dr.merge_notes(path, [("bbb9", "Two"), ("ccc2", "Three")], same)
    assert len(changed) == 1 and entries[0]["earlier"][0]["picture"] == "bbb"
    # A new slide at a number that another slide had gets a blank entry and no "earlier".
    entries, changed = dr.merge_notes(path, [("zzz", "New"), ("aaa", "One"), ("bbb2", "Two"), ("ccc2", "Three")], same)
    assert not changed and "earlier" not in entries[0] and not entries[0]["eye_goes_to"] and all(e["eye_goes_to"] for e in entries[1:])


def test_custom_layouts_stay_out_of_the_tracked_catalog(tmp_path, monkeypatch):
    src = (ROOT / "layouts" / "custom" / "_template.py").read_text().replace("my_layout", "zz_catalog_test")
    (tmp_path / "custom").mkdir()
    (tmp_path / "custom" / "zz_catalog_test.py").write_text(src)
    (tmp_path / "builder_layouts.json").write_text((ROOT / "layouts" / "builder_layouts.json").read_text())
    monkeypatch.setattr(bl, "HERE", tmp_path)
    try:
        bl.load_custom()
        assert bl.is_custom("zz_catalog_test") and not bl.is_custom("funnel")
        assert any(e["id"] == "zz_catalog_test" for _, e in bl.suggest("short name items first second", top=99)) or "zz_catalog_test" in bl.REGISTRY
        bl.write_catalog()
        assert "zz_catalog_test" not in (tmp_path / "CATALOG.md").read_text()
        assert "zz_catalog_test" not in (tmp_path / "catalog.json").read_text()
        assert (tmp_path / "catalog.json").read_text() == (ROOT / "layouts" / "catalog.json").read_text()
    finally:
        bl.REGISTRY.pop("zz_catalog_test", None)
        sys.modules.pop("custom_zz_catalog_test", None)


def test_opening_agenda_uses_no_accent_and_a_divider_agenda_marks_one_row(tmp_path):
    from pptx import Presentation
    import build_deck
    items = [{"heading": h} for h in ("Where we stand", "What we found", "What we ask for", "Next steps")]
    spec = {"slides": [{"type": "cover", "title": "Sample", "subtitle": "Made up"}, {"type": "agenda", "title": "Agenda", "items": items},
                       {"type": "agenda", "title": "Agenda", "items": items, "current": 2}]}
    (tmp_path / "s.json").write_text(json.dumps(spec))
    build_deck.build_from_spec(tmp_path / "s.json", tmp_path / "s.pptx", "white_teal")
    slides = list(Presentation(str(tmp_path / "s.pptx")).slides)

    def number_colours(slide):
        out = []
        for sh in slide.shapes:
            if sh.has_text_frame and sh.text_frame.text.strip() in {"1", "2", "3", "4"} and 900000 < sh.top < 6000000:
                col = sh.text_frame.paragraphs[0].runs[0].font.color
                out.append(str(col.theme_color) if col.type is not None and "SCHEME" in str(col.type) else str(col.rgb))
        return out
    opening, divider = number_colours(slides[1]), number_colours(slides[2])
    assert len(opening) == 4 and len(set(opening)) == 1                       # no row is singled out
    assert len(divider) == 4 and len(set(divider)) == 2 and divider.count(divider[1]) == 1 and divider[1] not in opening


def test_dashboard_panels_are_sized_to_their_points(tmp_path):
    from pptx import Presentation
    import kit
    c = copy.deepcopy(bl.gallery_slide("kpi_dashboard"))
    for p in c["panels"]:
        p["points"] = p["points"][:2]
    out, _ = bl.build({"slides": [c]}, tmp_path / "k.pptx")
    boxes = sorted((sh for sh in Presentation(str(out)).slides[0].shapes if sh.shape_type == 1 and sh.height > 100 * kit.EMU_PER_PX),
                   key=lambda sh: sh.top)
    tiles, panels = [b for b in boxes if b.top == boxes[0].top], [b for b in boxes if b.top == boxes[-1].top]
    assert tiles[0].height > panels[0].height          # the figures take the room two short points do not need
    c["panels"][0]["points"] = ["A long point that takes the whole line and then some more words to wrap around"] * 4
    out, _ = bl.build({"slides": [c]}, tmp_path / "k2.pptx", strict=False)
    boxes = sorted((sh for sh in Presentation(str(out)).slides[0].shapes if sh.shape_type == 1 and sh.height > 100 * kit.EMU_PER_PX),
                   key=lambda sh: sh.top)
    assert boxes[-1].height > boxes[0].height           # and give it back when the points need it


# ---- four layouts a status deck needs ---------------------------------------------------------
PLANS = ("gantt", "coverage_marks", "progress_to_total", "ranked_bars_long")


def test_plan_layouts_pass_check_and_build_in_both_versions(tmp_path):
    spec = {"layout_sample": True, "slides": [copy.deepcopy(bl.gallery_slide(lid)) for lid in PLANS]}
    assert not [p for p in bl.check(copy.deepcopy(spec)) if "advice" not in p]
    for mode in ("read", "present"):
        out, notes = bl.build_mode(copy.deepcopy(spec), tmp_path / f"{mode}.pptx", mode=mode)
        assert not [n for n in notes if "overflow" in n]


def test_plan_layouts_are_drawn_to_scale(tmp_path):
    from pptx import Presentation
    import kit
    px = lambda v: v / kit.EMU_PER_PX   # noqa: E731
    slides = [copy.deepcopy(bl.gallery_slide(lid)) for lid in PLANS]
    out, _ = bl.build({"slides": slides}, tmp_path / "p.pptx")
    gantt, cover, prog, ranked = Presentation(str(out)).slides
    # Gantt: a task of 8 weeks is twice as long as one of 4
    bars = sorted((sh for sh in gantt.shapes if sh.shape_type == 1 and 20 <= px(sh.height) <= 28 and px(sh.top) > 180), key=lambda sh: sh.top)
    assert abs(px(bars[1].width) / px(bars[0].width) - 2) < 0.05
    # Coverage: one circle an item
    circles = [sh for sh in cover.shapes if sh.shape_type == 1 and abs(px(sh.width) - px(sh.height)) < 1 and px(sh.width) < 30 and px(sh.top) > 160]
    assert len(circles) == sum(g["total"] for g in slides[1]["groups"])
    # Progress: the fill is the share done of a track of one length
    wide = sorted({round(px(sh.width)) for sh in prog.shapes if sh.shape_type == 1 and 20 <= px(sh.height) <= 36})
    assert abs(wide[0] / wide[-1] - 0.2) < 0.02
    # Ranking: highest first, both columns on one scale
    bars = [sh for sh in ranked.shapes if sh.shape_type == 1 and px(sh.height) <= 18 and px(sh.width) > 2]
    assert round(px(max(bars, key=lambda sh: sh.width).width) / px(min(bars, key=lambda sh: sh.width).width), 1) == round(19 / 2, 1)


def test_plan_layouts_refuse_what_cannot_be_drawn():
    g = copy.deepcopy(bl.gallery_slide("gantt"))
    g["rows"][0]["end"] = 40
    assert any("step numbers from 1 to 26" in p for p in bl.validate(g, 1))
    g = copy.deepcopy(bl.gallery_slide("gantt"))
    g.pop("periods")
    assert any("give the time scale" in p for p in bl.validate(g, 1))
    c = copy.deepcopy(bl.gallery_slide("coverage_marks"))
    c["groups"][0]["covered"] = 9
    assert any("covered" in p for p in bl.validate(c, 1))
    p = copy.deepcopy(bl.gallery_slide("progress_to_total"))
    p["items"][0]["total"] = 0
    assert any("total above zero" in q for q in bl.validate(p, 1))
    r = copy.deepcopy(bl.gallery_slide("ranked_bars_long"))
    for it in r["items"][:4]:
        it["highlight"] = True
    assert any("more than three are highlighted" in q for q in bl.validate(r, 1))
    r["items"] = r["items"][:8]
    assert any("needs at least 12" in q for q in bl.validate(r, 1))


def test_gantt_takes_any_time_scale(tmp_path):
    base = copy.deepcopy(bl.gallery_slide("gantt"))
    months = dict(base, periods=[{"name": "2031", "units": 9}, {"name": "2032", "units": 3}],
                  unit_labels=["Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec", "Jan", "Feb", "Mar"], today=4, milestone_label="Go-live")
    plain = dict(base, units=8, today=3, milestone_label="Go-live")
    plain.pop("periods")
    for sl in (months, plain):
        top = 12 if sl is months else 8
        for i, r in enumerate(sl["rows"]):
            r.update(start=min(i + 1, top), end=min(i + 2, top))
            r.pop("group", None) if sl is plain else None
            if "milestone" in r:
                r["milestone"] = r["start"]
        sl["title"] = "Staff training is the only task that cannot slip"
    spec = {"layout_sample": True, "slides": [months, plain]}
    assert not [p for p in bl.check(copy.deepcopy(spec)) if "advice" not in p]
    for mode in ("read", "present"):
        _, notes = bl.build_mode(copy.deepcopy(spec), tmp_path / f"{mode}.pptx", mode=mode)
        assert not [n for n in notes if "overflow" in n]


def test_gantt_explains_a_provisional_bar_in_both_versions(tmp_path):
    from pptx import Presentation
    sl = copy.deepcopy(bl.gallery_slide("gantt"))
    assert any(r.get("provisional") for r in sl["rows"])
    for mode in ("read", "present"):
        out, _ = bl.build_mode({"layout_sample": True, "slides": [copy.deepcopy(sl)]}, tmp_path / f"{mode}.pptx", mode=mode)
        words = " ".join(sh.text_frame.text for sh in Presentation(str(out)).slides[0].shapes if sh.has_text_frame)
        assert "Dates not yet agreed" in words and "Go-live, week 20" in words


def _custom(tmp_path, monkeypatch, edit=lambda s: s):
    src = (ROOT / "layouts" / "custom" / "_template.py").read_text().replace("my_layout", "zz_screen_test")
    (tmp_path / "custom").mkdir(exist_ok=True)
    (tmp_path / "custom" / "zz_screen_test.py").write_text(edit(src))
    with monkeypatch.context() as m:
        m.setattr(bl, "HERE", tmp_path)
        bl.load_custom()


def test_a_custom_layouts_screen_limits_are_explained_and_can_be_set(tmp_path, monkeypatch):
    """The presentation took a share of a custom layout's limits and never said so."""
    import modes
    slide = {"layout": "zz_screen_test", "title": "Two checks hold most of the delay today",
             "items": [{"head": "First", "text": "The contract check waits until the bank details are confirmed by finance"}, {"head": "Second", "text": "Short"}]}
    spec = {"title": "t", "layout_sample": True, "slides": [slide]}
    field = 'fields={"head": 30, "text": 90}'
    try:
        _custom(tmp_path, monkeypatch)
        found = [p for p in bl.check(copy.deepcopy(spec), tmp_path) if "presentation version" in p]
        assert len(found) == 1 and "worked out from the layout's own" in found[0] and "text 90" in found[0] and "screen=" in found[0]
        assert "worked out" in bl.limits("zz_screen_test")
        for says, text, items in (('screen="same"', 90, 4), ('screen={"fields": {"text": 75}, "max_items": 3}', 75, 3)):
            _custom(tmp_path, monkeypatch, lambda s: s.replace(field + ")", field + ", " + says + ")"))
            slot = modes.present_slots(bl.REGISTRY["zz_screen_test"])["items"]
            assert slot["fields"] == {"head": 30, "text": text} and slot["max_items"] == items
            assert not [p for p in bl.check(copy.deepcopy(spec), tmp_path) if "presentation version" in p]
            assert "worked out" not in bl.limits("zz_screen_test")
    finally:
        bl.REGISTRY.pop("zz_screen_test", None)
        sys.modules.pop("custom_zz_screen_test", None)


def test_the_band_of_a_section_slide_is_a_shade_of_the_theme_accent(tmp_path):
    """Recoloured in PowerPoint, everything followed except the band behind the current part."""
    from pptx import Presentation
    agenda = {"type": "agenda", "title": "Agenda", "current": 2, "items": [{"heading": h} for h in ("Where we stand", "What we found", "What we ask for")]}
    bl.build_both({"title": "T", "layout_sample": True, "slides": [agenda, bl.gallery_slide("summary_panel")]}, tmp_path / "d.pptx", strict=False)
    for f in bl.both_paths(tmp_path / "d.pptx"):
        band = next(sh for sh in Presentation(str(f)).slides[0].shapes if sh.shape_type == 1 and sh.width > 9e6 and sh.height > 2e5)
        assert band._element.spPr.find(".//{*}solidFill/{*}schemeClr").get("val") == "accent1"
