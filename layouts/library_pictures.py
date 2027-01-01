"""Seven layouts that draw the message instead of listing it in boxes.

  rising_bars_ask    amounts to scale that rise to a target, with the ask that closes the gap
  who_serves_whom    options drawn as who serves which parts, and what stops when one of them fails
  roles_along_flow   who acts at each stage as one item moves along, and what comes out of each stage
  stream_flow        a stream to scale that loses a branch at each filter and splits at the end
  whole_and_part     a whole, the part of it that is kept, and where that part stands, by value
  compare_rows       one row an item, the same measures for every row, and how far each has got
  two_options        two options as columns, one row a measure, the better value of each pair in bold

Each replaces a card layout where the content has a shape of its own: a summary whose point is a
gap between amounts, options that differ in who does the work, roles that act at different stages.
They are drawn for both versions; the screen holds fewer words (modes.PRESENT). All example
content is made up.
"""
from __future__ import annotations

from kit import BODY_W, BODY_Y0, BODY_Y1, T_BODY, T_CAPTION, T_HEAD, X0, X1, Deck, est_lines
from library import S, centred_top, layout, mid, on_screen

import kit

B = {"bold": True}


def _line_h(d: Deck, size: float) -> float:
    """Height in px of one line of text asked for at `size`, in this version of the deck."""
    return d.shown(size) * 1.2 / 0.75


# ------------------------------------------------------------------ amounts
@layout("rising_bars_ask", "Rising bars to scale, ending in the ask", "Summary",
        "Where are we, where must we get to, and what do we ask for?",
        "A summary whose point is a gap: two to four amounts in one unit that rise to a target, drawn to scale, and the one ask "
        "that closes the gap, with up to three supporting points.",
        "The amounts are in different units, the target is not the largest, or there is no ask (use big_number or chart_callout).",
        {"bars": S("list", required=True, min_items=2, max_items=4, fields={"value": None, "figure": 9, "label": 22, "note": 60, "group": 24},
                   note="In rising order; \"value\" is the number the bar is drawn to, \"figure\" what is written above it. The last bar is the target. \"group\" on each bar (\"This year\", \"Next year\") names the bars above and draws a divider where it changes, for amounts that must not be read as one run"),
         "gap_label": S(max_chars=16, note="Only when the bar before the target counts towards it: the part still missing is "
                        "drawn in the accent and carries this label (\"35 to find\")"),
         "ask_label": S(max_chars=20), "ask": S(required=True, max_chars=110),
         "points": S("strings", max_items=3, item_chars=70)},
        {"title": "The pilot covers 6 depots and the plan needs 50, so we ask for a second fitting crew",
         "bars": [{"value": 6, "figure": "6", "label": "Depots fitted", "note": "All in the northern region"},
                  {"value": 15, "figure": "15", "label": "Surveyed and ready", "note": "Passed the volume and floor-space checks"},
                  {"value": 50, "figure": "50", "label": "Target for next year", "note": "Every depot above 500 parcels a week"}],
         "gap_label": "35 to fit",
         "ask_label": "The ask", "ask": "Approve a second fitting crew from April.",
         "points": ["One crew fitted 6 depots in eight months", "A second crew doubles the pace from April", "Both crews follow the same fitting standard"],
         "source": "Returns desk plan (placeholder data)"})
def rising_bars_ask(d: Deck, s, c):
    d.header(s, c)
    big = on_screen(d)
    bars = c["bars"]
    n = len(bars)
    area_w, bw = 700, 136
    notes = any(b.get("note") for b in bars)
    base = BODY_Y1 - ((84 if big else 116) if notes or big else 60)
    grouped = any(b.get("group") for b in bars)
    top = BODY_Y0 + (104 if grouped else 72)
    gap = (area_w - n * bw) / n
    vmax = max(float(b["value"]) for b in bars) or 1.0
    d.line(s, X0, base, X0 + area_w, base, color="muted", w=1.25)
    last_x = last_top = 0.0
    groups: list[list] = []
    for i, b in enumerate(bars):
        x = X0 + gap / 2 + i * (bw + gap)
        h = max(8, (base - top) * float(b["value"]) / vmax)
        y = base - h
        final = i == n - 1
        have = (base - top) * float(bars[i - 1]["value"]) / vmax if final and i and c.get("gap_label") else 0
        if have and h - have >= 40:
            # What is already in hand counts towards the target: only the missing part carries the accent.
            d.box(s, x, base - have, bw, have, fill="grey", radius=0)
            d.box(s, x, y, bw, h - have, fill="accent", radius=0)
            d.text(s, x + 4, y, bw - 8, h - have, [[(c["gap_label"], B)]], size=T_BODY, color="FFFFFF", align="c", anchor="m")
        else:
            d.box(s, x, y, bw, h, fill="accent" if final else "grey", radius=0)
        if final:
            last_x, last_top = x + bw, y
        d.text(s, x - gap / 2, y - 60, bw + gap, 52, [[(mid(b, "figure", f"{b['value']:g}"), B)]], size=36, color="accent" if final else "ink",
               align="c", anchor="b", fit=False)
        lw = bw + gap - 12
        lh = 56 if big else 40
        d.text(s, x + bw / 2 - lw / 2, base + 12, lw, lh, [[(b["label"], B)]], size=T_HEAD, align="c")
        if b.get("note"):
            d.text(s, x + bw / 2 - lw / 2, base + 12 + lh, lw, BODY_Y1 - base - 12 - lh, b["note"], size=T_BODY, color="muted", align="c")
        g = b.get("group")
        if g and groups and groups[-1][0] == g:
            groups[-1][2] = x + bw + gap / 2
        elif g:
            groups.append([g, x - gap / 2, x + bw + gap / 2])
    for k, (g, xa, xb) in enumerate(groups):
        d.text(s, xa + 8, BODY_Y0, xb - xa - 16, 32, g, size=T_BODY, color="muted", align="c")
        if k:
            d.line(s, xa, BODY_Y0, xa, BODY_Y1, color="muted", dash=True)
    px = X0 + area_w + 56
    pw = X1 - px
    ask_h = est_lines(c["ask"], pw - 48, d.shown(T_HEAD), True) * _line_h(d, T_HEAD)
    ph = 52 + ask_h + 24
    py = last_top - 20
    d.arrow(s, last_x + 8, py + 44, px - 8, py + 44, color="accent", w=1.75)
    d.box(s, px, py, pw, ph, fill="accent")
    d.text(s, px + 24, py + 16, pw - 48, 28, mid(c, "ask_label", "The ask"), size=T_BODY, color="FFFFFF")
    d.text(s, px + 24, py + 52, pw - 48, ask_h + 8, [[(c["ask"], B)]], size=T_HEAD, color="FFFFFF")
    pts = c.get("points") or []
    yy = py + ph + 28
    step = min(96 if big else 72, (BODY_Y1 - yy) / len(pts)) if pts else 0
    for p in pts:
        d.line(s, px, yy, X1, yy)
        d.text(s, px, yy + 14, pw, step - 20, p, size=T_BODY)
        yy += step


