"""The `composed` layout: two or three components on one slide (see components.py).

A fixed layout is the right choice when one drawing proves the whole title. When the title has
two or three parts and each needs its own drawing, this layout places the components the author
names, so no new layout has to be written for one scenario. Example content is made up.
"""
from __future__ import annotations

from kit import BODY_Y0, BODY_Y1, X0, X1, Deck
from library import S, layout

import components

@layout("composed", "Two or three components on one slide", "Composed",
        "The title has two or three parts, each needs its own drawing, and no single layout draws them together",
        "A message with parts of different shapes: amounts and what they imply, where each item stands and the meeting that moves them, "
        "what passed the filters and the steps that follow. Name the arrangement (side, stack, side_over_row) and two or three "
        "components (funnel, bars, stage_rows, process_arrows, callout, pipeline_row, meeting_band). The first is the main one and "
        "takes about two thirds of the slide. Every component says in \"proves\" which part of the title it proves. "
        "Run `build_layouts.py components` for the fields.",
        "One drawing proves the whole title (use that layout: it has more room and its own checks), a component would only repeat "
        "the title or fill space, the slide would need a fourth component (make two slides), or the parts are points of text "
        "(that is a text layout and needs its \"no_picture\" record).",
        {"arrangement": S(required=True, max_chars=14, note="side, stack or side_over_row"),
         "components": S("components", required=True, min_items=2, max_items=3,
                         note="Each: {\"component\": <name>, \"proves\": <the part of the title it proves>, and the component's own fields}")},
        {"title": "Reminder texts cut missed visits from 310 to 140 a month; a second text should reach 90",
         "arrangement": "side",
         "components": [
             {"component": "bars", "proves": "Missed visits fell from 310 to 140 a month, and the target is 90",
              "unit": "Missed visits a month, all clinics", "highlight": 2,
              "bars": [{"value": 310, "figure": "310", "label": "Before texts", "sub": "January to March"},
                       {"value": 140, "figure": "140", "label": "One reminder text", "sub": "April to June"},
                       {"value": 90, "figure": "90", "label": "Target", "sub": "By December"}]},
             {"component": "callout", "proves": "A second text should take 140 down to the target of 90",
              "heading": "What closes the gap", "lead": "A second text on the morning of the visit should remove about",
              "figure": "50 a month",
              "working": "In the three clinics that tried it, a morning text removed 36% of the missed visits that were left. 36% of 140 is 50."}],
         "source": "Clinic booking system (placeholder data)"})
def composed(d: Deck, s, c):
    d.header(s, c)
    components.draw(d, s, c, X0, BODY_Y0, X1, BODY_Y1)
