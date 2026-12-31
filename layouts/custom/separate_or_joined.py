"""Two ways to organise the same parts: each on its own, or joined by one hub."""
from kit import BODY_H, BODY_W, BODY_Y0, T_BODY, T_CAPTION, T_HEAD, X0, Deck
from pptx.enum.shapes import MSO_SHAPE
from library import S, layout

B = {"bold": True}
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
        pw = d.pill_w(tag, 128)
        d.text(s, x + 24, y0 + 20, w - 48 - (pw + 8 if on else 0), 24, side["name"], size=T_HEAD, bold=True, anchor="m")
        if on:
            d.pill(s, x + w - 24 - pw, y0 + 20, tag, w=pw)
        cx, cy, r = x + w / 2, y0 + 116, 44
        n = len(parts)
        bw = (w - 48 - 8 * (n - 1)) / n
        by = y0 + 200
        if on:
            for j in range(n):
                d.line(s, cx, cy + r, x + 24 + j * (bw + 8) + bw / 2, by, color="muted", w=1.25)
            d.circle(s, cx, cy, r, side.get("centre", ""), size=T_BODY)
        else:
            d.box(s, cx - r, cy - r, 2 * r, 2 * r, fill="chip", line="line", shape=MSO_SHAPE.OVAL)
            d.text(s, cx + r + 12, cy - 16, w / 2 - r - 36, 32, side.get("centre", ""), size=T_BODY, color="muted", anchor="m")
        for j, p in enumerate(parts):
            bx = x + 24 + j * (bw + 8)
            d.box(s, bx, by, bw, 48, fill="card" if on else "chip", line="line" if on else None)
            d.text(s, bx + 2, by, bw - 4, 48, [[(p, B)]], size=T_CAPTION, align="c", anchor="m")
        d.line(s, x + 24, by + 72, x + w - 24, by + 72)
        d.bullets(s, x + 24, by + 88, w - 48, h - (by - y0) - 88 - 96, c.get(key + "_points") or [], size=T_HEAD)
        if side.get("verdict"):
            d.tbox(s, x + 16, y0 + h - 80, w - 32, 64, [[(side["verdict"], B)]], fill="accent" if on else "chip", line=None,
                   color="FFFFFF" if on else "ink", size=T_BODY + 1, align="c")
