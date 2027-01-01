"""General-purpose, JSON-driven Anti-Slop consulting deck builder.

Supports 25 flat, zero-shadow layouts and swappable themes from ../themes.json:
  cover, exec_summary, chart_table, dual_ranked, hero_metric,
  comparison_table, timeline, decision_ask, waterfall, line_chart,
  matrix_2x2, rag_matrix, grouped_column, stacked_column,
  dumbbell, bullet, diverging_bar, harvey_matrix, swimlane, driver_tree, agenda, raci, line_panels, time_matrix,
  diagram (a diagram-design export placed in the standard page)

Usage:
    python build_deck.py spec.json --out deck.pptx --theme neutral_slate
    python build_deck.py spec.json --out deck.pptx --template firm_master.pptx --clear-template-slides
"""

from __future__ import annotations

import argparse
import datetime
import json
import math
import re
import sys
from pathlib import Path
from typing import Any

from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION, XL_MARKER_STYLE, XL_TICK_MARK
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.dml import MSO_FILL
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.oxml.xmlchemy import OxmlElement
from pptx.util import Emu, Inches, Pt

if __package__:
    from . import time_series, chart_layout
else:
    import time_series, chart_layout

SCRIPT_DIR = Path(__file__).resolve().parent
THEMES_PATH = SCRIPT_DIR.parent / "themes.json"

SLIDE_W = Inches(13.333)
SLIDE_H = Inches(7.5)
M_LEFT = Inches(0.65)
M_RIGHT = Inches(0.65)
CONTENT_W = SLIDE_W - M_LEFT - M_RIGHT

# The title, the source line and the page number stand in the boxes the layout library draws them in
# (layouts/kit.py: header and footer, in pixels on a 1280 x 720 page), so a deck that mixes chart or agenda
# slides with library slides shows each of them at one place on every slide. tests/test_hand_edit_lessons.py
# holds the two files to the same numbers.
_PX = 9525
CHROME_X, CHROME_W = Emu(62 * _PX), Emu(1156 * _PX)
FOOTER_BOX = (Emu(62 * _PX), Emu(680 * _PX), Emu((1156 - 80) * _PX), Emu(28 * _PX))
PAGE_NUM_BOX = (Emu((1218 - 60) * _PX), Emu(684 * _PX), Emu(60 * _PX), Emu(16 * _PX))

SZ_COVER = Pt(36)
SZ_TITLE = Pt(24)
SZ_HEADER = Pt(15)
SZ_BODY = Pt(12.5)
SZ_FOOTER = Pt(10)
SZ_HERO = Pt(80)


def set_core_properties(prs, title: str = "", author: str = "") -> None:
    """Replace python-pptx template defaults (e.g. last modified by 'Steve Canny', 2013 dates)."""
    now = datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None, microsecond=0)
    cp = prs.core_properties
    cp.author = author or "Anti-Slop Slides"
    cp.last_modified_by = author or "Anti-Slop Slides"
    cp.title = title
    cp.created = now
    cp.modified = now
    cp.revision = 1


def hex_to_rgb(h: str) -> RGBColor:
    h = h.lstrip("#")
    return RGBColor(int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def load_theme(name: str) -> dict[str, Any]:
    themes = json.loads(THEMES_PATH.read_text(encoding="utf-8"))
    if name not in themes:
        raise ValueError(f"Unknown theme '{name}'. Available: {', '.join(themes.keys())}")
    raw = themes[name]
    return {
        "font": raw["font"],
        "bg": hex_to_rgb(raw["bg"]),
        "ink": hex_to_rgb(raw["ink"]),
        "muted": hex_to_rgb(raw["muted"]),
        "rule": hex_to_rgb(raw["rule"]),
        "track": hex_to_rgb(raw["track"]),
        "bar_ctx": hex_to_rgb(raw["bar_ctx"]),
        # Dark fill for totals and boxes that carry white text; light bar_ctx is for context bars.
        "bar_total": hex_to_rgb(raw.get("bar_total", raw["ink"])),
        "accent": hex_to_rgb(raw["accent"]),
    }


def sort_bar_rows(rows: list[tuple[str, float, str]], spec: dict[str, Any]) -> list[tuple[str, float, str]]:
    """Largest first, unless the spec says "sort": false (e.g. time periods).

    Rows whose label starts with "Other" stay at the bottom, as is conventional.
    """
    if spec.get("sort", True) is False:
        return rows
    main = [r for r in rows if not str(r[0]).strip().lower().startswith("other")]
    rest = [r for r in rows if str(r[0]).strip().lower().startswith("other")]
    return sorted(main, key=lambda r: -r[1]) + rest


def format_value(val: float, spec: dict[str, Any], decimals: int, signed: bool = False) -> str:
    """Format a chart label with the spec's optional prefix/suffix, e.g. -$3.0M."""
    prefix = str(spec.get("prefix", ""))
    suffix = str(spec.get("suffix", ""))
    sign = "-" if val < 0 else ("+" if signed and val > 0 else "")
    return f"{sign}{prefix}{abs(val):,.{decimals}f}{suffix}"


def label_decimals(values: list[float], spec: dict[str, Any]) -> int:
    """One decimal count for every label on a chart: the spec's, else the most any value needs (max 1)."""
    if "decimals" in spec:
        return int(spec["decimals"])
    return 1 if any(abs(v - round(v)) > 1e-6 for v in values) else 0


def disable_shadow(shape) -> None:
    shape.shadow.inherit = False
    el = shape._element
    # Kill Office/LibreOffice theme-inherited shadow reference (<p:style><a:effectRef idx="2">)
    style = el.find(qn("p:style"))
    if style is not None:
        eff_ref = style.find(qn("a:effectRef"))
        if eff_ref is not None:
            eff_ref.set("idx", "0")
    spPr = el.find(qn("p:spPr"))
    if spPr is None:
        return
    effectLst = spPr.find(qn("a:effectLst"))
    if effectLst is not None:
        spPr.remove(effectLst)
    spPr.append(OxmlElement("a:effectLst"))


def set_bg(slide, color: RGBColor) -> None:
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = color


def add_rect(slide, x, y, w, h, fill_color: RGBColor):
    sh = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, x, y, w, h)
    sh.fill.solid()
    sh.fill.fore_color.rgb = fill_color
    sh.line.fill.background()
    disable_shadow(sh)
    return sh


def add_rule(slide, x, y, w, color: RGBColor, height_pt: float = 0.75):
    return add_rect(slide, x, y, w, Pt(height_pt), fill_color=color)


def add_text(
    slide,
    theme: dict[str, Any],
    x,
    y,
    w,
    h,
    text: str,
    size=SZ_BODY,
    color: RGBColor | None = None,
    bold: bool = False,
    align=PP_ALIGN.LEFT,
    valign=MSO_ANCHOR.TOP,
    line_spacing: float = 1.18,
    accent_phrases: list[str] | None = None,
):
    """`accent_phrases` are words in the text that name the highlighted data.
    They take the accent colour, so the sentence and the mark read as one."""
    tb = slide.shapes.add_textbox(x, y, w, h)
    disable_shadow(tb)
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = valign
    tf.margin_left = Inches(0)
    tf.margin_right = Inches(0)
    tf.margin_top = Inches(0)
    tf.margin_bottom = Inches(0)
    lines = text.splitlines() if text else [""]
    for i, line_txt in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.line_spacing = line_spacing
        pieces = [(line_txt, False)]
        if accent_phrases:
            pattern = "|".join(r"(?<!\w)" + re.escape(ph) + r"(?!\w)" for ph in sorted(accent_phrases, key=len, reverse=True))
            pieces, pos = [], 0
            for m in re.finditer(pattern, line_txt):
                pieces += [(line_txt[pos:m.start()], False), (m.group(0), True)]
                pos = m.end()
            pieces.append((line_txt[pos:], False))
            pieces = [pc for pc in pieces if pc[0]] or [("", False)]
        for piece, focal in pieces:
            r = p.add_run()
            r.text = piece
            r.font.name = theme["font"]
            r.font.size = size
            r.font.bold = bold
            r.font.color.rgb = theme["accent"] if focal else color if color is not None else theme["ink"]
    return tb


def focus_phrases(spec: dict[str, Any] | None, text: str) -> list[str]:
    """Names of the highlighted data that also appear in `text` (the title).

    Sources: `title_accent` (a phrase or list, or false to switch this off), the
    highlighted series, bars, rows or categories, and a `highlight` label. Only
    whole-word matches count, so a title that does not name the focus stays plain."""
    if not spec or spec.get("title_accent") is False:
        return []
    found: list[str] = []
    given = spec.get("title_accent")
    if given:
        found += [given] if isinstance(given, str) else list(given)
    hi = spec.get("highlight")
    if isinstance(hi, str):
        found.append(hi)
    elif isinstance(hi, list):
        found += [h for h in hi if isinstance(h, str)]
    for side in ("left", "right"):
        if isinstance(spec.get(side), dict) and isinstance(spec[side].get("highlight"), str):
            found.append(spec[side]["highlight"])
    for key in ("series", "bars", "rows", "categories", "steps", "points"):
        for item in spec.get(key) or []:
            if isinstance(item, dict) and item.get("highlight") is True:
                name = item.get("name") or item.get("label")
                if name:
                    found.append(str(name).replace("\n", " "))
    out = []
    for ph in found:
        if ph and ph not in out and re.search(r"(?<!\w)" + re.escape(ph) + r"(?!\w)", text):
            out.append(ph)
    return out


def lighter(rgb: RGBColor, amount: float) -> RGBColor:
    """A lighter step of a colour, the same way PowerPoint makes "Lighter 40%".
    The step is remembered so the saved file can point it at the theme colour."""
    import colorsys
    h, l, sat = colorsys.rgb_to_hls(rgb[0] / 255.0, rgb[1] / 255.0, rgb[2] / 255.0)
    # Half the saturation as well, so a light step is calm and not a second bright colour
    r, g, b = colorsys.hls_to_rgb(h, l * (1 - amount) + amount, sat * 0.5)
    out = RGBColor(int(round(r * 255)), int(round(g * 255)), int(round(b * 255)))
    _LIGHTER[str(out)] = (str(rgb), amount)
    return out


_LIGHTER: dict[str, tuple[str, float]] = {}
# Set to False to keep fixed colour codes in the file (used by tests that read colours back).
LINK_THEME = True


def link_lighter_steps(prs, theme: dict[str, Any]) -> None:
    """Point lighter steps of the accent at the theme accent, so the Colors
    dropdown in PowerPoint recolours them together with the accent itself."""
    accent = str(theme["accent"])
    for slide in prs.slides:
        for el in slide._element.iter(qn("a:srgbClr")):
            base, amount = _LIGHTER.get((el.get("val") or "").upper(), (None, 0))
            if base != accent:
                continue
            el.tag = qn("a:schemeClr")
            el.set("val", "accent1")
            for tag, val in (("a:satMod", 0.5), ("a:lumMod", 1 - amount), ("a:lumOff", amount)):
                child = OxmlElement(tag)
                child.set("val", str(int(round(val * 100000))))
                el.append(child)


def add_line(slide, x1, y1, x2, y2, color: RGBColor, width_pt: float = 0.75, dashed: bool = False):
    """Add a flat straight connector line (optionally dashed) with no shadow."""
    from pptx.enum.shapes import MSO_CONNECTOR

    conn = slide.shapes.add_connector(
        MSO_CONNECTOR.STRAIGHT,
        int(round(x1)),
        int(round(y1)),
        int(round(x2)),
        int(round(y2)),
    )
    conn.line.color.rgb = color
    conn.line.width = Pt(width_pt)
    if dashed:
        ln = conn._element.find(qn("p:spPr")).find(qn("a:ln"))
        if ln is not None:
            prst = OxmlElement("a:prstDash")
            prst.set("val", "dash")
            ln.append(prst)
    disable_shadow(conn)
    return conn


def _estimate_lines(text: str, box_w_in: float, font_pt: float, em: float = 0.54) -> int:
    """Rough glyph-width estimate for wrapped line count at typical sans-serif metrics."""
    if not text:
        return 1
    # Average character width ~0.52em for Calibri/Arial; bold ~0.56em -> 0.54em is the conservative default
    chars_per_line = max(1, int((box_w_in * 72.0) / (font_pt * em)))
    total = 0
    for para in text.splitlines() or [""]:
        words = para.split()
        if not words:
            continue
        cur = len(words[0])
        lines = 1
        for w in words[1:]:
            if cur + 1 + len(w) <= chars_per_line:
                cur += 1 + len(w)
            else:
                lines += 1
                cur = len(w)
        total += lines
    return max(1, total)


TITLE_RULE_Y = Inches(1.02)
BODY_TOP = TITLE_RULE_Y + Inches(0.28)  # every layout's content starts here (see lift_body)
CONTENT_BOTTOM = Inches(6.98)  # everything between the title rule and this line is the exhibit area

# Per-slide page furniture, set by build_from_spec before each renderer runs.
# furniture: True when a tracker or sticker sits in the top margin row, so the
# title box starts just below that row (titles keep the full width).
_PAGE: dict[str, Any] = {"furniture": False}
FURNITURE_Y = Inches(0.10)


# Advance widths of the bold title faces in thousandths of an em, for the characters in
# _WIDTH_CHARS. Stored here so a title gets the same size on every machine, with or without
# the font. Read from the metric-compatible open fonts (Carlito Bold, Liberation Sans Bold).
_WIDTH_CHARS = "".join(map(chr, range(32, 127))) + "–—‘’“”•…€£₹×→≥≤°"
_BOLD_WIDTHS = {
    family: dict(zip(_WIDTH_CHARS, map(int, widths.split())))
    for family, widths in {
        "calibri": (
            "226 326 438 498 507 729 705 233 312 312 498 498 258 306 267 430 507 507 507 507 507 507 507 507 507 "
            "507 276 276 498 498 498 463 898 606 561 529 630 488 459 637 631 267 331 547 423 874 659 676 532 686 "
            "563 473 495 653 591 906 551 520 478 325 430 325 498 498 300 494 537 418 537 503 316 474 537 246 255 "
            "480 246 813 537 538 537 537 355 399 347 537 473 745 459 474 397 344 475 344 498 498 905 258 258 435 "
            "435 498 711 507 507 507 498 905 498 498 342 "
        ),
        "arial": (
            "278 333 474 556 556 889 722 238 333 333 389 584 278 333 278 278 556 556 556 556 556 556 556 556 556 "
            "556 333 333 584 584 584 611 975 722 722 722 722 667 611 778 722 278 556 722 611 833 722 778 667 778 "
            "722 667 611 722 667 944 667 667 611 333 278 333 584 556 333 556 611 556 611 556 333 611 611 278 278 "
            "556 278 889 611 611 611 611 389 556 333 611 556 778 556 556 500 389 280 389 584 556 1000 278 278 500 "
            "500 350 1000 556 556 600 584 1000 549 549 400 "
        ),
    }.items()
}


def _title_lines(title: str, family: str, width_in: float, size_pt: float = 24.0) -> int:
    """Lines a bold title wraps to: from stored letter widths when known, else estimated."""
    widths = _BOLD_WIDTHS.get(family.lower())
    if widths is None:
        return _estimate_lines(title, width_in, size_pt, em=0.46)
    limit = width_in * 72.0 * 0.97  # small allowance for renderer differences
    total = 0
    for para in title.splitlines() or [""]:
        line, lines = "", 1
        for word in para.split():
            trial = (line + " " + word).strip()
            if line and sum(widths.get(c, 600) for c in trial) / 1000 * size_pt > limit:
                lines, line = lines + 1, word
            else:
                line = trial
        total += lines
    return max(1, total)


# Slide types whose marks are placed by the data or by the number of items: bars to a scale, points on two axes, boxes
# spread over the width. Tables and text layouts are not in this list.
DATA_DRAWN = {"chart_table", "dual_ranked", "waterfall", "line_chart", "line_panels", "grouped_column", "stacked_column", "dumbbell",
              "bullet", "diverging_bar"}


def add_chrome(slide, theme: dict[str, Any], title: str, footer: str, page_num: int) -> None:
    """Fixed title band: the rule sits at the same height on every slide, and every title
    starts at the same height.

    The title is anchored to the top of its box (28 px from the top edge, the same start the
    layout library uses), so a second line grows downward toward the rule and the first line
    never moves from slide to slide. A title that needs three lines drops to 18 pt. When the
    slide carries a tracker or sticker in the top margin, the title box starts below that row
    and a two-line title takes 20 pt (18 pt for three).
    """
    set_bg(slide, theme["bg"])
    furniture = _PAGE.get("furniture")
    title_top = Inches(0.32) if furniture else Inches(28 / 96)
    logo = _PAGE.get("logo")
    # With a logo the title's box ends a clear gap before it, as on the library slides (kit.title_width).
    title_w = CHROME_W - (Emu((math.ceil(logo["w"]) + 24) * _PX) if logo else 0)
    lines = _title_lines(title, theme["font"], title_w / 914400.0)
    # Under a tracker row a two-line title steps down to 20 pt so it clears the row
    size = SZ_TITLE if lines == 1 or (lines == 2 and not furniture) else Pt(18 if lines > 2 else 20)
    add_text(slide, theme, CHROME_X, title_top, title_w, TITLE_RULE_Y - Inches(0.06) - title_top, title,
             size=size, bold=True, valign=MSO_ANCHOR.TOP, line_spacing=1.04,
             accent_phrases=focus_phrases(_PAGE.get("spec"), title))
    add_rule(slide, M_LEFT, TITLE_RULE_Y, CONTENT_W, theme["ink"], height_pt=1.25)
    if footer and str(footer).strip() and not re.match(r"\s*sources?\b", str(footer), re.I):
        footer = "Source: " + str(footer).strip()      # as the layout slides write it, so every slide names its source the same way
    if logo:
        slide.shapes.add_picture(logo["path"], Emu(int(logo["x"] * _PX)), Emu(int(logo["y"] * _PX)), Emu(int(logo["w"] * _PX)),
                                 Emu(int(logo["h"] * _PX))).name = "logo"
    if (_PAGE.get("deck") or {}).get("source_lines") is False:
        footer = ""      # the person chose a deck without source lines
    add_text(slide, theme, *FOOTER_BOX, footer, size=SZ_FOOTER, color=theme["muted"])
    add_text(slide, theme, *PAGE_NUM_BOX, str(page_num), size=SZ_FOOTER, color=theme["muted"], align=PP_ALIGN.RIGHT)


# ---------------------------------------------------------------------------
# Page furniture: lead-in line, tracker, sticker, footnote (all optional)
# ---------------------------------------------------------------------------

def _text_width_in(text: str, font_pt: float, em: float = 0.52) -> float:
    return len(text) * font_pt * em / 72.0


def _has_furniture(slide_spec: dict[str, Any], deck: dict[str, Any]) -> bool:
    return bool((deck.get("sections") and slide_spec.get("section")) or slide_spec.get("sticker", deck.get("sticker")))


def _move_content(slide, old_top: int, new_top: int, old_bottom: int, new_bottom: int) -> None:
    """Map the exhibit area [old_top, old_bottom] linearly onto [new_top, new_bottom].

    Used to make room for a lead-in line or a footnote without editing every layout.
    Shapes outside the area (title band, footer) do not move.
    """
    span_old = max(old_bottom - old_top, 1)
    span_new = new_bottom - new_top

    def m(y: float) -> int:
        return int(round(new_top + (y - old_top) * span_new / span_old))

    for sh in slide.shapes:
        top = sh.top
        if top is None or top < old_top or top >= old_bottom:
            continue
        bottom = top + sh.height
        fixed = _keeps_height(sh)
        if fixed:
            # Same size, moved by the point it is aligned on, so labels stay level with their marks
            at = {"top": 0.0, "middle": 0.5, "bottom": 1.0}[fixed]
            sh.top = int(round(m(top + at * sh.height) - at * sh.height))
            continue
        # Drawn data and rules: both ends move, so a bar still reaches the value it is drawn for
        sh.top = m(top)
        sh.height = max(1, m(min(bottom, old_bottom)) + max(0, bottom - old_bottom) - sh.top)


def _snap_gaps(slide) -> None:
    """After the content was stretched or squeezed: the space between stacked boxes back onto the 8 px grid.

    A layout draws its boxes with gaps that are whole steps of 8 px. Moving the content to make room for a lead,
    a footnote or a short page scales those gaps too, and 16 px becomes 18. Boxes of one column (same left edge,
    same width) each give or take at most 4 px of height, so the gap under each is a whole step again. Boxes in
    neighbouring columns with the same top and height get the same change, so rows stay level."""
    step = Inches(1) // 12                                  # 8 px
    cols: dict[tuple[int, int], list] = {}
    for sh in slide.shapes:
        if (sh.shape_type == 1 and sh.top is not None and sh.height > Inches(0.25)
                and sh.width > Inches(0.42) and TITLE_RULE_Y < sh.top < CONTENT_BOTTOM):
            cols.setdefault((round(sh.left / 9525), round(sh.width / 9525)), []).append(sh)
    for col in cols.values():
        col.sort(key=lambda s: s.top)
        last = None                                         # (height before, change) of the box above
        for a, b in zip(col, col[1:]):
            gap = b.top - (a.top + a.height)
            last = None
            if Inches(0.02) < gap <= Inches(0.67):
                want = max(1, round(gap / step)) * step
                last = (a.height, want - gap)
                a.height = int(a.height - (want - gap))
        if last and abs(col[-1].height - last[0]) < 9525 * 2:
            col[-1].height = int(col[-1].height - last[1])      # the last box of a regular column changes with the rest


def _keeps_height(sh) -> str | None:
    """How a shape is aligned if its height must not change ("top", "middle", "bottom"), else None."""
    if getattr(sh, "has_chart", False) or not sh.has_text_frame:
        return None
    if sh.text_frame.text.strip():
        if sh.fill.type is not None and sh.fill.type != MSO_FILL.BACKGROUND:
            return None  # a filled box carries its text
        return {MSO_ANCHOR.MIDDLE: "middle", MSO_ANCHOR.BOTTOM: "bottom"}.get(sh.text_frame.vertical_anchor, "top")
    # Dots and square markers keep their shape
    small = max(sh.width, sh.height) <= Inches(0.45)
    return "middle" if small and abs(sh.width - sh.height) <= Inches(0.02) else None


LIFT_MORE = {"diverging_bar", "dual_ranked"}   # these open with a heading in a text box with its own inset


def lift_body(slide, up: int = 0) -> None:
    """Start every layout's content just under the title rule.

    Layouts place their first element at their own height (1.4 to 1.9 in). This
    maps the exhibit area onto [BODY_TOP, CONTENT_BOTTOM] so the gap under the
    rule is the same on every page and the exhibit gains the height.
    """
    tops = [sh.top for sh in slide.shapes
            if sh.top is not None and TITLE_RULE_Y + Inches(0.04) <= sh.top < CONTENT_BOTTOM]
    if tops and min(tops) > BODY_TOP - up:
        _move_content(slide, min(tops), BODY_TOP - up, CONTENT_BOTTOM, CONTENT_BOTTOM)


FILL_TO = Inches(6.62)  # where the last line of a filled page should end
FILL_MAX = 1.4  # a page may grow to this multiple of its natural height; beyond that it is just sparse
# How each layout uses spare height. Exhibits grow as a whole (thicker bars, taller rows). Text rows
# move apart but keep their own lines together. Other layouts already fill the page, or, like a
# milestone timeline, would only pull a headline away from its detail: the audit reports those when sparse.
FILL_GROW = {"chart_table", "dual_ranked", "comparison_table", "dumbbell", "bullet", "diverging_bar", "driver_tree", "rag_matrix", "gantt"}
FILL_SPREAD = {"decision_ask", "agenda", "exec_summary"}


def _ink_span(sh) -> tuple[int, int]:
    """Top and bottom of what is visible: text boxes are often taller than their text."""
    top, bottom = sh.top, sh.top + sh.height
    if _keeps_height(sh) is None or not sh.text_frame.text.strip():
        return top, bottom
    tf = sh.text_frame
    pt = max((r.font.size.pt for p in tf.paragraphs for r in p.runs if r.font.size), default=12.0)
    ink = Inches(_estimate_lines(tf.text, sh.width / 914400.0, pt, em=0.50) * pt / 72.0 * 1.2)
    at = {"top": 0.0, "middle": 0.5, "bottom": 1.0}[_keeps_height(sh)]
    start = int(top + at * (sh.height - ink))
    return start, start + ink


