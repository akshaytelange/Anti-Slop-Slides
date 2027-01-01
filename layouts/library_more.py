"""More layouts: the consulting structures the first set did not cover.

Added after comparing the catalog with published lists of the slide and chart
types consulting firms use (see references/consulting-layout-coverage.md).
Each is drawn from scratch with the kit, like the layouts in library.py.
"""
from __future__ import annotations

import math

from pptx.chart.data import BubbleChartData, XyChartData
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION, XL_TICK_LABEL_POSITION
from pptx.enum.shapes import MSO_SHAPE
from lxml import etree
from pptx.oxml.ns import qn
from pptx.util import Pt

from kit import BODY_H, BODY_W, BODY_Y0, BODY_Y1, T_BODY, T_HEAD, T_SMALL, X0, X1, Deck, fit_h
from library import B, S, layout

GAP = 16
MUTED = {"color": "muted"}
# Neutral steps for parts that are context, lightest first. The accent is kept for the part that proves the title.
GREYS = [("card", -0.08), ("card", -0.16), ("card", -0.26), ("card", -0.36), ("card", -0.46)]


def _fmt(v, unit=""):
    txt = f"{v:,.0f}" if abs(v) >= 100 or float(v).is_integer() else f"{v:,.1f}"
    return f"{txt}{_spaced(unit)}"


def _spaced(unit: str) -> str:
    """A unit that is a word stands apart from its figure ("9 nurses"); a sign or a short form does not ("9%", "9k")."""
    unit = str(unit or "")
    return f" {unit}" if len(unit) > 2 and unit[:1].isalpha() else unit


def _shade(d: Deck, shape, level: int):
    """Five calm steps from a pale accent to the full accent, linked to the theme."""
    light, sat = [(0.88, 45), (0.72, 50), (0.5, 60), (0.25, 80), (0, 100)][level]
    d.paint(shape.fill.fore_color, ("accent", light))
    if sat < 100:
        el = etree.Element(qn("a:satMod"))
        el.set("val", str(sat * 1000))
        shape.fill.fore_color._color._xClr.insert(0, el)


def _cell(d: Deck, g, x, y, w, h, fill):
    """One part of a drawn chart: an exact rectangle (not snapped to the grid,
    because its size is a number) with a thin page-coloured edge instead of a gap."""
    sh = g.shapes.add_shape(MSO_SHAPE.RECTANGLE, d.E(x), d.E(y), d.E(w), d.E(h))
    sh.fill.solid()
    d.paint(sh.fill.fore_color, fill)
    d.paint(sh.line.color, "card")
    sh.line.width = Pt(1.5)
    d._flat(sh)
    return sh


def _value(d: Deck, g, x, y, w, h, label, on):
    """A value centred on a chart part, in a text box of its own size."""
    d.text(g, x + w / 2 - 28, y + h / 2 - 12, 56, 24, label, size=T_SMALL, bold=on, color="FFFFFF" if on else "ink",
           align="c", anchor="m", fit=False, snap_grid=False)


def _clip(ax, ay, bx, by, hw, hh):
    """Where the line from the centre of a box (half width hw, half height hh) towards (bx, by) leaves the box."""
    dx, dy = bx - ax, by - ay
    t = min(hw / abs(dx) if dx else 9, hh / abs(dy) if dy else 9)
    return ax + dx * t, ay + dy * t


def _check_matrix(c, rows_key, values_key, n_expected, what):
    for r in c[rows_key]:
        if len(r[values_key]) != n_expected:
            raise ValueError(f"{c['layout']}: '{r['name']}' has {len(r[values_key])} {what}, expected {n_expected}.")


# ------------------------------------------------------------------ numbers
@layout("marimekko", "Marimekko: market map by size and share", "Numbers",
        "How big is each part of the market, and who holds what share of it?",
        "Two to six segments of different size, each split among the same two to five players or categories.",
        "Segments are the same size (use share_bars) or there is one split only (use chart_table).",
        {"segments": S("strings", required=True, min_items=2, max_items=5, item_chars=18, note="Players or categories, bottom to top"),
         "columns": S("list", required=True, min_items=2, max_items=6, fields={"name": 16},
                      note="Each: name, total (number), shares (percent per segment, same order)"),
         "highlight": S(max_chars=18, note="The segment that proves the title"),
         "unit": S(max_chars=10), "total_label": S(max_chars=40)},
        {"title": "We hold a third of the two largest regions but under a tenth of the fastest-growing",
         "segments": ["Us", "Rival A", "All others"], "highlight": "Us", "unit": " m", "total_label": "Market size, 2026",
         "columns": [{"name": "North", "total": 420, "shares": [34, 28, 38]}, {"name": "West", "total": 310, "shares": [31, 22, 47]},
                     {"name": "South", "total": 180, "shares": [18, 40, 42]}, {"name": "East", "total": 140, "shares": [8, 45, 47]}],
         "source": "Market model 2026 (placeholder data)"})
