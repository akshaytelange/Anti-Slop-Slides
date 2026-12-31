"""Seven structure layouts: shapes consulting decks use that the library could not draw.

Organisation chart, hub and spokes, journey map, waffle grid, nine-box grid,
strategy house and value chain. The need for each came out of a review of a
public consulting template; every layout here is drawn from scratch with the
kit, and no slide, icon or text of that template is stored in this repository.
See references/consulting-layout-coverage.md.
"""
from __future__ import annotations

from pptx.enum.shapes import MSO_SHAPE

from pptx.util import Pt

from kit import BODY_H, BODY_W, BODY_Y0, BODY_Y1, T_BODY, T_CAPTION, T_HEAD, X0, X1, Deck, gx, gy
from library import B, S, layout
from library_more import GAP, MUTED

DARK = ("card", -0.46)   # the darkest neutral step, for parts that are context


def _present(d: Deck) -> bool:
    return getattr(d, "big_type", False)   # see library.on_screen


# ---------------------------------------------------------------- structure
def _node(d: Deck, s, x, y, w, h, m, on=False, small=False):
    d.box(s, x, y, w, h, fill="accent" if on else ("card" if small else "panel"), line="line" if small and not on else None)
    # On a screen the names are set one size up; they step back down where a box is too small.
    big = d.mode == "present"
    paras = [[(m["name"], {"bold": True, "color": "FFFFFF" if on else "ink"})]]
    if m.get("role"):
        paras.append([(m["role"], {"color": "FFFFFF" if on else "muted", **({"size": T_BODY} if big else {})})])
    d.text(s, x + 16, y + 4, w - 32, h - 8, paras, size=T_HEAD if big else T_BODY, floor=T_BODY, anchor="m")


@layout("org_chart", "Organisation chart: who reports to whom", "Structure",
        "Who reports to whom, and where does this team or role sit?",
        "One head, two to five direct reports and, under each, up to four teams or roles. Mark the box the title is about.",
        "You want to show what each person brings (use team) or how a question breaks down (use issue_tree).",
        {"top": S("row", required=True, fields={"name": 34, "role": 60}),
         "reports": S("list", required=True, min_items=2, max_items=5, fields={"name": 24, "role": 30}, sub={"team": (4, 30)}),
         "highlight": S(note="Name of the direct report the title is about")},
        {"title": "Onboarding has no single owner, because four teams report to four different heads",
         "top": {"name": "Chief operating officer", "role": "Accountable for supplier onboarding"},
         "highlight": "Supplier quality",
         "reports": [{"name": "Procurement", "role": "Director", "team": ["Category managers", "Supplier data"]},
                     {"name": "Supplier quality", "role": "Director", "team": ["Audit team", "Certificates desk", "Laboratory"]},
                     {"name": "Finance", "role": "Director", "team": ["Vendor master", "Tax and compliance"]},
                     {"name": "Legal", "role": "General counsel", "team": ["Contracts"]}],
         "source": "Organisation chart 2026 (placeholder)"})
def org_chart(d: Deck, s, c):
    d.header(s, c)
    big = _present(d)
    top, reports = c["top"], c["reports"]
    n = len(reports)
    w = (BODY_W - GAP * (n - 1)) / n
    bh, tw = (112, 480) if big else (72, 336)
    mid = X0 + BODY_W / 2
    _node(d, s, mid - tw / 2, BODY_Y0, tw, bh, top)
    drop = 32 if big else 24
    bus = BODY_Y0 + bh + drop
    d.line(s, mid, BODY_Y0 + bh, mid, bus)
    d.line(s, X0 + w / 2, bus, X1 - w / 2, bus)
    y2 = bus + drop
    most = max(len(r.get("team") or []) for r in reports)
    if big:
        # On screen each report is one tall card down to the foot of the slide: its name and
        # role at the head, its teams listed inside. Nothing is drawn small, nothing is left blank.
        ch = BODY_Y1 - y2 if most else 144
        for i, r in enumerate(reports):
            x = X0 + i * (w + GAP)
            on = r["name"] == c.get("highlight")
            d.line(s, x + w / 2, bus, x + w / 2, y2)
            d.box(s, x, y2, w, ch, fill="tint" if on else "card", line="accent" if on else "line", lw=1.75 if on else 0.75)
            d.box(s, x, y2, w, 104, fill="accent" if on else "panel")
            paras = [[(r["name"], {"bold": True, "color": "FFFFFF" if on else "ink", "size": T_HEAD})]]
            if r.get("role"):
                paras.append([(r["role"], {"color": "FFFFFF" if on else "muted"})])
            d.text(s, x + 16, y2 + 8, w - 32, 88, paras, size=T_BODY, anchor="m")
            if r.get("team"):
                d.bullets(s, x + 16, y2 + 128, w - 32, ch - 144, r["team"], size=T_BODY, spread=1.4)
        return
    # In the pre-read the team boxes share the height under their head, so a chart with few
    # teams reaches down the slide instead of stopping half way.
    kstep = min(104, (BODY_Y1 - y2 - bh - 16 + 16) / max(1, most))
    kh = kstep - 16
    for i, r in enumerate(reports):
        x = X0 + i * (w + GAP)
        d.line(s, x + w / 2, bus, x + w / 2, y2)
        _node(d, s, x, y2, w, bh, r, on=r["name"] == c.get("highlight"))
        kids = r.get("team") or []
        yy = y2 + bh + 16
        if kids:
            d.line(s, x + 16, y2 + bh, x + 16, yy + (len(kids) - 1) * kstep + kh / 2)
        for k in kids:
            d.line(s, x + 16, yy + kh / 2, x + 32, yy + kh / 2)
            _node(d, s, x + 32, yy, w - 32, kh, {"name": k}, small=True)
            yy += kstep


