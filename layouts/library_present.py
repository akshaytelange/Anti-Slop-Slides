"""Presentation layouts: compositions made for a screen, not a page.

Each shows one idea, fills the slide and reads from the back of a room. They
are what the pre-read layouts turn into in the presentation version of a deck
(see modes.py, STAGE), and can be used directly in any deck. Their capacity is
already the projected capacity, so it is not reduced again.
"""
from __future__ import annotations

import math

from kit import BODY_H, BODY_W, BODY_Y0, BODY_Y1, T_BODY, T_CAPTION, T_HEAD, T_TITLE, X0, X1, Deck, est_lines, figure_size, figure_width
from library import B, S, _hot, _ramp, centred_top, layout

FAMILY = "Presentation"
MUTED = {"color": "muted"}


def _display(*texts, width=400):
    """Big figures share one size on a slide: the largest at which every one fits its width whole."""
    return min(figure_size(str(t), width) for t in texts)


@layout("from_to", "One measure, from and to", FAMILY,
        "What changed, in one figure?",
        "A change that one measure sums up: a before value and an after value, with a line on each state.",
        "Several measures matter equally (use stage_points) or there is no before value (use stage_number).",
        {"label": S(max_chars=36), "from_value": S(required=True, max_chars=12), "to_value": S(required=True, max_chars=12),
         "before": S(max_chars=80), "now": S(max_chars=80)},
        {"title": "One intake form cut supplier onboarding from six weeks to ten days",
         "label": "Time to onboard", "from_value": "42 days", "to_value": "10 days",
         "before": "Five teams each asked the supplier for documents.", "now": "One form, one owner, checks in parallel.",
         "source": "Pilot tracker, Jan to Mar 2027 (placeholder data)"})
def from_to(d: Deck, s, c):
    d.header(s, c)
    size = _display(c["from_value"], c["to_value"], width=(BODY_W - 96) / 2)
    states = bool(c.get("before") or c.get("now"))
    band = 232 if states else BODY_H
    half = (BODY_W - 96) / 2
    # The two notes are as tall as their text; what is left over is shared above and below the picture.
    lines = max(est_lines(str(c.get(k) or ""), half - 64, d.shown(T_HEAD)) for k in ("before", "now"))
    ph = max(120, 80 + lines * d.shown(T_HEAD) * 1.75 + 24) // 8 * 8 if states else 0
    y0 = centred_top(band + 16 + ph) if states else BODY_Y0
    if y0 == BODY_Y0 and states:
        # Too little room to centre: the two figures take the spare height, and the notes stay as tall as their text.
        band = max(band, BODY_Y1 - BODY_Y0 - 16 - ph)
    if c.get("label"):
        d.text(s, X0, y0, BODY_W, 32, c["label"], size=T_HEAD, color="muted")
    y = y0 + 40
    d.text(s, X0, y, half, band - 40, c["from_value"], size=size, bold=True, color="muted", anchor="m", fit=False)
    d.arrow(s, X0 + half, y + (band - 40) / 2, X0 + half + 72, y + (band - 40) / 2, color="muted", w=3)
    d.text(s, X0 + half + 96, y, half, band - 40, c["to_value"], size=size, bold=True, color="accent", anchor="m", fit=False)
    if states:
        py = y0 + band + 16
        for i, (lab, key, fill, pill) in enumerate((("Before", "before", "panel", "muted"), ("Now", "now", "tint", "accent"))):
            x = X0 + i * (half + 96)
            d.box(s, x, py, half, ph, fill=fill)
            d.pill(s, x + 32, py + 24, lab, fill=pill)
            d.text(s, x + 32, py + 64, half - 64, ph - 80, c.get(key) or "", size=T_HEAD)


@layout("stage_number", "One figure, full width", FAMILY,
        "What is the one number?",
        "One figure that carries the slide, with what it measures and up to three inputs behind it.",
        "The audience must follow the arithmetic line by line; that belongs in the pre-read (big_number).",
        {"number": S(required=True, max_chars=12), "number_label": S(required=True, max_chars=50), "formula": S(max_chars=44),
         "working": S("list", max_items=3, fields={"label": 30, "value": 12})},
        {"title": "The pilot saves about 1,280 staff hours a year across two categories",
         "number": "1,280", "number_label": "staff hours saved a year", "formula": "160 x (11.5 - 3.5)",
         "working": [{"label": "Suppliers a year", "value": "160"}, {"label": "Hours each, before", "value": "11.5"},
                     {"label": "Hours each, now", "value": "3.5"}],
         "source": "Process timing study and pilot tracker (placeholder data)"})
