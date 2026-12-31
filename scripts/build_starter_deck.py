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
    "track": RGBColor(0xE2, 0xE8, 0xF0),      # Light separator rule between rows
    "bar_ctx": RGBColor(0x8A, 0x96, 0xA6),    # Context bars (light slate grey, so the accent bar stands out)
    "bar_total": RGBColor(0x33, 0x41, 0x55),  # Start and end totals in a waterfall
    "accent": RGBColor(0x0F, 0x4C, 0x81),     # Neutral corporate slate blue
}

FONT = "Calibri"
SZ_TITLE = Pt(24)   # Same type scale as scripts/build_deck.py
SZ_HEADER = Pt(15)
SZ_BODY = Pt(12.5)
SZ_FOOTER = Pt(10)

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
    row_h=Inches(0.62),
    label_w=Inches(1.15),
    value_w=Inches(0.85),
    ref_line: tuple[float, str] | None = None,
) -> None:
    """Flat horizontal bar chart: no background tracks, value label at the end of each bar,
    a hairline baseline on the left, and an optional vertical target line."""
    bar_x = x + label_w
    bar_w_max = w - label_w - value_w
    bar_h = Inches(0.28)

    for i, (label, val, val_str) in enumerate(rows):
        ry = y + i * row_h
        is_hi = label == highlight_label
        add_textbox(slide, x, ry, label_w - Inches(0.12), bar_h, label, size=SZ_BODY,
                    color=PALETTE["ink"], bold=is_hi, valign=MSO_ANCHOR.MIDDLE)
        fill_w = 0
        if val > 0:  # no sliver for a zero value
            fill_w = max(Inches(0.03), int(bar_w_max * (val / max_val)))
            add_rect(slide, bar_x, ry, fill_w, bar_h, fill_color=PALETTE["accent"] if is_hi else PALETTE["bar_ctx"])
        label_x = bar_x + fill_w + Inches(0.08)
        if ref_line is not None:
            target_x = bar_x + int(bar_w_max * ref_line[0] / max_val)
            if label_x - Inches(0.06) < target_x < label_x + value_w:
                label_x = target_x + Inches(0.08)
        add_textbox(slide, label_x, ry, value_w, bar_h, val_str, size=SZ_BODY,
                    color=PALETTE["accent"] if is_hi else PALETTE["ink"], bold=is_hi, valign=MSO_ANCHOR.MIDDLE)

    total_h = (len(rows) - 1) * row_h + bar_h + Inches(0.08)
    add_rect(slide, bar_x, y - Inches(0.04), Pt(0.75), total_h, fill_color=PALETTE["rule"])

    if ref_line is not None:
        rval, rlabel = ref_line
        rx = bar_x + int(bar_w_max * (rval / max_val))
        add_rect(slide, rx, y - Inches(0.08), Pt(1.25), total_h + Inches(0.04), fill_color=PALETTE["muted"])
        add_textbox(slide, rx - Inches(0.5), y - Inches(0.34), Inches(1.0), Inches(0.22), rlabel,
                    size=SZ_FOOTER, color=PALETTE["muted"], align=PP_ALIGN.CENTER)


