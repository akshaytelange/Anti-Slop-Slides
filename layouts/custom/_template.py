"""Template for a new layout. Copy this file to layouts/custom/<your_id>.py
(no leading underscore) and it joins the library on the next run.

Rules for a new layout (see references/layout-library.md):
- Start with the action title: call d.header(s, c). Nothing above the title.
- Draw only with the kit (d.box, d.text, d.tbox, d.card, d.pill, d.circle,
  d.chevron, d.arrow, d.bullets, d.bar_chart, d.picture). No shadows, no
  gradients, one accent colour. Name colours (accent, ink, muted, panel, tint,
  line, card, chip, grey); never write a colour code, or PowerPoint's Colors
  menu will not recolour the slide.
- Stay inside the body area: x from X0 to X1, y from BODY_Y0 to BODY_Y1.
- Start at BODY_Y0 however short the content is; the blank space stays at the
  bottom.
- Give one element the visual weight; the rest support it.
- Decide about icons and record it with icons.decide (below). The test: does the
  slide name a few recurring actors or things (roles, teams, meetings, systems)
  that the reader has to find again? Mostly the answer is no. If yes, draw them
  with icons.draw beside their labels, on every one or on none, at most five.
- Declare how much content it holds in `slots`, and give placeholder `example`
  content with no real or confidential data.
- The limits you write are the pre-read's. The presentation version has larger
  type, so by default it takes about half the characters and three quarters of
  the items, and `check` says so. Where you have looked at the drawing on screen
  and it holds something else, say it on the field: S(..., screen="same"), or
  S(..., screen={"max_chars": 60, "max_items": 4, "fields": {"text": 70}}).
"""
from kit import BODY_H, BODY_W, BODY_Y0, BODY_Y1, T_BODY, X0, X1, Deck
from library import S, layout

import icons

icons.decide("my_layout", "none: the cards hold text points, and an icon on each would be a decorated bullet")


@layout("my_layout", "Short name", "Family (Summary, Numbers, Comparison, Process, Evidence, Close)",
        "The question this slide answers",
        "When to use it.",
        "When not to use it, and which layout to use instead.",
        {"items": S("list", required=True, min_items=2, max_items=4, fields={"head": 30, "text": 90})},
        {"title": "A full-sentence takeaway goes here",
         "items": [{"head": "First", "text": "Placeholder"}, {"head": "Second", "text": "Placeholder"}]})
def my_layout(d: Deck, s, c):
    d.header(s, c)
    items = c["items"]
    gap = 20
    w = (BODY_W - gap * (len(items) - 1)) / len(items)
    for i, it in enumerate(items):
        x = X0 + i * (w + gap)
        y = d.card(s, x, BODY_Y0, w, BODY_H, it["head"])
        d.text(s, x + 20, y, w - 40, BODY_H - 70, it.get("text", ""), size=T_BODY)
