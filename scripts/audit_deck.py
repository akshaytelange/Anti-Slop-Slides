"""Automated Anti-Slop auditor for PowerPoint (.pptx) decks.

Scores decks 0-100 against Analyst Academy's 31 AI slide tells:
- Strong diagnostic tells: eyebrows above title, colon/em-dash titles,
  overlaps, out-of-bounds shapes, leftover placeholders, takeaway boxes/banners,
  and full-height edge strips.
- Some signal: banned buzzwords, inflated significance, bullet walls.
- Weak/consulting polish: generic titles, title word count, drop shadows,
  vague attributions, contrast tics, native chart hygiene, saturated color sprawl,
  font/size sprawl, missing sources, and tidy future-outlook endings.

Usage:
    python audit_deck.py path/to/deck.pptx
    python audit_deck.py path/to/deck.pptx --json
    python audit_deck.py path/to/deck.pptx --no-cover   # slide 1 is a content slide
    python audit_deck.py path/to/deck.pptx --strict     # also exit non-zero on REFLEX findings
"""

from __future__ import annotations

import argparse
from zipfile import BadZipFile

from lxml.etree import XMLSyntaxError
from pptx.exc import PackageNotFoundError
import colorsys
import json
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Any

from pptx import Presentation
from pptx.enum.chart import XL_CHART_TYPE
from pptx.enum.dml import MSO_COLOR_TYPE, MSO_FILL_TYPE
from pptx.enum.shapes import MSO_SHAPE, MSO_SHAPE_TYPE
from pptx.enum.text import MSO_ANCHOR
from pptx.oxml.ns import qn

BANNED_WORDS = [
    r"\bunlock(?:s|ed|ing)?\b",
    r"\belevat(?:e|es|ed|ing)\b",
    r"\bdelv(?:e|es|ed|ing)\b",
    r"\bdive\s+in\b",
    r"\bleverag(?:e|es|ed|ing)\b",
    r"\bempower(?:s|ed|ing)?\b",
    r"\bharness(?:es|ed|ing)?\b",
    r"\bseamless(?:ly)?\b",
    r"\brobust\b",
    r"\bgame[-\s]?changer\b",
    r"\bcutting[-\s]?edge\b",
    r"\btransformative\b",
    r"\bsynerg(?:y|ies)\b",
    r"\bjourney\b",
    r"\bin\s+today['’]?s\s+fast[-\s]?paced\s+world\b",
    r"\blet['’]?s\s+explore\b",
]

INFLATED_PATTERNS = [
    r"\bpivotal\b",
    r"\btestament\s+to\b",
    r"\bcrucial\s+role\b",
    r"\bmarks\s+a\s+shift\b",
    r"\bbroader\s+trend\b",
]

VAGUE_ATTR_PATTERNS = [
    r"\bexperts\s+say\b",
    r"\bstudies\s+show\b",
    r"\bmany\s+believe\b",
    r"\bindustry\s+reports?\s+suggest\b",
]

CONTRAST_TIC_PATTERNS = [
    r"\bit['’]?s\s+not\s+just\b",
    r"\bnot\s+only\b.{1,60}\bbut\b",
]

# Production slips: template or tool leftovers that never belong on a slide.
PLACEHOLDER_PATTERNS = [
    r"click\s+to\s+add",
    r"\[detail\]",
    r"\bxxx+\b",
    r"\bseries\s+1\b",
    r"\blorem\s+ipsum\b",
]

# Honest gap markers that SKILL.md asks for when data is missing. In a draft
# they are open items (listed, no score cost, ship status DRAFT); with
# --final they are FLOOR findings like any other placeholder.
OPEN_ITEM_PATTERNS = [
    r"\[xx\]",
    r"\[data\s+needed[^\]]*\]?",
    r"\[source\s+needed[^\]]*\]?",
    r"\btbd\b",
    # The mark the layout library prints on a slide whose figures are assumed (build_layouts.py, "assumed").
    r"assumed, not measured",
]

GENERIC_TITLES = {
    "overview",
    "summary",
    "executive summary",
    "key insights",
    "insights",
    "next steps",
    "introduction",
    "agenda",
    "market landscape",
    "market overview",
    "challenges and future prospects",
    "future prospects",
    "conclusion",
    "thank you",
    "thanks",
}

TAKEAWAY_PREFIX_RE = re.compile(
    r"^\s*(key\s+takeaway|so\s+what|bottom\s+line|why\s+this\s+matters)\b\s*[:\-—]?",
    re.IGNORECASE,
)

PIE_TYPES = {
    XL_CHART_TYPE.PIE,
    XL_CHART_TYPE.PIE_EXPLODED,
    XL_CHART_TYPE.PIE_OF_PIE,
    XL_CHART_TYPE.BAR_OF_PIE,
    XL_CHART_TYPE.THREE_D_PIE,
    XL_CHART_TYPE.THREE_D_PIE_EXPLODED,
    XL_CHART_TYPE.DOUGHNUT,
    XL_CHART_TYPE.DOUGHNUT_EXPLODED,
}


def emu_to_in(val: int | None) -> float:
    return (val or 0) / 914400.0


A_NS = "http://schemas.openxmlformats.org/drawingml/2006/main"
P_NS = "http://schemas.openxmlformats.org/presentationml/2006/main"
_THEME_EFFECT_CACHE: dict[int, list[bool]] = {}


def _style_ref_idx(shape, tag: str) -> int:
    """Return idx of p:style/a:<tag> (fillRef, effectRef, lnRef), or 0 when absent."""
    el = shape._element.find(f"{{{P_NS}}}style/{{{A_NS}}}{tag}")
    if el is None:
        return 0
    try:
        return int(el.get("idx", "0"))
    except ValueError:
        return 0


def _sppr(shape):
    return shape._element.find(f"{{{P_NS}}}spPr")


def _theme_effect_has_shadow(shape) -> list[bool]:
    """For each theme effectStyle (1-based idx), whether it carries a shadow."""
    try:
        master = shape.part.slide.slide_layout.slide_master
    except Exception:
        return []
    key = id(master.part)
    if key in _THEME_EFFECT_CACHE:
        return _THEME_EFFECT_CACHE[key]
    flags: list[bool] = []
    try:
        from lxml import etree
        from pptx.opc.constants import RELATIONSHIP_TYPE as RT

        theme_part = master.part.part_related_by(RT.THEME)
        root = etree.fromstring(theme_part.blob)
        for es in root.iter(f"{{{A_NS}}}effectStyle"):
            xml = etree.tostring(es).decode()
            flags.append(("outerShdw" in xml) or ("innerShdw" in xml))
    except Exception:
        flags = []
    _THEME_EFFECT_CACHE[key] = flags
    return flags


def shape_has_shadow(shape) -> bool:
    """Explicit shadow XML, or a theme effect style (p:style/a:effectRef) that resolves to a shadow."""
    xml = shape._element.xml
    if ("outerShdw" in xml) or ("innerShdw" in xml):
        return True
    sppr = _sppr(shape)
    if sppr is not None and sppr.find(f"{{{A_NS}}}effectLst") is not None:
        return False  # explicit (empty) effect list overrides the theme
    idx = _style_ref_idx(shape, "effectRef")
    if idx <= 0:
        return False
    flags = _theme_effect_has_shadow(shape)
    if 1 <= idx <= len(flags):
        return flags[idx - 1]
    return False


def _iter_shapes(shapes):
    """Yield every shape including children nested inside PowerPoint group shapes."""
    for sh in shapes:
        yield sh
        if hasattr(sh, "shapes"):
            try:
                yield from _iter_shapes(sh.shapes)
            except Exception:
                pass


def shape_text(shape) -> str:
    if shape.has_text_frame:
        return " ".join(p.text.strip() for p in shape.text_frame.paragraphs if p.text.strip())
    if shape.has_table:
        cells = []
        for row in shape.table.rows:
            for cell in row.cells:
                t = cell.text.strip()
                if t:
                    cells.append(t)
        return " ".join(cells)
    return ""


def boxes_overlap(a: tuple[float, float, float, float], b: tuple[float, float, float, float], pad: float = 0.04) -> bool:
    ax1, ay1, ax2, ay2 = a
    bx1, by1, bx2, by2 = b
    return (ax1 + pad < bx2) and (ax2 - pad > bx1) and (ay1 + pad < by2) and (ay2 - pad > by1)