# ------------------------------------------------------------------ process
@layout("hub_spoke", "Hub and spokes: one centre and the parts around it", "Process",
        "What are the parts around one central thing, and which one matters most?",
        "Four to six forces, factors or functions that all act on one centre: forces on a market, parts of an operating model, causes of one result.",
        "The parts follow each other (use chevron_flow or cycle_loop) or split a question into branches (use issue_tree).",
        {"centre": S(required=True, max_chars=40),
         "parts": S("list", required=True, min_items=4, max_items=6, fields={"name": 24, "text": 90}),
         "highlight": S(note="Name of the part the title is about")},
        {"title": "Four things shape onboarding time, and the intake form touches all of them",
         "centre": "Days to onboard a supplier", "highlight": "Intake form",
         "parts": [{"name": "Intake form", "text": "Four versions in use; half the cases come back incomplete"},
                   {"name": "Quality audit", "text": "Booked only after finance has finished"},
                   {"name": "Vendor master", "text": "Typed in again by hand from the form"},
                   {"name": "Tax check", "text": "Waits for documents the form does not ask for"}],
         "source": "Process review 2026 (placeholder)"})
def hub_spoke(d: Deck, s, c):
    """Large panels that meet in the middle, with one ring laid over the place
    where they meet: the slide reads as one shape with a centre."""
    d.header(s, c)
    big = _present(d)
    parts = c["parts"]
    half = (len(parts) + 1) // 2
    r = 128
    cx, cy = X0 + BODY_W / 2 - 2, BODY_Y0 + BODY_H / 2      # two pixels left of centre keeps the ring on the 4 px lattice
    pw = (BODY_W - GAP) / 2
    tw = pw - 24 - r - 32               # text keeps clear of the ring
    for side, group in ((0, parts[:half]), (1, parts[half:])):
        n = len(group)
        ph = (BODY_H - GAP * (n - 1)) / n
        for i, p in enumerate(group):
            x = X0 if side == 0 else X1 - pw
            y = BODY_Y0 + i * (ph + GAP)
            on = p["name"] == c.get("highlight")
            d.box(s, x, y, pw, ph, fill="accent" if on else "panel")
            ink = "FFFFFF" if on else "ink"
            paras = [[(p["name"], {"bold": True, "size": T_HEAD, "color": ink})]]
            if p.get("text"):
                paras.append([(p["text"], {"color": ink})])
            tx = x + 24 if side == 0 else x + pw - 24 - tw
            d.text(s, tx, y + 20, tw, ph - 40, paras, size=T_BODY, gap=8, anchor="m")
    d.box(s, cx - r, cy - r, 2 * r, 2 * r, fill="card", line=DARK, shape=MSO_SHAPE.OVAL, lw=3)
    d.text(s, cx - r + 28, cy - 64, 2 * r - 56, 128, [[(c["centre"], {"bold": True, "size": T_HEAD})]], align="c", anchor="m")