def fill_body(slide, stype: str) -> None:
    """Use spare space at the foot of a page with few rows (see FILL_GROW and FILL_SPREAD)."""
    if stype not in FILL_GROW | FILL_SPREAD:
        return
    items = sorted(((*_ink_span(sh), sh) for sh in slide.shapes
                    if sh.top is not None and TITLE_RULE_Y + Inches(0.04) <= sh.top < CONTENT_BOTTOM), key=lambda t: t[:2])
    if not items:
        return
    start, end = items[0][0], max(t[1] for t in items)
    if FILL_TO - end < Inches(0.35):
        return
    new_end = min(FILL_TO, start + FILL_MAX * (end - start))
    if stype in FILL_GROW:
        _move_content(slide, start, start, end, int(new_end))
        return
    bands: list[list] = []  # [top, bottom, shapes]: lines that sit close together move together
    for top, bottom, sh in items:
        if bands and top <= bands[-1][1] + Inches(0.22):
            bands[-1][1] = max(bands[-1][1], bottom)
            bands[-1][2].append(sh)
        else:
            bands.append([top, bottom, [sh]])
    if len(bands) < 2:
        return
    step = min(Inches(0.30), (new_end - end) / (len(bands) - 1))  # an ask must stay near its actions
    for k, band in enumerate(bands):
        for sh in band[2]:
            sh.top = int(round(sh.top + k * step))


def apply_page_furniture(slide, theme: dict[str, Any], slide_spec: dict[str, Any], deck: dict[str, Any]) -> None:
    if slide_spec.get("type") == "cover":
        return
    right = SLIDE_W - M_RIGHT

    # Top margin row, right-aligned: [sticker]  [tracker]. Nothing is placed left, above the title text.
    sections = deck.get("sections") or []
    current = slide_spec.get("section")
    slot_y = FURNITURE_Y
    if sections and current:
        tr_w = Inches(_text_width_in("   |   ".join(sections), 10.0) + 0.1)
        tb = slide.shapes.add_textbox(right - tr_w, slot_y + Inches(0.02), tr_w, Inches(0.22))
        disable_shadow(tb)
        tf = tb.text_frame
        tf.word_wrap = False
        for side in ("left", "right", "top", "bottom"):
            setattr(tf, f"margin_{side}", 0)
        para = tf.paragraphs[0]
        para.alignment = PP_ALIGN.RIGHT
        for i, sec in enumerate(sections):
            if i:
                r = para.add_run()
                r.text = "   |   "
                r.font.name, r.font.size, r.font.color.rgb = theme["font"], SZ_FOOTER, theme["rule"]
            r = para.add_run()
            r.text = sec
            r.font.name, r.font.size = theme["font"], SZ_FOOTER
            r.font.bold = sec == current
            r.font.color.rgb = theme["ink"] if sec == current else theme["muted"]
        right = right - tr_w - Inches(0.25)

    # Sticker: status of the page (e.g. Preliminary), outlined, never filled
    sticker = slide_spec.get("sticker", deck.get("sticker"))
    if sticker:
        sw = Inches(_text_width_in(str(sticker), 10.0, em=0.58) + 0.36)
        box = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, right - sw, slot_y, sw, Inches(0.24))
        box.fill.background()
        box.line.color.rgb = theme["muted"]
        box.line.width = Pt(0.75)
        disable_shadow(box)
        add_text(slide, theme, right - sw, slot_y, sw, Inches(0.24), str(sticker), size=SZ_FOOTER,
                 color=theme["muted"], bold=True, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)

    lead = slide_spec.get("lead")
    footnote = slide_spec.get("footnote")
    if not lead and not footnote:
        return

    area_top = TITLE_RULE_Y + Inches(0.08)
    tops = [sh.top for sh in slide.shapes if sh.top is not None and area_top <= sh.top < CONTENT_BOTTOM]
    content_top = min(tops) if tops else Inches(1.6)
    new_top, new_bottom = content_top, CONTENT_BOTTOM

    if lead:
        lines = _estimate_lines(lead, CONTENT_W / 914400.0, 15.0, em=0.50)
        lead_h = Inches(0.27 * lines + 0.02)
        lead_y = TITLE_RULE_Y + Inches(0.14)
        new_top = max(content_top, lead_y + lead_h + Inches(0.22))
    if footnote:
        new_bottom = CONTENT_BOTTOM - Inches(0.30)
    if new_top != content_top or new_bottom != CONTENT_BOTTOM:
        _move_content(slide, content_top, new_top, CONTENT_BOTTOM, new_bottom)
    if lead:
        add_text(slide, theme, M_LEFT, lead_y, CONTENT_W, lead_h, lead, size=SZ_HEADER, color=theme["ink"], line_spacing=1.08)
    if footnote:
        add_text(slide, theme, M_LEFT, SLIDE_H - Inches(0.72), CONTENT_W, Inches(0.25), footnote, size=SZ_FOOTER, color=theme["muted"])


