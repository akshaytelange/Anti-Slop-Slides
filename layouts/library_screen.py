"""Five layouts that came out of redrawing a presentation by hand for a room.

Each one is a picture that still reads when the words are cut: a change beside a share of a
hundred, one square per item, a cost-and-payer grid, a team chart with its review rhythm, and
a process shown whole or with one step brought forward. Every layout draws at reading size and
at projected size; on a screen it shows fewer words, never another shape.
"""
from __future__ import annotations

from pptx.enum.shapes import MSO_SHAPE

from kit import BODY_H, BODY_W, BODY_Y0, BODY_Y1, T_BODY, T_CAPTION, T_HEAD, X0, Deck, est_lines
from library import B, S, centred_top, layout


def _screen(d: Deck) -> bool:
    return getattr(d, "mode", "read") == "present"


# ------------------------------------------------------------------ numbers
@layout("speed_control", "A change beside a share of a hundred", "Numbers",
        "Is one thing growing faster than the thing that should keep up with it?",
        "Two figures that belong together: how fast something grew (two bars on one scale) and how much of it is covered (dots out of a hundred).",
        "You have a series over time (use a line or column chart) or shares that are not out of one hundred.",
        {"left": S("row", required=True, fields={"label": 24, "sub": 60, "from_value": None, "from_label": 16,
                                                   "to_value": None, "to_label": 16, "detail": 110}),
         "right": S("row", required=True, fields={"label": 24, "sub": 60, "value": None, "value_label": 44,
                                                    "second": 6, "second_label": 44, "detail": 110})},
        {"title": "Supplier numbers are growing faster than the audits that keep them safe",
         "left": {"label": "Growth", "sub": "Suppliers added in the year, share of the base", "from_value": 18, "from_label": "2025",
                  "to_value": 34, "to_label": "2026", "detail": "Share of active suppliers that joined during the year."},
         "right": {"label": "Control", "sub": "Suppliers with a completed quality audit", "value": 22,
                   "value_label": "have a completed audit", "second": "55%", "second_label": "are audited after the first order",
                   "detail": "Audit register at year end; one dot is one supplier in a hundred."},
         "source": "Supplier register and audit register 2026 (placeholder data)"})
def speed_control(d: Deck, s, c):
    d.header(s, c)
    P = _screen(d)
    gap = 24
    w, h = (BODY_W - gap) / 2, BODY_H
    L, R = c["left"], c["right"]
    for i, side in enumerate((L, R)):
        x = X0 + i * (w + gap)
        d.box(s, x, BODY_Y0, w, h, fill="card", line="line")
        d.text(s, x + 32, BODY_Y0 + 24, w - 64, 28, side["label"], size=T_HEAD, bold=True, anchor="m")
        d.text(s, x + 32, BODY_Y0 + 56, w - 64, 32, side.get("sub", ""), size=T_BODY, color="muted")
        if side.get("detail") and not P:
            d.text(s, x + 32, BODY_Y1 - 64, w - 64, 48, side["detail"], size=T_CAPTION, color="muted", anchor="b")
    # left: two bars on one scale, so the change is to scale
    base, full, bw, bg = BODY_Y0 + 392, 216, 136, 72
    bx = X0 + (w - 2 * bw - bg) / 2
    top = max(float(L["from_value"]), float(L["to_value"])) or 1.0
    for j, (v, lab, fill) in enumerate(((L["from_value"], L.get("from_label", ""), "line"), (L["to_value"], L.get("to_label", ""), "muted"))):
        bh = max(4, full * float(v) / top)
        xx = bx + j * (bw + bg)
        d.box(s, xx, base - bh, bw, bh, fill=fill, radius=0)
        d.text(s, xx - 24, base - bh - 56, bw + 48, 48, f"{v}%", size=36, bold=True, align="c", anchor="b", wrap=False, fit=False)
        d.text(s, xx - 32, base + 8, bw + 64, 28, lab, size=T_BODY, color="muted", align="c")
    d.line(s, bx - 24, base, bx + 2 * bw + bg + 24, base, color="muted", w=1)
    # right: a hundred dots, the share in the accent
    x = X0 + w + gap
    n, dia, pitch = max(0, min(100, int(R["value"]))), 20, 28
    gx0, gy0 = x + 32, BODY_Y0 + 112
    for k in range(100):
        r_, c_ = divmod(k, 10)
        d.box(s, gx0 + c_ * pitch, gy0 + r_ * pitch, dia, dia, fill="accent" if k < n else "line", shape=MSO_SHAPE.OVAL)
    tx = gx0 + 10 * pitch + 24
    tw = x + w - 24 - tx
    d.text(s, tx, gy0 - 8, tw, 64, f"{n}%", size=48, bold=True, color="accent", wrap=False, fit=False)
    d.text(s, tx, gy0 + 60, tw, 72, R.get("value_label", ""), size=T_BODY)
    if R.get("second"):
        d.line(s, tx, gy0 + 148, tx + tw, gy0 + 148)
        d.text(s, tx, gy0 + 160, tw, 48, R["second"], size=36, bold=True, wrap=False, fit=False)
        d.text(s, tx, gy0 + 212, tw, 72, R.get("second_label", ""), size=T_BODY)


