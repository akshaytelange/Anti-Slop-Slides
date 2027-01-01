"""Components: drawings that place themselves in any area, so a slide can combine two or three.

A layout is one fixed arrangement, made for one kind of message. A message that has two or three
parts of its own (what passed the filters, and what that means; where each project stands, and
the meeting that moves them) is drawn by the `composed` layout from these components instead of
by a new layout each time:

  funnel          stages to scale, with what each filter dropped
  bars            two to five amounts to scale, one of them marked
  stage_rows      one row an item, circles for the stage each has reached
  process_arrows  steps in order as arrows, with a line under each
  callout         one consequence on colour: the words, one large figure, the working
  pipeline_row    one joined row of states to scale, which may end in a dotted piece still to come
  meeting_band    the regular meeting that holds the work together, with its agenda

Every component is a function draw(d, s, p, x, y, w, h): it draws its content `p` inside that
area and nowhere else, at the deck's type sizes, in the pre-read and in the presentation version.
`PLACES` says where each may stand. The first component of a slide is the main one: it takes
about two thirds of the slide, and it is always a drawing, so a composition is never a set of
text boxes. Rules for the author are in references/components.md.
"""
from __future__ import annotations

import kit
from kit import T_BODY, T_HEAD, Deck

B = {"bold": True}
GAP = 24            # between two components side by side
ROW_GAP = 32        # above a row that runs under the others
MAIN_SHARE = 0.66   # of the width, when a component stands beside the main one

# arrangement -> the place of each component, in order
ARRANGEMENTS = {"side": ("main", "side"), "stack": ("main", "row"), "side_over_row": ("main", "side", "row")}
ARRANGEMENT_NOTE = {"side": "the main component on the left, a second one beside it",
                    "stack": "the main component across the slide, a second one in a row under it",
                    "side_over_row": "the main component on the left, a second beside it, a third in a row under both"}

# Limits are (pre-read, presentation). 0 on screen: the field is spoken, so it leaves the slide.
COMPONENTS = {
    "funnel": {"shows": "what passed each filter, to scale, and what was dropped", "places": ("main",),
               "lists": {"stages": (3, 4, 4, {"figure": (20, 14), "label": (40, 26), "sub": (80, 0)})}, "text": {}},
    "bars": {"shows": "two to five amounts to scale, such as today against a target", "places": ("main", "side"),
             "lists": {"bars": (2, 5, 4, {"figure": (14, 12), "label": (28, 22), "sub": (40, 0)})}, "text": {"unit": (40, 40)}},
    "stage_rows": {"shows": "how far each of three to five items has got", "places": ("main",),
                   "lists": {"rows": (3, 5, 5, {"name": (26, 22), "note": (70, 54)})}, "text": {},
                   "strings": {"stages": (3, 5, 16, 14)}},
    "process_arrows": {"shows": "steps in their order, with what happens in each", "places": ("main", "row"),
                       "lists": {"steps": (3, 5, 5, {"label": (20, 20), "text": (70, 40)})}, "text": {}},
    "callout": {"shows": "the one consequence the reader must take away, with its figure and working", "places": ("side",),
                "lists": {}, "text": {"heading": (24, 24), "lead": (110, 100), "figure": (12, 12), "working": (170, 120)}},
    "pipeline_row": {"shows": "where an amount stands today, state by state, and what is still to come", "places": ("row",),
                     "lists": {"steps": (3, 6, 5, {"label": (24, 14), "figure": (16, 10), "sub": (40, 0)})}, "text": {"heading": (80, 66)}},
    "meeting_band": {"shows": "the regular meeting that reviews the work, and what it decides", "places": ("row",),
                     "lists": {"agenda": (2, 4, 3, {"head": (26, 26), "text": (60, 0)})}, "text": {"name": (30, 26), "sub": (60, 50)}},
}
OWN_KEYS = {"component", "proves", "highlight"}
ROW_HEIGHT = {"pipeline_row": (136, 144), "meeting_band": (112, 128), "process_arrows": (136, 152)}   # (pre-read, presentation)


def _big(d: Deck) -> bool:
    return getattr(d, "big_type", False)