# --------------------------------------------------------------- comparison
@layout("who_serves_whom", "Options drawn as who serves which parts", "Comparison",
        "Who would do the work under each option, and what stops if one of them fails?",
        "Two or three ways to staff the same set of parts (departments, sites, regions), where what happens when one provider "
        "fails is the argument. Each option also takes its pros and cons.",
        "The options differ in something other than who serves whom (draw that figure, or use option_cards).",
        {"parts": S("int", required=True, note="How many parts are served, 2 to 8; drawn as that many squares under every option"),
         "parts_label": S(max_chars=24),
         "options": S("list", required=True, min_items=2, max_items=3, fields={"name": 24, "caption": 56, "fails": None, "chosen": None},
                      sub={"providers": (3, 12), "pros": (3, 44), "cons": (2, 44)},
                      note="\"providers\" share the parts equally, left to right; \"fails\" is the number of the provider shown as failing "
                           "(1 for the first), drawn hollow with its parts"),
         "chosen_label": S(max_chars=14)},
        {"title": "Two carriers keep half the regions moving if one of them fails",
         "parts": 6, "parts_label": "Regions",
         "chosen_label": "Recommended",
         "options": [{"name": "Own vans", "providers": ["Own fleet"], "caption": "No carrier to fail, but too slow to add routes",
                      "pros": ["No carrier fee", "Drivers know the routes"], "cons": ["40 routes took eight months"]},
                     {"name": "One carrier", "providers": ["Carrier A"], "fails": 1, "caption": "If the carrier fails, every region stops",
                      "pros": ["Faster start", "One contract to run"], "cons": ["All delivery rests on one firm"]},
                     {"name": "Two carriers", "providers": ["Carrier A", "Carrier B"], "fails": 2, "caption": "If one carrier fails, half the regions keep moving",
                      "pros": ["The risk is spread", "Results can be compared"], "cons": ["Two contracts to run"], "chosen": True}],
         "source": "Carrier review (placeholder data)"})
def who_serves_whom(d: Deck, s, c):
    d.header(s, c)
    big = on_screen(d)
    opts = c["options"]
    n = len(opts)
    parts = max(2, min(8, int(c["parts"])))
    pad, gap = 24, 16
    cw = (BODY_W - gap * (n - 1)) / n
    w = cw - 2 * pad
    y0 = BODY_Y0 + 20
    row = lambda t: est_lines(str(t), w - 28, d.shown(T_BODY)) * _line_h(d, T_BODY) + 8   # noqa: E731
    rows = max(sum(row(t) for t in (o.get("pros") or []) + (o.get("cons") or [])) for o in opts)
    cap_h = 64 if big else 48
    tag = mid(c, "chosen_label", "Chosen")
    pw = d.pill_w(tag, 96)
    own_row = big or any(o.get("chosen") and len(o["name"]) > 16 for o in opts)   # the mark above the name where both do not fit a line
    up = 32 if own_row else 0
    ny, nh = y0 + 48 + up, 44
    ds = 32
    under = ds + (8 + 24 if c.get("parts_label") else 8) + cap_h + 16 + ((16 + rows + 12) if rows else 0)
    # The lines from each provider to its parts take the height the words leave free, so the
    # picture is the largest thing in the card and the card reaches down the slide.
    space = BODY_Y1 - 24 - (ny + nh) - under
    drop = max(40, min(176, space))
    if space < 40 - 12:
        # The words under the picture need more height than the slide has left. Drawing them anyway printed the last
        # lines over the source line and off the slide, so the slide is refused with what to change.
        longest = max((str(t) for o in opts for t in (o.get("pros") or []) + (o.get("cons") or [])), key=len, default="")
        one_line = int((w - 28) * 0.75 / (d.shown(T_BODY) * 0.5))
        raise ValueError(f"who_serves_whom: the pros and cons need {int(rows)} px and {int(rows + space - 40)} are left under the picture "
                         f"with this title{' and lead' if c.get('lead') else ''}. Keep every line to one line (about {one_line} characters; the longest has "
                         f"{len(longest)}), give fewer lines, shorten the title to one line or take out the lead.")
    dy = ny + nh + drop
    line_y = dy + ds + (8 + 24 if c.get("parts_label") else 8) + cap_h + 16
    foot = min(BODY_Y1, line_y + 16 + rows + 12) if rows else line_y
    for i, o in enumerate(opts):
        x = X0 + i * (cw + gap) + pad
        on = bool(o.get("chosen"))
        d.box(s, x - pad, y0 - 20, cw, foot - y0 + 20, fill="tint" if on else "card", line="accent" if on else "line", lw=1.75 if on else 0.75)
        if on:
            d.pill(s, x + w - pw, y0 - 4 if own_row else y0 + 2, tag, w=pw)
        d.text(s, x, y0 + up, w - (0 if own_row or not on else pw + 8), 28, [[(o["name"], B)]], size=T_HEAD, anchor="m")
        provs = [str(p) for p in o.get("providers") or [o["name"]]]
        fails = o.get("fails")
        m = len(provs)
        dgap = (w - parts * ds) / (parts - 1)
        per = parts / m
        nw = min(176, (w - 8 * (m - 1)) / m)
        left = x + (w - (m * nw + (m - 1) * 8)) / 2    # the providers stand side by side, centred over their parts
        for j, p in enumerate(provs):
            lo, hi = round(j * per), round((j + 1) * per)
            cx = left + j * (nw + 8) + nw / 2
            dead = fails == j + 1
            fill = "card" if dead else ("accent" if on else "grey")
            for k in range(lo, hi):
                bx = x + k * (ds + dgap)
                d.line(s, cx, ny + nh, bx + ds / 2, dy, color="line" if dead else ("accent" if on else "muted"), w=1.25, dash=dead)
                d.box(s, bx, dy, ds, ds, fill=fill, line="muted" if dead else None, radius=6)
            node = d.box(s, cx - nw / 2, ny, nw, nh, fill=fill, line="muted" if dead else None, radius=22)
            label = p + " fails" if dead and est_lines(p + " fails", nw - 16, d.shown(T_BODY), True) == 1 else p
            d.text(s, 0, 0, nw, nh, [[(label, B)]], size=T_BODY, color="muted" if dead else ("FFFFFF" if on else "ink"), align="c", anchor="m",
                   shape=node, fit=False)
        yy = dy + ds + 8
        if c.get("parts_label"):
            d.text(s, x, yy, w, 20, c["parts_label"], size=T_CAPTION, color="ink", align="c")
            yy += 24
        d.text(s, x, yy, w, cap_h, [[(mid(o, "caption"), B)]], size=T_BODY, align="c", anchor="m", color="accent" if on else "ink")
        if not rows:
            continue
        d.line(s, x, line_y, x + w, line_y, color="accent" if on else "line")
        yy = line_y + 16
        for sign, key in (("+", "pros"), ("\u2212", "cons")):
            for t in o.get(key) or []:
                d.text(s, x, yy, 20, _line_h(d, T_BODY), [[(sign, B)]], size=T_BODY, color="ink" if sign == "+" else "muted", fit=False)
                d.text(s, x + 28, yy, w - 28, row(t) - 4, t, size=T_BODY, color="ink" if sign == "+" else "muted")
                yy += row(t)