@layout("idea_grid", "One square for each item, shaded by how far it got", "Numbers",
        "How many of the things we started got to the end?",
        "Up to about sixty countable things (ideas, suppliers, cases) that pass through two to four stages. Each one stays visible, which a funnel loses.",
        "There are more than 64 items (use funnel) or the stages are not subsets of each other.",
        {"stages": S("list", required=True, min_items=2, max_items=4, fields={"label": 26, "value": None, "note": 50}),
         "unit": S(max_chars=60), "side": S("row", fields={"number": 10, "label": 50})},
        {"title": "Only 4 of the 40 suppliers we invited have placed a first order",
         "unit": "Each square is one supplier invited in 2026",
         "stages": [{"label": "Invited", "value": 40, "note": "All categories"},
                    {"label": "Documents complete", "value": 14, "note": "Most stop at the document stage"},
                    {"label": "Approved", "value": 8, "note": "Half of the complete files"},
                    {"label": "First order placed", "value": 4, "note": "Only these earn back the effort"}],
         "side": {"number": "6 weeks", "label": "of buyer time for each supplier assessed"},
         "source": "Supplier register 2026 (placeholder data)"})
def idea_grid(d: Deck, s, c):
    d.header(s, c)
    P = _screen(d)
    st = c["stages"]
    total = min(64, int(st[0]["value"]))
    cols, sq, g = 8, 48, 8
    gy0 = BODY_Y0 + 40
    d.text(s, X0, BODY_Y0, cols * (sq + g) - g, 28, c.get("unit", ""), size=T_BODY, color="muted")
    shades = ["chip", "grey", "muted", "accent"][-len(st):] if len(st) < 4 else ["chip", "grey", "muted", "accent"]
    shades = shades[:-1] + ["accent"]

    def shade(k):   # squares are ordered so the ones that got furthest come first
        for j in range(len(st) - 1, -1, -1):
            if k < int(st[j]["value"]):
                return shades[j]
        return shades[0]
    for k in range(total):
        r_, c_ = divmod(k, cols)
        f = shade(k)
        d.box(s, X0 + c_ * (sq + g), gy0 + r_ * (sq + g), sq, sq, fill=f, line="line" if f == "chip" else None, radius=4)
    lx = X0 + cols * (sq + g) + 56
    lw = X0 + BODY_W - lx
    side = c.get("side")
    rh = 68 if side else (BODY_H - 40 - 8 * (len(st) - 1)) / len(st)
    ly0 = BODY_Y0 if side else BODY_Y0 + 40
    for j, x_ in enumerate(st):
        y = ly0 + j * (rh + 8)
        last = j == len(st) - 1
        d.box(s, lx, y + (rh - 28) / 2, 28, 28, fill=shades[j], line="line" if shades[j] == "chip" else None, radius=4)
        d.text(s, lx + 44, y, 72, rh, str(x_["value"]), size=36, bold=True, color="accent" if last else "ink", anchor="m", wrap=False, fit=False)
        if x_.get("note") and not P:
            d.text(s, lx + 124, y + 8, lw - 124, 26, x_["label"], size=T_HEAD, bold=True, anchor="m")
            d.text(s, lx + 124, y + 36, lw - 124, 24, x_["note"], size=T_BODY, color="muted", anchor="m")
        else:
            d.text(s, lx + 124, y, lw - 124, rh, x_["label"], size=T_HEAD, bold=True, anchor="m")
    if side:
        y = BODY_Y0 + len(st) * (rh + 8) + 16
        hh = BODY_Y1 - y
        if hh >= 64:
            d.box(s, lx, y, lw, hh, fill="chip")
            d.text(s, lx + 24, y, 200, hh, side["number"], size=36, bold=True, anchor="m", wrap=False, fit=False)
            d.text(s, lx + 232, y + 8, lw - 256, hh - 16, side.get("label", ""), size=T_HEAD, anchor="m")