def _smooth(pts, per=12):
    """Points of a smooth curve through pts (left to right) that never swings
    past a point: a monotone cubic, sampled so it can be drawn as short lines."""
    n = len(pts)
    if n < 3:
        return list(pts)
    dx = [pts[i + 1][0] - pts[i][0] for i in range(n - 1)]
    sl = [(pts[i + 1][1] - pts[i][1]) / dx[i] for i in range(n - 1)]
    m = [sl[0]] + [0 if sl[i - 1] * sl[i] <= 0 else 2 * sl[i - 1] * sl[i] / (sl[i - 1] + sl[i]) for i in range(1, n - 1)] + [sl[-1]]
    out = [pts[0]]
    for i in range(n - 1):
        (x0, y0), (x1, y1) = pts[i], pts[i + 1]
        for k in range(1, per + 1):
            u = k / per
            h00, h10, h01, h11 = 2 * u**3 - 3 * u**2 + 1, u**3 - 2 * u**2 + u, -2 * u**3 + 3 * u**2, u**3 - u**2
            out.append((x0 + u * dx[i], h00 * y0 + h10 * dx[i] * m[i] + h01 * y1 + h11 * dx[i] * m[i + 1]))
    return out


@layout("journey_map", "Journey map: how it feels at each stage", "Process",
        "How does the experience rise and fall across the stages, and where is the low point?",
        "Three to five stages a customer, supplier or employee goes through, with up to three touchpoints in each, scored from 1 (hard) to 5 (easy).",
        "You have no evidence for the scores (use chevron_flow) or the stages have measured counts (use funnel).",
        {"stages": S("list", required=True, min_items=3, max_items=5, fields={"name": 16, "what": 60, "feel": 70}),
         "touchpoints": S("list", required=True, min_items=3, max_items=12, fields={"label": 20},
                          note="Each also takes stage (1-based) and score: 1 (hard) to 5 (easy). The lowest one is marked"),
         "high_label": S(max_chars=10), "low_label": S(max_chars=10), "feel_label": S(max_chars=16)},
        {"title": "Suppliers start out content and lose patience at the document check",
         "stages": [{"name": "Invitation", "what": "Buyer sends the invitation and the form", "feel": "It was clear what they wanted from us"},
                    {"name": "Form", "what": "Supplier fills in the form", "feel": "Long, but we managed in one sitting"},
                    {"name": "Document check", "what": "Three teams ask for documents in turn", "feel": "We sent the same certificate twice"},
                    {"name": "Audit", "what": "Site visit is booked and held", "feel": "The date arrived without warning"},
                    {"name": "First order", "what": "Supplier is live and receives an order", "feel": "A relief, and the portal works well"}],
         "touchpoints": [{"stage": 1, "score": 4, "label": "Invitation email"}, {"stage": 1, "score": 5, "label": "Call with the buyer"},
                         {"stage": 2, "score": 3, "label": "Online form"}, {"stage": 2, "score": 2, "label": "Tax fields"},
                         {"stage": 3, "score": 2, "label": "Finance request"}, {"stage": 3, "score": 1, "label": "Repeat request"},
                         {"stage": 4, "score": 2, "label": "Audit date"}, {"stage": 4, "score": 4, "label": "Site visit"},
                         {"stage": 5, "score": 4, "label": "Portal access"}, {"stage": 5, "score": 5, "label": "First order"}],
         "source": "Supplier interviews 2026 (placeholder; the quotes are examples)"})
