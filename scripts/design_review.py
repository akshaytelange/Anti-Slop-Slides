#!/usr/bin/env python3
"""Design review helper: measure what a designer would look at on each slide.

This does not score the deck and cannot say a slide looks good. It renders
every slide, measures the picture and the shapes, and prints a short list of
things to look at, so the reviewer opens each picture knowing where to look.
The judgement is made by looking, following references/design-review.md.

    python3 scripts/design_review.py deck.pptx --out review/

Writes into the output folder:
  slide_NN.png        the rendered slides
  squint_sheet.png    each slide beside its blurred "squint" version
  design_review.json  the measurements
  review_notes.json   one entry a slide for the reviewer to fill in: what the eye
                      lands on first, and each finding with its fix, or "nothing
                      found". An entry belongs to one picture of the slide: when
                      the slide is rebuilt and looks different, the entry is set
                      aside and the slide has to be looked at again.
  pictures/           every slide picture seen so far, by its id
  before_after_slide_NN.png  written when fixing a finding changed a slide a lot:
                      the slide before and after, side by side, for the person

    python3 scripts/design_review.py deck.pptx --out review/ --ready

fails until every slide has a filled entry for the picture as it is now, no
finding is left without a fix or a reason, and no exact rule is broken.

What it measures, per slide:
  focus      how many heavy regions the body has and whether two compete
  accent     how many separate places use the accent colour
  type       how many font sizes, and the smallest
  contrast   text that is too faint against its background (WCAG 4.5:1, 3:1 large)
  alignment  edges that miss each other by 1 to 3 pixels
  empty      boxes whose lower part is blank
  words      word count, long lines, centred paragraphs
  band       an empty band under the title or above the source line
  repeat     one figure written three or more times, the title included
  gap        the space between the title and the content, against the deck's usual one
  bottom edge  content that runs past the body area
and across the deck: titles that do not sit at the same place on every slide.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
import sys
from collections import Counter
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from pptx import Presentation
from pptx.util import Emu

sys.path.insert(0, str(Path(__file__).resolve().parent))
import render_slides  # noqa: E402

A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
PX = 9525  # EMU per pixel at 96 dpi (a 16:9 slide is 1280 x 720)


def px(v) -> float:
    return Emu(v) / PX if v is not None else 0.0


def lum(rgb) -> float:
    c = np.asarray(rgb, dtype=float) / 255
    c = np.where(c <= 0.03928, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    return float(0.2126 * c[..., 0] + 0.7152 * c[..., 1] + 0.0722 * c[..., 2])


def contrast(a, b) -> float:
    la, lb = lum(a), lum(b)
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)


def walk(shapes):
    for sh in shapes:
        if sh.shape_type == 6:  # group
            yield from walk(sh.shapes)
        else:
            yield sh


def accent_hex(prs) -> str | None:
    from lxml import etree
    from pptx.opc.constants import RELATIONSHIP_TYPE as RT
    try:
        root = etree.fromstring(prs.slide_masters[0].part.part_related_by(RT.THEME).blob)
        return root.find(f".//{A}accent1/{A}srgbClr").get("val").upper()
    except Exception:
        return None


def uses_accent(el, accent: str | None) -> bool:
    """True when the shape's own fill, line or text is the full accent colour.
    Pale tints of the accent (lightened or desaturated) do not count."""
    for c in el.iter(f"{A}schemeClr", f"{A}srgbClr"):
        if any(a.tag.endswith("}style") for a in c.iterancestors()):
            continue  # the shape's unused default style, not a colour it shows
        full = (c.tag.endswith("schemeClr") and c.get("val") == "accent1") or (accent and (c.get("val") or "").upper() == accent)
        if full and not any(ch.tag.split("}")[1] in ("lumMod", "lumOff", "tint", "satMod", "alpha") for ch in c):
            return True
    return False


def font_sizes(sh) -> list[float]:
    out = []
    if sh.has_text_frame:
        for p in sh.text_frame.paragraphs:
            for r in p.runs:
                if r.text.strip() and r.font.size:
                    out.append(r.font.size.pt)
    return out


def heavy_regions(img: Image.Image, top_px: int, bottom_px: int):
    """Blur the body of the slide and find the regions that still stand out.
    Returns [(share_of_weight, (cx, cy) in slide pixels), ...], heaviest first."""
    w, h = img.size
    k = w / 1280
    body = img.crop((0, int(top_px * k), w, int(bottom_px * k))).convert("RGB")
    small = body.resize((128, max(1, int(128 * body.height / body.width))), Image.BILINEAR).filter(ImageFilter.GaussianBlur(2.2))
    a = np.asarray(small, dtype=float)
    page = np.median(a.reshape(-1, 3), axis=0)
    weight = np.abs(a - page).sum(axis=2) / 3
    mask = weight > max(40.0, 0.45 * weight.max())
    seen = np.zeros_like(mask, dtype=bool)
    regions = []
    for y0, x0 in zip(*np.nonzero(mask)):
        if seen[y0, x0]:
            continue
        stack, pts = [(y0, x0)], []
        seen[y0, x0] = True
        while stack:
            y, x = stack.pop()
            pts.append((y, x))
            for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                yy, xx = y + dy, x + dx
                if 0 <= yy < mask.shape[0] and 0 <= xx < mask.shape[1] and mask[yy, xx] and not seen[yy, xx]:
                    seen[yy, xx] = True
                    stack.append((yy, xx))
        ys, xs = np.array(pts).T
        regions.append((float(weight[ys, xs].sum()), (float(xs.mean()) * 10, top_px + float(ys.mean()) * 10)))
    total = sum(r[0] for r in regions) or 1.0
    return sorted(((wt / total, c) for wt, c in regions if wt / total > 0.04), reverse=True)


def empty_tail(img: Image.Image, box) -> float:
    """Share of a box's height, counted from the bottom, that holds nothing."""
    k = img.size[0] / 1280
    x, y, w, h = box
    crop = np.asarray(img.crop((int((x + 6) * k), int((y + 6) * k), int((x + w - 6) * k), int((y + h - 6) * k))).convert("RGB"), dtype=int)
    if crop.size == 0:
        return 0.0
    flat = crop.reshape(-1, 3)
    bg = np.array(Counter(map(tuple, flat[:: max(1, len(flat) // 4000)])).most_common(1)[0][0])
    ink_rows = np.nonzero((np.abs(crop - bg).sum(axis=2) > 60).sum(axis=1) > 2)[0]
    return 1.0 if len(ink_rows) == 0 else 1 - (ink_rows[-1] + 1) / crop.shape[0]


def text_contrast(img: Image.Image, box) -> float | None:
    k = img.size[0] / 1280
    x, y, w, h = box
    crop = np.asarray(img.crop((int(x * k), int(y * k), int((x + w) * k), int((y + h) * k))).convert("RGB"), dtype=int)
    if crop.size == 0:
        return None
    flat = crop.reshape(-1, 3)
    counts = Counter(map(tuple, flat))
    bg = counts.most_common(1)[0][0]
    # The text colour is the common colour furthest from the background;
    # anti-aliased edge pixels are rarer, so a frequency floor drops them.
    # The floor is measured against what is not background, not against the box: a few characters in a
    # large cell would otherwise fall under it and read as text with no contrast at all.
    ink = len(flat) - counts[bg]
    floor = max(4, min(len(flat) // 600, ink // 12))
    found = [contrast(c, bg) for c, n in counts.items() if n >= floor and c != bg]
    return max(found) if found else None   # nothing to measure is not a failure


def near_misses(values: list[float]) -> list[tuple[int, int]]:
    vals = sorted({round(v) for v in values})
    return [(a, b) for a, b in zip(vals, vals[1:]) if 1 <= b - a <= 3]


TEXT_SIZES = 4       # text sizes a deck may use (below DISPLAY_FROM)
DISPLAY_FROM = 30    # sizes from here up are display figures, not text
ACCENT_MAX = 3       # places on one slide that may carry the accent
LINE_MAX = 90        # characters in one line of body text
BODY_MIN = 12        # points
CAPTION_MAX = 60     # characters: the 10 pt size is for labels, units and owners, not sentences
TOUCH = 8            # px: accent shapes closer than this are one mark (a line and its end dot)
GRID, GAP = 4, 8     # edges sit on a 4 px lattice; gaps between boxes are multiples of 8


def _neutral_fill(sh, accent: str | None) -> bool:
    """A shape filled with a colour that is neither the accent nor the page."""
    sp = sh._element.find("{*}spPr")
    fill = sp.find(f"{A}solidFill") if sp is not None else None
    if fill is None or not len(fill) or uses_accent(sh._element, accent):
        return False
    val = (fill[0].get("val") or "").upper()
    return val not in ("FFFFFF", "BG1", "LT1", (accent or "").upper())


def accent_places(boxes) -> int:
    """Count accent marks, taking shapes that touch or overlap as one place."""
    rects = [(px(b.left) - TOUCH / 2, px(b.top) - TOUCH / 2, px(b.left) + px(b.width) + TOUCH / 2, px(b.top) + px(b.height) + TOUCH / 2) for b in boxes]
    group = list(range(len(rects)))

    def find(i):
        while group[i] != i:
            i = group[i]
        return i
    for i, a in enumerate(rects):
        for j in range(i + 1, len(rects)):
            b = rects[j]
            if a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]:
                group[find(j)] = find(i)
    return len({find(i) for i in range(len(rects))})


BAR_MAX = 48         # px: a bar or column drawn as data is at most this thick


def is_bar_pair(a, b) -> bool:
    """Two bars of one chart: thin, equally thick, starting from the same edge.

    Exception to the grid, on purpose. Bars are data marks: their pitch is the plot height
    divided by the number of rows, as in a native chart, so the gap between them follows
    the data and not the 8 px grid. Their start edge and thickness are still checked."""
    rows = abs(a[0] - b[0]) < 1 and abs((a[3] - a[1]) - (b[3] - b[1])) < 1 and a[3] - a[1] <= BAR_MAX
    cols = abs(a[3] - b[3]) < 1 and abs((a[2] - a[0]) - (b[2] - b[0])) < 1 and a[2] - a[0] <= BAR_MAX
    return rows or cols


MARK_MAX = 96        # px: on a chart drawn from shapes, a bar or column is at most this thick


def _rect(sh):
    return (px(sh.left), px(sh.top), px(sh.left) + px(sh.width), px(sh.top) + px(sh.height))


def chart_marks(shapes) -> list[tuple[str, list]]:
    """The bars and columns of a chart drawn from shapes, as ("col" | "row", shapes) groups.

    Marks of one kind share a thickness: columns one width, bars one height. Only what the data sets is left to
    the data: how long a mark is, and so where its far edge falls, and how far apart the marks stand. Where a mark
    starts and whether the marks are evenly spaced is still checked (chart_faults)."""
    boxes = [sh for sh in shapes if sh.shape_type == 1 and not (sh.has_text_frame and sh.text_frame.text.strip())
             and px(sh.width) >= 4 and px(sh.height) >= 4 and px(sh.top) > 100]
    cand: dict[tuple[str, int], list] = {}
    for sh in boxes:
        if px(sh.width) <= MARK_MAX:
            cand.setdefault(("col", round(px(sh.width))), []).append(sh)
        if px(sh.height) <= MARK_MAX:
            cand.setdefault(("row", round(px(sh.height))), []).append(sh)
    # A group of squares only (the swatches of a key, the dots of a dot plot) is not a set of bars.
    long_ = lambda k, g: any((px(s.height) if k[0] == "col" else px(s.width)) >= 2 * k[1] for s in g)   # noqa: E731
    cand = {k: g for k, g in cand.items() if len(g) >= 2 and long_(k, g)}
    taken, groups = set(), []
    for k, g in sorted(cand.items(), key=lambda kv: -len(kv[1])):     # a shape that fits two groups joins the larger
        g = [s for s in g if id(s) not in taken]
        if len(g) >= 2:
            taken.update(id(s) for s in g)
            groups.append((k[0], g))
    return groups


def _clusters(values: list[float], tol: float) -> list[list[float]]:
    out: list[list[float]] = []
    for v in sorted(values):
        if out and v - out[-1][-1] <= tol:
            out[-1].append(v)
        else:
            out.append([v])
    return out


def chart_faults(groups) -> list[str]:
    """What is still wrong with the marks of a drawn chart: one that starts from no shared edge, and uneven spacing."""
    out = []
    for kind, g in groups:
        rects = [_rect(s) for s in g]
        a, b = (1, 3) if kind == "col" else (0, 2)          # the edges along the value: top and bottom, or left and right
        chained = [any(abs(r[e] - o[f]) <= 1 for o in rects if o is not r for e in (a, b) for f in (a, b)) for r in rects]
        # Bars start from one baseline, or from where the bar before them ended (stacked, waterfall, diverging).
        # Where no mark does (the links of a dumbbell), there is no baseline to hold them to.
        if sum(chained) * 2 >= len(rects) and not all(chained):
            r = rects[chained.index(False)]
            out.append(f"{'a column' if kind == 'col' else 'a bar'} at {round(r[0])}, {round(r[1])} starts from no shared edge: "
                       "every bar starts at the baseline or where the one before it ends")
        starts = [c[0] for c in _clusters([r[0] if kind == "col" else r[1] for r in rects], 1.0)]
        kinds = _clusters([q - p for p, q in zip(starts, starts[1:])], 1.5)
        # A column that is missing (a value of zero has no box) leaves a step that is a sum of the usual steps:
        # the step inside a group, the step between groups, and whole multiples of them.
        base = [k[0] for k in kinds[:2]]
        made = lambda v: any(abs(v - (i * base[0] + j * (base[1] if len(base) > 1 else 0))) <= 2.5   # noqa: E731
                             for i in range(0, 7) for j in range(0, 7) if i + j)
        kinds = [k for n, k in enumerate(kinds) if n < 2 or not made(k[0])]
        if len(kinds) > 2 or (len(kinds) == 2 and all(len(k) == 1 for k in kinds) and kinds[1][0] < 2 * kinds[0][0]) \
                or any(1.5 < q[0] - p[-1] < 8 for p, q in zip(kinds, kinds[1:])):
            out.append(f"{'columns' if kind == 'col' else 'bars'} are unevenly spaced ({', '.join(str(round(k[0])) for k in kinds[:4])} px apart): "
                       "one step between bars, and at most one wider step between groups")
    return out


def grid_gaps(boxes, groups=()) -> list[str]:
    """Gaps between neighbouring boxes that are not a multiple of 8 px."""
    out = set()
    rects = [_rect(b) for b in boxes]
    member = {id(s): n for n, (_, g) in enumerate(groups) for s in g}
    kind = {id(s): k for k, g in groups for s in g}
    marks = [_rect(s) for _, g in groups for s in g]
    holds = lambda r: any(r[0] <= m[0] and r[1] <= m[1] and r[2] >= m[2] and r[3] >= m[3] and r != m for m in marks)   # noqa: E731
    for i, a in enumerate(rects):
        for j, b in enumerate(rects[i + 1:], i + 1):
            if is_bar_pair(a, b):
                continue
            ma, mb = member.get(id(boxes[i])), member.get(id(boxes[j]))
            if ma is not None and ma == mb:
                continue  # the step between two marks of one chart follows the data; chart_faults checks it is even
            if (ma is not None and holds(b)) or (mb is not None and holds(a)):
                continue  # a band drawn behind one row of a chart follows that row
            ka, kb = kind.get(id(boxes[i])), kind.get(id(boxes[j]))
            for n, (lo, hi, ov) in enumerate(((a[2], b[0], min(a[3], b[3]) - max(a[1], b[1])), (b[2], a[0], min(a[3], b[3]) - max(a[1], b[1])),
                                              (a[3], b[1], min(a[2], b[2]) - max(a[0], b[0])), (b[3], a[1], min(a[2], b[2]) - max(a[0], b[0])))):
                if "row" in (ka, kb) and n < 2 or "col" in (ka, kb) and n >= 2:
                    continue  # the far end of a bar is where its value puts it
                gap = hi - lo
                if ov > 20 and 1.5 < gap <= 64 and abs(gap - round(gap / GAP) * GAP) > 0.75:
                    out.add(round(gap))
    return [f"{g} px" for g in sorted(out)]


TOP_MARGIN = 14   # px; a two-line reading title starts 16 px from the top edge


def title_text_top(sh, size: float) -> float:
    """Where the first line of a title starts, in px from the top of the slide.
    A title is anchored to the bottom of its box, so its text grows upward with
    each line; the box itself says nothing about how close the text gets to the edge."""
    tf = sh.text_frame
    if tf.vertical_anchor is None or "BOTTOM" not in str(tf.vertical_anchor):
        return px(sh.top)
    height = 0.0
    for p in tf.paragraphs:
        txt = "".join(r.text for r in p.runs)
        if not txt:
            continue
        per_line = max(1.0, px(sh.width) * 0.75 / (size * 0.54))     # bold text, as kit.est_lines counts it
        lines = -(-len(txt) // int(per_line))
        spacing = p.line_spacing if isinstance(p.line_spacing, float) else 1.2
        height += lines * size * spacing / 0.75
    return px(sh.top) + px(sh.height) - height


BAND_TOP = 150       # px: blank space between the title and the first thing drawn under it
BAND_BOTTOM = 300    # px: blank space above the source line; less is fine, as short content starts at the top and leaves the rest blank
FOOT_Y = 668         # px: the source line and page number sit below this


def ink_rows(img: Image.Image, top_px: float, bottom_px: float):
    """Rows of the slide picture between two heights that hold anything drawn. Returns
    (first, last) in slide pixels, or None when the band is blank."""
    k = img.size[0] / 1280
    a = np.asarray(img.convert("RGB").crop((int(40 * k), int(top_px * k), int(1240 * k), int(bottom_px * k))), dtype=int)
    if a.size == 0:
        return None
    bg = np.array(img.convert("RGB").getpixel((3, 3)))   # the page colour, from the corner: a large panel must not pass for the page
    # the same threshold as title_gap: a pale panel is something drawn, not an empty band
    rows = np.nonzero((np.abs(a - bg).sum(axis=2) > 24).sum(axis=1) > 2)[0]
    if len(rows) == 0:
        return None
    return top_px + rows[0] / k, top_px + (rows[-1] + 1) / k


GAP_OVER = 24        # px: a title-to-content gap this much above the deck's usual one is a band
CENTRED_MIN = 64     # px: one big figure with at least this much space above it, and the same below, is centred on purpose
CENTRED_PT = 44      # the smallest size of such a figure; rows, tables and steps start under the title however few they are
CENTRED_TOL = 40     # px: how far the two spaces may differ
GAP_MAX = 72         # px: under a one-line title, this much or more is a band whatever the rest of the deck does (the usual gap is 44 to 50)


def centred_on_purpose(sizes, gap_top: float, gap_bottom: float) -> bool:
    """One big figure placed in the middle of the body is a choice, not a band: the space above and below it is the
    same. Rows, a table or steps in the middle are not: they leave a gap under the title."""
    return bool(sizes) and max(sizes) >= CENTRED_PT and gap_top >= CENTRED_MIN and abs(gap_top - gap_bottom) <= CENTRED_TOL


def title_gap(img: Image.Image, title_pt: float = 24):
    """Measured on the picture: (lines the title prints on, where it ends, where the content under it
    starts), in slide pixels, or None when there is no title at the top or nothing under it."""
    k = img.size[0] / 1280
    a = np.asarray(img.convert("RGB").crop((int(40 * k), 0, int(1240 * k), int(FOOT_Y * k))), dtype=int)
    bg = np.array(img.convert("RGB").getpixel((3, 3)))
    ink = (np.abs(a - bg).sum(axis=2) > 24).sum(axis=1) > 2   # a pale panel is content too
    runs, start = [], None
    for y, on in enumerate(list(ink) + [False]):
        if on and start is None:
            start = y
        elif not on and start is not None:
            runs.append((start / k, y / k))
            start = None
    if not runs or runs[0][0] > 60:
        return None
    top, end, i = runs[0][0], runs[0][1], 1
    while i < len(runs) and runs[i][0] - end < 14:    # the next line of the same title, or a descender's row
        end = runs[i][1]
        i += 1
    if i >= len(runs):
        return None
    pitch = title_pt * 4 / 3 * 1.04                    # a title line, top to top
    return max(1, math.ceil((end - top) / pitch - 0.25)), end, runs[i][0]


FIGURE = re.compile(r"(?:[₹$£€]\s?\d[\d,]*(?:\.\d+)?(?:\s?(?:Cr|crore|lakh|k|m|bn|million|billion)\b)?"
                    r"|\d[\d,]*(?:\.\d+)?\s?(?:%|Cr\b|crore\b|lakh\b|million\b|billion\b|bn\b))", re.I)


def figure_key(f: str) -> str:
    return re.sub(r"crore", "cr", re.sub(r"[\s,]", "", f.lower()))


def repeated_figures(title: str, others: list[str]) -> list[tuple[str, int]]:
    """Figures with a unit that the title states and the slide then writes at least twice more.
    Once on the picture proves the title; a third and fourth time is the same thing said again."""
    out = []
    for f in dict.fromkeys(FIGURE.findall(title)):
        key = figure_key(f)
        n = sum(1 for t in others if key in {figure_key(x) for x in FIGURE.findall(t)})
        if n >= 2:
            out.append((f.strip(), n + 1))
    return out


def picture_id(img: Image.Image) -> str:
    """A short id of what the slide looks like. A slide that is rebuilt and looks the same keeps its id."""
    small = img.convert("L").resize((320, 180), Image.BILINEAR)
    return hashlib.sha256(small.tobytes()).hexdigest()[:16]


SAME_LOOK = 0.01     # share of the picture that differs: below this it is the same slide (a page number moved)
BIG_CHANGE = 0.15    # share of the picture that differs: above this the review has redrawn the slide, not tidied it


def picture_change(a: Image.Image, b: Image.Image) -> float:
    """Share of the slide picture that differs between two renders. A reworded line or a moved
    edge changes a few percent; another layout or another main picture changes far more."""
    x, y = (np.asarray(i.convert("L").resize((1280, 720), Image.BILINEAR).filter(ImageFilter.GaussianBlur(6)).resize((160, 90), Image.BILINEAR),
                       dtype=int) for i in (a, b))
    return float((np.abs(x - y) > 8).mean())   # blurred first, so thin lines and text count by the area they take up


def before_after(before: Path, after: Path, out: Path, n: int) -> Path:
    """One picture for the person: the slide before the review on the left, after it on the right."""
    tw, th, pad, lab = 900, 506, 20, 34
    sheet = Image.new("RGB", (2 * tw + 3 * pad, th + lab + 2 * pad), "white")
    dr = ImageDraw.Draw(sheet)
    for k, (p, name) in enumerate(((before, "BEFORE the review"), (after, "AFTER the review (in the deck now)"))):
        x = pad + k * (tw + pad)
        dr.text((x, pad), f"Slide {n}: {name}", fill=(40, 40, 40), font_size=20)
        sheet.paste(Image.open(p).convert("RGB").resize((tw, th), Image.LANCZOS), (x, pad + lab))
        dr.rectangle((x, pad + lab, x + tw - 1, pad + lab + th - 1), outline=(170, 170, 170))
    sheet.save(out)
    return out


def blank_entry(n: int, pid: str, title: str) -> dict:
    return {"slide": n, "title": title, "picture": pid, "eye_goes_to": "", "findings": [], "nothing_found": False}


def entry_problem(e: dict) -> str | None:
    """Why this slide's entry does not count as a review, or None when it does."""
    if len(str(e.get("eye_goes_to", "")).split()) < 3:
        return "not reviewed: say in \"eye_goes_to\" what stands out first in the blurred copy (three words or more)"
    if e.get("redrawn"):
        ch = e.get("change") or {}
        if len(str(ch.get("what", "")).split()) < 3 or len(str(ch.get("why", "")).split()) < 3:
            return ("the review changed this slide a lot: fill \"change\" with \"what\" changed and \"why\", for the person, who gets "
                    f"{e['redrawn'].get('picture')} to choose from")
        if not ch.get("restore") or not (Path(e["redrawn"].get("folder", ".")) / str(ch["restore"])).exists():
            return ("the review changed this slide a lot: save the slide's block from the spec as it was before the change and name the file in "
                    "\"change\": {\"restore\": ...} (a path inside the review folder), so the earlier version can be put back")
    finds = e.get("findings") or []
    if not finds and e.get("nothing_found") is not True:
        return "not reviewed: list each finding with its fix, or set \"nothing_found\": true"
    if finds and e.get("nothing_found") is True:
        return "says \"nothing_found\" and lists findings: keep one"
    for f in finds:
        if not isinstance(f, dict) or len(str(f.get("what", "")).split()) < 3:
            return "a finding needs \"what\": what is wrong, in words"
        if len(str(f.get("left_because", "")).split()) < 4:
            return (f"finding still on the slide (\"{str(f.get('what'))[:40]}\"): fix it and rebuild, which sets this entry aside for a new look, "
                    "or give \"left_because\" (a reason of four words or more, reported to the person)")
    return None


def merge_notes(path: Path, slides: list[tuple[str, str]], same_look=None) -> tuple[list[dict], list[str]]:
    """Carry over the entries whose picture has not changed; start a blank one for every other slide,
    keeping what was written before under "earlier". Returns the entries and what changed.

    A slide that only moved (another slide was added or removed before it) has a new page number in
    its corner and so a new picture id. `same_look(old_id, new_id)` says whether two pictures are the
    same slide but for such a detail; its entry is then carried over, and a slide is never compared
    with whatever slide had its number before."""
    old = []
    if path.exists():
        try:
            old = json.loads(path.read_text()).get("slides", [])
        except (ValueError, AttributeError):
            old = []
    old = [e for e in old if isinstance(e, dict)]
    by_pic = {e.get("picture"): e for e in old}
    by_no = {e.get("slide"): e for e in old}
    new_pics = {pid for pid, _ in slides}
    new_titles = {title for _, title in slides}
    out, changed = [], []
    for n, (pid, title) in enumerate(slides, 1):
        if pid in by_pic:
            e = dict(by_pic[pid]); e["slide"], e["title"] = n, title
            out.append(e)
            continue
        named = [e for e in old if e.get("title") == title and e.get("picture") not in new_pics]
        moved = next((e for e in named if same_look and same_look(e.get("picture"), pid)), None)
        if moved:
            e = dict(moved); e["slide"], e["picture"] = n, pid
            out.append(e)
            continue
        e = blank_entry(n, pid, title)
        at_n = by_no.get(n) or {}
        # The slide that had this number is "earlier" only when it has gone from the deck: if its picture or its
        # title is still there, it moved, and this one is new.
        free = at_n.get("picture") not in new_pics and at_n.get("title") not in new_titles
        prev = named[0] if len(named) == 1 else (at_n if not named and free else None)
        if prev and (prev.get("eye_goes_to") or prev.get("findings") or prev.get("nothing_found")):
            e["earlier"] = (prev.get("earlier") or []) + [{k: prev.get(k) for k in ("picture", "eye_goes_to", "findings", "nothing_found")}]
            changed.append(f"Slide {n}: the picture changed since it was reviewed. Look at the new picture and fill the entry again.")
        out.append(e)
    return out, changed


def review_slide(slide, img: Image.Image, accent: str | None) -> dict:
    shapes = [sh for sh in walk(slide.shapes) if sh.width and sh.height]
    look: list[str] = []
    rules: list[str] = []
    texts = [(sh, font_sizes(sh)) for sh in shapes]
    sized = [(sh, max(sz)) for sh, sz in texts if sz]
    # A cover or divider has no title at the top; it is judged as a whole.
    title = max((t for t in sized if px(t[0].top) + px(t[0].height) < 130), key=lambda t: t[1], default=None)
    title_box = None
    if title:
        tsh = title[0]
        # Where the title sits: its left edge and the edge its text is anchored to. A title anchored to the
        # top of its box starts at the same place whether it runs to one line or two, though the box of a
        # two-line title is taller; comparing the bottom edges of such boxes reports a move that is not there.
        grows_up = tsh.text_frame.vertical_anchor is not None and "BOTTOM" in str(tsh.text_frame.vertical_anchor)
        title_box = [round(px(tsh.left)), round(px(tsh.top) + (px(tsh.height) if grows_up else 0)), "ends" if grows_up else "starts"]
    body_top = (px(title[0].top) + px(title[0].height) + 4) if title else 100
    if title:
        top = title_text_top(title[0], title[1])
        if top < TOP_MARGIN:
            rules.append(f"top margin: the title's first line starts {max(0, round(top))} px from the top edge, minimum {TOP_MARGIN}. "
                         "A two-line title must not climb to the edge: tighten its line spacing or shorten it.")

    # focus
    regions = heavy_regions(img, int(body_top), 668)
    if not title:
        pass  # cover or divider: no body to weigh
    elif not regions:
        look.append("focus: nothing in the body stands out when blurred. Decide what proves the title and give it the weight.")
    elif len(regions) >= 2 and regions[1][0] >= 0.6 * regions[0][0]:
        spots = ", ".join(f"({int(c[0])},{int(c[1])})" for _, c in regions[:3])
        look.append(f"focus: {len(regions)} regions carry similar weight, at {spots}. Check that one clearly wins.")

    # accent
    # Exceptions, both deliberate: a word in the title coloured to name the mark is the key to
    # the colour, not another place; and shapes that touch (a line and its end dot) are one mark.
    acc = [sh for sh in shapes if uses_accent(sh._element, accent) and not (title and sh is title[0])]
    # Shapes grouped into one drawn chart (a Marimekko, share bars) are one place, like a native chart.
    in_group = lambda sh: sh._element.getparent().tag.endswith("}grpSp")  # noqa: E731
    drawn_charts = {id(sh._element.getparent()) for sh in acc if in_group(sh)}
    charts = [sh for sh in shapes if getattr(sh, "has_chart", False)]
    # On a chart drawn from shapes, the marks of the highlighted series (five accent bars, one a group) are one place,
    # as they are in a native chart, and a value written on or beside such a mark belongs to it.
    data_drawn = str(getattr(slide, "name", "") or "").startswith("chart")
    loose = [sh for sh in acc if not in_group(sh)]
    series = []
    if data_drawn or str(getattr(slide, "name", "") or "").startswith("marks"):
        series = [sh for sh in loose if not (sh.has_text_frame and sh.text_frame.text.strip())]
        # A highlight is a few marks among neutral ones. Where every mark of that shape carries the accent, nothing
        # is highlighted, and each one counts as a place of its own.
        kinds = {sh.auto_shape_type for sh in series if sh.shape_type == 1}
        # The marks are the bars and columns of the chart; for other shapes (dots, balls), those of the same kind and size.
        bars = {id(s) for _, g in chart_marks(shapes) for s in g}
        sizes = {(round(px(sh.width)), round(px(sh.height))) for sh in series}
        plain = [sh for sh in shapes if sh.shape_type == 1 and sh not in series and sh.auto_shape_type in kinds
                 and not (sh.has_text_frame and sh.text_frame.text.strip()) and px(sh.top) > 100 and _neutral_fill(sh, accent)
                 and (id(sh) in bars or (round(px(sh.width)), round(px(sh.height))) in sizes)]
        if kinds and not plain:
            series = []
        near = lambda a, b: (px(a.left) - 16 < px(b.left) + px(b.width) and px(b.left) - 16 < px(a.left) + px(a.width)   # noqa: E731
                             and px(a.top) - 16 < px(b.top) + px(b.height) and px(b.top) - 16 < px(a.top) + px(a.height))
        loose = [sh for sh in loose if sh not in series and not any(near(sh, m) for m in series)]
    acc_n = accent_places(loose) + (1 if series else 0) + len(drawn_charts) \
        + sum(1 for sh in charts if uses_accent(sh.chart._chartSpace, accent))
    if acc_n > ACCENT_MAX:
        rules.append(f"accent: used in {acc_n} places, limit {ACCENT_MAX}. Keep it for what the title names; make the rest neutral.")

    # type
    sizes = sorted({s for sh, sz in texts for s in sz if px(sh.top) < 660})  # footer and page number aside
    display = [s for s in sizes if s >= DISPLAY_FROM]
    if len(display) > 1 and title:
        rules.append(f"type: {len(display)} display sizes ({', '.join(f'{s:g}' for s in display)}). One big-figure size a slide.")
    # Text under 12 pt is a caption: one short label. A sentence at that size is body text set too small.
    body_small = [(min(r.font.size.pt for r in p.runs if r.font.size), "".join(r.text for r in p.runs))
                  for sh, sz in texts if sz and px(sh.top) < 660 for p in sh.text_frame.paragraphs
                  if any(r.font.size and r.font.size.pt < BODY_MIN for r in p.runs) and len("".join(r.text for r in p.runs)) > CAPTION_MAX]
    if body_small:
        rules.append(f"type: a sentence at {min(s for s, _ in body_small):g} pt (\"{body_small[0][1][:24]}\"), minimum {BODY_MIN} pt. "
                     f"Smaller text is for captions of up to {CAPTION_MAX} characters.")

    # contrast
    faint = []
    for sh, big in sized:
        if len(sh.text_frame.text.strip()) < 3:
            continue  # one or two small glyphs are all edge pixels; the measure is not reliable
        ratio = text_contrast(img, (px(sh.left), px(sh.top), px(sh.width), px(sh.height)))
        need = 3.0 if big >= 18 else 4.5
        if ratio is not None and ratio < need:
            faint.append(f"\"{sh.text_frame.text.strip()[:28]}\" {ratio:.1f}:1")
    if faint:
        rules.append("contrast: " + "; ".join(faint[:4]) + ". Minimum 4.5:1, or 3:1 for text of 18 pt and more.")

    # alignment
    big = [sh for sh in shapes if sh.shape_type == 1 and px(sh.width) > 40 and px(sh.height) > 24]  # boxes, not text frames
    # On a chart drawn from shapes, a bar is as long as its value and the bars stand as far apart as their number
    # allows. Only those two things are left to the data: the marks are checked for a shared start and an even step
    # instead, and every other box on the slide is held to the lattice as usual.
    groups = chart_marks(shapes) if data_drawn else []
    mark_ids = {id(s) for _, g in groups for s in g}
    laid = [sh for sh in big if id(sh) not in mark_ids]
    lefts = near_misses([px(sh.left) for sh in laid])
    tops = near_misses([px(sh.top) for sh in laid])
    bottoms = near_misses([px(sh.top) + px(sh.height) for sh in laid if px(sh.height) > 60])
    rights = near_misses([px(sh.left) + px(sh.width) for sh in laid if px(sh.width) > 60])
    for name, pairs in (("left", lefts), ("top", tops), ("bottom", bottoms), ("right", rights)):
        if pairs:
            rules.append(f"alignment: {name} edges miss by 1 to 3 px at {', '.join(f'{a}/{b}' for a, b in pairs[:4])}. Make them share one edge.")
    for fault in chart_faults(groups):
        rules.append(f"chart: {fault}.")
    bad_gaps = grid_gaps(big, groups)
    if bad_gaps:
        rules.append(f"grid: gaps between boxes of {', '.join(bad_gaps[:6])}. Every gap is a multiple of {GAP} px.")

    # empty boxes
    hollow = []
    for sh in shapes:
        if sh.shape_type == 1 and px(sh.height) >= 140 and px(sh.width) >= 150 and px(sh.width) < 1270:
            tail = empty_tail(img, (px(sh.left), px(sh.top), px(sh.width), px(sh.height)))
            if 0.45 <= tail < 1.0:
                hollow.append(f"box at ({round(px(sh.left))},{round(px(sh.top))}) {tail:.0%} empty")
    if hollow:
        look.append("empty: " + "; ".join(hollow[:4]) + ". Size boxes to their content, or balance the content between them.")

    # words and lines
    words = sum(len(sh.text_frame.text.split()) for sh in shapes if sh.has_text_frame)
    if words > 130:
        look.append(f"words: {words} words. Above about 130 a slide stops reading at a glance; cut or split.")
    for sh, big in sized:
        tf = sh.text_frame
        if px(sh.top) > 660 or (px(sh.top) + px(sh.height) > 690 and tf.text.lstrip().lower().startswith("source")):
            continue  # source line (also one that takes two lines and so starts higher) and page number
        for p in tf.paragraphs:
            n = len("".join(r.text for r in p.runs))
            per_line = (px(sh.width) * 0.75) / (big * 0.5)
            # The limit is for text that wraps, where the eye has to find the next line. One
            # unwrapped line (a chart key, a one-line note) may run the width of the page.
            if big <= 15 and per_line > LINE_MAX and n > per_line * 1.15:  # Calibri sets about 15% more than the 0.5 em estimate
                rules.append(f"lines: wrapped lines of about {int(per_line)} characters (\"{p.runs[0].text[:24]}\"), limit {LINE_MAX}.")
            if p.alignment is not None and int(p.alignment) == 2 and n / max(1, per_line) > 2.2:
                rules.append(f"lines: centred paragraph of three or more lines (\"{p.runs[0].text[:24]}\"). Left-align running text.")
    # empty bands: space left over under the title or above the source line
    centred = False
    if title:
        # From where the title's own ink ends: a large title's descenders reach below its box.
        tg = title_gap(img, title[1])
        start = max(body_top, tg[1] + 2) if tg else body_top
        rows = ink_rows(img, start + 2, FOOT_Y)
        if rows:
            gap_top, gap_bottom = rows[0] - body_top, FOOT_Y - rows[1]
            centred = centred_on_purpose(sizes, gap_top, gap_bottom)
            if centred:
                pass
            elif gap_top >= BAND_TOP:
                look.append(f"band: {round(gap_top)} px are empty between the title and the first thing under it. Start the content under the title, "
                            "or let it fill the page.")
            if not centred and gap_bottom >= BAND_BOTTOM:
                look.append(f"band: the lowest {round(gap_bottom)} px above the source line are empty. Give the content more height, or another picture, if it has more to show; "
                            "if it is simply short, leave the space at the bottom and do not move the content down.")
        # one figure said three times
        t_text = title[0].text_frame.text
        others = [sh.text_frame.text for sh in shapes if sh.has_text_frame and sh is not title[0] and px(sh.top) < 660 and sh.text_frame.text.strip()]
        for f, n in repeated_figures(t_text, others):
            look.append(f"repeat: \"{f}\" is written {n} times on this slide, the title included. The title and one place on the picture are enough.")

    # the gap under the title, measured on the picture and judged against the deck in main()
    gap = None
    if title:
        g = title_gap(img, title[1])
        if g:
            gap = {"lines": g[0], "px": round(g[2] - g[1]), "box_px": round(px(title[0].height))}
    # nothing may run past the bottom of the body area into the source line
    low = [sh for sh in shapes if px(sh.top) < 640 and px(sh.top) + px(sh.height) > FOOT_Y + 6 and px(sh.height) < 700
           and (getattr(sh, "has_text_frame", False) and sh.text_frame.text.strip() or sh.shape_type in (1, 13, 3))]
    if low and title:
        worst = max(px(sh.top) + px(sh.height) for sh in low)
        rules.append(f"bottom edge: content runs to y={round(worst)}, past the body area (ends at {FOOT_Y - 4}). A layout sizes itself to the "
                     "space left under the title and lead; shorten the content or fix the layout's fixed height.")

    return {"rules": rules, "look_at": look, "title_anchor": title_box, "title_gap": None if centred else gap, "accent_places": acc_n, "font_sizes": sizes, "words": words,
            "heavy_regions": [[round(s, 2), [int(c[0]), int(c[1])]] for s, c in regions[:4]]}


def squint_sheet(imgs: list[Path], out: Path, tw: int = 520):
    th = int(tw * 9 / 16)
    pad, lab = 16, 22
    sheet = Image.new("RGB", (2 * tw + 3 * pad, len(imgs) * (th + lab + pad) + pad), "white")
    dr = ImageDraw.Draw(sheet)
    for i, p in enumerate(imgs):
        im = Image.open(p).convert("RGB")
        y = pad + i * (th + lab + pad)
        dr.text((pad, y), f"Slide {i + 1}    left: as built    right: squint (blurred) - what stands out first?", fill=(70, 70, 70))
        thumb = im.resize((tw, th), Image.LANCZOS)
        sheet.paste(thumb, (pad, y + lab))
        sheet.paste(thumb.filter(ImageFilter.GaussianBlur(7)), (2 * pad + tw, y + lab))
        for x in (pad, 2 * pad + tw):
            dr.rectangle((x, y + lab, x + tw - 1, y + lab + th - 1), outline=(200, 200, 200))
    sheet.save(out)
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description="Measure what a designer would look at on each slide. Not a score.")
    ap.add_argument("pptx", type=Path)
    ap.add_argument("--out", type=Path, default=Path("design_review"))
    ap.add_argument("--strict", action="store_true", help="exit with status 1 when an exact rule is broken")
    ap.add_argument("--ready", action="store_true", help="exit with status 1 unless every slide has a filled entry in review_notes.json "
                    "for its picture as it is now, and no exact rule is broken")
    a = ap.parse_args()
    if not a.pptx.exists():
        print(f"Error: file not found: {a.pptx}", file=sys.stderr)
        return 2
    a.out.mkdir(parents=True, exist_ok=True)
    for old in a.out.glob("slide_*.png"):
        old.unlink()
    imgs = render_slides.try_powerpoint_com(a.pptx, a.out) or render_slides.try_libreoffice(a.pptx, a.out)
    if not imgs:
        print("No renderer found (PowerPoint or LibreOffice). The review needs real pictures of the slides.", file=sys.stderr)
        return 2
    prs = Presentation(str(a.pptx))
    accent = accent_hex(prs)
    results = []
    for slide, p in zip(prs.slides, imgs):
        results.append(review_slide(slide, Image.open(p), accent))
    # deck-wide: the title sits in the same place on every slide
    for kind in ("starts", "ends"):
        anchors = Counter(tuple(r["title_anchor"][:2]) for r in results[1:] if r["title_anchor"] and r["title_anchor"][2] == kind)
        if not anchors:
            continue
        usual = anchors.most_common(1)[0][0]
        for r in results[1:]:
            t = r["title_anchor"]
            if t and t[2] == kind and (abs(t[0] - usual[0]) > 1 or abs(t[1] - usual[1]) > 2):
                r["rules"].append(f"consistency: the title {kind} at x={t[0]}, y={t[1]}; on most slides it {kind} at x={usual[0]}, y={usual[1]}. "
                                    "The title should not move from slide to slide.")
    # the gap between title and content, against the deck's usual one
    gaps = [r["title_gap"]["px"] for r in results[1:] if r.get("title_gap")]
    if len(gaps) >= 3:
        usual = sorted(gaps)[len(gaps) // 2]
        for r in results[1:]:
            g = r.get("title_gap")
            if not g or g["px"] < usual + GAP_OVER:
                continue
            if g["lines"] == 1 and g["box_px"] >= 60:
                r["rules"].append(f"gap: {g['px']} px between the title and the content, {usual} px on most slides. The title prints on one line "
                                  "but the content was placed for two. Rebuild with the current builder, or shorten the title by a word.")
            else:
                r["look_at"].append(f"gap: {g['px']} px between the title and the content, {usual} px on most slides. Start the content under the title.")
    # ...and against a fixed limit, so a deck where every slide has the band does not pass on its own median
    for r in results[1:]:
        g = r.get("title_gap")
        if g and g["lines"] == 1 and g["px"] >= GAP_MAX and not any(x.startswith("gap:") for x in r["rules"]):
            r["rules"].append(f"gap: {g['px']} px between the one-line title and the content; the limit is {GAP_MAX} px and the usual gap is about 45; short content starts at the top too. "
                              "The content stands in the middle, or was placed for a two-line title or a lead that is not there. Rebuild with the current builder; in a "
                              "custom layout, start the content at BODY_Y0.")
            r["look_at"] = [x for x in r["look_at"] if not x.startswith("gap:")]
    deck_sizes = sorted({s for r in results for s in r["font_sizes"] if s < DISPLAY_FROM})
    deck_rules = []
    if len(deck_sizes) > TEXT_SIZES:
        deck_rules.append(f"type: the deck uses {len(deck_sizes)} text sizes ({', '.join(f'{s:g}' for s in deck_sizes)}), limit {TEXT_SIZES}.")
    sheet = squint_sheet(imgs, a.out / "squint_sheet.png")
    (a.out / "design_review.json").write_text(json.dumps(results, indent=1) + "\n")
    broken = len(deck_rules)
    for item in deck_rules:
        print(f"Deck: RULE {item}")
    for i, r in enumerate(results, 1):
        print(f"Slide {i}: " + ("rules met, nothing flagged to look at" if not r["look_at"] and not r["rules"] else ""))
        for item in r["rules"]:
            print(f"  RULE  {item}")
        for item in r["look_at"]:
            print(f"  LOOK  {item}")
        broken += len(r["rules"])
    print(f"\n{broken} exact rule(s) broken. RULE lines are measured and must be fixed. LOOK lines say where to look:")
    print(f"open {sheet} and every slide picture, and judge them with references/design-review.md.")

    # the written review: one entry a slide, tied to the picture it was written about
    def slide_title(slide):
        ts = [sh for sh in walk(slide.shapes) if sh.has_text_frame and sh.text_frame.text.strip() and px(sh.top) < 130]
        return ts[0].text_frame.text.strip().replace("\n", " ")[:90] if ts else ""
    notes_path = a.out / "review_notes.json"
    # Keep every picture by its id, so a slide the review changes can be shown beside what it was.
    kept = a.out / "pictures"
    kept.mkdir(exist_ok=True)
    ids = [picture_id(Image.open(p)) for p in imgs]
    new_at = dict(zip(ids, imgs))

    def same_look(old_id, new_id):   # the same slide but for its page number or a pixel of rendering
        was = kept / f"{old_id}.png"
        return was.exists() and picture_change(Image.open(was), Image.open(new_at[new_id])) < SAME_LOOK
    entries, changed = merge_notes(notes_path, [(i, slide_title(s)) for i, s in zip(ids, prs.slides)], same_look)
    for e, r, p in zip(entries, results, imgs):
        e["measured"] = r["rules"] + r["look_at"]
        now = kept / f"{e['picture']}.png"
        if not now.exists():
            Image.open(p).save(now)
        last = (e.get("earlier") or [{}])[-1]
        was = kept / f"{last.get('picture')}.png"
        if last.get("findings") and was.exists() and not e.get("redrawn"):
            share = picture_change(Image.open(was), Image.open(now))
            if share >= BIG_CHANGE:
                pic = before_after(was, now, a.out / f"before_after_slide_{e['slide']:02d}.png", e["slide"])
                e["redrawn"] = {"share_changed": round(share, 2), "picture": pic.name, "folder": str(a.out)}
                e.setdefault("change", {"what": "", "why": "", "restore": ""})
                print(f"Slide {e['slide']}: the review changed this slide a lot ({share:.0%} of the picture). Before and after: {pic}")
    notes_path.write_text(json.dumps({"deck": a.pptx.name, "how": "For every slide: look at the blurred copy, write what the eye lands on in "
                                      "eye_goes_to, then list findings as {what, fix} or set nothing_found to true. Fix, rebuild, run again: a slide "
                                      "whose picture changed gets a new blank entry. A finding that stays needs left_because.",
                                      "slides": entries}, indent=1, ensure_ascii=False) + "\n")
    open_slides = [(e["slide"], entry_problem(e)) for e in entries if entry_problem(e)]
    for line in changed:
        print(line)
    done = len(entries) - len(open_slides)
    print(f"Written review: {done} of {len(entries)} slides reviewed in {notes_path}.")
    for n, why in open_slides if a.ready else open_slides[:3]:
        print(f"  Slide {n}: {why}")
    if not a.ready and len(open_slides) > 3:
        print(f"  and {len(open_slides) - 3} more. Run with --ready to list them all; a deck is not ready until it passes.")
    if a.ready:
        if open_slides or broken:
            print("NOT READY: the designer review is not complete for this file.")
            return 1
        left = sum(len(e.get("findings") or []) for e in entries)
        fixed = sum(len(x.get("findings") or []) for e in entries for x in e.get("earlier") or [])
        print(f"REVIEWED: every slide looked at as it is now. {fixed} finding(s) fixed in earlier rounds, {left} left with a reason.")
        for e in entries:
            if e.get("redrawn"):
                print(f"  For the person to choose, slide {e['slide']}: {a.out / e['redrawn']['picture']}. Changed: {e['change']['what']} "
                      f"Why: {e['change']['why']} To put the earlier version back: {e['change']['restore']}")
    return 1 if broken and a.strict else 0


if __name__ == "__main__":
    raise SystemExit(main())