# --------------------------------------------------------------- comparison
@layout("who_pays", "Costs down the side, payers across, one mark per cost", "Comparison",
        "Who pays for which cost?",
        "Three to five costs (or duties) and two to four payers (or owners), where each cost has exactly one. One column can stand out.",
        "A cost is shared between payers (use plain_table and say how) or there are amounts to compare (use a chart).",
        {"payers": S("strings", required=True, min_items=2, max_items=4, item_chars=18),
         "rows": S("list", required=True, min_items=3, max_items=5, fields={"cost": 30, "payer": None, "how": 34, "detail": 70}),
         "how_label": S(max_chars=20), "focus_payer": S("int", note="1-based number of the payer the title is about; its column is tinted"),
         "example": S("card", max_items=4, fields={"label": 18}, note="Read version only: a worked example as up to four figures")},
        {"title": "The category that orders from a supplier pays to onboard it",
         "payers": ["Procurement", "Quality", "Category"], "focus_payer": 3, "how_label": "How it is charged",
         "rows": [{"cost": "Form and case system", "payer": 1, "how": "One yearly amount", "detail": "Set in the procurement plan"},
                  {"cost": "Quality audit", "payer": 2, "how": "Per audit", "detail": "From the quality budget, capped each year"},
                  {"cost": "Onboarding a supplier", "payer": 3, "how": "A charge per supplier", "detail": "Charged when the supplier is approved"},
                  {"cost": "Yearly re-check", "payer": 3, "how": "By measured hours", "detail": "Split by the orders each category placed"}],
         "source": "Draft charging rule (placeholder)"})
def who_pays(d: Deck, s, c):
    d.header(s, c)
    P = _screen(d)
    payers, rows = c["payers"], c["rows"]
    cw0, pw = 264, 148
    hx = X0 + cw0 + len(payers) * pw + 24
    hw = X0 + BODY_W - hx
    y0 = BODY_Y0
    focus = int(c["focus_payer"]) - 1 if c.get("focus_payer") else None
    body_h = BODY_H - 56
    rh = body_h / len(rows)
    if focus is not None:   # the paying column the title is about stands as one band behind the rows
        d.box(s, X0 + cw0 + focus * pw + 8, y0, pw - 16, 56 + body_h, fill="tint", radius=0)
    for j, p in enumerate(payers):
        d.text(s, X0 + cw0 + j * pw + 12, y0, pw - 24, 48, p, size=T_BODY, bold=True, align="c", anchor="m")
    d.text(s, hx, y0, hw, 48, c.get("how_label", "How"), size=T_BODY, bold=True, color="muted", anchor="m")
    for i, r in enumerate(rows):
        y = y0 + 56 + i * rh
        d.line(s, X0, y - 4, X0 + BODY_W, y - 4)
        d.text(s, X0, y, cw0 - 16, rh - 8, r["cost"], size=T_HEAD, bold=True, anchor="m")
        for j in range(len(payers)):
            cx, cy = X0 + cw0 + j * pw + pw / 2, y + (rh - 8) / 2
            if j == int(r["payer"]) - 1:
                d.box(s, cx - 16, cy - 16, 32, 32, fill="accent" if j == focus else "muted", shape=MSO_SHAPE.OVAL)
            else:
                d.box(s, cx - 4, cy - 4, 8, 8, fill="line", shape=MSO_SHAPE.OVAL)
        paras = [[(r["how"], B)]] + ([r["detail"]] if r.get("detail") and not P else [])
        d.text(s, hx, y, hw, rh - 8, paras, size=T_BODY, anchor="m", gap=2)


