#!/usr/bin/env python3
"""Layout library command line.

  build_layouts.py build spec.json out.pptx   Build a deck from a spec (--mode read, present or both)
  build_layouts.py both spec.json out.pptx    Build the pre-read and the presentation version together:
                                              out-pre-read.pptx and out-presentation.pptx
  build_layouts.py check spec.json            Check content against each layout's capacity, in both versions
  build_layouts.py suggest "question the slide answers" [--items N]
  build_layouts.py gallery out.pptx           One example slide per layout
  build_layouts.py catalog                    Rewrite catalog.json and CATALOG.md
  build_layouts.py theme NAME --accent "#0F5A5E" [--font Arial] [--background "#FFFFFF"]
                                              Add a colour theme from one brand colour

Spec: {"theme": "warm_teal", "slides": [{"layout": "chevron_flow", "title": "...", ...}]}
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import re
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from kit import Deck  # noqa: E402
import library  # noqa: E402
from library import REGISTRY  # noqa: E402
import library_more  # noqa: E402,F401  (registers the added layouts)
import library_extra  # noqa: E402,F401  (registers the seven layouts added last)
import library_frames  # noqa: E402,F401  (registers the seven structure layouts)
import library_present  # noqa: E402,F401  (registers the presentation layouts)
import modes  # noqa: E402
import present_examples  # noqa: E402,F401  (example wording for the presentation version)


def load_custom():
    """Import every layout saved in layouts/custom/ (files starting with _ are skipped)."""
    for f in sorted((HERE / "custom").glob("*.py")):
        if f.name.startswith("_"):
            continue
        spec = importlib.util.spec_from_file_location(f"custom_{f.stem}", f)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)


def builder_layouts() -> list[dict]:
    return json.loads((HERE / "builder_layouts.json").read_text())


# ------------------------------------------------------------- validation
def _chars(where, val, cap, out):
    if cap and val is not None and len(str(val)) > cap:
        out.append(f"{where}: {len(str(val))} characters, room for {cap}. Shorten it or pick a roomier layout.")


def _count(where, items, slot, out):
    lo, hi = slot.get("min_items"), slot.get("max_items")
    if lo and len(items) < lo:
        out.append(f"{where}: {len(items)} items, needs at least {lo}. Pick another layout rather than padding.")
    if hi and len(items) > hi:
        out.append(f"{where}: {len(items)} items, holds at most {hi}. Split the slide or pick another layout.")


def validate(c: dict, n: int = 0, mode: str = "read") -> list[str]:
    """Check one slide against its layout's capacity. In "present" mode the
    slide is checked against the smaller capacity of the projected version."""
    lid = c.get("layout")
    if lid not in REGISTRY:
        return [f"slide {n}: unknown layout '{lid}'. Run 'suggest', or add a custom layout."]
    out: list[str] = []
    slots = REGISTRY[lid]["slots"] if mode == "read" else modes.present_slots(REGISTRY[lid])
    for name, slot in slots.items():
        where, val, kind = f"slide {n} ({lid}) {name}", c.get(name), slot["type"]
        if val in (None, "", []):
            if slot.get("required"):
                out.append(f"{where}: required, but missing.")
            continue
        if kind == "text":
            _chars(where, val, slot.get("max_chars"), out)
        elif kind in ("strings", "numbers"):
            _count(where, val, slot, out)
            for i, v in enumerate(val):
                _chars(f"{where}[{i}]", v, slot.get("item_chars"), out)
        elif kind in ("card", "branch"):
            for k, cap in slot.get("fields", {}).items():
                _chars(f"{where}.{k}", val.get(k), cap, out)
            _count(f"{where}.items", val.get("items") or [], slot, out)
            for i, v in enumerate(val.get("items") or []):
                _chars(f"{where}.items[{i}]", v, slot.get("item_chars"), out)
        elif kind == "row":
            for k, cap in slot.get("fields", {}).items():
                _chars(f"{where}.{k}", val.get(k), cap, out)
        elif kind == "list":
            _count(where, val, slot, out)
            for i, item in enumerate(val):
                for k, cap in slot.get("fields", {}).items():
                    _chars(f"{where}[{i}].{k}", item.get(k), cap, out)
                for k, (mx, cap) in slot.get("sub", {}).items():
                    sub = item.get(k) or []
                    if len(sub) > mx:
                        out.append(f"{where}[{i}].{k}: {len(sub)} items, holds at most {mx}.")
                    for j, v in enumerate(sub):
                        _chars(f"{where}[{i}].{k}[{j}]", v, cap, out)
    if lid == "chart_callout" and len(c.get("categories") or []) != len(c.get("values") or []):
        out.append(f"slide {n} ({lid}): categories and values differ in length.")
    # claim_basis and section are read by the storyline critic and the tracker, not drawn by the layout.
    known = set(REGISTRY[lid]["slots"]) | {"layout", "present", "claim_basis", "section"}
    for k in c:
        if k not in known:
            out.append(f"slide {n} ({lid}): field '{k}' is not used by this layout.")
    if mode == "present":
        out = [p.replace(f"slide {n} (", f"slide {n}, presentation version (") + (" Put shorter wording in the slide's \"present\" block." if "characters" in p else "") for p in out]
    return out


CHART_TALK = ("lead", "footnote", "commentary")   # text on a chart slide that the presenter says instead


def present_spec(spec: dict) -> tuple[dict, list[str], list[str]]:
    """The presentation version of a pre-read spec: the new spec, the speaker
    notes for each of its slides, and anything that needs the author's attention."""
    slides, notes, problems = [], [], []
    for n, c in enumerate(spec["slides"], 1):
        full = modes.notes_for(c)
        if "type" in c:      # chart and table slides from build_deck.py keep their exhibit and lose the side text
            over = c.get("present") or {}
            said: list[str] = []
            if isinstance(over, dict) and over.get("layout") in REGISTRY:
                # The author moved this slide to a library layout for the screen.
                lay = {"title": c.get("title"), "source": c.get("source"), **over}
                made = modes.to_present({k: v for k, v in lay.items() if v not in (None, "")}, REGISTRY[over["layout"]], said)
            elif c["type"] == "exec_summary" and not over and modes.summary_slide(c):
                made = modes.summary_slide(c)
            else:
                made = [{k: v for k, v in {**c, **over}.items() if k != "present" and (k not in CHART_TALK or k in over)}]
            problems += [f"slide {n} {m}" for m in said]
            problems += [p for m in made if "layout" in m for p in validate(m, n, "present")]
        elif c.get("layout") in REGISTRY:
            said: list[str] = []
            made = modes.to_present(c, REGISTRY[c["layout"]], said)
            problems += [f"slide {n} {m}" for m in said]
            problems += [p for m in made for p in validate(m, n, "present")]
        else:
            made = [c]
        problems += modes.same_story(c, made, n)
        slides += made
        notes += [full] + ["(Continued from the previous slide.)\n\n" + full] * (len(made) - 1)
    return {**spec, "slides": slides}, notes, problems


