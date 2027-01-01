"""Native editable time series, comparable panels and an exact-value matrix."""

import math
import re
from pptx.chart.data import CategoryChartData
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION, XL_MARKER_STYLE
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.oxml.xmlchemy import OxmlElement
from pptx.oxml.ns import qn
from pptx.util import Pt, Inches


def finite(v):
    try:
        if not isinstance(v, bool) and math.isfinite(float(v)):
            return float(v)
    except (TypeError, ValueError, OverflowError):
        pass
    raise ValueError(f"Expected a finite number or explicit null, got {v!r}")


def forecast_index(s):
    """Resolve both supported cutoffs to the first projected category."""
    first, last = s.get("first_forecast"), s.get("forecast_from")
    if last is not None:
        if first is not None:
            raise ValueError("Choose either first_forecast or forecast_from")
        # The original builder accepted strings from spreadsheet exports.
        if isinstance(last, str) and last.isdecimal():
            last = int(last)
        if type(last) is not int or not 0 < last < len(s["categories"]) - 1:
            raise ValueError("forecast_from needs an interior last actual index. "
                             "Use first_forecast for the first projection")
        return last + 1
    if first is not None and (type(first) is not int or not 1 <= first < len(s["categories"])):
        raise ValueError("first_forecast must index the first forecast after an actual period")
    return first


def validate(s):
    cats, series = s.get("categories"), s.get("series")
    if (
        not isinstance(cats, list)
        or not cats
        or any(not str(c or "").strip() and c != 0 for c in cats)
    ):
        raise ValueError("Supply nonempty period names")
    if not isinstance(series, list) or not series:
        raise ValueError("Supply at least one series")
    n = len(cats)
    f = forecast_index(s)
    names = set()
    values = []
    for item in series:
        if not isinstance(item, dict):
            raise ValueError("Each series needs a name and values")
        name = item.get("name")
        if not isinstance(name, str) or not name.strip() or name in names:
            raise ValueError("Supply distinct nonempty series names")
        names.add(name)
        raw = item.get("values")
        if not isinstance(raw, list) or len(raw) != n:
            raise ValueError(
                f"{name} needs one value per category. Use null for a gap."
            )
        v = [None if x is None else finite(x) for x in raw]
        if all(x is None for x in v):
            raise ValueError(
                f"{name} has no observations. Use an explicit missing-data table."
            )
        values.append(v)
        points = item.get("label_points", [])
        if not isinstance(points, list) or any(
            type(i) is not int or not 0 <= i < n or v[i] is None for i in points
        ):
            raise ValueError(f"{name} label must reference an available point")
    if f is not None and (
        not any(x is not None for v in values for x in v[:f])
        or not any(x is not None for v in values for x in v[f:])
    ):
        raise ValueError(
            "A forecast split needs at least one actual and one projection"
        )
    marked = set()
    for event in s.get("events", []):
        if not isinstance(event, dict):
            raise ValueError("Use an object per event")
        i = event.get("index")
        target = event.get("series")
        if (
            target not in names
            or type(i) is not int
            or not 0 <= i < n
            or not str(event.get("text") or "").strip()
        ):
            raise ValueError("Event needs a series, valid index and text")
        j = next(j for j, item in enumerate(series) if item["name"] == target)
        if (target, i) in marked:
            raise ValueError("Only one annotation per observation")
        marked.add((target, i))
        if values[j][i] is None:
            raise ValueError("Cannot attach an event to missing data")
    if s.get("type") == "time_matrix" and s.get("events"):
        raise ValueError("Use a line view for point annotations")
    for i in s.get("focus_columns", []):
        if type(i) is not int or not 0 <= i < n:
            raise ValueError("Invalid focus column")
    nums = [x for v in values for x in v if x is not None]
    span = max(nums) - min(nums) or max(abs(max(nums)), 1)
    low = finite(s.get("min_value", min(0, min(nums) - span * 0.12)))
    high = finite(s.get("max_value", max(nums) + span * 0.25))
    if low > min(nums) or high < max(nums) or low >= high:
        raise ValueError("Scale must contain every displayed value")
    if s.get("marks"):
        if s.get("type") != "line_chart":
            raise ValueError("Marks need a line_chart")
        resolve_marks(s, values)
    return values, low, high