def _light_hairline(sh, w, h):
    """Exempt pale grid rules only when both thickness and color are known."""
    if min(w, h) >= 0.03:
        return False
    if sh.shape_type == MSO_SHAPE_TYPE.LINE:
        if not sh.line.width or emu_to_in(sh.line.width) >= 0.03:
            return False
        fill = sh.line.fill
    elif sh.shape_type == MSO_SHAPE_TYPE.AUTO_SHAPE and sh.auto_shape_type == MSO_SHAPE.RECTANGLE:
        fill = sh.fill
    else:
        return False
    if fill.type != MSO_FILL_TYPE.SOLID or fill.fore_color.type != MSO_COLOR_TYPE.RGB:
        return False
    r, g, b = fill.fore_color.rgb
    return 0.2126 * r + 0.7152 * g + 0.0722 * b >= 210


def _shape_collisions(shapes):
    """Compare sibling boxes only, since each group has its own coordinate system."""
    texts, obstacles = [], []
    for z, sh in enumerate(shapes):
        if hasattr(sh, "shapes"):
            yield from _shape_collisions(sh.shapes)
            continue
        left, top, w, h = map(emu_to_in, (sh.left, sh.top, sh.width, sh.height))
        bounds = (left, top, left + w, top + h)
        if sh.has_text_frame and sh.text.strip():
            # Allow for unused space in large boxes with a single short run.
            paras = sh.text_frame.paragraphs
            if len(paras) == 1 and len(paras[0].runs) == 1:
                run = paras[0].runs[0]
                if run.font.size:
                    em = run.font.size.pt / 72
                    width = min(w, (len(run.text) * 0.65 + 1) * em)
                    if paras[0].alignment in (None, 1):
                        bounds = (left, top, left + width, top + h)
                    if width < w and sh.text_frame.vertical_anchor in (None, 1):
                        bounds = (*bounds[:3], top + min(h, em * 1.55))
            texts.append((z, bounds, sh.text.strip()))
        elif (has_visible_fill(sh) or sh.has_table or sh.has_chart
              or sh.shape_type == MSO_SHAPE_TYPE.PICTURE
              or (sh.shape_type == MSO_SHAPE_TYPE.LINE and min(w, h) == 0)):
            if _light_hairline(sh, w, h):
                continue
            if sh.has_chart:
                # Native charts reserve a gutter for their axes and annotations.
                dx, dy = min(.18, w * .1), min(.08, h * .1)
                bounds = (left + dx, top + dy, left + w - dx, top + h - dy)
            obstacles.append((z, bounds, sh.name))
    for text_z, box, text in texts:
        for shape_z, other, name in reversed(obstacles):
            if not boxes_overlap(box, other, pad=0.08):
                continue
            x, y, right, bottom = box
            a, b, end, base = other
            # Labels deliberately placed on a background are common in matrices.
            if shape_z < text_z and a <= x + .04 and b <= y + .04 and end >= right - .04 and base >= bottom - .04:
                break
            yield {"severity": "STRONG", "tell": "#29 Text overlaps shape",
                   "detail": f'"{text[:40]}" intersects "{name}"'}


def is_filled(shape) -> bool:
    """Explicit solid fill only (used for reading an exact RGB)."""
    try:
        return shape.fill.type is not None and int(shape.fill.type) == 1  # SOLID
    except Exception:
        return False


def has_visible_fill(shape) -> bool:
    """True when the shape paints a background: explicit solid/gradient/pattern/picture fill,
    or no explicit fill but a theme style fillRef (default for inserted autoshapes)."""
    try:
        ftype = shape.fill.type
    except Exception:
        return False
    if ftype is not None:
        try:
            return int(ftype) in (1, 2, 3, 4, 6)  # SOLID, PATTERNED, GRADIENT, TEXTURED, PICTURE
        except Exception:
            return False
    sppr = _sppr(shape)
    if sppr is not None and sppr.find(f"{{{A_NS}}}noFill") is not None:
        return False
    return _style_ref_idx(shape, "fillRef") > 0


_SCHEME_SLOTS = {"TEXT_1": "dk1", "TEXT_2": "dk2", "BACKGROUND_1": "lt1", "BACKGROUND_2": "lt2", "DARK_1": "dk1",
                 "DARK_2": "dk2", "LIGHT_1": "lt1", "LIGHT_2": "lt2", **{f"ACCENT_{i}": f"accent{i}" for i in range(1, 7)}}


def _fill_rgb(shape):
    """The fill colour as RGB. A colour linked to the file's theme is looked up in that theme
    (lighter or darker steps of it count as the base colour)."""
    color = shape.fill.fore_color
    if color.type != MSO_COLOR_TYPE.SCHEME:
        return color.rgb
    slot = _SCHEME_SLOTS.get(getattr(color.theme_color, "name", ""))
    master = shape.part.slide_layout.slide_master if hasattr(shape.part, "slide_layout") else None
    if not slot or master is None:
        return None
    from pptx.opc.constants import RELATIONSHIP_TYPE as RT
    blob = master.part.part_related_by(RT.THEME).blob.decode("utf-8", "ignore")
    found = re.search(r"<a:" + slot + r">\s*<a:srgbClr val=\"([0-9A-Fa-f]{6})\"", blob)
    return bytes.fromhex(found.group(1)) if found else None


def get_saturated_rgb(shape) -> str | None:
    if not is_filled(shape):
        return None
    try:
        rgb = _fill_rgb(shape)
        if rgb is None:
            return None
        r, g, b = rgb[0] / 255.0, rgb[1] / 255.0, rgb[2] / 255.0
        _, s, v = colorsys.rgb_to_hsv(r, g, b)
        if s >= 0.35 and v >= 0.25:
            return f"#{rgb[0]:02X}{rgb[1]:02X}{rgb[2]:02X}"
    except Exception:
        return None
    return None


def is_margin_furniture(sh, slide_w: float | None) -> bool:
    """A tracker or status sticker in the top margin, in the right half of the slide.

    These are page furniture, not eyebrows: an eyebrow is a kicker over the title text.
    Only text that starts in the right half of the slide and sits entirely in the
    top 0.5 in (above any title text) qualifies.
    """
    if slide_w is None:
        return False
    left = emu_to_in(sh.left)
    bottom = emu_to_in(sh.top + sh.height)
    return left >= slide_w * 0.5 and bottom <= 0.5


def detect_title_and_eyebrow(slide, slide_h: float, is_cover: bool = False, slide_w: float | None = None) -> tuple[Any | None, list[Any]]:
    """Title is the largest-font text box in the upper 22% (or anywhere on cover)."""
    candidates = []
    max_top = slide_h * (0.85 if is_cover else 0.22)
    for sh in slide.shapes:
        if not sh.has_text_frame:
            continue
        txt = shape_text(sh)
        if not txt:
            continue
        top = emu_to_in(sh.top)
        if top > max_top:
            continue
        max_pt = 0.0
        for p in sh.text_frame.paragraphs:
            for r in p.runs:
                if r.font.size:
                    max_pt = max(max_pt, r.font.size.pt)
        candidates.append((sh, txt, top, max_pt))

    if not candidates:
        return None, []

    candidates.sort(key=lambda x: (-x[3], x[2]))
    title_entry = candidates[0]
    if not is_cover and len(title_entry[1].split()) <= 3:
        # A display figure near the top of the body is larger than the title above it. The title
        # is the sentence at the very top, not the figure under it.
        above = [c for c in candidates if c[2] < title_entry[2] - 0.2 and len(c[1].split()) >= 4 and c[3] >= 18]
        if above:
            title_entry = min(above, key=lambda x: x[2])
            candidates = [title_entry] + [c for c in candidates if c is not title_entry]
    _, _, title_top, title_pt = title_entry

    eyebrows = []
    for sh, txt, _, pt in candidates[1:]:
        sh_bottom = emu_to_in(sh.top + sh.height)
        if sh_bottom <= title_top + 0.08 and pt < title_pt and len(txt) <= 80 and not is_margin_furniture(sh, slide_w):
            eyebrows.append((sh, txt))

    return title_entry, eyebrows


def extract_numbers(text: str) -> list[float]:
    vals: list[float] = []
    # Strip quarter tags like Q2/Q3 and week tags like W1/W6 before scanning
    cleaned = re.sub(r"\b[QqWw][1-6]\b", " ", text)
    for m in re.finditer(r"(?<![A-Za-z0-9])(\d{1,3}(?:,\d{3})+|\d+)(?:\.(\d+))?(%?)", cleaned):
        num_s = m.group(1).replace(",", "")
        if m.group(2):
            num_s += "." + m.group(2)
        try:
            vals.append(float(num_s))
        except ValueError:
            continue
    return vals