def marimekko(d: Deck, s, c):
    d.header(s, c)
    segs, cols = c["segments"], c["columns"]
    _check_matrix(c, "columns", "shares", len(segs), "shares")
    hi = segs.index(c["highlight"]) if c.get("highlight") in segs else 0
    label_w = 152
    x0, y0, w, h = X0, BODY_Y0 + 56, BODY_W - label_w - GAP, BODY_H - 96
    total = sum(col["total"] for col in cols)
    if c.get("total_label"):
        d.text(s, x0, BODY_Y0, w, 24, c["total_label"], size=T_SMALL, color="muted")
    g = s.shapes.add_group_shape()   # one group, so the chart moves and counts as one object
    cgap = 8
    x = x0
    for ci, col in enumerate(cols):
        cw = (w - cgap * (len(cols) - 1)) * col["total"] / total
        d.text(s, x, y0 - 24, cw, 20, _fmt(col["total"], c.get("unit", "")), size=T_SMALL, bold=True, align="c", snap_grid=False)
        y = y0 + h
        for si, share in enumerate(col["shares"]):
            sh = h * share / sum(col["shares"])
            y -= sh
            on = si == hi
            fill = "accent" if on else GREYS[min(si - (si > hi), len(GREYS) - 1)]
            _cell(d, g, x, y, cw, sh, fill)
            if sh >= 26 and cw >= 44:
                _value(d, g, x, y, cw, sh, f"{share:g}%", on)
            if ci == len(cols) - 1:   # name each segment once, beside the last column, instead of a legend
                d.text(s, x + cw + GAP, y, label_w, sh, segs[si], size=T_SMALL, bold=on,
                       color="accent" if on else "muted", anchor="m", snap_grid=False)
        d.text(s, x, y0 + h + 8, cw, 24, col["name"], size=T_SMALL, align="c", snap_grid=False)
        x += cw + cgap


@layout("share_bars", "Share bars: how the mix differs", "Numbers",
        "How does the mix differ from one group to the next?",
        "Two to six groups split into the same two to five parts, where the message is the difference in mix.",
        "The groups differ a lot in size and size matters (use marimekko), or there is one group only.",
        {"segments": S("strings", required=True, min_items=2, max_items=5, item_chars=18),
         "rows": S("list", required=True, min_items=2, max_items=6, fields={"name": 22}, note="Each: name, shares (percent per segment)"),
         "highlight": S(max_chars=18)},
        {"title": "Small suppliers spend twice the share of onboarding time waiting for legal review",
         "segments": ["Legal review", "Quality audit", "Finance setup", "Other"], "highlight": "Legal review",
         "rows": [{"name": "Small suppliers", "shares": [46, 22, 18, 14]}, {"name": "Mid-size", "shares": [31, 27, 24, 18]},
                  {"name": "Large suppliers", "shares": [22, 30, 28, 20]}],
         "source": "Process timing study (placeholder data)"})
def share_bars(d: Deck, s, c):
    d.header(s, c)
    segs, rows = c["segments"], c["rows"]
    _check_matrix(c, "rows", "shares", len(segs), "shares")
    hi = segs.index(c["highlight"]) if c.get("highlight") in segs else 0
    name_w = 200
    x0, w = X0 + name_w + GAP, BODY_W - name_w - GAP
    step = min(160, (BODY_H - 40) / len(rows))
    bar_h = step - 24
    y0 = BODY_Y0 + 40   # the bars start under the title; a short set leaves its space at the foot, not above
    g = s.shapes.add_group_shape()
    for ri, row in enumerate(rows):
        y = y0 + ri * step
        d.text(s, X0, y, name_w, bar_h, row["name"], size=T_BODY, bold=True, anchor="m")
        x, tot = x0, sum(row["shares"])
        for si, share in enumerate(row["shares"]):
            sw = w * share / tot
            on = si == hi
            _cell(d, g, x, y, sw, bar_h, "accent" if on else GREYS[min(si - (si > hi), len(GREYS) - 1)])
            if sw >= 44:
                _value(d, g, x, y, sw, bar_h, f"{share:g}%", on)
            if ri == 0:   # the first row names the parts, so no legend is needed
                d.text(s, x, y - 28, max(sw, 120), 22, segs[si], size=T_SMALL, bold=on, color="accent" if on else "muted",
                       snap_grid=False)
            x += sw


@layout("tornado", "Tornado: which assumption matters most", "Numbers",
        "Which assumptions move the result most?",
        "A base result and three to eight assumptions, each with the result at its low and its high case.",
        "The drivers add up to a change between two totals (use waterfall).",
        {"base": S("number", required=True, note="The result in the base case"), "base_label": S(max_chars=40),
         "drivers": S("list", required=True, min_items=3, max_items=8, fields={"name": 34, "range": 24},
                      note="Each: name, low and high (the result in each case), optional range text such as '8% to 14%'"),
         "unit": S(max_chars=10)},
        {"title": "Supplier volume moves the saving more than any other assumption",
         "base": 1280, "base_label": "Base case: 1,280 hours saved a year", "unit": "",
         "drivers": [{"name": "Suppliers onboarded a year", "range": "120 to 200", "low": 960, "high": 1600},
                     {"name": "Hours per supplier, before", "range": "10 to 13", "low": 1040, "high": 1520},
                     {"name": "Hours per supplier, now", "range": "4.5 to 3", "low": 1120, "high": 1360},
                     {"name": "Share of repeat suppliers", "range": "30% to 10%", "low": 1200, "high": 1330}],
         "source": "Saving model (placeholder data)"})
