"""Seven more layouts: the types the coverage check still listed as missing.

Column-plus-line chart, histogram, valuation ranges, flow between two sides
(Sankey), Venn, a tile map and a team slide. See
references/consulting-layout-coverage.md. Each is drawn with the kit, as native
shapes or native charts, with colours linked to the PowerPoint theme.
"""
from __future__ import annotations

import copy
import math
import statistics
from pathlib import Path

from lxml import etree
from pptx.chart.data import CategoryChartData
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION, XL_TICK_LABEL_POSITION, XL_TICK_MARK
from pptx.enum.shapes import MSO_SHAPE
from pptx.oxml.ns import qn
from pptx.util import Pt

from kit import gx, gy, BODY_H, BODY_W, BODY_Y0, BODY_Y1, T_BODY, T_HEAD, T_SMALL, X0, X1, Deck, fit_h
from library import B, S, layout
from library_more import GAP, MUTED, _cell, _fmt, _shade, _spaced

C_NS = "http://schemas.openxmlformats.org/drawingml/2006/chart"
A_NS = "http://schemas.openxmlformats.org/drawingml/2006/main"
DARK = ("card", -0.46)   # the darkest neutral step, for parts that are context


def _present(d: Deck) -> bool:
    return getattr(d, "mode", "read") == "present"


def _chart_size(d: Deck) -> float:
    """Label size inside a native chart: 16 pt when the slide is projected."""
    return 16 if _present(d) else T_SMALL


def _alpha(shape, percent: int):
    """Make a shape's fill see-through, keeping the colour linked to the theme."""
    el = etree.SubElement(shape.fill.fore_color._color._xClr, qn("a:alpha"))
    el.set("val", str(percent * 1000))


def _number_format(values, unit="") -> str:
    whole = all(float(v).is_integer() for v in values)
    return ("#,##0" if whole else "#,##0.0") + (f'"{_spaced(unit)}"' if unit else "")


def _same_length(c, a, b):
    if len(c[a]) != len(c[b]):
        raise ValueError(f"{c['layout']}: '{a}' has {len(c[a])} entries and '{b}' has {len(c[b])}; they must match.")


def _c(tag, parent=None, **attrs):
    el = etree.Element(f"{{{C_NS}}}{tag}") if parent is None else etree.SubElement(parent, f"{{{C_NS}}}{tag}")
    for k, v in attrs.items():
        el.set(k, str(v))
    return el


def _scheme_fill(parent, name, lum=None):
    """A theme-linked solid fill inside chart XML (the kit's paint works on shapes only)."""
    fill = etree.SubElement(parent, f"{{{A_NS}}}solidFill")
    clr = etree.SubElement(fill, f"{{{A_NS}}}schemeClr")
    clr.set("val", name)
    if lum:
        etree.SubElement(clr, f"{{{A_NS}}}lumMod").set("val", str(lum))
    return fill


# ------------------------------------------------------------------ numbers
@layout("column_line", "Columns with a line: a size and a rate together", "Numbers",
        "How did a rate move while the size behind it changed?",
        "One measure of size (columns) and one rate or ratio (line) over the same three to twelve periods or categories.",
        "Both series share one unit (use grouped_column or line_chart), or there are more than two series.",
        {"categories": S("strings", required=True, min_items=3, max_items=12, item_chars=10),
         "columns": S("numbers", required=True, note="The size, one number per category"),
         "line": S("numbers", required=True, note="The rate, one number per category"),
         "column_label": S(required=True, max_chars=36), "line_label": S(required=True, max_chars=36),
         "column_unit": S(max_chars=6), "line_unit": S(max_chars=6),
         "highlight": S(max_chars=8, note="'line' (default) or 'columns': the series that proves the title")},
        {"title": "Margin fell four points while revenue kept growing",
         "categories": ["2021", "2022", "2023", "2024", "2025", "2026"],
         "columns": [310, 342, 371, 398, 431, 466], "line": [18.2, 18.0, 17.1, 16.3, 15.0, 14.1],
         "column_label": "Revenue, m", "line_label": "Operating margin", "line_unit": "%",
         "source": "Management accounts (placeholder data)"})