def add_bars(
    slide,
    theme: dict[str, Any],
    x,
    y,
    w,
    rows: list[tuple[str, float, str]],
    max_val: float,
    highlight: str | None = None,
    row_h=Inches(0.66),
    label_w=Inches(1.2),
    value_w=None,
    ref_line: dict[str, Any] | None = None,
    show_tracks: bool = False,
    callouts: list[dict[str, Any]] | None = None,
    sublabels: dict[str, str] | None = None,
    bracket: dict[str, Any] | None = None,
) -> None:
    sublabels = {k: v for k, v in (sublabels or {}).items() if v}
    if value_w is None:
        longest_val = max((len(str(r[2])) for r in rows), default=3)
        value_w = Inches(min(1.55, max(0.75, longest_val * 0.105 + 0.15)))
    longest_lbl = max((len(str(r[0])) for r in rows), default=6)
    longest_sub = max((len(v) for v in sublabels.values()), default=0)
    if label_w == Inches(1.2) and max(longest_lbl, longest_sub * 0.95) > 10:
        label_w = Inches(min(3.2 if sublabels else 2.3, max(1.2, max(longest_lbl, longest_sub * 0.95) * 0.095 + 0.15)))
    callout_by_label = {str(c["target"]): str(c["text"]) for c in (callouts or [])}
    callout_w = Inches(min(2.3, (w / 914400.0) * 0.34)) if callout_by_label else 0
    track_x = x + label_w
    bracket_w = Inches(1.75) if bracket else 0
    track_w = w - label_w - value_w - Inches(0.15) - callout_w - bracket_w
    ends: dict[str, tuple[int, int]] = {}
    # Bars thicken with the row so a short list still fills its exhibit area
    bar_h = int(max(Inches(0.26), min(Inches(0.40), row_h * 0.42)))
    floor = min(0.0, min((r[1] for r in rows), default=0.0))
    span = max(max_val, 0.0) - floor
    scale = track_w / max(span, 1e-9)
    zero_x = track_x - floor * scale

    ref_x = None
    if ref_line:
        ref_x = zero_x + float(ref_line["value"]) * scale
    for i, (label, val, val_str) in enumerate(rows):
        ry = y + i * row_h
        is_hi = highlight is not None and label == highlight
        if label in sublabels:
            # Label plus a muted second line (e.g. cost and payback), centred on the bar
            lh = Inches(0.52)
            add_paras(slide, theme, x, ry + bar_h // 2 - lh // 2, label_w - Inches(0.12), lh,
                      [(label, SZ_BODY, is_hi, theme["ink"], 0), (sublabels[label], SZ_BODY, False, theme["muted"], 0)])
        else:
            add_text(slide, theme, x, ry, label_w - Inches(0.12), bar_h, label, bold=is_hi, valign=MSO_ANCHOR.MIDDLE)
        if show_tracks:
            add_rect(slide, track_x, ry, track_w, bar_h, theme["track"])
        end_x = min(track_x + track_w, zero_x + val * scale)
        if val:
            add_rect(slide, min(zero_x, end_x), ry, max(1, abs(end_x - zero_x)), bar_h,
                     theme["accent"] if is_hi else theme["bar_ctx"])
        # Negative bars end on the left. Keep the text clear on the right of zero.
        lx = (track_x + track_w if show_tracks else max(zero_x, end_x)) + Inches(0.08)
        est_w = Inches(0.09 * len(str(val_str)) + 0.05)
        if ref_x is not None and lx - Inches(0.06) < ref_x < lx + est_w:
            lx = ref_x + Inches(0.08)  # never print a label across the reference line
        has_callout = label in callout_by_label
        # A callout row sizes the value box to its text so the callout never sits on top of it
        in_bracket = bool(bracket) and label in (str(bracket.get("from")), str(bracket.get("to")))
        lbl_w = est_w + Inches(0.12) if has_callout or in_bracket else value_w
        add_text(slide, theme, lx, ry, lbl_w, bar_h, val_str, bold=is_hi, valign=MSO_ANCHOR.MIDDLE)
        ends[label] = (lx + est_w, ry + bar_h // 2)
        if has_callout:
            # Callout: a short leader from the value label to one line of plain text
            cx0 = lx + lbl_w + Inches(0.04)
            mid = ry + bar_h // 2
            add_line(slide, cx0, mid, cx0 + Inches(0.30), mid, theme["muted"], width_pt=0.75)
            c_x = cx0 + Inches(0.38)
            c_w = (x + w) - c_x
            add_text(slide, theme, c_x, ry - Inches(0.06), c_w, bar_h + Inches(0.12), callout_by_label[label],
                     size=SZ_BODY, color=theme["accent"], valign=MSO_ANCHOR.MIDDLE, line_spacing=1.0)

    if bracket:
        # The gap between two bars, drawn: ticks from both value labels to a vertical accent line, label beside it
        a, b = str(bracket["from"]), str(bracket["to"])
        if a not in ends or b not in ends:
            raise ValueError(f"bracket from/to must name two bar labels; got {a!r} and {b!r}")
        bx = max(ends[a][0], ends[b][0]) + Inches(0.22)
        for end_x, mid in (ends[a], ends[b]):
            add_line(slide, end_x + Inches(0.10), mid, bx, mid, theme["accent"], width_pt=1.0)
        y0, y1 = sorted((ends[a][1], ends[b][1]))
        add_line(slide, bx, y0, bx, y1, theme["accent"], width_pt=1.0)
        parts = str(bracket["label"]).split("\n")
        lh = Inches(0.30 * len(parts))
        add_paras(slide, theme, bx + Inches(0.12), (y0 + y1) // 2 - lh // 2, (x + w) - bx - Inches(0.12), lh,
                  [(t, SZ_BODY, i == 0, theme["accent"], 0) for i, t in enumerate(parts)])

    # Subtle left baseline axis grounds bars cleanly when background tracks are omitted
    if not show_tracks and rows:
        total_h = (len(rows) - 1) * row_h + bar_h + Inches(0.08)
        add_rect(slide, zero_x, y - Inches(0.04), Pt(0.75), total_h, theme["rule"])

    if ref_line:
        rval = float(ref_line["value"])
        rlabel = str(ref_line["label"])
        rx = zero_x + rval * scale
        total_h = (len(rows) - 1) * row_h + bar_h + Inches(0.14)
        add_rect(slide, rx, y - Inches(0.08), Pt(1.25), total_h, theme["muted"])
        add_text(slide, theme, rx - Inches(0.55), y - Inches(0.32), Inches(1.1), Inches(0.22), rlabel, size=SZ_FOOTER, color=theme["muted"], align=PP_ALIGN.CENTER)


def render_cover(slide, theme, spec):
    set_bg(slide, theme["bg"])
    lines = _estimate_lines(spec["title"], 10.5, SZ_COVER.pt, em=0.56)
    height = 0.82 * lines
    top = max(0.45, 2.75 - 0.41 * (lines - 1))
    rule_y = top + height + 0.15
    if rule_y > 6.55:
        raise ValueError("Cover title is too long. Shorten it or move detail to the subtitle.")
    add_text(slide, theme, M_LEFT, Inches(top), Inches(10.5), Inches(height), spec["title"], size=SZ_COVER, bold=True)
    add_rule(slide, M_LEFT, Inches(rule_y), Inches(1.4), theme["accent"], height_pt=2.5)
    if spec.get("subtitle"):
        add_text(slide, theme, M_LEFT, Inches(rule_y + 0.26), Inches(8.5), Inches(0.45), spec["subtitle"], size=SZ_HEADER, color=theme["muted"])


def _line_h(size) -> float:
    """Rendered height in inches of one wrapped line at add_text's 1.18 spacing.

    Calibri/Carlito lines are about 1.2 em tall before spacing, so a line takes
    about 1.42 x the font size in both PowerPoint and LibreOffice.
    """
    return size.pt * 1.42 / 72.0


def add_paras(slide, theme, x, y, w, h, paras):
    """One text box holding paragraphs of different styles, so they flow without gaps.

    paras: [(text, size, bold, color, space_before_pt)]
    """
    tb = slide.shapes.add_textbox(x, y, w, h)
    disable_shadow(tb)
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = MSO_ANCHOR.TOP
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = Inches(0)
    for i, (txt, size, bold, color, before) in enumerate(paras):
        p_ = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p_.line_spacing = 1.18
        p_.space_before = Pt(before)
        r = p_.add_run()
        r.text = txt
        r.font.name = theme["font"]
        r.font.size = size
        r.font.bold = bold
        r.font.color.rgb = color or theme["ink"]
    return tb


def _block_h(text: str, width_in: float, size, bold: bool = False) -> float:
    return _estimate_lines(text, width_in, size.pt, em=0.52 if bold else 0.48) * _line_h(size)


def _summary_ask(slide, theme, spec, label_w):
    """Decision zone at the foot: heavier ink rule, accent label, bold ask, optional muted detail."""
    ask, detail = str(spec["ask"]), spec.get("ask_detail")
    text_x, text_w = M_LEFT + label_w, CONTENT_W - label_w
    w_in = text_w / 914400.0
    h = _block_h(ask, w_in, SZ_HEADER, True) + (0.06 + _block_h(str(detail), w_in, SZ_BODY) if detail else 0)
    narrow = label_w < Inches(1.5)
    top = CONTENT_BOTTOM - Inches(h + 0.32 + (0.26 if narrow else 0))
    add_rule(slide, M_LEFT, top, CONTENT_W, theme["ink"], height_pt=1.0)
    label = str(spec.get("ask_label", "Decision needed"))
    if not narrow:
        add_text(slide, theme, M_LEFT, top + Inches(0.16), label_w - Inches(0.25), Inches(0.5), label,
                 size=SZ_BODY, color=theme["accent"], bold=True)
        y = top + Inches(0.14)
    else:  # narrow label column: the label sits on its own line above the ask
        add_text(slide, theme, M_LEFT, top + Inches(0.14), CONTENT_W, Inches(0.25), label,
                 size=SZ_FOOTER, color=theme["accent"], bold=True)
        text_x, text_w = M_LEFT, CONTENT_W
        y = top + Inches(0.40)
    paras = [(ask, SZ_HEADER, True, theme["ink"], 0)]
    if detail:
        paras.append((str(detail), SZ_BODY, False, theme["muted"], 4))
    add_paras(slide, theme, text_x, y, text_w, Inches(h + 0.05), paras)
    return top


def render_exec_summary(slide, theme, spec, page_num, default_source):
    """Argument ledger (default) or three pillars (`layout: "pillars"`).

    Ledger rows: an optional `question` (the reader's question, in argument order), the
    `headline` claim, the `detail` evidence and an optional pulled-out `number` with
    `number_label`. Without questions the rows are numbered. Rows take height in
    proportion to their text, so the page fills without air at the end of every row.
    The `ask` (and optional `ask_detail`) closes the page in its own decision zone.
    """
    add_chrome(slide, theme, spec["title"], spec.get("source", default_source), page_num)
    items = spec.get("items") or []
    if spec.get("layout") == "pillars":
        return _render_pillars(slide, theme, spec, items)
    if spec.get("layout") not in (None, "ledger"):
        raise ValueError("exec_summary layout must be 'ledger' or 'pillars'")
    asked = any(it.get("question") for it in items)
    numbered = any(it.get("number") for it in items)
    label_w = Inches(2.45) if asked else Inches(0.65)
    num_w = Inches(2.1) if numbered else 0
    text_x = M_LEFT + label_w
    text_w = CONTENT_W - label_w - (num_w + Inches(0.4) if numbered else 0)
    w_in = text_w / 914400.0
    top = TITLE_RULE_Y + Inches(0.32)
    bottom = (_summary_ask(slide, theme, spec, label_w) - Inches(0.18)) if spec.get("ask") else CONTENT_BOTTOM - Inches(0.1)
    needs = []
    for it in items:
        h = _block_h(it["headline"], w_in, SZ_HEADER, True)
        if it.get("detail"):
            h += 0.05 + _block_h(it["detail"], w_in, SZ_BODY)
        if asked:
            h = max(h, _block_h(str(it.get("question", "")), label_w / 914400.0 - 0.25, SZ_BODY, True))
        if numbered and it.get("number"):
            h = max(h, _line_h(SZ_TITLE) + 2 * _line_h(SZ_FOOTER))
        needs.append(h)
    avail = (bottom - top) / 914400.0
    pad = max(0.18, min(0.9, (avail - sum(needs)) / max(len(items), 1)))
    hi = spec.get("highlight")
    y = top
    for i, (it, need) in enumerate(zip(items, needs), start=1):
        lead = Inches(pad * 0.5)
        if asked:
            add_text(slide, theme, M_LEFT, y + lead, label_w - Inches(0.25), Inches(need), str(it.get("question", "")),
                     color=theme["muted"], bold=True)
        else:
            add_text(slide, theme, M_LEFT, y + lead, Inches(0.5), Inches(0.4), str(i), size=SZ_HEADER,
                     color=theme["accent"] if i == 1 else theme["muted"], bold=True)
        paras = [(it["headline"], SZ_HEADER, True, theme["ink"], 0)]
        if it.get("detail"):
            paras.append((it["detail"], SZ_BODY, False, theme["muted"], 3))
        add_paras(slide, theme, text_x, y + lead, text_w, Inches(need), paras)
        if numbered and it.get("number"):
            nx = SLIDE_W - M_RIGHT - num_w
            add_text(slide, theme, nx, y + lead - Inches(0.04), num_w, Inches(_line_h(SZ_TITLE)), str(it["number"]),
                     size=SZ_TITLE, bold=True, color=theme["accent"] if hi == i - 1 else theme["ink"], align=PP_ALIGN.RIGHT)
            if it.get("number_label"):
                add_text(slide, theme, nx, y + lead + Inches(_line_h(SZ_TITLE) - 0.02), num_w,
                         Inches(2 * _line_h(SZ_FOOTER)), str(it["number_label"]),
                         size=SZ_FOOTER, color=theme["muted"], align=PP_ALIGN.RIGHT)
        y += Inches(need + pad)
        if i < len(items):
            add_rule(slide, M_LEFT if asked else text_x, y, CONTENT_W - (0 if asked else label_w),
                     theme["rule"], height_pt=0.75)


def _render_pillars(slide, theme, spec, items):
    """Exactly three reasons side by side: label, bold claim, short evidence lines."""
    if len(items) != 3:
        raise ValueError("The pillars layout needs exactly three items; use the default ledger otherwise")
    gap = Inches(0.4)
    pw = int((CONTENT_W - 2 * gap) / 3)
    pw_in = pw / 914400.0
    top = TITLE_RULE_Y + Inches(0.32)
    bottom = (_summary_ask(slide, theme, spec, Inches(2.45)) - Inches(0.25)) if spec.get("ask") else CONTENT_BOTTOM - Inches(0.1)
    blocks = []
    for it in items:
        pts = it.get("points") or ([it["detail"]] if it.get("detail") else [])
        lab_h = _block_h(str(it.get("question", "")), pw_in, SZ_BODY, True)
        claim_h = _block_h(it["headline"], pw_in, SZ_HEADER, True)
        pts_h = [_block_h(pt, pw_in, SZ_BODY) for pt in pts]
        blocks.append((it, pts, lab_h, claim_h, pts_h, 0.2 + lab_h + 0.14 + claim_h + 0.2 + sum(pts_h) + 0.12 * len(pts)))
    tallest = max(b[-1] for b in blocks)
    # Top-aligned like every other page; spare height opens the spacing a little, the rest sits above the decision
    extra = max(0.0, (bottom - top) / 914400.0 - tallest)
    gap_pts = 0.12 + min(0.06, extra / 20)
    y0 = top + Inches(min(0.25, extra / 6))
    for i, (it, pts, lab_h, claim_h, pts_h, _) in enumerate(blocks):
        x = M_LEFT + i * (pw + gap)
        first = i == 0
        add_rule(slide, x, y0, pw, theme["accent"] if first else theme["ink"], height_pt=2.0 if first else 1.0)
        y = y0 + Inches(0.2)
        add_text(slide, theme, x, y, pw, Inches(lab_h), str(it.get("question", "")), color=theme["accent"] if first else theme["muted"], bold=True)
        y += Inches(lab_h + 0.14)
        add_text(slide, theme, x, y, pw, Inches(claim_h), it["headline"], size=SZ_HEADER, bold=True)
        y += Inches(claim_h + 0.2)
        if pts:
            add_paras(slide, theme, x, y, pw, Inches(sum(pts_h) + gap_pts * len(pts)),
                      [(pt, SZ_BODY, False, theme["ink"], 0 if j == 0 else gap_pts * 72) for j, pt in enumerate(pts)])


def _ranked_rows(spec):
    rows = []
    for row in spec["bars"]:
        try:
            value = float(row["value"])
        except (TypeError, ValueError, KeyError):
            raise ValueError(f"Provide a numeric bar value for {row['label']!r}.") from None
        rows.append((row["label"], value, str(row.get("value_label", row["value"]))))
    return sort_bar_rows(rows, spec)


def _takeaway_column(slide, theme, blocks, x, bottom):
    """Right-hand column beside a chart: a hairline divider, then bold headings with short bodies. The headings are in ink:
    the accent belongs to the bar the title names, and three coloured headings beside it made four accents on one slide."""
    top = Inches(1.62)
    w = SLIDE_W - M_RIGHT - x
    add_line(slide, x - Inches(0.35), top, x - Inches(0.35), bottom, theme["rule"], width_pt=0.75)
    w_in = w / 914400.0
    sized = [(b["heading"], b["body"], _block_h(str(b["heading"]), w_in, SZ_HEADER, True), _block_h(str(b["body"]), w_in, SZ_BODY))
             for b in blocks]
    used = sum(hh + 0.08 + bh for _, _, hh, bh in sized)
    gap = Inches(min(0.9, max(0.3, ((bottom - top) / 914400.0 - used) / max(1, len(sized) - 1))))
    y = top
    for head, body, hh, bh in sized:
        add_paras(slide, theme, x, y, w, Inches(hh + 0.08 + bh),
                  [(str(head), SZ_HEADER, True, theme["ink"], 0), (str(body), SZ_BODY, False, theme["ink"], 6)])
        y += Inches(hh + 0.08 + bh) + gap


DIAGRAM_DPI = 96  # one diagram-design viewBox unit = 1/96 in on the slide = 0.75 pt


def _diagram_frame(spec) -> tuple[int, int, int, int]:
    """Exhibit area for a diagram: (left, top, width, height) in EMU."""
    width = int(CONTENT_W * 0.66) if spec.get("takeaways") else CONTENT_W
    bottom = CONTENT_BOTTOM - (Inches(0.45) if spec.get("note") else 0)
    return M_LEFT, BODY_TOP, width, bottom - BODY_TOP


def diagram_viewbox(spec) -> tuple[int, int]:
    """The viewBox size diagram-design should draw at so the figure fills its frame exactly."""
    _, _, w, h = _diagram_frame(spec)
    return int(w / 914400 * DIAGRAM_DPI) // 4 * 4, int(h / 914400 * DIAGRAM_DPI) // 4 * 4


def _svg_facts(svg_path: Path) -> dict[str, Any]:
    """viewBox, title, desc and the font sizes used, from an SVG exported by diagram-design."""
    import xml.etree.ElementTree as ET
    root = ET.parse(svg_path).getroot()
    ns = "{http://www.w3.org/2000/svg}"
    vb = [float(v) for v in re.split(r"[\s,]+", root.get("viewBox", "").strip()) if v]
    if len(vb) != 4 or vb[2] <= 0 or vb[3] <= 0:
        raise ValueError(f"{svg_path.name} has no usable viewBox")
    title = root.find(ns + "title")
    desc = root.find(ns + "desc")
    sizes = []
    for el in root.iter():
        fs = el.get("font-size")
        if fs and re.fullmatch(r"[\d.]+(px)?", fs.strip()):
            sizes.append(float(fs.strip().rstrip("px")))
        st = el.get("style") or ""
        sizes += [float(m) for m in re.findall(r"font-size\s*:\s*([\d.]+)px", st)]
        if el.tag == ns + "style" and el.text:
            css = el.text
            sizes += [float(m) for m in re.findall(r"font-size\s*:\s*([\d.]+)px", css)]
            sizes += [float(m) for m in re.findall(r"font\s*:[^;{}]*?([\d.]+)px", css)]
    return {"viewbox": (vb[2], vb[3]), "title": (title.text or "").strip() if title is not None else "",
            "desc": (desc.text or "").strip() if desc is not None else "", "sizes": sizes}


def render_diagram(slide, theme, spec, page_num, default_source):
    """A diagram drawn with diagram-design, placed in the exhibit area under the standard header.

    `image` is the PNG export (2x); `svg` is the SVG export of the same diagram. The
    SVG gives the alt text (its <title> and <desc>), checks the frame and checks
    that labels print large enough. Optional `takeaways` sit in a right-hand column.
    """
    add_chrome(slide, theme, spec["title"], spec.get("source", default_source), page_num)
    base = _PAGE.get("base") or Path(".")
    image = (base / spec["image"]).resolve()
    if not image.is_file():
        raise ValueError(f"diagram image not found: {spec['image']}")
    left, top, fw, fh = _diagram_frame(spec)
    want = diagram_viewbox(spec)
    from PIL import Image as _Image
    with _Image.open(image) as im:
        px_w, px_h = im.size
    alt_title, alt_desc = "", ""
    if spec.get("svg"):
        facts = _svg_facts((base / spec["svg"]).resolve())
        vw, vh = facts["viewbox"]
        if abs((vw / vh) / (want[0] / want[1]) - 1) > 0.03:
            where = "beside takeaways" if spec.get("takeaways") else "full width"
            raise ValueError(f"diagram viewBox {vw:g}x{vh:g} does not fit the {where} frame"
                             f"{' with a note' if spec.get('note') else ''}; draw it at viewBox 0 0 {want[0]} {want[1]}")
        if abs((px_w / px_h) / (vw / vh) - 1) > 0.02:
            raise ValueError("diagram image and svg have different shapes; export both from the same file")
        pt_per_unit = (fw / 914400 * 72) / vw
        if facts["sizes"]:
            big, small = max(facts["sizes"]) * pt_per_unit, min(facts["sizes"]) * pt_per_unit
            if big < 11.5:
                raise ValueError(f"the largest diagram label prints at {big:.1f} pt; use diagram-design's presentation "
                                 "type ramp (16 px node names) so labels print at 12 pt")
            if small < 5.5:
                raise ValueError(f"a diagram label prints at {small:.1f} pt; nothing below 8 px in the viewBox")
        alt_title, alt_desc = facts["title"], facts["desc"]
    elif abs((px_w / px_h) / (want[0] / want[1]) - 1) > 0.03:
        raise ValueError(f"diagram image is {px_w}x{px_h}; draw it at viewBox 0 0 {want[0]} {want[1]} and export at 2x")
    scale = min(fw / px_w, fh / px_h)
    w, h = int(px_w * scale), int(px_h * scale)
    if px_w / (w / 914400) < 150:
        raise ValueError(f"diagram image is {px_w / (w / 914400):.0f} dpi on the slide; export the PNG at 2x")
    pic = slide.shapes.add_picture(str(image), left + (fw - w) // 2, top, w, h)
    cnv = pic._element.find(qn("p:nvPicPr")).find(qn("p:cNvPr"))
    alt = spec.get("alt") or ". ".join(t for t in (alt_title, alt_desc) if t)
    cnv.set("descr", alt)  # blank rather than python-pptx's file name, so the audit can tell
    if alt_title:
        cnv.set("title", alt_title)
    if spec.get("takeaways"):
        tk = spec["takeaways"]
        if not isinstance(tk, list) or not 1 <= len(tk) <= 3:
            raise ValueError("takeaways needs one to three {heading, body} blocks")
        _takeaway_column(slide, theme, tk, left + fw + Inches(0.35), top + fh)
    if spec.get("note"):
        add_text(slide, theme, M_LEFT, CONTENT_BOTTOM - Inches(0.32), CONTENT_W, Inches(0.3), spec["note"], color=theme["muted"])


def render_chart_table(slide, theme, spec, page_num, default_source):
    add_chrome(slide, theme, spec["title"], spec.get("source", default_source), page_num)
    has_table = bool(spec.get("table_columns")) and bool(spec.get("table_rows"))
    rows = _ranked_rows(spec)
    max_val = float(spec.get("max_value", max((r[1] for r in rows), default=1)))
    show_tracks = bool(spec.get("show_tracks", False))
    num_fmt = spec.get("number_format")

    takeaways = spec.get("takeaways")
    if takeaways is not None:
        if has_table:
            raise ValueError("chart_table takes either a table or takeaways, not both")
        if not isinstance(takeaways, list) or not 1 <= len(takeaways) <= 3 or not all(
                isinstance(t, dict) and str(t.get("heading", "")).strip() and str(t.get("body", "")).strip() for t in takeaways):
            raise ValueError("takeaways needs one to three {heading, body} blocks")
    chart_w = Inches(6.25) if has_table else (int(CONTENT_W * 0.66) if takeaways else CONTENT_W)
    if takeaways:
        _takeaway_column(slide, theme, takeaways, M_LEFT + chart_w + Inches(0.35),
                         Inches(6.22) if spec.get("note") else Inches(6.9))
    add_text(slide, theme, M_LEFT, Inches(1.62), chart_w, Inches(0.3), spec["chart_heading"], size=SZ_HEADER, bold=True)
    if spec.get("native_chart", False):
        add_native_bar_chart(
            slide, theme, M_LEFT, Inches(2.05), chart_w, Inches(4.25 if spec.get("note") and not has_table else 4.35),
            rows, max_val, spec.get("highlight"), number_format=num_fmt,
        )
    else:
        # A reference-line label sits 0.32in above the first bar; leave room under the heading
        bars_y = Inches(2.40) if spec.get("ref_line") else Inches(2.15)
        avail = (6.20 if spec.get("note") and not has_table else 6.55) - bars_y / 914400.0
        row_h = Inches(min(0.95, avail / max(len(rows), 1)))
        add_bars(
            slide, theme, M_LEFT, bars_y, chart_w, rows, max_val,
            spec.get("highlight"), row_h=row_h, ref_line=spec.get("ref_line"),
            show_tracks=show_tracks, callouts=spec.get("callouts"),
            sublabels={str(b["label"]): str(b.get("sublabel") or "") for b in spec["bars"]},
            bracket=spec.get("bracket"),
        )

    if not has_table:
        if spec.get("note"):
            add_text(slide, theme, M_LEFT, Inches(6.35), CONTENT_W, Inches(0.45), spec["note"], color=theme["muted"])
        return

    tx = Inches(7.20)
    tw = SLIDE_W - M_RIGHT - tx
    col_pad = Inches(0.14)
    add_text(slide, theme, tx, Inches(1.62), tw, Inches(0.3), spec["table_heading"], size=SZ_HEADER, bold=True)
    cols = spec["table_columns"]
    total_cw = sum(c["width"] for c in cols)
    ty = Inches(2.12)
    cx = tx
    for idx, c in enumerate(cols):
        cw = tw * (c["width"] / total_cw)
        align = PP_ALIGN.RIGHT if c.get("align") == "right" else PP_ALIGN.LEFT
        px = cx + (col_pad / 2 if idx > 0 else 0)
        pw = max(Inches(0.2), cw - (col_pad if 0 < idx < len(cols) - 1 else col_pad / 2))
        add_text(slide, theme, px, ty, pw, Inches(0.25), c["label"], size=SZ_FOOTER, color=theme["muted"], bold=True, align=align)
        cx += cw
    add_rule(slide, tx, ty + Inches(0.29), tw, theme["ink"], height_pt=1.0)
    ty += Inches(0.40)

    t_rows = spec["table_rows"]
    row_font = SZ_FOOTER if len(t_rows) >= 8 else SZ_BODY
    # Measure max wrapped lines so long labels never collide across row rules
    row_lines = []
    for r in t_rows:
        mx_l = 1
        for c, val in zip(cols, r):
            cw_in = (tw / 914400.0) * (c["width"] / total_cw) - 0.14
            mx_l = max(mx_l, _estimate_lines(str(val), max(0.3, cw_in), row_font.pt))
        row_lines.append(mx_l)
    available_h = 3.65 if spec.get("note") else 4.25
    total_units = sum(max(1.0, l * 0.85) for l in row_lines)
    base_unit = min(0.56, available_h / max(total_units, 1.0))

    hi_label = spec.get("highlight")
    for r, n_lines in zip(t_rows, row_lines):
        step = Inches(max(0.32, min(0.58, base_unit * max(1.0, n_lines * 0.85))))
        is_hi = hi_label is not None and str(r[0]) == str(hi_label)
        cx = tx
        for idx, (c, val) in enumerate(zip(cols, r)):
            cw = tw * (c["width"] / total_cw)
            align = PP_ALIGN.RIGHT if c.get("align") == "right" else PP_ALIGN.LEFT
            color = theme["accent"] if (is_hi and idx == len(cols) - 1) else theme["ink"]
            px = cx + (col_pad / 2 if idx > 0 else 0)
            pw = max(Inches(0.2), cw - (col_pad if 0 < idx < len(cols) - 1 else col_pad / 2))
            add_text(slide, theme, px, ty, pw, step - Inches(0.06), str(val), size=row_font, color=color, bold=is_hi, align=align, valign=MSO_ANCHOR.MIDDLE, line_spacing=1.05)
            cx += cw
        add_rule(slide, tx, ty + step - Inches(0.03), tw, theme["rule"], height_pt=0.5)
        ty += step

    if spec.get("note"):
        note_y = min(ty + Inches(0.12), SLIDE_H - Inches(1.02))
        add_text(slide, theme, tx, note_y, tw, Inches(0.50), spec["note"], size=SZ_BODY, color=theme["muted"])


def render_dual_ranked(slide, theme, spec, page_num, default_source):
    add_chrome(slide, theme, spec["title"], spec.get("source", default_source), page_num)
    for side_idx, (key, sx) in enumerate([("left", M_LEFT), ("right", Inches(7.03))]):
        cfg = spec[key]
        add_text(slide, theme, sx, Inches(1.62), Inches(5.6), Inches(0.3), cfg["heading"], size=SZ_HEADER, bold=True)
        rows = _ranked_rows(cfg)
        max_val = float(cfg.get("max_value", max((r[1] for r in rows), default=1)))
        row_h = Inches(min(0.80, 3.8 / max(len(rows), 1)))
        add_bars(
            slide, theme, sx, Inches(2.22), Inches(5.65), rows, max_val,
            cfg.get("highlight"), row_h=row_h, ref_line=cfg.get("ref_line"),
            show_tracks=bool(cfg.get("show_tracks", False)), callouts=cfg.get("callouts"),
        )
        if cfg.get("note"):
            add_text(slide, theme, sx, Inches(6.22), Inches(5.65), Inches(0.5), cfg["note"], color=theme["muted"])
        if side_idx == 0:
            add_rect(slide, Inches(6.66), Inches(1.62), Pt(0.75), Inches(4.95), theme["rule"])


def _hero_metric_bar(slide, theme, cfg: dict[str, Any], x, y, w) -> None:
    """One 100% bar that splits the hero number into its parts (e.g. spent vs left).

    cfg: {"heading": str, "parts": [{"label", "value", "value_label"}], "highlight": label or [labels]}.
    Parts are drawn in spec order; only the highlighted part takes the accent.
    """
    parts = [p for p in cfg.get("parts", []) if float(p.get("value", 0)) > 0]
    if not parts:
        return
    total = sum(float(p["value"]) for p in parts)
    if cfg.get("heading"):
        add_text(slide, theme, x, y, w, Inches(0.26), str(cfg["heading"]), size=SZ_FOOTER, color=theme["muted"], bold=True)
    bar_y = y + Inches(0.34)
    bar_h = Inches(0.36)
    px = x
    min_w = Inches(0.9)  # room for the label under a thin segment
    widths = [w * float(p["value"]) / total for p in parts]
    hi = cfg.get("highlight")
    his = hi if isinstance(hi, list) else [hi]
    lab_ws = [min(max(pw, min_w), Inches(1.6)) for pw in widths]
    # Labels go under their segments when each fits on one line; otherwise as a short list below
    under = all(Inches(_text_width_in(str(p["label"]), 10.0) + 0.05) <= lw and Inches(_text_width_in(str(p.get("value_label", p["value"])), 12.5) + 0.05) <= lw
                for p, lw in zip(parts, lab_ws))
    for i, (p, pw, lab_w) in enumerate(zip(parts, widths, lab_ws)):
        is_hi = p["label"] in his
        add_rect(slide, int(px), bar_y, int(max(pw - Inches(0.03), Inches(0.03))), bar_h, theme["accent"] if is_hi else theme["bar_ctx"])
        val = str(p.get("value_label", p["value"]))
        if under:
            lab_x = px if i < len(parts) - 1 or pw >= min_w else x + w - lab_w
            align = PP_ALIGN.LEFT if lab_x == px else PP_ALIGN.RIGHT
            add_text(slide, theme, int(lab_x), bar_y + bar_h + Inches(0.06), int(lab_w), Inches(0.26), val,
                     size=SZ_BODY, bold=True, color=theme["accent"] if is_hi else theme["ink"], align=align)
            add_text(slide, theme, int(lab_x), bar_y + bar_h + Inches(0.32), int(lab_w), Inches(0.26), str(p["label"]),
                     size=SZ_FOOTER, color=theme["muted"], align=align)
        else:
            ly = bar_y + bar_h + Inches(0.08) + i * Inches(0.27)
            add_text(slide, theme, x, ly, Inches(1.2), Inches(0.26), val, size=SZ_BODY, bold=True,
                     color=theme["accent"] if is_hi else theme["ink"])
            add_text(slide, theme, x + Inches(1.25), ly, w - Inches(1.25), Inches(0.26), str(p["label"]), size=SZ_BODY, color=theme["muted"])
        px += pw

def render_hero_metric(slide, theme, spec, page_num, default_source):
    add_chrome(slide, theme, spec["title"], spec.get("source", default_source), page_num)
    # The number and the first heading start where the content of every other slide starts. Centring them in the
    # exhibit area left an empty band under the title that no other slide has.
    dy = -Inches(0.47)
    metric = str(spec["metric"])
    size = min(SZ_HERO.pt, int(4.6 * 72 / (0.62 * max(1, len(metric)))))
    if size < 24:
        raise ValueError("Shorten the hero metric or express it in larger units.")
    number = add_text(slide, theme, M_LEFT, Inches(2.32) + dy, Inches(4.6), Inches(1.5),
                      metric, size=Pt(size), color=theme["accent"], bold=True, valign=MSO_ANCHOR.MIDDLE)
    number.text_frame.word_wrap = False
    add_text(slide, theme, M_LEFT, Inches(3.85) + dy, Inches(4.5), Inches(0.8), spec["metric_label"], size=SZ_HEADER, bold=True)
    if spec.get("metric_note"):
        add_text(slide, theme, M_LEFT, Inches(4.68) + dy, Inches(4.5), Inches(0.5), spec["metric_note"], color=theme["muted"])
    add_rect(slide, Inches(5.65), Inches(1.75), Pt(0.75), Inches(4.55), theme["rule"])
    if spec.get("metric_bar"):
        _hero_metric_bar(slide, theme, spec["metric_bar"], M_LEFT, Inches(5.30), Inches(4.6))

    cx = Inches(6.25)
    cw = SLIDE_W - M_RIGHT - cx
    blocks = spec["blocks"]
    step = Inches(min(1.9, 4.3 / max(len(blocks), 1)))
    by = Inches(1.75)
    for i, b in enumerate(blocks):
        add_text(slide, theme, cx, by, cw, Inches(0.32), b["heading"], size=SZ_HEADER, bold=True)
        body_h = min(Inches(1.0), max(Inches(0.3), step - Inches(0.74)))
        add_text(slide, theme, cx, by + Inches(0.38), cw, body_h, b["body"])
        if i < len(blocks) - 1:
            add_rule(slide, cx, by + step - Inches(0.32), cw, theme["track"], height_pt=0.75)
        by += step


def render_comparison_table(slide, theme, spec, page_num, default_source):
    add_chrome(slide, theme, spec["title"], spec.get("source", default_source), page_num)
    cols = spec["columns"]
    total_cw = sum(c["width"] for c in cols)
    col_pad = Inches(0.20)
    ty = Inches(1.75)
    cx = M_LEFT
    for idx, c in enumerate(cols):
        cw = CONTENT_W * (c["width"] / total_cw)
        align = PP_ALIGN.RIGHT if c.get("align") == "right" else PP_ALIGN.LEFT
        px = cx + (col_pad / 2 if idx > 0 else 0)
        pw = max(Inches(0.3), cw - (col_pad if 0 < idx < len(cols) - 1 else col_pad / 2))
        add_text(slide, theme, px, ty, pw, Inches(0.28), c["label"], size=SZ_FOOTER, color=theme["muted"], bold=True, align=align)
        cx += cw
    add_rule(slide, M_LEFT, ty + Inches(0.32), CONTENT_W, theme["ink"], height_pt=1.0)
    ty += Inches(0.46)

    rows = spec["rows"]
    step = Inches(min(0.95, (3.9 if spec.get("note") else 4.3) / max(len(rows), 1)))
    hi_row = spec.get("highlight_row")
    for r_idx, r in enumerate(rows):
        is_hi = hi_row is not None and r_idx == hi_row
        cx = M_LEFT
        for idx, (c, val) in enumerate(zip(cols, r)):
            cw = CONTENT_W * (c["width"] / total_cw)
            align = PP_ALIGN.RIGHT if c.get("align") == "right" else PP_ALIGN.LEFT
            px = cx + (col_pad / 2 if idx > 0 else 0)
            pw = max(Inches(0.3), cw - (col_pad if 0 < idx < len(cols) - 1 else col_pad / 2))
            add_text(slide, theme, px, ty, pw, step - Inches(0.14), str(val), color=theme["ink"], bold=is_hi, align=align, valign=MSO_ANCHOR.MIDDLE)
            cx += cw
        add_rule(slide, M_LEFT, ty + step - Inches(0.10), CONTENT_W, theme["rule"], height_pt=0.5)
        ty += step
    if spec.get("note"):
        add_text(slide, theme, M_LEFT, ty + Inches(0.2), CONTENT_W, Inches(0.5), spec["note"], color=theme["muted"])


def render_gantt(slide, theme, spec) -> None:
    """To-scale Gantt: one row per step or workstream, bars from start to end on a shared time axis.

    Steps carry numeric "start" and "end" (inclusive units, e.g. months 1-3). Optional
    spec keys: "unit_label" (axis prefix, default "M"), "axis_labels" (one label per unit,
    e.g. ["Jul", "Aug", "Sep"]), "milestones": [{"at": 3, "label": ...}] drawn at the end of unit "at".
    """
    steps = spec["steps"]
    unit = str(spec.get("unit_label", "M"))
    t0 = min(float(st["start"]) for st in steps)
    t1 = max(float(st["end"]) for st in steps)
    n_units = int(round(t1 - t0 + 1))
    label_w = Inches(3.55)
    gx = M_LEFT + label_w + Inches(0.2)
    gw = SLIDE_W - M_RIGHT - gx
    unit_w = gw / max(n_units, 1)
    axis_y = Inches(1.62)
    axis_labels = spec.get("axis_labels") or [f"{unit}{int(t0) + k}" for k in range(n_units)]
    for k in range(n_units):
        add_text(slide, theme, int(gx + k * unit_w), axis_y, int(unit_w), Inches(0.24), str(axis_labels[k]),
                 size=SZ_FOOTER, color=theme["muted"], align=PP_ALIGN.CENTER)
    add_rule(slide, M_LEFT, axis_y + Inches(0.32), CONTENT_W, theme["ink"], height_pt=1.0)
    top = axis_y + Inches(0.44)
    has_ms = bool(spec.get("milestones"))
    bottom = Inches(6.05 if has_ms else 6.55)
    row_h = min(Inches(1.05), (bottom - top) // max(len(steps), 1))
    hi = spec.get("highlight_index", 0)
    for i, st in enumerate(steps):
        ry = top + i * row_h
        is_hi = i == hi
        add_text(slide, theme, M_LEFT, ry + Inches(0.06), label_w, Inches(0.30), st["headline"], size=SZ_BODY, bold=True)
        sub = st.get("detail", "")
        if st.get("owner"):
            sub = f"{sub}  Owner: {st['owner']}" if sub else f"Owner: {st['owner']}"
        if sub:
            add_text(slide, theme, M_LEFT, ry + Inches(0.36), label_w, row_h - Inches(0.42), sub, size=SZ_FOOTER, color=theme["muted"], line_spacing=1.1)
        bx = gx + (float(st["start"]) - t0) * unit_w
        bw = (float(st["end"]) - float(st["start"]) + 1) * unit_w
        bar_h = Inches(0.30)
        add_rect(slide, int(bx + Inches(0.03)), int(ry + Inches(0.08)), int(bw - Inches(0.06)), bar_h, theme["accent"] if is_hi else theme["bar_ctx"])
        when = st.get("when") or f"{unit}{int(st['start'])}-{unit}{int(st['end'])}"
        add_text(slide, theme, int(bx + Inches(0.03)), int(ry + Inches(0.42)), int(max(bw, Inches(1.2))), Inches(0.24), when,
                 size=SZ_FOOTER, color=theme["accent"] if is_hi else theme["muted"], bold=is_hi)
        if i < len(steps) - 1:
            add_rule(slide, M_LEFT, ry + row_h - Inches(0.04), CONTENT_W, theme["track"], height_pt=0.75)
    grid_bottom = top + row_h * len(steps)
    for ms in spec.get("milestones", []):
        mx_ = gx + (float(ms["at"]) - t0 + 1) * unit_w
        add_line(slide, mx_, axis_y + Inches(0.36), mx_, grid_bottom, theme["muted"], width_pt=0.75, dashed=True)
        lab_x = int(min(max(mx_ - Inches(1.4), M_LEFT), SLIDE_W - M_RIGHT - Inches(2.8)))
        add_text(slide, theme, lab_x, grid_bottom + Inches(0.06), Inches(2.8), Inches(0.42), str(ms["label"]),
                 size=SZ_FOOTER, color=theme["ink"], bold=True, align=PP_ALIGN.CENTER, line_spacing=1.05)


def render_timeline(slide, theme, spec, page_num, default_source):
    add_chrome(slide, theme, spec["title"], spec.get("source", default_source), page_num)
    steps = spec["steps"]
    if steps and all("start" in st and "end" in st for st in steps):
        render_gantt(slide, theme, spec)
        return
    n = len(steps)
    gap = CONTENT_W / max(n, 1)
    cw = gap - Inches(0.3)
    cw_in = cw / 914400.0
    det_lines = max([_estimate_lines(str(st.get("detail", "")), cw_in, 12.5) for st in steps if st.get("detail")] or [0])
    trig_lines = max([_estimate_lines(str(st.get("trigger", "")), cw_in, 12.5) for st in steps if st.get("trigger")] or [0])
    det_h = 0.26 * det_lines + 0.20 if det_lines else 0.0
    trig_dy = 0.82 + max(det_h, 0.30) + 0.18
    trig_h = 0.30 + 0.26 * trig_lines if trig_lines else 0.0
    owner_dy = trig_dy + trig_h + 0.12 if trig_lines else 2.05
    has_owner = any(st.get("owner") for st in steps)
    block_h = 0.52 + (owner_dy + 0.30 if has_owner else (trig_dy + trig_h if trig_lines else 0.82 + det_h))
    # Without triggers the original fixed position stays; with them the block is centred vertically
    area_top, area_h = 1.62, (CONTENT_BOTTOM / 914400.0) - 1.62
    line_y = Inches(area_top + 0.52 + max(0.0, (area_h - block_h) / 2)) if trig_lines else Inches(3.05)
    add_rule(slide, M_LEFT, line_y, CONTENT_W, theme["rule"], height_pt=1.5)
    for i, st in enumerate(steps):
        sx = M_LEFT + i * gap
        is_hi = i == spec.get("highlight_index", 0)
        # Flat square milestone marker
        add_rect(slide, sx, line_y - Inches(0.09), Inches(0.18), Inches(0.18), theme["accent"] if is_hi else theme["bar_ctx"])
        add_text(slide, theme, sx, line_y - Inches(0.52), cw, Inches(0.3), st["when"], size=SZ_HEADER, color=theme["accent"] if is_hi else theme["muted"], bold=True)
        add_text(slide, theme, sx, line_y + Inches(0.28), cw, Inches(0.45), st["headline"], size=SZ_HEADER, bold=True)
        if st.get("detail"):
            add_text(slide, theme, sx, line_y + Inches(0.82), cw, Inches(max(det_h, 1.1) if not trig_lines else det_h), st["detail"])
        if st.get("trigger"):
            # What has to be true before this step starts: the condition, not a date
            add_rule(slide, sx, line_y + Inches(trig_dy), cw, theme["track"], height_pt=0.75)
            add_text(slide, theme, sx, line_y + Inches(trig_dy + 0.08), cw, Inches(0.24), str(spec.get("trigger_label", "Starts when")),
                     size=SZ_FOOTER, color=theme["muted"], bold=True)
            add_text(slide, theme, sx, line_y + Inches(trig_dy + 0.32), cw, Inches(0.26 * trig_lines + 0.1), str(st["trigger"]))
        if st.get("owner"):
            add_text(slide, theme, sx, line_y + Inches(owner_dy), cw, Inches(0.3), f"Owner: {st['owner']}", size=SZ_FOOTER, color=theme["muted"])


def render_decision_ask(slide, theme, spec, page_num, default_source):
    add_chrome(slide, theme, spec["title"], spec.get("source", default_source), page_num)
    actions = spec["actions"]
    longest_due = max((len(str(a.get("due", "[DATA NEEDED]"))) for a in actions), default=8)
    due_w = Inches(min(3.2, max(1.85, longest_due * 15 * 0.52 / 72.0 + 0.2)))
    act_x = M_LEFT + Inches(1.45)
    act_w = CONTENT_W - Inches(1.45) - due_w - Inches(0.25)
    due_x = SLIDE_W - M_RIGHT - due_w

    # Column headers for scannable "who / what / by when" reading
    hdr_y = Inches(1.68)
    add_text(slide, theme, due_x, hdr_y, due_w, Inches(0.24), "Due date", size=SZ_FOOTER, color=theme["muted"], bold=True, align=PP_ALIGN.RIGHT)
    add_rule(slide, M_LEFT, hdr_y + Inches(0.28), CONTENT_W, theme["ink"], height_pt=1.0)

    facts = list(spec.get("facts") or [])[:4]
    criteria = [] if facts else list(spec.get("criteria") or [])[:3]
    strip_kind = "facts" if facts else ("criteria" if criteria else None)
    if criteria:
        facts = criteria
    facts_top = CONTENT_BOTTOM - Inches(1.38)
    rows_avail = 3.75
    rows = None  # compact mode: row height in inches per action, with the owner in its own column
    owner_w = Inches(2.35)
    if facts:
        # Actions (and the ask row) must end above the facts strip
        rows_avail = (facts_top - Inches(0.40) - (Inches(0.45) if spec.get("ask") else 0) - (hdr_y + Inches(0.46))) / 914400.0 + 0.26
        if rows_avail / max(len(actions), 1) < 0.80:
            act_w -= owner_w + Inches(0.2)
            act_in, own_in = act_w / 914400.0, owner_w / 914400.0
            rows = [max(_title_lines(str(a["action"]), theme["font"], act_in, 15) * 0.25,
                        _estimate_lines(str(a.get("owner", "[DATA NEEDED]")), own_in, 12.5, em=0.50) * 0.21) + 0.26 for a in actions]
            rows_avail -= 0.12  # the ask keeps clear of the last rule
            if max(rows) * len(rows) <= rows_avail:
                rows = [max(rows)] * len(rows)  # even rows when they fit
            if sum(rows) > rows_avail:
                raise ValueError(f"slide {page_num}: '{strip_kind}' do not fit under {len(actions)} actions. "
                                 f"Shorten the actions, move some to the next slide, or remove '{strip_kind}'")
            spare = min(0.20, (rows_avail - sum(rows)) / len(rows))
            rows = [r + spare for r in rows]
    if rows:
        add_text(slide, theme, act_x + act_w + Inches(0.2), hdr_y, owner_w, Inches(0.24), "Owner", size=SZ_FOOTER, color=theme["muted"], bold=True)
    add_text(slide, theme, act_x, hdr_y, act_w, Inches(0.24), "Action" if rows else "Action & owner", size=SZ_FOOTER, color=theme["muted"], bold=True)
    step = Inches(min(1.10, rows_avail / max(len(actions), 1)))
    dy = hdr_y + Inches(0.46)
    for i, act in enumerate(actions, start=1):
        if rows:
            step = Inches(rows[i - 1])
        ls = 1.0 if rows else 1.18
        add_text(slide, theme, M_LEFT, dy, Inches(1.35), Inches(0.35), act.get("tag", f"Action {i}"), size=SZ_HEADER, color=theme["accent"] if i == 1 else theme["muted"], bold=True, line_spacing=ls)
        owner = str(act.get("owner", "[DATA NEEDED]"))
        if rows:
            add_text(slide, theme, act_x, dy, act_w, step - Inches(0.20), act["action"], size=SZ_HEADER, bold=True, line_spacing=1.0)
            add_text(slide, theme, act_x + act_w + Inches(0.2), dy + Inches(0.03), owner_w, step - Inches(0.20), owner, color=theme["muted"], line_spacing=1.0)
        else:
            add_text(slide, theme, act_x, dy, act_w, Inches(0.42), act["action"], size=SZ_HEADER, bold=True)
            add_text(slide, theme, act_x, dy + Inches(0.42), act_w, Inches(0.30), f"Owner: {owner}", color=theme["muted"])
        due_str = str(act.get("due", "[DATA NEEDED]"))
        add_text(slide, theme, due_x, dy, due_w, Inches(0.38), due_str, size=SZ_HEADER, color=theme["accent"] if i == 1 else theme["ink"], bold=(i == 1), align=PP_ALIGN.RIGHT, line_spacing=ls)
        add_rule(slide, M_LEFT, dy + step - (Inches(0.12) if rows else Inches(0.26)), CONTENT_W, theme["rule"], height_pt=0.5)
        dy += step
    if spec.get("ask"):
        # The ask sits directly under the actions it summarises, not adrift at the slide foot
        ask_y = dy + (Inches(0.02) if rows else -Inches(0.10))
        add_text(slide, theme, M_LEFT, ask_y, Inches(1.35), Inches(0.35), "Ask", size=SZ_HEADER, color=theme["accent"], bold=True)
        add_text(slide, theme, act_x, ask_y, CONTENT_W - Inches(1.45), Inches(0.45), spec["ask"], size=SZ_HEADER, bold=True)
    if facts and strip_kind == "criteria":
        # What the next step must show (no-data decks): short text columns, no boxes, no fills
        add_text(slide, theme, M_LEFT, facts_top, CONTENT_W, Inches(0.26), str(spec.get("criteria_heading", "What the next step must show")),
                 size=SZ_FOOTER, color=theme["muted"], bold=True)
        add_rule(slide, M_LEFT, facts_top + Inches(0.30), CONTENT_W, theme["rule"], height_pt=0.75)
        col_w = CONTENT_W / len(facts)
        for k, c in enumerate(facts):
            fx = int(M_LEFT + k * col_w)
            add_text(slide, theme, fx, facts_top + Inches(0.44), int(col_w - Inches(0.3)), Inches(0.32), str(c["heading"]),
                     size=SZ_HEADER, bold=True, color=theme["ink"])
            add_text(slide, theme, fx, facts_top + Inches(0.80), int(col_w - Inches(0.3)), Inches(0.50), str(c.get("text", "")),
                     color=theme["muted"], line_spacing=1.08)
    elif facts:
        # The numbers the decision rests on, restated from earlier slides: no boxes, no fills
        add_text(slide, theme, M_LEFT, facts_top, CONTENT_W, Inches(0.26), str(spec.get("facts_heading", "What the decision rests on")),
                 size=SZ_FOOTER, color=theme["muted"], bold=True)
        add_rule(slide, M_LEFT, facts_top + Inches(0.30), CONTENT_W, theme["rule"], height_pt=0.75)
        col_w = CONTENT_W / len(facts)
        for k, f in enumerate(facts):
            fx = int(M_LEFT + k * col_w)
            add_text(slide, theme, fx, facts_top + Inches(0.42), int(col_w - Inches(0.3)), Inches(0.50), str(f["value"]),
                     size=SZ_TITLE, bold=True, color=theme["ink"])
            add_text(slide, theme, fx, facts_top + Inches(0.92), int(col_w - Inches(0.3)), Inches(0.42), str(f["label"]),
                     color=theme["muted"], line_spacing=1.08)


def _clean_chart_chrome(chart, theme: dict[str, Any]) -> None:
    """Remove borders, legends, gridlines, and drop shadows from a native chart."""
    chart.has_title = False
    chart.has_legend = False
    try:
        chart.plots[0].gap_width = 70
    except Exception:
        pass
    try:
        chart_space = chart._chartSpace
        spPr = chart_space.find(qn("c:spPr"))
        if spPr is None:
            spPr = OxmlElement("c:spPr")
            chart_space.append(spPr)
        for child in list(spPr):
            spPr.remove(child)
        spPr.append(OxmlElement("a:noFill"))
        ln = OxmlElement("a:ln")
        ln.append(OxmlElement("a:noFill"))
        spPr.append(ln)
    except Exception:
        pass
    try:
        val_axis = chart.value_axis
        val_axis.has_major_gridlines = False
        val_axis.has_minor_gridlines = False
        val_axis.major_tick_mark = XL_TICK_MARK.NONE
        val_axis.format.line.fill.background()
    except Exception:
        pass
    try:
        cat_axis = chart.category_axis
        cat_axis.has_major_gridlines = False
        cat_axis.major_tick_mark = XL_TICK_MARK.NONE
        cat_axis.tick_labels.font.name = theme["font"]
        cat_axis.tick_labels.font.size = SZ_BODY
        cat_axis.tick_labels.font.color.rgb = theme["ink"]
        cat_axis.format.line.color.rgb = theme["rule"]
        cat_axis.format.line.width = Pt(0.75)
    except Exception:
        pass


def add_native_bar_chart(slide, theme, x, y, w, h, rows: list[tuple[str, float, str]], max_val: float, highlight: str | None = None, number_format: str | None = None):
    """Native editable horizontal bar chart (embedded Excel data)."""
    rev_rows = list(reversed(rows))  # PowerPoint plots index 0 at bottom
    data = CategoryChartData()
    data.categories = [r[0] for r in rev_rows]
    data.add_series("Value", [r[1] for r in rev_rows])
    gframe = slide.shapes.add_chart(XL_CHART_TYPE.BAR_CLUSTERED, x, y, w, h, data)
    chart = gframe.chart
    _clean_chart_chrome(chart, theme)
    chart.value_axis.visible = False
    chart.value_axis.maximum_scale = max(max_val * 1.18, 1.0)
    chart.value_axis.minimum_scale = min(0.0, min((r[1] for r in rows), default=0.0) * 1.18)

    plot = chart.plots[0]
    plot.has_data_labels = True
    dl = plot.data_labels
    dl.show_value = True
    dl.show_category_name = False
    dl.show_series_name = False
    if number_format:
        dl.number_format = number_format
        dl.number_format_is_linked = False
    dl.position = XL_LABEL_POSITION.OUTSIDE_END
    dl.font.name = theme["font"]
    dl.font.size = SZ_BODY
    dl.font.bold = False
    dl.font.color.rgb = theme["ink"]

    series = chart.series[0]
    for idx, (label, _, _) in enumerate(rev_rows):
        pt = series.points[idx]
        pt.format.fill.solid()
        is_hi = highlight is not None and label == highlight
        pt.format.fill.fore_color.rgb = theme["accent"] if is_hi else theme["bar_ctx"]
        pt.format.line.fill.background()
    return gframe


def waterfall_highlights(spec) -> set[str]:
    """Step labels that take the accent: those named in `highlight` (one label or a list).

    Without the field, the single largest step is highlighted, so a bridge never shows a row of
    accent bars. `"highlight": []` leaves every step gray."""
    deltas = [st for st in spec["steps"] if st.get("kind", "delta") == "delta"]
    if "highlight" not in spec or spec["highlight"] is None:
        if not deltas:
            return set()
        return {str(max(deltas, key=lambda st: abs(float(st.get("value") or 0)))["label"])}
    named = spec.get("highlight") or []
    named = {named} if isinstance(named, str) else {str(n) for n in named}
    steps = {str(st["label"]) for st in deltas}
    if named - steps:
        raise ValueError(f"waterfall highlight {sorted(named - steps)} is not a delta step. Choose from {sorted(steps)}")
    return named


def _delta_color(theme, named: set[str], label: str, val: float):
    """Only the highlighted steps take the accent. Every other step is gray."""
    return theme["accent"] if label in named else theme["muted"]


def render_waterfall(slide, theme, spec, page_num, default_source, frame=None):
    """Native editable Waterfall / Bridge chart (stacked column with transparent base)."""
    if frame is None:
        add_chrome(slide, theme, spec["title"], spec.get("source", default_source), page_num)
        if spec.get("chart_heading"):
            add_text(slide, theme, M_LEFT, Inches(1.56), CONTENT_W, Inches(0.3), spec["chart_heading"], size=SZ_HEADER, bold=True)

    steps = spec["steps"]  # [{"label": ..., "value": ..., "kind": "start|delta|total"}]
    wf_dec = label_decimals([float(st["value"]) for st in steps], spec)
    named = waterfall_highlights(spec)
    # Detect if the bridge crosses below zero (native stacked column hides negative segments)
    running = 0.0
    min_y = 0.0
    max_y = 0.0
    signed_spans: list[tuple[str, float, float, float, str]] = []  # (label, lo, hi, val, kind)
    for st in steps:
        val = float(st["value"])
        kind = st.get("kind", "delta")
        if kind in ("total", "start"):
            lo, hi = min(0.0, val), max(0.0, val)
            running = val
        else:
            new_run = running + val
            lo, hi = min(running, new_run), max(running, new_run)
            running = new_run
        min_y = min(min_y, lo)
        max_y = max(max_y, hi)
        signed_spans.append((st["label"], lo, hi, val, kind))

    if frame is not None:
        chart_layout.check_steps(theme, spec, frame, signed_spans, wf_dec, sys.modules[__name__])
        if min_y < 0:
            return chart_layout.signed_bridge(sys.modules[__name__], slide, theme, spec, frame,
                                              signed_spans, wf_dec, min_y, max_y)

    if min_y < 0:
        chart_h = Inches(4.05) if spec.get("note") else Inches(4.45)
        top_y = Inches(2.05)
        pad_span = max(max_y - min_y, 1.0) * 0.14
        lo_scale = min_y - pad_span
        hi_scale = max_y + pad_span
        span = max(hi_scale - lo_scale, 1e-9)
        y_of = lambda v: top_y + chart_h * (hi_scale - v) / span
        y0 = y_of(0.0)
        add_rule(slide, M_LEFT, int(round(y0)), CONTENT_W, theme["ink"], height_pt=1.0)
        n_s = len(signed_spans)
        slot_w = CONTENT_W / max(n_s, 1)
        bar_w = slot_w * 0.62
        after_levels: list[float] = []
        run_c = 0.0
        for i, (lbl, lo, hi, val, kind) in enumerate(signed_spans):
            run_c = val if kind in ("start", "total") else run_c + val
            after_levels.append(run_c)
            cx = M_LEFT + slot_w * (i + 0.5)
            bx = cx - bar_w / 2
            by_top = y_of(hi)
            by_bot = y_of(lo)
            bh = max(Inches(0.04), by_bot - by_top)
            bcol = theme["bar_total"] if kind in ("start", "total") else _delta_color(theme, named, str(lbl), val)
            add_rect(slide, int(round(bx)), int(round(by_top)), int(round(bar_w)), int(round(bh)), bcol)
            val_txt = format_value(val, spec, wf_dec, signed=(kind == "delta"))
            if bh >= Inches(0.36):
                add_text(slide, theme, int(round(bx)), int(round(by_top)), int(round(bar_w)), int(round(bh)), val_txt, size=SZ_BODY, color=RGBColor(0xFF, 0xFF, 0xFF), bold=(kind in ("start", "total") or val < 0), align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)
            else:
                ly_lbl = by_top - Inches(0.28) if val >= 0 else by_bot + Inches(0.04)
                add_text(slide, theme, int(round(bx - Inches(0.1))), int(round(ly_lbl)), int(round(bar_w + Inches(0.2))), Inches(0.24), val_txt, size=SZ_BODY, color=theme["ink"], bold=True, align=PP_ALIGN.CENTER)
            add_text(slide, theme, int(round(cx - slot_w / 2)), int(round(top_y + chart_h + Inches(0.08))), int(round(slot_w)), Inches(0.30), lbl, size=SZ_BODY, color=theme["ink"], align=PP_ALIGN.CENTER)
        for i in range(n_s - 1):
            ly = y_of(after_levels[i])
            x1 = M_LEFT + slot_w * (i + 0.5) + bar_w / 2
            x2 = M_LEFT + slot_w * (i + 1.5) - bar_w / 2
            add_line(slide, x1, ly, x2, ly, theme["muted"], width_pt=0.75, dashed=True)
        if spec.get("note"):
            add_text(slide, theme, M_LEFT, Inches(6.50), CONTENT_W, Inches(0.36), spec["note"], size=SZ_BODY, color=theme["muted"])
        return

    cats, base_vals, total_vals, pos_vals, neg_vals = [], [], [], [], []
    running = 0.0
    max_y = 0.0
    for st in steps:
        cats.append(st["label"])
        val = float(st["value"])
        kind = st.get("kind", "delta")
        if kind == "total" or kind == "start":
            base_vals.append(0.0)
            total_vals.append(val)
            pos_vals.append(0.0)
            neg_vals.append(0.0)
            running = val
            max_y = max(max_y, val)
        else:
            if val >= 0:
                base_vals.append(running)
                pos_vals.append(val)
                neg_vals.append(0.0)
                running += val
                max_y = max(max_y, running)
            else:
                new_run = running + val
                base_vals.append(max(0.0, new_run))
                pos_vals.append(0.0)
                neg_vals.append(abs(val))
                max_y = max(max_y, running)
                running = new_run
            total_vals.append(0.0)

    data = CategoryChartData()
    data.categories = cats
    data.add_series("Base", base_vals)
    data.add_series("Total", total_vals)
    data.add_series("Increase", pos_vals)
    data.add_series("Decrease", neg_vals)

    # Thin bars cannot hold a centered label (it spills out as white-on-white).
    # A hidden spacer stacked on top carries the label just above those bars instead.
    # Optional broken value axis: start the axis above zero so the deltas are readable.
    # Only valid if every bar starts above the axis; the break is drawn and disclosed.
    delta_bottoms = [base_vals[i] for i in range(len(cats)) if pos_vals[i] or neg_vals[i]]
    total_tops = [v for v in total_vals if v]
    lowest = min(delta_bottoms + total_tops, default=max_y)
    axis_from = float(spec.get("axis_from", 0) or 0)
    if axis_from and axis_from >= lowest:
        raise ValueError(f"waterfall axis_from ({axis_from}) must be below the lowest bar ({lowest})")
    span_y = max(max_y - axis_from, 1e-9)
    thin_cut = span_y * 0.08
    pad_h = span_y * 0.07
    thin_idx = {
        i for i in range(len(cats))
        if 0 < max(total_vals[i], pos_vals[i], neg_vals[i]) < thin_cut
    }
    pad_vals = [pad_h if i in thin_idx else 0.0 for i in range(len(cats))]
    if thin_idx:
        data.add_series("Label spacer (hidden)", pad_vals)

    chart_h = Inches(4.25) if spec.get("note") or axis_from else Inches(4.75)
    bracket = spec.get("bracket")
    chart_w = CONTENT_W - (Inches(1.9) if bracket else 0)
    bounds = frame.emu if frame else (M_LEFT, Inches(1.98), chart_w, chart_h)
    gframe = slide.shapes.add_chart(XL_CHART_TYPE.COLUMN_STACKED, *bounds, data)
    chart = gframe.chart
    _clean_chart_chrome(chart, theme)
    chart.plots[0].gap_width = 55
    chart.value_axis.visible = False
    y_min_scale = axis_from
    # Headroom only for labels that sit above thin bars; otherwise the tallest bar meets the heading
    label_tops = [base_vals[i] + max(total_vals[i], pos_vals[i], neg_vals[i]) + pad_h * 1.7 for i in thin_idx]
    top_needed = max([max_y] + label_tops)
    y_max_scale = axis_from + max((top_needed - axis_from) * 1.04, 1.0 if not axis_from else 0.0)
    chart.value_axis.minimum_scale = y_min_scale
    chart.value_axis.maximum_scale = y_max_scale

    # Series 0: Base (invisible)
    s_base = chart.series[0]
    s_base.format.fill.background()
    s_base.format.line.fill.background()

    # Series styling: Total=charcoal, steps gray; the highlighted step is recoloured per point below
    styles = [
        (1, theme["bar_total"]),
        (2, theme["muted"]),
        (3, theme["muted"]),
    ]
    for s_idx, col in styles:
        ser = chart.series[s_idx]
        ser.format.fill.solid()
        ser.format.fill.fore_color.rgb = col
        ser.format.line.fill.background()
        # Disable series-level data labels; add ONLY explicit non-zero point labels
        ser.has_data_labels = False
        vals = list(ser.values)
        for p_idx, v in enumerate(vals):
            if v and s_idx in (2, 3) and str(cats[p_idx]) in named:
                fill = ser.points[p_idx].format.fill
                fill.solid()
                fill.fore_color.rgb = _delta_color(theme, named, str(cats[p_idx]), v)
            if v == 0 or p_idx in thin_idx:
                continue
            _waterfall_label(ser.points[p_idx], v, s_idx, theme, RGBColor(0xFF, 0xFF, 0xFF), spec, wf_dec, Pt(17) if frame else SZ_BODY)

    if thin_idx:
        s_pad = chart.series[4]
        s_pad.format.fill.background()
        s_pad.format.line.fill.background()
        s_pad.has_data_labels = False
        for p_idx in sorted(thin_idx):
            for s_idx, arr in ((1, total_vals), (2, pos_vals), (3, neg_vals)):
                if arr[p_idx]:
                    _waterfall_label(s_pad.points[p_idx], arr[p_idx], s_idx, theme, theme["ink"], spec, wf_dec, Pt(17) if frame else SZ_BODY)

    if frame:
        chart.category_axis.tick_labels.font.size = Pt(17)
        return

    # Dashed step connectors between consecutive bars (per gates.md waterfall rule)
    n_steps = len(steps)
    if n_steps >= 2:
        # Match LibreOffice/PowerPoint default stacked-column plot margins inside chart frame
        px_left = M_LEFT + Inches(0.22)
        pw_plot = chart_w - Inches(0.44)
        py_top = Inches(2.08)
        ph_plot = chart_h - Inches(0.55)
        slot_w = pw_plot / n_steps
        bar_frac = 1.0 / (1.0 + 0.55)  # gap_width = 55%
        bar_w = slot_w * bar_frac
        run_after = []
        r = 0.0
        for st in steps:
            v = float(st["value"])
            if st.get("kind", "delta") in ("start", "total"):
                r = v
            else:
                r += v
            run_after.append(r)
        for i in range(n_steps - 1):
            level = run_after[i]
            ly = py_top + ph_plot * (1.0 - (max(y_min_scale, level) - y_min_scale) / (y_max_scale - y_min_scale))
            x1 = px_left + slot_w * (i + 0.5) + bar_w / 2
            x2 = px_left + slot_w * (i + 1.5) - bar_w / 2
            add_line(slide, x1, ly, x2, ly, theme["muted"], width_pt=0.75, dashed=True)

        def y_of(v: float) -> float:
            return py_top + ph_plot * (1.0 - (v - y_min_scale) / (y_max_scale - y_min_scale))

        if axis_from:
            # Break marks across every bar that starts at the axis, plus a plain disclosure
            plot_bottom = py_top + ph_plot
            for i, st in enumerate(steps):
                if st.get("kind", "delta") in ("start", "total"):
                    bx = px_left + slot_w * (i + 0.5) - bar_w / 2
                    brk = slide.shapes.add_shape(MSO_SHAPE.PARALLELOGRAM, int(bx - Inches(0.06)), int(plot_bottom - Inches(0.20)), int(bar_w + Inches(0.12)), Inches(0.08))
                    brk.fill.solid()
                    brk.fill.fore_color.rgb = theme["bg"]
                    brk.line.fill.background()
                    disable_shadow(brk)

        if bracket:
            # Total-change bracket to the right of the end bar: start level to end level
            start_v = float(steps[0]["value"])
            end_v = run_after[-1]
            delta = end_v - start_v
            bx = px_left + slot_w * (n_steps - 0.5) + bar_w / 2 + Inches(0.18)
            y_s, y_e = y_of(start_v), y_of(end_v)
            add_line(slide, px_left + slot_w * (n_steps - 0.5) - bar_w / 2, y_s, bx, y_s, theme["muted"], width_pt=0.75, dashed=True)
            add_line(slide, bx, y_s, bx, y_e, theme["ink"], width_pt=1.25)
            add_line(slide, bx - Inches(0.07), y_s, bx + Inches(0.07), y_s, theme["ink"], width_pt=1.25)
            add_line(slide, bx - Inches(0.07), y_e, bx + Inches(0.07), y_e, theme["ink"], width_pt=1.25)
            if isinstance(bracket, dict) and bracket.get("label"):
                b_txt = str(bracket["label"])
            else:
                pct = delta / start_v * 100.0 if start_v else 0.0
                b_txt = f"{format_value(delta, spec, wf_dec, signed=True)}\n({pct:+.1f}%)"
            add_text(slide, theme, int(bx + Inches(0.16)), int((y_s + y_e) / 2 - Inches(0.30)), Inches(1.55), Inches(0.62), b_txt,
                     size=SZ_HEADER, color=theme["accent"], bold=True, valign=MSO_ANCHOR.MIDDLE, line_spacing=1.05)

    note = spec.get("note", "")
    if axis_from:
        disclosure = f"Value axis starts at {format_value(axis_from, spec, wf_dec)}, not zero."
        note = f"{note} {disclosure}".strip()
    if note:
        add_text(slide, theme, M_LEFT, Inches(6.32), CONTENT_W, Inches(0.45), note, color=theme["muted"])


def _waterfall_label(pt, v, s_idx, theme, color, spec=None, decimals=None, size=SZ_BODY):
    """Write one explicit waterfall point label (Total plain, Increase +, Decrease -)."""
    spec = spec or {}
    dl = pt.data_label
    dl.position = XL_LABEL_POSITION.CENTER
    if decimals is None:
        decimals = label_decimals([v], spec)
    signed_v = -abs(v) if s_idx == 3 else abs(v)
    tf = dl.text_frame
    tf.text = format_value(signed_v, spec, decimals, signed=(s_idx == 2))
    p = tf.paragraphs[0]
    if p.runs:
        r = p.runs[0]
        r.font.name = theme["font"]
        r.font.size = size
        r.font.bold = s_idx in (1, 3)
        r.font.color.rgb = color


def render_series_view(slide, theme, spec, page_num, default_source):
    time_series.render(sys.modules[__name__], slide, theme, spec, page_num, default_source)


def render_line_chart(slide, theme, spec, page_num, default_source):
    values, _, _ = time_series.validate(spec)
    if (spec.get("first_forecast") is not None or any(None in v for v in values)
            or any(k in spec for k in ("gridlines", "show_scale", "events", "end_labels"))
            or any("label_points" in row for row in spec["series"])):
        return render_series_view(slide, theme, spec, page_num, default_source)
    return _render_classic_line(slide, theme, spec, page_num, default_source)


def _render_classic_line(slide, theme, spec, page_num, default_source):
    """Native editable multi-series line chart with direct end-labels and no legend."""
    footer = spec.get("source", default_source)
    min_val_cfg = spec.get("min_value")
    if min_val_cfg is not None and float(min_val_cfg) > 0 and "axis" not in footer.lower():
        unit = spec.get("unit", "")
        footer = f"{footer}  |  Y-axis starts at {min_val_cfg}{unit}"
    add_chrome(slide, theme, spec["title"], footer, page_num)
    if spec.get("chart_heading"):
        add_text(slide, theme, M_LEFT, Inches(1.56), Inches(10.0), Inches(0.3), spec["chart_heading"], size=SZ_HEADER, bold=True)

    categories = spec["categories"]
    series_list = spec["series"]  # [{"name": ..., "values": [...], "highlight": bool}]
    forecast_from = spec.get("forecast_from")  # optional 0-based category index of the last actual, shared by both segments
    has_forecast = forecast_from is not None and 0 < int(forecast_from) < len(categories) - 1
    f_idx = int(forecast_from) if has_forecast else -1

    data = CategoryChartData()
    data.categories = categories
    if has_forecast:
        for s in series_list:
            vals = [float(v) for v in s["values"]]
            act_vals = [vals[i] if i <= f_idx else None for i in range(len(vals))]
            fc_vals = [vals[i] if i >= f_idx else None for i in range(len(vals))]
            data.add_series(s["name"], act_vals)
            data.add_series(f"{s['name']} (forecast)", fc_vals)
    else:
        for s in series_list:
            data.add_series(s["name"], [float(v) for v in s["values"]])

    chart_w = Inches(9.35)
    chart_h = Inches(4.3) if spec.get("note") else Inches(4.75)

    # Shaded forecast zone sent behind the native chart frame
    if has_forecast:
        n_cats = max(len(categories) - 1, 1)
        px_l = M_LEFT + Inches(0.55)
        px_w = chart_w - Inches(0.82)
        fx = px_l + px_w * (f_idx / n_cats)
        fw = max(Inches(0.3), (px_l + px_w) - fx)
        fc_bg = add_rect(slide, int(round(fx)), Inches(2.05), int(round(fw)), chart_h - Inches(0.45), theme["track"])
        add_text(slide, theme, int(round(fx - Inches(0.68))), Inches(1.90), Inches(0.64), Inches(0.22), "Actual", size=SZ_FOOTER, color=theme["muted"], align=PP_ALIGN.RIGHT)
        add_text(slide, theme, int(round(fx + Inches(0.06))), Inches(1.90), Inches(0.95), Inches(0.22), "Forecast", size=SZ_FOOTER, color=theme["ink"], bold=True)
        # Keep shaded rectangle behind text & chart
        spTree = slide.shapes._spTree
        spTree.remove(fc_bg._element)
        spTree.insert(2, fc_bg._element)

    gframe = slide.shapes.add_chart(XL_CHART_TYPE.LINE, M_LEFT, Inches(2.0), chart_w, chart_h, data)
    chart = gframe.chart
    _clean_chart_chrome(chart, theme)
    direct_labels = bool(spec.get("direct_labels", False))
    if direct_labels:
        chart.value_axis.visible = False
        chart.value_axis.has_major_gridlines = False
    else:
        chart.value_axis.tick_labels.font.name = theme["font"]
        chart.value_axis.tick_labels.font.size = SZ_FOOTER
        chart.value_axis.tick_labels.font.color.rgb = theme["muted"]
        chart.value_axis.has_major_gridlines = True
        chart.value_axis.major_gridlines.format.line.color.rgb = theme["track"]
        chart.value_axis.major_gridlines.format.line.width = Pt(0.5)
    if "min_value" in spec:
        chart.value_axis.minimum_scale = float(spec["min_value"])
    if "max_value" in spec:
        chart.value_axis.maximum_scale = float(spec["max_value"])

    for idx, s_cfg in enumerate(series_list):
        is_hi = bool(s_cfg.get("highlight", False))
        line_col = theme["accent"] if is_hi else theme["rule"]
        line_w = Pt(2.75 if is_hi else 1.75)
        if has_forecast:
            ser_indices = [(idx * 2, False), (idx * 2 + 1, True)]
        else:
            ser_indices = [(idx, False)]
        for s_pos, is_dash in ser_indices:
            ser = chart.series[s_pos]
            ser.format.line.color.rgb = line_col
            ser.format.line.width = line_w
            ser.smooth = False
            if len(categories) == 1:
                # There is no line segment to show a single observation.
                ser.marker.style = XL_MARKER_STYLE.CIRCLE
                ser.marker.size = 9
                ser.marker.format.fill.solid()
                ser.marker.format.fill.fore_color.rgb = theme["accent"] if is_hi else theme["bar_total"]
            if is_dash:
                ln = ser.format.line._get_or_add_ln()
                for old_d in list(ln.findall(qn("a:prstDash"))):
                    ln.remove(old_d)
                prst = OxmlElement("a:prstDash")
                prst.set("val", "dash")
                ln.append(prst)
            if direct_labels and not is_dash:
                ser.has_data_labels = True
                dl = ser.data_labels
                dl.show_value = True
                dl.show_category_name = False
                dl.show_series_name = False
                dl.position = XL_LABEL_POSITION.ABOVE
                dl.font.name = theme["font"]
                dl.font.size = SZ_FOOTER
                dl.font.color.rgb = theme["accent"] if is_hi else theme["muted"]
                if categories and not has_forecast:
                    last_idx = len(categories) - 1
                    try:
                        dLbls = ser._element.find(qn("c:dLbls"))
                        if dLbls is not None:
                            dLbl = OxmlElement("c:dLbl")
                            idx_el = OxmlElement("c:idx")
                            idx_el.set("val", str(last_idx))
                            del_el = OxmlElement("c:delete")
                            del_el.set("val", "1")
                            dLbl.append(idx_el)
                            dLbl.append(del_el)
                            dLbls.insert(0, dLbl)
                    except Exception:
                        pass

    if spec.get("marks"):
        values, low, high = time_series.validate(spec)
        time_series.draw_marks(sys.modules[__name__], slide, theme, spec, gframe, values, low, high, 10, 12.5)

    # Right-side clean direct labels positioned vertically near actual final values
    lx = M_LEFT + chart_w + Inches(0.18)
    lw = SLIDE_W - M_RIGHT - lx
    y_min = float(spec.get("min_value", 0))
    y_max = float(spec.get("max_value", max(float(v) for s in series_list for v in s["values"])))
    if spec.get("marks"):
        y_min, y_max = low, high  # marks pin the axis to these limits
    y_span = max(y_max - y_min, 1e-9)
    plot_top = Inches(2.08)
    plot_bot = Inches(2.0) + chart_h - Inches(0.55)
    ranked = sorted(series_list, key=lambda s: -float(s["values"][-1]))
    used_y: list[float] = []
    min_gap = Inches(0.36)
    for s_cfg in ranked:
        is_hi = bool(s_cfg.get("highlight", False))
        end_v = float(s_cfg["values"][-1])
        end_str = int(round(end_v)) if abs(end_v - round(end_v)) < 1e-6 else end_v
        unit = spec.get("unit", "")
        frac = (end_v - y_min) / y_span
        ly = plot_bot - (plot_bot - plot_top) * frac - Inches(0.14)
        if used_y and ly < used_y[-1] + min_gap:
            ly = used_y[-1] + min_gap
        used_y.append(ly)
        add_text(
            slide,
            theme,
            lx,
            ly,
            lw,
            Inches(0.32),
            f"{s_cfg['name']} ({end_str}{unit})",
            size=SZ_BODY,
            color=theme["accent"] if is_hi else theme["muted"],
            bold=is_hi,
        )

    if spec.get("note"):
        add_text(slide, theme, M_LEFT, Inches(6.38), CONTENT_W, Inches(0.4), spec["note"], color=theme["muted"])


def render_matrix_2x2(slide, theme, spec, page_num, default_source):
    """Flat 2x2 strategic prioritization matrix (no rounded cards, no shadows)."""
    add_chrome(slide, theme, spec["title"], spec.get("source", default_source), page_num)

    mx = Inches(1.45)
    my = Inches(1.85)
    mw = Inches(8.1)
    mh = Inches(4.55)
    mid_x = mx + mw / 2
    mid_y = my + mh / 2

    # Subtle highlight fill on focus quadrant (default top-right)
    hi_q = spec.get("highlight_quadrant", "top_right")
    q_coords = {
        "top_left": (mx, my),
        "top_right": (mid_x, my),
        "bottom_left": (mx, mid_y),
        "bottom_right": (mid_x, mid_y),
    }
    if hi_q in q_coords:
        qx, qy = q_coords[hi_q]
        add_rect(slide, qx, qy, mw / 2, mh / 2, theme["track"])

    # Outer frame & center hairlines
    add_rule(slide, mx, my, mw, theme["rule"], height_pt=0.75)
    add_rule(slide, mx, my + mh, mw, theme["ink"], height_pt=1.0)
    add_rect(slide, mx, my, Pt(1.0), mh, theme["ink"])
    add_rect(slide, mx + mw, my, Pt(0.75), mh, theme["rule"])
    add_rule(slide, mx, mid_y, mw, theme["rule"], height_pt=0.75)
    add_rect(slide, mid_x, my, Pt(0.75), mh, theme["rule"])

    # Quadrant labels (tight widths so boxes never collide with dot labels)
    ql = spec.get("quadrant_labels", {})
    for q_key, (qx0, qy0) in (("top_left", (mx, my)), ("top_right", (mid_x, my)), ("bottom_left", (mx, mid_y)), ("bottom_right", (mid_x, mid_y))):
        q_col = theme["accent"] if q_key == hi_q else theme["muted"]
        add_text(slide, theme, qx0 + Inches(0.16), qy0 + Inches(0.12), Inches(1.2), Inches(0.24), ql.get(q_key, ""), size=SZ_FOOTER, color=q_col, bold=True)

    # Axis labels
    add_text(slide, theme, mx, my + mh + Inches(0.16), mw, Inches(0.28), spec.get("x_label", ""), size=SZ_BODY, color=theme["muted"], bold=True, align=PP_ALIGN.CENTER)
    add_text(slide, theme, Inches(0.55), my + Inches(1.85), Inches(0.85), Inches(0.85), spec.get("y_label", ""), size=SZ_BODY, color=theme["muted"], bold=True, align=PP_ALIGN.RIGHT, valign=MSO_ANCHOR.MIDDLE)   # flush to the axis: a label that wraps to three lines is not centred

    # Plot flat dots + smart non-overlapping labels (x, y in 0..100)
    dot_r = Inches(0.20)
    label_w = Inches(1.70)
    for pt in spec.get("points", []):
        xv = float(pt["x"])
        yv = float(pt["y"])
        px = mx + mw * (xv / 100.0) - dot_r / 2
        py = my + mh * (1.0 - yv / 100.0) - dot_r / 2
        is_hi = bool(pt.get("highlight", False))
        dot = slide.shapes.add_shape(MSO_SHAPE.OVAL, px, py, dot_r, dot_r)
        dot.fill.solid()
        dot.fill.fore_color.rgb = theme["accent"] if is_hi else theme["bar_ctx"]
        dot.line.fill.background()
        disable_shadow(dot)
        # Put label left of dot if near center hairline or right border
        put_left = (32.0 <= xv <= 50.0) or (xv >= 78.0)
        ly = py - Inches(0.03)
        lw_use = label_w
        if put_left:
            # Keep label vertically aligned with its dot; narrow width if next to a quadrant header
            if xv >= 50.0 and (yv >= 90.0 or 38.0 <= yv <= 52.0):
                hdr_right = mid_x + Inches(1.42)
                lw_use = max(Inches(0.95), min(label_w, px - Inches(0.08) - hdr_right))
            elif xv < 50.0 and (yv >= 90.0 or 38.0 <= yv <= 52.0):
                hdr_right = mx + Inches(1.42)
                lw_use = max(Inches(0.95), min(label_w, px - Inches(0.08) - hdr_right))
            lx = px - lw_use - Inches(0.08)
            lalign = PP_ALIGN.RIGHT
        else:
            lx = px + dot_r + Inches(0.08)
            lalign = PP_ALIGN.LEFT
        add_text(
            slide,
            theme,
            lx,
            ly,
            lw_use,
            Inches(0.28),
            pt["label"],
            size=SZ_BODY,
            color=theme["ink"],
            bold=is_hi,
            align=lalign,
        )

    # Right-side takeaway column
    rx = mx + mw + Inches(0.45)
    rw = SLIDE_W - M_RIGHT - rx
    if spec.get("side_heading"):
        add_text(slide, theme, rx, my, rw, Inches(0.35), spec["side_heading"], size=SZ_HEADER, bold=True)
    if spec.get("side_body"):
        add_text(slide, theme, rx, my + Inches(0.45), rw, Inches(3.8), spec["side_body"], size=SZ_BODY, color=theme["ink"])


_RAG_PALETTE = {
    "good": (RGBColor(0xDC, 0xFC, 0xE7), RGBColor(0x14, 0x53, 0x2D)),    # muted sage
    "warn": (RGBColor(0xFE, 0xF3, 0xC7), RGBColor(0x78, 0x35, 0x0F)),    # muted amber
    "bad": (RGBColor(0xFE, 0xE2, 0xE2), RGBColor(0x7F, 0x1D, 0x1D)),     # muted rose
    "neutral": (RGBColor(0xF1, 0xF5, 0xF9), RGBColor(0x33, 0x41, 0x55)), # muted slate
}


# Status words, by tone. A phrase is matched as whole words, longest first, so "not started" is
# not read as "started" and "on track" is not found inside "not on track". A spec can add its own
# words with "status_words": {"good": [...], "warn": [...], "bad": [...], "neutral": [...]}.
RAG_WORDS = {
    "bad": ("not on track", "off track", "behind schedule", "behind", "blocked", "delayed", "late", "overdue", "critical",
            "missed", "failed", "stopped", "stalled", "slipped"),
    "warn": ("follow-up", "follow up", "at risk", "watch", "in triage", "pending", "in review", "review", "partial",
             "slipping", "needs decision", "caution"),
    "good": ("ready", "on track", "ahead", "complete", "completed", "done", "live", "approved", "met", "on time",
             "on plan", "achieved", "delivered"),
    "neutral": ("not started", "not yet started", "planned", "scheduled", "not due", "on hold", "paused", "n/a", "tbc"),
}


def _classify_rag_cell(text: str, extra: dict | None = None) -> str | None:
    low = " ".join((text or "").lower().split())
    words = [(str(w).lower(), tone) for tone, ws in (extra or {}).items() if tone in _RAG_PALETTE for w in ws]
    words += [(w, tone) for tone, ws in RAG_WORDS.items() for w in ws]
    extra_n = sum(len(ws) for tone, ws in (extra or {}).items() if tone in _RAG_PALETTE)
    # The spec's own words win; after that the longest phrase wins.
    order = sorted(range(len(words)), key=lambda i: (i >= extra_n, -len(words[i][0])))
    for i in order:
        w, tone = words[i]
        if re.search(r"(?<![a-z])" + re.escape(w) + r"(?![a-z])", low):
            return tone
    return None


def rag_unread(spec: dict) -> list[str]:
    """Status cells whose word no tone is known for: they would be drawn without colour."""
    cols = spec.get("columns") or []
    out = []
    for r in spec.get("rows") or []:
        for c, val in zip(cols, r):
            if c.get("is_status") and str(val).strip() and not str(val).strip().startswith("[") \
                    and _classify_rag_cell(str(val), spec.get("status_words")) is None and str(val) not in out:
                out.append(str(val))
    return out


def render_rag_matrix(slide, theme, spec, page_num, default_source):
    """Flat consulting RAG / status matrix with meaningful status words inside tinted cells.

    Per references/gates.md: never put color names ('Green', 'Amber', 'Red') inside cells
    and avoid redundant color-word legends.
    """
    add_chrome(slide, theme, spec["title"], spec.get("source", default_source), page_num)
    cols = spec["columns"]  # [{"label": ..., "width": ..., "align": "left|center|right", "is_status": bool}]
    unread = rag_unread(spec)
    if unread:
        print(f"  check: slide {page_num} (rag_matrix): no colour is known for the status " + ", ".join(f'"{u}"' for u in unread)
              + ". It is drawn plain. Use a known word (see RAG_WORDS in build_deck.py) or add \"status_words\": {\"bad\": [...]} to the slide.")
    rows = spec["rows"]
    total_cw = sum(c["width"] for c in cols)
    col_pad = Inches(0.16)

    ty = Inches(1.75)
    cx = M_LEFT
    for idx, c in enumerate(cols):
        cw = CONTENT_W * (c["width"] / total_cw)
        align_s = c.get("align", "center" if c.get("is_status") else "left")
        align = PP_ALIGN.RIGHT if align_s == "right" else (PP_ALIGN.CENTER if align_s == "center" else PP_ALIGN.LEFT)
        px = cx + (col_pad / 2 if idx > 0 else 0)
        pw = max(Inches(0.3), cw - (col_pad if 0 < idx < len(cols) - 1 else col_pad / 2))
        add_text(slide, theme, px, ty, pw, Inches(0.28), c["label"], size=SZ_FOOTER, color=theme["muted"], bold=True, align=align)
        cx += cw
    add_rule(slide, M_LEFT, ty + Inches(0.32), CONTENT_W, theme["ink"], height_pt=1.0)
    ty += Inches(0.44)

    available_h = 3.85 if spec.get("note") else 4.45
    step = Inches(min(0.90, available_h / max(len(rows), 1)))
    cell_gap = Inches(0.06)      # a tinted cell starts 3 px under its row and the next starts 16 px under it, on the 8 px grid

    for r in rows:
        cx = M_LEFT
        for idx, (c, val) in enumerate(zip(cols, r)):
            cw = CONTENT_W * (c["width"] / total_cw)
            s_val = str(val)
            is_status = bool(c.get("is_status", False))
            tone = _classify_rag_cell(s_val, spec.get("status_words")) if is_status else None
            align_s = c.get("align", "center" if is_status else "left")
            align = PP_ALIGN.RIGHT if align_s == "right" else (PP_ALIGN.CENTER if align_s == "center" else PP_ALIGN.LEFT)
            px = cx + (col_pad / 2 if idx > 0 else 0)
            pw = max(Inches(0.3), cw - (col_pad if 0 < idx < len(cols) - 1 else col_pad / 2))
            if tone is not None:
                bg_col, fg_col = _RAG_PALETTE[tone]
                add_rect(slide, px, ty + cell_gap / 2, pw, step - Inches(1) / 6, bg_col)
                add_text(slide, theme, px, ty + cell_gap / 2, pw, step - Inches(1) / 6, s_val, size=SZ_FOOTER if len(rows) >= 7 else SZ_BODY, color=fg_col, bold=True, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)
            else:
                add_text(slide, theme, px, ty, pw, step - Inches(0.10), s_val, size=SZ_FOOTER if len(rows) >= 7 else SZ_BODY, color=theme["ink"], bold=(idx == 0), align=align, valign=MSO_ANCHOR.MIDDLE)
            cx += cw
        add_rule(slide, M_LEFT, ty + step - Inches(0.05), CONTENT_W, theme["rule"], height_pt=0.5)
        ty += step

    if spec.get("note"):
        note_y = min(ty + Inches(0.16), SLIDE_H - Inches(1.00))
        add_text(slide, theme, M_LEFT, note_y, CONTENT_W, Inches(0.45), spec["note"], size=SZ_BODY, color=theme["muted"])


def _series_key(slide, theme, x, y, items) -> None:
    """A one-line key where direct labels cannot be placed (native charts).
    It sits at the top left, where reading starts, and each name is written in its series colour."""
    for name, fill, ink in items:
        add_rect(slide, x, y + Inches(0.05), Inches(0.16), Inches(0.16), fill)
        w = Inches(_text_width_in(name, SZ_FOOTER.pt) + 0.25)
        add_text(slide, theme, x + Inches(0.22), y, w, Inches(0.26), name, size=SZ_FOOTER, color=ink, bold=True)
        x += Inches(0.22) + w + Inches(0.2)


def render_grouped_column(slide, theme, spec, page_num, default_source):
    """Flat Before-vs-After grouped vertical column chart with optional magnitude-shaded % change row.

    Supports optional native_chart: true for PowerPoint-editable Excel data.
    Replaces spaghetti stacked horizontal bars with connector lines:
    gray context bar ('before') vs single accent bar ('after'), direct labels above every bar,
    aligned category descriptors underneath, and an optional '% change' callout strip.
    """
    add_chrome(slide, theme, spec["title"], spec.get("source", default_source), page_num)
    if spec.get("chart_heading"):
        add_text(slide, theme, M_LEFT, Inches(1.56), Inches(8.8), Inches(0.28), spec["chart_heading"], size=SZ_BODY, color=theme["muted"])

    before_lbl = str(spec.get("before_label", "Before"))
    after_lbl = str(spec.get("after_label", "After"))
    accent_override = hex_to_rgb(spec["accent_color"]) if spec.get("accent_color") else theme["accent"]
    cats = spec["categories"]

    if spec.get("native_chart", False):
        data = CategoryChartData()
        data.categories = [str(c["label"]).replace("\n", " ") for c in cats]
        data.add_series(before_lbl, [float(c["before"]) for c in cats])
        data.add_series(after_lbl, [float(c["after"]) for c in cats])
        chart_h = Inches(4.25) if spec.get("note") else Inches(4.65)
        gframe = slide.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, M_LEFT, Inches(1.98), CONTENT_W, chart_h, data)
        chart = gframe.chart
        _clean_chart_chrome(chart, theme)
        chart.plots[0].gap_width = 90
        chart.value_axis.visible = False
        max_v = float(spec.get("max_value", max((max(float(c["before"]), float(c["after"])) for c in cats), default=1.0) * 1.18))
        chart.value_axis.minimum_scale = 0
        chart.value_axis.maximum_scale = max(max_v, 1.0)
        for s_idx, col in ((0, theme["rule"]), (1, accent_override)):
            ser = chart.series[s_idx]
            ser.format.fill.solid()
            ser.format.fill.fore_color.rgb = col
            ser.format.line.fill.background()
            ser.has_data_labels = True
            dl = ser.data_labels
            dl.show_value = True
            dl.show_category_name = False
            dl.show_series_name = False
            dl.position = XL_LABEL_POSITION.OUTSIDE_END
            dl.font.name = theme["font"]
            dl.font.size = SZ_FOOTER
            dl.font.bold = (s_idx == 1)
            dl.font.color.rgb = theme["ink"] if s_idx == 1 else theme["muted"]
        _series_key(slide, theme, M_LEFT, Inches(1.92), [(before_lbl, theme["bar_ctx"], theme["muted"]), (after_lbl, accent_override, accent_override)])
        if spec.get("note"):
            add_text(slide, theme, M_LEFT, Inches(6.36), CONTENT_W, Inches(0.36), spec["note"], size=SZ_BODY, color=theme["muted"])
        return


    cats = spec["categories"]
    n = max(len(cats), 1)
    max_val = float(spec.get("max_value", max((max(float(c["before"]), float(c["after"])) for c in cats), default=1.0)))
    safe_max = max(max_val * 1.12, 1e-9)

    has_delta = any(c.get("delta_pct") is not None for c in cats)
    chart_left = M_LEFT + (Inches(1.15) if has_delta else Inches(0.0))
    chart_w = SLIDE_W - M_RIGHT - chart_left
    base_y = Inches(4.52)
    plot_h = Inches(2.28)
    slot_w = chart_w / n
    pair_gap = Inches(0.05)
    bar_w = min(Inches(0.56), (slot_w - Inches(0.28) - pair_gap) / 2)

    # Subtle baseline axis rule
    add_rule(slide, chart_left, base_y, chart_w, theme["rule"], height_pt=1.0)

    max_abs_delta = max((abs(float(c["delta_pct"])) for c in cats if c.get("delta_pct") is not None), default=1.0)
    delta_y = Inches(5.88)

    if has_delta:
        add_text(
            slide, theme, M_LEFT, delta_y - Inches(0.05), Inches(1.10), Inches(0.50),
            spec.get("delta_label", "Change (%)"), size=SZ_FOOTER, color=theme["ink"], bold=True, valign=MSO_ANCHOR.MIDDLE,
        )

    for i, c in enumerate(cats):
        slot_cx = chart_left + slot_w * (i + 0.5)
        b_val = float(c["before"])
        a_val = float(c["after"])
        b_lbl = str(c.get("before_text", f"{b_val:.1f}" if b_val % 1 else f"{int(b_val)}"))
        a_lbl = str(c.get("after_text", f"{a_val:.1f}" if a_val % 1 else f"{int(a_val)}"))

        bx = slot_cx - pair_gap / 2 - bar_w
        ax = slot_cx + pair_gap / 2
        bh = max(Inches(0.04), plot_h * (b_val / safe_max)) if b_val > 0 else Inches(0.0)
        ah = max(Inches(0.04), plot_h * (a_val / safe_max)) if a_val > 0 else Inches(0.0)

        if b_val > 0:
            add_rect(slide, bx, base_y - bh, bar_w, bh, theme["rule"])
        add_text(slide, theme, bx, base_y - bh - Inches(0.28), bar_w, Inches(0.24), b_lbl, size=SZ_FOOTER, color=theme["muted"], align=PP_ALIGN.CENTER)

        if a_val > 0:
            add_rect(slide, ax, base_y - ah, bar_w, ah, accent_override)
        add_text(slide, theme, ax, base_y - ah - Inches(0.28), bar_w, Inches(0.24), a_lbl, size=SZ_FOOTER, color=theme["ink"], bold=True, align=PP_ALIGN.CENTER)
        if i == 0:
            # Name the two series on the first pair itself, so the eye never leaves the bars for a legend
            name_w = Inches(1.6)
            add_text(slide, theme, bx + bar_w - name_w, base_y - bh - Inches(0.56), name_w, Inches(0.26), before_lbl, size=SZ_FOOTER, color=theme["muted"], bold=True, align=PP_ALIGN.RIGHT)
            add_text(slide, theme, ax, base_y - ah - Inches(0.56), name_w, Inches(0.26), after_lbl, size=SZ_FOOTER, color=accent_override, bold=True)

        # Category label & short descriptor cleanly aligned beneath baseline (zero boxes, zero connectors)
        lbl_w = slot_w - Inches(0.12)
        lbl_x = slot_cx - lbl_w / 2
        add_text(slide, theme, lbl_x, base_y + Inches(0.14), lbl_w, Inches(0.42), str(c["label"]), size=SZ_FOOTER, color=theme["ink"], bold=True, align=PP_ALIGN.CENTER, line_spacing=1.06)
        if c.get("detail"):
            add_text(slide, theme, lbl_x, base_y + Inches(0.56), lbl_w, Inches(0.68), str(c["detail"]), size=SZ_FOOTER, color=theme["muted"], align=PP_ALIGN.CENTER, line_spacing=1.08)

        # % change row
        if c.get("delta_pct") is not None:
            dp = float(c["delta_pct"])
            pill_w = min(Inches(0.95), slot_w - Inches(0.22))
            pill_h = Inches(0.36)
            pill_x = slot_cx - pill_w / 2
            d_txt = str(c.get("delta_text", f"+{dp:.0f}%" if dp > 0 else f"{dp:.0f}%"))
            # Plain bold text (no pill): the accent marks the largest move only
            is_max = abs(dp) == max_abs_delta
            add_text(slide, theme, pill_x, delta_y, pill_w, pill_h, d_txt, size=SZ_BODY, color=theme["accent"] if is_max else theme["ink"], bold=True, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)

    if spec.get("note"):
        add_text(slide, theme, M_LEFT, Inches(6.48), CONTENT_W, Inches(0.32), spec["note"], size=SZ_BODY, color=theme["muted"])


def render_stacked_column(slide, theme, spec, page_num, default_source):
    """Flat 2-series stacked column chart with totals above bars and optional right-side CAGR callout.

    Supports optional native_chart: true for PowerPoint-editable Excel data.
    Designed for composition + trend stories (e.g., Domestic gray + Overseas accent) without cramming
    multiple tiny small-multiples charts onto one slide.
    """
    add_chrome(slide, theme, spec["title"], spec.get("source", default_source), page_num)
    if spec.get("chart_heading"):
        add_text(slide, theme, M_LEFT, Inches(1.56), Inches(8.6), Inches(0.30), spec["chart_heading"], size=SZ_HEADER, bold=True)
    if spec.get("chart_subheading"):
        add_text(slide, theme, M_LEFT, Inches(1.88), Inches(10.0), Inches(0.24), spec["chart_subheading"], size=SZ_FOOTER, color=theme["muted"])

    base_lbl = str(spec.get("base_label", "Base"))
    top_lbl = str(spec.get("top_label", "Highlight"))
    accent_override = hex_to_rgb(spec["accent_color"]) if spec.get("accent_color") else theme["accent"]

    cats = spec["categories"]
    base_vals = [float(v) for v in spec["base_values"]]
    top_vals = [float(v) for v in spec["top_values"]]
    totals = [b + t for b, t in zip(base_vals, top_vals)]
    max_tot = max(totals, default=1.0)
    safe_max = max(max_tot * 1.16, 1e-9)

    cagr = spec.get("cagr")  # optional {"label": "CAGR (2012-21)", "total": "-1%", "top": "6%", "base": "-4%"}
    has_cagr = bool(cagr)
    chart_left = M_LEFT
    native = bool(spec.get("native_chart", False))
    # Shape columns leave room on the right for the names of the two parts
    chart_w = Inches(10.15) if has_cagr else CONTENT_W if native else CONTENT_W - Inches(1.5)

    if native:
        data = CategoryChartData()
        data.categories = [str(c) for c in cats]
        data.add_series(base_lbl, base_vals)
        data.add_series(top_lbl, top_vals)
        chart_h = Inches(3.85) if spec.get("note") else Inches(4.25)
        gframe = slide.shapes.add_chart(XL_CHART_TYPE.COLUMN_STACKED, chart_left, Inches(2.14), chart_w, chart_h, data)
        chart = gframe.chart
        _clean_chart_chrome(chart, theme)
        chart.plots[0].gap_width = 70
        chart.value_axis.visible = False
        chart.value_axis.minimum_scale = 0
        chart.value_axis.maximum_scale = safe_max
        for s_idx, col, txt_col in ((0, theme["rule"], theme["ink"]), (1, accent_override, RGBColor(0xFF, 0xFF, 0xFF))):
            ser = chart.series[s_idx]
            ser.format.fill.solid()
            ser.format.fill.fore_color.rgb = col
            ser.format.line.fill.background()
            ser.has_data_labels = True
            dl = ser.data_labels
            dl.show_value = True
            dl.show_category_name = False
            dl.show_series_name = False
            dl.position = XL_LABEL_POSITION.CENTER
            dl.font.name = theme["font"]
            dl.font.size = SZ_FOOTER
            dl.font.bold = (s_idx == 1)
            dl.font.color.rgb = txt_col
        if not has_cagr:  # with a CAGR column the two parts are already named there, in their colours
            _series_key(slide, theme, SLIDE_W - M_RIGHT - Inches(2.90), Inches(1.58), [(top_lbl, accent_override, accent_override), (base_lbl, theme["rule"], theme["muted"])])
        if has_cagr:
            rx = chart_left + chart_w + Inches(0.32)
            rw = SLIDE_W - M_RIGHT - rx
            add_text(slide, theme, rx, Inches(2.26), rw, Inches(0.45), str(cagr.get("label", "CAGR")), size=SZ_FOOTER, color=theme["ink"], bold=True, align=PP_ALIGN.CENTER)
            if cagr.get("total"):
                add_text(slide, theme, rx, Inches(2.80), rw, Inches(0.34), str(cagr["total"]), size=SZ_HEADER, color=theme["ink"], bold=True, align=PP_ALIGN.CENTER)
            if cagr.get("top"):
                add_text(slide, theme, rx, Inches(3.45), rw, Inches(0.32), f"{top_lbl}: {cagr['top']}", size=SZ_FOOTER, color=accent_override, bold=True, align=PP_ALIGN.CENTER)
            if cagr.get("base"):
                add_text(slide, theme, rx, Inches(3.85), rw, Inches(0.32), f"{base_lbl}: {cagr['base']}", size=SZ_FOOTER, color=theme["muted"], bold=True, align=PP_ALIGN.CENTER)
        if spec.get("note"):
            add_text(slide, theme, M_LEFT, Inches(6.28), CONTENT_W, Inches(0.42), spec["note"], size=SZ_BODY, color=theme["muted"])
        return

    base_y = Inches(5.32)
    plot_h = Inches(2.85)
    n = max(len(cats), 1)
    slot_w = chart_w / n
    bar_w = min(Inches(0.68), slot_w * 0.62)

    add_rule(slide, chart_left, base_y, chart_w, theme["rule"], height_pt=1.0)

    for i, cat in enumerate(cats):
        cx = chart_left + slot_w * (i + 0.5)
        bx = cx - bar_w / 2
        bv = base_vals[i]
        tv = top_vals[i]
        bh = max(Inches(0.03), plot_h * (bv / safe_max)) if bv > 0 else Inches(0.0)
        th = max(Inches(0.03), plot_h * (tv / safe_max)) if tv > 0 else Inches(0.0)

        if bv > 0:
            add_rect(slide, bx, base_y - bh, bar_w, bh, theme["rule"])
        if tv > 0:
            add_rect(slide, bx, base_y - bh - th, bar_w, th, accent_override)

        tot_v = totals[i]
        tot_str = f"{int(round(tot_v))}" if abs(tot_v - round(tot_v)) < 1e-6 else f"{tot_v:.1f}"
        add_text(slide, theme, bx - Inches(0.06), base_y - bh - th - Inches(0.28), bar_w + Inches(0.12), Inches(0.24), tot_str, size=SZ_FOOTER, color=theme["ink"], bold=True, align=PP_ALIGN.CENTER)
        add_text(slide, theme, cx - slot_w / 2, base_y + Inches(0.12), slot_w, Inches(0.28), str(cat), size=SZ_FOOTER, color=theme["muted"], align=PP_ALIGN.CENTER)

    # Name the two parts right beside the last column, each in its own colour (no legend to look up)
    if base_vals and not has_cagr:
        last_x = chart_left + slot_w * (n - 0.5) + bar_w / 2 + Inches(0.10)
        end_bh = plot_h * (base_vals[-1] / safe_max)
        end_th = plot_h * (top_vals[-1] / safe_max)
        name_w = SLIDE_W - M_RIGHT - last_x
        add_text(slide, theme, last_x, base_y - end_bh - end_th / 2 - Inches(0.13), name_w, Inches(0.26), top_lbl, size=SZ_FOOTER, color=accent_override, bold=True, valign=MSO_ANCHOR.MIDDLE)
        add_text(slide, theme, last_x, base_y - end_bh / 2 - Inches(0.13), name_w, Inches(0.26), base_lbl, size=SZ_FOOTER, color=theme["muted"], bold=True, valign=MSO_ANCHOR.MIDDLE)

    # Optional right-side CAGR summary column aligned visually with total / top / base
    if has_cagr:
        rx = chart_left + chart_w + Inches(0.32)
        rw = SLIDE_W - M_RIGHT - rx
        add_text(slide, theme, rx, Inches(2.22), rw, Inches(0.45), str(cagr.get("label", "CAGR")), size=SZ_FOOTER, color=theme["ink"], bold=True, align=PP_ALIGN.CENTER)
        if cagr.get("total"):
            add_text(slide, theme, rx, Inches(2.74), rw, Inches(0.34), str(cagr["total"]), size=SZ_HEADER, color=theme["ink"], bold=True, align=PP_ALIGN.CENTER)
        last_bh = plot_h * (base_vals[-1] / safe_max) if base_vals else Inches(0.5)
        last_th = plot_h * (top_vals[-1] / safe_max) if top_vals else Inches(0.5)
        if cagr.get("top"):
            add_text(slide, theme, rx, base_y - last_bh - last_th / 2 - Inches(0.26), rw, Inches(0.52), f"{top_lbl}\n{cagr['top']}", size=SZ_BODY, color=accent_override, bold=True, align=PP_ALIGN.CENTER, line_spacing=1.0)
        if cagr.get("base"):
            add_text(slide, theme, rx, base_y - last_bh / 2 - Inches(0.26), rw, Inches(0.52), f"{base_lbl}\n{cagr['base']}", size=SZ_BODY, color=theme["muted"], bold=True, align=PP_ALIGN.CENTER, line_spacing=1.0)

    if spec.get("note"):
        add_text(slide, theme, M_LEFT, Inches(6.28), CONTENT_W, Inches(0.42), spec["note"], size=SZ_BODY, color=theme["muted"])


def render_dumbbell(slide, theme, spec, page_num, default_source):
    """Connected dot plot (dumbbell chart) for compact 2-period change comparisons across 6-12 rows."""
    add_chrome(slide, theme, spec["title"], spec.get("source", default_source), page_num)
    if spec.get("chart_heading"):
        add_text(slide, theme, M_LEFT, Inches(1.56), Inches(8.6), Inches(0.28), spec["chart_heading"], size=SZ_HEADER, bold=True)

    before_lbl = str(spec.get("before_label", "Before"))
    after_lbl = str(spec.get("after_label", "After"))
    unit = str(spec.get("unit", ""))
    rows = spec["rows"]  # [{"label": ..., "before": ..., "after": ..., "delta_label": ...}]

    all_vals = [float(r["before"]) for r in rows] + [float(r["after"]) for r in rows]
    min_v = float(spec.get("min_value", 0.0))
    max_v = float(spec.get("max_value", max(all_vals, default=1.0) * 1.12))
    span = max(max_v - min_v, 1e-9)

    longest_lbl = max((len(str(r["label"])) for r in rows), default=10)
    label_w = Inches(min(3.15, max(1.85, longest_lbl * 0.095 + 0.25)))
    delta_w = Inches(1.05)
    plot_x = M_LEFT + label_w + Inches(0.55)
    plot_w = SLIDE_W - M_RIGHT - plot_x - delta_w - Inches(0.55)
    delta_x = SLIDE_W - M_RIGHT - delta_w

    # Subtle header for delta column
    add_text(slide, theme, delta_x, Inches(1.94), delta_w, Inches(0.24), spec.get("delta_heading", "Change"), size=SZ_FOOTER, color=theme["muted"], bold=True, align=PP_ALIGN.RIGHT)
    add_rule(slide, M_LEFT, Inches(2.20), CONTENT_W, theme["ink"], height_pt=0.75)

    n = max(len(rows), 1)
    available_h = 3.80 if spec.get("note") else 4.25
    step = Inches(min(0.68, available_h / n))
    dot_d = Inches(0.20)
    ty = Inches(2.50)
    row_font = SZ_FOOTER if n >= 9 else SZ_BODY

    any_hi = any(r.get("highlight") for r in rows)
    for r_idx, r in enumerate(rows):
        bv = float(r["before"])
        av = float(r["after"])
        hi_row = bool(r.get("highlight", False))
        # When one row is the point, only its end dot takes the accent
        after_col = theme["accent"] if hi_row or not any_hi else theme["bar_total"]
        cy = ty + step / 2
        bx = plot_x + plot_w * max(0.0, min(1.0, (bv - min_v) / span))
        ax = plot_x + plot_w * max(0.0, min(1.0, (av - min_v) / span))

        add_text(slide, theme, M_LEFT, ty, label_w, step - Inches(0.06), str(r["label"]), size=row_font, color=theme["ink"], bold=hi_row, valign=MSO_ANCHOR.MIDDLE)

        # Connecting line between before & after dots
        if abs(ax - bx) > Inches(0.02):
            add_line(slide, min(bx, ax), cy, max(bx, ax), cy, theme["accent"] if hi_row else theme["rule"], width_pt=2.5 if hi_row else 2.0)

        # Draw before (gray) then after (accent) dot on top
        bd = slide.shapes.add_shape(MSO_SHAPE.OVAL, int(round(bx - dot_d / 2)), int(round(cy - dot_d / 2)), dot_d, dot_d)
        bd.fill.solid()
        bd.fill.fore_color.rgb = theme["muted"]
        bd.line.fill.background()
        disable_shadow(bd)

        ad = slide.shapes.add_shape(MSO_SHAPE.OVAL, int(round(ax - dot_d / 2)), int(round(cy - dot_d / 2)), dot_d, dot_d)
        ad.fill.solid()
        ad.fill.fore_color.rgb = after_col
        ad.line.fill.background()
        disable_shadow(ad)
        if r_idx == 0:
            # Name the two dots on the first row itself instead of in a legend
            name_w, name_y = Inches(1.7), ty - Inches(0.20)
            left_x, right_x = min(bx, ax), max(bx, ax)
            left_is_before = bx <= ax
            if abs(ax - bx) < Inches(0.02):
                add_text(slide, theme, ax - name_w / 2, name_y, name_w, Inches(0.24), f"{before_lbl} = {after_lbl}", size=SZ_FOOTER, color=theme["muted"], bold=True, align=PP_ALIGN.CENTER)
            else:
                add_text(slide, theme, left_x - name_w + dot_d / 2, name_y, name_w, Inches(0.24), before_lbl if left_is_before else after_lbl, size=SZ_FOOTER, color=theme["muted"] if left_is_before else after_col, bold=True, align=PP_ALIGN.RIGHT)
                add_text(slide, theme, right_x - dot_d / 2, name_y, name_w, Inches(0.24), after_lbl if left_is_before else before_lbl, size=SZ_FOOTER, color=after_col if left_is_before else theme["muted"], bold=True)

        # Smart non-overlapping outside labels
        b_txt = f"{int(round(bv))}{unit}" if abs(bv - round(bv)) < 1e-6 else f"{bv:.1f}{unit}"
        a_txt = f"{int(round(av))}{unit}" if abs(av - round(av)) < 1e-6 else f"{av:.1f}{unit}"
        val_w = Inches(0.56)
        if b_txt == a_txt:
            # No change: one dot, one label
            add_text(slide, theme, ax + dot_d / 2 + Inches(0.05), cy - Inches(0.14), val_w, Inches(0.28), a_txt, size=SZ_FOOTER, color=theme["ink"], bold=True, align=PP_ALIGN.LEFT, valign=MSO_ANCHOR.MIDDLE)
        elif av >= bv:
            add_text(slide, theme, bx - dot_d / 2 - val_w - Inches(0.05), cy - Inches(0.14), val_w, Inches(0.28), b_txt, size=SZ_FOOTER, color=theme["muted"], align=PP_ALIGN.RIGHT, valign=MSO_ANCHOR.MIDDLE)
            add_text(slide, theme, ax + dot_d / 2 + Inches(0.05), cy - Inches(0.14), val_w, Inches(0.28), a_txt, size=SZ_FOOTER, color=theme["ink"], bold=True, align=PP_ALIGN.LEFT, valign=MSO_ANCHOR.MIDDLE)
        else:
            add_text(slide, theme, ax - dot_d / 2 - val_w - Inches(0.05), cy - Inches(0.14), val_w, Inches(0.28), a_txt, size=SZ_FOOTER, color=theme["ink"], bold=True, align=PP_ALIGN.RIGHT, valign=MSO_ANCHOR.MIDDLE)
            add_text(slide, theme, bx + dot_d / 2 + Inches(0.05), cy - Inches(0.14), val_w, Inches(0.28), b_txt, size=SZ_FOOTER, color=theme["muted"], align=PP_ALIGN.LEFT, valign=MSO_ANCHOR.MIDDLE)

        diff = av - bv
        default_d = f"{'+' if diff > 0 else ''}{int(round(diff)) if abs(diff - round(diff)) < 1e-6 else f'{diff:.1f}'}{unit}"
        d_txt = str(r.get("delta_label", default_d))
        add_text(slide, theme, delta_x, ty, delta_w, step - Inches(0.06), d_txt, size=row_font, color=theme["accent"] if hi_row else theme["ink"], bold=hi_row, align=PP_ALIGN.RIGHT, valign=MSO_ANCHOR.MIDDLE)

        add_rule(slide, M_LEFT, ty + step - Inches(0.04), CONTENT_W, theme["track"], height_pt=0.5)
        ty += step

    if spec.get("note"):
        note_y = min(ty + Inches(0.14), SLIDE_H - Inches(0.98))
        add_text(slide, theme, M_LEFT, note_y, CONTENT_W, Inches(0.42), spec["note"], size=SZ_BODY, color=theme["muted"])


def render_bullet(slide, theme, spec, page_num, default_source):
    """Flat executive bullet chart: actual bar + vertical target line + muted performance bands."""
    add_chrome(slide, theme, spec["title"], spec.get("source", default_source), page_num)
    if spec.get("chart_heading"):
        add_text(slide, theme, M_LEFT, Inches(1.56), Inches(9.0), Inches(0.28), spec["chart_heading"], size=SZ_HEADER, bold=True)

    rows = spec["rows"]  # [{"label": ..., "actual": ..., "target": ..., "unit": ..., "highlight": bool}]
    max_actual = max((float(r["actual"]) for r in rows), default=1.0)
    max_target = max((float(r["target"]) for r in rows), default=1.0)
    spec_max = float(spec.get("max_value", max(max_actual, max_target) * 1.15))
    max_val = max(spec_max, max_actual * 1.06)
    safe_max = max(max_val, 1e-9)
    unit = str(spec.get("unit", ""))

    longest_lbl = max((len(str(r["label"])) for r in rows), default=10)
    label_w = Inches(min(3.15, max(2.0, longest_lbl * 0.095 + 0.25)))
    stats_w = Inches(1.85)
    bar_x = M_LEFT + label_w + Inches(0.18)
    bar_w = SLIDE_W - M_RIGHT - bar_x - stats_w - Inches(0.20)
    stats_x = SLIDE_W - M_RIGHT - stats_w

    # Compact legend row
    add_text(slide, theme, bar_x, Inches(1.94), bar_w, Inches(0.24), spec.get("scale_note", "Bar = actual  |  Vertical line = target"), size=SZ_FOOTER, color=theme["muted"])
    add_text(slide, theme, stats_x, Inches(1.94), stats_w, Inches(0.24), "Actual / Target", size=SZ_FOOTER, color=theme["muted"], bold=True, align=PP_ALIGN.RIGHT)
    add_rule(slide, M_LEFT, Inches(2.20), CONTENT_W, theme["ink"], height_pt=0.75)

    n = max(len(rows), 1)
    available_h = 3.80 if spec.get("note") else 4.25
    step = Inches(min(0.76, available_h / n))
    band_h = Inches(0.36)
    actual_h = Inches(0.18)
    ty = Inches(2.38)
    row_font = SZ_FOOTER if n >= 8 else SZ_BODY

    # Optional muted range bands (e.g. [0.6, 0.85, 1.0] of max_val)
    band_stops = spec.get("ranges")  # e.g., [60, 85, 100]
    band_colors = [RGBColor(0xE2, 0xE8, 0xF0), RGBColor(0xEE, 0xF2, 0xF6), RGBColor(0xF8, 0xFA, 0xFC)]

    # Where the author marks a row, only that row carries the accent. With no row marked, every row below its
    # target does, which is the chart's own reading; more than three of those would be the accent in too many places.
    marked = any("highlight" in r for r in rows)
    for r in rows:
        av = float(r["actual"])
        tv = float(r["target"])
        is_hi = bool(r.get("highlight")) if marked else av < tv
        cy = ty + step / 2

        add_text(slide, theme, M_LEFT, ty, label_w, step - Inches(0.06), str(r["label"]), size=row_font, color=theme["ink"], bold=is_hi, valign=MSO_ANCHOR.MIDDLE)

        # Performance context track / stepped qualitative bands
        if band_stops:
            prev_x = bar_x
            for bi, stop in enumerate(band_stops[:3]):
                end_x = bar_x + bar_w * max(0.0, min(1.0, float(stop) / safe_max))
                if end_x > prev_x:
                    add_rect(slide, prev_x, cy - band_h / 2, end_x - prev_x, band_h, band_colors[bi])
                prev_x = end_x
        else:
            add_rect(slide, bar_x, cy - band_h / 2, bar_w, band_h, theme["track"])

        # Actual bar (accent when flagged below target / highlight, else charcoal)
        if av > 0:
            aw = max(Inches(0.04), bar_w * max(0.0, min(1.0, av / safe_max)))
            add_rect(slide, bar_x, cy - actual_h / 2, aw, actual_h, theme["accent"] if is_hi else theme["bar_ctx"])

        # Vertical target marker line
        tx_m = bar_x + bar_w * max(0.0, min(1.0, tv / safe_max))
        add_rect(slide, tx_m - Pt(1.0), cy - band_h / 2 - Inches(0.05), Pt(2.0), band_h + Inches(0.10), theme["ink"])

        a_str = f"{int(round(av))}{unit}" if abs(av - round(av)) < 1e-6 else f"{av:.1f}{unit}"
        t_str = f"{int(round(tv))}{unit}" if abs(tv - round(tv)) < 1e-6 else f"{tv:.1f}{unit}"
        add_text(slide, theme, stats_x, ty, stats_w, step - Inches(0.06), f"{a_str} / {t_str}", size=row_font, color=theme["accent"] if is_hi else theme["ink"], bold=is_hi, align=PP_ALIGN.RIGHT, valign=MSO_ANCHOR.MIDDLE)

        add_rule(slide, M_LEFT, ty + step - Inches(0.04), CONTENT_W, theme["track"], height_pt=0.5)
        ty += step

    if spec.get("note"):
        note_y = min(ty + Inches(0.14), SLIDE_H - Inches(0.98))
        add_text(slide, theme, M_LEFT, note_y, CONTENT_W, Inches(0.42), spec["note"], size=SZ_BODY, color=theme["muted"])


def render_diverging_bar(slide, theme, spec, page_num, default_source):
    """Flat diverging Likert / sentiment stacked horizontal bar chart centered on neutral split.

    Shows positive segments stacked left of center (muted slate/blue ramp) and negative segments
    stacked right of center (muted rose/crimson ramp), outer totals on both ends, and an optional
    dashed highlight outline around the focal row.
    """
    add_chrome(slide, theme, spec["title"], spec.get("source", default_source), page_num)
    if spec.get("chart_heading"):
        add_text(slide, theme, M_LEFT, Inches(1.56), CONTENT_W, Inches(0.28), spec["chart_heading"], size=SZ_HEADER, bold=True)

    pos_labels = spec["pos_labels"]  # ordered outer-left -> near-center (e.g. ["Definitely would", "Probably would", "Might consider"])
    neg_labels = spec["neg_labels"]  # ordered near-center -> outer-right (e.g. ["Probably would not", "Definitely would not"])
    rows = spec["rows"]              # [{"label": ..., "pos": [...], "neg": [...], "highlight": bool}]

    # One side is context in greys. The side the title is about (`focus_side`, default "neg")
    # takes steps of the single accent. On both sides the strongest answer is the darkest.
    white = RGBColor(0xFF, 0xFF, 0xFF)
    focus_side = spec.get("focus_side", "neg")
    if focus_side not in ("pos", "neg"):
        raise ValueError('diverging_bar focus_side must be "pos" or "neg"')

    def ramp(n: int, focal: bool):
        if focal:
            steps = [theme["accent"], lighter(theme["accent"], 0.45), lighter(theme["accent"], 0.72)]
            inks = [white, white, theme["ink"]]
        else:
            steps = [theme["bar_total"], theme["bar_ctx"], theme["rule"]]
            inks = [white, theme["ink"], theme["ink"]]
        if n == 2:
            steps, inks = [steps[0], steps[1]], [inks[0], inks[1]]
        return steps[:max(n, 1)] + [steps[-1]] * max(0, n - 3), inks[:max(n, 1)] + [inks[-1]] * max(0, n - 3)

    # pos lists run outer -> centre, neg lists run centre -> outer
    pos_ramp, pos_text = ramp(len(pos_labels), focus_side == "pos")
    neg_ramp, neg_text = (list(reversed(part)) for part in ramp(len(neg_labels), focus_side == "neg"))

    longest_lbl = max((len(str(r["label"])) for r in rows), default=12)
    label_w = Inches(min(2.65, max(1.65, longest_lbl * 0.088 + 0.18)))
    bar_area_x = M_LEFT + label_w + Inches(0.45)
    bar_area_w = SLIDE_W - M_RIGHT - bar_area_x - Inches(0.48)
    max_pos = max((sum(float(v) for v in r["pos"]) for r in rows), default=50.0)
    max_neg = max((sum(float(v) for v in r["neg"]) for r in rows), default=50.0)
    max_side = max(max_pos, max_neg, 1.0) * 1.02
    center_x = bar_area_x + bar_area_w / 2
    half_w = bar_area_w / 2

    # Compact inline swatch legend above bars (pos left, neg right)
    leg_y = Inches(1.96)
    n_pos = len(pos_labels)
    n_neg = len(neg_labels)
    sw_pos_w = half_w / max(n_pos, 1)
    for i, lbl in enumerate(pos_labels):
        col = pos_ramp[min(i, len(pos_ramp) - 1)]
        sx = bar_area_x + i * sw_pos_w
        add_rect(slide, int(round(sx + Inches(0.06))), leg_y + Inches(0.05), Inches(0.14), Inches(0.14), col)
        add_text(slide, theme, int(round(sx + Inches(0.24))), leg_y, int(round(sw_pos_w - Inches(0.26))), Inches(0.28), lbl, size=SZ_FOOTER, color=theme["muted"], valign=MSO_ANCHOR.MIDDLE)
    sw_neg_w = half_w / max(n_neg, 1)
    for i, lbl in enumerate(neg_labels):
        col = neg_ramp[min(i, len(neg_ramp) - 1)]
        sx = center_x + i * sw_neg_w
        add_rect(slide, int(round(sx + Inches(0.08))), leg_y + Inches(0.05), Inches(0.14), Inches(0.14), col)
        add_text(slide, theme, int(round(sx + Inches(0.26))), leg_y, int(round(sw_neg_w - Inches(0.28))), Inches(0.28), lbl, size=SZ_FOOTER, color=theme["muted"], valign=MSO_ANCHOR.MIDDLE)

    top_y = Inches(2.38)
    n = max(len(rows), 1)
    avail_h = 3.75 if spec.get("note") else 4.25
    step = Inches(min(0.56, avail_h / n))
    bar_h = step * 0.62
    row_font = SZ_FOOTER if n >= 7 else SZ_BODY

    # Center split hairline
    add_rect(slide, int(round(center_x - Pt(0.75))), int(round(top_y - Inches(0.06))), Pt(1.5), int(round(step * n + Inches(0.12))), theme["ink"])

    for r_idx, r in enumerate(rows):
        ry = top_y + r_idx * step
        cy = ry + step / 2
        is_hi = bool(r.get("highlight", False))
        p_vals = [float(v) for v in r["pos"]]
        n_vals = [float(v) for v in r["neg"]]

        if is_hi:
            # Subtle dashed highlight border framing the focal row
            hl_box = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, M_LEFT - Inches(0.06), int(round(ry + Inches(0.02))), CONTENT_W + Inches(0.12), int(round(step - Inches(0.04))))
            hl_box.fill.background()
            hl_box.line.color.rgb = theme["ink"]
            hl_box.line.width = Pt(1.0)
            ln = hl_box._element.find(qn("p:spPr")).find(qn("a:ln"))
            if ln is not None:
                prst = OxmlElement("a:prstDash")
                prst.set("val", "dash")
                ln.append(prst)
            disable_shadow(hl_box)

        add_text(slide, theme, M_LEFT, ry, label_w, step, str(r["label"]), size=row_font, color=theme["ink"], bold=is_hi, valign=MSO_ANCHOR.MIDDLE)

        # Stack positive segments leftward from center (last pos_label closest to center)
        cur_x = center_x
        for i in range(len(p_vals) - 1, -1, -1):
            v = p_vals[i]
            if v <= 0:
                continue
            seg_w = half_w * (v / max_side)
            cur_x -= seg_w
            add_rect(slide, int(round(cur_x)), int(round(cy - bar_h / 2)), int(round(seg_w)), int(round(bar_h)), pos_ramp[min(i, len(pos_ramp) - 1)])
            if seg_w >= Inches(0.32):
                add_text(slide, theme, int(round(cur_x)), int(round(cy - bar_h / 2)), int(round(seg_w)), int(round(bar_h)), f"{int(round(v))}", size=SZ_FOOTER, color=pos_text[min(i, len(pos_text) - 1)], align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)
        p_tot = sum(p_vals)
        add_text(slide, theme, int(round(cur_x - Inches(0.42))), ry, Inches(0.36), step, f"{int(round(p_tot))}", size=SZ_FOOTER, color=theme["ink"], bold=is_hi, align=PP_ALIGN.RIGHT, valign=MSO_ANCHOR.MIDDLE)

        # Stack negative segments rightward from center (first neg_label closest to center)
        cur_x = center_x
        for i, v in enumerate(n_vals):
            if v <= 0:
                continue
            seg_w = half_w * (v / max_side)
            add_rect(slide, int(round(cur_x)), int(round(cy - bar_h / 2)), int(round(seg_w)), int(round(bar_h)), neg_ramp[min(i, len(neg_ramp) - 1)])
            if seg_w >= Inches(0.32):
                add_text(slide, theme, int(round(cur_x)), int(round(cy - bar_h / 2)), int(round(seg_w)), int(round(bar_h)), f"{int(round(v))}", size=SZ_FOOTER, color=neg_text[min(i, len(neg_text) - 1)], align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)
            cur_x += seg_w
        n_tot = sum(n_vals)
        add_text(slide, theme, int(round(cur_x + Inches(0.06))), ry, Inches(0.38), step, f"{int(round(n_tot))}", size=SZ_FOOTER, color=theme["ink"], bold=is_hi, align=PP_ALIGN.LEFT, valign=MSO_ANCHOR.MIDDLE)

    if spec.get("note"):
        note_y = min(top_y + step * n + Inches(0.16), SLIDE_H - Inches(0.98))
        add_text(slide, theme, M_LEFT, note_y, CONTENT_W, Inches(0.42), spec["note"], size=SZ_BODY, color=theme["muted"])


def _draw_harvey_ball(slide, theme, cx, cy, diameter, score: int, highlight: bool = False) -> None:
    """Draw a crisp flat vector Harvey ball for score in {0, 25, 50, 75, 100} (no font glyph hacks)."""
    x = int(round(cx - diameter / 2))
    y = int(round(cy - diameter / 2))
    d = int(round(diameter))
    fill_col = theme["accent"] if highlight else theme["ink"]

    ring = slide.shapes.add_shape(MSO_SHAPE.OVAL, x, y, d, d)
    if score >= 100:
        ring.fill.solid()
        ring.fill.fore_color.rgb = fill_col
    else:
        ring.fill.solid()
        ring.fill.fore_color.rgb = theme["bg"]
    ring.line.color.rgb = fill_col
    ring.line.width = Pt(1.25)
    disable_shadow(ring)

    if 0 < score < 100:
        # Pie sector clockwise from 12 o'clock (-90 deg in OOXML adj1/adj2 -> degrees * 60000)
        sweep_deg = 90 if score <= 25 else (180 if score <= 50 else 270)
        pie = slide.shapes.add_shape(MSO_SHAPE.PIE, x, y, d, d)
        pie.fill.solid()
        pie.fill.fore_color.rgb = fill_col
        pie.line.fill.background()
        # Start at top (-90 deg = 270 deg), end at 270 + sweep (mod 360)
        pie.adjustments[0] = (-90.0) * 1.0  # python-pptx PIE adjustments are degrees in [-360..360] or ratio depending on version
        # Set exact OOXML angle attributes so PowerPoint & LibreOffice match reliably
        prst = pie._element.find(qn("p:spPr")).find(qn("a:prstGeom"))
        if prst is not None:
            avLst = prst.find(qn("a:avLst"))
            if avLst is not None:
                prst.remove(avLst)
            avLst = OxmlElement("a:avLst")
            for name, val in (("adj1", 16200000), ("adj2", (16200000 + sweep_deg * 60000) % 21600000)):
                gd = OxmlElement("a:gd")
                gd.set("name", name)
                gd.set("fmla", f"val {val}")
                avLst.append(gd)
            prst.append(avLst)
        disable_shadow(pie)


def render_harvey_matrix(slide, theme, spec, page_num, default_source):
    """Flat consulting Harvey-ball comparison matrix (0/25/50/75/100 vector circles)."""
    add_chrome(slide, theme, spec["title"], spec.get("source", default_source), page_num)
    criteria = spec["criteria"]  # ["Cost", "Speed", "Security", ...]
    options = spec["options"]    # [{"name": "Vendor A", "scores": [100, 75, 50], "note": "...", "highlight": bool}]
    has_notes = any(o.get("note") for o in options)

    name_w = Inches(2.55)
    note_w = Inches(3.05) if has_notes else Inches(0.0)
    grid_w = CONTENT_W - name_w - note_w
    col_w = grid_w / max(len(criteria), 1)
    gx = M_LEFT + name_w

    hdr_y = Inches(1.75)
    add_text(slide, theme, M_LEFT, hdr_y, name_w - Inches(0.1), Inches(0.32), spec.get("row_heading", "Option"), size=SZ_FOOTER, color=theme["muted"], bold=True)
    for i, crit in enumerate(criteria):
        add_text(slide, theme, int(round(gx + i * col_w)), hdr_y, int(round(col_w)), Inches(0.32), str(crit), size=SZ_FOOTER, color=theme["muted"], bold=True, align=PP_ALIGN.CENTER)
    if has_notes:
        add_text(slide, theme, int(round(gx + grid_w + Inches(0.16))), hdr_y, note_w - Inches(0.16), Inches(0.32), spec.get("note_heading", "Key trade-off"), size=SZ_FOOTER, color=theme["muted"], bold=True)
    add_rule(slide, M_LEFT, hdr_y + Inches(0.36), CONTENT_W, theme["ink"], height_pt=1.0)

    n = max(len(options), 1)
    step = Inches(min(0.80, 3.65 / n))
    ty = hdr_y + Inches(0.48)
    ball_d = Inches(0.30)

    for opt in options:
        is_hi = bool(opt.get("highlight", False))
        if is_hi:
            add_rect(slide, M_LEFT, int(round(ty + Inches(0.03))), CONTENT_W, int(round(step - Inches(0.08))), theme["track"])
        add_text(slide, theme, M_LEFT + Inches(0.08), ty, name_w - Inches(0.16), step - Inches(0.06), str(opt["name"]), size=SZ_BODY, color=theme["accent"] if is_hi else theme["ink"], bold=is_hi, valign=MSO_ANCHOR.MIDDLE)
        for i, sc in enumerate(opt["scores"]):
            cx = gx + (i + 0.5) * col_w
            cy = ty + (step - Inches(0.06)) / 2
            _draw_harvey_ball(slide, theme, cx, cy, ball_d, int(sc), highlight=is_hi)
        if has_notes and opt.get("note"):
            add_text(slide, theme, int(round(gx + grid_w + Inches(0.16))), ty, note_w - Inches(0.22), step - Inches(0.06), str(opt["note"]), size=SZ_FOOTER, color=theme["muted"], valign=MSO_ANCHOR.MIDDLE)
        add_rule(slide, M_LEFT, int(round(ty + step - Inches(0.03))), CONTENT_W, theme["rule"], height_pt=0.5)
        ty += step

    # Compact inline Harvey-ball scale key at bottom
    key_y = Inches(6.28)
    kx = M_LEFT
    for val, lbl in ((0, "None"), (25, "Low"), (50, "Partial"), (75, "High"), (100, "Full")):
        _draw_harvey_ball(slide, theme, kx + Inches(0.10), key_y + Inches(0.11), Inches(0.18), val, highlight=False)
        add_text(slide, theme, int(round(kx + Inches(0.25))), key_y, Inches(0.75), Inches(0.24), lbl, size=SZ_FOOTER, color=theme["muted"], valign=MSO_ANCHOR.MIDDLE)
        kx += Inches(1.08)


def render_swimlane(slide, theme, spec, page_num, default_source):
    """Flat horizontal operating-model / process-flow swimlanes (3-5 functional lanes)."""
    add_chrome(slide, theme, spec["title"], spec.get("source", default_source), page_num)
    stages = spec.get("stages", [])  # optional column headers ["Intake", "Review", "Approve", "Execute"]
    lanes = spec["lanes"]            # [{"name": "Sales", "steps": [{"col": 0, "text": "...", "highlight": bool}]}]

    lbl_w = Inches(1.65)
    body_x = M_LEFT + lbl_w
    body_w = CONTENT_W - lbl_w
    n_cols = max(len(stages) or max((s["col"] + 1 for ln in lanes for s in ln.get("steps", [])), default=4), 1)
    col_w = body_w / n_cols

    top_y = Inches(1.72)
    if stages:
        for i, st in enumerate(stages):
            add_text(slide, theme, int(round(body_x + i * col_w)), top_y, int(round(col_w - Inches(0.12))), Inches(0.28), str(st), size=SZ_FOOTER, color=theme["muted"], bold=True, align=PP_ALIGN.CENTER)
        add_rule(slide, M_LEFT, top_y + Inches(0.32), CONTENT_W, theme["ink"], height_pt=1.0)
        top_y += Inches(0.42)

    avail_h = (Inches(6.25) - top_y) if spec.get("note") else (Inches(6.55) - top_y)
    lane_h = avail_h / max(len(lanes), 1)

    for li, ln in enumerate(lanes):
        ly = top_y + li * lane_h
        if li % 2 == 1:
            add_rect(slide, M_LEFT, int(round(ly)), CONTENT_W, int(round(lane_h)), theme["track"])
        add_text(slide, theme, M_LEFT + Inches(0.10), int(round(ly)), lbl_w - Inches(0.18), int(round(lane_h)), str(ln["name"]), size=SZ_BODY, color=theme["ink"], bold=True, valign=MSO_ANCHOR.MIDDLE)
        add_rect(slide, int(round(body_x)), int(round(ly)), Pt(0.75), int(round(lane_h)), theme["rule"])

        step_boxes = sorted(ln.get("steps", []), key=lambda s: int(s["col"]))
        box_h = min(Inches(0.76), lane_h - Inches(0.24))
        box_y = ly + (lane_h - box_h) / 2
        for si, st in enumerate(step_boxes):
            col_idx = int(st["col"])
            is_hi = bool(st.get("highlight", False))
            bx = body_x + col_idx * col_w + Inches(0.125)     # 12 px each side: 24 px between two steps, on the 8 px grid
            bw = col_w - Inches(0.25)
            rect = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, int(round(bx)), int(round(box_y)), int(round(bw)), int(round(box_h)))
            rect.fill.solid()
            rect.fill.fore_color.rgb = theme["accent"] if is_hi else theme["bg"]
            rect.line.color.rgb = theme["accent"] if is_hi else theme["rule"]
            rect.line.width = Pt(1.0)
            disable_shadow(rect)
            add_text(slide, theme, int(round(bx + Inches(0.08))), int(round(box_y + Inches(0.04))), int(round(bw - Inches(0.16))), int(round(box_h - Inches(0.08))), str(st["text"]), size=SZ_FOOTER, color=RGBColor(0xFF, 0xFF, 0xFF) if is_hi else theme["ink"], bold=is_hi, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE, line_spacing=1.08)
            # Clean horizontal connector to next step in the same lane
            if si + 1 < len(step_boxes):
                next_col = int(step_boxes[si + 1]["col"])
                nx = body_x + next_col * col_w + Inches(0.125)
                add_line(slide, bx + bw, box_y + box_h / 2, nx, box_y + box_h / 2, theme["muted"], width_pt=1.0)

        add_rule(slide, M_LEFT, int(round(ly + lane_h)), CONTENT_W, theme["rule"], height_pt=0.5)

    if spec.get("note"):
        add_text(slide, theme, M_LEFT, Inches(6.36), CONTENT_W, Inches(0.36), spec["note"], size=SZ_BODY, color=theme["muted"])