def tornado(d: Deck, s, c):
    d.header(s, c)
    drivers = sorted(c["drivers"], key=lambda r: -abs(r["high"] - r["low"]))
    base, unit = c["base"], c.get("unit", "")
    name_w = 336
    x0, w = X0 + name_w + GAP, BODY_W - name_w - GAP
    lo = min(min(r["low"], r["high"]) for r in drivers + [{"low": base, "high": base}])
    hi = max(max(r["low"], r["high"]) for r in drivers + [{"low": base, "high": base}])
    pad = 72                                    # room for the value labels at both ends
    px = lambda v: x0 + pad + (w - 2 * pad) * (v - lo) / ((hi - lo) or 1)  # noqa: E731
    top = BODY_Y0 + 40
    step = min(88, (BODY_Y1 - top) / len(drivers))
    d.text(s, x0, BODY_Y0, w, 24, c.get("base_label") or f"Base case: {_fmt(base, unit)}", size=T_SMALL, color="muted", align="c")
    for i, r in enumerate(drivers):
        y = top + i * step
        d.text(s, X0, y, name_w, step - 16, [[(r["name"], B)]] + ([[(r["range"], {**MUTED, "size": T_SMALL})]] if r.get("range") else []),
               size=T_BODY, anchor="m", gap=2)
        a, b = sorted((px(r["low"]), px(r["high"])))
        d.box(s, a, y, max(b - a, 2), step - 16, fill="accent" if i == 0 else "grey", radius=0)
        left, right = sorted((r["low"], r["high"]))
        d.text(s, a - pad, y, pad - 8, step - 16, _fmt(left, unit), size=T_SMALL, align="r", anchor="m", fit=False)
        d.text(s, b + 8, y, pad - 8, step - 16, _fmt(right, unit), size=T_SMALL, anchor="m", fit=False)
    d.line(s, px(base), top - 8, px(base), top + len(drivers) * step - 8, color="ink", w=1.25)


@layout("scatter_bubble", "Scatter or bubble chart with named points", "Numbers",
        "How do the items sit on two measures, and which one stands apart?",
        "Three to twelve items measured on two numeric scales, with an optional third as bubble size.",
        "One axis is a score you made up (use matrix_2x2) or there are more than twelve points to name.",
        {"points": S("list", required=True, min_items=3, max_items=12, fields={"name": 22},
                     note="Each: name, x, y, optional size"),
         "x_label": S(required=True, max_chars=40), "y_label": S(required=True, max_chars=40),
         "highlight": S(max_chars=22), "insights": S("list", max_items=2, fields={"head": 40, "text": 110})},
        {"title": "Packaging is the only large category that is also slow to onboard",
         "x_label": "Suppliers onboarded a year", "y_label": "Median days to onboard", "highlight": "Packaging",
         "points": [{"name": "Packaging", "x": 62, "y": 51, "size": 30}, {"name": "Raw materials", "x": 48, "y": 33, "size": 44},
                    {"name": "Logistics", "x": 25, "y": 38, "size": 12}, {"name": "Services", "x": 18, "y": 24, "size": 8},
                    {"name": "Equipment", "x": 7, "y": 47, "size": 6}],
         "insights": [{"head": "Start with packaging", "text": "It has the most suppliers and the longest wait, so the gain is largest there."},
                      {"head": "Bubble size is spend", "text": "Raw materials is the largest spend but already close to target."}],
         "source": "Supplier register 2026 (placeholder data)"})