def _axis_number(text):
    """A category or mark position as a number ("26.2%" -> 26.2), or None if it is not one."""
    m = re.fullmatch(r"\s*[$€£₹]?\s*([-+−]?\d[\d,]*(?:\.\d+)?)\s*(?:%|[A-Za-z]{0,3})\s*", str(text))
    return float(m.group(1).replace(",", "").replace("−", "-")) if m else None


def resolve_marks(s, values):
    """[(position in category slots, value, label)] for `marks`: points the reader must find.

    `x` is a category name, or a number between two numeric categories (a breakpoint between
    "20%" and "40%"). The value is read off the named line, so a mark cannot sit off its data.
    """
    marks = s.get("marks") or []
    if not isinstance(marks, list) or len(marks) > 3:
        raise ValueError("Supply a list of one to three marks")
    cats = [str(c) for c in s["categories"]]
    names = [row["name"] for row in s["series"]]
    default = next((row["name"] for row in s["series"] if row.get("highlight")), names[0])
    out = []
    for mark in marks:
        if not isinstance(mark, dict) or "x" not in mark or not str(mark.get("label") or "").strip():
            raise ValueError("Each mark needs an x and a label")
        name, x = mark.get("series", default), str(mark["x"])
        if name not in names:
            raise ValueError(f"Mark names an unknown series: {name}")
        row = values[names.index(name)]
        if x in cats:
            i, share = cats.index(x), 0.0
        else:
            at, scale = _axis_number(x), [_axis_number(c) for c in cats]
            if at is None or None in scale or any(b <= a for a, b in zip(scale, scale[1:])):
                raise ValueError(f"Mark x {x!r} is not a category, and the categories are not rising numbers")
            i = next((k for k in range(len(scale) - 1) if scale[k] <= at <= scale[k + 1]), None)
            if i is None:
                raise ValueError(f"Mark x {x!r} is outside the axis")
            share = (at - scale[i]) / (scale[i + 1] - scale[i])
        ends = row[i], row[i + 1] if share else row[i]
        if None in ends:
            raise ValueError("Cannot mark missing data")
        out.append((i + share, ends[0] + share * (ends[1] - ends[0]), str(mark["label"])))
    return out


def bold_pt(text, size, family="Calibri"):
    """Width in points of one line of bold text, from the stored character widths when they can be loaded."""
    try:
        import sys
        from pathlib import Path
        here = str(Path(__file__).resolve().parent.parent / "layouts")
        if here not in sys.path:
            sys.path.insert(0, here)
        import kit
        return kit.bold_width(str(text), size, family) * 0.75
    except Exception:
        return len(str(text)) * size * 0.55


def pin_plot(gframe, axis_pt, right=0.0):
    """Fix the plot area inside the chart frame, so shapes drawn over it land on the same point in PowerPoint and
    LibreOffice, and leave `right` points free after the last point for a label that stands beside the line's end.
    Returns the frame and the plot area in points."""
    chart = gframe.chart
    fx, fy, fw, fh = (v / 12700 for v in (gframe.left, gframe.top, gframe.width, gframe.height))
    left = axis_pt * 3.2 if chart.value_axis.visible else 8
    px, py, pw, ph = left, 8, fw - left - 10 - right, fh - 8 - axis_pt * 2.1
    area = chart._chartSpace.find(qn("c:chart")).find(qn("c:plotArea"))
    old = area.find(qn("c:layout"))
    if old is not None:
        area.remove(old)
    layout, manual = OxmlElement("c:layout"), OxmlElement("c:manualLayout")
    for tag, val in (("layoutTarget", "inner"), ("xMode", "edge"), ("yMode", "edge"),
                     ("x", px / fw), ("y", py / fh), ("w", pw / fw), ("h", ph / fh)):
        el = OxmlElement("c:" + tag)
        el.set("val", val if isinstance(val, str) else f"{val:.5f}")
        manual.append(el)
    layout.append(manual)
    area.insert(0, layout)
    return fx, fy, px, py, pw, ph