def stage_number(d: Deck, s, c):
    d.header(s, c)
    work = c.get("working") or []
    ph = 312 if work else BODY_H
    d.box(s, X0, BODY_Y0, BODY_W, ph, fill="tint")
    nw = 560
    d.text(s, X0 + 48, BODY_Y0, nw, ph, c["number"], size=_display(c["number"], width=nw), bold=True, color="accent", anchor="m", fit=False)
    d.text(s, X0 + 48 + nw + 32, BODY_Y0 + 48, BODY_W - nw - 128, ph - 96,
           [[(c["number_label"], B)]] + ([[(c["formula"], MUTED)]] if c.get("formula") else []), size=T_TITLE, anchor="m", gap=12)
    if work:
        y = BODY_Y0 + ph + 16
        w = BODY_W / len(work)
        for i, it in enumerate(work):
            x = X0 + i * w
            if i:
                d.line(s, x, y + 16, x, BODY_Y1 - 16)
            d.text(s, x + (32 if i else 0), y, w - 48, BODY_Y1 - y, [[(str(it["value"]), {"bold": True, "size": T_TITLE})], [(it["label"], MUTED)]],
                   size=T_HEAD, anchor="m", gap=4)


@layout("stage_steps", "Steps at full height", FAMILY,
        "What are the steps, at a glance?",
        "Three to five steps in order. Each is a name with one figure or one phrase, and may add a second line and its dates. "
        "A longer process is shown a few steps at a time under a small row of all its steps.",
        "The audience needs the detail of every step in writing (use chevron_flow or roadmap in the pre-read).",
        {"steps": S("list", required=True, min_items=3, max_items=5, fields={"name": 18, "big": 6, "text": 48, "more": 60, "when": 22}),
         "highlight": S("int", note="1-based number of the step the title is about; it carries the accent. Left out, the step the title names gets it, or none"),
         "all_steps": S("strings", max_items=8, item_chars=18, note="Names of every step of a longer process, when this slide shows only some of them"),
         "first": S("int", note="1-based place, in all_steps, of this slide's first step")},
        {"title": "A supplier now moves from form to first order in five steps",
         "steps": [{"name": "Submit form", "big": "1", "text": "online form", "more": "All documents uploaded once"},
                   {"name": "Route", "text": "Owner checks it is complete", "more": "Sent to three teams at once"},
                   {"name": "Check", "big": "3", "text": "checks at once", "more": "Finance, quality and legal"},
                   {"name": "Approve", "text": "Category head signs", "more": "Owner tells the supplier"},
                   {"name": "First order", "big": "10", "text": "days median", "more": "Supplier is live in the system"}],
         "source": "Pilot process map (placeholder data)"})
def stage_steps(d: Deck, s, c):
    d.header(s, c)
    steps = c["steps"]
    n, overlap, gap = len(steps), 16, 16
    cw = (BODY_W - gap * (n - 1)) / n
    hot = _hot(c, n)
    shades = _ramp(d, n, hot)
    names = c.get("all_steps") or []
    strip = len(names) > n
    if strip:
        # The whole process, small: the steps on this slide in full tone, the others pale.
        first = max(0, int(c.get("first") or 1) - 1)
        m, sh = len(names), 48
        w = (BODY_W + overlap * (m - 1)) / m
        for i, name in enumerate(names):
            here = first <= i < first + n
            fill = ("accent" if i - first == hot else ("grey", -0.12)) if here else "panel"
            d.chevron(s, X0 + i * (w - overlap), BODY_Y0, w, sh, name, fill=fill, first=i == 0, overlap=overlap,
                      color="FFFFFF" if here and i - first == hot else ("ink" if here else "muted"), size=T_CAPTION)
        y = BODY_Y0 + sh + 16
    else:
        ch = 96
        w = (BODY_W + overlap * (n - 1)) / n
        for i, st in enumerate(steps):
            d.chevron(s, X0 + i * (w - overlap), BODY_Y0, w, ch, st["name"], fill=shades[i], first=i == 0, overlap=overlap,
                      color="FFFFFF" if i == hot else "ink")
        y = BODY_Y0 + ch + 16
    h = BODY_Y1 - y
    inner = cw - 48
    # One figure size for every step: the largest at which the longest one ("45 min") stays on one line.
    big = min([figure_size(str(st["big"]), inner, sizes=(48, 36)) for st in steps if st.get("big")] or [48])
    # The phrase is as large as the longest one allows in three lines; the same size in every card.
    large = all(est_lines(str(st.get("text") or ""), inner, 28, True) <= 3 for st in steps if not st.get("big"))
    for i, st in enumerate(steps):
        on = i == hot
        x = X0 + i * (cw + gap)
        d.box(s, x, y, cw, h, fill="tint" if on else "card", line=None if on else "line")
        top = y + 24
        if strip:
            d.text(s, x + 24, top, inner, 32, f"{first + i + 1}  {st['name']}", size=T_HEAD, bold=True, color="accent" if on else "muted")
            top += 40
        if st.get("when"):
            d.text(s, x + 24, top, inner, 28, st["when"], size=T_BODY, bold=True, color="muted")
            top += 36
        foot = y + h - 24
        paras = []
        if st.get("big"):
            paras.append([(str(st["big"]), {"bold": True, "size": big, "color": "accent" if on else "ink"})])
            if st.get("text"):
                paras.append([(st["text"], {"bold": True, "size": T_HEAD})])
        else:
            paras.append([(st.get("text") or "", {"bold": True, "size": T_TITLE if large else T_HEAD})])
        if st.get("more"):
            paras.append([(st["more"], MUTED)])
        d.text(s, x + 24, top, inner, foot - top, paras, size=T_BODY, anchor="m", gap=12)