def journey_map(d: Deck, s, c):
    d.header(s, c)
    big = _present(d)
    st = c["stages"]
    n = len(st)
    tps = sorted(c["touchpoints"], key=lambda t: int(t.get("stage", 0)))
    per = [[t for t in tps if int(t.get("stage", 0)) == i + 1] for i in range(n)]
    for t in tps:
        if not 1 <= int(t.get("stage", 0)) <= n or not 1 <= float(t.get("score", 0)) <= 5:
            raise ValueError(f"journey_map: touchpoint '{t.get('label')}' needs a stage from 1 to {n} and a score from 1 (hard) to 5 (easy).")
    if max(len(g) for g in per) > 3:
        raise ValueError("journey_map: a stage holds at most three touchpoints.")
    lab = 112
    w = (BODY_W - lab) / n
    head_h = 64 if big else 88
    stripe = 96 if big else 88
    band_y, band_h = BODY_Y0 + head_h + 8, 3 * stripe
    g = s.shapes.add_group_shape()     # the band is one background object; labels are laid over it
    d.box(g, X0 + lab, band_y, BODY_W - lab, band_h, fill="panel", radius=0)
    d.text(s, X0, band_y, lab - 16, stripe, c.get("high_label") or "Easy", size=T_BODY, bold=True, anchor="m")
    d.text(s, X0, band_y + 2 * stripe, lab - 16, stripe, c.get("low_label") or "Hard", size=T_BODY, bold=True, anchor="m")
    low_t = min(tps, key=lambda t: float(t["score"]))
    high_t = max(tps, key=lambda t: float(t["score"]))
    low_stage = int(low_t["stage"]) - 1
    d.box(g, X0 + lab + low_stage * w, band_y, w, band_h, fill="tint", radius=0)   # the stage the title is about
    ty = band_y + band_h + 24
    d.text(s, X0, ty, lab - 16, 64, "What happens" if big else (c.get("feel_label") or "What they say"), size=T_BODY, color="muted")
    pad = 56
    pts = []
    for i, t in enumerate(st):
        x = X0 + lab + i * w
        if i:
            d.line(s, x, BODY_Y0, x, band_y, color="line")
            d.line(s, x, band_y + band_h, x, BODY_Y1, color="line")
        head = [[(t["name"], {"bold": True, "size": T_HEAD, "color": "accent" if i == low_stage else "ink"})]]
        if t.get("what") and not big:
            head.append([(t["what"], MUTED)])
        d.text(s, x + 16, BODY_Y0, w - 32, head_h, head, size=T_BODY, gap=4, anchor="m" if big else "t")
        under = t.get("what") if big else t.get("feel")
        if under:
            d.text(s, x + 16, ty, w - 32, BODY_Y1 - ty, under, size=T_BODY)
        for j, tp in enumerate(per[i]):
            pts.append((x + w * (j + 0.5) / len(per[i]), band_y + pad + (band_h - 2 * pad) * (1 - (float(tp["score"]) - 1) / 4), tp, x))
    for k in (1, 2):      # three bands: easy, in between, hard
        d.line(g, X0 + lab, band_y + k * stripe, X1, band_y + k * stripe, color="card", w=3)
    curve = _smooth([(x, y) for x, y, _, _ in pts])
    fb = s.shapes.build_freeform(d.E(curve[0][0]), d.E(curve[0][1]))
    fb.add_line_segments([(d.E(x), d.E(y)) for x, y in curve[1:]], close=False)
    path = fb.convert_to_shape()
    path.fill.background()
    d.paint(path.line.color, DARK)
    path.line.width = Pt(2)
    d._flat(path)
    lw = min(128, w / max(len(g) for g in per) - 8)
    for k, (x, y, tp, col) in enumerate(pts):
        on = tp is low_t
        d.circle(s, x, y, 11 if on else 7, fill="accent" if on else DARK, line="card")
        if big and tp is not low_t and tp is not high_t:
            continue                      # on a screen only the high and the low are named
        around = [pts[j][1] for j in (k - 1, k + 1) if 0 <= j < len(pts)]
        above = y < sum(around) / len(around) or (y == sum(around) / len(around) and float(tp["score"]) >= 3)
        bw = min(200, w - 16) if big else lw
        lx = max(col + 8, min(x - bw / 2, col + w - bw - 8))     # a label stays inside its own stage
        d.text(s, lx, y - 16 - 36 if above else y + 16, bw, 36, tp["label"], size=T_CAPTION, bold=on, color="accent" if on else "ink",
               align="c", anchor="b" if above else "t", snap_grid=False)


@layout("strategy_house", "Strategy house: the goal, its pillars and the foundation", "Process",
        "What is the goal, what holds it up, and what does everything rest on?",
        "One goal, three to five pillars of work with up to three points each, and one foundation they all share.",
        "There is no shared foundation (use three_pillars) or the levels depend on each other in a chain (use pyramid).",
        {"goal": S(required=True, max_chars=70),
         "pillars": S("list", required=True, min_items=3, max_items=5, fields={"name": 26}, sub={"points": (3, 60)}),
         "base_name": S(required=True, max_chars=28), "base": S(max_chars=110)},
        {"title": "The ten-day target rests on three changes and one shared record",
         "goal": "Every new supplier ready to deliver within ten days",
         "pillars": [{"name": "One intake form", "points": ["One version for all categories", "Asks for every document up front"]},
                     {"name": "One named owner", "points": ["Routes the case from day one", "Chases what is missing"]},
                     {"name": "Parallel checks", "points": ["Finance, quality and legal start together", "Audit booked on day two"]}],
         "base_name": "Shared supplier record", "base": "Every team reads and writes the same file, so nothing is typed twice",
         "source": "Pilot design 2026 (placeholder)"})