def column_line(d: Deck, s, c):
    """Two measures with different units, each on its own hidden scale and
    labelled directly: the line floats above the columns, so no value axis and
    no legend are needed and nobody reads one series against the other's scale."""
    d.header(s, c)
    _same_length(c, "categories", "columns")
    _same_length(c, "categories", "line")
    cols, line = c["columns"], c["line"]
    line_on = c.get("highlight", "line") != "columns"
    small = _chart_size(d)
    d.text(s, X0, BODY_Y0, BODY_W, 24,
           [[(c["line_label"] + " (line)", {"bold": line_on, "color": "accent" if line_on else "muted"}), ("      ", {}),
             (c["column_label"] + " (columns)", {"bold": not line_on, "color": "muted" if line_on else "accent"})]], size=T_SMALL)
    cd = CategoryChartData()
    cd.categories = c["categories"]
    cd.add_series(c["column_label"], cols)
    cd.add_series(c["line_label"], line)
    top = BODY_Y0 + 32
    ch = s.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, d.E(X0), d.E(top), d.E(BODY_W), d.E(BODY_Y1 - top), cd).chart
    ch.has_legend = ch.has_title = False
    ch.font.name, ch.font.size = "+mn-lt", Pt(small)
    d.paint(ch.font.color, "ink")
    va, ca = ch.value_axis, ch.category_axis
    va.visible = False
    va.has_major_gridlines = False
    va.minimum_scale, va.maximum_scale = 0, max(cols) * 1.8      # columns fill the lower half
    d.paint(ca.format.line.color, "line")
    ca.major_tick_mark = XL_TICK_MARK.NONE
    ca.tick_label_position = XL_TICK_LABEL_POSITION.LOW
    plot = ch.plots[0]
    plot.gap_width = 70
    bar = plot._element
    col_ser, line_ser = bar.findall(qn("c:ser"))
    bar.remove(line_ser)
    plot.has_data_labels = True
    dl = plot.data_labels
    dl.number_format, dl.number_format_is_linked = _number_format(cols, c.get("column_unit", "")), False
    dl.position = XL_LABEL_POSITION.OUTSIDE_END
    dl.font.size = Pt(small)
    d.paint(dl.font.color, "muted" if line_on else "ink")
    ser = plot.series[0]
    ser.format.fill.solid()
    d.paint(ser.format.fill.fore_color, "grey" if line_on else "accent")

    # The second series becomes a line on a hidden scale of its own.
    inv = line_ser.find(qn("c:invertIfNegative"))
    if inv is not None:
        line_ser.remove(inv)
    name, lum = ("accent1", None) if line_on else ("bg1", 65000)
    sp = _c("spPr")
    ln = etree.SubElement(sp, f"{{{A_NS}}}ln")
    ln.set("w", str(Pt(2.5)))
    ln.set("cap", "rnd")
    _scheme_fill(ln, name, lum)
    etree.SubElement(ln, f"{{{A_NS}}}round")
    marker = _c("marker")
    _c("symbol", marker, val="circle")
    _c("size", marker, val=7)
    msp = _c("spPr", marker)
    _scheme_fill(msp, name, lum)
    _scheme_fill(etree.SubElement(msp, f"{{{A_NS}}}ln"), name, lum)
    labels = _c("dLbls")
    _c("numFmt", labels, formatCode=_number_format(line, c.get("line_unit", "")), sourceLinked=0)
    _c("spPr", labels).append(etree.Element(f"{{{A_NS}}}noFill"))
    tx = _c("txPr", labels)
    etree.SubElement(tx, f"{{{A_NS}}}bodyPr")
    etree.SubElement(tx, f"{{{A_NS}}}lstStyle")
    rpr = etree.SubElement(etree.SubElement(etree.SubElement(tx, f"{{{A_NS}}}p"), f"{{{A_NS}}}pPr"), f"{{{A_NS}}}defRPr")
    rpr.set("sz", str(int(small * 100)))
    rpr.set("b", "1" if line_on else "0")
    _scheme_fill(rpr, "accent1" if line_on else "tx2")
    _c("dLblPos", labels, val="t")
    for k in ("showLegendKey", "showVal", "showCatName", "showSerName", "showPercent", "showBubbleSize"):
        _c(k, labels, val=1 if k == "showVal" else 0)
    line_ser.find(qn("c:tx")).addnext(sp)
    sp.addnext(marker)
    marker.addnext(labels)
    _c("smooth", line_ser, val=0)
    lc = _c("lineChart")
    _c("grouping", lc, val="standard")
    _c("varyColors", lc, val=0)
    lc.append(line_ser)
    _c("marker", lc, val=1)
    _c("axId", lc, val=50010)
    _c("axId", lc, val=50020)
    bar.addnext(lc)
    lo, hi = min(line), max(line)
    r = (hi - lo) or abs(hi) * 0.1 or 1
    plot_area = bar.getparent()
    cat2 = _c("catAx")
    _c("axId", cat2, val=50010)
    _c("orientation", _c("scaling", cat2), val="minMax")
    _c("delete", cat2, val=1)
    _c("axPos", cat2, val="b")
    _c("majorTickMark", cat2, val="none")
    _c("minorTickMark", cat2, val="none")
    _c("tickLblPos", cat2, val="none")
    _c("crossAx", cat2, val=50020)
    _c("crosses", cat2, val="autoZero")
    val2 = _c("valAx")
    _c("axId", val2, val=50020)
    sc = _c("scaling", val2)
    _c("orientation", sc, val="minMax")
    _c("max", sc, val=hi + 0.45 * r)         # the line runs in the upper third, clear of the column labels
    _c("min", sc, val=lo - 2.6 * r)
    _c("delete", val2, val=0)                # kept, but without labels or line: some programs ignore a deleted second scale
    _c("axPos", val2, val="r")
    _c("numFmt", val2, formatCode="General", sourceLinked=0)
    _c("majorTickMark", val2, val="none")
    _c("minorTickMark", val2, val="none")
    _c("tickLblPos", val2, val="none")
    etree.SubElement(etree.SubElement(_c("spPr", val2), f"{{{A_NS}}}ln"), f"{{{A_NS}}}noFill")
    _c("crossAx", val2, val=50010)
    _c("crosses", val2, val="max")
    last_axis = plot_area.findall(qn("c:valAx"))[-1]
    last_axis.addnext(cat2)
    cat2.addnext(val2)


