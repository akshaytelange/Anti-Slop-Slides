"""Four layouts a status or review deck needs and the library did not have.

  gantt_weeks        tasks as bars on a week scale, under the quarters or months they fall in
  coverage_marks     one mark for every item in each group, filled when it is covered
  progress_to_total  for each item, how much of its total is done
  ranked_bars_long   twenty or more items ranked on one scale, in two columns

All four are drawn to scale from the numbers in the spec, in the pre-read and the presentation
version. Example content is made up.
"""
from __future__ import annotations

from kit import BODY_W, BODY_Y0, BODY_Y1, T_BODY, T_CAPTION, T_HEAD, X0, X1, Deck
from library import S, layout, mid, on_screen

import kit

B = {"bold": True}


def _is_num(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool)


# ------------------------------------------------------------------ a plan by the week
@layout("gantt_weeks", "Tasks by the week, under their quarters", "Process",
        "Which task runs in which weeks, what overlaps, and where are we today?",
        "Four to ten tasks or workstreams with a start week and an end week, over one to four periods (quarters or months) whose "
        "weeks are counted in one run. Optional: a group name that repeats down the rows, one dated milestone a row, and a line "
        "for today. The title names the task or the date that matters, and that row takes the accent.",
        "Three to five phases with what each delivers (use roadmap), dates without durations (use timeline), or more than ten rows "
        "(group them into workstreams first, or split the plan by workstream).",
        {"periods": S("list", required=True, min_items=1, max_items=4, fields={"name": 14},
                      note="Each with \"weeks\": how many weeks it holds. Weeks are numbered in one run from 1 across the periods"),
         "rows": S("list", required=True, min_items=4, max_items=10, fields={"name": 34, "group": 18, "label": 18},
                   note="Each with \"start\" and \"end\" (week numbers, inclusive); optional \"milestone\" (a week number) and \"highlight\": true"),
         "today": S("int", note="Week number where the today line is drawn"),
         "today_label": S(max_chars=16), "milestone_label": S(max_chars=30)},
        {"title": "The booking system goes live in week 20; staff training is the only task that cannot slip",
         "periods": [{"name": "Q1", "weeks": 13}, {"name": "Q2", "weeks": 13}],
         "rows": [{"group": "System", "name": "Choose the supplier", "start": 1, "end": 4},
                  {"group": "System", "name": "Configure the booking rules", "start": 5, "end": 12},
                  {"group": "System", "name": "Move patient records", "start": 10, "end": 16},
                  {"group": "People", "name": "Train reception staff", "start": 15, "end": 19, "highlight": True},
                  {"group": "People", "name": "Write to patients", "start": 14, "end": 20},
                  {"group": "Go-live", "name": "Two clinics first", "start": 20, "end": 22, "milestone": 20},
                  {"group": "Go-live", "name": "All clinics", "start": 23, "end": 26}],
         "today": 9, "today_label": "Today", "milestone_label": "Go-live, week 20",
         "source": "Project plan (placeholder data)"})