def strategy_house(d: Deck, s, c):
    d.header(s, c)
    big = _present(d)
    ps = c["pillars"]
    n = len(ps)
    roof_h, base_h = 88, (88 if big else 72)
    roof = d.box(s, X0, BODY_Y0, BODY_W, roof_h, fill="accent", shape=MSO_SHAPE.TRAPEZOID)
    roof.adjustments[0] = 1.6
    d.text(s, X0 + 200, BODY_Y0 + 8, BODY_W - 400, roof_h - 16, [[(c["goal"], {"bold": True, "size": T_HEAD, "color": "FFFFFF"})]],
           align="c", anchor="m")
    py = BODY_Y0 + roof_h + GAP
    room = BODY_H - roof_h - base_h - 2 * GAP
    w = (BODY_W - GAP * (n - 1)) / n
    head_h = 64 if big else 48
    # The house stands on the whole body: the pillars reach from the roof to the foundation. A short
    # list is set at the larger size and opens up, so two points a pillar do not leave the slide half empty.
    ph = gy(room)
    top_in = 16 + head_h + 24
    lists = [p.get("points") or [] for p in ps]
    most = max(len(lst) for lst in lists)
    size = T_HEAD if most * d.bullets_step(lists, w - 48, T_HEAD) <= ph - top_in - 16 else T_BODY
    row = d.bullets_step(lists, w - 48, size)   # one row height for every pillar, so the points line up across the house
    for i, p in enumerate(ps):
        x = X0 + i * (w + GAP)
        d.box(s, x, py, w, ph, fill="card", line="line")
        d.text(s, x + 24, py + 16, w - 48, head_h, [[(p["name"], {"bold": True, "size": T_HEAD})]], anchor="m")
        d.line(s, x + 24, py + 16 + head_h + 8, x + w - 24, py + 16 + head_h + 8)
        top = py + top_in
        d.bullets(s, x + 24, top, w - 48, py + ph - 16 - top, p.get("points") or [], size=size, spread=1.6, step=row)
    by = py + ph + GAP
    d.box(s, X0, by, BODY_W, base_h, fill="panel")
    d.text(s, X0 + 24, by + 8, BODY_W - 48, base_h - 16, [[(c["base_name"], B)] + ([("   " + c["base"], MUTED)] if c.get("base") else [])],
           size=T_BODY, anchor="m", align="c")


@layout("value_chain", "Value chain: the steps that make the product and what supports them", "Process",
        "Which step of the chain is the point, and what supports all of the steps?",
        "Three to six primary steps in order, each with one figure, under two to four support activities that span all of them.",
        "There are no support activities (use chevron_flow) or teams hand work back and forth (use swimlane).",
        {"support": S("list", required=True, min_items=2, max_items=4, fields={"name": 22, "text": 70}),
         "primary": S("list", required=True, min_items=3, max_items=6, fields={"name": 16, "figure": 10, "text": 40}),
         "support_label": S(max_chars=20), "primary_label": S(max_chars=20),
         "highlight": S(note="Name of the primary step the title is about")},
        {"title": "Most of the delay sits in inbound checks, before production is involved",
         "highlight": "Inbound checks",
         "support": [{"name": "Procurement", "text": "Chooses the supplier and agrees terms"},
                     {"name": "Systems", "text": "Vendor master, portal and access"},
                     {"name": "People", "text": "Training for buyers and auditors"}],
         "primary": [{"name": "Sourcing", "figure": "4 days", "text": "Invitation and form"},
                     {"name": "Inbound checks", "figure": "21 days", "text": "Documents, tax and audit"},
                     {"name": "Production", "figure": "3 days", "text": "Trial order"},
                     {"name": "Delivery", "figure": "2 days", "text": "First shipment"},
                     {"name": "Service", "figure": "Ongoing", "text": "Scorecard each quarter"}],
         "source": "Onboarding log 2026 (placeholder data)"})