@layout("stage_points", "Two to four points, large", FAMILY,
        "What are the few points to remember?",
        "Two to four points, each one short line, with an optional figure. One point may be marked as the one that matters most.",
        "More than four points, or points that need their reasoning on the slide (use numbered_takeaways or text_points in the pre-read).",
        {"points": S("list", required=True, min_items=2, max_items=4, fields={"head": 90, "text": 64, "number": 12, "number_label": 22, "tag": 16}),
         "highlight": S("int", note="1-based index of the point that carries the accent")},
        {"title": "Queue time, not work time, explains the six-week onboarding",
         "points": [{"head": "31 of 42 days are spent waiting", "number": "74%", "number_label": "of elapsed time"},
                    {"head": "Suppliers send the same file three times", "number": "3.1", "number_label": "repeat requests"},
                    {"head": "No one owns the case end to end"},
                    {"head": "The pilot removed most of the waiting", "number": "10", "number_label": "days median"}],
         "highlight": 4, "source": "Process timing study and pilot tracker (placeholder data)"})
def stage_points(d: Deck, s, c):
    d.header(s, c)
    pts = c["points"]
    n, hi = len(pts), int(c.get("highlight") or 0) - 1
    gap = 16
    rh = (BODY_H - gap * (n - 1)) / n
    has_num = any(p.get("number") for p in pts)
    # Four rows put the figure beside its label, so the figure column is as wide as the longest
    # figure needs on one line ("£2.57m", "₹29.5 lakh"): a figure is never broken from its unit.
    fw = max([104] + [math.ceil(figure_width(str(p["number"]), 36) / 8) * 8 + 8 for p in pts if p.get("number")])
    nw = max(264, fw + (160 if rh < 136 else 32)) if has_num else 0
    for i, p in enumerate(pts):
        y, on = BODY_Y0 + i * (rh + gap), i == hi
        d.box(s, X0, y, BODY_W, rh, fill="tint" if on else "card", line=None if on else "line")
        lead = p.get("tag") or str(i + 1)
        tw = 56 if not p.get("tag") else 200
        d.text(s, X0 + 32, y, tw, rh, lead, size=T_HEAD, bold=True, color="muted", anchor="m")
        tx = X0 + 32 + tw + 16
        # A head that would run past its row beside a wide figure steps down one size instead of spilling.
        hw = X1 - tx - nw - 48
        hs = T_TITLE if all(est_lines(q["head"], hw, 28, True) <= (2 if rh < 136 else 3) for q in pts) else T_HEAD
        d.text(s, tx, y + 12, hw, rh - 24,
               [[(p["head"], {"bold": True, "size": hs})]] + ([[(p["text"], MUTED)]] if p.get("text") else []), size=T_HEAD, anchor="m", gap=4)
        if p.get("number"):
            x = X1 - nw
            d.line(s, x - 16, y + 16, x - 16, y + rh - 16)
            colour = "accent" if on else "ink"   # no point is coloured unless the title is about it
            if rh < 136:   # four rows: the figure and its label sit side by side
                d.text(s, x, y + 8, fw, rh - 16, p["number"], size=36, bold=True, color=colour, anchor="m", fit=False)
                d.text(s, x + fw + 8, y + 8, nw - fw - 32, rh - 16, p.get("number_label") or "", size=T_BODY, color="muted", anchor="m")
            else:
                d.text(s, x, y + 8, nw - 24, rh * 0.6 - 8, p["number"], size=36, bold=True, color=colour, anchor="b", fit=False)
                d.text(s, x, y + rh * 0.6 + 4, nw - 24, rh * 0.4 - 16, p.get("number_label") or "", size=T_BODY, color="muted")


