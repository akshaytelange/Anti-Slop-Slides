"""Build a flat, zero-slop Neutral Corporate Slate consulting starter deck.

Usage:
    python build_starter_deck.py --out neutral_slate_starter.pptx

To switch to your firm's branding later, update ONLY the PALETTE dict below.
"""

from __future__ import annotations

import argparse
import datetime
import sys
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.oxml.xmlchemy import OxmlElement
from pptx.util import Inches, Pt

# ---------------------------------------------------------------------------
# Palette & Typography (Swap ACCENT later for your firm's brand color)
# ---------------------------------------------------------------------------
PALETTE = {
    "bg": RGBColor(0xFF, 0xFF, 0xFF),         # Pure white canvas
    "ink": RGBColor(0x1E, 0x29, 0x3B),        # Dark slate charcoal text
    "muted": RGBColor(0x64, 0x74, 0x8B),      # Muted slate gray (captions/notes)
    "rule": RGBColor(0xCB, 0xD5, 0xE1),       # Thin divider rule
    "track": RGBColor(0xE2, 0xE8, 0xF0),      # Subtle bar track background
    "bar_ctx": RGBColor(0x33, 0x41, 0x55),    # Context bars (dark charcoal)
    "accent": RGBColor(0x0F, 0x4C, 0x81),     # Neutral corporate slate blue
}

FONT = "Calibri"
SZ_TITLE = Pt(22)
SZ_HEADER = Pt(13)
SZ_BODY = Pt(11)
SZ_FOOTER = Pt(8.5)

SLIDE_W = Inches(13.333)
SLIDE_H = Inches(7.5)
M_LEFT = Inches(0.65)
M_RIGHT = Inches(0.65)
CONTENT_W = SLIDE_W - M_LEFT - M_RIGHT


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


def disable_shadow(shape) -> None:
    """Explicitly strip drop shadows so PowerPoint renders shapes completely flat."""
    shape.shadow.inherit = False
    spPr = shape._element.find(qn("p:spPr"))
    if spPr is None:
        return
    effectLst = spPr.find(qn("a:effectLst"))
    if effectLst is not None:
        spPr.remove(effectLst)
    spPr.append(OxmlElement("a:effectLst"))


def set_slide_bg(slide, color: RGBColor) -> None:
    bg = slide.background
    fill = bg.fill
    fill.solid()
    fill.fore_color.rgb = color


def add_rect(slide, x, y, w, h, fill_color: RGBColor | None = None, line_color: RGBColor | None = None, line_pt: float = 0.75):
    sh = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, x, y, w, h)
    if fill_color is None:
        sh.fill.background()
    else:
        sh.fill.solid()
        sh.fill.fore_color.rgb = fill_color
    if line_color is None:
        sh.line.fill.background()
    else:
        sh.line.color.rgb = line_color
        sh.line.width = Pt(line_pt)
    disable_shadow(sh)
    return sh


def add_rule(slide, x, y, w, color: RGBColor = PALETTE["rule"], height_pt: float = 0.75):
    return add_rect(slide, x, y, w, Pt(height_pt), fill_color=color, line_color=None)


def add_textbox(
    slide,
    x,
    y,
    w,
    h,
    text: str,
    size=SZ_BODY,
    color: RGBColor = PALETTE["ink"],
    bold: bool = False,
    align=PP_ALIGN.LEFT,
    valign=MSO_ANCHOR.TOP,
    line_spacing: float = 1.18,
):
    tb = slide.shapes.add_textbox(x, y, w, h)
    disable_shadow(tb)
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = valign
    tf.margin_left = Inches(0)
    tf.margin_right = Inches(0)
    tf.margin_top = Inches(0)
    tf.margin_bottom = Inches(0)
    p = tf.paragraphs[0]
    p.alignment = align
    p.line_spacing = line_spacing
    r = p.add_run()
    r.text = text
    r.font.name = FONT
    r.font.size = size
    r.font.bold = bold
    r.font.color.rgb = color
    return tb


