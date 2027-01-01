"""Two layouts a review or status deck needs.

  summary_panel      the summary as one filled panel: two to four points side by side, each led by its figure
  projects_by_stage  every item of a portfolio as a bar to scale, grouped by the stage it has reached

Both are drawn in the pre-read and the presentation version. Example content is made up.
"""
from __future__ import annotations

from kit import BODY_Y1, T_BODY, T_CAPTION, T_HEAD, X0, X1, Deck, est_lines, figure_size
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