def read_spec(spec: dict) -> dict:
    return {**spec, "slides": [{k: v for k, v in c.items() if k != "present"} for c in spec["slides"]]}


def _finish_present(path: Path, notes: list[str], chart_slides: set[int] = frozenset()):
    """Write the speaker notes. Slides drawn by build_deck.py (chart_slides,
    0-based) are set in reading sizes, so their text is moved to the projected
    sizes here; native charts get projected label sizes on every slide."""
    from pptx import Presentation
    from pptx.oxml.ns import qn
    from pptx.util import Pt
    prs = Presentation(str(path))
    for i, (slide, note) in enumerate(zip(prs.slides, notes)):
        if note:
            slide.notes_slide.notes_text_frame.text = note
        for sh in slide.shapes:
            if getattr(sh, "has_chart", False):
                if sh.chart.font.size is None or sh.chart.font.size < Pt(16):
                    sh.chart.font.size = Pt(16)
                for el in sh.chart._chartSpace.iter(qn("a:defRPr"), qn("a:rPr")):
                    if el.get("sz") and int(el.get("sz")) < 1600:
                        el.set("sz", "1600")
        if i in chart_slides:
            for el in slide._element.iter(qn("a:rPr"), qn("a:endParaRPr"), qn("a:defRPr")):
                if el.get("sz"):
                    el.set("sz", str(int(modes.up(int(el.get("sz")) / 100) * 100)))
        _tighten_title(slide, prs.slide_height)
    prs.save(str(path))


TITLE_LEADING = 0.9   # line spacing of a projected title
TITLE_DROP = 12       # px a projected title sits lower than a reading one