@layout("histogram", "Histogram: how the cases are spread", "Numbers",
        "How are the cases spread, and how many sit in the part that matters?",
        "One measure for many cases (20 or more), given as raw values or as counts per band; the title names a band or a tail.",
        "Fewer than six bands with names (use chart_callout), or a trend over time (use line_chart).",
        {"values": S("numbers", note="Raw values, one per case. Give these with bin_width, or give bins instead"),
         "bin_width": S("number"), "bin_start": S("number"),
         "bins": S("list", max_items=16, fields={"label": 10}, note="Each: label, count. Use when the counts are already known"),
         "highlight_from": S("number", note="With values: bands from this value up are marked"),
         "highlight_to": S("number"), "highlight": S("strings", max_items=8, item_chars=10, note="With bins: labels of the marked bands"),
         "highlight_label": S(required=True, max_chars=60, note="What the marked share is, such as 'of cases took over 40 days'"),
         "x_label": S(required=True, max_chars=40), "unit": S(max_chars=12, note="For the median, such as ' days'"),
         "insight": S(max_chars=110, note="One sentence on what the spread means")},
        {"title": "One case in four takes more than 40 days to onboard",
         "values": [12, 14, 15, 17, 18, 19, 21, 22, 22, 23, 24, 25, 26, 26, 27, 28, 28, 29, 30, 31, 31, 32, 33, 33, 34, 35, 36, 37, 38, 39,
                    41, 42, 44, 46, 48, 51, 53, 57, 62, 68],
         "bin_width": 10, "bin_start": 10, "highlight_from": 40, "highlight_label": "of cases took more than 40 days",
         "x_label": "Days from first request to first order", "unit": " days",
         "insight": "The slow cases are spread across all five teams, not held by one.",
         "source": "Process timing study, 40 cases (placeholder data)"})