def gantt_weeks(d: Deck, s, c):
    d.header(s, c)
    big = on_screen(d)
    rows, periods = c["rows"], c["periods"]
    total = sum(int(p["weeks"]) for p in periods)
    groups = any(mid(r, "group") for r in rows)
    gw = (132 if big else 112) if groups else 0
    nw = 300 if big else 272
    gx0 = X0 + gw + nw + 8                       # where the week scale starts
    ww = (X1 - gx0) / total
    y = BODY_Y0
    ph, wh = 32, 24
    x = gx0
    week = 1
    starts = []
    for i, p in enumerate(periods):
        pw = ww * int(p["weeks"])
        d.tbox(s, x, y, pw, ph, [[(p["name"], B)]], fill="chip", line=None, size=T_BODY, align="c", radius=0, pad=4)
        every = 1 if ww >= 34 else (2 if ww >= 20 else 4)
        for k in range(int(p["weeks"])):
            if (week + k - 1) % every == 0:
                d.text(s, x + k * ww, y + ph + 2, ww, wh, str(week + k), size=T_CAPTION, color="muted", align="c", anchor="m", fit=False)
        if i:
            starts.append(x)
        week += int(p["weeks"])
        x += pw
    top = y + ph + wh + 8
    foot = 28 if (mid(c, "milestone_label") and any(r.get("milestone") for r in rows)) else 0
    room = (BODY_Y1 - foot - top) / len(rows)
    rh = next((v for v in (72.0, 56.0, 40.0) if v <= room), room)   # row pitches that keep every gap between bars on the 8 px grid
    bh = 24.0 if rh >= 40 else max(8.0, rh - 12)
    d.line(s, X0, top, X1, top, color="ink")
    last_group = None
    for i, r in enumerate(rows):
        ry = top + i * rh
        on = bool(r.get("highlight"))
        g = mid(r, "group")
        if groups and g != last_group:
            if i:
                d.line(s, X0, ry, X1, ry, color="muted")
            d.text(s, X0, ry, gw - 8, rh, [[(g, B)]], size=T_BODY, color="muted", anchor="m")
            last_group = g
        elif i:
            d.line(s, X0 + gw, ry, X1, ry)
        d.text(s, X0 + gw, ry, nw - 8, rh, [[(r["name"], B if on else {})]], size=T_BODY, color="accent" if on else "ink", anchor="m")
        a, b = int(r["start"]), int(r["end"])
        bx, bw = gx0 + (a - 1) * ww, max(ww * (b - a + 1), 6)
        d.box(s, bx, ry + (rh - bh) / 2, bw, bh, fill="accent" if on else "grey", radius=0)
        if mid(r, "label") and bx + bw + 8 + 120 <= X1:
            d.text(s, bx + bw + 8, ry, X1 - bx - bw - 8, rh, r["label"], size=T_CAPTION, color="muted", anchor="m", fit=False)
        m = r.get("milestone")
        if _is_num(m):
            from pptx.enum.shapes import MSO_SHAPE
            mx = gx0 + (m - 1) * ww
            d.box(s, mx - 9, ry + rh / 2 - 9, 18, 18, fill="ink", shape=MSO_SHAPE.DIAMOND)
    end = top + len(rows) * rh
    d.line(s, X0, end, X1, end, color="ink")
    for sx in starts:                               # where one period ends and the next begins
        d.line(s, sx, y, sx, end, color="muted")
    t = c.get("today")
    if _is_num(t) and 1 <= t <= total:
        tx = gx0 + (t - 0.5) * ww
        d.line(s, tx, y + ph + wh, tx, end, color="ink", w=1.25, dash=True)
        d.text(s, tx + 6, top + 2, 120, 20, mid(c, "today_label", "Today"), size=T_CAPTION, color="ink", fit=False)
    if foot:
        from pptx.enum.shapes import MSO_SHAPE
        d.box(s, X0 + gw, end + 10, 14, 14, fill="ink", shape=MSO_SHAPE.DIAMOND)
        d.text(s, X0 + gw + 22, end + 4, 420, 24, c["milestone_label"], size=T_CAPTION, color="muted", anchor="m", fit=False)


# ------------------------------------------------------------------ who is covered, group by group
@layout("coverage_marks", "One mark for each item in a group, filled when it is covered", "Numbers",
        "In each area, how many are there and how many have we covered?",
        "Three to eight groups (areas, functions, regions, sites) of up to twenty items each (stakeholders, plants, teams, "
        "contracts), where the reader wants to see both how many there are and how many are covered: met, trained, signed, live. "
        "One circle an item, filled when covered, so small groups and large ones are read at the same glance. The group the title "
        "is about takes the accent.",
        "A group has more than twenty items (use progress_to_total), the items differ in size and size matters (use share_bars or "
        "progress_to_total with amounts), or only one share is the message (use waffle or big_number).",
        {"groups": S("list", required=True, min_items=3, max_items=8, fields={"name": 28, "note": 60},
                     note="Each with \"total\" (1 to 20) and \"covered\" (0 to total); \"highlight\": true on the group the title is about"),
         "covered_label": S(max_chars=20), "open_label": S(max_chars=20), "group_label": S(max_chars=20)},
        {"title": "We have met 21 of 34 clinic managers; the south region is the gap, with 2 of 9",
         "group_label": "Region", "covered_label": "Met", "open_label": "Not yet met",
         "groups": [{"name": "North", "total": 8, "covered": 7, "note": "Last one booked for next week"},
                    {"name": "East", "total": 6, "covered": 5, "note": "One on leave until May"},
                    {"name": "West", "total": 11, "covered": 7, "note": "Four new managers since March"},
                    {"name": "South", "total": 9, "covered": 2, "note": "No regional lead to arrange the visits", "highlight": True}],
         "source": "Visit log (placeholder data)"})