# ---------------------------------------------------------------- structure
@layout("hub_cadence", "A small team chart with its review rhythm under it", "Structure",
        "Who is in the team, and how often does it review progress?",
        "A small central team with two to four parts, and two or three regular reviews. Governance on one slide.",
        "The reporting lines are the point (use org_chart) or there is no regular review to show.",
        {"top": S("row", required=True, fields={"name": 30, "role": 50}),
         "reports": S("list", required=True, min_items=2, max_items=4, fields={"name": 22, "role": 30}, sub={"team": (3, 26)}),
         "cadence_label": S(max_chars=30),
         "cadence": S("list", required=True, min_items=2, max_items=3, fields={"when": 18, "who": 40, "what": 60}),
         "highlight": S("int", note="1-based number of the review the title is about; it carries the accent")},
        {"title": "A desk of nine reviews every open case each week",
         "top": {"name": "Onboarding lead", "role": "Reports to the head of procurement"},
         "reports": [{"name": "Intake", "role": "2 people", "team": ["Form and documents", "Supplier questions"]},
                     {"name": "Checks", "role": "4 people", "team": ["Finance", "Quality", "Legal"]},
                     {"name": "Category owners", "role": "3, one per category", "team": ["Bring suppliers", "Own the first order"]}],
         "cadence_label": "How it reviews", "highlight": 1,
         "cadence": [{"when": "Every week", "who": "Lead and case owners", "what": "Every case open more than ten days"},
                     {"when": "Every month", "who": "With category heads", "what": "Time to onboard and repeat requests"},
                     {"when": "Every quarter", "who": "With the head of procurement", "what": "Priorities and the charging rule"}],
         "source": "Proposed structure (placeholder)"})