NOVELTY_FONTS = {
    "comic sans ms",
    "papyrus",
    "impact",
    "brush script mt",
    "curlz mt",
    "chiller",
    "jokerman",
}


def _bold_title_lines(text: str, box_w_in: float, font_pt: float) -> int:
    try:
        sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "layouts"))
        import kit
        return kit.bold_lines(text, box_w_in * 96, font_pt)
    except Exception:
        return 99
    finally:
        sys.path.pop(0)


def estimate_wrapped_lines(text: str, box_w_in: float, font_pt: float) -> int:
    if not text or box_w_in <= 0 or font_pt <= 0:
        return 1
    # Average glyph width is a little under half the type size (measured on rendered slides: 24
    # characters of 24 pt bold fill 3.5 in). A wider guess reported text that fits as overflowing.
    chars_per_line = max(1, int((box_w_in * 72.0) / (font_pt * 0.45)))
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


def collect_slide_evidence_numbers(slide, title_shape) -> set[float]:
    evidence: set[float] = set()
    all_raw_nums: list[float] = []
    series_totals: list[float] = []
    for sh in _iter_shapes(slide.shapes):
        if title_shape is not None and sh == title_shape:
            continue
        txt = shape_text(sh)
        if txt:
            nums = extract_numbers(txt)
            evidence.update(nums)
            all_raw_nums.extend(n for n in nums if not (2020 <= n <= 2035))
        if sh.has_chart:
            try:
                series_list = list(sh.chart.series)
                # A number in a category or series name ("Pilot rate 52%") is on the page too
                for name in [*(str(c) for c in sh.chart.plots[0].categories), *(ser.name or "" for ser in series_list)]:
                    evidence.update(extract_numbers(name))
                for ser in series_list:
                    s_vals = [float(v) for v in ser.values if v is not None]
                    evidence.update(s_vals)
                    evidence.update(abs(v) for v in s_vals)
                    if s_vals:
                        series_totals.append(sum(s_vals))
                # Recognize waterfall/bridge start-to-end net delta (e.g., Total series first vs last non-zero)
                if len(series_list) >= 2:
                    for ser in series_list:
                        if (ser.name or "").strip().lower() in ("total", "totals"):
                            nz = [float(v) for v in ser.values if v is not None and abs(float(v)) > 1e-9]
                            if len(nz) >= 2:
                                diff = abs(nz[-1] - nz[0])
                                evidence.add(diff)
            except Exception:
                pass
    for tot in series_totals:
        evidence.add(tot)
        evidence.add(abs(tot))
    # A count the title states ("14 teams", "9 of 12 depots") is shown when the slide draws that many like things:
    # rows of a list, bars, marks. Shapes of one size, and texts that start at one left edge or one top edge,
    # are counted, and each count is a figure the slide shows.
    from collections import Counter
    sizes, lefts, tops = Counter(), Counter(), Counter()
    for sh in _iter_shapes(slide.shapes):
        if (title_shape is not None and sh == title_shape) or sh.width is None or sh.height is None:
            continue
        sizes[(round(sh.width / 38100), round(sh.height / 38100), sh.shape_type)] += 1
        if shape_text(sh).strip():
            lefts[round(sh.left / 38100)] += 1
            tops[round(sh.top / 38100)] += 1
    evidence.update(float(v) for v in [*sizes.values(), *lefts.values(), *tops.values()] if v >= 6)
    # Recognize exact pairwise / top-3 sums & % shares among distinct positive body numbers (capped for speed)
    uniq = sorted({round(n, 2) for n in all_raw_nums if n > 0}, reverse=True)[:12]
    total_cand = uniq[0] if uniq else 0.0
    for i in range(len(uniq)):
        for j in range(i + 1, len(uniq)):
            s2 = uniq[i] + uniq[j]
            evidence.add(s2)
            if total_cand > 0:
                evidence.add(round((s2 / total_cand) * 100.0, 1))
                evidence.add(round((uniq[i] / total_cand) * 100.0, 1))
            for k in range(j + 1, min(len(uniq), j + 4)):
                s3 = s2 + uniq[k]
                evidence.add(s3)
                if total_cand > 0:
                    evidence.add(round((s3 / total_cand) * 100.0, 1))
    return evidence


def number_is_supported(target: float, evidence: set[float]) -> bool:
    for e in evidence:
        if abs(target - e) <= max(0.51, abs(target) * 0.005):
            return True
    return False


def empty_foot_share(slide, slide_h: float, title_shape) -> float:
    """Share of the area between the title and the footer that is empty below the last content.

    Text counts to its last line, not to the bottom of its box. 0.0 for a page led by one
    very large number (centred on purpose) and for a page with only a title (a divider).
    """
    foot = slide_h * 0.93
    top = emu_to_in(title_shape.top + title_shape.height) if title_shape is not None else slide_h * 0.15
    last = top
    for sh in slide.shapes:
        if sh == title_shape or sh.top is None:
            continue
        y, h = emu_to_in(sh.top), emu_to_in(sh.height)
        if y >= foot or y + h <= top:
            continue
        end = y + h
        txt = shape_text(sh)
        if sh.has_text_frame and txt:
            pt = max((r.font.size.pt for p in sh.text_frame.paragraphs for r in p.runs if r.font.size), default=12.0)
            if pt >= 40:
                return 0.0
            if not has_visible_fill(sh):
                ink = min(h, estimate_wrapped_lines(txt, emu_to_in(sh.width), pt) * pt / 72.0 * 1.2)
                anchor = sh.text_frame.vertical_anchor
                end = y + (h + ink) / 2 if anchor == MSO_ANCHOR.MIDDLE else y + h if anchor == MSO_ANCHOR.BOTTOM else y + ink
        last = max(last, min(end, foot))
    return (foot - last) / max(foot - top, 1e-9) if last > top else 0.0


NUM_IN_TILE_RE = re.compile(r"\d")


def _tile_rows(slide):
    """Keep matched shapes so exceptions can inspect each row independently."""
    tiles = []
    rows = []
    for sh in slide.shapes:
        if hasattr(sh, "shapes"):
            # A group has its own coordinate space. Compare siblings only.
            rows.extend(_tile_rows(sh))
            continue
        if getattr(sh, "has_chart", False):
            continue
        if not sh.has_text_frame or not has_visible_fill(sh):
            continue
        txt = shape_text(sh)
        if not txt or not NUM_IN_TILE_RE.search(txt):
            continue
        tiles.append((emu_to_in(sh.top), emu_to_in(sh.width), emu_to_in(sh.height), sh))
    used: set[int] = set()
    for i, (t0, w0, h0, _) in enumerate(tiles):
        if i in used or w0 <= 0 or h0 <= 0:
            continue
        group = [i]
        for j in range(i + 1, len(tiles)):
            t1, w1, h1, _ = tiles[j]
            if j in used:
                continue
            if abs(t1 - t0) <= 0.12 and abs(w1 - w0) <= w0 * 0.10 and abs(h1 - h0) <= h0 * 0.10:
                group.append(j)
        if len(group) >= 3:
            used.update(group)
            rows.append([tiles[k][3] for k in group])
    return rows


def find_stat_tile_rows(slide) -> list[int]:
    return [len(row) for row in _tile_rows(slide)]


def _sizes_pt(shape) -> set[float]:
    return {r.font.size.pt for p in shape.text_frame.paragraphs for r in p.runs if r.font.size is not None and r.text.strip()}


def page_number_findings(prs, slide_h: float) -> list[dict[str, str]]:
    """The page number stands in one box and one size on every slide. A number that sits a few points higher or
    further left on some slides jumps as the reader pages through, which the eye catches at once."""
    seen: dict[tuple, list[int]] = {}
    for idx, slide in enumerate(prs.slides, start=1):
        for sh in slide.shapes:
            if not sh.has_text_frame or sh.top is None or sh.text_frame.text.strip() != str(idx):
                continue
            if emu_to_in(sh.top) < slide_h - 0.65 or emu_to_in(sh.width) > 1.5:
                continue
            anchor = str(sh.text_frame.vertical_anchor or "top")
            # Where the digits print: the right edge and the top of the box, its height when the text is not
            # anchored to the top, and the size of the type. Rounded to a hundredth of an inch.
            key = (round(emu_to_in(sh.left + sh.width), 2), round(emu_to_in(sh.top), 2),
                   round(emu_to_in(sh.height), 2) if "TOP" not in anchor.upper() else 0, tuple(sorted(_sizes_pt(sh))))
            seen.setdefault(key, []).append(idx)
            break
    if len(seen) <= 1:
        return []
    groups = sorted(seen.values(), key=len, reverse=True)
    odd = sorted(i for g in groups[1:] for i in g)
    return [{"severity": "SOME", "tell": "#29 Page number moves between slides",
             "detail": f"The page number stands in a different place or size on slide(s) {', '.join(map(str, odd))} than on the other "
                       f"{len(groups[0])}. Draw it in one box on every slide."}]