def coverage_marks(d: Deck, s, c):
    d.header(s, c)
    big = on_screen(d)
    gs = c["groups"]
    name_w = 232 if big else 208
    fig_w = 128 if big else 112
    most = max(int(g["total"]) for g in gs)
    notes = any(mid(g, "note") for g in gs)
    rad = 11 if most <= 12 else 8
    step = rad * 2 + 7                              # closer than the review's touch distance: one row of marks reads as one
    marks_w = most * step + 16
    x_m = X0 + name_w
    x_f = x_m + marks_w
    x_n = x_f + fig_w + 8
    if notes and X1 - x_n < 200:                    # no room for notes beside long rows of marks
        notes = False
    y = BODY_Y0
    head = 36
    d.text(s, X0 + 12, y, name_w - 12, head, [[(mid(c, "group_label"), B)]], size=T_BODY, color="muted", anchor="m")
    d.circle(s, x_m + rad, y + head / 2, rad, fill="ink")
    lw = kit.bold_width(mid(c, "covered_label", "Covered"), d.shown(T_BODY)) + 24
    d.text(s, x_m + 2 * rad + 8, y, lw, head, mid(c, "covered_label", "Covered"), size=T_BODY, color="muted", anchor="m", fit=False)
    d.circle(s, x_m + 2 * rad + 8 + lw + rad, y + head / 2, rad, fill="card", line="ink")
    d.text(s, x_m + 4 * rad + 16 + lw, y, 240, head, mid(c, "open_label", "Not yet"), size=T_BODY, color="muted", anchor="m", fit=False)
    y += head
    d.line(s, X0, y, X1, y, color="ink")
    rh = min(120.0, (BODY_Y1 - y) / len(gs))
    for i, g in enumerate(gs):
        ry = y + i * rh
        on = bool(g.get("highlight"))
        if on:
            d.box(s, X0, ry + 1, X1 - X0, rh - 2, fill="tint", radius=0)
        elif i and not gs[i - 1].get("highlight"):
            d.line(s, X0, ry, X1, ry)
        col = "accent" if on else "ink"
        d.text(s, X0 + 12, ry + 6, name_w - 20, rh - 12, [[(g["name"], B)]], size=T_HEAD, anchor="m")
        tot, cov = int(g["total"]), int(g["covered"])
        for q in range(tot):
            d.circle(s, x_m + rad + q * step, ry + rh / 2, rad, fill=col if q < cov else "card", line=None if q < cov else col)
        d.text(s, x_f, ry + 6, fig_w, rh - 12, [[(f"{cov} of {tot}", B)]], size=T_HEAD, color=col, anchor="m", fit=False)
        if notes and mid(g, "note"):
            d.text(s, x_n, ry + 6, X1 - x_n - 8, rh - 12, g["note"], size=T_BODY, color="muted" if not on else "ink", anchor="m")
    end = y + rh * len(gs)
    d.line(s, X0, end, X1, end, color="ink")