def render_driver_tree(slide, theme, spec, page_num, default_source):
    """Flat horizontal consulting value-driver / issue decomposition tree (Root -> L1 -> L2)."""
    add_chrome(slide, theme, spec["title"], spec.get("source", default_source), page_num)
    root = spec["root"]          # {"label": "EBITDA", "value": "$36.8M"}
    branches = spec["branches"]  # [{"label": "Revenue", "value": "+$5.1M", "highlight": bool, "leaves": [{"label": ..., "value": ...}]}]

    col_w = Inches(2.95)
    root_x = M_LEFT
    l1_x = M_LEFT + Inches(4.15)
    l2_x = M_LEFT + Inches(8.35)
    top_y = Inches(1.85)
    area_h = Inches(4.35)

    # Flatten leaves to allocate vertical slots cleanly with zero overlap
    flat_counts = [max(len(b.get("leaves", [])), 1) for b in branches]
    total_slots = max(sum(flat_counts), 1)
    slot_h = area_h / total_slots
    # The space between two leaves is a whole number of 8 px steps, so the column sits on the grid however many leaves it has.
    step = Inches(1) / 12
    gap = max(2, -(-(slot_h - Inches(0.68)) // step)) * step
    box_h = slot_h - gap

    root_y = top_y + area_h / 2 - Inches(0.45)
    # Root box
    rb = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, int(round(root_x)), int(round(root_y)), int(round(col_w)), Inches(0.90))
    rb.fill.solid()
    rb.fill.fore_color.rgb = theme["bar_total"]
    rb.line.fill.background()
    disable_shadow(rb)
    root_txt = f"{root['label']}\n{root['value']}" if root.get("value") else str(root["label"])
    add_text(slide, theme, int(round(root_x + Inches(0.10))), int(round(root_y + Inches(0.06))), int(round(col_w - Inches(0.20))), Inches(0.78), root_txt, size=SZ_BODY, color=RGBColor(0xFF, 0xFF, 0xFF), bold=True, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE, line_spacing=1.18)

    root_mid_y = root_y + Inches(0.45)
    root_right = root_x + col_w
    spine_x1 = root_right + (l1_x - root_right) / 2

    cur_slot = 0
    l1_mids = []
    for b, cnt in zip(branches, flat_counts):
        is_hi = bool(b.get("highlight", False))
        by_start = top_y + cur_slot * slot_h
        by_end = by_start + cnt * slot_h
        b_mid_y = (by_start + by_end) / 2
        l1_mids.append((b_mid_y, is_hi))

        b_top = b_mid_y - Inches(0.36)
        b_box = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, int(round(l1_x)), int(round(b_top)), int(round(col_w)), Inches(0.72))
        b_box.fill.solid()
        b_box.fill.fore_color.rgb = theme["accent"] if is_hi else theme["bg"]
        b_box.line.color.rgb = theme["accent"] if is_hi else theme["rule"]
        b_box.line.width = Pt(1.25 if is_hi else 1.0)
        disable_shadow(b_box)
        b_txt = f"{b['label']}\n{b['value']}" if b.get("value") else str(b["label"])
        add_text(slide, theme, int(round(l1_x + Inches(0.10))), int(round(b_top + Inches(0.04))), int(round(col_w - Inches(0.20))), Inches(0.64), b_txt, size=SZ_FOOTER, color=RGBColor(0xFF, 0xFF, 0xFF) if is_hi else theme["ink"], bold=True, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE, line_spacing=1.15)

        leaves = b.get("leaves", [])
        if leaves:
            l1_right = l1_x + col_w
            spine_x2 = l1_right + (l2_x - l1_right) / 2
            l2_mids = []
            for li, lf in enumerate(leaves):
                lf_mid = by_start + (li + 0.5) * slot_h
                l2_mids.append(lf_mid)
                lf_top = lf_mid - box_h / 2
                lf_hi = bool(lf.get("highlight", is_hi))
                l_box = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, int(round(l2_x)), int(round(lf_top)), int(round(SLIDE_W - M_RIGHT - l2_x)), int(round(box_h)))
                l_box.fill.solid()
                l_box.fill.fore_color.rgb = theme["track"] if lf_hi else theme["bg"]
                l_box.line.color.rgb = theme["accent"] if lf_hi else theme["rule"]
                l_box.line.width = Pt(1.0)
                disable_shadow(l_box)
                lf_txt = f"{lf['label']}  ({lf['value']})" if lf.get("value") else str(lf["label"])
                add_text(slide, theme, int(round(l2_x + Inches(0.12))), int(round(lf_top + Inches(0.03))), int(round(SLIDE_W - M_RIGHT - l2_x - Inches(0.24))), int(round(box_h - Inches(0.06))), lf_txt, size=SZ_FOOTER, color=theme["ink"], bold=lf_hi, align=PP_ALIGN.LEFT, valign=MSO_ANCHOR.MIDDLE)
                add_line(slide, spine_x2, lf_mid, l2_x, lf_mid, theme["muted"], width_pt=0.75)
            add_line(slide, l1_right, b_mid_y, spine_x2, b_mid_y, theme["muted"], width_pt=0.75)
            if len(l2_mids) >= 2:
                add_line(slide, spine_x2, min(l2_mids), spine_x2, max(l2_mids), theme["muted"], width_pt=0.75)

        add_line(slide, spine_x1, b_mid_y, l1_x, b_mid_y, theme["accent"] if is_hi else theme["muted"], width_pt=1.0 if is_hi else 0.75)
        cur_slot += cnt

    add_line(slide, root_right, root_mid_y, spine_x1, root_mid_y, theme["muted"], width_pt=1.0)
    if l1_mids:
        ys = [m[0] for m in l1_mids]
        add_line(slide, spine_x1, min(ys), spine_x1, max(ys), theme["muted"], width_pt=0.75)

    if spec.get("note"):
        add_text(slide, theme, M_LEFT, Inches(6.36), CONTENT_W, Inches(0.36), spec["note"], size=SZ_BODY, color=theme["muted"])