def _tighten_title(slide, slide_h):
    """A title is anchored to the bottom of its box, so a second line grows
    upward. At the projected size two lines at normal spacing reach the top
    edge of the slide. A projected slide has no lead under the title, so the
    title sits 12 px lower there, with tighter lines: two lines then start
    about 38 px from the top edge, and every projected title ends at y = 105."""
    from pptx.enum.text import MSO_ANCHOR
    from pptx.util import Pt
    for sh in slide.shapes:
        if not sh.has_text_frame or sh.text_frame.vertical_anchor != MSO_ANCHOR.BOTTOM or sh.top + sh.height > slide_h * 130 / 720:
            continue
        runs = [r for p in sh.text_frame.paragraphs for r in p.runs]
        if runs and all(r.font.size == Pt(modes.P_TITLE) for r in runs):
            for p in sh.text_frame.paragraphs:
                p.line_spacing = TITLE_LEADING
            sh.top += int(TITLE_DROP * slide_h / 720)


def _build_mixed(spec: dict, out: Path, theme: str | None, spec_dir: Path, present: bool):
    """Decks with chart slides ("type") go through build_deck.py, which reads a spec file."""
    import tempfile
    sys.path.insert(0, str(HERE.parent / "scripts"))
    import build_deck
    import build_layouts as shared   # the copy build_deck.py imports, which may differ from __main__
    fd, name = tempfile.mkstemp(suffix=".json", prefix=".spec-", dir=spec_dir)
    os.close(fd)   # Windows cannot delete a file that still has an open handle
    tmp = Path(name)
    old, old_validate = shared.Deck, shared.validate
    try:
        tmp.write_text(json.dumps(spec, ensure_ascii=False), encoding="utf-8")
        shared.Deck = modes.PresentDeck if present else old
        if present:
            # The projected slides were already checked against the projected capacity
            # (present_spec), and anything too long is reported by name. build_deck.py
            # would check them again against the reading capacity and stop without a deck.
            shared.validate = lambda *a, **k: []
        build_deck.build_from_spec(tmp, out, theme or spec.get("theme") or "white_teal")
    finally:
        shared.Deck, shared.validate = old, old_validate
        tmp.unlink(missing_ok=True)


def build_mode(spec: dict, out: Path, mode: str = "read", strict: bool = True, spec_dir: Path | None = None) -> tuple[Path, list[str]]:
    """Build one version of a deck. mode "read" is the pre-read, "present" the presentation."""
    mixed = any("type" in sl for sl in spec["slides"])
    if mode == "read":
        made, notes, problems = read_spec(spec), None, []
    else:
        made, notes, problems = present_spec(spec)
    if mixed:
        _build_mixed(made, out, spec.get("theme"), spec_dir or Path.cwd(), mode == "present")
        warnings = []
    else:
        out, warnings = build(made, out, strict=strict and mode == "read", deck_class=modes.PresentDeck if mode == "present" else Deck)
    if notes is not None:
        _finish_present(out, notes, {i for i, c in enumerate(made["slides"]) if "type" in c})
    return out, problems + [w for w in warnings if w not in problems]


def both_paths(out: Path) -> tuple[Path, Path]:
    stem = out.with_suffix("")
    return Path(f"{stem}-pre-read.pptx"), Path(f"{stem}-presentation.pptx")


def build_both(spec: dict, out: Path, strict: bool = True, spec_dir: Path | None = None) -> dict:
    """Every brief gets both versions: the pre-read to send and the presentation to show."""
    read_out, present_out = both_paths(Path(out))
    _, read_notes = build_mode(spec, read_out, "read", strict, spec_dir)
    _, present_notes = build_mode(spec, present_out, "present", strict, spec_dir)
    return {"read": (read_out, read_notes), "present": (present_out, present_notes)}


def build(spec: dict, out: Path, strict: bool = True, deck_class=Deck) -> tuple[Path, list[str]]:
    mode = getattr(deck_class, "mode", "read")
    problems = [p for i, c in enumerate(spec["slides"], 1) for p in validate(c, i, mode)]
    if problems and strict:
        raise SystemExit("Content does not fit:\n  " + "\n  ".join(problems))
    d = deck_class(spec.get("theme"))
    for c in spec["slides"]:
        s = d.slide()
        REGISTRY[c["layout"]]["fn"](d, s, c)
    d.save(out)
    return out, problems + d.warnings