# ------------------------------------------------------------------ how much of each total is done
@layout("progress_to_total", "For each item, how much of its total is done", "Numbers",
        "How far is each one towards its own total?",
        "Three to eight items (workstreams, sites, budgets, targets), each with an amount done and a total, where the reader "
        "compares how far each has got. Every track has the same length and fills to the share done; the amounts are written "
        "beside it, so a small total and a large one are both readable. The item the title is about takes the accent.",
        "The totals themselves are the message (use chart_callout or rising_bars_ask), there is one total only (use big_number or "
        "waffle), or the items are counted one by one and few (use coverage_marks).",
        {"items": S("list", required=True, min_items=3, max_items=8, fields={"name": 30, "figure": 24, "note": 50},
                    note="Each with numeric \"done\" and \"total\"; \"figure\" is the amounts as written (\"45 of 60 sites\"); \"highlight\": true on the one the title is about"),
         "item_label": S(max_chars=20), "done_label": S(max_chars=24)},
        {"title": "Four of five workstreams are past halfway; record transfer is at 20%",
         "item_label": "Workstream", "done_label": "Done so far",
         "items": [{"name": "Supplier contract", "done": 9, "total": 10, "figure": "9 of 10 clauses agreed"},
                   {"name": "Booking rules", "done": 45, "total": 60, "figure": "45 of 60 rules set up"},
                   {"name": "Staff training", "done": 66, "total": 110, "figure": "66 of 110 staff trained"},
                   {"name": "Patient letters", "done": 5200, "total": 9000, "figure": "5,200 of 9,000 sent"},
                   {"name": "Record transfer", "done": 8, "total": 40, "figure": "8 of 40 batches moved", "highlight": True}],
         "source": "Project tracker (placeholder data)"})
def progress_to_total(d: Deck, s, c):
    d.header(s, c)
    big = on_screen(d)
    items = c["items"]
    name_w = 280 if big else 256
    pct_w = 88
    fig_w = 300 if big else 264
    x_t = X0 + name_w
    tw = X1 - x_t - pct_w - fig_w - 16
    y = BODY_Y0
    head = 32
    d.text(s, X0 + 12, y, name_w - 12, head, [[(mid(c, "item_label"), B)]], size=T_BODY, color="muted", anchor="m")
    d.text(s, x_t, y, tw, head, [[(mid(c, "done_label"), B)]], size=T_BODY, color="muted", anchor="m")
    y += head
    d.line(s, X0, y, X1, y, color="ink")
    rh = min(96.0, (BODY_Y1 - y) / len(items))
    bh = min(28.0, rh - 20)
    for i, it in enumerate(items):
        ry = y + i * rh
        on = bool(it.get("highlight"))
        if i:
            d.line(s, X0, ry, X1, ry)
        share = max(0.0, min(1.0, float(it["done"]) / float(it["total"])))
        col = "accent" if on else "ink"
        d.text(s, X0 + 12, ry + 6, name_w - 20, rh - 12, [[(it["name"], B)]], size=T_HEAD, color=col, anchor="m")
        by = ry + (rh - bh) / 2
        d.box(s, x_t, by, tw, bh, fill="chip", line="line", radius=0)
        if share > 0:
            d.box(s, x_t, by, max(4, tw * share), bh, fill="accent" if on else "grey", radius=0)
        d.text(s, x_t + tw + 12, ry + 6, pct_w - 12, rh - 12, [[(f"{share:.0%}", B)]], size=T_HEAD, color=col, anchor="m", fit=False)
        sub = mid(it, "note")
        fx = x_t + tw + pct_w + 8
        d.text(s, fx, ry + 6, fig_w, (rh - 12) / 2 if sub else rh - 12, mid(it, "figure", f"{it['done']:g} of {it['total']:g}"), size=T_BODY,
               anchor="b" if sub else "m")
        if sub:
            d.text(s, fx, ry + rh / 2 + 2, fig_w, rh / 2 - 8, sub, size=T_CAPTION, color="muted", anchor="t")
    end = y + rh * len(items)
    d.line(s, X0, end, X1, end, color="ink")