def histogram(d: Deck, s, c):
    d.header(s, c)
    med = None
    if c.get("values"):
        vals, bw = c["values"], c.get("bin_width")
        if not bw:
            raise ValueError("histogram: 'values' needs 'bin_width'.")
        start = c.get("bin_start", math.floor(min(vals) / bw) * bw)
        n_bins = max(1, math.floor((max(vals) - start) / bw) + 1)
        if n_bins > 16:
            raise ValueError(f"histogram: {n_bins} bands; widen bin_width so there are at most 16.")
        counts = [0] * n_bins
        for v in vals:
            counts[min(n_bins - 1, max(0, int((v - start) // bw)))] += 1
        labels = [f"{_fmt(start + i * bw)} to {_fmt(start + (i + 1) * bw)}" for i in range(n_bins)]
        a, b = c.get("highlight_from", math.inf), c.get("highlight_to", math.inf)
        on = [a <= start + i * bw < b for i in range(n_bins)]
        med = statistics.median(vals)
    elif c.get("bins"):
        labels, counts = [x["label"] for x in c["bins"]], [x["count"] for x in c["bins"]]
        on = [x in (c.get("highlight") or []) for x in labels]
    else:
        raise ValueError("histogram: give 'values' with 'bin_width', or 'bins'.")
    total = sum(counts)
    share = round(100 * sum(n for n, k in zip(counts, on) if k) / total) if total else 0
    side = 304
    w = BODY_W - side - GAP
    ch = d.bar_chart(s, X0, BODY_Y0, w, BODY_H, labels, counts, highlight=-1, horizontal=False)
    ch.plots[0].gap_width = 8          # bands touch: the measure is continuous
    ser = ch.plots[0].series[0]
    for i, k in enumerate(on):
        d.paint(ser.points[i].format.fill.fore_color, "accent" if k else "grey")
    ca = ch.category_axis
    ca.has_title = True
    ca.axis_title.text_frame.text = c["x_label"]
    run = ca.axis_title.text_frame.paragraphs[0].runs[0]
    run.font.size, run.font.bold = ch.plots[0].data_labels.font.size, False
    d.paint(run.font.color, "muted")
    x = X1 - side
    d.box(s, x, BODY_Y0, side, BODY_H, fill="tint")
    d.text(s, x + 24, BODY_Y0 + 24, side - 48, 120, f"{share}%", size=96, color="accent", bold=True, fit=False)
    d.text(s, x + 24, BODY_Y0 + 176, side - 48, 72, c["highlight_label"], size=T_HEAD, bold=True)
    facts = [f"{total:,} cases in all"] + ([f"Median {_fmt(med, c.get('unit', ''))}"] if med is not None else [])
    d.line(s, x + 24, BODY_Y0 + 272, x + 72, BODY_Y0 + 272, color="accent", w=1.5)
    d.text(s, x + 24, BODY_Y0 + 288, side - 48, 64, [[(f, MUTED)] for f in facts], size=T_BODY, gap=4)
    if c.get("insight"):
        d.text(s, x + 24, BODY_Y0 + 376, side - 48, BODY_H - 400, c["insight"], size=T_BODY)


@layout("range_bars", "Range bars: where the methods put the value", "Numbers",
        "Where do the different methods put the value, and where does our figure sit against them?",
        "Three to seven methods or sources, each giving a low and a high value, and one figure to compare them with (an offer, a budget, a target).",
        "Each range is the swing of one assumption around a base (use tornado), or there is one value per item (use chart_callout).",
        {"rows": S("list", required=True, min_items=3, max_items=7, fields={"name": 34, "note": 40},
                   note="Each: name, low, high, optional note such as the multiple used"),
         "marker": S("number", note="The figure the ranges are compared with"), "marker_label": S(max_chars=36),
         "highlight": S(max_chars=34, note="Name of the row that proves the title"), "unit": S(max_chars=10)},
        {"title": "The offer sits inside every valuation range except the asset-based one",
         "unit": " m", "marker": 480, "marker_label": "Offer: 480 m", "highlight": "Net asset value",
         "rows": [{"name": "Discounted cash flow", "note": "9% to 11% discount rate", "low": 430, "high": 560},
                  {"name": "Trading multiples", "note": "7x to 9x operating profit", "low": 410, "high": 530},
                  {"name": "Past transactions", "note": "Six deals since 2022", "low": 450, "high": 590},
                  {"name": "52-week share price", "note": "Low to high", "low": 380, "high": 505},
                  {"name": "Net asset value", "note": "Book value, adjusted", "low": 300, "high": 420}],
         "source": "Valuation model (placeholder data)"})
def range_bars(d: Deck, s, c):
    d.header(s, c)
    rows, unit, mark = c["rows"], c.get("unit", ""), c.get("marker")
    name_w = 320
    x0, w = X0 + name_w + GAP, BODY_W - name_w - GAP
    ends = [v for r in rows for v in (r["low"], r["high"])] + ([mark] if mark is not None else [])
    lo, hi = min(ends), max(ends)
    pad = 80                                    # room for the value labels at both ends
    px = lambda v: x0 + pad + (w - 2 * pad) * (v - lo) / ((hi - lo) or 1)  # noqa: E731
    top = BODY_Y0 + 40
    step = min(88, (BODY_Y1 - top) / len(rows))
    bar_h = min(40, step - 24)
    for i, r in enumerate(rows):
        y = top + i * step
        on = r["name"] == c.get("highlight")
        d.text(s, X0, y, name_w, step - 16, [[(r["name"], B)]] + ([[(r["note"], MUTED)]] if r.get("note") else []),
               size=T_BODY, anchor="m", gap=2)
        a, b = sorted((px(r["low"]), px(r["high"])))
        by = y + (step - 16 - bar_h) / 2
        d.box(s, a, by, max(b - a, 2), bar_h, fill="accent" if on else "grey", radius=0)
        left, right = sorted((r["low"], r["high"]))
        d.text(s, a - pad, y, pad - 8, step - 16, _fmt(left, unit), size=T_SMALL, align="r", anchor="m", fit=False)
        d.text(s, b + 8, y, pad - 8, step - 16, _fmt(right, unit), size=T_SMALL, anchor="m", fit=False)
    if mark is not None:
        mx = px(mark)
        d.text(s, mx - 160, BODY_Y0, 320, 24, c.get("marker_label") or _fmt(mark, unit), size=T_SMALL, bold=True, align="c", fit=False)
        d.line(s, mx, top - 8, mx, top + len(rows) * step - 8, color="ink", w=1.5)


def _band(d: Deck, g, x1, top1, bot1, x2, top2, bot2):
    """One flow: a band that leaves the left side between top1 and bot1 and
    arrives on the right between top2 and bot2, along an S-shaped path."""
    n = 24
    ease = lambda t: t * t * (3 - 2 * t)  # noqa: E731
    upper = [(x1 + (x2 - x1) * i / n, top1 + (top2 - top1) * ease(i / n)) for i in range(n + 1)]
    lower = [(x1 + (x2 - x1) * i / n, bot1 + (bot2 - bot1) * ease(i / n)) for i in range(n, -1, -1)]
    pts = [(int(d.E(x)), int(d.E(y))) for x, y in upper + lower]
    fb = g.shapes.build_freeform(pts[0][0], pts[0][1])
    fb.add_line_segments(pts[1:], close=True)
    sh = fb.convert_to_shape()
    sh.fill.solid()
    sh.line.fill.background()
    d._flat(sh)
    return sh


@layout("flow_bands", "Flow between two sides (Sankey)", "Numbers",
        "Where does each part go, and which flow is the large one?",
        "A total that splits from two to five sources into two to five destinations, with a value for each flow.",
        "There is one path with losses (use funnel) or more than two levels (use diagram).",
        {"flows": S("list", required=True, min_items=2, max_items=12, fields={"from": 22, "to": 22},
                    note="Each: from, to, value. Sides are listed in the order they first appear"),
         "highlight": S(max_chars=22, note="A source or destination: its flows are marked"),
         "left_label": S(max_chars=30), "right_label": S(max_chars=30), "unit": S(max_chars=10)},
        {"title": "Two thirds of late cases end with the legal team",
         "left_label": "Late cases by category", "right_label": "Team holding the case", "highlight": "Legal",
         "flows": [{"from": "Packaging", "to": "Legal", "value": 34}, {"from": "Packaging", "to": "Quality", "value": 8},
                   {"from": "Raw materials", "to": "Legal", "value": 14}, {"from": "Raw materials", "to": "Finance", "value": 9},
                   {"from": "Logistics", "to": "Legal", "value": 6}, {"from": "Logistics", "to": "Quality", "value": 7},
                   {"from": "Logistics", "to": "Finance", "value": 4}],
         "source": "Process timing study, 82 late cases (placeholder data)"})
def flow_bands(d: Deck, s, c):
    d.header(s, c)
    flows, unit, hi = c["flows"], c.get("unit", ""), c.get("highlight")
    left, right = list(dict.fromkeys(f["from"] for f in flows)), list(dict.fromkeys(f["to"] for f in flows))
    if len(left) > 5 or len(right) > 5:
        raise ValueError("flow_bands: at most five sources and five destinations.")
    total = sum(f["value"] for f in flows)
    label_w, node_w, ngap = 216, 16, 16
    top = BODY_Y0 + (40 if c.get("left_label") or c.get("right_label") else 0)
    k = (BODY_Y1 - top - ngap * (max(len(left), len(right)) - 1)) / total
    xl, xr = X0 + label_w + GAP, X1 - label_w - GAP - node_w
    if c.get("left_label"):
        d.text(s, X0, BODY_Y0, BODY_W / 2 - 8, 24, c["left_label"], size=T_SMALL, color="muted", fit=False)
    if c.get("right_label"):
        d.text(s, X0 + BODY_W / 2 + 8, BODY_Y0, BODY_W / 2 - 8, 24, c["right_label"], size=T_SMALL, color="muted", align="r", fit=False)
    g = s.shapes.add_group_shape()   # one drawn chart

    def place(names, key):
        pos, y = {}, top
        for n in names:
            h = k * sum(f["value"] for f in flows if f[key] == n)
            pos[n] = [y, h, y]       # top, height, next free position for a band
            y += h + ngap
        return pos
    lp, rp = place(left, "from"), place(right, "to")
    for f in sorted(flows, key=lambda f: (left.index(f["from"]), right.index(f["to"]))):
        h = k * f["value"]
        a, b = lp[f["from"]], rp[f["to"]]
        on = hi in (f["from"], f["to"])
        band = _band(d, g, xl + node_w, a[2], a[2] + h, xr, b[2], b[2] + h)
        d.paint(band.fill.fore_color, "accent" if on else "grey")
        _alpha(band, 62 if on else 40)
        a[2] += h
        b[2] += h
    for names, pos, x, key in ((left, lp, xl, "from"), (right, rp, xr, "to")):
        for n in names:
            y, h, _ = pos[n]
            on = n == hi
            _cell(d, g, x, y, node_w, h, "accent" if on else DARK)
            value = sum(f["value"] for f in flows if f[key] == n)
            paras = [[(n, {"bold": True, "color": "accent" if on else "ink"})], [(_fmt(value, unit), MUTED)]]
            tall = h >= (56 if _present(d) else 40)
            if not tall:      # a thin node keeps name and value on one line
                paras = [[(n, {"bold": True, "color": "accent" if on else "ink"}), (f"  {_fmt(value, unit)}", MUTED)]]
            lx = X0 if key == "from" else x + node_w + GAP
            d.text(s, lx, y + h / 2 - 28, label_w, 56, paras, size=T_BODY, align="r" if key == "from" else "l", anchor="m",
                   fit=False, snap_grid=False)


# ------------------------------------------------------------------ concept
@layout("venn", "Venn: what two or three things share", "Process",
        "What do these two or three things have in common, and why does the overlap matter?",
        "Two or three groups, skills or conditions where the point is what lies in all of them.",
        "The parts do not overlap (use three_pillars) or the overlap has a measured size (use share_bars).",
        {"circles": S("list", required=True, min_items=2, max_items=3, fields={"head": 18, "text": 110}),
         "overlap": S(required=True, max_chars=16, note="Two or three words for the middle"),
         "overlap_head": S(required=True, max_chars=50), "overlap_text": S(max_chars=150)},
        {"title": "Only suppliers that are fast, certified and local can cover a rush order",
         "circles": [{"head": "Fast", "text": "Deliver within five days of an order. 62 suppliers do today."},
                     {"head": "Certified", "text": "Hold a valid quality certificate. 48 suppliers do today."},
                     {"head": "Local", "text": "Ship from within the region, so no customs wait. 35 suppliers."}],
         "overlap": "11 suppliers", "overlap_head": "Eleven suppliers meet all three",
         "overlap_text": "They are the only ones that can cover a rush order, and nine of them are in one category.",
         "source": "Supplier register 2026 (placeholder data)"})
def venn(d: Deck, s, c):
    d.header(s, c)
    cs = c["circles"]
    area = 600
    cx, cy = X0 + area / 2, BODY_Y0 + BODY_H / 2
    if len(cs) == 2:
        r, dist = 196, 232
        centres = [(cx - dist / 2, cy), (cx + dist / 2, cy)]
        heads = [(cx - dist / 2 - 84, cy), (cx + dist / 2 + 84, cy)]
        mid = (cx, cy)
    else:
        r, dist = 152, 176
        up, down = 48, 104          # an even-sided triangle of centres, on the 8 px grid
        cy = BODY_Y0 + r + 8 * round((BODY_H - 2 * r - up - down) / 16) + up
        centres = [(cx - dist / 2, cy - up), (cx + dist / 2, cy - up), (cx, cy + down)]
        heads = [(cx - dist / 2 - 60, cy - up - 56), (cx + dist / 2 + 60, cy - up - 56), (cx, cy + down + 72)]
        mid = (cx, cy)
    for x, y in centres:
        o = d.box(s, x - r, y - r, 2 * r, 2 * r, fill="grey", line="card", shape=MSO_SHAPE.OVAL, lw=1.5)
        _alpha(o, 34)
    for (x, y), it in zip(heads, cs):
        d.text(s, x - 76, y - 16, 152, 32, it["head"], size=T_HEAD, bold=True, align="c", anchor="m", fit=False, snap_grid=False)
    mr = 64 if len(cs) == 2 else 56
    d.circle(s, mid[0], mid[1], mr, fill="accent")
    d.text(s, mid[0] - mr + 4, mid[1] - mr, 2 * mr - 8, 2 * mr, c["overlap"], size=T_BODY, bold=True, color="FFFFFF", align="c",
           anchor="m", snap_grid=False)
    x, w = X0 + area + 24, BODY_W - area - 24
    has_text = any(it.get("text") for it in cs)
    oh = 168 if has_text else BODY_H
    d.box(s, x, BODY_Y0, w, oh, fill="tint")
    d.text(s, x + 24, BODY_Y0 + 24, w - 48, oh - 48,
           [[(c["overlap_head"], {"bold": True, "size": T_HEAD})]] + ([[(c["overlap_text"], {})]] if c.get("overlap_text") else []),
           size=T_BODY, gap=8, anchor="t" if has_text else "m")
    if has_text:
        y0 = BODY_Y0 + oh + GAP
        rh = (BODY_Y1 - y0) / len(cs)
        for i, it in enumerate(cs):
            y = y0 + i * rh
            if i:
                d.line(s, x, y, x + w, y)
            d.text(s, x, y + 12, 120, rh - 24, it["head"], size=T_BODY, bold=True, anchor="m")
            d.text(s, x + 128, y + 12, w - 128, rh - 24, it.get("text", ""), size=T_BODY, anchor="m")


@layout("tile_map", "Tile map: regions as equal tiles", "Numbers",
        "Which regions are high or low, and where do they sit next to each other?",
        "Six to forty regions with one value each, where rough position matters more than true shape or size.",
        "True borders or distances matter (place your own map picture with image_callouts), or position does not matter (use chart_table).",
        {"tiles": S("list", required=True, min_items=6, max_items=40, fields={"name": 12},
                    note="Each: name, col and row (0-based position on the grid), optional value"),
         "highlight": S(max_chars=12, note="The tile the title names"), "unit": S(max_chars=8),
         "scale_note": S(max_chars=80), "low_is_dark": S("bool"),
         "insights": S("list", max_items=2, fields={"head": 40, "text": 110})},
        {"title": "Onboarding is slowest in the two eastern regions",
         "unit": "", "highlight": "East", "scale_note": "Median days to onboard a supplier; darker is slower.",
         "tiles": [{"name": "North-west", "col": 0, "row": 0, "value": 24}, {"name": "North", "col": 1, "row": 0, "value": 27},
                   {"name": "North-east", "col": 2, "row": 0, "value": 46}, {"name": "West", "col": 0, "row": 1, "value": 22},
                   {"name": "Centre", "col": 1, "row": 1, "value": 31}, {"name": "East", "col": 2, "row": 1, "value": 52},
                   {"name": "Coast", "col": 3, "row": 1, "value": 38}, {"name": "South-west", "col": 0, "row": 2, "value": 26},
                   {"name": "South", "col": 1, "row": 2, "value": 29}, {"name": "Islands", "col": 3, "row": 2, "value": 35}],
         "insights": [{"head": "Both share one legal team", "text": "East and North-east send every contract to the same two reviewers."},
                      {"head": "The west is at target", "text": "All three western regions onboard in under 27 days."}],
         "source": "Supplier register 2026 (placeholder regions and data)"})
def tile_map(d: Deck, s, c):
    """A schematic map: every region is one tile of the same size, placed where
    it roughly lies. No borders are drawn, so no map file is needed."""
    d.header(s, c)
    tiles, ins = c["tiles"], c.get("insights") or []
    side = 336 if ins else 0
    w = BODY_W - (side + GAP if side else 0)
    foot = 32 if c.get("scale_note") else 0
    cols, rows = max(t["col"] for t in tiles) + 1, max(t["row"] for t in tiles) + 1
    th = min((BODY_H - foot) / rows, 128)
    tw = min(w / cols, th * 1.6)
    longest = max(len(t["name"]) for t in tiles)
    if tw < longest * (11 if _present(d) else 8) + 8:
        d.warnings.append(f"slide {d._n}: tile names are too long for {cols} columns; use short codes (such as 'NE').")
    ox = X0 + (w - tw * cols) / 2
    vals = [t["value"] for t in tiles if t.get("value") is not None]
    lo, hi = (min(vals), max(vals)) if vals else (0, 0)
    g = s.shapes.add_group_shape()
    for t in tiles:
        x, y = ox + t["col"] * tw, BODY_Y0 + t["row"] * th
        on = t["name"] == c.get("highlight")
        dark = on
        if t.get("value") is None:
            cell = _cell(d, g, x, y, tw, th, "accent" if on else ("card", -0.12))
        else:
            p = (t["value"] - lo) / ((hi - lo) or 1)
            p = 1 - p if c.get("low_is_dark") else p
            k = min(4, int(p * 5))
            cell = _cell(d, g, x, y, tw, th, "accent")
            _shade(d, cell, k)
            dark = k >= 3
        paras = [[(t["name"], {"bold": True})]] + ([[(_fmt(t["value"], c.get("unit", "")), {})]] if t.get("value") is not None else [])
        d.text(g, 0, 0, tw, th, paras, size=T_BODY, color="FFFFFF" if dark else "ink", align="c", anchor="m", shape=cell, fit=False)
        if on and t.get("value") is not None:     # the named tile gets a dark frame; its colour stays its value
            d.paint(cell.line.color, "ink")
            cell.line.width = Pt(2.5)
            g._element.append(cell._element)      # draw it last, so its frame is not covered by its neighbours
    if c.get("scale_note"):
        d.text(s, X0, BODY_Y0 + rows * th + 12, w, 20, c["scale_note"], size=T_SMALL, color="muted")
    if ins:
        x = X1 - side
        ph = (min(BODY_H, 8 * round(rows * th / 8)) - GAP * (len(ins) - 1)) / len(ins)   # as tall as the map, not the page
        for i, it in enumerate(ins):
            y = BODY_Y0 + i * (ph + GAP)
            d.box(s, x, y, side, ph, fill="tint" if i == 0 else "panel")
            d.text(s, x + 24, y + 24, side - 48, ph - 48, [[(it["head"], B)], [(it.get("text", ""), {})]], size=T_BODY, gap=6)


# ------------------------------------------------------------------ people
def _initials(name: str) -> str:
    parts = [p for p in name.replace("-", " ").split() if p[0].isalpha()]
    return (parts[0][0] + (parts[-1][0] if len(parts) > 1 else "")).upper() if parts else "?"


def _face(d: Deck, s, cx, cy, r, m, on):
    """A round photo when the file is there; otherwise the person's initials."""
    photo = m.get("photo")
    if photo and Path(photo).exists():
        pic = d.picture(s, cx - r, cy - r, 2 * r, 2 * r, path=photo, fill=True)
        pic.auto_shape_type = MSO_SHAPE.OVAL
        return
    d.circle(s, cx, cy, r, _initials(m["name"]), fill="accent" if on else "panel", color="FFFFFF" if on else "ink", size=T_HEAD)


@layout("team", "Team: who does what", "Structure",
        "Who is on the team, and what does each person bring?",
        "Two to six people with a role and up to three facts each. Works with or without photos.",
        "Reporting lines matter (use a custom org chart) or the point is who decides what (use raci).",
        {"members": S("list", required=True, min_items=2, max_items=6, fields={"name": 26, "role": 40, "photo": None},
                      sub={"points": (3, 64)}, note="Each: name, role, up to three points, optional photo (file path)"),
         "highlight": S(max_chars=26, note="Name of the person the title is about, if any")},
        {"title": "The pilot team joins procurement, legal and systems under one lead",
         "highlight": "Person One",
         "members": [{"name": "Person One", "role": "Pilot lead", "points": ["Owns the result and the weekly review", "Ran the first two categories"]},
                     {"name": "Person Two", "role": "Procurement", "points": ["Names a case owner in each category", "Speaks for the buyers"]},
                     {"name": "Person Three", "role": "Legal", "points": ["Merges the two contract templates", "Clears cases within five days"]},
                     {"name": "Person Four", "role": "Systems", "points": ["Builds the form and the routing", "Links it to the supplier register"]}],
         "source": "Draft team plan (placeholder names)"})
def team(d: Deck, s, c):
    d.header(s, c)
    ms = c["members"]
    big = _present(d)
    if len(ms) <= 4:      # one row of cards: face on top
        n = len(ms)
        w = (BODY_W - GAP * (n - 1)) / n
        r = 56 if big else 36
        text_top = 24 + 2 * r + 20
        head_h = 72 if big else 56
        need = max([d.bullets_need(m.get("points") or [], w - 48) for m in ms] + [0])
        h = fit_h(text_top + head_h + (32 + need if need else 0) + 24, share=0.6 if big else 0.8)
        for i, m in enumerate(ms):
            x = X0 + i * (w + GAP)
            d.box(s, x, BODY_Y0, w, h, fill="card", line="line")
            _face(d, s, gx(x) + 24 + r, BODY_Y0 + 24 + r, r, m, m["name"] == c.get("highlight"))
            d.text(s, x + 24, BODY_Y0 + text_top, w - 48, head_h,
                   [[(m["name"], {"bold": True, "size": T_HEAD})], [(m.get("role", ""), MUTED)]], size=T_BODY, gap=2)
            if m.get("points"):
                yy = BODY_Y0 + text_top + head_h + 16
                d.line(s, x + 24, yy, x + w - 24, yy)
                d.bullets(s, x + 24, yy + 16, w - 48, h - (yy + 16 - BODY_Y0) - 16, m["points"])
        return
    cols = math.ceil(len(ms) / 2)      # five or six people: two rows, face on the left
    w = (BODY_W - GAP * (cols - 1)) / cols
    h = (BODY_H - GAP) / 2
    r = 36
    for i, m in enumerate(ms):
        x, y = X0 + (i % cols) * (w + GAP), BODY_Y0 + (i // cols) * (h + GAP)
        d.box(s, x, y, w, h, fill="card", line="line")
        _face(d, s, gx(x) + 24 + r, gy(y) + 24 + r, r, m, m["name"] == c.get("highlight"))
        tx = x + 24 + 2 * r + 16
        d.text(s, tx, y + 24, x + w - 24 - tx, 2 * r, [[(m["name"], {"bold": True, "size": T_HEAD})], [(m.get("role", ""), MUTED)]],
               size=T_BODY, gap=2, anchor="m")
        if m.get("points"):
            d.bullets(s, x + 24, y + 24 + 2 * r + 20, w - 48, h - (24 + 2 * r + 20) - 16, m["points"][:2])