def hub_cadence(d: Deck, s, c):
    d.header(s, c)
    P = _screen(d)
    y0 = BODY_Y0
    top, reps, cad = c["top"], c["reports"], c["cadence"]
    tw = 420
    tx = X0 + (BODY_W - tw) / 2
    d.box(s, tx, y0, tw, 64, fill="chip", line="muted")
    d.text(s, tx + 16, y0 + 6, tw - 32, 28, top["name"], size=T_HEAD, bold=True, align="c", anchor="m")
    d.text(s, tx + 16, y0 + 34, tw - 32, 24, top.get("role", ""), size=T_CAPTION if P else T_BODY, color="muted", align="c", anchor="m")
    n, g = len(reps), 16
    w = (BODY_W - g * (n - 1)) / n
    by = y0 + 96
    bh = 112 if P else 200
    d.line(s, X0 + BODY_W / 2, y0 + 64, X0 + BODY_W / 2, y0 + 80, color="muted", w=1)
    d.line(s, X0 + w / 2, y0 + 80, X0 + BODY_W - w / 2, y0 + 80, color="muted", w=1)
    for j, r in enumerate(reps):
        x = X0 + j * (w + g)
        d.line(s, x + w / 2, y0 + 80, x + w / 2, by, color="muted", w=1)
        d.box(s, x, by, w, bh, fill="card", line="line")
        ix = 0
        if all(q.get("icon") for q in reps):    # a small icon beside each part's name, on every part or on none
            import icons
            icons.draw(d, s, r["icon"], x + 16, by + 12, size=28, back="card")
            ix = 36
        d.text(s, x + 16 + ix, by + 12, w - 32 - ix, 28, r["name"], size=T_HEAD, bold=True, anchor="m")
        d.text(s, x + 16, by + 44, w - 32, 48 if P else 24, r.get("role", ""), size=T_BODY, color="muted")
        if not P and r.get("team"):
            d.line(s, x + 16, by + 76, x + w - 16, by + 76)
            d.bullets(s, x + 16, by + 84, w - 32, bh - 92, r["team"], size=T_BODY)
    cy = by + bh + 24
    d.text(s, X0, cy, BODY_W, 28, c.get("cadence_label", "How it reviews"), size=T_BODY, bold=True, color="muted", anchor="m")
    cy += 40
    ch = BODY_Y1 - cy
    m = len(cad)
    w = (BODY_W - g * (m - 1)) / m
    hot = int(c["highlight"]) - 1 if c.get("highlight") else None
    for j, k in enumerate(cad):
        x = X0 + j * (w + g)
        on = j == hot
        d.box(s, x, cy, w, ch, fill="accent" if on else "chip")
        col = "FFFFFF" if on else "ink"
        if P:
            d.text(s, x + 24, cy + 8, w - 48, ch / 2 - 8, k["when"], size=24, bold=True, color=col, anchor="b")
            d.text(s, x + 24, cy + ch / 2 + 4, w - 48, ch / 2 - 12, k.get("who", ""), size=T_HEAD, color=col)
        else:
            d.text(s, x + 24, cy + 12, w - 48, 32, k["when"], size=T_HEAD, bold=True, color=col, anchor="m")
            d.text(s, x + 24, cy + 48, w - 48, ch - 56, [[(k.get("who", ""), {**B, "color": col})], [(k.get("what", ""), {"color": col})]],
                   size=T_BODY, color=col, gap=2)


# ------------------------------------------------------------------ process
@layout("flow_focus", "A process as arrows, whole or with one step brought forward", "Process",
        "How does it work, and what happens at this step?",
        "A process of three to six steps that is too dense for one screen slide: show it whole with one phrase per step, "
        "then repeat the same arrows with one step in focus and a panel of up to three points about it.",
        "The process fits one slide with its details (use chevron_flow) or the steps have dates (use roadmap).",
        {"steps": S("list", required=True, min_items=3, max_items=6, fields={"name": 16, "line": 44}),
         "focus": S("int", note="1-based number of the step brought forward. With it, give \"panel\"; without it, the whole process is shown"),
         "highlight": S("int", note="1-based number of the step the title is about, when no step is in focus"),
         "panel": S("card", max_items=3, item_chars=70, fields={"head": 40, "number": 10, "number_label": 44},
                    note="head, up to three \"items\", and an optional large number with number_label"),
         "foot": S("row", fields={"label": 18, "text": 80}, note="One closing band under the whole process: the result")},
        {"title": "Every supplier file passes three checks at once",
         "steps": [{"name": "Submit", "line": "One online form"}, {"name": "Route", "line": "Owner checks it is complete"},
                   {"name": "Check", "line": "Three checks at once"}, {"name": "Approve", "line": "Category head signs"},
                   {"name": "First order", "line": "Live in the system"}],
         "focus": 3,
         "panel": {"head": "Check", "items": ["Finance confirms the bank details", "Quality reviews the certificates",
                                              "Legal reviews the contract on one template"],
                   "number": "3 days", "number_label": "for all three checks, down from 21"},
         "source": "Pilot process map (placeholder data)"})