# ------------------------------------------------------------------ many items on one scale
@layout("ranked_bars_long", "Twenty or more items ranked on one scale", "Numbers",
        "Where does every one of them stand, from highest to lowest?",
        "Twelve to forty items of one kind (states, branches, products, suppliers) with one amount each, where the reader looks "
        "up their own and the title names the few that matter. The bars run in two columns on one scale, highest first; the "
        "named items take the accent, and an optional line marks the average or the target.",
        "Fewer than twelve items (use chart_callout, which has room for an insight), the items sit on a map and place matters "
        "(use tile_map), or two amounts an item are compared (use dumbbell or range_bars).",
        {"items": S("list", required=True, min_items=12, max_items=40, fields={"name": 22, "figure": 10},
                    note="Each with a numeric \"value\"; drawn highest first; \"highlight\": true on up to three the title names"),
         "unit": S(max_chars=40), "mark": S("int", note="A value drawn as a line across both columns, such as the average or the target"),
         "mark_label": S(max_chars=24)},
        {"title": "Missed visits run from 2% to 19% of bookings; Harbour and Mill Lane are twice the average",
         "unit": "Missed visits as a share of bookings, %", "mark": 8, "mark_label": "Average 8%",
         "items": [{"name": n, "value": v, **({"highlight": True} if n in ("Harbour", "Mill Lane") else {})} for n, v in (
             ("Harbour", 19), ("Mill Lane", 17), ("Old Town", 13), ("Eastgate", 12), ("Quarry Road", 11), ("Kingsway", 11), ("Ferry Point", 10),
             ("Northfield", 9), ("Abbey", 9), ("Westbrook", 8), ("Canal Side", 8), ("Orchard", 8), ("High Cross", 7), ("Riverside", 7),
             ("Market Street", 6), ("Hillview", 6), ("Station Road", 5), ("Parkside", 5), ("Lakeside", 4), ("Meadow", 4), ("St Anne's", 3),
             ("Green Lane", 3), ("Bridge End", 2), ("Fairview", 2))],
         "source": "Clinic booking system, last quarter (placeholder data)"})
def ranked_bars_long(d: Deck, s, c):
    d.header(s, c)
    big = on_screen(d)
    items = sorted(c["items"], key=lambda it: -float(it["value"]))
    n = len(items)
    per = (n + 1) // 2
    gap = 48
    cw = (BODY_W - gap) / 2
    name_w = 176 if big else 152
    fig_w = 64
    y = BODY_Y0
    if mid(c, "unit"):
        d.text(s, X0, y, BODY_W, 24, c["unit"], size=T_BODY, color="muted", anchor="m")
        y += 32
    rh = min(32.0, (BODY_Y1 - y) / per)
    bh = max(8.0, min(18.0, rh - 8))
    vmax = max(float(it["value"]) for it in items) or 1.0
    size = T_BODY if rh >= 26 else T_CAPTION
    track = cw - name_w - fig_w - 8
    mark = c.get("mark")
    mark_x = track * float(mark) / vmax if _is_num(mark) and 0 < mark <= vmax else None
    for k, it in enumerate(items):
        col_i, row = divmod(k, per)
        x = X0 + col_i * (cw + gap)
        ry = y + row * rh
        on = bool(it.get("highlight"))
        d.text(s, x, ry, name_w - 8, rh, [[(it["name"], B if on else {})]], size=size, color="accent" if on else "ink", anchor="m", fit=False)
        bw = max(3.0, track * float(it["value"]) / vmax)
        d.box(s, x + name_w, ry + (rh - bh) / 2, bw, bh, fill="accent" if on else "grey", radius=0)
        fig = str(mid(it, "figure", f"{it['value']:g}"))
        fw = kit.bold_width(fig, d.shown(size)) + 6
        fx = x + name_w + bw + 6
        if mark_x is not None and fx < x + name_w + mark_x + 3 < fx + fw + 3:     # the figure would sit on the mark line: move it past the line
            fx = x + name_w + mark_x + 6
        d.text(s, fx, ry, fw, rh, [[(fig, B if on else {})]], size=size, color="accent" if on else "ink", anchor="m", fit=False, wrap=False)
    if _is_num(mark) and 0 < mark <= vmax:
        for col_i in range(2):
            rows_here = per if col_i == 0 else n - per
            mx = X0 + col_i * (cw + gap) + name_w + track * float(mark) / vmax
            d.line(s, mx, y - 2, mx, y + rows_here * rh + 2, color="ink", dash=True)
        if mid(c, "mark_label"):
            lx = X0 + cw + gap + name_w + track * float(mark) / vmax
            last = y + (n - per) * rh
            if last + 24 <= BODY_Y1:
                d.text(s, lx + 6, last + 2, 200, 22, c["mark_label"], size=T_CAPTION, color="ink", fit=False)