def value_chain(d: Deck, s, c):
    d.header(s, c)
    big = _present(d)
    sup, prim = c["support"], c["primary"]
    lab = 152
    rh, ch = (72, 136) if big else (56, 96)
    y = BODY_Y0
    d.text(s, X0, y, lab - 16, len(sup) * (rh + 8) - 8, c.get("support_label") or "Support activities", size=T_BODY, color="muted", anchor="m")
    for a in sup:
        d.box(s, X0 + lab, y, BODY_W - lab, rh, fill="panel", radius=4)
        d.text(s, X0 + lab + 24, y + 4, 296, rh - 8, a["name"], size=T_BODY, bold=True, anchor="m")
        if a.get("text"):
            d.text(s, X0 + lab + 336, y + 4, BODY_W - lab - 360, rh - 8, a["text"], size=T_BODY, color="muted", anchor="m")
        y += rh + 8
    y += 24
    n = len(prim)
    w = (BODY_W - lab) / n
    d.text(s, X0, y, lab - 16, ch, c.get("primary_label") or "Primary steps", size=T_BODY, color="muted", anchor="m")
    for i, p in enumerate(prim):
        on = p["name"] == c.get("highlight")
        d.chevron(s, X0 + lab + i * w, y, w + (0 if i == n - 1 else 12), ch, p["name"], fill="accent" if on else "panel",
                  color="FFFFFF" if on else "ink", first=i == 0, size=T_BODY)
        paras = [[(p["figure"], {"bold": True, "size": T_HEAD, "color": "accent" if on else "ink"})]] if p.get("figure") else []
        if p.get("text"):
            paras.append([(p["text"], MUTED)])
        if paras:
            d.text(s, X0 + lab + i * w + 8, y + ch + 16, w - 24, BODY_Y1 - y - ch - 16, paras, size=T_BODY, gap=6)


# ------------------------------------------------------------------ numbers
@layout("waffle", "Waffle grid: a share as squares out of a hundred", "Numbers",
        "How big is this share, shown so that anyone can count it?",
        "One to three percentages that are each a share of a whole, where the size of the share is the message.",
        "You compare more than three shares (use chart_table or share_bars) or the figure is not a share of a whole (use big_number).",
        {"groups": S("list", required=True, min_items=1, max_items=3, fields={"label": 60, "note": 60},
                     note="Each group also takes value: a whole number from 0 to 100"),
         "highlight": S("int", note="1-based index of the share the title is about")},
        {"title": "One supplier in four gives up before onboarding is finished", "highlight": 1,
         "groups": [{"value": 26, "label": "of invited suppliers drop out before the first order", "note": "Most leave during the document check"},
                    {"value": 61, "label": "of forms come back incomplete the first time", "note": "The tax fields are missed most often"},
                    {"value": 8, "label": "of cases finish within the ten-day target", "note": "All of them were repeat suppliers"}],
         "source": "Onboarding log 2026 (placeholder data)"})
def waffle(d: Deck, s, c):
    d.header(s, c)
    big = _present(d)
    gs = c["groups"]
    n = len(gs)
    for g in gs:
        if not 0 <= float(g["value"]) <= 100:
            raise ValueError("waffle: each value is a share from 0 to 100.")
    gap_x = 48
    w = (BODY_W - gap_x * (n - 1)) / n
    cell, gap = (24, 4) if big else (20, 4)
    side = 10 * cell + 9 * gap
    hi = int(c.get("highlight") or 1) - 1
    for i, g in enumerate(gs):
        x = X0 + i * (w + gap_x)
        on = i == hi
        v = int(round(float(g["value"])))
        d.text(s, x, BODY_Y0, w, 80, f"{g['value']:g}%", size=48, bold=True, color="accent" if on else "ink", floor=48, anchor="b")
        d.text(s, x, BODY_Y0 + 88, w, 64, g["label"], size=T_BODY, color="muted")
        y0 = BODY_Y0 + 168
        for k in range(100):
            r, col = divmod(k, 10)
            d.box(s, x + col * (cell + gap), y0 + r * (cell + gap), cell, cell,
                  fill=("accent" if on else "grey") if k < v else "panel", radius=3)
        if g.get("note") and w - side - 24 >= 88:
            d.text(s, x + side + 24, y0, w - side - 24, side, g["note"], size=T_BODY, anchor="b")


