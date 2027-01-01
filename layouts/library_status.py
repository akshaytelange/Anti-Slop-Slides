"""Three layouts a review or status deck needs.

  summary_panel      the summary as one filled panel: two to four points side by side, each led by its figure
  projects_by_stage  every item of a portfolio as a bar to scale, grouped by the stage it has reached
  number_journey     how one figure moved over dated steps, each with its reason, against an optional line

All are drawn in the pre-read and the presentation version. Example content is made up.
"""
from __future__ import annotations

from kit import BODY_Y1, T_BODY, T_CAPTION, T_HEAD, X0, X1, Deck, bold_lines, bold_width, est_lines, figure_size
from library import B, S, layout

import icons
import kit
import library

RULE = ("accent", 0.45)     # the thin lines between the points: a lighter shade of the panel's own colour


@layout("summary_panel", "Summary panel: the main points side by side on one colour", "Summary",
        "What are the two to four things to take away, and what do we ask?",
        "The summary slide of a review or status deck: two to four points of equal weight, each a short heading and one "
        "sentence, led by its key figure (or by an icon when no point has a figure). An optional line under the panel "
        "carries the ask or what happens next.",
        "The points build on each other (use scr_summary), one outweighs the rest (use numbered_takeaways), or there are "
        "more than four (split the message).",
        {"points": S("list", required=True, min_items=2, max_items=4, fields={"figure": 10, "figure_label": 26, "head": 40, "text": 130}),
         "ask_label": S(max_chars=20), "ask": S(max_chars=130)},
        {"title": "Onboarding is down from 42 days to 10, and the pilot is ready to widen",
         "points": [{"figure": "10 days", "figure_label": "median, was 42", "head": "Onboarding time is on target",
                     "text": "Both pilot categories reached the ten-day target in March."},
                    {"figure": "31", "figure_label": "queue days removed", "head": "Parallel checks took out the waiting",
                     "text": "Finance, quality and legal now review at the same time."},
                    {"figure": "0.4", "figure_label": "repeat requests a case", "head": "Repeat requests are double the target",
                     "text": "Two legal templates cause them; they merge by 15 April."}],
         "ask_label": "Decision today", "ask": "Extend the pilot to three more categories from 1 May.",
         "source": "Pilot tracker, Mar 2027 (placeholder data)"})
def summary_panel(d: Deck, s, c):
    d.header(s, c)
    y0 = library.BODY_Y0
    pts = c["points"]
    n = len(pts)
    screen = d.mode == "present"
    ask = c.get("ask")
    band_h = 72 if ask else 0
    figures = any(p.get("figure") for p in pts)
    with_icons = not figures and all(p.get("icon") for p in pts)
    cw = (X1 - X0) / n
    pad = 40 if n <= 3 else 28
    tw = cw - 2 * pad
    lead_h = 104 if figures else (88 if with_icons else 0)
    head_sz = 24 if max(len(str(p["head"])) for p in pts) * 13.5 <= tw * 2 else T_HEAD
    head_h = max(est_lines(str(p["head"]), tw, d.shown(head_sz), True) for p in pts) * d.shown(head_sz) * 1.6 + 4
    txt_h = max(est_lines(str(p.get("text", "")), tw, d.shown(T_HEAD)) for p in pts) * d.shown(T_HEAD) * 1.75
    room = BODY_Y1 - y0 - (band_h + 16 if ask else 0)
    ph = room
    top = y0
    d.box(s, X0, top, X1 - X0, ph, fill="accent", radius=8)
    block = lead_h + head_h + 16 + txt_h
    by = top + (ph - block) / 2
    fsize = min(figure_size(str(p.get("figure", "")), tw, sizes=(72, 48, 36)) for p in pts) if figures else 0
    for i, p in enumerate(pts):
        x = X0 + i * cw
        if i:
            d.line(s, x, top + 40, x, top + ph - 40, color=RULE)
        tx = x + pad
        y = by
        if figures:
            d.text(s, tx, y, tw, 64, [[(str(p.get("figure", "")), B)]], size=fsize, color="FFFFFF", anchor="b", fit=False)
            d.text(s, tx, y + 68, tw, 24, p.get("figure_label", ""), size=T_BODY, color="FFFFFF", anchor="t", fit=False)
        elif with_icons:
            icons.draw(d, s, p["icon"], tx, y, size=56, col="FFFFFF", back="accent")
        y += lead_h
        d.text(s, tx, y, tw, head_h, [[(str(p["head"]), B)]], size=head_sz, color="FFFFFF", anchor="t", fit=False)
        d.text(s, tx, y + head_h + 16, tw, txt_h, p.get("text", ""), size=T_HEAD, color="FFFFFF", anchor="t", fit=False, spacing=1.1)
    if ask:
        ay = top + ph + 16
        d.box(s, X0, ay, X1 - X0, BODY_Y1 - ay, fill="tint", radius=8)
        lw = 0
        if c.get("ask_label"):
            lw = kit.bold_width(str(c["ask_label"]), d.shown(T_HEAD), d.t.get("font", "Calibri")) + 28
            d.text(s, X0 + 24, ay, lw, BODY_Y1 - ay, [[(c["ask_label"], B)]], size=T_HEAD, color="accent", anchor="m", fit=False)
        d.text(s, X0 + 24 + lw, ay, X1 - X0 - 48 - lw, BODY_Y1 - ay, ask, size=T_HEAD, anchor="m")