def equal_figure_findings(slide) -> list[dict[str, str]]:
    """Figures of equal rank on one slide are set in one size. Big bold figures that stand side by side (one top
    edge, one height: a row of tiles, parts of one bar, cards of one process) and differ in size read as if the
    larger figure mattered more, when the size only followed the width of its box."""
    rows: dict[tuple, list[tuple[float, str]]] = {}
    for sh in slide.shapes:
        if not sh.has_text_frame or sh.top is None:
            continue
        runs = [r for p in sh.text_frame.paragraphs for r in p.runs if r.text.strip()]
        txt = sh.text_frame.text.strip()
        sizes = {r.font.size.pt for r in runs if r.font.size is not None}
        if not runs or len(sizes) != 1 or not all(r.font.bold for r in runs) or len(txt) > 24 or "\n" in txt:
            continue
        if not (any(ch.isdigit() for ch in txt) or len(txt) <= 10):
            continue      # a heading beside a figure is not a figure; a short stand-in for one ("No date", "None") is
        rows.setdefault((round(emu_to_in(sh.top), 2), round(emu_to_in(sh.height), 2)), []).append((sizes.pop(), txt))
    out = []
    for group in rows.values():
        sizes = sorted({sz for sz, _ in group})
        # A row of figures: at least one at a display size, and at least one with a digit in it.
        if len(group) >= 2 and len(sizes) > 1 and sizes[-1] >= 24 and sum(any(ch.isdigit() for ch in t) for _, t in group) >= max(1, len(group) // 2):
            small = min(group)
            out.append({"severity": "SOME", "tell": "#23 Equal figures at different sizes",
                        "detail": f"Figures side by side are set at {', '.join(f'{z:g}' for z in sizes)} pt (\"{small[1]}\" is the smallest). "
                                  "Figures of equal rank take one size: the largest at which every one of them fits, with a qualifier "
                                  "such as \"About\" on its own line above the figure if that is what makes one too wide."})
    return out


FLOOR_TELLS = {
    "#32 Same body on two slides",
    "#29 Out-of-bounds shape",
    "#29 Overlapping text boxes",
    "#29 Text overlaps shape",
    "#29 Leftover placeholder",
    "#29 Default chart title",
    "#29 Default chart series name",
}


def gate_tier(finding: dict[str, str]) -> str:
    if finding.get("tell") in FLOOR_TELLS:
        return "FLOOR"
    if finding.get("severity") in ("STRONG", "SOME"):
        return "REFLEX"
    return "FINISH"


def compute_score(counts: dict[str, int]) -> tuple[int, str]:
    score = 100 - (counts["STRONG"] * 15 + counts["SOME"] * 6 + counts["WEAK"] * 3)
    score = max(0, min(100, score))
    if score >= 90:
        tier = "Consulting-Grade"
    elif score >= 70:
        tier = "Needs Polish"
    else:
        tier = "AI Slop Risk"
    return score, tier


_QUIET = set("the and for with that this from have has are was were will its our their into over under than then each every "
             "one two three four five more most less only also not but per between about after before while which where there these those "
             "across would could should still being when what does make made need needs must them they your".split())


_ENDINGS = ("ations", "ation", "ments", "ment", "ings", "ing", "iers", "ier", "ies", "ers", "er", "ed", "es", "ly", "al", "s", "e", "y")


def _stem(w: str) -> str:
    """A word without its ending, when at least four letters are left: "grade" and "grading" both give "grad", and
    "million" stays "million", so it no longer meets "Mill Lane" the way a cut to four letters did."""
    for end in _ENDINGS:
        if w.endswith(end) and len(w) - len(end) >= 4:
            return w[:-len(end)]
    return w


def _stems(text: str) -> set[str]:
    """Meaningful words of a text without their endings, so "review" meets "reviews"."""
    return {_stem(w) for w in re.findall(r"[a-z]{4,}", str(text).casefold()) if w not in _QUIET}


EMPTY_SHARE = 0.5   # share of the body area left empty under the content before a slide is reported


ASSUMED_LIST_TITLE = re.compile(r"figures? in this deck (?:is|are) assumed", re.IGNORECASE)


THANKS_RE = re.compile(r"^(thank you|thanks|many thanks|thank you for your time)[.!]?$", re.I)


def is_signpost(slide) -> bool:
    """An agenda, a section slide or a thank-you slide: it guides the reader and carries no claim of its own."""
    name = str(getattr(slide, "name", "") or "").lower()
    if name in ("agenda", "section", "thanks", "appendix"):
        return True
    return any(sh.has_text_frame and THANKS_RE.match(sh.text_frame.text.strip()) for sh in slide.shapes)


def is_assumed_list(title: str) -> bool:
    """The appendix the layout builder adds after the last slide of a pre-read: the list of
    figures that are assumed. It follows the closing slide and is a list by design, so it is
    not the closing slide and its pages are not held to be copies of each other."""
    return bool(ASSUMED_LIST_TITLE.search(title or ""))


def story_checks(prs, slide_h: float, slide_w: float, first_slide_is_cover: bool = True) -> list[dict]:
    """Faults a clean-looking deck can still carry: the body of one slide pasted onto another,
    a body that is about something else than its title, and a slide left half empty."""
    import difflib
    out, bodies = [], []
    for idx, slide in enumerate(prs.slides, start=1):
        is_cover = idx == 1 and first_slide_is_cover
        title_entry, _ = detect_title_and_eyebrow(slide, slide_h, is_cover=is_cover, slide_w=slide_w)
        title = title_entry[1] if title_entry else ""
        parts, low = [], 0.0
        for sh in slide.shapes:
            if sh.top is None or (title_entry and sh == title_entry[0]):
                continue
            top, bottom = emu_to_in(sh.top), emu_to_in(sh.top + sh.height)
            if top >= slide_h - 0.65:        # footer line and page number
                continue
            if emu_to_in(sh.width) < slide_w * 0.98 or bottom < slide_h * 0.98:
                low = max(low, min(bottom, slide_h - 0.65))
            txt = shape_text(sh).strip() if sh.has_text_frame else ""
            if txt:
                parts.append(" ".join(txt.casefold().split()))
        body = " | ".join(sorted(parts))
        if is_cover or not title or is_assumed_list(title) or is_signpost(slide):
            continue
        if len(body) >= 80:
            for other, text in bodies:
                if body == text or difflib.SequenceMatcher(None, body, text).quick_ratio() >= 0.95 and \
                        difflib.SequenceMatcher(None, body, text).ratio() >= 0.95:
                    out.append({"severity": "STRONG", "tell": "#32 Same body on two slides",
                                "detail": f"Slides {other} and {idx} carry the same body text under different titles. One of them was pasted; write the body its title promises."})
                    break
            bodies.append((idx, body))
        words = sum(len(p.split()) for p in parts)
        if words >= 25 and len(title.split()) >= 4 and not (_stems(title) & _stems(body)) and not (set(re.findall(r"\d+", title)) & set(re.findall(r"\d+", body))):
            out.append({"severity": "WEAK", "tell": "#33 Body does not match title",
                        "detail": f"Slide {idx}: the title and the body share no word or figure. Check the body belongs under \"{title[:60]}\"."})
        body_top, body_bottom = slide_h * 0.22, slide_h - 0.65
        if low and (body_bottom - low) / (body_bottom - body_top) >= EMPTY_SHARE:
            out.append({"severity": "WEAK", "tell": "#34 Large empty area",
                        "detail": f"Slide {idx}: the lower {round(100 * (body_bottom - low) / (body_bottom - body_top))}% of the body is empty. "
                                  "Let the content fill the slide, add what is missing, or pick a layout with fewer, larger parts."})
    return out


ALLOWANCES = {"tracker", "sticker", "appendix", "rag", "dashboard", "no_sources"}


def _rag_markers(slide):
    """Match a column of status marks against distinct named workstream rows."""
    labels = [(sh, shape_text(sh).strip().casefold()) for sh in slide.shapes if sh.has_text_frame]
    headers = [(sh, text) for sh, text in labels if text in {"status", "rag", "workstream", "workstreams"}]
    for status, name in headers:
        if name not in {"status", "rag"}:
            continue
        for work, title in headers:
            if not title.startswith("workstream") or abs(emu_to_in(work.top - status.top)) > 0.15:
                continue
            matches = {}
            for sh, text in labels:
                rgb = get_saturated_rgb(sh)
                if not rgb or sh.top < status.top + status.height or emu_to_in(sh.height) > 0.65:
                    continue
                if not status.left <= sh.left + sh.width / 2 <= status.left + status.width:
                    continue
                if text and text not in {"on track", "at risk", "blocked", "delayed", "red", "amber", "green"}:
                    continue
                hue = colorsys.rgb_to_hsv(*bytes.fromhex(rgb[1:]))[0] * 360
                if not (hue <= 55 or hue >= 345 or 85 <= hue <= 165):
                    continue
                for row, label in labels:
                    if (label and row.left < work.left + work.width and row.left + row.width > work.left
                            and row.top <= sh.top + sh.height / 2 <= row.top + row.height):
                        matches[row.shape_id] = sh.shape_id
                        break
            if len(matches) >= 2:
                return set(matches.values())
    return set()


def audit_pptx(path: Path, first_slide_is_cover: bool = True, final: bool = False,
               *, allow: tuple[str, ...] = ()) -> dict[str, Any]:
    return _audit_presentation(Presentation(str(path)), path, first_slide_is_cover, final, allow)


def _audit_presentation(prs, path, first_slide_is_cover, final, allow):
    """Audit an already opened package so analysis errors reach the caller."""
    slide_w = emu_to_in(prs.slide_width)
    slide_h = emu_to_in(prs.slide_height)

    fonts_used: set[str] = set()
    sizes_used: set[float] = set()
    accent_colors: Counter[str] = Counter()
    slides_report: list[dict[str, Any]] = []
    titles_storyline: list[str] = []
    open_items: list[dict[str, Any]] = []

    total_slides = len(prs.slides)
    # The closing slide is the last one before the appendix that lists assumed figures.
    closing_idx = total_slides
    while closing_idx > 1:
        entry, _ = detect_title_and_eyebrow(prs.slides[closing_idx - 1], slide_h, is_cover=False, slide_w=slide_w)
        thanks = any(sh.has_text_frame and THANKS_RE.match(sh.text_frame.text.strip()) for sh in prs.slides[closing_idx - 1].shapes)
        if not (thanks or (entry and is_assumed_list(entry[1]))):
            break      # a thank-you slide the person asked for comes after the closing slide, not in its place
        closing_idx -= 1
    # Backup slides stand behind an appendix divider: the closing slide is looked for before it.
    divider = next((i for i, sl in enumerate(prs.slides, start=1) if str(getattr(sl, "name", "") or "").lower() == "appendix"), None)
    if divider and divider > 1:
        closing_idx = divider - 1
        while closing_idx > 1 and any(sh.has_text_frame and THANKS_RE.match(sh.text_frame.text.strip()) for sh in prs.slides[closing_idx - 1].shapes):
            closing_idx -= 1
    allowed = set(allow)
    if allowed - ALLOWANCES:
        raise ValueError(f"Unknown consulting exceptions: {sorted(allowed - ALLOWANCES)}")
    exempted = []
    counted_colors = set()

    for idx, slide in enumerate(prs.slides, start=1):
        findings: list[dict[str, str]] = []
        rag_ids = _rag_markers(slide) if "rag" in allowed else set()
        table_words = 0
        # A one-slide deck is a content slide, not a cover.
        is_cover = first_slide_is_cover and idx == 1 and total_slides > 1
        is_closing = idx == closing_idx

        text_boxes: list[tuple[tuple[float, float, float, float], str, Any, float]] = []
        footer_text_parts: list[str] = []
        all_slide_text_parts: list[str] = []
        shadow_count = 0
        body_word_count = 0

        title_entry, eyebrows = detect_title_and_eyebrow(slide, slide_h, is_cover=is_cover, slide_w=slide_w)
        title_text = title_entry[1] if title_entry else ""
        titles_storyline.append(title_text or "(no title detected)")

        # Strong Tell #19: Anything above the title
        if not is_cover and eyebrows:
            for shape, etxt in eyebrows:
                if emu_to_in(shape.top + shape.height) <= 0.5:
                    sticker = etxt.strip().casefold() in {
                        "preliminary", "draft", "draft for discussion", "illustrative", "hypothesis"
                    }
                    tracker = (emu_to_in(shape.left) < slide_w / 2 and len(etxt) <= 60
                               and re.fullmatch(r"[^/›>»|→]+[\/›>»|→].+", etxt))
                    if (sticker and "sticker" in allowed) or (tracker and "tracker" in allowed):
                        exempted.append({"slide": idx, "tell": 19, "detail": etxt})
                        continue
                findings.append({
                    "severity": "STRONG",
                    "tell": "#19 Eyebrow above title",
                    "detail": f'Text sits above the title: "{etxt}"',
                })

        # Title checks (#1, #12)
        if not is_cover and title_text:
            clean_t = title_text.strip().lower().rstrip(".!?:")
            wc = len(title_text.split())
            if clean_t in GENERIC_TITLES or (wc <= 4 and "overview" in clean_t):
                findings.append({
                    "severity": "WEAK",
                    "tell": "#1 Generic label title",
                    "detail": f'Title looks like a label instead of a takeaway sentence: "{title_text}"',
                })
            elif wc <= 3:
                findings.append({
                    "severity": "WEAK",
                    "tell": "#1 Short/label-like title",
                    "detail": f'Title has only {wc} words — consider a full-sentence takeaway: "{title_text}"',
                })
            elif wc > 18:
                findings.append({
                    "severity": "WEAK",
                    "tell": "#12 Long title",
                    "detail": f"Title has {wc} words (aim for 8-15 words for instant scanning).",
                })
            if ":" in title_text:
                findings.append({
                    "severity": "STRONG",
                    "tell": "#12 Colon title",
                    "detail": f'Colon found in title: "{title_text}"',
                })
            # Ignore numeric/year en-dash ranges like "17–21" or "2012–2021"
            title_no_ranges = re.sub(r"\d\s*[–-]\s*\d", "", title_text)
            if "—" in title_no_ranges or "–" in title_no_ranges:
                findings.append({
                    "severity": "STRONG",
                    "tell": "#12 Em/en-dash pivot in title",
                    "detail": f'Dash pivot found in title: "{title_text}"',
                })

        # Pictures (diagrams): alt text for screen readers, and enough pixels to print sharply
        for sh in slide.shapes:
            if sh.shape_type != MSO_SHAPE_TYPE.PICTURE:
                continue
            cnv = sh._element.find(qn("p:nvPicPr")).find(qn("p:cNvPr"))
            descr = (cnv.get("descr") or "").strip()
            # python-pptx writes the file name as the description; that is not alt text.
            if not descr or re.fullmatch(r"[\w.\- ]+\.(png|jpe?g|gif|bmp|tiff?|svg|emf|wmf)", descr, re.I):
                findings.append({
                    "severity": "SOME",
                    "tell": "#29 Picture without alt text",
                    "detail": "A picture has no alt text. Export the diagram's SVG with its <title> and <desc>, or give the slide an 'alt'.",
                })
            try:
                px_w = sh.image.size[0]
            except Exception:
                px_w = 0
            dpi = px_w / (sh.width / 914400) if sh.width else 0
            if px_w and dpi < 150:
                findings.append({
                    "severity": "SOME",
                    "tell": "#29 Low-resolution picture",
                    "detail": f"A picture prints at {dpi:.0f} dpi; export it at 2x (about 190 dpi) so lines stay sharp when projected.",
                })

        # Cover subtitle length check (#21)
        if is_cover:
            for sh in slide.shapes:
                if not sh.has_text_frame or (title_entry and sh == title_entry[0]):
                    continue
                txt = shape_text(sh)
                if txt and len(txt.split()) >= 12 and ("." in txt or txt.endswith("?")):
                    findings.append({
                        "severity": "WEAK",
                        "tell": "#21 Full-sentence cover subtitle",
                        "detail": f'Cover subtitle is too long ({len(txt.split())} words): "{txt[:80]}..."',
                    })

        # Closing slide check (#15)
        if is_closing and title_text:
            lt = title_text.lower()
            if "future prospects" in lt or "challenges and future" in lt:
                findings.append({
                    "severity": "SOME",
                    "tell": "#15 Tidy future-outlook ending",
                    "detail": f'Closing slide should end on a decision or ask: "{title_text}"',
                })

        for sh in _iter_shapes(slide.shapes):
            left = emu_to_in(sh.left)
            top = emu_to_in(sh.top)
            w = emu_to_in(sh.width)
            h = emu_to_in(sh.height)
            right = left + w
            bottom = top + h

            # Out-of-bounds (#29)
            if left < -0.05 or top < -0.05 or right > slide_w + 0.08 or bottom > slide_h + 0.08:
                findings.append({
                    "severity": "STRONG",
                    "tell": "#29 Out-of-bounds shape",
                    "detail": f'Shape "{sh.name}" extends past slide edge ({left:.2f}, {top:.2f} -> {right:.2f}, {bottom:.2f} in)',
                })

            # Shadow check (#24)
            if shape_has_shadow(sh):
                shadow_count += 1

            # Saturated accent tracking (#25)
            sat = get_saturated_rgb(sh)
            if sat:
                accent_colors[sat] += 1
                if sh.shape_id in rag_ids:
                    exempted.append({"slide": idx, "tell": 25, "detail": sat})
                else:
                    counted_colors.add(sat)

            # Full-height colored edge strip (#31)
            if has_visible_fill(sh) and h >= slide_h * 0.70 and w <= 0.45:
                if left <= 0.25 or right >= slide_w - 0.25:
                    findings.append({
                        "severity": "STRONG",
                        "tell": "#31 Full-height edge strip",
                        "detail": f'Narrow vertical bar near slide edge ("{sh.name}", w={w:.2f}in, h={h:.2f}in)',
                    })

            # Native chart audit (#11, #29)
            if sh.has_chart:
                ch = sh.chart
                try:
                    if ch.chart_type in PIE_TYPES:
                        n_pts = sum(len(s.values) for s in ch.series)
                        if n_pts > 4:
                            findings.append({
                                "severity": "WEAK",
                                "tell": "#11 Crowded pie/donut chart",
                                "detail": f"Pie/donut chart has {n_pts} slices — use a sorted horizontal bar chart instead.",
                            })
                        try:
                            if not ch.plots[0].has_data_labels:
                                findings.append({
                                    "severity": "WEAK",
                                    "tell": "#11 Unlabeled chart",
                                    "detail": "Pie/donut chart has no visible data labels.",
                                })
                        except Exception:
                            pass
                    if ch.has_title and ch.chart_title.text_frame.text.strip().lower() == "chart title":
                        findings.append({
                            "severity": "STRONG",
                            "tell": "#29 Default chart title",
                            "detail": 'Native chart still says "Chart Title".',
                        })
                    for ser in ch.series:
                        if re.fullmatch(r"series\s+\d+", (ser.name or "").strip(), re.IGNORECASE):
                            findings.append({
                                "severity": "STRONG",
                                "tell": "#29 Default chart series name",
                                "detail": f'Native chart contains placeholder series name "{ser.name}".',
                            })
                except Exception:
                    pass

            txt = shape_text(sh)
            if txt:
                all_slide_text_parts.append(txt)
                if top >= slide_h - 0.65:
                    footer_text_parts.append(txt)
                is_title_sh = title_entry and sh == title_entry[0]
                if not is_title_sh and top < slide_h - 0.55:
                    body_word_count += len(txt.split())
                    if sh.has_table and len(sh.table.rows) >= 5 and len(sh.table.columns) >= 2:
                        table_words += len(txt.split())

                if sh.has_text_frame:
                    nonempty_paras = [p.text.strip() for p in sh.text_frame.paragraphs if p.text.strip()]
                    if not is_cover and not is_title_sh and len(nonempty_paras) >= 6:
                        findings.append({
                            "severity": "SOME",
                            "tell": "#7 Bullet wall",
                            "detail": f"Text box has {len(nonempty_paras)} paragraphs/bullets — split or turn into a structured layout.",
                        })
                    max_run_pt = 12.0
                    p_align = None
                    for p in sh.text_frame.paragraphs:
                        if p_align is None and p.alignment is not None:
                            p_align = int(p.alignment)
                        for r in p.runs:
                            if r.font.name:
                                fonts_used.add(r.font.name)
                            if r.font.size:
                                sz = round(r.font.size.pt, 1)
                                sizes_used.add(sz)
                                max_run_pt = max(max_run_pt, sz)

                    # Wrapped-text overflow check inside tight boxes (table rows / titles)
                    if not is_cover and w > 0.3 and h > 0.15 and len(txt) >= 12:
                        # Each paragraph is measured at its own size: a big figure above a small
                        # label is not the whole box set in the figure's size.
                        est_lines, needed_h = 0, 0.0
                        for p in sh.text_frame.paragraphs:
                            if not p.text.strip():
                                continue
                            p_pt = max([r.font.size.pt for r in p.runs if r.font.size] or [max_run_pt])
                            n_lines = estimate_wrapped_lines(p.text, w, p_pt)
                            if p_pt >= 20 and p.runs and all(r.font.bold for r in p.runs if r.text.strip()):
                                # A bold title is measured by its printed width, as the builder does
                                # when it decides where the body starts; a character count calls a
                                # long one-line title two lines.
                                n_lines = min(n_lines, _bold_title_lines(p.text, w, p_pt))
                            est_lines += n_lines
                            needed_h += n_lines * (p_pt / 72.0) * 1.15
                        if needed_h > h + 0.18:
                            findings.append({
                                "severity": "WEAK",
                                "tell": "#29 Potential text overflow",
                                "detail": f'"{txt[:45]}" (~{est_lines} lines at {max_run_pt:.0f}pt) may overflow box height ({h:.2f} in).',
                            })

                    if h > 0.12 and w > 0.2:
                        text_boxes.append(((left, top, right, bottom), txt, p_align, max_run_pt))

                # Takeaway box / bottom banner (#30)
                if not is_cover and TAKEAWAY_PREFIX_RE.search(txt):
                    findings.append({
                        "severity": "STRONG",
                        "tell": "#30 Takeaway box / label",
                        "detail": f'Found takeaway label: "{txt[:90]}"',
                    })
                elif not is_cover and has_visible_fill(sh) and top >= slide_h * 0.78 and w >= slide_w * 0.55 and len(txt) >= 15:
                    findings.append({
                        "severity": "STRONG",
                        "tell": "#30 Bottom filled banner",
                        "detail": f'Filled banner near bottom with text: "{txt[:90]}"',
                    })

        if not is_cover and body_word_count > 140 and "appendix" in allowed and table_words > body_word_count / 2 and body_word_count - table_words <= 140:
            exempted.append({"slide": idx, "tell": 7, "detail": f"{table_words} table words"})
        elif not is_cover and body_word_count > 140:
            findings.append({
                "severity": "WEAK",
                "tell": "#7 Dense slide",
                "detail": f"Slide body has ~{body_word_count} words (consulting target: <=120 words, or split).",
            })

        if shadow_count > 0:
            findings.append({
                "severity": "WEAK",
                "tell": "#24 Drop shadows",
                "detail": f"{shadow_count} shape(s) have a drop/inner shadow (explicit or inherited from the theme). Run fix_deck.py --strip-shadows.",
            })

        # Dashboard stat tiles (#28)
        if not is_cover:
            tile_rows = list(_tile_rows(slide))
            # Three or more rows of boxes in the same columns are the cells of a grid (a heat table),
            # where each number is read against its row and column. That is a table, not stat tiles.
            columns = [tuple(round(emu_to_in(tile.left), 1) for tile in sorted(row, key=lambda sh: sh.left)) for row in tile_rows]
            grid = {c for c in columns if columns.count(c) >= 3}
            if grid:
                exempted.append({"slide": idx, "tell": 28, "detail": f"grid of {sum(c in grid for c in columns)} rows"})
            for row, cols in zip(tile_rows, columns):
                if cols in grid:
                    continue
                n_tiles = len(row)
                if ("dashboard" in allowed and 4 <= n_tiles <= 6
                        and re.search(r"\b(monthly|month|kpis?|ytd|mtd)\b", " ".join(all_slide_text_parts), re.I)
                        and all(1 <= emu_to_in(tile.top) < slide_h * 0.65
                                and re.search(r"[a-z]", shape_text(tile), re.I) for tile in row)):
                    exempted.append({"slide": idx, "tell": 28, "detail": f"{n_tiles} tiles"})
                    continue
                findings.append({
                    "severity": "WEAK",
                    "tell": "#28 Dashboard stat tiles",
                    "detail": f"Row of {n_tiles} equal filled boxes holding numbers. Show the one proving number large or in a chart; move the rest to a table.",
                })

        # A short closing ask is good practice; asking for more there would only invite padding
        # The list of assumed figures is as long as the deck makes it; a short one is not a thin slide.
        if not is_cover and not (is_closing and total_slides > 1) and not is_assumed_list(title_entry[1] if title_entry else ""):
            empty = empty_foot_share(slide, slide_h, title_entry[0] if title_entry else None)
            if empty >= 0.40:
                findings.append({
                    "severity": "WEAK",
                    "tell": "#29 Empty lower area",
                    "detail": f"The bottom {empty:.0%} of the page is empty. Add evidence you have, use a layout that suits this few items, "
                              "or merge the page into another. Never pad it with invented content.",
                })

        findings.extend(_shape_collisions(slide.shapes))

        # Overlapping text boxes & zero-gap column jams (#29)
        for i in range(len(text_boxes)):
            for j in range(i + 1, len(text_boxes)):
                ba, ta, aa, _ = text_boxes[i]
                bb, tb, ab, _ = text_boxes[j]
                if boxes_overlap(ba, bb):
                    a_txt = ta[:40].replace("\n", " ")
                    b_txt = tb[:40].replace("\n", " ")
                    findings.append({
                        "severity": "STRONG",
                        "tell": "#29 Overlapping text boxes",
                        "detail": f'"{a_txt}" overlaps "{b_txt}"',
                    })
                else:
                    # Same vertical band: right-aligned column flush against left-aligned column
                    v_overlap = min(ba[3], bb[3]) - max(ba[1], bb[1])
                    if v_overlap >= 0.14:
                        gap_ab = bb[0] - ba[2]
                        gap_ba = ba[0] - bb[2]
                        if -0.05 <= gap_ab < 0.06 and aa == 3 and (ab in (None, 1)):
                            findings.append({
                                "severity": "WEAK",
                                "tell": "#29 Zero-gap column jam",
                                "detail": f'Right-aligned "{ta[:20]}" touches left-aligned "{tb[:20]}" with {gap_ab:.2f}in gap.',
                            })
                        elif -0.05 <= gap_ba < 0.06 and ab == 3 and (aa in (None, 1)):
                            findings.append({
                                "severity": "WEAK",
                                "tell": "#29 Zero-gap column jam",
                                "detail": f'Right-aligned "{tb[:20]}" touches left-aligned "{ta[:20]}" with {gap_ba:.2f}in gap.',
                            })

        joined = "\n".join(all_slide_text_parts)

        for pat in PLACEHOLDER_PATTERNS:
            for m in re.finditer(pat, joined, re.IGNORECASE):
                findings.append({
                    "severity": "STRONG",
                    "tell": "#29 Leftover placeholder",
                    "detail": f'Placeholder text matched: "{m.group(0)}"',
                })

        for pat in OPEN_ITEM_PATTERNS:
            for m in re.finditer(pat, joined, re.IGNORECASE):
                if final:
                    findings.append({
                        "severity": "STRONG",
                        "tell": "#29 Leftover placeholder",
                        "detail": f'Open item in a --final audit: "{m.group(0)}"',
                    })
                else:
                    open_items.append({"slide": idx, "text": m.group(0)})

        # Speaker notes travel with the deck. An open item that is only there (the presentation
        # version keeps what the screen drops in the notes) is still open.
        notes_text = slide.notes_slide.notes_text_frame.text if slide.has_notes_slide and slide.notes_slide.notes_text_frame is not None else ""
        on_face = joined.casefold()
        seen_in_notes = set()
        for pat in OPEN_ITEM_PATTERNS[:-1]:
            for m in re.finditer(pat, notes_text, re.IGNORECASE):
                item = m.group(0)
                if item.casefold() in on_face or item.casefold() in seen_in_notes:
                    continue
                seen_in_notes.add(item.casefold())
                if final:
                    findings.append({
                        "severity": "STRONG",
                        "tell": "#29 Leftover placeholder",
                        "detail": f'Open item in the speaker notes of a --final audit: "{item}"',
                    })
                else:
                    open_items.append({"slide": idx, "text": item + " (in the speaker notes)"})

        for pat in BANNED_WORDS:
            for m in re.finditer(pat, joined, re.IGNORECASE):
                findings.append({
                    "severity": "SOME",
                    "tell": "#4 Banned AI buzzword",
                    "detail": f'Avoid "{m.group(0)}" — use a plain verb or specific noun.',
                })

        for pat in INFLATED_PATTERNS:
            for m in re.finditer(pat, joined, re.IGNORECASE):
                findings.append({
                    "severity": "SOME",
                    "tell": "#13 Inflated significance",
                    "detail": f'Avoid "{m.group(0)}" — state what happened and how big it was.',
                })

        for pat in VAGUE_ATTR_PATTERNS:
            for m in re.finditer(pat, joined, re.IGNORECASE):
                findings.append({
                    "severity": "WEAK",
                    "tell": "#14 Vague attribution",
                    "detail": f'Name the source instead of "{m.group(0)}".',
                })

        for pat in CONTRAST_TIC_PATTERNS:
            for m in re.finditer(pat, joined, re.IGNORECASE):
                findings.append({
                    "severity": "WEAK",
                    "tell": "#16 Contrast tic",
                    "detail": f'Simplify "{m.group(0)}" — say the point directly.',
                })

        if not is_cover:
            findings += equal_figure_findings(slide)

        if is_closing and total_slides >= 4:
            if not re.search(r"\b(owner|due|deadline|decision|approve|assign|next\s+review)\b", joined, re.IGNORECASE):
                findings.append({
                    "severity": "WEAK",
                    "tell": "#15 Closing lacks decision/owner",
                    "detail": "Closing slide has no clear owner, due date, or decision request.",
                })

        if not is_cover and not is_closing and not is_signpost(slide):
            has_numbers = bool(re.search(r"\b\d+(?:,\d{3})*(?:\.\d+)?%?\b", joined))
            footer_joined = "\n".join(footer_text_parts)
            has_source = bool(re.search(r"\b(source|synthetic|data|internal|fiscal|q[1-4]\s+20\d{2})\b", footer_joined, re.IGNORECASE))
            if has_numbers and not has_source and "no_sources" not in allowed:
                findings.append({
                    "severity": "WEAK",
                    "tell": "#8 Verify source citation",
                    "detail": "Slide contains numbers but no clear source line in the footer.",
                })

        # Title-vs-data math cross-check (#29)
        if not is_cover and not is_closing and title_text:
            title_nums = [
                n for n in extract_numbers(title_text)
                if n > 5 and not (2020 <= n <= 2035)
            ]
            if title_nums:
                evidence = collect_slide_evidence_numbers(slide, title_entry[0] if title_entry else None)
                for tn in title_nums:
                    if not number_is_supported(tn, evidence):
                        label_tn = f"{int(tn):,}" if abs(tn - round(tn)) < 1e-6 else f"{tn:,.1f}"
                        findings.append({
                            "severity": "WEAK",
                            "tell": "#29 Verify title number",
                            "detail": f'Title mentions "{label_tn}" — not found directly in slide body, table, or chart data.',
                        })

        slides_report.append({
            "slide": idx,
            "title": title_text,
            "body_words": body_word_count,
            "findings": findings,
        })

    deck_findings: list[dict[str, str]] = []
    # Check for 3+ consecutive content slides sharing the exact same layout signature
    layout_sigs: list[tuple[int, str]] = []
    for idx_s, slide in enumerate(prs.slides, start=1):
        if first_slide_is_cover and idx_s == 1 and total_slides > 1:
            continue
        chart_families = set()
        for sh in slide.shapes:
            if sh.has_chart:
                try:
                    ct_name = str(sh.chart.chart_type).upper()
                    if "LINE" in ct_name:
                        chart_families.add("chart:line")
                    elif "BAR" in ct_name:
                        chart_families.add("chart:bar")
                    elif "COLUMN" in ct_name:
                        chart_families.add("chart:column")
                    elif "PIE" in ct_name or "DOUGHNUT" in ct_name:
                        chart_families.add("chart:pie")
                    else:
                        chart_families.add(f"chart:{ct_name}")
                except Exception:
                    chart_families.add("chart:other")
        has_tbl = any(sh.has_table for sh in slide.shapes)
        n_rect = sum(1 for sh in slide.shapes if sh.shape_type == 1)  # AUTO_SHAPE
        if len(chart_families) == 1:
            bucket = next(iter(chart_families))
        elif chart_families:
            bucket = "chart:mixed"
        elif has_tbl:
            bucket = "table"
        elif n_rect >= 8:
            bucket = "bars_or_grid"
        else:
            bucket = "text"
        layout_sigs.append((idx_s, bucket))
    run_len = 1
    for k in range(1, len(layout_sigs)):
        cur_b = layout_sigs[k][1]
        if cur_b == layout_sigs[k - 1][1] and (cur_b.startswith("chart:") or cur_b == "table"):
            run_len += 1
            if run_len == 3:
                deck_findings.append({
                    "severity": "WEAK",
                    "tell": "#23 Repetitive consecutive layout",
                    "detail": f"Slides {layout_sigs[k - 2][0]}–{layout_sigs[k][0]} share the same '{cur_b}' layout — rotate layouts for pacing.",
                })
        else:
            run_len = 1

    bad_fonts = sorted(f for f in fonts_used if f.strip().lower() in NOVELTY_FONTS)
    if bad_fonts:
        deck_findings.append({
            "severity": "SOME",
            "tell": "#23 Unprofessional display font",
            "detail": f"Avoid novelty/display font(s) in executive decks: {', '.join(bad_fonts)}.",
        })
    if len(fonts_used) > 2:
        deck_findings.append({
            "severity": "WEAK",
            "tell": "#23 Multiple typefaces",
            "detail": f"Found {len(fonts_used)} font families: {', '.join(sorted(fonts_used))}. Aim for 1.",
        })
    # Four text sizes a deck; sizes of 30 pt and more are display figures
    # (a big number, a cover title) and are counted apart.
    text_sizes = sorted(s for s in sizes_used if s < 30)
    if len(text_sizes) > 4:
        deck_findings.append({
            "severity": "WEAK",
            "tell": "#23 Too many font sizes",
            "detail": f"Found {len(text_sizes)} text sizes: {text_sizes}. A deck uses four (display figures of 30 pt and more are counted apart).",
        })
    if len(counted_colors) > 2:
        deck_findings.append({
            "severity": "WEAK",
            "tell": "#25 Accent color sprawl",
            "detail": f"Found {len(counted_colors)} distinct saturated fill colors: {', '.join(c for c in accent_colors if c in counted_colors)}. Aim for 1 accent.",
        })

    deck_findings += page_number_findings(prs, slide_h)
    deck_findings += story_checks(prs, slide_h, slide_w, first_slide_is_cover)

    counts = {"STRONG": 0, "SOME": 0, "WEAK": 0}
    gate_counts = {"FLOOR": 0, "REFLEX": 0, "FINISH": 0}
    tell_counter: Counter[str] = Counter()
    for s in slides_report:
        for f in s["findings"]:
            f["gate"] = gate_tier(f)
            counts[f["severity"]] = counts.get(f["severity"], 0) + 1
            gate_counts[f["gate"]] += 1
            tell_counter[f["tell"]] += 1
    for f in deck_findings:
        f["gate"] = gate_tier(f)
        counts[f["severity"]] = counts.get(f["severity"], 0) + 1
        gate_counts[f["gate"]] += 1
        tell_counter[f["tell"]] += 1

    score, tier = compute_score(counts)
    if gate_counts["FLOOR"] > 0:
        ship_status = "BLOCKED (FLOOR)"
    elif gate_counts["REFLEX"] > 0:
        ship_status = f"REVIEW ({gate_counts['REFLEX']} REFLEX)"
    elif open_items:
        ship_status = f"DRAFT ({len(open_items)} open items)"
    else:
        ship_status = "READY"

    return {
        "file": str(path),
        "score": score,
        "tier": tier,
        "ship_status": ship_status,
        "gate_counts": gate_counts,
        "final": final,
        "allow": list(allow),
        "exceptions": exempted,
        "open_items": open_items,
        "slides_count": total_slides,
        "dimensions_in": [round(slide_w, 2), round(slide_h, 2)],
        "fonts_used": sorted(fonts_used),
        "sizes_used": sorted(sizes_used),
        "accent_colors": dict(accent_colors),
        "storyline": titles_storyline,
        "summary_counts": counts,
        "top_issues": [{"tell": k, "count": v} for k, v in tell_counter.most_common(3)],
        "deck_findings": deck_findings,
        "slides": slides_report,
    }


def print_report(report: dict[str, Any]) -> None:
    print(f"=== ANTI-SLOP DECK AUDIT: {Path(report['file']).name} ===")
    print(f"Score: {report['score']}/100 ({report['tier']}) | Ship Status: {report['ship_status']}")
    for item in report["exceptions"]:
        print(f"Allowed on slide {item['slide']} (#{item['tell']}): {item['detail']}")
    g = report["gate_counts"]
    print(
        f"Gates: {g['FLOOR']} FLOOR | {g['REFLEX']} REFLEX | {g['FINISH']} FINISH"
    )
    print(
        f"Slides: {report['slides_count']} | Size: {report['dimensions_in'][0]}x{report['dimensions_in'][1]} in | "
        f"Fonts: {', '.join(report['fonts_used']) or 'default'} | Sizes: {report['sizes_used']}"
    )
    c = report["summary_counts"]
    print(f"Findings: {c['STRONG']} STRONG | {c['SOME']} SOME | {c['WEAK']} WEAK\n")

    if report.get("open_items"):
        print(f"--- OPEN ITEMS ({len(report['open_items'])}): fill before a --final audit ---")
        for item in report["open_items"]:
            print(f"  Slide {item['slide']}: {item['text']}")
        print()

    print("--- STORYLINE (read titles in order) ---")
    for i, t in enumerate(report["storyline"], start=1):
        print(f"  {i}. {t}")
    print()

    if report["top_issues"]:
        print("--- TOP PRIORITY FIXES ---")
        for item in report["top_issues"]:
            print(f"  - {item['tell']} ({item['count']}x)")
        print()

    if report["deck_findings"]:
        print("--- DECK-LEVEL ---")
        for f in report["deck_findings"]:
            print(f"  [{f['gate']}/{f['severity']}] {f['tell']}: {f['detail']}")
        print()

    for s in report["slides"]:
        if not s["findings"]:
            print(f"Slide {s['slide']}: PASS (0 findings)")
            continue
        print(f"Slide {s['slide']}: {len(s['findings'])} finding(s)")
        for f in s["findings"]:
            print(f"  [{f['gate']}/{f['severity']}] {f['tell']}: {f['detail']}")

    print("Render and look at every slide before sending.")


def _safe_console() -> None:
    """Never crash on a console that cannot show a character (e.g. Windows cp1252): replace it."""
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(errors="replace")


def main() -> int:
    _safe_console()
    parser = argparse.ArgumentParser(description="Audit and score a .pptx file for AI slide slop tells.")
    parser.add_argument("pptx", type=Path, help="Path to the .pptx file to audit")
    parser.add_argument("--json", action="store_true", help="Output JSON instead of text report")
    parser.add_argument("--no-cover", action="store_true", help="Treat slide 1 as a content slide (no cover exemptions)")
    parser.add_argument("--strict", action="store_true", help="Exit non-zero on REFLEX findings as well as FLOOR")
    parser.add_argument("--final", action="store_true", help="Treat open items ([DATA NEEDED], [SOURCE NEEDED], [XX], TBD) as FLOOR placeholders")
    parser.add_argument("--allow", action="append", default=[], choices=sorted(ALLOWANCES),
                        help="Repeat for each brief-required convention across the deck")
    args = parser.parse_args()

    if not args.pptx.exists():
        print(f"Error: file not found: {args.pptx}", file=sys.stderr)
        return 2

    try:
        prs = Presentation(str(args.pptx))
    except (PackageNotFoundError, BadZipFile, XMLSyntaxError, OSError, KeyError, ValueError) as exc:
        parser.error(f"Cannot read presentation. Use a valid, unencrypted .pptx file ({exc})")
    report = _audit_presentation(prs, args.pptx, not args.no_cover, args.final, tuple(args.allow))
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print_report(report)

    if report["gate_counts"]["FLOOR"] > 0:
        return 1
    if args.strict and report["gate_counts"]["REFLEX"] > 0:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