def add_waterfall(slide, x, y, w, h, steps: list[tuple[str, float, str]], highlight_label: str) -> None:
    """Flat vertical waterfall from shapes. kind is "start", "delta" (negative = fall) or "total".
    The axis starts at zero so bar heights stay honest."""
    top_val = max(abs(v) for _, v, k in steps if k != "delta")
    label_h = Inches(0.55)        # category labels under the baseline
    value_h = Inches(0.30)        # value labels above each bar
    plot_top = y + value_h
    plot_h = h - value_h - label_h
    base_y = plot_top + plot_h
    col_w = w / len(steps)
    bar_w = int(col_w * 0.56)

    def ypos(v: float) -> int:
        return int(base_y - plot_h * (v / top_val))

    running = 0.0
    prev_level_y = None
    for i, (label, val, kind) in enumerate(steps):
        cx = int(x + col_w * i)
        bx = int(cx + (col_w - bar_w) / 2)
        if kind == "delta":
            lo, hi_v = running + min(val, 0), running + max(val, 0)
            running += val
            color = PALETTE["accent"] if label == highlight_label else PALETTE["bar_ctx"]
            val_txt = f"\u2212{abs(val):,.0f}" if val < 0 else f"+{val:,.0f}"
        else:
            lo, hi_v = 0.0, val
            running = val
            color = PALETTE["bar_total"]
            val_txt = f"{val:,.0f}"
        top, bottom = ypos(hi_v), ypos(lo)
        add_rect(slide, bx, top, bar_w, max(bottom - top, Inches(0.03)), fill_color=color)
        add_textbox(slide, cx, top - value_h, int(col_w), Inches(0.26), val_txt, size=SZ_BODY, bold=True,
                    color=PALETTE["accent"] if label == highlight_label else PALETTE["ink"], align=PP_ALIGN.CENTER)
        add_textbox(slide, cx, base_y + Inches(0.12), int(col_w), Inches(0.4), label, size=SZ_BODY,
                    color=PALETTE["ink"], align=PP_ALIGN.CENTER)
        # Hairline connector from the previous bar's level to this bar
        if prev_level_y is not None:
            add_rect(slide, int(bx - (col_w - bar_w)), prev_level_y, int(col_w - bar_w), Pt(0.75), fill_color=PALETTE["muted"])
        prev_level_y = ypos(running)
    add_rule(slide, x, base_y, w, color=PALETTE["ink"], height_pt=1.0)