def add_header_and_footer(slide, title: str, footer: str, page_num: int) -> None:
    set_slide_bg(slide, PALETTE["bg"])
    add_textbox(
        slide,
        M_LEFT,
        Inches(0.42),
        CONTENT_W,
        Inches(0.68),
        title,
        size=SZ_TITLE,
        color=PALETTE["ink"],
        bold=True,
        line_spacing=1.08,
    )
    add_rule(slide, M_LEFT, Inches(1.16), CONTENT_W, color=PALETTE["ink"], height_pt=1.25)

    # Footer: source on left, page number on right
    add_textbox(
        slide,
        M_LEFT,
        SLIDE_H - Inches(0.42),
        CONTENT_W - Inches(0.8),
        Inches(0.25),
        footer,
        size=SZ_FOOTER,
        color=PALETTE["muted"],
    )
    add_textbox(
        slide,
        SLIDE_W - M_RIGHT - Inches(0.6),
        SLIDE_H - Inches(0.42),
        Inches(0.6),
        Inches(0.25),
        str(page_num),
        size=SZ_FOOTER,
        color=PALETTE["muted"],
        align=PP_ALIGN.RIGHT,
    )


def add_bar_chart(
    slide,
    x,
    y,
    w,
    rows: list[tuple[str, float, str]],
    max_val: float,
    highlight_label: str,
    row_h=Inches(0.66),
    label_w=Inches(1.15),
    value_w=Inches(0.75),
    ref_line: tuple[float, str] | None = None,
) -> None:
    """Flat horizontal bar chart with optional vertical target reference line."""
    track_x = x + label_w
    track_w = w - label_w - value_w - Inches(0.15)
    bar_h = Inches(0.26)

    for i, (label, val, val_str) in enumerate(rows):
        ry = y + i * row_h
        is_hi = label == highlight_label

        add_textbox(
            slide,
            x,
            ry,
            label_w - Inches(0.12),
            bar_h,
            label,
            size=SZ_BODY,
            color=PALETTE["ink"],
            bold=is_hi,
            valign=MSO_ANCHOR.MIDDLE,
        )

        # Background track
        add_rect(slide, track_x, ry, track_w, bar_h, fill_color=PALETTE["track"])

        # Value bar (skip drawing if zero to avoid sliver artifact)
        if val > 0:
            fill_w = max(Inches(0.03), track_w * (val / max_val))
            bar_color = PALETTE["accent"] if is_hi else PALETTE["bar_ctx"]
            add_rect(slide, track_x, ry, fill_w, bar_h, fill_color=bar_color)

        add_textbox(
            slide,
            track_x + track_w + Inches(0.15),
            ry,
            value_w,
            bar_h,
            val_str,
            size=SZ_BODY,
            color=PALETTE["ink"],
            bold=is_hi,
            valign=MSO_ANCHOR.MIDDLE,
        )

    if ref_line is not None:
        rval, rlabel = ref_line
        rx = track_x + track_w * (rval / max_val)
        total_h = (len(rows) - 1) * row_h + bar_h + Inches(0.14)
        add_rect(slide, rx, y - Inches(0.08), Pt(1.25), total_h, fill_color=PALETTE["muted"])
        add_textbox(
            slide,
            rx - Inches(0.45),
            y - Inches(0.32),
            Inches(0.9),
            Inches(0.2),
            rlabel,
            size=SZ_FOOTER,
            color=PALETTE["muted"],
            align=PP_ALIGN.CENTER,
        )