def flow_focus(d: Deck, s, c):
    d.header(s, c)
    steps = c["steps"]
    n = len(steps)
    focus = int(c["focus"]) if c.get("focus") and c.get("panel") else None
    hi = focus or (int(c["highlight"]) if c.get("highlight") else 0)
    ov = 14
    cw = (BODY_W + ov * (n - 1)) / n
    ch = 72 if _screen(d) else 56
    foot = c.get("foot")
    colw = (BODY_W - 8 * (n - 1)) / n
    # The panel and the cards are as tall as what they say. What is left over is shared above and
    # below the picture, so a short step is not drawn as a large, mostly empty box.
    if focus:
        pts = (c["panel"].get("items") or [])
        row = 64 if _screen(d) else 56
        ph = max(104 + len(pts) * row + 16, 248 if c["panel"].get("number") else 0)
        need = ch + 24 + ph
    else:
        lines = max(est_lines(str(st.get("line", "")), colw - 32, d.shown(T_HEAD)) for st in steps)
        card_h = max(96, lines * d.shown(T_HEAD) * 1.9 + 40) // 8 * 8
        need = ch + 16 + card_h + (120 if foot else 0)
    y0 = centred_top(need)
    if y0 == BODY_Y0:           # nearly full: use the whole body, as before
        ph = BODY_Y1 - (y0 + ch + 24)
        card_h = BODY_Y1 - (y0 + ch + 16) - (120 if foot else 0)
    for i, st in enumerate(steps):
        on = i + 1 == hi
        d.chevron(s, X0 + i * (cw - ov), y0, cw, ch, st["name"], fill="accent" if on else "chip",
                  color="FFFFFF" if on else "ink", first=i == 0, size=T_HEAD, overlap=ov)
    top = y0 + ch + 16
    if focus:
        # one step brought forward: a pointer under its arrow, and one large panel about it
        px = X0 + (focus - 1) * (cw - ov) + cw / 2
        d.box(s, px - 14, top - 8, 28, 16, fill="accent", shape=MSO_SHAPE.ISOSCELES_TRIANGLE)
        py = top + 8
        d.box(s, X0, py, BODY_W, ph, fill="tint", line="accent", lw=1.5)
        p = c["panel"]
        num = p.get("number")
        tw = BODY_W - 96 - (360 if num else 0)
        d.text(s, X0 + 48, py + 32, tw, 48, p.get("head") or steps[focus - 1]["name"], size=24, bold=True, anchor="m")
        d.line(s, X0 + 48, py + 96, X0 + 48 + tw, py + 96, color="accent", w=1)
        step = (ph - 128) / max(1, len(pts))
        for k, t in enumerate(pts):
            yy = py + 104 + k * step
            d.circle(s, X0 + 66, yy + step / 2, 18, str(k + 1), fill="card", color="ink", line="accent")
            d.text(s, X0 + 104, yy, tw - 56, step, t, size=T_HEAD, anchor="m")
        if num:
            nx = X0 + BODY_W - 360
            d.line(s, nx - 24, py + 40, nx - 24, py + ph - 40)
            d.text(s, nx, py + ph / 2 - 84, 320, 80, num, size=48, bold=True, color="accent", anchor="b", wrap=False, fit=False)
            d.text(s, nx, py + ph / 2 + 12, 320, 80, p.get("number_label", ""), size=T_HEAD)
        return
    for i, st in enumerate(steps):
        x = X0 + i * (colw + 8)
        on = i + 1 == hi
        d.box(s, x, top, colw, card_h, fill="card", line="accent" if on else "line", lw=1.5 if on else 0.75)
        d.text(s, x + 16, top + 16, colw - 32, card_h - 32, st.get("line", ""), size=T_HEAD, anchor="m")
    if foot:
        fy = top + card_h + 16
        d.box(s, X0, fy, BODY_W, 104, fill="chip")
        d.text(s, X0 + 32, fy, 220, 104, foot.get("label", ""), size=T_HEAD, bold=True, color="muted", anchor="m")
        d.text(s, X0 + 252, fy, BODY_W - 284, 104, foot.get("text", ""), size=T_HEAD, bold=True, anchor="m")