def build_deck(out_path: Path) -> None:
    prs = Presentation()
    prs.slide_width = SLIDE_W
    prs.slide_height = SLIDE_H
    blank = prs.slide_layouts[6]

    # Sample synthetic Q2 dataset (verified math). Excess = max(late - 5% of orders, 0).
    sites = [
        {"site": "North", "orders": 12000, "late": 960, "rate": 8, "excess": 360},
        {"site": "South", "orders": 2000, "late": 360, "rate": 18, "excess": 260},
        {"site": "Central", "orders": 4000, "late": 360, "rate": 9, "excess": 160},
        {"site": "East", "orders": 8000, "late": 480, "rate": 6, "excess": 80},
        {"site": "West", "orders": 5000, "late": 250, "rate": 5, "excess": 0},
        {"site": "Coast", "orders": 3000, "late": 120, "rate": 4, "excess": 0},
    ]
    total_orders = sum(d["orders"] for d in sites)        # 34,000
    total_late = sum(d["late"] for d in sites)            # 2,530
    total_excess = sum(d["excess"] for d in sites)        # 860
    assert (total_orders, total_late, total_excess) == (34000, 2530, 860)
    for d in sites:
        assert d["excess"] == max(d["late"] - d["orders"] * 5 // 100, 0)
        assert d["rate"] == round(100 * d["late"] / d["orders"])
    by_excess = sorted(sites, key=lambda d: (-d["excess"], -d["late"]))
    by_orders = sorted(sites, key=lambda d: -d["orders"])
    by_rate = sorted(sites, key=lambda d: (-d["rate"], -d["excess"]))
    source_footer = "Source: Synthetic Q2 delivery data  |  5% late-order target  |  Excess = max(late - 5% of orders, 0)"

    # ------------------------------------------------------------------
    # Slide 1: Minimal Cover (short metadata subtitle only)
    # ------------------------------------------------------------------
    s1 = prs.slides.add_slide(blank)
    set_slide_bg(s1, PALETTE["bg"])
    add_textbox(s1, M_LEFT, Inches(2.75), Inches(10.5), Inches(1.1), "Q2 Late-Order Recovery Review",
                size=Pt(34), color=PALETTE["ink"], bold=True)
    add_rule(s1, M_LEFT, Inches(3.72), Inches(1.4), color=PALETTE["accent"], height_pt=2.5)
    add_textbox(s1, M_LEFT, Inches(3.98), Inches(8.5), Inches(0.45), "Operations Leadership  |  Q2 2026",
                size=Pt(12.5), color=PALETTE["muted"])

    # ------------------------------------------------------------------
    # Slide 2: Executive Summary (three findings, then the decision in its own band)
    # ------------------------------------------------------------------
    s2 = prs.slides.add_slide(blank)
    add_header_and_footer(s2, "Cutting late orders to 5% across four sites removes 860 excess late orders", source_footer, 2)
    points = [
        ("1", "North offers the largest recovery pool at 360 excess late orders.",
         "Volume (12,000 orders, 35% of the network) outweighs its moderate 8% late rate."),
        ("2", "South has the highest late rate at 18%, but smaller volume caps recovery at 260.",
         "Fix South for service quality, not total volume impact."),
        ("3", "Central and East hold another 240 recoverable orders combined.",
         "West (5%) and Coast (4%) already meet the target; the plan and owners follow on slides 6 and 7."),
    ]
    py = Inches(1.78)
    for num, head, sub in points:
        add_textbox(s2, M_LEFT, py, Inches(0.55), Inches(0.5), num, size=SZ_HEADER,
                    color=PALETTE["accent"] if num == "1" else PALETTE["muted"], bold=True)
        add_textbox(s2, M_LEFT + Inches(0.65), py, CONTENT_W - Inches(0.65), Inches(0.34), head, size=SZ_HEADER, bold=True)
        add_textbox(s2, M_LEFT + Inches(0.65), py + Inches(0.40), CONTENT_W - Inches(0.65), Inches(0.32), sub,
                    size=SZ_BODY, color=PALETTE["muted"])
        add_rule(s2, M_LEFT + Inches(0.65), py + Inches(0.92), CONTENT_W - Inches(0.65), color=PALETTE["track"])
        py += Inches(1.22)
    ask_top = Inches(5.98)
    add_rule(s2, M_LEFT, ask_top, CONTENT_W, color=PALETTE["ink"], height_pt=1.0)
    add_textbox(s2, M_LEFT, ask_top + Inches(0.18), Inches(2.4), Inches(0.28), "Decision needed",
                size=SZ_FOOTER, color=PALETTE["accent"], bold=True)
    add_textbox(s2, M_LEFT, ask_top + Inches(0.44), CONTENT_W, Inches(0.4),
                "Approve temporary shift budget for North and launch the South root-cause audit.", size=SZ_HEADER, bold=True)

    # ------------------------------------------------------------------
    # Slide 3: Chart + Data Table (same sort order, right-aligned numbers)
    # ------------------------------------------------------------------
    s3 = prs.slides.add_slide(blank)
    add_header_and_footer(s3, "North offers 360 recoverable late orders, the most, despite South's higher 18% rate", source_footer, 3)
    add_textbox(s3, M_LEFT, Inches(1.62), Inches(6.0), Inches(0.3), "Estimated late orders above 5% target", size=SZ_HEADER, bold=True)
    add_bar_chart(s3, M_LEFT, Inches(2.22), Inches(6.25),
                  [(d["site"], d["excess"], str(d["excess"])) for d in by_excess], max_val=360, highlight_label="North")

    tx = Inches(7.35)
    tw = SLIDE_W - M_RIGHT - tx
    add_textbox(s3, tx, Inches(1.62), tw, Inches(0.3), "Site detail (sorted by excess)", size=SZ_HEADER, bold=True)
    cols = [("Site", 1.15, PP_ALIGN.LEFT), ("Orders", 1.15, PP_ALIGN.RIGHT), ("Late", 0.95, PP_ALIGN.RIGHT),
            ("Rate", 0.95, PP_ALIGN.RIGHT), ("Excess", 1.0, PP_ALIGN.RIGHT)]
    ty = Inches(2.12)
    cx = tx
    for label, cw, align in cols:
        add_textbox(s3, cx, ty, Inches(cw), Inches(0.25), label, size=SZ_FOOTER, color=PALETTE["muted"], bold=True, align=align)
        cx += Inches(cw)
    add_rule(s3, tx, ty + Inches(0.30), tw, color=PALETTE["ink"], height_pt=1.0)
    ty += Inches(0.42)
    for d in by_excess:
        is_hi = d["site"] == "North"
        row_vals = [d["site"], f"{d['orders']:,}", f"{d['late']:,}", f"{d['rate']}%", str(d["excess"])]
        cx = tx
        for (label, cw, align), val in zip(cols, row_vals):
            add_textbox(s3, cx, ty, Inches(cw), Inches(0.32), val, size=SZ_BODY,
                        color=PALETTE["accent"] if (is_hi and label == "Excess") else PALETTE["ink"],
                        bold=is_hi, align=align, valign=MSO_ANCHOR.MIDDLE)
            cx += Inches(cw)
        add_rule(s3, tx, ty + Inches(0.44), tw, color=PALETTE["track"])
        ty += Inches(0.56)
    add_textbox(s3, tx, ty + Inches(0.14), tw, Inches(0.7),
                "South has the worst late rate (18%), but its 2,000 orders limit recovery to 260 late orders. "
                "North drives 42% of the 860 total excess.", size=SZ_BODY, color=PALETTE["muted"])

    # ------------------------------------------------------------------
    # Slide 4: Dual Ranked Comparison (volume vs rate, with 5% target line)
    # ------------------------------------------------------------------
    s4 = prs.slides.add_slide(blank)
    add_header_and_footer(s4, "North has the most orders (12,000) while South has the highest late rate (18%)", source_footer, 4)
    add_textbox(s4, M_LEFT, Inches(1.62), Inches(5.6), Inches(0.3), "Orders in Q2", size=SZ_HEADER, bold=True)
    add_bar_chart(s4, M_LEFT, Inches(2.32), Inches(5.65),
                  [(d["site"], d["orders"], f"{d['orders']:,}") for d in by_orders], max_val=12000, highlight_label="North")
    add_textbox(s4, M_LEFT, Inches(6.22), Inches(5.65), Inches(0.45),
                f"North has 12,000 orders, 35% of the {total_orders:,} total.", size=SZ_BODY, color=PALETTE["muted"])
    add_rect(s4, Inches(6.66), Inches(1.62), Pt(0.75), Inches(4.95), fill_color=PALETTE["rule"])
    rx = Inches(7.03)
    add_textbox(s4, rx, Inches(1.62), Inches(5.6), Inches(0.3), "Late-order rate (% of orders)", size=SZ_HEADER, bold=True)
    add_bar_chart(s4, rx, Inches(2.32), Inches(5.65),
                  [(d["site"], d["rate"], f"{d['rate']}%") for d in by_rate], max_val=20, highlight_label="South",
                  ref_line=(5, "5% target"))
    add_textbox(s4, rx, Inches(6.22), Inches(5.65), Inches(0.45),
                "West (5%) and Coast (4%) sit at or below the 5% target.", size=SZ_BODY, color=PALETTE["muted"])

    # ------------------------------------------------------------------
    # Slide 5: Waterfall bridge (Q2 actual late orders to all sites at 5%)
    # ------------------------------------------------------------------
    s5 = prs.slides.add_slide(blank)
    add_header_and_footer(s5, "Bringing four late sites to 5% removes 860 late orders, 34% of the Q2 total", source_footer, 5)
    add_textbox(s5, M_LEFT, Inches(1.62), CONTENT_W, Inches(0.3), "Late orders, Q2 actual to all sites at 5%", size=SZ_HEADER, bold=True)
    wf = [("Q2 late orders", total_late, "start")]
    wf += [(d["site"], -d["excess"], "delta") for d in by_excess if d["excess"] > 0]
    wf += [("At 5% target", total_late - total_excess, "total")]
    add_waterfall(s5, M_LEFT, Inches(2.18), CONTENT_W, Inches(3.95), wf, highlight_label="North")
    add_textbox(s5, M_LEFT, Inches(6.36), CONTENT_W, Inches(0.5),
                "860 of 2,530 late orders is 34%. The network rate falls from 7.4% to 4.9% (1,670 of 34,000 orders); "
                "West and Coast already meet the target.", size=SZ_BODY, color=PALETTE["muted"])

    # ------------------------------------------------------------------
    # Slide 6: Timeline (dated steps, first step highlighted)
    # ------------------------------------------------------------------
    s6 = prs.slides.add_slide(blank)
    add_header_and_footer(s6, "A six-week Q3 plan targets North capacity before expanding network-wide", source_footer, 6)
    steps = [
        ("Weeks 1-2", "Stabilize North", "Add temporary fulfillment shift capacity during peak dispatch windows."),
        ("Weeks 2-3", "Audit South", "Trace late-order root causes across picking, packing, and carrier handoff."),
        ("Week 4", "Rebalance SLA", "Set weekly late-rate checkpoints for Central (160 excess) and East (80)."),
        ("Week 6", "Review impact", "Measure realized excess reduction against the 860-order recovery pool."),
    ]
    col_w = CONTENT_W / len(steps)
    top_y = Inches(2.75)  # the block is centred in the content area, not hung under the title
    line_y = top_y + Inches(0.70)
    add_rule(s6, M_LEFT, line_y, CONTENT_W, color=PALETTE["rule"], height_pt=1.5)
    for i, (when, head, detail) in enumerate(steps):
        sx = int(M_LEFT + col_w * i)
        cw = int(col_w - Inches(0.35))
        is_hi = i == 0
        add_textbox(s6, sx, top_y, cw, Inches(0.3), when, size=SZ_BODY,
                    color=PALETTE["accent"] if is_hi else PALETTE["muted"], bold=True)
        add_rect(s6, sx, line_y - Inches(0.08), Inches(0.18), Inches(0.18),
                 fill_color=PALETTE["accent"] if is_hi else PALETTE["bar_ctx"])
        add_textbox(s6, sx, line_y + Inches(0.38), cw, Inches(0.36), head, size=SZ_HEADER, bold=True)
        add_textbox(s6, sx, line_y + Inches(0.84), cw, Inches(1.2), detail, size=SZ_BODY)

    # ------------------------------------------------------------------
    # Slide 7: Decision / Ask (actions with owner and due, ask right under them)
    # ------------------------------------------------------------------
    s7 = prs.slides.add_slide(blank)
    add_header_and_footer(s7, "Approve a Q3 recovery plan targeting North first and South in parallel",
                          "Decision slide  |  Confirm owners before sharing", 7)
    decisions = [
        ("Action 1", "Deploy temporary fulfillment capacity at North to reach a 5% late rate.", "[DATA NEEDED]", "Week 2 of Q3"),
        ("Action 2", "Run a two-week root-cause audit on South's 18% late rate.", "[DATA NEEDED]", "End of Week 3"),
        ("Action 3", "Track Central (160 excess) and East (80 excess) in monthly ops reviews.", "[DATA NEEDED]", "Monthly"),
    ]
    act_x, own_x, due_x = M_LEFT + Inches(1.45), Inches(8.9), Inches(10.95)
    act_w, own_w, due_w = own_x - act_x - Inches(0.3), due_x - own_x - Inches(0.2), SLIDE_W - M_RIGHT - due_x
    hy = Inches(1.7)
    for lx, lw, lab in ((act_x, act_w, "Action"), (own_x, own_w, "Owner"), (due_x, due_w, "Due")):
        add_textbox(s7, lx, hy, lw, Inches(0.25), lab, size=SZ_FOOTER, color=PALETTE["muted"], bold=True)
    add_rule(s7, M_LEFT, hy + Inches(0.32), CONTENT_W, color=PALETTE["ink"], height_pt=1.0)
    dy = Inches(2.2)
    for i, (tag, action, owner, due) in enumerate(decisions):
        is_hi = tag == "Action 1"
        add_textbox(s7, M_LEFT, dy, Inches(1.35), Inches(0.35), tag, size=SZ_HEADER,
                    color=PALETTE["accent"] if is_hi else PALETTE["muted"], bold=True)
        add_textbox(s7, act_x, dy, act_w, Inches(0.7), action, size=SZ_HEADER, bold=True)
        add_textbox(s7, own_x, dy, own_w, Inches(0.35), owner, size=SZ_BODY, color=PALETTE["muted"])
        add_textbox(s7, due_x, dy, due_w, Inches(0.35), due, size=SZ_BODY)
        if i < len(decisions) - 1:  # the ask band's own rule closes the last row
            add_rule(s7, M_LEFT, dy + Inches(0.86), CONTENT_W, color=PALETTE["track"])
        dy += Inches(1.02)
    ask_top = dy - Inches(0.16)
    add_rule(s7, M_LEFT, ask_top, CONTENT_W, color=PALETTE["ink"], height_pt=1.0)
    add_textbox(s7, M_LEFT, ask_top + Inches(0.18), Inches(2.4), Inches(0.28), "Decision requested today",
                size=SZ_FOOTER, color=PALETTE["accent"], bold=True)
    add_textbox(s7, M_LEFT, ask_top + Inches(0.44), CONTENT_W, Inches(0.4),
                "Approve temporary shift budget for North and launch the South audit; confirm owners for Actions 1-3.",
                size=SZ_HEADER, bold=True)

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
