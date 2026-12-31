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

What it measures, per slide:
  focus      how many heavy regions the body has and whether two compete
  accent     how many separate places use the accent colour
  type       how many font sizes, and the smallest
  contrast   text that is too faint against its background (WCAG 4.5:1, 3:1 large)
  alignment  edges that miss each other by 1 to 3 pixels
  empty      boxes whose lower part is blank
  words      word count, long lines, centred paragraphs
and across the deck: titles that do not sit at the same place on every slide.
"""
from __future__ import annotations

import argparse
import json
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
    floor = max(4, len(flat) // 600)
    best = max((contrast(c, bg) for c, n in counts.items() if n >= floor), default=1.0)
    return best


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


def grid_gaps(boxes) -> list[str]:
    """Gaps between neighbouring boxes that are not a multiple of 8 px."""
    out = set()
    rects = [(px(b.left), px(b.top), px(b.left) + px(b.width), px(b.top) + px(b.height)) for b in boxes]
    for i, a in enumerate(rects):
        for b in rects[i + 1:]:
            if is_bar_pair(a, b):
                continue
            for lo, hi, ov in ((a[2], b[0], min(a[3], b[3]) - max(a[1], b[1])), (b[2], a[0], min(a[3], b[3]) - max(a[1], b[1])),
                               (a[3], b[1], min(a[2], b[2]) - max(a[0], b[0])), (b[3], a[1], min(a[2], b[2]) - max(a[0], b[0]))):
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
    acc_n = accent_places([sh for sh in acc if not in_group(sh)]) + len(drawn_charts) \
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
    lefts = near_misses([px(sh.left) for sh in big])
    tops = near_misses([px(sh.top) for sh in big])
    bottoms = near_misses([px(sh.top) + px(sh.height) for sh in big if px(sh.height) > 60])
    rights = near_misses([px(sh.left) + px(sh.width) for sh in big if px(sh.width) > 60])
    for name, pairs in (("left", lefts), ("top", tops), ("bottom", bottoms), ("right", rights)):
        if pairs:
            rules.append(f"alignment: {name} edges miss by 1 to 3 px at {', '.join(f'{a}/{b}' for a, b in pairs[:4])}. Make them share one edge.")
    bad_gaps = grid_gaps(big)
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
        if px(sh.top) > 660:
            continue  # source line and page number
        for p in tf.paragraphs:
            n = len("".join(r.text for r in p.runs))
            per_line = (px(sh.width) * 0.75) / (big * 0.5)
            # The limit is for text that wraps, where the eye has to find the next line. One
            # unwrapped line (a chart key, a one-line note) may run the width of the page.
            if big <= 15 and per_line > LINE_MAX and n > per_line * 1.15:  # Calibri sets about 15% more than the 0.5 em estimate
                rules.append(f"lines: wrapped lines of about {int(per_line)} characters (\"{p.runs[0].text[:24]}\"), limit {LINE_MAX}.")
            if p.alignment is not None and int(p.alignment) == 2 and n / max(1, per_line) > 2.2:
                rules.append(f"lines: centred paragraph of three or more lines (\"{p.runs[0].text[:24]}\"). Left-align running text.")
    return {"rules": rules, "look_at": look, "title_anchor": title_box, "accent_places": acc_n, "font_sizes": sizes, "words": words,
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
    return 1 if broken and a.strict else 0


if __name__ == "__main__":
    raise SystemExit(main())