def draw_marks(api, slide, theme, s, gframe, values, low, high, axis_pt, label_pt, right=0.0):
    """Draw `marks` over a native line chart: a dot on the line, a drop line to the axis, a label.

    The plot area is pinned first, so the overlay lands on the same point in PowerPoint and
    LibreOffice. The dot, line and label are ordinary editable shapes.
    """
    marks = resolve_marks(s, values)
    if not marks:
        return
    chart, n = gframe.chart, len(s["categories"])
    chart.value_axis.minimum_scale, chart.value_axis.maximum_scale = low, high
    fx, fy, px, py, pw, ph = pin_plot(gframe, axis_pt, right)

    def at(slot, value):
        return fx + px + pw * (slot + 0.5) / n, fy + py + ph * (high - value) / (high - low)

    # Points along every line, so a label can choose the side with the clearest background
    ink = []
    for row in values:
        for i in range(n - 1):
            if row[i] is not None and row[i + 1] is not None:
                ink += [at(i + t / 12, row[i] + t / 12 * (row[i + 1] - row[i])) for t in range(13)]
    spots = [at(slot, value) for slot, value, _ in marks]
    taken = []
    base = fy + py + ph
    for (x, y), (_, _, label) in zip(spots, marks):
        lines = label.splitlines()
        w = min(230.0, max(bold_pt(t, label_pt, theme.get("font") or "Calibri") for t in lines) * 1.04 + 8)
        h = sum(api._estimate_lines(t, w / 72, label_pt, em=0.52) for t in lines) * label_pt * 1.22
        best = None
        for bx, by, align in ((x - w - 9, y - h - 7, PP_ALIGN.RIGHT), (x + 9, y + 7, PP_ALIGN.LEFT),
                              (x + 9, y - h - 7, PP_ALIGN.LEFT), (x - w - 9, y + 7, PP_ALIGN.RIGHT)):
            if bx < fx + px or bx + w > fx + px + pw + 8 or by < fy or by + h > base - 3:
                continue
            hits = sum(bx - 4 <= u <= bx + w + 4 and by - 3 <= v <= by + h + 3 for u, v in ink)
            hits += 50 * sum(bx < c and a < bx + w and by < d and b < by + h for a, b, c, d in taken)
            hits += 20 * sum(bx - 3 <= u <= bx + w + 3 and v < by + h for u, v in spots if (u, v) != (x, y))  # drop lines
            if best is None or hits < best[0]:
                best = (hits, bx, by, align)
        if best is None:
            raise ValueError(f"No room for the mark label {label!r}. Shorten it")
        _, bx, by, align = best
        taken.append((bx, by, bx + w, by + h))
        if base - y > 8:
            api.add_line(slide, Pt(x), Pt(y), Pt(x), Pt(base), theme["muted"], width_pt=0.75, dashed=True)
        d = 9
        dot = slide.shapes.add_shape(MSO_SHAPE.OVAL, Pt(x - d / 2), Pt(y - d / 2), Pt(d), Pt(d))
        dot.fill.solid()
        dot.fill.fore_color.rgb = theme["ink"]
        dot.line.color.rgb = theme["bg"]
        dot.line.width = Pt(1.25)
        api.disable_shadow(dot)
        api.add_text(slide, theme, Pt(bx), Pt(by), Pt(w), Pt(h), label, size=Pt(label_pt), bold=True,
                     color=theme["ink"], align=align, line_spacing=1.0)


def parts(v, f):
    if f is None:
        return [(False, v)]
    actual = [x if i < f else None for i, x in enumerate(v)]
    forecast = [None if i < f - 1 else x for i, x in enumerate(v)]
    result = []
    if any(x is not None for x in actual):
        result.append((False, actual))
    if any(x is not None for x in v[f:]):
        result.append((True, forecast))
    return result


def fmt(x):
    return "—" if x is None else str(int(x)) if x.is_integer() else str(x)