# ------------------------------------------------------------------ a portfolio by stage
@layout("projects_by_stage", "Projects by stage: every item as a bar, grouped by the stage it has reached", "Comparison",
        "What is every item worth, and which stage has each reached?",
        "Ten to 26 items in two columns on one scale, grouped by stage in the order of the work. Each group has its name, its "
        "count and its total, and one shade of the deck's colour, the finished stage the darkest. An item with no amount is "
        "listed with the words given for it.",
        "Fewer than ten items (use a bar chart), or the point is the total and its parts (use whole_and_part).",
        {"unit": S(max_chars=40),
         "groups": S("list", required=True, min_items=2, max_items=5, fields={"name": 40, "total": 34}),
         "left_groups": S("int", note="How many groups stand in the left column; 1 when left out")},
        {"title": "Seven of sixteen stores have the new tills, and five more are being fitted", "unit": "Tills", "left_groups": 2,
         "groups": [{"name": "Not started", "total": "4 stores, 37 tills",
                     "items": [{"name": "Harbour Road", "value": 14}, {"name": "Mill Lane", "value": 9}, {"name": "Station Square", "value": 8}, {"name": "Old Market", "value": 6}]},
                    {"name": "Being fitted", "total": "5 stores, 61 tills",
                     "items": [{"name": "Riverside", "value": 18}, {"name": "Park View", "value": 15}, {"name": "North Gate", "value": 12}, {"name": "Castle Street", "value": 11},
                               {"name": "Airport", "value": 5}]},
                    {"name": "Live", "total": "7 stores, 96 tills",
                     "items": [{"name": "City Centre", "value": 24}, {"name": "West End", "value": 19}, {"name": "Lakeside", "value": 16}, {"name": "University", "value": 13},
                               {"name": "Hill Top", "value": 10}, {"name": "Canal Side", "value": 8}, {"name": "South Park", "value": 6}]}],
         "source": "Fitting tracker (placeholder data)"})
def projects_by_stage(d: Deck, s, c):
    d.header(s, c)
    y0 = library.BODY_Y0
    screen = d.mode == "present"
    groups = c["groups"]
    left = int(c.get("left_groups") or 1)
    cols = [list(enumerate(groups))[:left], list(enumerate(groups))[left:]]
    if c.get("unit"):
        d.text(s, X1 - 400, y0 - 4, 400, 20, c["unit"], size=T_CAPTION, color="muted", anchor="m", align="r", fit=False)
    top = y0 + 20
    gap = 48
    cw = (X1 - X0 - gap) / 2
    lines = max(sum(1 + len(g["items"]) for _, g in col) for col in cols)
    breaks = max(len(col) - 1 for col in cols)
    rh = min(48, int((BODY_Y1 - top - 12 * breaks) / lines))
    name_w = 232 if screen else 208
    fig_w = 64
    vmax = max((it.get("value") or 0) for g in groups for it in g["items"]) or 1
    bar_w = cw - name_w - fig_w - 8
    for k, col in enumerate(cols):
        x, y = X0 + k * (cw + gap), top
        for i, g in col:
            fill, _ = kit.ramp(i, len(groups), light=0.8, dark=-0.2, accent=d.t.get("accent"))
            bh = min(18, rh - 10)
            d.box(s, x, y + rh / 2 - 7, 14, 14, fill=fill, radius=0)
            d.text(s, x + 22, y, cw - 226, rh, [[(g["name"], B)]], size=T_BODY, anchor="m", fit=False)
            d.text(s, x + cw - 200, y, 200, rh, g.get("total", ""), size=T_BODY, color="muted", anchor="m", align="r", fit=False)
            d.line(s, x, y + rh, x + cw, y + rh, color="ink")
            y += rh
            for it in g["items"]:
                name = (it.get("short") if screen else None) or it["name"]
                d.text(s, x, y, name_w - 8, rh, name, size=T_BODY, anchor="m", fit=False)
                v = it.get("value")
                if v is None:
                    d.text(s, x + name_w, y, bar_w + fig_w, rh, it.get("figure") or "No amount yet", size=T_CAPTION, color="muted", anchor="m", fit=False)
                else:
                    w = max(3, bar_w * v / vmax)
                    d.box(s, x + name_w, y + rh / 2 - bh / 2, w, bh, fill=fill, radius=0)
                    d.text(s, x + name_w + w + 6, y, max(fig_w, cw - name_w - w - 6), rh, [[(it.get("figure") or f"{v:g}", B)]], size=T_CAPTION, anchor="m", fit=False)
                y += rh
            y += 12