# ------------------------------------------------------------------ process
@layout("roles_along_flow", "Who acts at each stage, with the regular meeting that holds it together", "Process",
        "What does each role do at each stage, and what regular meeting or output keeps it moving?",
        "Three to six stages as process arrows and two to four roles as rows, with what each role does at each stage written in "
        "plain words under the stage. A band at the foot can show the one regular meeting and its agenda, a row can say what "
        "comes out of each stage, and each role can carry a small icon.",
        "Each role acts once and hands over (use chevron_flow), or the point is the reporting line (use org_chart).",
        {"stages": S("strings", required=True, min_items=3, max_items=6, item_chars=14),
         "lanes": S("list", required=True, min_items=2, max_items=4, fields={"name": 24, "role": 34, "highlight": None, "icon": None},
                    note="\"highlight\": true on the one role the title is about. \"icon\": person, people, gear, calendar, document, screen "
                         "or building, on every role or on none"),
         "acts": S("list", required=True, min_items=2, max_items=24, fields={"lane": None, "stage": None, "text": 40},
                   note="One entry for each thing a role does: \"lane\" and \"stage\" are numbers (1 for the first), \"text\" what it does there"),
         "outputs_label": S(max_chars=20), "outputs": S("strings", max_items=6, item_chars=24, note="What comes out of each stage, in stage order"),
         "meeting": S("row", fields={"name": 40, "sub": 90}, note="The one regular meeting, drawn as a band at the foot: its name and rhythm, and a line on who chairs it"),
         "agenda": S("list", max_items=3, fields={"head": 30, "text": 70}, note="Up to three standing items of the meeting")},
        {"title": "Each role acts at every stage, and a weekly review keeps the depots moving",
         "stages": ["Survey", "Approve", "Fit", "Go live", "Review"],
         "lanes": [{"name": "Regional head", "role": "Sponsors the region", "icon": "person"},
                   {"name": "Depot managers", "role": "Own each depot", "icon": "people"},
                   {"name": "Returns desk", "role": "Works with both", "icon": "gear"}],
         "acts": [{"lane": 1, "stage": 1, "text": "Sets the region's target"}, {"lane": 1, "stage": 2, "text": "Sponsors the depot"},
                  {"lane": 1, "stage": 3, "text": "Clears what blocks work"}, {"lane": 1, "stage": 4, "text": "Opens the line"},
                  {"lane": 1, "stage": 5, "text": "Reviews the saving"},
                  {"lane": 2, "stage": 1, "text": "Open the depot to survey"}, {"lane": 2, "stage": 2, "text": "Sign off the plan"},
                  {"lane": 2, "stage": 3, "text": "Free the floor space"}, {"lane": 2, "stage": 4, "text": "Train the shift"},
                  {"lane": 2, "stage": 5, "text": "Own the weekly volume"},
                  {"lane": 3, "stage": 1, "text": "Measures floor and volume"}, {"lane": 3, "stage": 2, "text": "Checks the saving"},
                  {"lane": 3, "stage": 3, "text": "Sets the fitting standard"}, {"lane": 3, "stage": 4, "text": "Checks the depot"},
                  {"lane": 3, "stage": 5, "text": "Tracks the volume"}],
         "meeting": {"name": "Depot review, every week", "sub": "45 minutes, chaired by the regional head."},
         "agenda": [{"head": "Saving against plan", "text": "Fitted and due, by depot"},
                    {"head": "Blocked depots", "text": "Decided in the room"},
                    {"head": "Next to go live", "text": "What starts before the next review"}],
         "source": "Proposed roles and review rhythm (placeholder)"})
def roles_along_flow(d: Deck, s, c):
    import icons
    d.header(s, c)
    big = on_screen(d)
    stages, lanes, acts = c["stages"], c["lanes"], c.get("acts") or []
    outs, meet, agenda = c.get("outputs") or [], c.get("meeting") or {}, c.get("agenda") or []
    n = len(stages)
    with_icons = all(ln.get("icon") for ln in lanes)
    ix = 56 if with_icons else 0
    name_w = (232 if big else 208) + (0 if with_icons else -24)
    lx = X0 + name_w
    sw = (X1 - lx) / n
    y = BODY_Y0
    for i, st in enumerate(stages):
        d.chevron(s, lx + i * sw, y, sw, 48, st, fill=kit.ramp(i, n, light=0.82, dark=0.58, accent=d.t.get("accent"))[0], color="ink", first=i == 0, size=T_BODY if big else T_HEAD)
    detail = any(mid(t, "text") for t in agenda)     # on screen the agenda is its three heads only
    band_h = (128 if detail or not big else 112) if meet.get("name") else 0
    out_h = (56 if big else 44) if outs else 0
    foot = BODY_Y1 - band_h - (16 if band_h else 0) - out_h
    top = y + 56
    lane_h = min(128, (foot - top) / len(lanes))
    # What one lane must hold: its name and role on the left, and its longest entry under a stage. More than the lane
    # has prints over the next lane, so the slide is refused with what to change.
    px = lambda lines, size: lines * d.shown(size) * 1.2 / 0.75   # noqa: E731
    for j, ln in enumerate(lanes):
        name_h = px(est_lines(ln["name"], name_w - ix - 12, d.shown(T_HEAD), True), T_HEAD)
        role_h = px(est_lines(mid(ln, "role"), name_w - ix - 12, d.shown(T_BODY)), T_BODY) if mid(ln, "role") else 0
        # With a role line the name has the upper half of the lane and the role the lower half.
        left = 2 * max(name_h + 8, role_h + 10) if role_h else name_h + 16
        cells = max((px(est_lines(a["text"], sw - 8, d.shown(T_BODY)), T_BODY) + 12 for a in acts if int(a.get("lane", 0)) == j + 1), default=0)
        if max(left, cells) > lane_h + 8:
            what = "its name and role" if left >= cells else "its longest entry under a stage"
            per_line = int((name_w - ix - 12 if left >= cells else sw - 8) * 0.75 / (d.shown(T_BODY) * 0.5))
            raise ValueError(f"roles_along_flow: lane {j + 1} (\"{ln['name']}\") needs {int(max(left, cells))} px for {what} and each of the "
                             f"{len(lanes)} lanes has {int(lane_h)}. A line there holds about {per_line} characters: shorten it"
                             + (", leave out the meeting band" if band_h else "") + (", leave out the outputs row" if out_h else "")
                             + ", or use fewer lanes.")
    for j, ln in enumerate(lanes):
        ly = top + j * lane_h
        on = bool(ln.get("highlight"))
        if j:
            d.line(s, X0, ly, X1, ly)
        has_role = bool(mid(ln, "role"))
        if with_icons:
            icons.draw(d, s, ln["icon"], X0, ly + lane_h / 2 - 20)
        d.text(s, X0 + ix, ly + 8, name_w - ix - 12, lane_h / 2 - 8 if has_role else lane_h - 16, [[(ln["name"], B)]], size=T_HEAD,
               color="accent" if on else "ink", anchor="b" if has_role else "m")
        if has_role:
            d.text(s, X0 + ix, ly + lane_h / 2 + 2, name_w - ix - 12, lane_h / 2 - 10, ln["role"], size=T_BODY, color="muted", anchor="t")
        for a in acts:
            if int(a.get("lane", 0)) == j + 1 and 1 <= int(a.get("stage", 0)) <= n:
                d.text(s, lx + (int(a["stage"]) - 1) * sw + 4, ly + 8, sw - 8, lane_h - 16, a["text"], size=T_BODY, align="c", anchor="m")
    end = top + lane_h * len(lanes)
    if outs:
        d.line(s, X0, end, X1, end, color="muted")
        d.text(s, X0, end + 4, name_w - 12, out_h - 8, [[(mid(c, "outputs_label", "What comes out"), B)]], size=T_BODY, color="muted", anchor="m")
        for i, o in enumerate(outs[:n]):
            d.text(s, lx + i * sw + 8, end + 4, sw - 16, out_h - 8, o, size=T_BODY, color="muted", align="c", anchor="m")
    if band_h:
        my = BODY_Y1 - band_h
        d.box(s, X0, my, BODY_W, band_h, fill="accent")
        icons.draw(d, s, "calendar", X0 + 24, my + 20, col="FFFFFF", back="accent")
        left_w = (424 if big else 376) if agenda else BODY_W - 48
        d.text(s, X0 + 80, my + 12, left_w - 80, 56, [[(meet["name"], B)]], size=T_HEAD, color="FFFFFF", anchor="m")
        if mid(meet, "sub"):
            d.text(s, X0 + 24, my + 72, left_w - 24, band_h - 84, meet["sub"], size=T_BODY, color="FFFFFF")
        if agenda:
            ax, m = X0 + left_w + 24, len(agenda)
            aw = (X1 - 24 - ax - 24 * (m - 1)) / m
            for i, t in enumerate(agenda):
                cx = ax + i * (aw + 24)
                cyc = my + (34 if detail else band_h / 2)
                d.circle(s, cx + 14, cyc, 14, fill="FFFFFF")
                d.text(s, cx, cyc - 14, 28, 28, [[(str(i + 1), B)]], size=T_BODY, color="accent", align="c", anchor="m", fit=False)
                paras = [[(t["head"], B)]] + ([mid(t, "text")] if mid(t, "text") else [])
                d.text(s, cx + 40, my + (20 if detail else 12), aw - 40, band_h - (32 if detail else 24), paras, size=T_BODY, color="FFFFFF", gap=4,
                       anchor="t" if detail else "m")