def render_agenda(slide, theme, spec, page_num, default_source):
    """Numbered agenda: one row per section, optional question and page reference.

    items: [{"heading", "text" (optional), "pages" (optional)}]; if omitted, the deck's
    "sections" are used. "current" (1-based) marks the section about to start, for an agenda
    repeated as a divider: that row stays ink, the others turn muted.
    """
    add_chrome(slide, theme, spec["title"], spec.get("source", default_source), page_num)
    items = spec.get("items") or [{"heading": sec} for sec in (_PAGE.get("deck") or {}).get("sections", [])]
    if not items:
        raise ValueError(f"agenda on slide {page_num} needs 'items' or deck 'sections'")
    if len(items) > 7:
        raise ValueError(f"agenda on slide {page_num} has {len(items)} items; keep it to 7 or fewer")
    current = spec.get("current")
    slide.name = "agenda"       # the audit reads this: a repeated agenda is a signpost, not a pasted body
    has_pages = any(it.get("pages") for it in items)
    num_w = Inches(0.75)
    pages_w = Inches(1.4) if has_pages else 0
    text_x = M_LEFT + num_w
    text_w = CONTENT_W - num_w - pages_w
    top = Inches(1.85)
    step = Inches(min(1.45, 4.75 / len(items)))  # rows share the page; no rule doubling the title rule
    for i, it in enumerate(items, start=1):
        y = top + step * (i - 1)
        dim = current is not None and i != current
        # The accent marks the section about to start. On the opening agenda no row is singled out, so none takes it.
        num_col = theme["muted"] if dim else (theme["accent"] if current is not None else theme["ink"])
        ink = theme["muted"] if dim else theme["ink"]
        if current is not None and i == current:
            # The part about to start stands on a pale band, so the slide reads at once as "a new part begins here".
            band_h = min(step - Inches(0.24), Inches(0.96) if it.get("text") else Inches(0.60))
            # The band is a pale shade of the deck's own colour, and is saved as a shade of the theme's accent, so it
            # follows the theme of the spec and the Colors menu in PowerPoint.
            add_rect(slide, M_LEFT - Inches(0.16), y - Inches(0.12), CONTENT_W + Inches(0.32), band_h, lighter(theme["accent"], 0.88))
        add_text(slide, theme, M_LEFT, y, num_w, Inches(0.36), str(i), size=SZ_HEADER, bold=True, color=num_col)
        add_text(slide, theme, text_x, y, text_w, Inches(0.36), str(it["heading"]), size=SZ_HEADER, bold=True, color=ink)
        if it.get("text") and step >= Inches(0.62):
            add_text(slide, theme, text_x, y + Inches(0.36), text_w, Inches(0.32), str(it["text"]), color=theme["muted"])
        if it.get("pages"):
            # Smaller type than the heading: set a little lower, so both stand on one baseline.
            add_text(slide, theme, SLIDE_W - M_RIGHT - pages_w, y + Inches(0.045), pages_w, Inches(0.32), str(it["pages"]),
                     color=theme["muted"], align=PP_ALIGN.RIGHT)
        if i < len(items) and current not in (i, i + 1):    # no hairline against the band of the part that starts
            add_rule(slide, text_x, y + step - Inches(0.16), CONTENT_W - num_w, theme["rule"], height_pt=0.5)
    if spec.get("note"):
        add_text(slide, theme, M_LEFT, CONTENT_BOTTOM - Inches(0.40), CONTENT_W, Inches(0.32), spec["note"], color=theme["muted"])