# number_journey: how each step is drawn, in the shades the state layouts use.
LOOK = {"earlier": "in_progress", "latest": "done", "option": "planned"}
WORDS = {"latest": "Latest", "earlier": "Earlier, replaced", "option": "Option, not approved"}


def journey_input(c):
    """Stop on a journey that would be drawn wrong, and say what to write instead."""
    def number(v):
        return isinstance(v, (int, float)) and not isinstance(v, bool)
    steps, mark = c["steps"], c.get("mark")
    for k, t in enumerate(steps, 1):
        v = t.get("value")
        if v is None:
            if t.get("figure"):
                raise ValueError(f"step {k} has a \"figure\" and no \"value\", so its bar cannot be drawn; give the number as \"value\", or leave both out")
            continue
        if not number(v) or v < 0:
            raise ValueError(f"step {k}: \"value\" is a number from 0 up, not {v!r}")
        if not t.get("figure"):
            raise ValueError(f"step {k} has a \"value\" and no \"figure\"; write the number as the reader sees it, with its unit")
        if t.get("look") not in (None, *LOOK):
            raise ValueError(f"step {k}: \"look\" is one of {', '.join(LOOK)}, not {t['look']!r}")
    given = [t for t in steps if t.get("value") is not None]
    if len(given) < 3:
        raise ValueError("fewer than three steps have a \"value\"; use chevron_flow for steps without figures")
    if all(t.get("look") == "option" for t in given) or not any(t["value"] for t in given):
        raise ValueError("no step has a figure above zero that stands; an option alone is not a journey")
    if mark is not None and (not number(mark) or mark <= 0):
        raise ValueError(f"\"mark\" is a number above 0, in the unit of the steps, not {mark!r}")
    if (mark is None) != (not c.get("mark_label")):
        raise ValueError("\"mark\" and \"mark_label\" go together: the line needs its name and figure")


@layout("number_journey", "Number journey: how one figure moved, step by step, with dates", "Process",
        "How did this number get to where it is, and what is it measured against?",
        "One figure (a cost, a count, a lead time, a score) that was revised over three to seven dated steps, each with its reason. A step with a "
        "figure has a bar to one scale: lighter for a figure that was replaced, dark for the latest, an outline for an option. A step may have no "
        "figure (a survey, a decision still open). \"mark\" draws a dashed line for what the figure is weighed against, in the same unit.",
        "The changes add up from a start to an end (use waterfall), the figure is measured at regular intervals (use line_chart), the amounts belong "
        "to different items (use chart_callout), or fewer than three steps have a figure (use chevron_flow).",
        {"steps": S("list", required=True, min_items=3, max_items=7, fields={"date": 16, "name": 22, "figure": 16, "text": 70},
                    screen={"fields": {"text": 45}}),
         "mark": S("number"), "mark_label": S(max_chars=36, screen="same"), "words": S("dict")},
        {"title": "Supplier set-up fell from 42 days to 19; the target is 15",
         "steps": [{"date": "Jan", "name": "First count", "value": 42, "figure": "42 days", "text": "Six forms, sent one after the other"},
                   {"date": "Mar", "name": "One form", "value": 35, "figure": "35 days", "text": "Six forms merged into one"},
                   {"date": "Apr", "name": "Portal agreed", "text": "Finance and purchasing signed off"},
                   {"date": "Jun", "name": "Online portal", "value": 24, "figure": "24 days", "text": "Suppliers enter their own details"},
                   {"date": "Sep", "name": "Bank check", "value": 19, "figure": "19 days", "text": "Account checked at entry"}],
         "mark": 15, "mark_label": "Target: 15 days", "source": "Placeholder data"})