def build_deck(out_path: Path) -> None:
    prs = Presentation()
    prs.slide_width = SLIDE_W
    prs.slide_height = SLIDE_H
    blank = prs.slide_layouts[6]

    # Sample synthetic Q2 dataset (verified math)
    sites = [
        {"site": "North", "orders": 12000, "late": 960, "rate": 8, "excess": 360},
        {"site": "South", "orders": 2000, "late": 360, "rate": 18, "excess": 260},
        {"site": "Central", "orders": 4000, "late": 360, "rate": 9, "excess": 160},
        {"site": "East", "orders": 8000, "late": 480, "rate": 6, "excess": 80},
        {"site": "West", "orders": 5000, "late": 250, "rate": 5, "excess": 0},
        {"site": "Coast", "orders": 3000, "late": 120, "rate": 4, "excess": 0},
    ]
    by_excess = sorted(sites, key=lambda d: (-d["excess"], -d["late"]))
    by_rate = sorted(sites, key=lambda d: (-d["rate"], -d["excess"]))
    source_footer = "Source: Synthetic Q2 delivery data  |  5% late-order target  |  Excess = max(late - 5% of orders, 0)"

    # ------------------------------------------------------------------
    # Slide 1: Minimal Cover (short metadata subtitle only)
    # ------------------------------------------------------------------
    s1 = prs.slides.add_slide(blank)
    set_slide_bg(s1, PALETTE["bg"])
    add_textbox(
        s1,
        M_LEFT,
        Inches(2.75),
        Inches(10.5),
        Inches(1.1),
        "Q2 Late-Order Recovery Review",
        size=Pt(34),
        color=PALETTE["ink"],
        bold=True,
    )
    add_rule(s1, M_LEFT, Inches(3.72), Inches(1.4), color=PALETTE["accent"], height_pt=2.5)
    add_textbox(
        s1,
        M_LEFT,
        Inches(3.98),
        Inches(8.5),
        Inches(0.45),
        "Operations Leadership  |  Q2 2026",
        size=Pt(13),
        color=PALETTE["muted"],
    )

    # ------------------------------------------------------------------
    # Slide 2: Executive Summary (plain numbered sentence takeaways)
    # ------------------------------------------------------------------
    s2 = prs.slides.add_slide(blank)
    add_header_and_footer(
        s2,
        "Cutting late orders to 5% across four sites removes 860 excess late orders",
        source_footer,
        2,
    )

    points = [
        ("1", "North offers the largest recovery pool at 360 excess late orders.", "Volume (12,000 orders) outweighs its moderate 8% late rate."),
        ("2", "South has the highest late rate at 18%, but smaller volume caps recovery at 260.", "Fix South for service quality, not total volume impact."),
        ("3", "Central and East hold another 240 recoverable orders combined.", "West (5%) and Coast (4%) already meet the target."),
        ("4", "Focus Q3 staffing first on North, then audit root causes at South.", "Decision requested on slide 6."),
    ]
    py = Inches(1.78)
    for num, head, sub in points:
        add_textbox(
            s2,
            M_LEFT,
            py,
            Inches(0.55),
            Inches(0.5),
            num,
            size=SZ_HEADER,
            color=PALETTE["accent"] if num == "1" else PALETTE["muted"],
            bold=True,
        )
        add_textbox(
            s2,
            M_LEFT + Inches(0.65),
            py,
            CONTENT_W - Inches(0.65),
            Inches(0.32),
            head,
            size=SZ_HEADER,
            color=PALETTE["ink"],
            bold=True,
        )
        add_textbox(
            s2,
            M_LEFT + Inches(0.65),
            py + Inches(0.34),
            CONTENT_W - Inches(0.65),
            Inches(0.30),
            sub,
            size=SZ_BODY,
            color=PALETTE["muted"],
        )
        add_rule(s2, M_LEFT + Inches(0.65), py + Inches(0.84), CONTENT_W - Inches(0.65), color=PALETTE["track"], height_pt=0.75)
        py += Inches(1.18)

    # ------------------------------------------------------------------
    # Slide 3: Chart + Data Table (same sort order, right-aligned nums)
    # ------------------------------------------------------------------
    s3 = prs.slides.add_slide(blank)
    add_header_and_footer(
        s3,
        "North offers the most recoverable late orders, despite South's higher rate",
        source_footer,
        3,
    )

    add_textbox(s3, M_LEFT, Inches(1.62), Inches(6.0), Inches(0.3), "Estimated late orders above 5% target", size=SZ_HEADER, bold=True)
    add_bar_chart(
        s3,
        M_LEFT,
        Inches(2.15),
        Inches(6.25),
        [(d["site"], d["excess"], str(d["excess"])) for d in by_excess],
        max_val=360,
        highlight_label="North",
    )

    # Companion table in matching sort order
    tx = Inches(7.35)
    tw = SLIDE_W - M_RIGHT - tx
    add_textbox(s3, tx, Inches(1.62), tw, Inches(0.3), "Site detail (sorted by excess)", size=SZ_HEADER, bold=True)

    cols = [("Site", 1.15, PP_ALIGN.LEFT), ("Orders", 1.15, PP_ALIGN.RIGHT), ("Late", 0.95, PP_ALIGN.RIGHT), ("Rate", 0.95, PP_ALIGN.RIGHT), ("Excess", 1.0, PP_ALIGN.RIGHT)]
    ty = Inches(2.12)
    cx = tx
    for label, cw, align in cols:
        add_textbox(s3, cx, ty, Inches(cw), Inches(0.25), label, size=SZ_FOOTER, color=PALETTE["muted"], bold=True, align=align)
        cx += Inches(cw)
    add_rule(s3, tx, ty + Inches(0.29), tw, color=PALETTE["ink"], height_pt=1.0)

    ty += Inches(0.42)
    for d in by_excess:
        is_hi = d["site"] == "North"
        row_vals = [d["site"], f"{d['orders']:,}", f"{d['late']:,}", f"{d['rate']}%", str(d["excess"])]
        cx = tx
        for (label, cw, align), val in zip(cols, row_vals):
            add_textbox(
                s3,
                cx,
                ty,
                Inches(cw),
                Inches(0.32),
                val,
                size=SZ_BODY,
                color=PALETTE["accent"] if (is_hi and label == "Excess") else PALETTE["ink"],
                bold=is_hi,
                align=align,
                valign=MSO_ANCHOR.MIDDLE,
            )
            cx += Inches(cw)
        add_rule(s3, tx, ty + Inches(0.46), tw, color=PALETTE["track"], height_pt=0.75)
        ty += Inches(0.60)

    add_textbox(
        s3,
        tx,
        ty + Inches(0.16),
        tw,
        Inches(0.65),
        "South has the worst late rate (18%), but its 2,000 orders limit recovery to 260 late orders. North's 12,000 orders drive 42% of total excess.",
        size=SZ_BODY,
        color=PALETTE["muted"],
    )

    # ------------------------------------------------------------------
    # Slide 4: Dual Ranked Comparison (with 5% target reference line)
    # ------------------------------------------------------------------
    s4 = prs.slides.add_slide(blank)
    add_header_and_footer(
        s4,
        "Ranking by count puts North first while ranking by rate puts South first",
        source_footer,
        4,
    )

    add_textbox(s4, M_LEFT, Inches(1.62), Inches(5.6), Inches(0.3), "Recoverable late orders (count)", size=SZ_HEADER, bold=True)
    add_bar_chart(
        s4,
        M_LEFT,
        Inches(2.22),
        Inches(5.65),
        [(d["site"], d["excess"], str(d["excess"])) for d in by_excess],
        max_val=360,
        highlight_label="North",
    )
    add_textbox(
        s4,
        M_LEFT,
        Inches(6.22),
        Inches(5.65),
        Inches(0.45),
        "North: 12,000 orders x (8% - 5%) = 360 recoverable late orders.",
        size=SZ_BODY,
        color=PALETTE["muted"],
    )

    # Vertical hairline divider (flat, no shadow)
    add_rect(s4, Inches(6.66), Inches(1.62), Pt(0.75), Inches(4.95), fill_color=PALETTE["rule"])

    rx = Inches(7.03)
    add_textbox(s4, rx, Inches(1.62), Inches(5.6), Inches(0.3), "Late-order rate (% of orders)", size=SZ_HEADER, bold=True)
    add_bar_chart(
        s4,
        rx,
        Inches(2.22),
        Inches(5.65),
        [(d["site"], d["rate"], f"{d['rate']}%") for d in by_rate],
        max_val=20,
        highlight_label="South",
        ref_line=(5, "5% target"),
    )
    add_textbox(
        s4,
        rx,
        Inches(6.22),
        Inches(5.65),
        Inches(0.45),
        "West (5%) and Coast (4%) sit at or below the 5% target, leaving zero excess.",
        size=SZ_BODY,
        color=PALETTE["muted"],
    )

    # ------------------------------------------------------------------
    # Slide 5: Asymmetric Two-Column (single dominant metric + context)
    # ------------------------------------------------------------------
    s5 = prs.slides.add_slide(blank)
    add_header_and_footer(
        s5,
        "North and South together account for 72% of all recoverable late orders",
        source_footer,
        5,
    )

    # Dominant left number (one single hero metric, no stat-tile row)
    add_textbox(s5, M_LEFT, Inches(2.25), Inches(4.6), Inches(1.55), "72%", size=Pt(78), color=PALETTE["accent"], bold=True)
    add_textbox(s5, M_LEFT, Inches(3.85), Inches(4.5), Inches(0.75), "620 of 860 total recoverable late orders sit at just two of the six sites.", size=SZ_HEADER, color=PALETTE["ink"])
    add_textbox(s5, M_LEFT, Inches(4.65), Inches(4.5), Inches(0.45), "North (360) + South (260) = 620 excess orders.", size=SZ_BODY, color=PALETTE["muted"])

    add_rect(s5, Inches(5.65), Inches(1.85), Pt(0.75), Inches(4.45), fill_color=PALETTE["rule"])

    # Right context column (2 plain blocks, not 3 identical boxes)
    cx = Inches(6.25)
    cw = SLIDE_W - M_RIGHT - cx
    add_textbox(s5, cx, Inches(2.25), cw, Inches(0.32), "North requires a volume fix", size=SZ_HEADER, bold=True)
    add_textbox(
        s5,
        cx,
        Inches(2.62),
        cw,
        Inches(0.95),
        "With 12,000 orders, every 1% drop in North's late rate saves 120 orders. Cutting North from 8% to 5% delivers the largest single gain in the network.",
        size=SZ_BODY,
        color=PALETTE["ink"],
    )
    add_rule(s5, cx, Inches(3.85), cw, color=PALETTE["track"], height_pt=0.75)
    add_textbox(s5, cx, Inches(4.15), cw, Inches(0.32), "South requires a root-cause audit", size=SZ_HEADER, bold=True)
    add_textbox(
        s5,
        cx,
        Inches(4.52),
        cw,
        Inches(0.95),
        "An 18% late rate is more than triple the 5% target. Investigate dispatch bottlenecks and carrier SLA misses before adding headcount.",
        size=SZ_BODY,
        color=PALETTE["ink"],
    )

    # ------------------------------------------------------------------
    # Slide 6: Decision / Ask Closing Slide
    # ------------------------------------------------------------------
    s6 = prs.slides.add_slide(blank)
    add_header_and_footer(
        s6,
        "Approve a Q3 recovery plan targeting North first and South in parallel",
        "Decision slide  |  Owner & deadline placeholders marked",
        6,
    )

    decisions = [
        ("Action 1", "Deploy temporary fulfillment capacity at North to reduce late rate from 8% to 5%.", "Owner: [DATA NEEDED]   |   Due: Week 2 of Q3"),
        ("Action 2", "Run a two-week root-cause audit on South's 18% late rate.", "Owner: [DATA NEEDED]   |   Due: End of Week 3"),
        ("Action 3", "Monitor Central (160 excess) and East (80 excess) in monthly ops review.", "Owner: [DATA NEEDED]   |   Cadence: Monthly"),
    ]
    dy = Inches(1.95)
    for tag, action, meta in decisions:
        add_textbox(s6, M_LEFT, dy, Inches(1.35), Inches(0.35), tag, size=SZ_HEADER, color=PALETTE["accent"] if tag == "Action 1" else PALETTE["muted"], bold=True)
        add_textbox(s6, M_LEFT + Inches(1.45), dy, CONTENT_W - Inches(1.45), Inches(0.4), action, size=SZ_HEADER, color=PALETTE["ink"], bold=True)
        add_textbox(s6, M_LEFT + Inches(1.45), dy + Inches(0.42), CONTENT_W - Inches(1.45), Inches(0.3), meta, size=SZ_BODY, color=PALETTE["muted"])
        add_rule(s6, M_LEFT, dy + Inches(0.98), CONTENT_W, color=PALETTE["track"], height_pt=0.75)
        dy += Inches(1.32)

    add_textbox(
        s6,
        M_LEFT,
        Inches(6.05),
        CONTENT_W,
        Inches(0.4),
        "Decision requested today: Confirm owners and budget envelope for Actions 1 and 2.",
        size=SZ_BODY,
        color=PALETTE["ink"],
        bold=True,
    )

    out_path.parent.mkdir(parents=True, exist_ok=True)
    set_core_properties(prs, title="Anti-Slop Starter Deck", author="")
    prs.save(str(out_path))
    print(f"Saved: {out_path}")


def _safe_console() -> None:
    """Never crash on a console that cannot show a character (e.g. Windows cp1252): replace it."""
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(errors="replace")


def main() -> None:
    _safe_console()
    parser = argparse.ArgumentParser(description="Build the Neutral Corporate Slate starter .pptx deck.")
    parser.add_argument("--out", type=Path, default=Path("neutral_slate_starter.pptx"), help="Output .pptx path")
    args = parser.parse_args()
    build_deck(args.out)


if __name__ == "__main__":
    main()