def draw_chart(api, slide, theme, s, ids, values, low, high, x, y, w, h, panels, adaptive=False):
    data = CategoryChartData()
    f = forecast_index(s)
    cats = s["categories"]
    data.categories = [
        str(c) + (" (F)" if f is not None and i >= f else "")
        for i, c in enumerate(cats)
    ]
    lines = []
    for j in ids:
        name = s["series"][j]["name"]
        for dashed, v in parts(values[j], f):
            data.add_series(name + (" forecast" if dashed else ""), v)
            lines.append((j, dashed, v))
    gframe = slide.shapes.add_chart(
        XL_CHART_TYPE.LINE, *map(Inches, (x, y, w, h)), data
    )
    chart = gframe.chart
    api._clean_chart_chrome(chart, theme)
    element = chart._chartSpace.find(qn("c:chart"))
    blank = element.find(qn("c:dispBlanksAs"))
    if blank is None:
        blank = OxmlElement("c:dispBlanksAs")
        element.insert_element_before(blank, "c:showDLblsOverMax", "c:extLst")
    blank.set("val", "gap")
    axis = chart.value_axis
    axis.minimum_scale, axis.maximum_scale = low, high
    if adaptive:
        target = (high - low) / 5
        decade = 10.0 ** math.floor(math.log10(target))
        step = next(n * decade for n in (1, 2, 2.5, 5, 10) if n * decade >= target)
        axis.major_unit = step
        if s.get("unit") == "%" and low.is_integer() and step.is_integer():
            axis.tick_labels.number_format = '0"%"'
    axis.visible = s.get("show_scale", not s.get("direct_labels", False))
    axis.has_major_gridlines = s.get("gridlines", False)
    if axis.has_major_gridlines:
        rule = axis.major_gridlines.format.line
        rule.color.rgb, rule.width = theme["track"], Pt(0.5)
    for ax in (axis, chart.category_axis):
        font = ax.tick_labels.font
        font.name, font.size, font.color.rgb = (
            theme["font"],
            Pt(18 if adaptive else 10 if panels else 12.5),
            theme["muted"],
        )
    events = {(e["series"], e["index"]): e["text"] for e in s.get("events", [])}
    # A grey comparison line that the title names gets its name and last value at its end,
    # so the reader can find it without a legend.
    any_focus = any(item.get("highlight") for item in s["series"])
    named = {
        j for j in ids
        if len(ids) > 1 and any_focus and not s["series"][j].get("highlight")
        and re.search(r"(?<!\w)" + re.escape(str(s["series"][j]["name"])) + r"(?!\w)", str(s.get("title", "")))
    }
    ends = {}
    for j in ids:
        if s["series"][j].get("highlight") or j in named:
            idx = max(i for i, xval in enumerate(values[j]) if xval is not None)
            ends[j] = (idx, values[j][idx])
    # A line's end label carries its name when there are several lines. Above or below the last point it is centred on
    # that point, so half of it lies on the line that arrives there (a rising line that ends near the top has no room
    # above). Such a label stands to the right of the point instead, and the plot ends earlier to give it the room.
    import textwrap
    size_pt = 18 if adaptive else 10 if panels else 15
    beside, right_room = {}, 0.0
    if len(ids) > 1 and not panels:
        for j in ids:
            row = s["series"][j]
            last = max(i for i, xval in enumerate(values[j]) if xval is not None)
            wanted = s.get("end_labels", True) or j in named
            if not wanted or last < 1 or values[j][last - 1] is None or last < len(cats) - 1:
                continue
            if not (row.get("highlight") or j in named or not adaptive):
                continue
            val, prev = values[j][last], values[j][last - 1]
            below = val > high - 0.14 * (high - low)
            if (below and val > prev) or (not below and val < prev and val > low + 0.12 * (high - low)):
                text = "\n".join(textwrap.wrap(str(row["name"]), 16) + [fmt(val) + s.get("unit", "")])
                beside[j] = text
                right_room = max(right_room, max(bold_pt(x, size_pt, theme.get("font") or "Calibri") for x in text.splitlines()) * 1.04 + 16)
        if right_room > w * 72 * 0.3:                 # never more than three tenths of the chart for a label
            beside, right_room = {}, 0.0
    for k, (j, dashed, v) in enumerate(lines):
        ser = chart.series[k]
        row = s["series"][j]
        highlight = row.get("highlight", False) or len(s["series"]) == 1
        color = theme["accent"] if highlight else theme["muted"]
        if adaptive and not highlight and any(item.get("highlight") for item in s["series"]):
            color = theme["bar_ctx"]
        ser.smooth = False
        ser.format.line.color.rgb = color
        ser.format.line.width = Pt((3.5 if adaptive else 2.5) if highlight else 1.7)
        if dashed and not adaptive:
            ln = ser.format.line._get_or_add_ln()
            for old in ln.findall(qn("a:prstDash")):
                ln.remove(old)
            dash = OxmlElement("a:prstDash")
            dash.set("val", "dash")
            ln.append(dash)
        if dashed and adaptive:
            ser.format.line.color.rgb = theme["muted"]
        last = max(i for i, xval in enumerate(values[j]) if xval is not None)
        actual = max(
            (
                i
                for i, xval in enumerate(values[j])
                if xval is not None and (f is None or i < f)
            ),
            default=-1,
        )
        selected = set(row.get("label_points", []))
        if s.get("direct_labels"):
            selected.update(range(len(cats)))
        if s.get("end_labels", True):
            selected.add(last)
            if f is not None:
                selected.add(actual)
        if j in named:
            selected.add(last)
            color = theme["muted"]
        for i, val in enumerate(v):
            if val is None or (dashed and i == f - 1):
                continue
            event = events.get((row["name"], i))
            isolated = (not i or v[i - 1] is None) and (
                i + 1 == len(v) or v[i + 1] is None
            )
            if isolated or event or i in selected:
                marker = ser.points[i].marker
                marker.style = (
                    XL_MARKER_STYLE.DIAMOND if event else XL_MARKER_STYLE.CIRCLE
                )
                marker.size = 9 if event else 6
                marker.format.fill.solid()
                marker.format.fill.fore_color.rgb = color
                marker.format.line.color.rgb = color
            if i not in selected and not event:
                continue
            label = ser.points[i].data_label
            neighbours = [
                v[t] for t in (i - 1, i + 1) if 0 <= t < len(v) and v[t] is not None
            ]
            trough = (
                neighbours
                and val <= min(neighbours)
                and val > low + 0.12 * (high - low)
            )
            below = trough or val > high - 0.14 * (high - low)
            if i == last and j in ends:
                # Two labelled lines ending close together: the higher label goes above, the lower below
                near = [val2 for j2, (i2, val2) in ends.items() if j2 != j and i2 == i and abs(val2 - val) < 0.12 * (high - low)]
                if near:
                    below = val < min(near) or (val == min(near) and j > min(j2 for j2 in ends if j2 != j))
            label.position = (
                XL_LABEL_POSITION.RIGHT if i == last and j in beside
                else XL_LABEL_POSITION.BELOW if below else XL_LABEL_POSITION.ABOVE
            )
            title = (
                (row["name"] + "  " if len(ids) > 1 and i == last and (not adaptive or s.get("end_labels", True) or j in ends and named) else "")
                + fmt(val)
                + s.get("unit", "")
            )
            if i == last and last < len(cats) - 1:
                title += " (" + str(cats[last]) + ")"
            if event:
                title += "  " + event
            if i == last and j in beside:
                title = beside[j]
            label.text_frame.text = title
            for para in label.text_frame.paragraphs:      # every line of a label that stands beside the line's end
                for run in para.runs:
                    font = run.font
                    font.name, font.size, font.bold, font.color.rgb = (
                        theme["font"],
                        Pt(18 if adaptive else 10 if panels else 15),
                        True,
                        color,
                    )
    if s.get("marks"):
        draw_marks(api, slide, theme, s, gframe, values, low, high, 18 if adaptive else 12.5, 18 if adaptive else 12.5, right_room)
    elif right_room:
        pin_plot(gframe, 18 if adaptive else 12.5, right_room)