# ------------------------------------------------------------------ a stream
def _poly(d: Deck, s, pts, fill):
    """A flat filled shape through the given page points."""
    fb = s.shapes.build_freeform(d.E(pts[0][0]), d.E(pts[0][1]), scale=1.0)
    fb.add_line_segments([(d.E(x), d.E(y)) for x, y in pts[1:]], close=True)
    sh = fb.convert_to_shape()
    sh.fill.solid()
    d.paint(sh.fill.fore_color, fill)
    sh.line.fill.background()
    d._flat(sh)
    return sh


@layout("stream_flow", "A stream that narrows at each filter and splits at the end", "Numbers",
        "How much came in, what did each filter take out, and where does the rest stand now?",
        "One count that shrinks through one to three filters and then splits into two to four states. Every width is to "
        "scale, so what was lost and what is left can be compared by eye.",
        "Nothing splits at the end (use funnel), the flows cross between several sources and uses (use flow_bands), or there are "
        "more than three filters.",
        {"stages": S("list", required=True, min_items=2, max_items=4, fields={"value": None, "figure": 8, "note": 44},
                     note="In falling order; \"value\" is the number the stream is drawn to, \"figure\" what is written on it"),
         "gates": S("list", required=True, min_items=1, max_items=3, fields={"name": 26, "drop": 26},
                    note="One fewer than the stages: the filter between each pair, and what it left out"),
         "outlets": S("list", required=True, min_items=2, max_items=4, fields={"value": None, "label": 26, "note": 32, "highlight": None},
                      note="Where the last stage stands now; the values should add up to the last stage. One may be highlighted")},
        {"title": "Of 64 depots surveyed, 28 passed both checks and 8 are already fitted",
         "stages": [{"value": 64, "figure": "64", "note": "depots surveyed in the three regions"},
                    {"value": 45, "figure": "45", "note": "handle enough parcels a week"},
                    {"value": 28, "figure": "28", "note": "also have the floor space"}],
         "gates": [{"name": "Volume check", "drop": "19 left out"}, {"name": "Floor-space check", "drop": "17 left out"}],
         "outlets": [{"value": 8, "label": "8 fitted", "note": "Taking returns today", "highlight": True},
                     {"value": 6, "label": "6 being fitted"},
                     {"value": 14, "label": "14 waiting for a crew"}],
         "source": "Returns desk survey (placeholder data)"})
def stream_flow(d: Deck, s, c):
    d.header(s, c)
    y0 = kit.BODY_Y0
    big = on_screen(d)
    stages, gates, outs = c["stages"], c["gates"], c["outlets"]
    n = len(stages)
    top = y0 + 72
    full = BODY_Y1 - 64 - top
    vmax = float(stages[0]["value"]) or 1.0
    u = full / vmax
    x_end = X0 + 800
    seg = (x_end - X0) / n
    drop_y = top + full + 32
    for i, st in enumerate(stages):
        x = X0 + i * seg
        h = max(16, float(st["value"]) * u)
        d.box(s, x, top, seg, h, fill="grey", radius=0)
        d.text(s, x + 16, top + 8, seg - 32, 48, [[(mid(st, "figure", f"{st['value']:g}"), B)]], size=36, fit=False)
        if st.get("note") and h >= 120:
            d.text(s, x + 16, top + 64, seg - 32 - (40 if i < n - 1 else 0), h - 72, st["note"], size=T_BODY)
        if i and i - 1 < len(gates):
            g = gates[i - 1]
            ph = max(16, float(stages[i - 1]["value"]) * u)
            dw = max(24, ph - h)
            # What the filter took out falls away below the stream, as wide as what was lost.
            _poly(d, s, [(x, top + h), (x + dw, top + h), (x + dw, drop_y), (x + dw + 10, drop_y),
                         (x + dw / 2, drop_y + 22), (x - 10, drop_y), (x, drop_y)], "line")
            d.line(s, x, top - 40, x, top + ph + 8, color="ink", w=1.25, dash=True)
            d.text(s, x - seg / 2 + 8, top - 72, seg - 16, 28, [[(g["name"], B)]], size=T_BODY, align="c", anchor="m")
            if g.get("drop"):
                d.text(s, x + dw + 16, drop_y - 16, seg - dw - 24, 32, g["drop"], size=T_BODY, color="muted", anchor="m")
    last_h = max(16, float(stages[-1]["value"]) * u)
    total = sum(float(o["value"]) for o in outs) or 1.0
    ox, ow = x_end + 96, 40
    tx = ox + ow + 16
    row = 64 if big else 48
    hs = [max(10, last_h * float(o["value"]) / total) for o in outs]
    fan = max(24, (max(row * len(outs), sum(hs) + 24 * (len(outs) - 1)) - sum(hs)) / max(1, len(outs) - 1))
    y_in = top
    y_out = max(y0, top + last_h / 2 - (sum(hs) + fan * (len(outs) - 1)) / 2)
    for o, h in zip(outs, hs):
        on = bool(o.get("highlight"))
        _poly(d, s, [(x_end, y_in), (ox, y_out), (ox + ow, y_out), (ox + ow, y_out + h), (ox, y_out + h), (x_end, y_in + h)],
              "accent" if on else "grey")
        ty = y_out + h / 2
        note = o.get("note") if not big else ""
        d.text(s, tx, ty - (26 if note else row / 2), X1 - tx, 28 if note else row, [[(o["label"], B)]], size=T_HEAD,
               color="accent" if on else "ink", anchor="m")
        if note:
            d.text(s, tx, ty + 2, X1 - tx, 24, note, size=T_BODY, color="muted", anchor="m")
        y_in += h
        y_out += h + fan