def scatter_bubble(d: Deck, s, c):
    d.header(s, c)
    pts, ins = c["points"], c.get("insights") or []
    side = 336 if ins else 0
    w = BODY_W - (side + GAP if side else 0)
    bubble = all(p.get("size") for p in pts)
    cd = BubbleChartData() if bubble else XyChartData()
    for p in pts:   # one series per point, so each point can carry its own name and colour
        ser = cd.add_series(p["name"])
        ser.add_data_point(p["x"], p["y"], p["size"]) if bubble else ser.add_data_point(p["x"], p["y"])
    kind = XL_CHART_TYPE.BUBBLE if bubble else XL_CHART_TYPE.XY_SCATTER
    ch = s.shapes.add_chart(kind, d.E(X0), d.E(BODY_Y0), d.E(w), d.E(BODY_H), cd).chart
    ch.has_legend = ch.has_title = False
    small = 16 if getattr(d, "mode", "read") == "present" else T_SMALL   # chart labels on a projected slide
    ch.font.name, ch.font.size = "+mn-lt", Pt(small)
    d.paint(ch.font.color, "ink")
    for ax, label in ((ch.category_axis, c["x_label"]), (ch.value_axis, c["y_label"])):
        ax.has_major_gridlines = False
        ax.has_title = True
        ax.axis_title.text_frame.text = label
        run = ax.axis_title.text_frame.paragraphs[0].runs[0]
        run.font.size, run.font.bold = Pt(small), False
        d.paint(run.font.color, "muted")
        d.paint(ax.format.line.color, "line")
        ax.tick_label_position = XL_TICK_LABEL_POSITION.LOW
        d.paint(ax.tick_labels.font.color, "muted")
    plot = ch.plots[0]
    if bubble:
        plot.bubble_scale = 60
    for p, ser in zip(pts, plot.series):
        on = p["name"] == c.get("highlight")
        fill = ser.format.fill if bubble else ser.marker.format.fill
        fill.solid()
        d.paint(fill.fore_color, "accent" if on else "grey")
        if not bubble:
            ser.marker.size = 11
            ser.marker.format.line.fill.background()
            ser.format.line.fill.background()
        else:
            ser.format.line.fill.background()
        dl = ser.points[0].data_label   # the point's own name, so no legend is needed
        dl.position = XL_LABEL_POSITION.RIGHT if bubble else XL_LABEL_POSITION.ABOVE
        dl.text_frame.text = p["name"]
        run = dl.text_frame.paragraphs[0].runs[0]
        run.font.size, run.font.bold = Pt(small), on
        d.paint(run.font.color, "accent" if on else "ink")
    if ins:
        x = X1 - side
        ph = (BODY_H - GAP * (len(ins) - 1)) / len(ins)
        for i, it in enumerate(ins):
            y = BODY_Y0 + i * (ph + GAP)
            d.box(s, x, y, side, ph, fill="tint" if i == 0 else "panel")
            d.text(s, x + 24, y + 24, side - 48, ph - 48, [[(it["head"], B)], [(it.get("text", ""), {})]], size=T_BODY, gap=6)


@layout("heat_table", "Heat table: where the hot spots are", "Numbers",
        "Where are the high and low spots across two dimensions?",
        "A grid of numbers on one scale, three to eight rows by two to seven columns, where the pattern is the message.",
        "The reader needs to compare exact values in one column (use chart_table), or cells are words (use comparison_table).",
        {"columns": S("strings", required=True, min_items=2, max_items=7, item_chars=16),
         "rows": S("list", required=True, min_items=3, max_items=8, fields={"name": 24}, note="Each: name, values (one number per column)"),
         "unit": S(max_chars=8), "scale_note": S(max_chars=60, note="What dark means, for example 'Darker = more days waiting'"),
         "low_is_dark": S("bool")},
        {"title": "Waiting is concentrated in legal review, and it is worst for packaging and equipment",
         "columns": ["System entry", "Category", "Finance", "Quality", "Legal"], "unit": "", "scale_note": "Median queue days. Darker = longer wait.",
         "rows": [{"name": "Packaging", "values": [2, 4, 7, 9, 16]}, {"name": "Raw materials", "values": [2, 3, 5, 8, 9]},
                  {"name": "Logistics", "values": [1, 3, 6, 7, 11]}, {"name": "Services", "values": [2, 2, 4, 3, 8]},
                  {"name": "Equipment", "values": [3, 4, 6, 10, 15]}],
         "source": "Process timing study, 120 cases (placeholder data)"})
def heat_table(d: Deck, s, c):
    d.header(s, c)
    cols, rows = c["columns"], c["rows"]
    _check_matrix(c, "rows", "values", len(cols), "values")
    vals = [v for r in rows for v in r["values"]]
    lo, hi = min(vals), max(vals)
    name_w = 216
    top = BODY_Y0 + 40
    cw = (BODY_W - name_w) / len(cols)
    rh = min(72, (BODY_Y1 - top - (32 if c.get("scale_note") else 0)) / len(rows))
    for j, col in enumerate(cols):
        d.text(s, X0 + name_w + j * cw, BODY_Y0, cw, 32, col, size=T_SMALL, bold=True, color="muted", align="c", anchor="b")
    g = s.shapes.add_group_shape()
    for i, r in enumerate(rows):
        y = top + i * rh
        d.text(s, X0, y, name_w - 16, rh, r["name"], size=T_BODY, bold=True, anchor="m")
        for j, v in enumerate(r["values"]):
            t = (v - lo) / ((hi - lo) or 1)
            t = 1 - t if c.get("low_is_dark") else t
            k = min(4, int(t * 5))
            cell = _cell(d, g, X0 + name_w + j * cw, y, cw, rh, "accent")
            _shade(d, cell, k)
            d.text(g, 0, 0, cw, rh, _fmt(v, c.get("unit", "")), size=T_BODY, bold=k >= 3, color="FFFFFF" if k >= 3 else "ink",
                   align="c", anchor="m", shape=cell, fit=False)
    if c.get("scale_note"):
        d.text(s, X0, top + len(rows) * rh + 8, BODY_W, 20, c["scale_note"], size=T_SMALL, color="muted")