def matrix(api, slide, theme, s, values):
    nr, nc = len(values) + 1, len(s["categories"]) + 1
    if nr > 11 or nc > 14:
        raise ValueError("Split the matrix beyond 10 rows or 13 periods")
    table = slide.shapes.add_table(
        nr, nc, api.M_LEFT, Inches(2.16), api.CONTENT_W, Inches(min(3.95, nr * 0.62))
    ).table
    table.columns[0].width = Inches(1.8)
    for c in range(1, nc):
        table.columns[c].width = int((api.CONTENT_W - Inches(1.8)) / (nc - 1))
    f = forecast_index(s)
    for r in range(nr):
        for c in range(nc):
            cell = table.cell(r, c)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.margin_left = cell.margin_right = Inches(0.03)
            cell.margin_top = cell.margin_bottom = 0
            focus = c - 1 in s.get("focus_columns", [])
            if not r:
                text = (
                    str(s["categories"][c - 1]) if c else s.get("row_label", "Series")
                )
                if f is not None and c - 1 >= f:
                    text += " (F)"
            else:
                val = values[r - 1][c - 1]
                text = (
                    s["series"][r - 1]["name"]
                    if not c
                    else fmt(val) + (s.get("unit", "") if val is not None else "")
                )
            cell.fill.solid()
            cell.fill.fore_color.rgb = (
                theme["track"] if focus else theme["bg"]
            )
            cell.text = text
            p = cell.text_frame.paragraphs[0]
            p.alignment = PP_ALIGN.LEFT if not c else PP_ALIGN.CENTER
            font = p.runs[0].font
            font.name, font.size, font.bold = (
                theme["font"],
                Pt(10 if nc > 10 else 12.5),
                not r or not c or focus,
            )
            # The header is plain bold text over a thin rule. A dark header block
            # would be the heaviest thing on the page and pull the eye off the numbers.
            font.color.rgb = (
                theme["accent"] if focus and r else theme["muted"] if not r else theme["ink"]
            )
    api.add_rule(slide, api.M_LEFT, Inches(2.16) + table.rows[0].height, api.CONTENT_W, theme["ink"], height_pt=1.0)