# ------------------------------------------------------------------ like for like
@layout("compare_rows", "Like-for-like rows on the same measures, with an optional stage", "Comparison",
        "How do these compare on the same measures, where does each one stand, and how far has each got?",
        "Three to six items of one kind that the reader wants to judge side by side: companies, projects, use cases, vendors, "
        "departments, plants, sites, teams or risks. One row an item, the same two to four measures for every row (status, owner, "
        "what each has delivered, price, next step), and an optional row of circles for the stage each has reached; leave "
        "\"stages\" out when there is no stage. Write the reader's question in \"reader_asks\" first; every column must answer "
        "it. An unknown cell says \"Not published\".",
        "One measure carries the message and it is an amount (use chart_callout or range_bars), the cells are scores (use "
        "heat_table or harvey_matrix), the items are steps in an order or parts of a whole (use a flow or a share picture), the "
        "items sit on dates (use a timeline), or the rows are not the same kind of thing (use plain_table).",
        {"reader_asks": S(required=True, max_chars=90, note="The question the reader asks of every row; not drawn, shown to the person in the storyline"),
         "item_label": S(max_chars=20), "columns": S("strings", required=True, min_items=2, max_items=4, item_chars=24),
         "stage_label": S(max_chars=24),
         "stage_basis": S(max_chars=150, note="Required with \"stages\": what published evidence puts a row at each stage, drawn under the rows"),
         "stages": S("strings", min_items=3, max_items=5, item_chars=16, note="The stages in order, earliest first; each row's \"stage\" is the number it has reached"),
         "rows": S("list", required=True, min_items=3, max_items=6, fields={"name": 26, "sub": 30, "stage": None}, sub={"cells": (4, 64)}),
         "highlight": S("int", note="1-based number of the row the title is about"),
         "highlight_reason": S(max_chars=40, note="Required with a highlight: why this row is marked, in a few words drawn on the marked row (\"Decision needed today\")")},
        {"title": "Two of five depots already sort by machine, and ours has finished its pilot",
         "reader_asks": "How far has each depot got with machine sorting?",
         "item_label": "Depot", "columns": ["Lines running", "What they sort", "Who built it"],
         "stage_label": "Stage reached", "stages": ["Planned", "Pilot", "Running", "Every shift"],
         "stage_basis": "Stage by lines in the depot survey: none, one on trial, one or more in daily use, every shift.",
         "rows": [{"name": "North", "sub": "Opened 2019", "stage": 4, "cells": ["6 lines", "Parcels and returns", "Own engineers"]},
                  {"name": "East", "sub": "Opened 2021", "stage": 3, "cells": ["2 lines", "Parcels only", "Supplier A"]},
                  {"name": "South", "sub": "Opened 2016", "stage": 2, "cells": ["1 line, on trial", "Returns only", "Supplier A"]},
                  {"name": "West", "sub": "Opened 2023", "stage": 2, "cells": ["1 line, on trial", "Parcels only", "Own engineers"]},
                  {"name": "Central", "sub": "Opened 2012", "stage": 1, "cells": ["None yet", "Not decided", "Not published"]}],
         "highlight": 4, "highlight_reason": "Our depot", "source": "Depot survey (placeholder data)"})
def compare_rows(d: Deck, s, c):
    d.header(s, c)
    rows, cols, stages = c["rows"], c["columns"], c.get("stages") or []
    name_w = 216
    stage_w = 168 if stages else 0
    x_stage = X0 + name_w
    x_cells = x_stage + (stage_w + 16 if stages else 0)
    cw = (X1 - x_cells) / len(cols)
    head_h = 40
    # Two or three rows do not fill the slide: they keep their height and the table stands in the middle of the space.
    foot0 = ((64 if mid(c, "stage_basis") else 36) if stages else 0)
    y = centred_top(head_h + min(120, (BODY_Y1 - foot0 - BODY_Y0 - head_h) / len(rows)) * len(rows) + foot0)
    HEAD = {"bold": True}
    d.text(s, X0 + 12, y, name_w - 12, head_h, [[(mid(c, "item_label"), HEAD)]], size=T_HEAD, color="muted", anchor="m")
    if stages:
        d.text(s, x_stage, y, stage_w, head_h, [[(mid(c, "stage_label", "Stage"), HEAD)]], size=T_HEAD, color="muted", anchor="m")
    for j, col in enumerate(cols):
        d.text(s, x_cells + j * cw, y, cw - 16, head_h, [[(col, HEAD)]], size=T_HEAD, color="muted", anchor="m")
    y += head_h
    d.line(s, X0, y, X1, y, color="ink")
    basis = mid(c, "stage_basis") if stages else ""
    # Say what the circles are before saying how a row earns one.
    circles = "Circles show the stage reached: " + ", ".join(f"{q + 1} {x}" for q, x in enumerate(stages)) if stages else ""
    foot = (64 if basis else 36) if stages else 0
    row_h = min(120, (BODY_Y1 - foot - y) / len(rows))
    end = y + row_h * len(rows)
    d.line(s, X0, end, X1, end, color="ink")
    if circles:
        d.text(s, X0, end + 8, BODY_W, 28, circles, size=T_BODY, color="muted", anchor="m", fit=False)
    if basis:
        d.text(s, X0, end + 36, BODY_W, 28, basis, size=T_BODY, color="muted", anchor="m")
    mark = int(c.get("highlight") or 0)
    for i, r in enumerate(rows):
        ry = y + i * row_h
        on = mark == i + 1
        if on:
            d.box(s, X0, ry + 1, X1 - X0, row_h - 2, fill="tint", radius=0)
        elif i and mark != i:
            d.line(s, X0, ry, X1, ry)
        has_sub = bool(r.get("sub")) and row_h >= 72
        top, inner = ry + 6, row_h - 12            # inside the marked row's band
        if on and mid(c, "highlight_reason"):
            d.row_tag(s, X1, ry, c["highlight_reason"])
            top, inner = top + 18, inner - 18
        # The name and its note are one block in the middle of the row, each with the lines it needs. Two halves
        # of the row held one line each, so a name of two lines ran into the note and the note into the rule.
        n_lines = kit.bold_lines(str(r["name"]), name_w - 20, d.shown(T_HEAD))
        s_lines = kit.est_lines(str(r["sub"]), name_w - 20, d.shown(T_BODY)) if has_sub else 0
        need = (n_lines * d.shown(T_HEAD) + s_lines * d.shown(T_BODY)) * 1.6
        if need > inner - 4:
            holds = max(1, int(inner / (d.shown(T_BODY) * 1.6)))
            raise ValueError(f"compare_rows: the name and note of row {i + 1} (\"{str(r['name'])[:24]}\") need {n_lines + s_lines} lines and a row "
                             f"holds {holds} with {len(rows)} rows. Shorten the name to one line (about {int((name_w - 20) / (d.shown(T_HEAD) * 0.75))} characters), "
                             "drop or shorten the note, or use fewer rows.")
        paras = [[(r["name"], B)]] + ([[(r["sub"], {"size": T_BODY, "color": "ink" if on else "muted"})]] if has_sub else [])
        d.text(s, X0 + 12, top, name_w - 20, inner, paras, size=T_HEAD, anchor="m", fit=False)
        if stages:
            # One circle a stage, filled as far as this row has got, with that stage's name under it.
            k = max(0, min(len(stages), int(r.get("stage") or 0)))
            rad = 10
            step = rad * 2 + 7   # closer than the review's touch distance, so one row of circles reads as one mark
            named = k and row_h >= 56
            cy = ry + row_h / 2 - (15 if named else 0)
            for q in range(len(stages)):
                colour = "accent" if on else d.state_style("done")["fill"]   # the deck's own colour, so a change of palette carries the circles
                if on and kit.red_like(d.t.get("accent", "")):
                    colour = "ink"                                      # in a red deck red is kept for what is late
                d.circle(s, x_stage + rad + q * step, cy, rad, fill=colour if q < k else "card", line=None if q < k else colour)
            if named:
                d.text(s, x_stage, cy + rad + 1, stage_w, 34, stages[k - 1], size=T_BODY, color="ink" if on else "muted", anchor="t")
        for j, cell in enumerate((r.get("cells") or [])[:len(cols)]):
            quiet = str(cell).strip().lower() in ("not published", "none yet", "not decided", "not known")
            long = max(len(str(x)) for x in (r.get("cells") or [""])) > 44 or len(rows) > 5
            d.text(s, x_cells + j * cw, top, cw - 16, inner, str(cell), size=T_BODY if long and len(rows) > 5 else T_HEAD, anchor="m",
                   color="muted" if quiet else "ink")