RACI_CODES = {"R", "A", "C", "I", "A/R", "R/A", ""}


def render_raci(slide, theme, spec, page_num, default_source):
    """RACI chart: activities down the side, roles across the top, one letter per cell.

    roles: [str] (2-6); rows: [[activity, code per role...]] with codes R, A, C, I, A/R or "".
    Every row needs exactly one A (one accountable person); the builder refuses anything else.
    A legend line explains the letters. Letters are plain text: no coloured cells or dots.
    """
    add_chrome(slide, theme, spec["title"], spec.get("source", default_source), page_num)
    roles = [str(r) for r in spec["roles"]]
    rows = spec["rows"]
    if not 2 <= len(roles) <= 6:
        raise ValueError(f"raci on slide {page_num}: use 2 to 6 roles, not {len(roles)}")
    if not 1 <= len(rows) <= 8:
        raise ValueError(f"raci on slide {page_num}: use 1 to 8 activities, not {len(rows)}")
    for r in rows:
        if len(r) != len(roles) + 1:
            raise ValueError(f"raci on slide {page_num}: row '{r[0]}' needs one code per role ({len(roles)})")
        codes = [str(c).strip().upper() for c in r[1:]]
        bad = [c for c in codes if c not in RACI_CODES]
        if bad:
            raise ValueError(f"raci on slide {page_num}: row '{r[0]}' has unknown code(s) {bad}; use R, A, C, I or A/R")
        n_a = sum("A" in c for c in codes)
        if n_a != 1:
            raise ValueError(f"raci on slide {page_num}: row '{r[0]}' has {n_a} accountable (A); it needs exactly one")

    act_w = Inches(4.2)
    role_w = (CONTENT_W - act_w) / len(roles)
    hdr_y = Inches(1.68)
    # Role names that all fit on one line need one line of header: the table then starts where every other table does,
    # instead of leaving a second, empty header line under the title.
    one_line = all(_text_width_in(r, SZ_FOOTER.pt) * 1.1 <= role_w / 914400.0 - 0.1 for r in roles)
    hdr_h = Inches(0.22) if one_line else Inches(0.42)
    add_text(slide, theme, M_LEFT, hdr_y, act_w, hdr_h, str(spec.get("activity_label", "Activity")), size=SZ_FOOTER,
             color=theme["muted"], bold=True, valign=MSO_ANCHOR.BOTTOM)
    for k, role in enumerate(roles):
        add_text(slide, theme, int(M_LEFT + act_w + k * role_w), hdr_y, int(role_w), hdr_h, role, size=SZ_FOOTER,
                 color=theme["muted"], bold=True, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.BOTTOM, line_spacing=1.0)
    add_rule(slide, M_LEFT, hdr_y + hdr_h + Inches(0.06), CONTENT_W, theme["ink"], height_pt=1.0)
    legend_y = CONTENT_BOTTOM - Inches(0.40)
    ty = hdr_y + hdr_h + Inches(0.16)
    note_h = Inches(0.42) if spec.get("note") else 0
    step = Inches(min(0.78, (legend_y - note_h - Inches(0.15) - ty) / 914400.0 / len(rows)))
    hi_row = spec.get("highlight_row")
    for r_idx, r in enumerate(rows):
        is_hi = hi_row is not None and r_idx == hi_row
        add_text(slide, theme, M_LEFT, ty, act_w - Inches(0.2), step - Inches(0.10), str(r[0]), size=SZ_BODY,
                 bold=is_hi, valign=MSO_ANCHOR.MIDDLE)
        for k, code in enumerate(r[1:]):
            code = str(code).strip().upper()
            if not code:
                continue
            add_text(slide, theme, int(M_LEFT + act_w + k * role_w), ty, int(role_w), step - Inches(0.10), code, size=SZ_HEADER,
                     bold="A" in code, color=theme["accent"] if (is_hi and "A" in code) else theme["ink"],
                     align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)
        add_rule(slide, M_LEFT, ty + step - Inches(0.05), CONTENT_W, theme["rule"], height_pt=0.5)
        ty += step
    if spec.get("note"):
        add_text(slide, theme, M_LEFT, ty + Inches(0.10), CONTENT_W, Inches(0.36), spec["note"], color=theme["muted"])
    add_text(slide, theme, M_LEFT, legend_y, CONTENT_W, Inches(0.28),
             "R  does the work     A  accountable, signs off (one per row)     C  consulted before     I  informed after",
             color=theme["muted"])      # a full line of words, so it takes the body size and not the caption size


