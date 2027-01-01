"""Four layouts a status or review deck needs and the library did not have.

  gantt              tasks as bars on a time scale you choose (days, weeks, months, quarters), with optional periods above and groups of rows
  coverage_marks     one mark for every item in each group, filled when it is covered
  progress_to_total  for each item, how much of its total is done
  ranked_bars_long   twenty or more items ranked on one scale, in two columns

All four are drawn to scale from the numbers in the spec, in the pre-read and the presentation
version. Example content is made up.
"""
from __future__ import annotations

from kit import BODY_W, BODY_Y0, BODY_Y1, T_BODY, T_CAPTION, T_HEAD, X0, X1, Deck
from library import S, centred_top, layout, mid, on_screen

import kit

B = {"bold": True}


def _is_num(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool)


# ------------------------------------------------------------------ a Gantt chart on any time scale
def gantt_total(c) -> int:
    """How many steps the time scale has: from the labels, else the periods, else "units"."""
    if c.get("unit_labels"):
        return len(c["unit_labels"])
    if c.get("periods"):
        return sum(p.get("units") for p in c["periods"] if isinstance(p.get("units"), int))
    return c.get("units") if isinstance(c.get("units"), int) else 0


@layout("gantt", "Gantt chart: tasks as bars on a time scale", "Process",
        "Which task runs when, what overlaps, and where are we today?",
        "Four to fourteen tasks or workstreams with a start and an end on one time scale. You choose the scale for the slide: "
        "\"units\" is how many steps it has (days, weeks, months, quarters, sprints) and \"unit_labels\" names them when numbers are not "
        "enough (\"Jan\", \"Feb\"). Optional: a band of periods above the scale (quarters over weeks, years over quarters, phases over "
        "sprints), a group name that repeats down the rows (workstream, owner, site), milestones on a row, a second bar for a task that stops and starts again, a lighter bar for provisional dates, and a line for today. Use the coarsest unit that shows the overlap: months when weeks add nothing. "
        "Colour has one meaning a slide. A plan: the accent is the row the title names. A progress report: give every row a "
        "\"state\" (done, in_progress, planned, late) and the bars take the theme colour, finished work the darkest, work under "
        "way lighter, planned work an outline and late work red, with a key under the chart; \"done_until\" draws the finished "
        "part of a bar that is under way. Rows run in the order of the work, first task at the top.",
        "Three to five phases with what each delivers (use roadmap), dates without durations (use timeline), or more than fourteen rows "
        "(group them into workstreams first, or split the plan by workstream).",
        {"units": S("int", note="How many steps the scale has (2 to 53). Leave out when \"unit_labels\" or \"periods\" give it"),
         "unit_labels": S("strings", min_items=2, max_items=24, item_chars=6, note="One short label a step, in place of numbers"),
         "periods": S("list", min_items=1, max_items=6, fields={"name": 14},
                      note="Optional band above the scale. Each with \"units\": how many steps it spans; together they cover the scale"),
         "rows": S("list", required=True, min_items=4, max_items=14, fields={"name": 34, "group": 18, "label": 18},
                   note="Each with \"start\" and \"end\" (step numbers from 1, inclusive); optional \"more_bars\" (a list of {start, end} for a task that stops and starts again), \"milestone\" (a step number, or a list of them; the diamond stands at the end of the bar's last step, at the start of its first step and in the middle of any other, and \"milestone_at\": \"start\", \"middle\" or \"end\" moves it), \"highlight\": true, \"provisional\": true for dates not yet agreed (lighter bar), and a short \"label\" beside the bar such as \"continues into next year\". For a progress report: \"state\" on every row (done, in_progress, planned or late) and optional \"done_until\" (the last finished step of a bar that is under way)"),
         "state_labels": S("row", fields={"done": 16, "in_progress": 16, "planned": 16, "late": 16}, note="Other words for the key of states"),
         "today": S("int", note="Step number where the today line is drawn"),
         "unit_name": S(max_chars=10, note="What one step is (\"Week\", \"Sprint\", \"Day\"), written beside the scale when the steps are numbers"),
         "today_label": S(max_chars=16), "milestone_label": S(max_chars=30, note="Words for the diamond in the key; \"Milestone\" when left out"),
         "provisional_label": S(max_chars=30, note="Words for the lighter bar in the key; \"Dates not yet agreed\" when left out")},
        {"title": "The booking system goes live in week 20; staff training is the only task that cannot slip",
         "periods": [{"name": "Q1", "units": 13}, {"name": "Q2", "units": 13}],
         "rows": [{"group": "System", "name": "Choose the supplier", "start": 1, "end": 4},
                  {"group": "System", "name": "Configure the booking rules", "start": 5, "end": 12},
                  {"group": "System", "name": "Move patient records", "start": 10, "end": 16},
                  {"group": "People", "name": "Train reception staff", "start": 15, "end": 19, "highlight": True},
                  {"group": "People", "name": "Write to patients", "start": 14, "end": 20},
                  {"group": "Go-live", "name": "Two clinics first", "start": 20, "end": 22, "milestone": 20},
                  {"group": "Go-live", "name": "All clinics", "start": 23, "end": 26, "provisional": True}],
         "today": 9, "today_label": "Today", "milestone_label": "Go-live, week 20",
         "source": "Project plan (placeholder data)"})