def number_journey(d: Deck, s, c):
    d.header(s, c)
    y0, screen, steps = library.BODY_Y0, d.mode == "present", c["steps"]
    journey_input(c)
    has = [i for i, t in enumerate(steps) if t.get("value") is not None]
    # The last figure that is not an option is the latest one; the ones before it were replaced.
    firm = [i for i in has if steps[i].get("look") != "option"]
    look = {i: steps[i].get("look") or ("latest" if i == firm[-1] else "earlier") for i in has}
    words = {**WORDS, **(c.get("words") or {})}
    d.state_key(s, X0, y0 - 16, {LOOK[v] for v in look.values()}, {LOOK[k]: v for k, v in words.items()})
    mark, label = c.get("mark"), c.get("mark_label", "")
    body, head = d.shown(T_BODY), d.shown(T_HEAD)
    # The line's label stands in the last column when that has no bar, else in a margin of its own past the last bar.
    # Too long for one line, it breaks after its colon: the name of the line, then its figure.
    gutter = 0
    if mark is not None and steps[-1].get("value") is not None:
        gutter = 150 if screen else 132
    right = X1 - gutter
    def told(w):
        name, colon, figure = label.partition(": ")
        return [[(name + ":", B)], [(figure, B)]] if colon and bold_lines(label, w, body, font) > 1 else [[(label, B)]]
    cw = (right - X0) // len(steps) // 8 * 8      # whole grid steps, so every gap between bars is the same
    font = d.t.get("font") or "Calibri"
    # Dates and figures take the smaller size together when one of them is too wide for its column.
    size = T_HEAD if max(bold_width(str(t.get(k) or ""), head, font) for t in steps for k in ("date", "figure")) <= cw - 12 else T_BODY
    head = d.shown(size)
    for k, t in enumerate(steps, 1):
        for key in ("date", "figure"):
            if t.get(key) and bold_width(str(t[key]), head, font) > cw - 6:
                raise ValueError(f'step {k}: "{t[key]}" does not fit the width of its column with {len(steps)} steps; shorten it, name the unit once in the title, or use fewer steps')
    name_lines = max(bold_lines(t["name"], cw - 16, body, font) for t in steps)
    text_lines = max(bold_lines(t.get("text") or "", cw - 20, body, font) for t in steps)
    line_h = body * 1.6
    text_h = 52 + (name_lines + text_lines) * line_h
    base, top = BODY_Y1 - text_h, y0 + 56
    scale = (base - top) / max([steps[i]["value"] for i in has] + [mark or 0])
    bw = min(cw - 40, 152)
    my = base - mark * scale if mark is not None else None
    boxes = []
    for i in has:
        x, h = X0 + i * cw, steps[i]["value"] * scale
        if h >= 1:
            d.state_box(s, x, base - h, bw, h, LOOK[look[i]])
        fy = base - h - 32
        if my is not None and fy - 2 < my < base - h - 2:      # the line would run through this figure: it stops beside it
            boxes.append((x - 4, x + bold_width(steps[i]["figure"], head, font) + 10))
        d.text(s, x, fy, cw - 6, 28, [[(steps[i]["figure"], B)]], size=size, anchor="b", fit=False)
    if my is not None:
        cuts = [(a, b, None) for a, b in boxes]
        cuts += [(X0 + i * cw, X0 + i * cw + bw, "page") for i in has if look[i] == "latest" and steps[i]["value"] * scale > base - my + 2]
        at = X0
        for a, b, colour in sorted(cuts):
            if a > at:
                d.line(s, at, my, a, my, color="ink", w=1.5, dash=True)
            if colour:
                d.line(s, a, my, b, my, color=colour, w=1.5, dash=True)
            at = b
        if at < right:
            d.line(s, at, my, right, my, color="ink", w=1.5, dash=True)
        if gutter:
            d.text(s, right + 8, my - 40, gutter - 8, 80, told(gutter - 12), size=T_BODY, anchor="m", fit=False)
        else:
            d.text(s, right - cw, my - 54, cw, 50, told(cw - 4), size=T_BODY, align="r", anchor="b", fit=False)
    d.line(s, X0, base, right, base, color="ink")
    for i, t in enumerate(steps):
        x = X0 + i * cw
        d.text(s, x, base + 8, cw - 12, 28, [[(t["date"], B)]], size=size, anchor="m", fit=False)
        d.text(s, x, base + 38, cw - 12, name_lines * line_h + 2, [[(t["name"], B)]], size=T_BODY, anchor="t", fit=False)
        if t.get("text"):
            d.text(s, x, base + 44 + name_lines * line_h, cw - 16, text_lines * line_h + 4, t["text"], size=T_BODY, color="muted", anchor="t", fit=False)