def _num(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def _get(p, k, default=""):
    v = p.get(k)
    return default if v in (None, "") else v


def _poly(d: Deck, s, pts, fill):
    fb = s.shapes.build_freeform(d.E(pts[0][0]), d.E(pts[0][1]), scale=1.0)
    fb.add_line_segments([(d.E(px), d.E(py)) for px, py in pts[1:]], close=True)
    sh = fb.convert_to_shape()
    sh.fill.solid()
    d.paint(sh.fill.fore_color, fill)
    sh.line.fill.background()
    d._flat(sh)
    return sh


# ------------------------------------------------------------------ the drawings
def funnel(d: Deck, s, p, x, y, w, h):
    st = p["stages"]
    n, sg = len(st), 8
    sh_ = max(48, min(112, int((h - (n - 1) * sg) / n // 4 * 4)))
    fmax = min(304.0, w * 0.42)
    cx = x + fmax / 2
    vmax = float(st[0]["value"])
    # To scale, but never narrower than the figure written on it.
    ws = [max(fmax * float(t["value"]) / vmax, kit.bold_width(str(_get(t, "figure")), d.shown(T_HEAD)) + 28) for t in st]
    ws.append(ws[-1])
    hot = int(p.get("highlight") or n)
    tx = x + fmax + 32
    for i, t in enumerate(st):
        on = i + 1 == hot
        yy = y + i * (sh_ + sg)
        a, b = ws[i] / 2, (ws[i] + ws[i + 1]) / 4
        _poly(d, s, [(cx - a, yy), (cx + a, yy), (cx + b, yy + sh_), (cx - b, yy + sh_)], "accent" if on else "grey")
        d.text(s, cx - ws[i] / 2, yy + 4, ws[i], sh_ - 8, [[(_get(t, "figure"), B)]], size=T_HEAD, color="FFFFFF" if on else "ink",
               align="c", anchor="m", fit=False)
        sub = _get(t, "sub")
        d.text(s, tx, yy + 4, x + w - tx, sh_ / 2 - 4 if sub else sh_ - 8, [[(t["label"], B)]], size=T_HEAD, anchor="b" if sub else "m")
        if sub:
            d.text(s, tx, yy + sh_ / 2 + 2, x + w - tx, sh_ / 2 - 6, sub, size=T_BODY, color="muted", anchor="t")


def _lines(d: Deck, txt, width: float, size: float, bold: bool = False) -> int:
    """Lines a text takes at the size it is drawn at in this version of the deck."""
    txt = str(txt or "")
    if not txt:
        return 0
    # Counted with the font's stored widths and real breaks at spaces, as PowerPoint sets it. Regular type runs about
    # 6% narrower than bold. A rough count by characters refused text that printed cleanly.
    return kit.bold_lines(txt, width if bold else width * 1.06, d.shown(size))


def _cut_word(d: Deck, texts, width: float, size: float, bold: bool = True) -> str:
    """The first word that is wider than a line of this width, and so would be split in two; "" when none is."""
    for txt in texts:
        for word in str(txt or "").split():
            if kit.bold_width(word, d.shown(size)) * (1.0 if bold else 0.94) > width:
                return word
    return ""


def _chars(d: Deck, width: float, size: float, bold: bool = False) -> int:
    """About how many characters one line of this width holds at this size."""
    return max(1, int(width * 0.75 / (d.shown(size) * (0.54 if bold else 0.5))))


def bars(d: Deck, s, p, x, y, w, h):
    big = _big(d)
    bs = p["bars"]
    n = len(bs)
    subs = any(_get(b, "sub") for b in bs)
    # Under each bar: its name, then its note, each with the lines the longest one needs in a slot this wide.
    # Fixed heights held one line each, so in a narrow place a name of three lines printed over its note.
    slot0 = w / n - 4
    # A name with a word wider than its slot is set one size smaller before it is refused: "Monday" under four
    # bars in the side place fits at the body size and would be split at the heading size.
    lab = next((z for z in (T_HEAD, T_BODY) if not _cut_word(d, [b["label"] for b in bs], slot0, z)), kit.T_CAPTION)
    cut = _cut_word(d, [b["label"] for b in bs], slot0, lab)
    if cut:
        raise ValueError(f"composed: the label \"{cut}\" is wider than its bar's slot ({int(slot0)} px with {n} bars in this place), so it "
                         f"would be split in two. Use a shorter word, fewer bars, or give the bars the main place.")
    name_h = max(_lines(d, b["label"], slot0, lab, True) for b in bs) * d.shown(lab) * 1.6
    sub_h = max((_lines(d, _get(b, "sub"), slot0, T_BODY) for b in bs), default=0) * d.shown(T_BODY) * 1.6
    lab_h = max((64 if big else 44) + ((0 if big else 40) if subs else 0), 10 + name_h + (4 + sub_h if subs else 0) + 6)
    if lab_h > h * 0.42:
        per = int(slot0 / (d.shown(T_HEAD) * 0.75))
        raise ValueError(f"composed: the names and notes under the {n} bars need {int(lab_h)} px of the {int(h)} px this place has, which leaves no "
                         f"room for the bars. A bar this narrow holds about {per} characters a line: shorten the labels to {per * 2} characters and "
                         "the notes to one line, use fewer bars, or give the bars the main place.")
    top = y + 64 + (28 if _get(p, "unit") else 0)
    base = y + h - lab_h
    if _get(p, "unit"):
        d.text(s, x, y, w, 24, p["unit"], size=T_BODY, color="muted")
    slot = w / n
    bw = min(136.0, slot * 0.56)
    vmax = max(float(b["value"]) for b in bs) or 1.0
    hot = int(p.get("highlight") or n)
    d.line(s, x, base, x + w, base, color="muted", w=1.25)
    for i, b in enumerate(bs):
        on = i + 1 == hot
        bx = x + i * slot + (slot - bw) / 2
        bh = max(8, (base - top) * float(b["value"]) / vmax)
        d.box(s, bx, base - bh, bw, bh, fill="accent" if on else "grey", radius=0)
        fig = _get(b, "figure", f"{b['value']:g}")
        d.text(s, x + i * slot + 4, base - bh - 56, slot - 8, 50, [[(fig, B)]], size=d.one_line_size(fig, slot - 8, (36, 24), True),
               color="accent" if on else "ink", align="c", anchor="b", fit=False)
        d.text(s, x + i * slot + 2, base + 10, slot - 4, max(56 if big else 36, name_h), [[(b["label"], B)]], size=lab, align="c", fit=False)
        if _get(b, "sub"):
            d.text(s, x + i * slot + 2, base + 10 + max(36, name_h + 4), slot - 4, max(sub_h, 20), b["sub"], size=T_BODY, color="muted", align="c", fit=False)


def stage_rows(d: Deck, s, p, x, y, w, h):
    rows, stages = p["rows"], p["stages"]
    rad, step = 10, 27          # circles closer than the review's touch distance, so a row of them reads as one mark
    name_w = min(248.0, w * 0.28)
    circ_w = len(stages) * step + 16
    stage_w = 152 if _big(d) else 136
    x_c, x_s = x + name_w, x + name_w + circ_w
    x_n = x_s + stage_w + 16
    notes = any(_get(r, "note") for r in rows) and x + w - x_n >= 160
    d.line(s, x, y, x + w, y, color="ink")
    row_h = min(104.0, h / len(rows))
    end = y + row_h * len(rows)
    d.line(s, x, end, x + w, end, color="ink")
    hot = int(p.get("highlight") or 0)
    for i, r in enumerate(rows):
        ry = y + i * row_h
        on = hot == i + 1
        if on:
            d.box(s, x, ry + 1, w, row_h - 2, fill="tint", radius=0)
        elif i and hot != i:
            d.line(s, x, ry, x + w, ry)
        d.text(s, x + 12, ry + 6, name_w - 20, row_h - 12, [[(r["name"], B)]], size=T_HEAD, anchor="m")
        k = max(0, min(len(stages), int(r.get("stage") or 0)))
        for q in range(len(stages)):
            colour = "accent" if on else "ink"
            d.circle(s, x_c + rad + q * step, ry + row_h / 2, rad, fill=colour if q < k else "card", line=None if q < k else colour)
        if k:
            d.text(s, x_s, ry + 6, stage_w, row_h - 12, stages[k - 1], size=T_BODY, color="muted", anchor="m")
        if notes and _get(r, "note"):
            d.text(s, x_n, ry + 6, x + w - x_n - 8, row_h - 12, r["note"], size=T_BODY, anchor="m")


def process_arrows(d: Deck, s, p, x, y, w, h):
    steps = p["steps"]
    n = len(steps)
    texts = any(_get(t, "text") for t in steps)
    ch = min(72.0, h) if texts else min(96.0, h)
    cw = w / n
    hot = int(p.get("highlight") or 0)
    for i, t in enumerate(steps):
        # A step's name stays inside its arrow and its note above the foot of the place. In a narrow place or in
        # larger type they would run out of both, so the slide is refused with what a step this wide holds.
        name_lines = _lines(d, t["label"], cw - 48, T_HEAD, True)
        note_lines = _lines(d, _get(t, "text"), cw - 40, T_BODY)
        if name_lines * d.shown(T_HEAD) * 1.6 > ch - 4:
            raise ValueError(f"composed: the name of step {i + 1} (\"{str(t['label'])[:28]}\") needs {name_lines} lines and its arrow holds "
                             f"{max(1, int((ch - 4) / (d.shown(T_HEAD) * 1.6)))}. With {n} steps in this place a name holds about "
                             f"{_chars(d, cw - 48, T_HEAD, True)} characters a line: shorten it, use fewer steps, or give the steps the full width.")
        if note_lines * d.shown(T_BODY) * 1.6 > h - ch - 8:
            raise ValueError(f"composed: the note under step {i + 1} (\"{str(_get(t, 'text'))[:28]}\") needs {note_lines} lines and "
                             f"{max(0, int((h - ch - 8) / (d.shown(T_BODY) * 1.6)))} fit under the arrows. With {n} steps a line holds about "
                             f"{_chars(d, cw - 40, T_BODY)} characters: shorten the note or use fewer steps.")
    for i, t in enumerate(steps):
        on = hot == i + 1
        cx = x + i * cw
        d.chevron(s, cx, y, cw, ch, t["label"], fill="accent" if on else kit.ramp(i, n, light=0.82, dark=0.58, accent=d.t.get("accent"))[0],
                  color="FFFFFF" if on else "ink", first=i == 0, size=T_HEAD)
        if _get(t, "text"):
            d.text(s, cx + 12, y + ch + 12, cw - 40, h - ch - 12, t["text"], size=T_BODY, color="ink")


def callout(d: Deck, s, p, x, y, w, h):
    h = min(h, 420.0)
    d.box(s, x, y, w, h, fill="accent", radius=8)
    pad = 24
    iw = w - 2 * pad
    fig, work = _get(p, "figure"), _get(p, "working")
    yy = y + 16
    if _get(p, "heading"):
        d.text(s, x + pad, yy, iw, 28, [[(p["heading"], B)]], size=T_HEAD, color="FFFFFF", anchor="m")
        yy += 36
    if not fig:
        # Words only: the consequence is the large line, the working under a rule; the block sits in the middle of the panel.
        lh = lambda size: d.shown(size) * 1.2 / 0.75   # noqa: E731
        lead = _get(p, "lead")
        lead_h = kit.bold_lines(lead, iw, d.shown(T_HEAD)) * lh(T_HEAD) + 4
        work_h = kit.est_lines(work, iw, d.shown(T_BODY)) * lh(T_BODY) + 4 if work else 0
        tight = lead_h + (24 + work_h if work else 0) > y + h - 12 - yy
        g = 6 if tight else 12
        need = lead_h + (2 * g + work_h if work else 0)
        top = max(yy, yy + (y + h - 16 - yy - need) / 2)
        d.text(s, x + pad, top, iw, lead_h, [[(lead, B)]], size=T_HEAD, color="FFFFFF", fit=False)
        if work:
            d.line(s, x + pad, top + lead_h + g, x + w - pad, top + lead_h + g, color="FFFFFF")
            d.text(s, x + pad, top + lead_h + 2 * g, iw, y + h - 10 - (top + lead_h + 2 * g), work, size=T_BODY, color="FFFFFF")
        return
    mid_y = y + h * (0.46 if work else 0.56)
    lead_lines = _lines(d, _get(p, "lead"), iw, T_BODY)      # the lead shrinks to the body size before it is refused
    if lead_lines * d.shown(T_BODY) * 1.6 > mid_y - 36 - yy + 6:
        raise ValueError(f"composed: the lead of the callout needs {lead_lines} lines and {max(1, int((mid_y - 36 - yy) / (d.shown(T_HEAD) * 1.6)))} "
                         f"fit between its heading and its figure. A line holds about {_chars(d, iw, T_HEAD)} characters: shorten the lead, "
                         "or drop the heading.")
    d.text(s, x + pad, yy, iw, mid_y - 36 - yy, _get(p, "lead"), size=T_HEAD, color="FFFFFF", anchor="b")
    d.text(s, x + pad, mid_y - 32, iw, 72, [[(fig, B)]], size=d.one_line_size(fig, iw, (36, 24), True), color="FFFFFF", anchor="m", fit=False)
    if work:
        d.line(s, x + pad, mid_y + 48, x + w - pad, mid_y + 48, color="FFFFFF")
        d.text(s, x + pad, mid_y + 60, iw, y + h - (mid_y + 60) - 12, work, size=T_BODY, color="FFFFFF")


def pipeline_row(d: Deck, s, p, x, y, w, h):
    from pptx.enum.dml import MSO_LINE
    big = _big(d)
    head = _get(p, "heading")
    by = y
    if head:
        d.text(s, x, y, w, 32, [[(head, B)]], size=T_HEAD, anchor="m")
        by = y + 40
    bh = y + h - by
    steps = [t for t in p["steps"] if not t.get("dotted")]
    dots = [t for t in p["steps"] if t.get("dotted")][:1]
    dw = 216 if dots else 0
    W = w - dw
    least = 176 if big else 136
    total = sum(float(t["value"]) for t in steps) or 1.0
    raw = [max(W * float(t["value"]) / total, least) for t in steps]
    fixed = sum(r for r in raw if r == least)
    rest = sum(r for r in raw if r > least) or 1.0
    wid = [r if r == least else r * (W - fixed) / rest for r in raw] + [dw] * len(dots)
    bx = x
    for i, t in enumerate(steps + dots):
        dot, on, bw = bool(t.get("dotted")), bool(t.get("highlight")), wid[i]
        # Shades of the deck's own colour, a little deeper at each stage, so a change of palette carries the row.
        fill = "accent" if on else ("card" if dot else kit.ramp(i, len(steps), light=0.82, dark=0.58, accent=d.t.get("accent"))[0])
        b = d.box(s, bx, by, bw, bh, fill=fill, line="muted" if dot else None, radius=0)
        if dot:
            b.line.dash_style = MSO_LINE.DASH
        col = "FFFFFF" if on else "ink"
        lines = 3 if any(_get(q, "sub") for q in p["steps"]) else 2
        part = (bh - 16) / lines
        # Each step holds its name, its figure and its note on a line of their own. A name or note that needs two
        # lines in a step this narrow prints over the figure, so the slide is refused with what would fit.
        for what, txt, bold in (("label", t["label"], True), ("note", _get(t, "sub"), False)):
            if _lines(d, txt, bw - 16, T_BODY, bold) * d.shown(T_BODY) * 1.5 > part + 4:
                per = int((bw - 16) / (d.shown(T_BODY) * (0.72 if bold else 0.67)))
                raise ValueError(f"composed: the {what} of step {i + 1} in the row (\"{str(txt)[:28]}\") needs more than the one line its step holds. "
                                 f"With {len(steps + dots)} steps this one holds about {per} characters: shorten the {what}, or use fewer steps.")
        d.text(s, bx + 8, by + 8, bw - 16, part, [[(t["label"], B)]], size=T_BODY, color=col, align="c", anchor="m")
        d.text(s, bx + 8, by + 8 + part, bw - 16, part, [[(_get(t, "figure"), B)]], size=T_HEAD, color=col, align="c", anchor="m", fit=False)
        if _get(t, "sub"):
            d.text(s, bx + 8, by + 8 + 2 * part, bw - 16, part, t["sub"], size=T_BODY, color=col, align="c", anchor="m")
        bx += bw


def meeting_band(d: Deck, s, p, x, y, w, h):
    items = p["agenda"]
    d.box(s, x, y, w, h, fill="tint", radius=8)
    name_w = min(340.0, w * 0.3)
    sub = _get(p, "sub")
    d.text(s, x + 20, y + 10, name_w - 28, (h - 20) / 2 if sub else h - 20, [[(p["name"], B)]], size=T_HEAD, anchor="b" if sub else "m")
    if sub:
        d.text(s, x + 20, y + h / 2 + 2, name_w - 28, h / 2 - 12, sub, size=T_BODY, color="muted", anchor="t")
    cw = (w - name_w - 12) / len(items)
    for i, a in enumerate(items):
        ax = x + name_w + i * cw
        d.line(s, ax, y + 16, ax, y + h - 16, color="muted")
        text = _get(a, "text")
        # The point and its note are one block in the middle of the band. Two halves of the band held two lines
        # each, so a note of three lines ran to the band's lower edge.
        lines = _lines(d, a["head"], cw - 28, T_BODY, True) + _lines(d, text, cw - 28, T_BODY)
        if lines * d.shown(T_BODY) * 1.6 > h - 12:
            raise ValueError(f"composed: point {i + 1} of the meeting band (\"{str(a['head'])[:28]}\") needs {lines} lines with its note and the "
                             f"band holds {int((h - 12) / (d.shown(T_BODY) * 1.6))}. With {len(items)} points a line holds about "
                             f"{_chars(d, cw - 28, T_BODY)} characters: shorten the note or use fewer points.")
        paras = [[(a["head"], B)]] + ([[(text, {"color": "muted"})]] if text else [])
        d.text(s, ax + 16, y + 6, cw - 28, h - 12, paras, size=T_BODY, anchor="m", fit=False)


DRAW = {"funnel": funnel, "bars": bars, "stage_rows": stage_rows, "process_arrows": process_arrows, "callout": callout,
        "pipeline_row": pipeline_row, "meeting_band": meeting_band}


# ------------------------------------------------------------------ placing them
def areas(d: Deck, c: dict, x0, y0, x1, y1) -> list[tuple[float, float, float, float]]:
    """The area of each component of a composed slide, in the order they are given."""
    comps = c["components"]
    places = ARRANGEMENTS[c["arrangement"]]
    top_h = y1 - y0
    out = []
    if "row" in places:
        kind = comps[places.index("row")]["component"]
        rh = ROW_HEIGHT.get(kind, (136, 144))[1 if _big(d) else 0]
        top_h = y1 - y0 - rh - ROW_GAP
    main_w = round((x1 - x0) * MAIN_SHARE) if "side" in places else x1 - x0
    for place in places:
        if place == "main":
            out.append((x0, y0, main_w, top_h))
        elif place == "side":
            out.append((x0 + main_w + GAP + 8, y0, x1 - x0 - main_w - GAP - 8, top_h))
        else:
            out.append((x0, y0 + top_h + ROW_GAP, x1 - x0, y1 - y0 - top_h - ROW_GAP))
    return out


def draw(d: Deck, s, c: dict, x0, y0, x1, y1):
    rects = areas(d, c, x0, y0, x1, y1)
    places = ARRANGEMENTS[c["arrangement"]]
    for p, place, (x, y, w, h) in zip(c["components"], places, rects):
        DRAW[p["component"]](d, s, p, x, y, w, h)


# ------------------------------------------------------------------ the rules
def _limit(pair, mode):
    return pair[1 if mode == "present" else 0]


def problems(c: dict, n: int, mode: str = "read") -> list[str]:
    """What stops a composed slide from being built: a component that does not prove the title,
    one in a place it cannot stand, content over its limits, amounts that cannot be drawn."""
    import checks
    out: list[str] = []
    at = f"slide {n} (composed)"
    arr, comps = c.get("arrangement"), c.get("components")
    if arr not in ARRANGEMENTS:
        return [f"{at} arrangement: one of {', '.join(ARRANGEMENTS)}. Run `build_layouts.py components`."]
    if not isinstance(comps, list) or not all(isinstance(p, dict) for p in comps):
        return [f"{at} components: a list of two or three components."]
    places = ARRANGEMENTS[arr]
    if len(comps) != len(places):
        out.append(f"{at} components: \"{arr}\" takes {len(places)} components ({ARRANGEMENT_NOTE[arr]}), and the slide has {len(comps)}. "
                   "A slide holds three components at most; a fourth is a second slide.")
        return out
    kinds = [p.get("component") for p in comps]
    title = str(c.get("title") or "")
    title_keys = checks.stems(title) | checks.numbers_in(title)
    seen_proves = set()
    for i, (p, place) in enumerate(zip(comps, places)):
        kind = p.get("component")
        here = f"{at} components[{i}]"
        if kind not in COMPONENTS:
            out.append(f"{here}: unknown component '{kind}'. There are: {', '.join(COMPONENTS)}.")
            continue
        spec = COMPONENTS[kind]
        here = f"{at} components[{i}] ({kind})"
        if place not in spec["places"]:
            can = " or ".join({"main": "the main one", "side": "the one beside it", "row": "the row underneath"}[x] for x in spec["places"])
            out.append(f"{here}: it is placed as {'the main component' if place == 'main' else 'the ' + place}, and a {kind} can only be {can}. "
                       "Reorder the components or choose another arrangement.")
        proves = str(p.get("proves") or "")
        if len(proves.split()) < 4:
            out.append(f"{here} proves: required. Say in a sentence which part of the title this component proves. A component that proves "
                       "nothing in the title does not belong on the slide.")
        elif mode == "read":
            if not (checks.stems(proves) | checks.numbers_in(proves)) & title_keys:
                out.append(f"{here} proves: \"{proves}\" names nothing that is in the title. Each component proves a part of the title; "
                           "rewrite the title so it states this part, or take the component off the slide.")
            if proves.strip().lower() in seen_proves:
                out.append(f"{here} proves: the same as another component's. Two components that prove the same thing are one too many.")
            seen_proves.add(proves.strip().lower())
        known = set(spec["lists"]) | set(spec["text"]) | set(spec.get("strings", {})) | OWN_KEYS
        for k in p:
            if k not in known:
                out.append(f"{here}: field '{k}' is not used by this component.")
        for k, pair in spec["text"].items():
            cap = _limit(pair, mode)
            if cap and len(str(p.get(k) or "")) > cap:
                out.append(f"{here}.{k}: {len(str(p[k]))} characters, room for {cap}.")
        for k, (lo, hi, cap, cap_p) in spec.get("strings", {}).items():
            vals = p.get(k) or []
            if not lo <= len(vals) <= hi:
                out.append(f"{here}.{k}: {len(vals)} items, takes {lo} to {hi}.")
            for j, v in enumerate(vals):
                if len(str(v)) > (cap_p if mode == "present" else cap):
                    out.append(f"{here}.{k}[{j}]: {len(str(v))} characters, room for {cap_p if mode == 'present' else cap}.")
        for k, (lo, hi, hi_p, fields) in spec["lists"].items():
            items = p.get(k) or []
            top = hi_p if mode == "present" else hi
            if not lo <= len(items) <= top:
                out.append(f"{here}.{k}: {len(items)} items, takes {lo} to {top}.")
            for j, item in enumerate(items):
                for f, pair in fields.items():
                    cap = _limit(pair, mode)
                    if cap and len(str(item.get(f) or "")) > cap:
                        out.append(f"{here}.{k}[{j}].{f}: {len(str(item[f]))} characters, room for {cap}.")
        out += _amount_problems(kind, p, here)
    if len(set(kinds)) < len(kinds):
        out.append(f"{at} components: the same component twice. Two of one kind are a comparison: use one component with more items, or a layout.")
    if kinds == ["funnel", "callout", "pipeline_row"]:
        out.append(f"{at}: a funnel, a callout and a pipeline row is the layout funnel_and_forecast. Use that layout; it is drawn for exactly this.")
    if mode == "present":
        out = [o.replace(f"slide {n} (", f"slide {n}, presentation version (") for o in out]
    return out


def _amount_problems(kind: str, p: dict, here: str) -> list[str]:
    out = []
    if kind == "funnel":
        vals = [t.get("value") for t in p.get("stages") or []]
        if not all(_num(v) and v > 0 for v in vals):
            out.append(f"{here}.stages: every stage needs a numeric \"value\" above zero to be drawn to scale.")
        elif any(b > a for a, b in zip(vals, vals[1:])):
            out.append(f"{here}.stages: a later stage is larger than the one before it. A funnel's values fall or stay level.")
    if kind == "bars" and not all(_num(b.get("value")) and b["value"] > 0 for b in p.get("bars") or []):
        out.append(f"{here}.bars: every bar needs a numeric \"value\" above zero to be drawn to scale.")
    if kind == "pipeline_row":
        steps = p.get("steps") or []
        if any(not _num(t.get("value")) or t["value"] <= 0 for t in steps if not t.get("dotted")):
            out.append(f"{here}.steps: every step that is not \"dotted\" needs a numeric \"value\" above zero to be drawn to scale.")
        if sum(1 for t in steps if t.get("dotted")) > 1 or any(t.get("dotted") for t in steps[:-1]):
            out.append(f"{here}.steps: only the last step may be \"dotted\" (what is still to come).")
    if kind == "stage_rows":
        top = len(p.get("stages") or [])
        for j, r in enumerate(p.get("rows") or []):
            if not isinstance(r.get("stage"), int) or isinstance(r.get("stage"), bool) or not 1 <= r["stage"] <= top:
                out.append(f"{here}.rows[{j}].stage: the number of the stage this row has reached, 1 to {top}.")
    for key in ("highlight",):
        if p.get(key) is not None and kind != "pipeline_row":
            size = len(p.get({"funnel": "stages", "bars": "bars", "stage_rows": "rows", "process_arrows": "steps"}.get(kind, "")) or [])
            if not size or not isinstance(p[key], int) or isinstance(p[key], bool) or not 1 <= p[key] <= size:
                out.append(f"{here}.highlight: the number of the item the title is about, 1 to {size}." if size else f"{here}.highlight: not used by this component.")
    return out


def to_screen(comps: list, shorten) -> list:
    """The presentation version of a slide's components: the same drawings, fewer words."""
    import copy
    out = []
    for p in comps:
        p = copy.deepcopy(p)
        spec = COMPONENTS.get(p.get("component"))
        if spec:
            for k, pair in spec["text"].items():
                if isinstance(p.get(k), str):
                    p[k] = shorten(p[k], pair[1])
            for k, v in spec.get("strings", {}).items():
                if isinstance(p.get(k), list):
                    p[k] = [shorten(str(x), v[3]) for x in p[k]]
            for k, (_, _, hi_p, fields) in spec["lists"].items():
                items = list(p.get(k) or [])
                hl = p.get("highlight")
                if len(items) > hi_p and isinstance(hl, int) and not isinstance(hl, bool) and hi_p < hl <= len(items):
                    # the bar the title names stays on screen: it takes the last place that is shown
                    items = items[:hi_p - 1] + [items[hl - 1]]
                    p["highlight"] = hi_p
                items = items[:hi_p]
                for item in items:
                    for f, pair in fields.items():
                        if pair[1] == 0:
                            item.pop(f, None)
                        elif isinstance(item.get(f), str):
                            item[f] = shorten(item[f], pair[1])
                p[k] = items
        out.append(p)
    return out


def listing() -> str:
    """What `build_layouts.py components` prints."""
    lines = ["Components: drawings that place themselves in an area. The `composed` layout puts two or three on one slide.", "",
             "Use a single layout when one drawing proves the whole title. Compose when the title has two or three parts and each",
             "needs its own drawing. Draw a new layout only when no component and no layout can draw a part.", "", "Arrangements:"]
    lines += [f"  {k:<14} {v}" for k, v in ARRANGEMENT_NOTE.items()]
    lines += ["", "Components (place, then fields with their limits: pre-read / presentation, 0 = spoken, not shown):"]
    for kind, spec in COMPONENTS.items():
        lines.append(f"  {kind:<15} {spec['shows']}")
        lines.append(f"  {'':<15} place: {', '.join(spec['places'])}")
        for k, (a, b) in spec["text"].items():
            lines.append(f"  {'':<15} {k}: {a} / {b} characters")
        for k, (lo, hi, a, b) in spec.get("strings", {}).items():
            lines.append(f"  {'':<15} {k}: {lo} to {hi} names of {a} / {b} characters")
        for k, (lo, hi, hi_p, fields) in spec["lists"].items():
            inner = ", ".join(f"{f} {a}/{b}" for f, (a, b) in fields.items())
            lines.append(f"  {'':<15} {k}: {lo} to {hi} ({hi_p} on screen), each: {inner}")
            if kind in ("pipeline_row", "bars", "funnel"):
                lines.append(f"  {'':<15} every one of them also needs \"value\", a number: the drawing is to scale")
    lines += ["", "Every component carries \"component\" and \"proves\": the part of the title it proves. The first is the main one."]
    return "\n".join(lines)