RENDERERS = {
    "cover": lambda s, t, sp, n, ds: render_cover(s, t, sp),
    "exec_summary": render_exec_summary,
    "diagram": render_diagram,
    "chart_table": render_chart_table,
    "dual_ranked": render_dual_ranked,
    "hero_metric": render_hero_metric,
    "comparison_table": render_comparison_table,
    "timeline": render_timeline,
    "decision_ask": render_decision_ask,
    "waterfall": render_waterfall,
    "line_chart": render_line_chart,
    "line_panels": render_series_view,
    "time_matrix": render_series_view,
    "matrix_2x2": render_matrix_2x2,
    "rag_matrix": render_rag_matrix,
    "grouped_column": render_grouped_column,
    "stacked_column": render_stacked_column,
    "dumbbell": render_dumbbell,
    "bullet": render_bullet,
    "diverging_bar": render_diverging_bar,
    "harvey_matrix": render_harvey_matrix,
    "swimlane": render_swimlane,
    "driver_tree": render_driver_tree,
    "agenda": render_agenda,
    "raci": render_raci,
}


def _pick_blank_layout(prs: Presentation):
    for lay in prs.slide_layouts:
        if len(lay.placeholders) == 0:
            return lay
    return prs.slide_layouts[min(6, len(prs.slide_layouts) - 1)]