@layout("stage_statement", "One statement: the decision or the answer", FAMILY,
        "What is the one thing we ask for, or the one answer?",
        "The moment in a talk when one sentence must stand alone: the decision asked for, the recommendation, the verdict.",
        "The audience also needs the list of actions on screen; that is the pre-read slide (next_steps).",
        {"label": S(max_chars=24), "statement": S(required=True, max_chars=110), "detail": S(max_chars=90)},
        {"title": "We ask for approval to extend the pilot to three more categories in May",
         "label": "Decision needed", "statement": "Approve the roll-out to three more categories from 1 May.",
         "detail": "No new budget. Each category names one case owner.",
         "source": "Draft plan (placeholder owners and dates)"})
def stage_statement(d: Deck, s, c):
    d.header(s, c)
    d.box(s, X0, BODY_Y0, BODY_W, BODY_H, fill="accent")
    if c.get("label"):
        d.text(s, X0 + 64, BODY_Y0 + 48, BODY_W - 128, 32, c["label"], size=T_HEAD, color="FFFFFF")
    d.text(s, X0 + 64, BODY_Y0 + 96, BODY_W - 256, BODY_H - 224, c["statement"], size=36, bold=True, color="FFFFFF", anchor="m", fit=False)
    if c.get("detail"):
        d.line(s, X0 + 64, BODY_Y1 - 112, X0 + 128, BODY_Y1 - 112, color="FFFFFF", w=1.5)
        d.text(s, X0 + 64, BODY_Y1 - 96, BODY_W - 128, 56, c["detail"], size=T_HEAD, color="FFFFFF")


@layout("stage_quote", "One quote, large", FAMILY,
        "What did they say, in their words?",
        "One real quote that the room should read in full, with who said it and at most one figure beside it.",
        "You have no real quote. Never write one yourself.",
        {"quote": S(required=True, max_chars=150), "who": S(required=True, max_chars=50),
         "number": S(max_chars=8), "number_text": S(max_chars=44)},
        {"title": "Suppliers describe onboarding as being asked the same question by five people",
         "quote": "[Placeholder quote. Replace with the supplier's own words from the interview notes.]",
         "who": "Supplier, packaging (placeholder)", "number": "27", "number_text": "of 40 suppliers named it first",
         "source": "Supplier interviews and pilot tracker (placeholder data)"})
def stage_quote(d: Deck, s, c):
    d.header(s, c)
    side = 304 if c.get("number") else 0
    w = BODY_W - (side + 16 if side else 0)
    d.box(s, X0, BODY_Y0, w, BODY_H, fill="tint")
    d.text(s, X0 + 48, BODY_Y0 + 32, 80, 64, "\u201C", size=36, bold=True, color="accent", fit=False)
    d.text(s, X0 + 48, BODY_Y0 + 104, w - 96, BODY_H - 232, c["quote"], size=T_TITLE, bold=True)
    d.line(s, X0 + 48, BODY_Y1 - 104, X0 + 112, BODY_Y1 - 104, color="muted", w=1.5)
    d.text(s, X0 + 48, BODY_Y1 - 88, w - 96, 56, c["who"], size=T_HEAD, color="muted")
    if side:
        x = X1 - side
        d.box(s, x, BODY_Y0, side, BODY_H, fill="card", line="line")
        d.text(s, x + 32, BODY_Y0 + 32, side - 64, BODY_H / 2 - 40, c["number"], size=36, bold=True, color="ink", anchor="b", fit=False)
        d.text(s, x + 32, BODY_Y0 + BODY_H / 2 + 8, side - 64, BODY_H / 2 - 40, c.get("number_text") or "", size=T_HEAD, color="muted")