# ------------------------------------------------------------------ summary
@layout("text_points", "Key messages in full sentences", "Summary",
        "What are the main messages, written out in full?",
        "A pre-read page of two to six messages, each a bold sentence with the reasoning under it. The plain text slide of a consulting deck.",
        "The messages have numbers that prove them (use numbered_takeaways) or a visual structure exists (process, comparison, chart).",
        {"points": S("list", required=True, min_items=2, max_items=6, fields={"head": 90, "text": 230})},
        {"title": "Onboarding is slow because of how the work is ordered, not how much work there is",
         "lead": "Three findings from the timing study explain the six weeks; a fourth shows the fix works.",
         "points": [{"head": "Most of the six weeks is waiting, not work.", "text": "Across 120 cases, 31 of the 42 days passed with the file sitting in a queue between two teams. Hands-on effort was under 12 hours per supplier."},
                    {"head": "Each team asks the supplier separately.", "text": "Finance, quality and legal request overlapping documents by email, so a supplier sends the same file about three times."},
                    {"head": "Nobody owns the case from start to finish.", "text": "A stalled case is noticed only when the supplier complains, on average 15 days after it stopped moving."},
                    {"head": "Running the checks in parallel removes most of the wait.", "text": "In the pilot, 40 suppliers were onboarded in a median of 10 days with one form and one named owner."}],
         "source": "Process timing study and pilot tracker (placeholder data)"})
def text_points(d: Deck, s, c):
    d.header(s, c)
    pts = c["points"]
    ncol = 1 if len(pts) <= 3 else 2
    per = math.ceil(len(pts) / ncol)
    cw = (BODY_W - 48 * (ncol - 1)) / ncol
    rh = BODY_H / per
    for i, p in enumerate(pts):
        col, row = divmod(i, per)
        x, y = X0 + col * (cw + 48), BODY_Y0 + row * rh
        if row:
            d.line(s, x, y, x + cw, y)
        d.text(s, x, y + 16, cw, rh - 32, [[(p["head"], B)]] + ([[(p["text"], {"size": T_BODY})]] if p.get("text") else []),
               size=T_HEAD, gap=8, anchor="t" if p.get("text") else "m")


@layout("before_now", "Before and now, with what it delivered", "Summary",
        "What changed, and what did it deliver?",
        "A change told in two states with one to three results. The light form of one_page_case, and its presentation version.",
        "The reader needs how it was done and what is still open (use one_page_case), or the change has several aspects (use before_after).",
        {"before": S(required=True, max_chars=140), "now": S(required=True, max_chars=140),
         "results": S("list", min_items=1, max_items=3, fields={"label": 24, "value": 40})},
        {"title": "One intake form cut supplier onboarding from six weeks to ten days",
         "before": "Five teams each asked the supplier for documents, by email and in no fixed order.",
         "now": "The supplier fills one form. One owner routes it and chases anything missing.",
         "results": [{"label": "Time to onboard", "value": "42 days to 10 days"}, {"label": "Repeat requests", "value": "3.1 to 0.4 per supplier"}],
         "source": "Pilot tracker, Jan to Mar 2027 (placeholder data)"})
def before_now(d: Deck, s, c):
    d.header(s, c)
    res = c.get("results") or []
    rw = 336 if res else 0
    w = (BODY_W - (rw + 48 if rw else 0) - 48) / 2
    h = fit_h(0, 0.72)
    for i, (lab, key, fill, pill) in enumerate((("Before", "before", "panel", "muted"), ("Now", "now", "tint", "accent"))):
        x = X0 + i * (w + 48)
        d.box(s, x, BODY_Y0, w, h, fill=fill)
        d.pill(s, x + 24, BODY_Y0 + 24, lab, fill=pill)
        d.text(s, x + 24, BODY_Y0 + 72, w - 48, h - 96, c[key], size=T_HEAD)
    d.arrow(s, X0 + w + 8, BODY_Y0 + h / 2, X0 + w + 40, BODY_Y0 + h / 2, color="muted", w=1.5)
    if res:
        x = X1 - rw
        d.line(s, x - 24, BODY_Y0, x - 24, BODY_Y0 + h)
        rh = h / len(res)
        for i, r in enumerate(res):
            y = BODY_Y0 + i * rh
            if i:
                d.line(s, x, y, X1, y)
            d.text(s, x, y + 16, rw, rh - 32, [[(r["label"], MUTED)], [(r["value"], {"bold": True, "size": T_HEAD, "color": "accent" if i == 0 else "ink"})]],
                   size=T_BODY, anchor="m", gap=4)