# --------------------------------------------------------------- comparison
@layout("nine_box", "Nine-box grid: items placed on two scales of three", "Comparison",
        "Where does each item sit on two scales of low, medium and high?",
        "Up to twelve named items (business units, suppliers, roles) rated low, medium or high on two measures; the top-right corner is the strong one.",
        "Two levels per scale are enough (use matrix_2x2) or the measures are exact numbers (use scatter_bubble).",
        {"x_label": S(required=True, max_chars=30), "y_label": S(required=True, max_chars=30),
         "x_levels": S("strings", min_items=3, max_items=3, item_chars=10), "y_levels": S("strings", min_items=3, max_items=3, item_chars=10),
         "items": S("list", required=True, min_items=2, max_items=12, fields={"name": 20},
                    note="Each item also takes x and y: 1 (low), 2 or 3 (high). At most four items in a cell"),
         "highlight": S(note="Name of the item the title is about"),
         "reading": S("list", max_items=3, fields={"head": 26, "text": 60}, note="How to read the corners")},
        {"title": "Three suppliers are both critical and hard to replace, and none has a backup",
         "x_label": "Difficulty of replacing", "y_label": "Importance to production", "highlight": "Supplier C",
         "items": [{"name": "Supplier A", "x": 3, "y": 3}, {"name": "Supplier B", "x": 3, "y": 3}, {"name": "Supplier C", "x": 3, "y": 3},
                   {"name": "Supplier D", "x": 2, "y": 3}, {"name": "Supplier E", "x": 2, "y": 2}, {"name": "Supplier F", "x": 1, "y": 2},
                   {"name": "Supplier G", "x": 1, "y": 1}, {"name": "Supplier H", "x": 3, "y": 1}, {"name": "Supplier J", "x": 1, "y": 3}],
         "reading": [{"head": "Top right: secure", "text": "Qualify a second source this year"},
                     {"head": "Middle: watch", "text": "Review once a year"},
                     {"head": "Bottom left: simplify", "text": "Buy on price and keep the list short"}],
         "source": "Supplier review 2026 (placeholder)"})
def nine_box(d: Deck, s, c):
    d.header(s, c)
    big = _present(d)
    reading = c.get("reading") or []
    cols = c.get("x_levels") or ["Low", "Medium", "High"]
    rows = c.get("y_levels") or ["Low", "Medium", "High"]
    ax = 96
    gw = 776 if reading else BODY_W
    foot = 72 if big else 56
    cw, ch = (gw - ax - 16) / 3, (BODY_H - foot - 16) / 3
    gx0 = X0 + ax
    per_cell = 3 if big else 4
    for r in range(3):
        for k in range(3):
            x, y = gx0 + k * (cw + 8), BODY_Y0 + r * (ch + 8)
            strength = k + (2 - r)
            fill = "tint" if strength >= 3 else "panel" if strength == 2 else "card"
            d.box(s, x, y, cw, ch, fill=fill, line="line" if fill == "card" else None)
            its = [i for i in c["items"] if int(i["x"]) == k + 1 and int(i["y"]) == 3 - r]
            if len(its) > per_cell:
                raise ValueError(f"nine_box: {len(its)} items share one cell; a cell holds {per_cell}. Group them or use scatter_bubble.")
            if its:
                d.text(s, x + 16, y + 12, cw - 32, ch - 24,
                       [[(i["name"], {"bold": True, "color": "accent" if i["name"] == c.get("highlight") else "ink"})] for i in its],
                       size=T_BODY, gap=4)
    ly = BODY_Y1 - foot + 8
    for k in range(3):
        d.text(s, gx0 + k * (cw + 8), ly, cw, 24, cols[k], size=T_BODY, color="muted", align="c", fit=False)
    for r in range(3):
        d.text(s, X0, BODY_Y0 + r * (ch + 8), ax - 12, ch, rows[2 - r], size=T_BODY, color="muted", anchor="m", fit=False)
    xl = gx0 if reading else X0 + 440      # without the side panel the upward label sits on the same line, at the left
    d.text(s, xl, ly + (32 if big else 24), gx0 + 3 * cw + 16 - xl, 24, c["x_label"] + "  \u2192", size=T_BODY, bold=True, align="c", fit=False)
    if reading:
        px = X0 + gw + 32
        d.line(s, px - 16, BODY_Y0, px - 16, BODY_Y1 - foot)
        d.text(s, px, BODY_Y0, X1 - px, 56, [[("Up: ", MUTED), (c["y_label"], B)]], size=T_BODY)
        step = (BODY_H - foot - 72) / 3
        for i, t in enumerate(reading):
            y = BODY_Y0 + 72 + i * step
            d.line(s, px, y, X1, y)
            d.text(s, px, y + 16, X1 - px, step - 24, [[(t["head"], {"bold": True, "size": T_HEAD})]] + ([[(t["text"], MUTED)]] if t.get("text") else []),
                   size=T_BODY, gap=6)
    else:
        d.text(s, X0, ly + (32 if big else 24), 420, 24, "\u2191  " + c["y_label"], size=T_BODY, bold=True, fit=False)