def gantt(d: Deck, s, c):
    d.header(s, c)
    big = on_screen(d)
    rows, periods = c["rows"], c.get("periods") or []
    labels = c.get("unit_labels") or []
    total = gantt_total(c)
    groups = any(mid(r, "group") for r in rows)
    gw = (132 if big else 112) if groups else 0
    nw = 300 if big else 272
    gx0 = X0 + gw + nw + 8                       # where the time scale starts
    ww = (X1 - gx0) / total
    ph, wh = (32 if periods else 0), 24
    # A short plan keeps its row height and stands in the middle of the space instead of leaving the lower half empty.
    foot0 = 28 if any(r.get("milestone") or r.get("provisional") or r.get("state") for r in rows) else 0
    room0 = (BODY_Y1 - foot0 - (BODY_Y0 + ph + wh + 8)) / len(rows)
    rh0 = next((v for v in (72.0, 64.0, 56.0, 48.0, 40.0) if v <= room0), room0)
    y = centred_top(ph + wh + 8 + rh0 * len(rows) + foot0)
    x = gx0
    starts = []
    for i, p in enumerate(periods):
        pw = ww * int(p["units"])
        d.tbox(s, x, y, pw, ph, [[(p["name"], B)]], fill="chip", line=None, size=T_BODY, align="c", radius=0, pad=4)
        if i:
            starts.append(x)
        x += pw
    need = 34 if not labels else max(34, 9 * max(len(str(v)) for v in labels) + 8)
    every = next(k for k in (1, 2, 4, 13) if ww * k >= need or k == 13)
    edges, at = [], 0                                # the labelling restarts in each period, so no label crosses a divider
    for p in periods or [{"units": total}]:
        edges.append((at, at + int(p["units"])))
        at += int(p["units"])
    for a0, a1 in edges:
        for k in range(a0, a1, every):
            room = ww * min(every, a1 - k)
            txt = str(labels[k]) if labels else str(k + 1)
            if room >= 9 * len(txt) + 4 and (every == 1 or k + every <= a1 or a1 == total):   # no stray label squeezed in before a divider
                d.text(s, gx0 + k * ww, y + ph + 2, room, wh, txt, size=T_CAPTION, color="muted",
                       align="c" if every == 1 else "l", anchor="m", fit=False)
    if mid(c, "unit_name") and not labels:           # 1, 2, 3 of what
        d.text(s, X0 + gw, y + ph + 2, nw - 16, wh, c["unit_name"], size=T_CAPTION, color="muted", align="r", anchor="m", fit=False)
    top = y + ph + wh + 8
    key = []                                         # the two marks that need a word: a milestone and a provisional bar
    if any(r.get("milestone") for r in rows):
        key.append(("milestone", mid(c, "milestone_label", "Milestone")))
    if any(r.get("provisional") and not r.get("highlight") for r in rows):
        key.append(("provisional", mid(c, "provisional_label", "Dates not yet agreed")))
    # A plan that reports progress colours each bar by its state, in the deck's own colour, and says so in a key.
    states = [kit.state_of(r.get("state")) for r in rows]
    by_state = any(states)
    foot = 28 if key or by_state else 0
    room = (BODY_Y1 - foot - top) / len(rows)
    rh = next((v for v in (72.0, 64.0, 56.0, 48.0, 40.0) if v <= room), room)   # row pitches that keep every gap between bars on the 8 px grid
    bh = 24.0 if rh >= 40 else max(8.0, rh - 12)
    d.line(s, X0, top, X1, top, color="ink")
    last_group = None
    left_labels, spans = [], []
    t = c.get("today")
    tx = gx0 + (t - 0.5) * ww if _is_num(t) and 1 <= t <= total else None
    quiet = kit.ramp(0, 1, light=0.6, accent=d.t.get("accent"))[0]    # a plain bar: a calm shade of the deck's own colour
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
        soft = bool(r.get("provisional")) and not on      # dates not yet agreed: a lighter bar with an outline
        st = states[i] or "planned"
        if by_state and not soft:
            upto = r.get("done_until")
            split = ww * (min(b, int(upto)) - a + 1) if _is_num(upto) and a <= upto and st != "done" else 0
            if split > 0:                              # the part already finished, then the rest in the row's own state
                d.state_box(s, bx, ry + (rh - bh) / 2, split, bh, "done")
            if bw - split > 0:
                d.state_box(s, bx + split, ry + (rh - bh) / 2, bw - split, bh, st)
        else:
            d.box(s, bx, ry + (rh - bh) / 2, bw, bh, fill="accent" if on else ("tint" if soft else quiet), line="muted" if soft else None, radius=0)
        lab_w = (9 * len(mid(r, "label")) + 8) if mid(r, "label") else 0
        spans.append([bx - 9, bx + bw + 9])               # what the row holds across the scale: its bar, label and diamond
        lx = bx + bw + 8
        if lab_w and tx and lx - 4 <= tx <= lx + lab_w:   # the today line would run through the words: they start after it
            lx = tx + 8
        if lab_w and lx + max(120, lab_w) <= X1:
            d.text(s, lx, ry, X1 - lx, rh, r["label"], size=T_CAPTION, color="muted", anchor="m", fit=False)
            spans[-1][1] = lx + lab_w
        elif lab_w:
            left_labels.append((i, bx, ry, r["label"]))
        for extra in r.get("more_bars") or []:              # a task that stops and starts again: further bars on the same row
            ea, eb = int(extra["start"]), int(extra["end"])
            ex, ew = gx0 + (ea - 1) * ww, max(ww * (eb - ea + 1), 6)
            if by_state and not soft:
                d.state_box(s, ex, ry + (rh - bh) / 2, ew, bh, kit.state_of(extra.get("state")) or st)
            else:
                d.box(s, ex, ry + (rh - bh) / 2, ew, bh, fill="accent" if on else ("tint" if soft else quiet), line="muted" if soft else None, radius=0)
            spans[-1] = [min(spans[-1][0], ex - 9), max(spans[-1][1], ex + ew + 9)]
        ms = r.get("milestone")
        for m in (ms if isinstance(ms, list) else [ms]):
            if not _is_num(m):
                continue
            from pptx.enum.shapes import MSO_SHAPE
            at = (r.get("milestone_at") if not isinstance(ms, list) else None) or ("end" if m == b else "start" if m == a else "middle")
            mx = gx0 + (m - {"start": 1, "end": 0}.get(at, 0.5)) * ww
            spans[-1] = [min(spans[-1][0], mx - 12), max(spans[-1][1], mx + 12)]
            d.box(s, mx - 9, ry + rh / 2 - 9, 18, 18, fill="ink", shape=MSO_SHAPE.DIAMOND)
    end = top + len(rows) * rh
    d.line(s, X0, end, X1, end, color="ink")
    for sx in starts:                               # where one period ends and the next begins
        d.line(s, sx, y, sx, end, color="muted")
    for i, bx, ry, txt in left_labels:              # a bar that runs to the edge is labelled on its left, clear of every vertical line
        lw = 9 * len(txt) + 8
        x0 = bx - 8 - lw
        if x0 >= gx0 and not any(x0 - 4 <= v <= bx for v in starts + ([tx] if tx else [])):
            d.text(s, x0, ry + (rh - 20) / 2, lw, 20, txt, size=T_CAPTION, color="muted", align="r", anchor="m", fit=False)
            spans[i][0] = x0
        else:                                       # no room on either side: said, never dropped in silence
            d.advise(f"gantt: the label \"{txt}\" of \"{rows[i]['name']}\" has no room beside its bar and is not drawn. Shorten it, or put it in the row's name.")
    if tx:
        d.line(s, tx, y + ph + wh, tx, end, color="ink", w=1.25, dash=True)
        word = mid(c, "today_label", "Today")
        tw = (11 if big else 8) * len(word) + 8
        # The word stands in the first row where nothing else is: right of the line, or left of it.
        def free(i, side):
            lo, hi = spans[i]
            if side == "r":
                return tx + 6 + tw <= lo or tx + 6 >= hi
            return tx - 6 - tw >= gx0 and (tx - 6 <= lo or tx - 6 - tw >= hi)
        spot = next(((i, side) for i in range(len(rows)) for side in ("r", "l") if free(i, side)), None)
        i, side = spot or (0, "r")
        ty = top + i * rh + ((rh - 20) / 2 if spot else 2)
        d.text(s, tx + 6 if side == "r" else tx - 6 - tw, ty, tw, 20, word, size=T_CAPTION, color="ink",
               align="l" if side == "r" else "r", anchor="m", fit=False)
    kx = X0 + gw
    if by_state:
        used = {st or "planned" for st, r in zip(states, rows) if not r.get("provisional")}
        used |= {"done"} if any(_is_num(r.get("done_until")) for r in rows) else set()
        kx = d.state_key(s, kx, end + 4, used, c.get("state_labels")) + 4
    for kind, txt in key:
        from pptx.enum.shapes import MSO_SHAPE
        if kind == "milestone":
            d.box(s, kx, end + 10, 14, 14, fill="ink", shape=MSO_SHAPE.DIAMOND)
            kx += 22
        else:
            d.box(s, kx, end + 10, 28, 14, fill="tint", line="muted", radius=0)
            kx += 36
        tw = (11 if big else 8) * len(txt) + 12
        d.text(s, kx, end + 4, tw, 24, txt, size=T_CAPTION, color="muted", anchor="m", fit=False)
        kx += tw + 16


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
         "covered_label": S(max_chars=20), "open_label": S(max_chars=20), "group_label": S(max_chars=20),
         "highlight_reason": S(max_chars=40, note="Required with a highlight: why this row is marked, in a few words drawn on the marked row (\"Decision needed today\")")},
        {"title": "We have met 21 of 34 clinic managers; the south region is the gap, with 2 of 9",
         "group_label": "Region", "covered_label": "Met", "open_label": "Not yet met",
         "highlight_reason": "Furthest behind",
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
            d.row_tag(s, X1, ry, mid(c, "highlight_reason"))
        elif i and not gs[i - 1].get("highlight"):
            d.line(s, X0, ry, X1, ry)
        col = "accent" if on else "ink"
        d.text(s, X0 + 12, ry + 6, name_w - 20, rh - 12, [[(g["name"], B)]], size=T_HEAD, anchor="m")
        tot, cov = int(g["total"]), int(g["covered"])
        for q in range(tot):
            d.circle(s, x_m + rad + q * step, ry + rh / 2, rad, fill=col if q < cov else "card", line=None if q < cov else col)
        d.text(s, x_f, ry + 6, fig_w, rh - 12, [[(f"{cov} of {tot}", B)]], size=T_HEAD, color=col, anchor="m", fit=False)
        if notes and mid(g, "note"):
            tag = 18 if on and mid(c, "highlight_reason") else 0     # room for the reason written at the top of the band
            d.text(s, x_n, ry + 6 + tag, X1 - x_n - 8, rh - 12 - tag, g["note"], size=T_BODY, color="muted" if not on else "ink", anchor="m")
    end = y + rh * len(gs)
    d.line(s, X0, end, X1, end, color="ink")


# ------------------------------------------------------------------ how much of each total is done
NO_DATE = "No date set"


def is_date_head(head) -> bool:
    """True for a column that holds due dates, by its heading."""
    return bool(__import__("re").search(r"\b(due|date|by|deadline|when|go[- ]live)\b", str(head).lower()))


@layout("progress_to_total", "For each item, how much of its total is done", "Numbers",
        "How far is each one towards its own total?",
        "Three to eight items (workstreams, sites, budgets, targets), each with an amount done and a total, where the reader "
        "compares how far each has got. Every track has the same length and fills to the share done; the amounts are written "
        "beside it, so a small total and a large one are both readable. The bars take the theme colour: a complete item the darkest, one under way lighter, a late one red. "
        "The item the title is about has its name in the accent.",
        "The totals themselves are the message (use chart_callout or rising_bars_ask), there is one total only (use big_number or "
        "waffle), or the items are counted one by one and few (use coverage_marks).",
        {"items": S("list", required=True, min_items=3, max_items=8, fields={"name": 30, "figure": 24, "note": 50},
                    note="Each with numeric \"done\" and \"total\"; \"figure\" is the amounts as written (\"45 of 60 sites\"); \"highlight\": true on the one the title is about (its name and share take the accent); \"late\": true draws the bar in red; \"done\": null for a count nobody has reported, drawn as a dashed track with the words in \"unknown\" (\"Not reported\"), never as zero"),
         "item_label": S(max_chars=20), "done_label": S(max_chars=24),
         "columns": S("strings", max_items=2, item_chars=16, note="Up to two more columns, such as \"Due\" and \"Owner\"; each item then gives "
                      "\"cells\" in that order (18 characters each). When the items have due dates, a date column is expected: a date left out is drawn as \"No date set\""),
         "state_labels": S("row", fields={"done": 16, "in_progress": 16, "late": 16}, note="Other words for the key: complete, under way, late")},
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
    # Optional columns after the amounts: a due date, an owner. On screen only the first is kept. A due date that
    # nobody has set is written out ("No date set"), never left blank.
    cols = [str(v) for v in (c.get("columns") or [])][:1 if big else 2]
    col_w = (190 if big else 160) if cols else 0
    name_w = (250 if big else 216) if cols else (280 if big else 256)
    pct_w = (92 if big else 72) if cols else 88
    fig_w = ((236 if big else 200) if cols else (300 if big else 264))
    x_t = X0 + name_w
    tw = X1 - x_t - pct_w - fig_w - 16 - col_w * len(cols)
    head = 32
    # A few items do not fill the slide: the rows keep their height and the picture stands in the middle of the
    # space, with as much room above it as below, instead of leaving the lower half empty.
    y = centred_top(head + min(96.0, (BODY_Y1 - BODY_Y0 - head) / len(items)) * len(items) + 32)
    d.text(s, X0 + 12, y, name_w - 12, head, [[(mid(c, "item_label"), B)]], size=T_BODY, color="muted", anchor="m")
    d.text(s, x_t, y, tw, head, [[(mid(c, "done_label"), B)]], size=T_BODY, color="muted", anchor="m")
    x_c = X1 - col_w * len(cols)
    for j, col in enumerate(cols):
        d.text(s, x_c + j * col_w, y, col_w - 12, head, [[(col, B)]], size=T_BODY, color="muted", anchor="m")
    y += head
    d.line(s, X0, y, X1, y, color="ink")
    rh = min(96.0, (BODY_Y1 - y) / len(items))
    bh = min(28.0, rh - 20)
    for i, it in enumerate(items):
        ry = y + i * rh
        on = bool(it.get("highlight"))
        if i:
            d.line(s, X0, ry, X1, ry)
        known = it.get("done") is not None and _is_num(it.get("total")) and it["total"] > 0     # no total is no share: said in words, never drawn as zero
        share = max(0.0, min(1.0, float(it["done"]) / float(it["total"]))) if known else 0.0
        col = "accent" if on else "ink"
        d.text(s, X0 + 12, ry + 6, name_w - 20, rh - 12, [[(it["name"], B)]], size=T_HEAD, color=col, anchor="m")
        by = ry + (rh - bh) / 2
        if known:
            d.box(s, x_t, by, tw, bh, fill="chip", line="line", radius=0)
        else:                                   # a count nobody has reported is not a zero: a dashed track and words, no bar
            for xa, ya, xb, yb in ((x_t, by, x_t + tw, by), (x_t, by + bh, x_t + tw, by + bh), (x_t, by, x_t, by + bh), (x_t + tw, by, x_t + tw, by + bh)):
                d.line(s, xa, ya, xb, yb, color="muted", dash=True)
            d.text(s, x_t + 12, by, tw - 24, bh, mid(it, "unknown", "Not reported" if it.get("done") is None else "No total set"), size=T_CAPTION, color="muted", anchor="m", fit=False)
        if share > 0:
            # The deck's own colour: complete is the darkest, under way is lighter, late is red.
            st = "late" if it.get("late") else ("done" if share >= 1 else "in_progress")
            d.state_box(s, x_t, by, max(4, tw * share), bh, st)
        d.text(s, x_t + tw + 12, ry + 6, pct_w - 12, rh - 12, [[(f"{share:.0%}" if known else "", B)]], size=T_HEAD, color=col, anchor="m", fit=False)
        sub = mid(it, "note")
        fx = x_t + tw + pct_w + 8
        d.text(s, fx, ry + 6, fig_w, (rh - 12) / 2 if sub else rh - 12, mid(it, "figure", f"{it['done']:g} of {it['total']:g}" if known else (f"of {it['total']:g}" if _is_num(it.get("total")) else (f"{it['done']:g} so far, no total set" if _is_num(it.get("done")) else ""))), size=T_BODY,
               anchor="b" if sub else "m")
        if sub:
            d.text(s, fx, ry + rh / 2 + 2, fig_w, rh / 2 - 8, sub, size=T_CAPTION, color="muted", anchor="t")
        cells = list(it.get("cells") or [])
        for j, col in enumerate(cols):
            cell = str(cells[j]).strip() if j < len(cells) and cells[j] is not None else ""
            dated = is_date_head(col)
            if not cell:
                cell = NO_DATE if dated else "Not named"
            missing = cell in (NO_DATE, "Not named")
            d.text(s, x_c + j * col_w, ry + 6, col_w - 12, rh - 12, [[(cell, B if dated else {})]], size=T_BODY, anchor="m",
                   color="alert" if dated and (missing or it.get("late")) else ("muted" if missing else "ink"))
    end = y + rh * len(items)
    d.line(s, X0, end, X1, end, color="ink")
    used = {"late" if it.get("late") else ("done" if float(it["done"]) >= float(it["total"]) else "in_progress")
            for it in items if it.get("done") is not None and _is_num(it.get("total")) and it["total"] > 0 and float(it["done"]) > 0}
    if len(used) > 1 and end + 32 <= BODY_Y1 + 8:     # one state needs no key; two or three do
        d.state_key(s, x_t, end + 6, used, {"done": "Complete", "in_progress": "Under way", **(c.get("state_labels") or {})})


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