# ------------------------------------------------------------------ two options, measure by measure
@layout("two_options", "Two options side by side, measure by measure", "Comparison",
        "Which of the two options should we choose, and on what does each one win?",
        "A choice between exactly two options (lease or buy, build or partner, supplier A or B, plan 1 or plan 2) that differ on "
        "three to six measures. One column an option, one row a measure, so each pair of values is read across; the better value "
        "of a pair is bold, and the option you recommend stands on a band with a label that says so.",
        "Three or more options (use compare_rows, comparison_table or option_cards), one measure decides and it is an amount "
        "(use chart_callout or before_now), or the options are scored on weighted criteria (use harvey_matrix).",
        {"options": S("list", required=True, min_items=2, max_items=2, fields={"name": 28, "note": 56},
                      note="Exactly two, in the order the reader knows them; \"note\" is one line under the name (what the option is)"),
         "measures": S("list", required=True, min_items=3, max_items=6, fields={"name": 28, "better": None}, sub={"values": (2, 44)},
                       note="Each with \"values\": the two values, first option first; optional \"better\": 1 or 2 for the option that wins "
                            "on this measure (drawn bold), left out when neither does"),
         "recommended": S("int", note="1 or 2: the option the title recommends; left out when the slide only compares"),
         "recommended_label": S(max_chars=24, note="Words on the recommended column; \"Recommended\" when left out"),
         "decides": S(max_chars=120, note="Optional line under the rows: what decides between the two")},
        {"title": "Leasing the vans costs 60,000 less over five years and keeps 230,000 in the bank",
         "options": [{"name": "Lease the vans", "note": "Five years, repairs included"},
                     {"name": "Buy the vans", "note": "Paid this year, own workshop"}],
         "measures": [{"name": "Cost over five years", "values": ["410,000", "470,000"], "better": 1},
                      {"name": "Cash needed this year", "values": ["30,000", "260,000"], "better": 1},
                      {"name": "Days off the road", "values": ["2 a repair", "5 a repair"], "better": 1},
                      {"name": "Value after five years", "values": ["None", "About 90,000"], "better": 2},
                      {"name": "Main risk", "values": ["The fee rises 3% a year", "Resale value is a guess"]}],
         "recommended": 1, "decides": "Buying only wins if the vans are kept for eight years or more.",
         "source": "Fleet comparison (placeholder data)"})