# --------------------------------------------------------------- comparison
@layout("pros_cons", "For and against, with the verdict", "Comparison",
        "What speaks for it, what speaks against it, and where do we land?",
        "One proposal with two to four arguments on each side and a one-line verdict.",
        "Several options are compared (use option_cards) or the two sides share the same aspects (use before_after).",
        {"pros": S("card", required=True, fields={"heading": 28}, min_items=2, max_items=4, item_chars=90),
         "cons": S("card", required=True, fields={"heading": 28}, min_items=2, max_items=4, item_chars=90),
         "verdict": S(required=True, max_chars=110), "verdict_heading": S(max_chars=24)},
        {"title": "The case for rolling out now is stronger than the case for waiting for the portal",
         "pros": {"heading": "For rolling out now", "items": ["Ten-day onboarding is proven in two categories", "No new system or budget is needed", "Suppliers asked for it in 27 of 40 interviews"]},
         "cons": {"heading": "Against", "items": ["Documents are still uploaded to the ERP by hand", "Case owners need about 30% of their time", "The portal will replace the form in nine months"]},
         "verdict": "Roll out now: the manual upload costs two hours a week, far less than the wait.",
         "source": "Pilot review workshop (placeholder)"})
def pros_cons(d: Deck, s, c):
    d.header(s, c)
    vw = 304
    w = (BODY_W - vw - 2 * GAP) / 2
    need = max(d.bullets_need(c[k]["items"], w - 48) for k in ("pros", "cons")) + 88
    h = fit_h(need, 0.6)
    for i, key in enumerate(("pros", "cons")):
        x = X0 + i * (w + GAP)
        cy = d.card(s, x, BODY_Y0, w, h, c[key]["heading"], fill="card")
        d.bullets(s, x + 24, cy + 8, w - 48, BODY_Y0 + h - cy - 24, c[key]["items"], size=T_BODY)
    x = X1 - vw    # the verdict sits beside the arguments, where the eye ends, and carries the accent
    d.box(s, x, BODY_Y0, vw, h, fill="accent")
    d.text(s, x + 24, BODY_Y0 + 16, vw - 48, 24, c.get("verdict_heading") or "Where we land", size=T_BODY, color="FFFFFF")
    d.text(s, x + 24, BODY_Y0 + 56, vw - 48, h - 80, c["verdict"], size=T_HEAD, bold=True, color="FFFFFF")


# ------------------------------------------------------------------ process
@layout("issue_tree", "Issue tree: the question broken into parts", "Process",
        "How does the main question break down, and where is the answer?",
        "One question split into two to four branches, each with up to three sub-questions or findings. Also for hypothesis and decision trees.",
        "The branches are numbers that multiply or add up to a metric (use driver_tree).",
        {"question": S(required=True, max_chars=90),
         "branches": S("list", required=True, min_items=2, max_items=4, fields={"head": 60}, sub={"leaves": (3, 70)}),
         "highlight": S("int", note="1-based index of the branch that holds the answer")},
        {"title": "Of three possible causes of slow onboarding, only the order of work holds up",
         "question": "Why does it take six weeks to onboard a supplier?", "highlight": 2,
         "branches": [{"head": "Is there too much work?", "leaves": ["Hands-on effort is under 12 hours", "Effort is the same in fast and slow cases"]},
                      {"head": "Is the work badly ordered?", "leaves": ["31 of 42 days are queue time", "Teams start only when the last one ends", "Suppliers resend the same file three times"]},
                      {"head": "Are suppliers slow to respond?", "leaves": ["Median reply time is two days", "No difference by supplier size"]}],
         "source": "Process timing study (placeholder data)"})