# ---------------------------------------------------------------- a choice
SIDE = {"name": 30, "verdict": 60, "centre": 20}


@layout("separate_or_joined", "Separate parts beside parts joined by a hub", "Comparison",
        "Should the parts work on their own, or be guided by one centre?",
        "A choice between a scattered set-up and a central one, with three to six named parts (departments, sites, teams). The picture carries the argument: the same parts, once unconnected and once linked to a hub.",
        "More than two options (use option_cards), or the options differ in something other than how the parts are connected.",
        {"parts": S("strings", required=True, min_items=3, max_items=6, item_chars=14),
         "left": S("row", required=True, fields=SIDE), "right": S("row", required=True, fields=SIDE),
         "left_points": S("strings", max_items=3, item_chars=56), "right_points": S("strings", max_items=3, item_chars=56),
         "chosen_label": S("text", max_chars=14)},
        {"title": "Each site can plan its own stock, or one planning team can guide them all",
         "parts": ["North", "South", "East", "West"],
         "left": {"name": "Each site on its own", "centre": "No one in charge", "verdict": "Quick to start, hard to control"},
         "right": {"name": "One planning team", "centre": "Planning", "verdict": "One view of stock, sites still decide"},
         "left_points": ["Four sets of rules", "Nobody sees the total"], "right_points": ["One set of rules", "One view of the total"],
         "chosen_label": "Recommended", "source": "Placeholder"})
def separate_or_joined(d: Deck, s, c):
    d.header(s, c)
    parts = c["parts"]
    gap = 24
    w = (BODY_W - gap) / 2
    h = BODY_H
    for i, key in enumerate(("left", "right")):
        side, on = c[key], key == "right"
        x, y0 = X0 + i * (w + gap), BODY_Y0
        d.box(s, x, y0, w, h, fill="tint" if on else "card", line="accent" if on else "line", lw=1.75 if on else 0.75)
        tag = c.get("chosen_label") or "Chosen"
        pw = d.pill_w(tag, 128, size=12 if getattr(d, "mode", "read") == "present" else T_CAPTION)
        d.text(s, x + 24, y0 + 20, w - 48 - (pw + 8 if on else 0), 24, side["name"], size=T_HEAD, bold=True, anchor="m")
        if on:
            d.pill(s, x + w - 24 - pw, y0 + 20, tag, w=pw)
        cx, cy, r = gx(x + w / 2), y0 + 116, 44   # on the 4 px lattice
        n = len(parts)
        bw = (w - 48 - 8 * (n - 1)) / n
        by = y0 + 200
        if on:
            for j in range(n):
                d.line(s, cx, cy + r, x + 24 + j * (bw + 8) + bw / 2, by, color="muted", w=1.25)
            d.circle(s, cx, cy, r)
        else:
            d.box(s, cx - r, cy - r, 2 * r, 2 * r, fill="chip", line="line", shape=MSO_SHAPE.OVAL)
        # The centre's name stands beside it on both sides, so a long name is never broken inside the circle.
        d.text(s, cx + r + 12, cy - 28, w / 2 - r - 36, 56, [[(side.get("centre", ""), {"bold": on})]], size=T_BODY,
               color="ink" if on else "muted", anchor="m")
        for j, p in enumerate(parts):
            bx = x + 24 + j * (bw + 8)
            d.box(s, bx, by, bw, 48, fill="card" if on else "chip", line="line" if on else None)
            d.text(s, bx + 2, by, bw - 4, 48, [[(p, B)]], size=T_CAPTION, align="c", anchor="m")
        d.line(s, x + 24, by + 72, x + w - 24, by + 72)
        d.bullets(s, x + 24, by + 88, w - 48, h - (by - y0) - 88 - 96, c.get(key + "_points") or [], size=T_HEAD)
        if side.get("verdict"):
            d.tbox(s, x + 16, y0 + h - 80, w - 32, 64, [[(side["verdict"], B)]], fill="accent" if on else "chip", line=None,
                   color="FFFFFF" if on else "ink", size=T_BODY + 1, align="c")