def gallery_slide(lid: str) -> dict:
    """A layout's example, with its example wording for the presentation version."""
    e = REGISTRY[lid]
    c = {"layout": lid, **e["example"]}
    if e.get("present_example"):
        c["present"] = e["present_example"]
    return c


# --------------------------------------------------------------- catalog
def public(entry: dict) -> dict:
    return {k: v for k, v in entry.items() if k != "fn"}


def all_entries() -> list[dict]:
    return [public(e) for e in REGISTRY.values()] + builder_layouts()


def write_catalog():
    entries = all_entries()
    (HERE / "catalog.json").write_text(json.dumps(entries, indent=1, ensure_ascii=False) + "\n")
    lines = ["# Layout catalog", "",
             "Generated by `python3 layouts/build_layouts.py catalog`. Do not edit by hand.", "",
             f"{len(entries)} layouts. Engine `layouts` is drawn by `layouts/build_layouts.py`; "
             "engine `build_deck` is drawn by `scripts/build_deck.py` (use `--theme warm_teal` to match).", ""]
    fams: dict[str, list[dict]] = {}
    for e in entries:
        fams.setdefault(e["family"], []).append(e)
    for fam, es in fams.items():
        lines += [f"## {fam}", "", "| Layout | The question it answers | Use when | Not when | Holds | Engine |", "|---|---|---|---|---|---|"]
        for e in es:
            lines.append(f"| `{e['id']}` {e['name']} | {e['answers']} | {e['use_when']} | {e['avoid_when']} | {holds(e)} | {e['engine']} |")
        lines.append("")
    (HERE / "CATALOG.md").write_text("\n".join(lines))
    return len(entries)


def holds(e: dict) -> str:
    if "holds" in e:
        return e["holds"]
    bits = []
    for name, slot in e["slots"].items():
        if slot["type"] in ("list", "strings", "card", "branch") and slot.get("max_items"):
            lo = slot.get("min_items")
            bits.append(f"{name} {lo}-{slot['max_items']}" if lo and lo != slot["max_items"] else f"{name} {'up to ' if not lo else ''}{slot['max_items']}")
    return ", ".join(bits) or "text only"


STOP = set("a an the is are was of to in on for and or what how who which do does did we it this that with by at be as from our us you i".split())


SUMMARY_ASK = re.compile(r"\b(summary|summarise|summarize|one slide|single slide|one page|whole story|overview)\b", re.IGNORECASE)


def words(t: str) -> set[str]:
    return {w.rstrip("s") for w in re.findall(r"[a-z0-9]+", t.lower()) if w not in STOP and len(w) > 1}


def suggest(query: str, items: int | None = None, top: int = 5) -> list[tuple[float, dict]]:
    q = words(query)
    parts = len(re.findall(r"\b(?:what|why|how|who|when|which)\b", query.lower()))
    scored = []
    for e in all_entries():
        score = 3 * len(q & words(e["answers"])) + 2 * len(q & words(e["name"] + " " + e["id"].replace("_", " "))) \
            + len(q & words(e["use_when"])) - len(q & words(e["avoid_when"]))
        # A question with several parts ("what is it, why, and what do you need?") or one that
        # asks for the whole story on a page is a summary, whatever its nouns are
        if e.get("family") == "Summary" and (parts >= 3 or SUMMARY_ASK.search(query)):
            score += 4
        if items and e["engine"] == "layouts":
            caps = [(s.get("min_items") or 1, s["max_items"]) for s in e["slots"].values() if s.get("required") and s.get("max_items")]
            if caps and not any(lo <= items <= hi for lo, hi in caps):
                score -= 3
        if score > 0:
            scored.append((score, e))
    return sorted(scored, key=lambda x: -x[0])[:top]


def add_theme(name: str, accent: str, font: str = "Calibri", background: str = "#FFFFFF") -> dict:
    """Write a full theme to themes.json from one brand colour. Neutrals are
    cool greys with a trace of the accent so panels sit well beside it."""
    from kit import THEMES_PATH, _mix
    a, bg = accent.lstrip("#").upper(), background.lstrip("#").upper()
    if not re.fullmatch(r"[0-9A-F]{6}", a) or not re.fullmatch(r"[0-9A-F]{6}", bg):
        raise SystemExit("Colours must be six-digit hex, for example #0F5A5E.")
    grey = lambda v, t=0.06: "#" + _mix(_mix(v, a, t), bg, 0.0)  # noqa: E731
    theme = {"label": f"{name} (from accent #{a})", "font": font, "bg": "#" + bg,
             "ink": grey("222426"), "muted": grey("62686B"), "rule": grey("D2D6D8"), "track": grey("EEF0F1", 0.03),
             "bar_ctx": grey("A8AEB1"), "bar_total": grey("3D4346"), "accent": "#" + a,
             "card": "#FFFFFF", "panel": "#" + _mix(_mix("F0F1F2", a, 0.03), bg, 0.0),
             "tint": "#" + _mix(a, "FFFFFF", 0.88), "chip": "#" + _mix("F0F1F2", a, 0.03)}
    themes = json.loads(THEMES_PATH.read_text())
    themes[name] = theme
    THEMES_PATH.write_text(json.dumps(themes, indent=2) + "\n")
    return theme