def render(api, slide, theme, s, page, source):
    values, low, high = validate(s)
    kind = s["type"]
    api.add_chrome(slide, theme, s["title"], s.get("source", source), page)
    heading = s.get("chart_heading", "")
    keys = []
    if forecast_index(s) is not None:
        keys.append("F = forecast")
    if any(None in v for v in values):
        keys.append(
            "— = missing"
            if kind == "time_matrix"
            else "Gaps indicate missing observations"
        )
    if kind != "time_matrix" and low > 0:
        keys.append(f"Scale starts at {fmt(low)}{s.get('unit','')}")
    api.add_text(
        slide,
        theme,
        api.M_LEFT,
        Inches(1.56),
        api.CONTENT_W,
        Inches(0.35),
        "    |    ".join(filter(None, [heading, *keys])),
        size=Pt(12.5),
        bold=True,
    )
    if kind == "time_matrix":
        matrix(api, slide, theme, s, values)
    elif kind == "line_panels":
        if not 2 <= len(values) <= 6 or len(s["categories"]) > 12:
            raise ValueError("Panels need 2 to 6 series and at most 12 periods")
        height = 4.38 / math.ceil(len(values) / 2)
        for j, row in enumerate(s["series"]):
            x, y = 0.65 + 6.1 * (j % 2), 1.96 + height * (j // 2)
            api.add_text(
                slide,
                theme,
                Inches(x),
                Inches(y),
                Inches(5.9),
                Inches(0.25),
                row["name"],
                size=Pt(12.5),
                bold=True,
            )
            draw_chart(
                api,
                slide,
                theme,
                s,
                [j],
                values,
                low,
                high,
                x,
                y + 0.23,
                5.9,
                height - 0.24,
                True,
            )
    else:
        draw_chart(
            api,
            slide,
            theme,
            s,
            range(len(values)),
            values,
            low,
            high,
            0.69,
            2.03,
            11.83,
            4.17,
            False,
        )
    if s.get("note"):
        api.add_text(
            slide,
            theme,
            api.M_LEFT,
            Inches(6.42),
            api.CONTENT_W,
            Inches(0.48),
            s["note"],
            size=Pt(12.5),
        )
