"""Native editable time series, comparable panels and an exact-value matrix."""

import math
from pptx.chart.data import CategoryChartData
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION, XL_MARKER_STYLE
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
    return values, low, high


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
    chart = slide.shapes.add_chart(
        XL_CHART_TYPE.LINE, *map(Inches, (x, y, w, h)), data
    ).chart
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
            Pt(16 if adaptive else 10 if panels else 12),
            theme["muted"],
        )
    events = {(e["series"], e["index"]): e["text"] for e in s.get("events", [])}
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
            label.position = (
                XL_LABEL_POSITION.BELOW if below else XL_LABEL_POSITION.ABOVE
            )
            title = (
                (row["name"] + "  " if len(ids) > 1 and i == last and (not adaptive or s.get("end_labels", True)) else "")
                + fmt(val)
                + s.get("unit", "")
            )
            if i == last and last < len(cats) - 1:
                title += " (" + str(cats[last]) + ")"
            if event:
                title += "  " + event
            label.text_frame.text = title
            font = label.text_frame.paragraphs[0].runs[0].font
            font.name, font.size, font.bold, font.color.rgb = (
                theme["font"],
                Pt(19 if adaptive else 11 if panels else 15),
                True,
                color,
            )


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
                theme["ink"] if not r else theme["track"] if focus else theme["bg"]
            )
            cell.text = text
            p = cell.text_frame.paragraphs[0]
            p.alignment = PP_ALIGN.LEFT if not c else PP_ALIGN.CENTER
            font = p.runs[0].font
            font.name, font.size, font.bold = (
                theme["font"],
                Pt(12 if nc > 10 else 14),
                not r or not c or focus,
            )
            font.color.rgb = (
                theme["bg"] if not r else theme["accent"] if focus else theme["ink"]
            )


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
        size=Pt(13),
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
                size=Pt(12),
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
            size=Pt(13),
        )