def issue_tree(d: Deck, s, c):
    d.header(s, c)
    br = c["branches"]
    hi = int(c.get("highlight") or 0) - 1
    qw, bw = 256, 320
    bx = X0 + qw + 48
    lx = bx + bw + 48
    lw = X1 - lx
    big = getattr(d, "big_type", False)
    # The answers are words at the end of each line, not boxes: the tree is the picture, and a box round every
    # answer of a few words turns it into a wall of outlines. Only the question and the branches are drawn as blocks.
    lp = 40 if big else 32                                              # pitch of one answer line
    most = max([len(b.get("leaves") or []) for b in br] or [0])
    need = max(72, most * lp) + 24                                      # one branch with its answers
    pitch = min(int((BODY_H + GAP) / len(br)) // 8 * 8, max(96, need // 8 * 8 + (8 if need % 8 else 0)))
    height = pitch * (len(br) - 1) + max(72, most * lp)
    from library import centred_top
    top = centred_top(height)
    mids = [top + max(72, most * lp) / 2 + i * pitch for i in range(len(br))]
    centre = (mids[0] + mids[-1]) / 2
    d.tbox(s, X0, centre - 72, qw, 144, c["question"], fill="panel", line=None, size=T_HEAD, bold=True, pad=20)
    spine = X0 + qw + 24
    d.line(s, X0 + qw, centre, spine, centre, color="muted")
    d.line(s, spine, mids[0], spine, mids[-1], color="muted")
    for i, b in enumerate(br):
        on = i == hi
        d.line(s, spine, mids[i], bx, mids[i], color="muted")
        d.tbox(s, bx, mids[i] - 36, bw, 72, b["head"], fill="tint" if on else "card", line="accent" if on else "line",
               size=T_BODY, bold=True, pad=16)
        leaves = b.get("leaves") or []
        if not leaves:
            continue
        lh = min(lp, (pitch - 8) / len(leaves))
        ly0 = mids[i] - lh * len(leaves) / 2
        d.line(s, bx + bw, mids[i], bx + bw + 24, mids[i], color="muted")
        if len(leaves) > 1:
            d.line(s, bx + bw + 24, ly0 + lh / 2, bx + bw + 24, ly0 + (len(leaves) - 1) * lh + lh / 2, color="muted")
        for j, leaf in enumerate(leaves):
            ly = ly0 + j * lh
            d.line(s, bx + bw + 24, ly + lh / 2, lx - 8, ly + lh / 2, color="muted")
            d.text(s, lx, ly, lw, lh, leaf, size=T_SMALL, color="ink", anchor="m")


@layout("cycle_loop", "Cycle: steps that repeat", "Process",
        "What repeats, and what keeps it going?",
        "Three to six steps that feed back into the first: review cycles, flywheels, continuous improvement.",
        "The process has a start and an end (use chevron_flow).",
        {"steps": S("list", required=True, min_items=3, max_items=6, fields={"name": 24, "text": 60}),
         "centre": S(max_chars=44, note="What the loop produces")},
        {"title": "A weekly loop keeps every open case moving without anyone chasing by email",
         "centre": "No case waits unseen for more than a week",
         "steps": [{"name": "List open cases", "text": "Every Monday, sorted by days open"},
                   {"name": "Name the blocker", "text": "One line per case over 15 days"},
                   {"name": "Assign one owner", "text": "A person, not a team"},
                   {"name": "Clear or escalate", "text": "By Friday, or it goes to the category head"}],
         "source": "Pilot operating notes (placeholder)"})
def cycle_loop(d: Deck, s, c):
    d.header(s, c)
    steps = c["steps"]
    n = len(steps)
    cx, cy = X0 + BODY_W / 2, BODY_Y0 + BODY_H / 2
    bw, bh = 296, 96
    rx, ry = (BODY_W - bw) / 2, (BODY_H - bh) / 2
    pos = [(cx + rx * math.sin(2 * math.pi * i / n), cy - ry * math.cos(2 * math.pi * i / n)) for i in range(n)]
    for i, (st, (px, py)) in enumerate(zip(steps, pos)):
        d.box(s, px - bw / 2, py - bh / 2, bw, bh, fill="card", line="line")
        d.circle(s, px - bw / 2 + 32, py, 16, i + 1, fill="chip", color="ink")
        d.text(s, px - bw / 2 + 60, py - bh / 2 + 8, bw - 76, bh - 16,
               [[(st["name"], B)]] + ([[(st["text"], {**MUTED, "size": T_SMALL})]] if st.get("text") else []), size=T_BODY, anchor="m", gap=2)
    for i in range(n):   # each arrow runs from the edge of one box to the edge of the next
        (x1, y1), (x2, y2) = pos[i], pos[(i + 1) % n]
        a = _clip(x1, y1, x2, y2, bw / 2 + 8, bh / 2 + 8)
        b = _clip(x2, y2, x1, y1, bw / 2 + 8, bh / 2 + 8)
        d.arrow(s, a[0], a[1], b[0], b[1], color="muted", w=1.5)
    if c.get("centre"):
        d.text(s, cx - 152, cy - 40, 304, 80, c["centre"], size=T_HEAD, bold=True, color="accent", align="c", anchor="m")


@layout("maturity_stairs", "Maturity steps: where we are and where we aim", "Process",
        "What level are we at today, and what does the next level take?",
        "Three to five levels that build on each other, with today's level and the target marked.",
        "The stages are a plan with dates (use roadmap).",
        {"levels": S("list", required=True, min_items=3, max_items=5, fields={"name": 22, "text": 80}),
         "current": S("int", required=True, note="1-based index of today's level"),
         "target": S("int", note="1-based index of the level aimed for")},
        {"title": "Supplier onboarding is at level two of four; the pilot shows level three is within reach this year",
         "current": 2, "target": 3,
         "levels": [{"name": "Ad hoc", "text": "Each team asks by email in its own order"},
                    {"name": "Defined", "text": "Steps are written down; requests still come one by one"},
                    {"name": "Coordinated", "text": "One form, one owner, checks in parallel"},
                    {"name": "Self-service", "text": "Supplier portal linked to the ERP"}],
         "source": "Assessment workshop (placeholder)"})
def maturity_stairs(d: Deck, s, c):
    d.header(s, c)
    lv = c["levels"]
    n, cur, tgt = len(lv), int(c["current"]) - 1, int(c.get("target") or 0) - 1
    w = (BODY_W - GAP * (n - 1)) / n
    top, low = BODY_Y0 + 32, 184
    rise = (BODY_Y1 - top - low) / (n - 1)
    for i, level in enumerate(lv):
        x = X0 + i * (w + GAP)
        h = low + i * rise
        y = BODY_Y1 - h
        fill = "accent" if i == tgt else ("tint" if i == cur else "panel")
        ink = "FFFFFF" if i == tgt else "ink"
        d.box(s, x, y, w, h, fill=fill)
        if i in (cur, tgt):
            d.pill(s, x + 20, y - 32, "Today" if i == cur else "Target", fill="muted" if i == cur else "accent")
        d.text(s, x + 20, y + 20, w - 40, 26, [[(f"{i + 1}  ", {"color": ink}), (level["name"], {})]], size=T_HEAD, bold=True, color=ink)
        if level.get("text"):
            d.text(s, x + 20, y + 56, w - 40, h - 72, level["text"], size=T_BODY, color=ink)


@layout("pyramid", "Pyramid: levels that rest on each other", "Process",
        "What rests on what?",
        "Three to five levels where each depends on the one below: needs, capabilities, a strategy from vision down to actions.",
        "The levels are steps in time (use chevron_flow) or stages of maturity (use maturity_stairs).",
        {"levels": S("list", required=True, min_items=3, max_items=5, fields={"name": 22, "text": 110}, note="Top level first"),
         "highlight": S("int", note="1-based index of the level the title is about")},
        {"title": "Faster onboarding rests on one named owner per case",
         "highlight": 3,
         "levels": [{"name": "Ten-day onboarding", "text": "The result the supplier sees"},
                    {"name": "Parallel checks", "text": "Finance, quality and legal work from the same file at the same time"},
                    {"name": "One named owner", "text": "A person who routes the case and chases what is missing"}],
         "source": "Pilot design (placeholder)"})
def pyramid(d: Deck, s, c):
    d.header(s, c)
    lv = c["levels"]
    n, hi = len(lv), int(c.get("highlight") or 0) - 1
    pw = 496
    lh = (BODY_H - 8 * (n - 1)) / n
    cx = X0 + pw / 2
    for i, level in enumerate(lv):
        y = BODY_Y0 + i * (lh + 8)
        wb, wt = pw * (i + 1) / n, pw * i / n
        on = i == hi
        sh = d.box(s, cx - wb / 2, y, wb, lh, fill="accent" if on else "panel", shape=MSO_SHAPE.TRAPEZOID)
        sh.adjustments[0] = ((wb - wt) / 2) / min(wb, lh)
        if i:
            iw = (wb + wt) / 2 - 32
            d.text(s, cx - iw / 2, y, iw, lh, level["name"], size=T_BODY, bold=True, color="FFFFFF" if on else "ink",
                   align="c", anchor="m", snap_grid=False)
        tx = X0 + pw + 40
        d.line(s, cx + (wb + wt) / 4 + 8, y + lh / 2, tx - 12, y + lh / 2, color="line")
        d.text(s, tx, y, X1 - tx, lh, [[(level["name"], {"bold": True, "color": "accent" if on else "ink"})]]
               + ([[(level["text"], MUTED)]] if level.get("text") else []), size=T_BODY, anchor="m", gap=4)


# ----------------------------------------------------------------- evidence
@layout("quote_wall", "Several voices side by side", "Evidence",
        "What do different people say about it?",
        "Two to four real quotes from different people or groups that together show a pattern.",
        "You have one quote (use quote_evidence) or no real quotes. Never write a quote yourself.",
        {"quotes": S("list", required=True, min_items=2, max_items=4, fields={"quote": 170, "who": 60})},
        {"title": "Suppliers of every size describe the same problem in their own words",
         "quotes": [{"quote": "[Placeholder quote. Replace with a real one from the interview notes.]", "who": "Small supplier, packaging (placeholder)"},
                    {"quote": "[Placeholder quote. Replace with a real one from the interview notes.]", "who": "Mid-size supplier, logistics (placeholder)"},
                    {"quote": "[Placeholder quote. Replace with a real one from the interview notes.]", "who": "Large supplier, raw materials (placeholder)"}],
         "lead": "27 of 40 suppliers named repeat requests as their main frustration.",
         "source": "Supplier interviews (placeholder)"})
def quote_wall(d: Deck, s, c):
    d.header(s, c)
    qs = c["quotes"]
    h = fit_h(0, 0.72)
    w = (BODY_W - GAP * (len(qs) - 1)) / len(qs)
    for i, q in enumerate(qs):
        x = X0 + i * (w + GAP)
        d.box(s, x, BODY_Y0, w, h, fill="panel")
        d.text(s, x + 24, BODY_Y0 + 16, 60, 56, "\u201C", size=48, color="muted", bold=True, fit=False)
        d.text(s, x + 24, BODY_Y0 + 80, w - 48, h - 176, q["quote"], size=T_HEAD)
        d.line(s, x + 24, BODY_Y0 + h - 80, x + 72, BODY_Y0 + h - 80, color="muted", w=1.5)
        d.text(s, x + 24, BODY_Y0 + h - 68, w - 48, 48, q["who"], size=T_SMALL, color="muted")