def two_options(d: Deck, s, c):
    d.header(s, c)
    big = on_screen(d)
    opts, rows = c["options"][:2], c["measures"]
    rec = int(c.get("recommended") or 0)
    name_w = 280 if big else 264
    gap = 16
    cw = (X1 - X0 - name_w - gap) / 2
    xs = [X0 + name_w, X0 + name_w + cw + gap]
    rec_top = 26 if rec in (1, 2) else 8             # the recommended label stands above the option names
    note_lines = max((est_lines(mid(o, "note"), cw - 32, d.shown(T_BODY)) for o in opts if mid(o, "note")), default=0)
    head_h = rec_top + 28 + (note_lines * _line_h(d, T_BODY) + 10 if note_lines else 4)
    head_h = -(-head_h // 8) * 8
    decides = mid(c, "decides")
    marked = any(r.get("better") in (1, 2) for r in rows)
    foot = (40 if decides else 0) + (28 if marked else 0)
    room = BODY_Y1 - BODY_Y0 - head_h - foot
    row_h = next((v for v in (80, 72, 64, 56, 48) if v * len(rows) <= room), room / len(rows))
    y = centred_top(head_h + row_h * len(rows) + foot)
    end = y + head_h + row_h * len(rows)
    if rec in (1, 2):                                # the recommended option stands on a band, and the band says why
        x = xs[rec - 1]
        d.box(s, x, y, cw, end - y, fill="tint", radius=0)
        d.box(s, x, y, cw, 4, fill="ink" if kit.red_like(d.t.get("accent", "")) else "accent", radius=0)
        d.row_tag(s, x + cw, y + 4, mid(c, "recommended_label", "Recommended"), width=cw - 24)
    for k, o in enumerate(opts):
        on = rec == k + 1
        top = y + rec_top
        d.text(s, xs[k] + 16, top, cw - 32, 28, [[(o["name"], B)]], size=T_HEAD, color="ink", anchor="m", fit=False)
        if mid(o, "note"):
            d.text(s, xs[k] + 16, top + 28, cw - 32, head_h - (top - y) - 32, o["note"], size=T_BODY, color="ink" if on else "muted", anchor="t")
    d.line(s, X0, y + head_h, X1, y + head_h, color="ink")
    for i, r in enumerate(rows):
        ry = y + head_h + i * row_h
        if i:
            d.line(s, X0, ry, X1, ry)
        d.text(s, X0, ry, name_w - 16, row_h, [[(r["name"], B)]], size=T_BODY, color="muted", anchor="m")
        values = list(r.get("values") or [])[:2]
        for k, v in enumerate(values):
            won = r.get("better") == k + 1
            d.text(s, xs[k] + 16, ry, cw - 32, row_h, [[(str(v), B if won else {})]], size=T_HEAD, color="ink", anchor="m")
    d.line(s, X0, end, X1, end, color="ink")
    fy = end + 8
    if decides:
        d.text(s, X0, fy, BODY_W, 28, [[("What decides it: ", B), (decides, {})]], size=T_BODY, color="ink", anchor="m")
        fy += 32
    if marked:
        d.text(s, X0, fy, BODY_W, 20, "Bold marks the better of the two on that measure.", size=T_CAPTION, color="muted", anchor="m", fit=False)


# ------------------------------------------------------------------ a whole and its part
@layout("whole_and_part", "A whole, the part kept, and where that part stands", "Numbers",
        "How much was found, how much of it is kept, and how far along is the kept part?",
        "One amount, the part of it that passed (in scope, approved, funded), and two to five states that the kept part is in. "
        "Every bar is to scale by the main measure (the value); the second measure (the count) is written under each figure. "
        "Use it for a pipeline or a budget in one period when the reader is held to the value, not the count.",
        "No amount exists at all, only counts (use stream_flow), or what was dropped at each filter is the message (use stream_flow).",
        {"total": S("row", required=True, fields={"figure": 30, "sub": 30, "value": None}),
         "kept": S("row", required=True, fields={"label": 34, "value": None}),
         "out_text": S(max_chars=100, note="What was left out and why, written in the rest of the top bar"),
         "parts_heading": S(max_chars=60),
         "parts": S("list", required=True, min_items=2, max_items=5, fields={"figure": 22, "label": 20, "sub": 24, "value": None, "highlight": None},
                    note="The states of the kept part; their values must add up to the kept value. A state whose amount is not known takes "
                         "\"value\": null and \"[DATA NEEDED: ...]\" as its figure; such states share the rest of the bar, drawn empty. "
                         "\"highlight\": true on the one the title is about. Write the states in the order of the work, earliest stage on "
                         "the left and the finished state last; they take shades of the deck's colour, the furthest along the darkest"),
         "furthest": S(max_chars=5, setting=True, note="\"first\" when the finished state must stand on the left; \"last\" (the usual order of work) when left out")},
        {"title": "Of 32 lakh of saving in scope, 12 lakh is live and 20 lakh is on its way",
         "total": {"value": 80, "figure": "Over 80 lakh found", "sub": "64 depots surveyed"},
         "kept": {"value": 32, "label": "32 lakh in scope, 28 depots"},
         "out_text": "Left out by the volume check and the floor check: over 48 lakh, 36 depots",
         "parts_heading": "Where the saving in scope stands",
         "parts": [{"value": 15, "figure": "15 lakh", "label": "Plan to be signed", "sub": "18 depots"},
                   {"value": 5, "figure": "5 lakh", "label": "Being fitted", "sub": "4 depots"},
                   {"value": 12, "figure": "12 lakh", "label": "Live", "sub": "6 depots", "highlight": True}],
         "source": "Returns desk tracker (placeholder data)"})
def whole_and_part(d: Deck, s, c):
    d.header(s, c)
    tot, kept, parts = c["total"], c["kept"], c["parts"]
    y = BODY_Y0
    if BODY_W * float(kept["value"]) / float(tot["value"]) >= BODY_W - 8:
        # One bar only: the total line, the bar and its labels stand together in the middle of the space.
        y = centred_top(88 + min(328, BODY_Y1 - 72 - (BODY_Y0 + 88)) + 72)
    fw = kit.figure_width(tot["figure"], d.shown(T_HEAD) + 4) + 32
    d.text(s, X0, y, fw, 32, [[(tot["figure"], B)]], size=T_HEAD, anchor="m")
    d.text(s, X0 + fw, y, BODY_W - fw, 32, mid(tot, "sub"), size=T_HEAD, color="muted", anchor="m")
    y1, h1 = y + 40, 64
    kw = max(160, BODY_W * float(kept["value"]) / float(tot["value"]))
    same = kw >= BODY_W - 8     # the whole is kept (a budget, a full scope): one bar, not the same amount drawn twice
    if not same:
        d.tbox(s, X0, y1, kw, h1, [[(kept["label"], B)]], fill=("ink", 0.7) if kit.red_like(d.t.get("accent", "")) else ("accent", 0.6), line=None, size=T_BODY, align="c", anchor="m")
    if kw < BODY_W - 8:
        d.tbox(s, X0 + kw, y1, BODY_W - kw, h1, mid(c, "out_text"), fill="chip", line="line", size=T_BODY, color="ink", align="c", anchor="m")
    foot = 72                                  # label and second measure under each part
    y2 = min(y1 + h1 + 96, BODY_Y1 - foot - 120)
    h2 = min(264, BODY_Y1 - foot - y2)
    if same:
        h2 = min(328, BODY_Y1 - foot - (y + 88))      # the one bar is the picture: it takes the height two bars would share
        y2 = y + 88
    else:
        # The kept part opens out to the full width below: the same amount, drawn larger.
        d.line(s, X0, y1 + h1, X0, y2, color="muted", dash=True)
        d.line(s, X0 + kw, y1 + h1, X1, y2, color="muted", dash=True)
    d.text(s, X0 + 16, y2 - 40, BODY_W / 2, 32, [[(mid(c, "parts_heading"), B)]], size=T_HEAD, anchor="m")
    known = sum(float(p["value"]) for p in parts if p.get("value") is not None)
    unknown = [p for p in parts if p.get("value") is None]
    whole = max(float(kept["value"]), known) if unknown else (known or 1)
    share = (whole - known) / len(unknown) if unknown else 0      # states with no amount yet share what is left, and say so
    width = lambda p: BODY_W * (float(p["value"]) if p.get("value") is not None else share) / whole   # noqa: E731
    # Where each state's label sits: under its bar, and wider than the bar when the bar is narrow. Labels are laid
    # out left to right at the width each needs and pushed back from the right edge, so two narrow neighbours
    # both keep a readable label; a label that had to move is joined to its bar by a short line.
    least = [200 if width(p) >= 150 else 216 for p in parts]
    lws = [max(width(p), m) for p, m in zip(parts, least)]
    over = sum(lws) - BODY_W
    if over > 0:                               # the wide labels give up room, never below what a label needs
        give = sum(lw - m for lw, m in zip(lws, least)) or 1
        lws = [lw - (lw - m) * min(1.0, over / give) for lw, m in zip(lws, least)]
    x, spans, mids = X0, [], []
    for p, lw in zip(parts, lws):
        w = width(p)
        lx = max(X0, x + w / 2 - lw / 2, spans[-1][1] if spans else X0)
        spans.append([lx, lx + lw])
        mids.append(x + w / 2)
        x += w
    edge = X1
    for sp in reversed(spans):
        if sp[1] > edge:
            sp[0], sp[1] = sp[0] - (sp[1] - edge), edge
        edge = sp[0]
    x = X0
    # Every figure that fits in its part takes one size. A part too narrow for that size has its figure written
    # with its label under the bar, at the label's size, so the part the title is about is never the small one.
    fits = [d.one_line_size(p["figure"], width(p) - 16, (36, 24, 15), bold=True) for p in parts]
    inside = [f >= 24 and p.get("value") is not None for f, p in zip(fits, parts)]
    common = min([f for f, ok in zip(fits, inside) if ok] or [24])
    # The states run in the order of the work. Each takes a shade of the deck's own colour, the furthest along the
    # darkest, so a change of palette carries the whole picture and no state is an unexplained grey.
    first = c.get("furthest") == "first"
    for i, p in enumerate(parts):
        w = width(p)
        on = bool(p.get("highlight"))
        open_ = p.get("value") is None
        # The finished state is the darkest whether or not it is the one the title names; the highlight is a rule
        # under its part and its label in the accent, never a darker fill on an earlier state.
        fill, ink = kit.ramp(len(parts) - 1 - i if first else i, len(parts), light=0.8, dark=-0.2, accent=d.t.get("accent"))
        if open_:
            fill, ink = "card", "muted"
        d.box(s, x, y2, w, h2, fill=fill, line="muted" if open_ else None, radius=0)
        if i and not open_:
            d.line(s, x, y2, x, y2 + h2, color="FFFFFF", w=1.5)     # a hairline keeps two neighbouring shades apart
        if open_ or inside[i]:
            d.text(s, x + 8, y2, w - 16, h2, [[(p["figure"], {} if open_ else B)]], size=T_BODY if open_ else common, color=ink, align="c", anchor="m")
        lx, lw = spans[i][0] + 4, spans[i][1] - spans[i][0] - 8
        if on and not open_:
            d.box(s, x, y2 + h2, w, 4, fill="accent", radius=0)
        label = p["label"] if open_ or inside[i] else f"{p['figure']}  {p['label']}"
        if abs((spans[i][0] + spans[i][1]) / 2 - mids[i]) > max(w / 2, 24):
            d.line(s, mids[i], y2 + h2 + 1, (spans[i][0] + spans[i][1]) / 2, y2 + h2 + 9, color="muted")
        d.text(s, lx, y2 + h2 + 8, lw, 28, [[(label, B)]], size=T_HEAD, color="accent" if on else "ink", align="c", anchor="m")
        d.text(s, lx, y2 + h2 + 36, lw, 28, mid(p, "sub"), size=T_BODY, color="muted", align="c", anchor="m")
        x += w


# ------------------------------------------------------------------ a funnel, what it implies, and the pipeline
@layout("funnel_and_forecast", "A funnel, what its pass rate implies next, and the pipeline of what is kept", "Numbers",
        "What passed each filter and why the rest dropped, what does that rate imply for the next period, and where does the kept part stand?",
        "Three or four funnel stages drawn to scale with what each filter dropped and why, one forecast for the next period worked from "
        "the funnel's pass rate in a coloured box, and below them one joined row of three to five pipeline states to scale, which may "
        "end in a dotted piece for what is still to come. The slide compares two periods on purpose: set \"compares_periods\".",
        "There is no forecast drawn from the funnel (use funnel, stream_flow or whole_and_part), or the forecast is the whole message "
        "(use rising_bars_ask or big_number).",
        {"stages": S("list", required=True, min_items=3, max_items=4, fields={"figure": 20, "label": 44, "sub": 90},
                     note="Each with a numeric \"value\" that does not rise; \"sub\" says what the filter dropped and why"),
         "next": S("row", required=True, fields={"heading": 20, "lead": 60, "figure": 12, "working": 170},
                   note="The forecast: its period, the words before the figure, the figure, and the working that gets to it"),
         "strip_heading": S(max_chars=80),
         "steps": S("list", required=True, min_items=3, max_items=6, fields={"label": 24, "figure": 16, "sub": 44, "highlight": None, "dotted": None},
                    note="Pipeline states with a numeric \"value\", drawn to scale in one joined row; \"dotted\": true on a last piece that is "
                         "still to come (it needs no value); \"highlight\": true on the one the title is about")},
        {"title": "At this year's 40% pass rate, 70 lakh next year needs about 175 lakh found",
         "compares_periods": "This year's pass rate is the basis of next year's figure",
         "stages": [{"value": 80, "figure": "80 lakh", "label": "Found this year", "sub": "64 depots surveyed"},
                    {"value": 56, "figure": "56 lakh", "label": "Passed the volume check", "sub": "Dropped 24 lakh (19 depots): too few parcels a day"},
                    {"value": 32, "figure": "32 lakh", "label": "Passed the floor check", "sub": "Dropped 24 lakh (17 depots): no room for a line"},
                    {"value": 32, "figure": "32 lakh", "label": "Being fitted", "sub": "28 depots in scope"}],
         "next": {"heading": "Next year", "lead": "To fit 70 lakh, we must find about", "figure": "175 lakh",
                  "working": "40% of what was found this year passed both checks, so the target is divided by 40%."},
         "strip_heading": "Where the 32 lakh stands today, and what more goes live by March",
         "steps": [{"value": 6, "label": "Plan drafted", "figure": "6 lakh", "sub": "(8 depots)"},
                   {"value": 9, "label": "Plan signed", "figure": "9 lakh", "sub": "(10 depots)"},
                   {"value": 5, "label": "Being fitted", "figure": "5 lakh", "sub": "(4 depots)"},
                   {"value": 12, "label": "Live", "figure": "12 lakh", "sub": "(6 depots)", "highlight": True},
                   {"label": "More by March", "figure": "7 lakh", "sub": "(6 depots)", "dotted": True}],
         "source": "Depot tracker; next year worked from this year's pass rate (placeholder data)"})
def funnel_and_forecast(d: Deck, s, c):
    from pptx.enum.dml import MSO_LINE
    d.header(s, c)
    big = on_screen(d)
    y0 = BODY_Y0
    st, nx = c["stages"], c["next"]
    n = len(st)
    strip_h = 96 if big else 104
    under = 20 + 20 + 32 + 8 + strip_h                 # rule, heading and the joined row under the funnel
    sg = 8
    sh_ = max(52, min(96, int(((BODY_Y1 - y0 - under) - (n - 1) * sg) / n // 4 * 4)))
    fmax = 280 if big else 304
    cx = X0 + fmax / 2
    gap, rw = 24, (336 if big else 348)
    lw = BODY_W - rw - gap
    vmax = float(st[0]["value"])
    # To scale, but never narrower than the figure written on it.
    ws = [max(fmax * float(t["value"]) / vmax, kit.bold_width(str(mid(t, "figure")), d.shown(T_HEAD)) + 28) for t in st]
    ws.append(ws[-1])
    tx = X0 + fmax + 32
    for i, t in enumerate(st):
        last = i == n - 1
        yy = y0 + i * (sh_ + sg)
        a, b = ws[i] / 2, (ws[i] + ws[i + 1]) / 4
        _poly(d, s, [(cx - a, yy), (cx + a, yy), (cx + b, yy + sh_), (cx - b, yy + sh_)], "accent" if last else "grey")
        tw = ws[i]
        d.text(s, cx - tw / 2, yy + 4, tw, sh_ - 8, [[(mid(t, "figure"), B)]], size=T_HEAD, color="FFFFFF" if last else "ink",
               align="c", anchor="m", fit=False)
        has_sub = bool(mid(t, "sub"))
        d.text(s, tx, yy + 4, lw - fmax - 40, sh_ / 2 - 4 if has_sub else sh_ - 8, [[(t["label"], B)]], size=T_HEAD, anchor="b" if has_sub else "m")
        if has_sub:
            d.text(s, tx, yy + sh_ / 2 + 2, lw - fmax - 40, sh_ / 2 - 6, t["sub"], size=T_BODY, color="muted", anchor="t")
    fb = y0 + n * sh_ + (n - 1) * sg
    # the forecast on colour: one large figure, the words that lead to it and the working under a rule
    rx, ph = X0 + lw + gap, fb - y0
    d.box(s, rx, y0, rw, ph, fill="accent", radius=8)
    d.text(s, rx + 24, y0 + 16, rw - 48, 28, [[(mid(nx, "heading"), B)]], size=T_HEAD, color="FFFFFF", anchor="m")
    mid_y = y0 + ph * 0.46
    d.text(s, rx + 24, y0 + 48, rw - 48, mid_y - 36 - (y0 + 48), mid(nx, "lead"), size=T_HEAD, color="FFFFFF", anchor="b")
    d.text(s, rx + 24, mid_y - 32, rw - 48, 72, [[(nx["figure"], B)]], size=d.one_line_size(nx["figure"], rw - 48, (48, 36), True), color="FFFFFF",
           anchor="m", fit=False)
    if mid(nx, "working"):
        d.line(s, rx + 24, mid_y + 48, rx + rw - 24, mid_y + 48, color="FFFFFF")
        d.text(s, rx + 24, mid_y + 60, rw - 48, fb - (mid_y + 60) - 12, nx["working"], size=T_BODY, color="FFFFFF")
    # the pipeline: one joined row, widths to scale, then a dotted piece for what is still to come
    ry = fb + 20
    d.line(s, X0, ry, X1, ry)
    d.text(s, X0, ry + 16, BODY_W, 32, [[(mid(c, "strip_heading"), B)]], size=T_HEAD, anchor="m")
    steps = [p for p in c["steps"] if not p.get("dotted")]
    dots = [p for p in c["steps"] if p.get("dotted")][:1]
    by = ry + 56
    bh = max(72, min(strip_h, BODY_Y1 - by))
    dw = 216 if dots else 0
    W = BODY_W - dw
    least = 176 if big else 136
    total = sum(float(p["value"]) for p in steps) or 1.0
    raw = [max(W * float(p["value"]) / total, least) for p in steps]
    fixed = sum(r for r in raw if r == least)
    rest = sum(r for r in raw if r > least) or 1.0
    wid = [r if r == least else r * (W - fixed) / rest for r in raw] + [dw] * len(dots)
    x = X0
    for i, p in enumerate(steps + dots):
        dot, on, w = bool(p.get("dotted")), bool(p.get("highlight")), wid[i]
        fill = "accent" if on else ("card" if dot else kit.ramp(i, len(steps), light=0.82, dark=0.58, accent=d.t.get("accent"))[0])
        b = d.box(s, x, by, w, bh, fill=fill, line="muted" if dot else None, radius=0)
        if dot:
            b.line.dash_style = MSO_LINE.DASH
        col = "FFFFFF" if on else "ink"
        third = (bh - 16) / 3
        for key in ("label", "sub"):                 # each of the three lines of a cell is one line high
            wide = kit.bold_width(mid(p, key), d.shown(T_BODY), d.t.get("font") or "Calibri") * (1 if key == "label" else 0.93) if mid(p, key) else 0
            if wide > w - 12:                        # measured with the stored character widths, not guessed
                per_line = int(len(mid(p, key)) * (w - 12) / wide)
                raise ValueError(f"funnel_and_forecast: in the row under the funnel, the {key} \"{mid(p, key)}\" needs two lines and a cell "
                                 f"holds one line for each of its three texts. This cell is to scale and holds about {per_line} characters: "
                                 f"shorten the {key}" + (" or leave it out" if key == "sub" else "") + ".")
        d.text(s, x + 8, by + 8, w - 16, third, [[(p["label"], B)]], size=T_BODY, color=col, align="c", anchor="m")
        d.text(s, x + 8, by + 8 + third, w - 16, third, [[(mid(p, "figure"), B)]], size=T_HEAD, color=col, align="c", anchor="m", fit=False)
        if mid(p, "sub"):
            d.text(s, x + 8, by + 8 + 2 * third, w - 16, third, p["sub"], size=T_BODY, color=col, align="c", anchor="m")
        x += w