def build_from_spec(
    spec_path: Path,
    out_path: Path,
    theme_name: str | None,
    template_path: Path | None = None,
    clear_template_slides: bool = False,
) -> None:
    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    resolved_theme = theme_name or spec.get("theme", "neutral_slate")
    theme = load_theme(resolved_theme)
    default_source = spec.get("default_source", "")

    resolved_tpl = template_path or (Path(spec["template"]) if spec.get("template") else None)
    if resolved_tpl:
        prs = Presentation(str(resolved_tpl))
        if clear_template_slides:
            for sldId in list(prs.slides._sldIdLst):
                rId = sldId.rId
                prs.part.drop_rel(rId)
                prs.slides._sldIdLst.remove(sldId)
    else:
        prs = Presentation()
        prs.slide_width = SLIDE_W
        prs.slide_height = SLIDE_H

    adaptive = any(chart_layout.enabled(item) for item in spec["slides"] if "type" in item)
    if adaptive:
        if resolved_tpl:
            if abs(prs.slide_width - Pt(960)) > Pt(1) or abs(prs.slide_height - Pt(540)) > Pt(1):
                raise ValueError("Adaptive layouts require a 13⅓ × 7½ inch widescreen template")
        # Normalize rounding in widescreen templates as well as new decks.
        prs.slide_width, prs.slide_height = Pt(960), Pt(540)
        prs._element.sldSz.set("type", "screen16x9")

    blank = _pick_blank_layout(prs)

    deck_logo = None
    if spec.get("logo"):
        layouts_dir = str(SCRIPT_DIR.parent / "layouts")
        if layouts_dir not in sys.path:
            sys.path.insert(0, layouts_dir)
        import kit as _kit
        deck_logo = _kit.logo_of(spec, spec_path.resolve().parent)
    library_deck = None
    # The tag ("Preliminary") and the section tracker sit in a row above the title, and only the
    # chart slides can draw them. In a deck that also has library slides they would appear on a few
    # slides only and move those titles out of line, so such a deck is built without them.
    mixed = any("layout" in s and "type" not in s for s in spec["slides"])
    page_deck = {k: v for k, v in spec.items() if k not in ("sections", "sticker")} if mixed else spec
    if mixed and (spec.get("sticker") or any(s.get("sticker") or (spec.get("sections") and s.get("section")) for s in spec["slides"] if "type" in s)):
        print("  check: deck: the tag and the section tracker are left out, because only the chart slides could show them and "
              "their titles would sit lower than the others. Say \"draft\" or \"preliminary\" on the cover instead.")
    for idx, slide_spec in enumerate(spec["slides"], start=1):
        if "layout" in slide_spec and "type" not in slide_spec:
            # A visual layout from layouts/library.py, drawn into this same deck.
            layouts_dir = str(SCRIPT_DIR.parent / "layouts")
            if layouts_dir not in sys.path:
                sys.path.insert(0, layouts_dir)
            import build_layouts
            if library_deck is None:
                build_layouts.load_custom()
                library_deck = build_layouts.Deck(resolved_theme, prs=prs, own_scheme=not resolved_tpl)
                library_deck.settings(spec, spec_path.resolve().parent)
            problems = build_layouts.validate(slide_spec, idx)
            if problems:
                raise ValueError("Content does not fit:\n  " + "\n  ".join(problems))
            slide = library_deck.draw_on(prs.slides.add_slide(blank), idx)
            # The same body start as a deck of library slides only: higher under a title with no lead.
            with build_layouts.body_from(build_layouts.body_top(library_deck, slide_spec)):
                build_layouts.draw_slide(library_deck, slide, slide_spec, idx)
            continue
        stype = slide_spec["type"]
        if stype not in RENDERERS:
            raise ValueError(f"Unsupported slide type '{stype}' on slide {idx}. Valid: {', '.join(RENDERERS.keys())}")
        slide = prs.slides.add_slide(blank)
        if stype in DATA_DRAWN:
            slide.name = f"chart:{stype}"      # the design review reads this: marks placed by the data follow the data, not the grid
        elif stype == "harvey_matrix":
            slide.name = f"marks:{stype}"      # the circles of the recommended row are one highlighted series
        if mixed:
            slide_spec = {k: v for k, v in slide_spec.items() if k != "sticker"}
        _PAGE["furniture"] = stype != "cover" and _has_furniture(slide_spec, page_deck)
        _PAGE["deck"] = spec
        _PAGE["logo"] = deck_logo if stype != "cover" else None
        _PAGE["spec"] = slide_spec
        _PAGE["base"] = spec_path.resolve().parent
        try:
            if chart_layout.enabled(slide_spec):
                try:
                    chart_layout.render(sys.modules[__name__], slide, theme, slide_spec, idx, default_source)
                except ValueError as exc:
                    raise ValueError(f"Slide {idx}: {exc}") from exc
                except (KeyError, TypeError, AttributeError, IndexError, ZeroDivisionError) as exc:
                    layouts_dir = str(SCRIPT_DIR.parent / "layouts")
                    if layouts_dir not in sys.path:
                        sys.path.insert(0, layouts_dir)
                    import build_layouts
                    raise ValueError(build_layouts.draw_fault(slide_spec, idx, exc)) from exc
                # Lead and footnote are already included in the adaptive geometry.
                furniture = dict(slide_spec, lead=None, footnote=None)
            else:
                try:
                    RENDERERS[stype](slide, theme, slide_spec, idx, default_source)
                except ValueError as exc:
                    raise ValueError(str(exc) if str(exc).lower().startswith("slide") else f"Slide {idx} ({stype}): {exc}") from exc
                except (KeyError, TypeError, AttributeError, IndexError, ZeroDivisionError) as exc:
                    layouts_dir = str(SCRIPT_DIR.parent / "layouts")
                    if layouts_dir not in sys.path:
                        sys.path.insert(0, layouts_dir)
                    import build_layouts
                    raise ValueError(build_layouts.draw_fault(slide_spec, idx, exc)) from exc
                if stype != "cover":
                    # 8 px higher where the first thing is a heading box: its text starts 9 px under the box top,
                    # which put the gap under a one-line title exactly on the review's 72 px limit.
                    lift_body(slide, Inches(1) // 12 if stype in LIFT_MORE else 0)
                    steps = slide_spec.get("steps") or []
                    is_gantt = stype == "timeline" and steps and all("start" in st and "end" in st for st in steps)
                    fill_body(slide, "gantt" if is_gantt else stype)
                furniture = slide_spec
            apply_page_furniture(slide, theme, {k: v for k, v in furniture.items() if not (mixed and k == "sticker")}, page_deck)
            if slide_spec.get("type") and stype != "cover" and stype not in DATA_DRAWN:
                _snap_gaps(slide)      # not on a chart: its bars keep one thickness
        finally:
            _PAGE["furniture"] = False
            _PAGE.pop("deck", None)
            _PAGE.pop("logo", None)
            _PAGE.pop("spec", None)
            _PAGE.pop("base", None)

    if not resolved_tpl and (LINK_THEME or library_deck is not None):
        # Every deck without a firm template stores its palette as the file's theme and points its
        # accent, text and muted colours at it, so PowerPoint's Colors menu recolours charts too.
        if library_deck is None:
            layouts_dir = str(SCRIPT_DIR.parent / "layouts")
            if layouts_dir not in sys.path:
                sys.path.insert(0, layouts_dir)
            import build_layouts
            library_deck = build_layouts.Deck(resolved_theme, prs=prs, own_scheme=True)
        link_lighter_steps(prs, theme)
        library_deck.link_fixed_colours()
    if library_deck is not None:
        # What the layouts noticed while drawing (text that may overflow, an area left empty): the caller reports it.
        import kit
        kit.LAST_WARNINGS = list(library_deck.warnings)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    set_core_properties(prs, title=spec.get("title") or next((s.get("title", "") for s in spec["slides"] if s.get("type") == "cover"), ""), author=spec.get("author", ""))
    prs.save(str(out_path))
    tpl_note = f" + template={resolved_tpl.name}" if resolved_tpl else ""
    print(f"Built {len(spec['slides'])} slide(s) [{resolved_theme}{tpl_note}] -> {out_path}")


def _safe_console() -> None:
    """Never crash on a console that cannot show a character (e.g. Windows cp1252): replace it."""
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(errors="replace")


def main() -> None:
    _safe_console()
    parser = argparse.ArgumentParser(description="Build a consulting-grade .pptx from a JSON spec.")
    parser.add_argument("spec", type=Path, help="Path to JSON deck specification")
    parser.add_argument("--out", type=Path, required=True, help="Output .pptx file path")
    parser.add_argument("--theme", type=str, default=None, help="Theme name from themes.json (overrides spec 'theme')")
    parser.add_argument("--template", type=Path, default=None, help="Optional firm .pptx Slide Master template")
    parser.add_argument("--clear-template-slides", action="store_true", help="Drop existing slides from --template before adding new ones")
    args = parser.parse_args()
    try:
        build_from_spec(args.spec, args.out, args.theme, template_path=args.template, clear_template_slides=args.clear_template_slides)
    except ValueError as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