def main():
    load_custom()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build"); b.add_argument("spec"); b.add_argument("out"); b.add_argument("--theme")
    b.add_argument("--loose", action="store_true", help="Build even when content exceeds a layout's capacity")
    b.add_argument("--mode", choices=["read", "present", "both"], default="read",
                   help="read: the pre-read. present: the presentation. both: one file of each")
    bo = sub.add_parser("both"); bo.add_argument("spec"); bo.add_argument("out"); bo.add_argument("--theme")
    bo.add_argument("--loose", action="store_true")
    c = sub.add_parser("check"); c.add_argument("spec")
    g = sub.add_parser("gallery"); g.add_argument("out"); g.add_argument("--theme")
    g.add_argument("--mode", choices=["read", "present"], default="read")
    sub.add_parser("catalog")
    sg = sub.add_parser("suggest"); sg.add_argument("query"); sg.add_argument("--items", type=int)
    th = sub.add_parser("theme"); th.add_argument("name"); th.add_argument("--accent", required=True)
    th.add_argument("--font", default="Calibri"); th.add_argument("--background", default="#FFFFFF")
    a = ap.parse_args()
    if a.cmd == "theme":
        add_theme(a.name, a.accent, a.font, a.background)
        print(f"Added theme '{a.name}' to themes.json. Use it with --theme {a.name}.")
        return
    if a.cmd in ("build", "check", "both"):
        spec = json.loads(Path(a.spec).read_text())
        if a.cmd == "check":
            probs = [p for i, sl in enumerate(spec["slides"], 1) if "type" not in sl for p in validate(sl, i)]
            probs += present_spec(spec)[2]
            print("\n".join(probs) or "All content fits, in the pre-read and in the presentation version.")
            sys.exit(1 if probs else 0)
        if a.theme:
            spec["theme"] = a.theme
        mode = "both" if a.cmd == "both" else a.mode
        spec_dir = Path(a.spec).resolve().parent
        if mode == "both":
            done = build_both(spec, Path(a.out), strict=not a.loose, spec_dir=spec_dir)
        else:
            done = {mode: build_mode(spec, Path(a.out), mode, strict=not a.loose, spec_dir=spec_dir)}
        for m, (out, notes) in done.items():
            print(f"Wrote {out} ({'pre-read' if m == 'read' else 'presentation'})")
            for n in notes:
                print("  check:", n)
    elif a.cmd == "gallery":
        spec = {"theme": a.theme, "slides": [gallery_slide(k) for k in REGISTRY]}
        out, notes = build_mode(spec, Path(a.out), a.mode)
        print(f"Wrote {out} ({len(spec['slides'])} layouts, {'pre-read' if a.mode == 'read' else 'presentation'} version)")
        for n in notes:
            print("  check:", n)
    elif a.cmd == "catalog":
        print(f"Wrote catalog.json and CATALOG.md ({write_catalog()} layouts)")
    elif a.cmd == "suggest":
        hits = suggest(a.query, a.items)
        if not hits:
            print("No layout fits. Compose a new one: copy layouts/custom/_template.py (see references/layout-library.md).")
        for score, e in hits:
            print(f"{e['id']:<20} [{e['engine']}] {e['name']}\n{'':<20} answers: {e['answers']}\n{'':<20} not when: {e['avoid_when']}")
        if hits:
            # The ranking matches words, so it always returns its nearest layouts, fitting or not.
            print("\nThese are the nearest matches by wording, not a verdict. If none of them answers the slide's question, or the "
                  "content would have to be bent to fit, compose a new layout: copy layouts/custom/_template.py "
                  "(see references/layout-library.md, section 2).")


if __name__ == "__main__":
    main()
