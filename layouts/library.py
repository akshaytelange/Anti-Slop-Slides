"""The layout library: one function per slide layout, each with a catalog entry.

A layout is registered with @layout(...). The entry says which question the
layout answers, when to use it, when not to, and how much content it holds
(slots). `example` is placeholder content used for the gallery and the tests.

To add a layout, copy `custom/_template.py`; see references/layout-library.md.
"""
from __future__ import annotations

import math

from pathlib import Path

from pptx.enum.shapes import MSO_SHAPE

import kit
from kit import (fit_h, gy, BODY_H, BODY_W, BODY_Y0, BODY_Y1, H, T_BODY, T_CAPTION, T_HEAD, T_SMALL, T_TITLE, W, X0, X1, Deck, est_lines, figure_size, figure_width)

REGISTRY: dict[str, dict] = {}
B = {"bold": True}
COMMON = {"title": {"type": "text", "required": True, "max_chars": 110, "note": "Full-sentence takeaway"},
          "lead": {"type": "text", "max_chars": 120, "note": "One sentence under the title"},
          "source": {"type": "text", "max_chars": 140}, "note": {"type": "text", "max_chars": 160},
          "part": {"type": "text", "max_chars": 12, "note": "Set by the builder when a list continues on a second slide: \"1 of 2\""},
          "assumed": {"type": "assumed", "note": "Figures on this slide that are assumed, not measured: a list of {figure, what}, "
                      "or true for every figure. Only when the person asked for assumed figures (deck-level \"assumed_figures\": true)"}}


def layout(id, name, family, answers, use_when, avoid_when, slots, example, common=True):
    def deco(fn):
        REGISTRY[id] = {"id": id, "name": name, "family": family, "answers": answers, "use_when": use_when,
                        "avoid_when": avoid_when, "slots": {**(COMMON if common else {}), **slots},
                        "example": example, "fn": fn, "engine": "layouts"}
        return fn
    return deco


def S(type="text", required=False, **kw):
    return {"type": type, "required": required, **kw}


HIGHLIGHT_STEP = S("int", note="1-based number of the step the title is about; it carries the accent. Left out, the step "
                   "the title names gets it, and no step when the title is about all of them")


def on_screen(d: Deck) -> bool:
    """True for a deck class that sets body type at 18 pt or more, where a layout needs wider
    columns and fewer, larger boxes. The presentation version keeps the pre-read's geometry
    (14 pt body), so this is False for both versions the skill builds today."""
    return getattr(d, "big_type", False)


QUIET_WORDS = set("the and for with from into that this each every one two three all our its are was has have not but than "
                  "then when over under more most less first last step steps phase stage".split())


_ENDINGS = ("ations", "ation", "ments", "ment", "ings", "ing", "iers", "ier", "ies", "ers", "er", "ed", "es", "ly", "al", "s", "e", "y")


def _stem(w: str) -> str:
    """A word without its ending, when at least four letters are left: "grade" and "grading" both give "grad", and
    "million" stays "million", so it no longer meets "Mill Lane" the way a cut to four letters did."""
    for end in _ENDINGS:
        if w.endswith(end) and len(w) - len(end) >= 4:
            return w[:-len(end)]
    return w


def _stems(text) -> set[str]:
    """Words of a label or a title without their endings, so "Grade" meets "grading"."""
    out = set()
    for w in __import__("re").findall(r"[a-z]+|\d[\d.,]*", str(text).lower()):
        if w[0].isdigit():
            out.add(w.rstrip(".,"))
        elif len(w) >= 4 and w not in QUIET_WORDS:
            out.add(_stem(w))
    return out


def points_to(title, name) -> bool:
    """Does the title point to this element? True when it shares a meaningful word with its name."""
    return bool(_stems(title) & _stems(name))


def named_in(title: str, names: list) -> int | None:
    """0-based index of the one item the title is about, or None when it points to none or to several."""
    hits = [i for i, n in enumerate(names) if str(n).strip() and points_to(title, n)]
    return hits[0] if len(hits) == 1 else None


def mid(c, k, default=""):
    v = c.get(k)
    return default if v is None else v


# ---------------------------------------------------------------- structure
@layout("cover_split", "Cover with three-step preview", "Structure",
        "What is this deck about, and what will I see?",
        "Opening slide when the story has up to three parts worth previewing.",
        "The deck needs a plain formal cover, or the brand template supplies one.",
        {"title": S(required=True, max_chars=70, note="Deck title, not a sentence"),
         "subtitle": S(max_chars=90), "meta": S(max_chars=60, note="Audience or date"),
         "steps": S("list", min_items=2, max_items=3, fields={"head": 32, "text": 60})},
        {"title": "Supplier onboarding in ten days", "subtitle": "Why it takes six weeks today and what would change it",
         "meta": "Operations review, March 2027",
         "steps": [{"head": "Where the time goes", "text": "Four hand-offs hold most of the delay"},
                   {"head": "What we would change", "text": "One intake form and one owner"},
                   {"head": "What we need", "text": "A decision on the pilot"}]}, common=False)
def cover_split(d: Deck, s, c):
    d.box(s, 770, 0, 510, H, fill="panel", radius=0)
    d.text(s, 72, 230, 640, 140, c["title"], size=36, bold=True, anchor="b", floor=24)
    if c.get("subtitle"):
        d.text(s, 72, 386, 640, 64, c["subtitle"], size=17, color="ink")
    if c.get("meta"):
        d.text(s, 72, 470, 640, 56, c["meta"], size=T_BODY, color="muted")
    steps = c.get("steps") or []
    if steps:
        # A step with a line of text gets a taller box; a step that is a heading alone gets a
        # short one, so no box stands half empty in either version.
        texts = any(st.get("text") for st in steps)
        bh = (136 if on_screen(d) else 88) if texts else 64
        gap = bh + 40
        y0 = H / 2 - (len(steps) - 1) * gap / 2
        for i, st in enumerate(steps):
            y = y0 + i * gap
            d.circle(s, 850, y, 20, i + 1, size=15, fill="card", color="ink", line="line")
            if i:
                d.line(s, 850, y - gap + 24, 850, y - 24, w=1.5)
            paras = [[(st["head"], B)]] + ([[(st["text"], {"color": "muted", "size": T_SMALL})]] if st.get("text") else [])
            d.tbox(s, 894, y - bh / 2, 320, bh, paras, size=T_HEAD, pad=16, gap=4)


@layout("cover_hero", "Full-colour cover with the headline figure", "Structure",
        "What is this deck about, and why should I care?",
        "The opening slide. A full-colour page with a large title; add the one headline figure, a short preview, or a photo you have the right to use.",
        "The brand template supplies its own cover. Never use a generic stock photo; with no real photo, leave image out.",
        {"title": S(required=True, max_chars=60, note="Deck title, not a sentence"),
         "subtitle": S(max_chars=110), "meta": S(max_chars=60, note="Audience or date"),
         "number": S(max_chars=12, note="The headline figure of the deck"), "number_label": S(max_chars=44),
         "steps": S("list", max_items=3, fields={"head": 44}),
         "image": S("path", note="A photo you have the right to use; it fills the right half")},
        {"title": "Supplier onboarding in ten days", "subtitle": "Why it takes six weeks today and what would change it",
         "meta": "Operations review, March 2027", "number": "10", "number_label": "days from form to first order, down from 42",
         "steps": [{"head": "Where the time goes"}, {"head": "What we would change"}, {"head": "What we need from you"}]}, common=False)
def cover_hero(d: Deck, s, c):
    """A cover that is strong without a photo: the whole page in the accent
    colour, the title large, and a white card with the deck's headline figure.
    With a photo, the photo fills the right half and the text keeps a solid
    panel, so it stays readable and prints well."""
    has_img = bool(c.get("image")) and Path(c["image"]).exists()
    side = bool(c.get("number") or c.get("steps")) and not has_img
    d.box(s, 0, 0, W, H, fill="accent", radius=0)
    tw = 544 if (has_img or side) else 900
    if has_img:
        d.picture(s, 672, 0, W - 672, H, c["image"], fill=True)
    d.text(s, 64, 96, tw, 304, c["title"], size=48, bold=True, color="FFFFFF", anchor="b", fit=False, snap_grid=False)
    d.line(s, 64, 432, 160, 432, color="FFFFFF", w=2)
    if c.get("subtitle"):
        d.text(s, 64, 456, tw, 72, c["subtitle"], size=T_HEAD, color="FFFFFF", snap_grid=False)
    if c.get("meta"):
        d.text(s, 64, 624, tw, 24, c["meta"], size=T_BODY, color="FFFFFF", snap_grid=False)
    if not side:
        return
    steps = c.get("steps") or []
    # The card is as tall as what it holds and stands level with the title block, so a figure alone
    # does not sit at the top of a card that is two-thirds empty.
    need = 48 + (248 if c.get("number") else 0) + (len(steps) * 72 + 24 if steps else 0)
    h = min(592, max(296, need // 8 * 8))
    x, w = 704, 512
    y = 64 + (592 - h) // 2 // 8 * 8
    d.box(s, x, y, w, h, fill="card", radius=12)
    ty = y + 48
    if c.get("number"):
        d.text(s, x + 48, ty, w - 96, 136, c["number"], size=figure_size(c["number"], w - 96), bold=True, color="accent", anchor="b", fit=False,
               snap_grid=False)
        d.text(s, x + 48, ty + 152, w - 96, 56, mid(c, "number_label"), size=T_HEAD, bold=True, snap_grid=False)
        ty += 248
    if steps:
        if c.get("number"):
            d.line(s, x + 48, ty - 16, x + w - 48, ty - 16)
        rh = min(72, (y + h - 40 - ty) / len(steps))
        for i, st in enumerate(steps):
            yy = ty + i * rh
            d.circle(s, x + 64, yy + rh / 2, 16, i + 1, fill="panel", color="ink")
            d.text(s, x + 96, yy, w - 144, rh, st["head"], size=T_HEAD, anchor="m", snap_grid=False)


@layout("section_divider", "Section divider", "Structure",
        "Where are we in the deck?",
        "Decks of 10 or more slides with three to six named parts.",
        "Short decks; a divider every two slides wastes the reader's time.",
        {"title": S(required=True, max_chars=80), "sections": S("list", required=True, min_items=3, max_items=6, fields={"name": 48}),
         "current": S("int", required=True, note="1-based index of the section that starts here")},
        {"title": "Four hand-offs hold most of the delay", "current": 2,
         "sections": [{"name": "The case in one page"}, {"name": "Where the time goes"},
                      {"name": "What we would change"}, {"name": "What we need from you"}]}, common=False)
def section_divider(d: Deck, s, c):
    s.name = "section"          # the audit reads this: a signpost carries no claim of its own
    cur = int(c["current"])
    d.box(s, 0, 0, 432, H, fill="accent", radius=0)
    d.text(s, 64, 248, 320, 160, f"{cur:02d}", size=96, color="FFFFFF", bold=True, anchor="m", fit=False)
    secs = c["sections"]
    d.text(s, 500, 112, 700, 96, c["title"], size=30, bold=True, anchor="b", floor=22)
    step = min(70, 380 / len(secs))
    for i, sec in enumerate(secs):
        y = 248 + i * step
        on = i + 1 == cur
        d.circle(s, 520, y + 24, 17, i + 1, fill="accent" if on else "chip", color="FFFFFF" if on else "muted")
        d.text(s, 556, y + 4, 640, 32, sec["name"], size=17, bold=on, color="ink" if on else "muted", anchor="m")


@layout("thank_you", "Closing thank-you slide", "Structure",
        "Is the talk over, and what happens next?",
        "The person asks for a thank-you slide at the end. It comes after the ask or the next steps, never in their place, and may "
        "carry one line on what happens next and whom to contact.",
        "Nobody asked for one: a deck ends on its ask or its next steps, and a thank-you slide adds a page with no message. Never "
        "put the decision, a summary or new figures on it.",
        {"title": S(required=True, max_chars=30, note="\"Thank you\", or the same in the deck's language"),
         "next": S(max_chars=110, note="One line on what happens next, such as when the decision is due"),
         "contact": S(max_chars=80, note="Who to write to")},
        {"title": "Thank you", "next": "We come back on 14 May with the supplier's price.",
         "contact": "Questions to the project office"}, common=False)
def thank_you(d: Deck, s, c):
    s.name = "thanks"
    d.box(s, 0, 0, 432, H, fill="accent", radius=0)
    d.text(s, 500, 232, 700, 120, c["title"], size=48, bold=True, anchor="b", fit=False)
    y = 376
    if mid(c, "next"):
        d.text(s, 500, y, 700, 72, c["next"], size=T_HEAD, color="ink", anchor="t")
        y += 88
    if mid(c, "contact"):
        d.text(s, 500, y, 700, 32, c["contact"], size=T_BODY, color="muted", anchor="t")


@layout("appendix_divider", "Appendix divider before the backup slides", "Structure",
        "Where does the talk end and the backup material begin?",
        "The deck has backup slides: working, detail or reference pages that are not part of the talk. One divider stands before "
        "the first of them, after the closing slide (and after the thank-you slide when there is one), and may list what the backup holds.",
        "The deck has no backup slides, or the slides that follow are part of the story: those belong in the agenda's parts.",
        {"title": S(required=True, max_chars=30, note="\"Appendix\" or \"Backup\", or the same in the deck's language"),
         "contents": S("strings", max_items=6, item_chars=70, note="What the backup slides hold, one line each, in their order")},
        {"title": "Appendix", "contents": ["How the ten days were measured", "The full list of suppliers"]}, common=False)
def appendix_divider(d: Deck, s, c):
    s.name = "appendix"         # the audit reads this: a signpost, and the closing slide is looked for before it
    d.box(s, 0, 0, 432, H, fill="accent", radius=0)
    lines = [str(x) for x in c.get("contents") or [] if str(x).strip()]
    d.text(s, 500, 232, 700, 120, c["title"], size=48, bold=True, anchor="b" if lines else "m", fit=False)
    for i, line in enumerate(lines):
        d.text(s, 500, 376 + i * 36, 700, 32, line, size=T_HEAD, color="ink" if i == 0 else "muted", anchor="m")
    d.text(s, X1 - 60, 684, 60, 16, str(d._n), size=T_CAPTION, color="muted", align="r", fit=False)   # the same box as every page number (kit.footer)


# ------------------------------------------------------------------ summary
@layout("one_page_case", "The whole case on one page", "Summary",
        "What changed, how, and what did it deliver?",
        "Executive summary of a change or project: before and now, how it works, results and open points.",
        "The argument is a chain of reasons (use numbered_takeaways) or content is thin; five zones need real facts.",
        {"before": S(required=True, max_chars=140), "now": S(required=True, max_chars=140),
         "how": S("card", required=True, fields={"heading": 28}, max_items=3, item_chars=70),
         "what": S("card", required=True, fields={"heading": 28}, max_items=4, item_chars=44),
         "results": S("list", required=True, min_items=2, max_items=3, fields={"label": 24, "value": 40}),
         "facts": S("list", max_items=3, fields={"label": 18, "value": 44}),
         "results_heading": S(max_chars=28), "facts_heading": S(max_chars=28)},
        {"title": "One intake form cut supplier onboarding from six weeks to ten days",
         "lead": "The pilot ran with 40 suppliers in two categories from January to March.",
         "before": "Five teams each asked the supplier for documents. Requests arrived by email in no fixed order.",
         "now": "The supplier fills one form. One owner routes it and chases anything missing.",
         "how": {"heading": "How we got here", "items": ["Mapped every hand-off with the five teams", "Tested the form with eight suppliers first", "Named one owner per category"]},
         "what": {"heading": "What changed", "items": ["One form for all documents", "One named owner", "Checks run in parallel", "Weekly open-case review"]},
         "results_heading": "Results in the pilot",
         "results": [{"label": "Time to onboard", "value": "42 days to 10 days"}, {"label": "Repeat requests", "value": "3.1 to 0.4 per supplier"},
                     {"label": "Suppliers covered", "value": "40 in two categories"}],
         "facts_heading": "Still open",
         "facts": [{"label": "Other categories", "value": "Not yet tested"}, {"label": "System link", "value": "Manual upload for now"}],
         "source": "Pilot tracker, Jan to Mar 2027 (placeholder data)"})
def one_page_case(d: Deck, s, c):
    d.header(s, c)
    y, h = BODY_Y0, BODY_H
    ph = (h - 16) / 2
    # Before is quiet, Now carries the accent: the eye goes to the new state.
    for i, (lab, key, fill, pill) in enumerate([("Before", "before", "panel", "muted"), ("Now", "now", "tint", "accent")]):
        yy = y + i * (ph + 16)
        d.box(s, X0, yy, 264, ph, fill=fill)
        d.pill(s, X0 + 24, yy + 24, lab, fill=pill)
        d.text(s, X0 + 24, yy + 64, 216, ph - 82, c[key], size=15, floor=13)
    d.arrow(s, X0 + 131, y + ph + 1, X0 + 131, y + ph + 17, color="muted")
    x = X0 + 280
    cy = d.card(s, x, y, 264, h, c["how"]["heading"])
    items = c["how"]["items"]
    step = (BODY_Y1 - 24 - cy - 6) / len(items)
    for i, it in enumerate(items):
        yy = cy + 6 + i * step
        if i:
            d.line(s, x + 24, yy - 1, x + 242, yy - 1)
        d.text(s, x + 24, yy + 16, 216, step - 24, [[(str(i + 1), {"bold": True, "color": "muted", "size": T_SMALL})], [(it, {})]],
               size=T_BODY + 1, gap=4, floor=12)
    x += 280
    cy = d.card(s, x, y, 264, h, c["what"]["heading"])
    items = c["what"]["items"]
    ch = (BODY_Y1 - 24 - cy - 8 - 8 * (len(items) - 1)) / len(items)
    for i, it in enumerate(items):
        d.tbox(s, x + 24, cy + 8 + i * (ch + 8), 216, ch, it, fill="chip", line=None, align="l", size=T_BODY + 1, pad=16)
    x += 280
    w = X1 - x
    facts = c.get("facts") or []
    rh_total = h if not facts else h * 0.58
    cy = d.card(s, x, y, w, rh_total, mid(c, "results_heading", "Results"))
    res = c["results"]
    # The first result is the proof of the title: it alone is large and in the
    # accent. The others are plain rows, so nothing competes with it.
    hero = 96
    d.box(s, x + 16, cy + 2, w - 32, hero, fill="tint", radius=6)
    d.text(s, x + 32, cy + 2, w - 64, hero, [[(res[0]["label"], {"color": "muted", "size": T_SMALL, "bold": False})],
                                              [(res[0]["value"], {"bold": True, "color": "accent", "size": 24})]],
           size=24, anchor="m", gap=2, floor=18)
    rest = res[1:]
    if rest:
        top = cy + 2 + hero + 8
        rh = (y + rh_total - 16 - top) / len(rest)
        for i, r in enumerate(rest):
            yy = top + i * rh
            if i:
                d.line(s, x + 24, yy, x + w - 24, yy)
            d.text(s, x + 24, yy + 2, w - 40, rh - 4, [[(r["label"], {"color": "muted", "size": T_SMALL})], [(r["value"], B)]],
                   size=T_BODY + 1, anchor="m")
    if facts:
        fy = y + rh_total + 16
        fh = h - rh_total - 16
        cy = d.card(s, x, fy, w, fh, mid(c, "facts_heading", "Open points"))
        row = (fy + fh - 12 - cy + 6) / len(facts)
        for i, f in enumerate(facts):
            yy = cy - 6 + i * row
            d.text(s, x + 24, yy, 118, row - 4, f["label"], size=T_SMALL, color="muted", anchor="m")
            d.text(s, x + 142, yy, w - 162, row - 4, f["value"], size=T_SMALL, anchor="m")
            if i < len(facts) - 1:
                d.line(s, x + 24, yy + row - 2, x + w - 24, yy + row - 2)


@layout("scr_summary", "Situation, findings, recommendation", "Summary",
        "What is going on, what did we find, and what should we do?",
        "Short executive summary for senior readers who want the logic in three steps.",
        "More than four points per column; split the deck instead.",
        {"columns": S("list", required=True, min_items=3, max_items=3, fields={"label": 18, "headline": 70},
                      sub={"points": (4, 90)})},
        {"title": "Onboarding takes six weeks because five teams ask in turn, so we should ask once",
         "columns": [{"label": "Situation", "headline": "New suppliers wait 42 days before the first order",
                      "points": ["Target is 10 days", "Three suppliers walked away last year", "Each one costs about a week of sourcing"]},
                     {"label": "Findings", "headline": "Waiting between teams causes most of the delay",
                      "points": ["31 of the 42 days are queue time", "Suppliers are asked for the same file three times", "No one owns a case from start to end"]},
                     {"label": "Recommendation", "headline": "Move to one intake form with one owner",
                      "points": ["Pilot in two categories from April", "One named owner in each category", "Review results on 30 June"]}],
         "source": "Process timing study (placeholder data)"})
def scr_summary(d: Deck, s, c):
    d.header(s, c)
    cols = c["columns"]
    gap = 32
    w = (BODY_W - gap * 2) / 3
    h = fit_h(168 + max(d.bullets_need(col.get("points") or [], w - 48, T_HEAD) for col in cols))
    for i, col in enumerate(cols):
        x = X0 + i * (w + gap)
        last = i == len(cols) - 1
        d.box(s, x, BODY_Y0, w, h, fill="tint" if last else "card", line="accent" if last else "line")
        d.pill(s, x + 24, BODY_Y0 + 24, col["label"], fill="accent" if last else "panel", color="FFFFFF" if last else "ink")
        d.text(s, x + 24, BODY_Y0 + 64, w - 48, 64, col["headline"], size=T_HEAD, bold=True)
        d.line(s, x + 24, BODY_Y0 + 136, x + w - 24, BODY_Y0 + 136)
        d.bullets(s, x + 24, BODY_Y0 + 152, w - 48, h - 168, col.get("points") or [], size=T_HEAD, spread=1.5,
                  step=d.bullets_step([k.get("points") for k in cols], w - 48, T_HEAD))
        if not last:
            d.arrow(s, x + w + 4, BODY_Y0 + h / 2, x + w + gap - 4, BODY_Y0 + h / 2, color="muted", w=1.75)


@layout("three_pillars", "Parallel pillars", "Summary",
        "What are the two to four parts of the answer?",
        "Parallel reasons, workstreams or principles of equal weight, each with a short explanation.",
        "The items are steps in order (use chevron_flow) or unequal in weight (use numbered_takeaways).",
        {"pillars": S("list", required=True, min_items=2, max_items=4, fields={"head": 40, "text": 150, "proof": 14, "proof_label": 36})},
        {"title": "Three changes together take onboarding from six weeks to ten days",
         "pillars": [{"head": "Ask once", "text": "One form collects every document the five teams need.", "proof": "1", "proof_label": "form, down from 5 requests"},
                     {"head": "One owner", "text": "A named person per category routes the case and chases gaps.", "proof": "2", "proof_label": "owners in the pilot"},
                     {"head": "Check in parallel", "text": "Finance, quality and legal review at the same time.", "proof": "31", "proof_label": "queue days removed"}],
         "source": "Pilot design (placeholder data)"})
def three_pillars(d: Deck, s, c):
    d.header(s, c)
    ps = c["pillars"]
    gap = 24
    w = (BODY_W - gap * (len(ps) - 1)) / len(ps)
    any_proof = any(p.get("proof") for p in ps)
    h = fit_h(96 + max(est_lines(mid(p, "text"), w - 48, 15) for p in ps) * 15 * 1.6 + (152 if any_proof else 24))
    for i, p in enumerate(ps):
        x = X0 + i * (w + gap)
        d.box(s, x, BODY_Y0, w, h, fill="card", line="line")
        d.circle(s, x + 40, BODY_Y0 + 40, 16, i + 1, fill="panel", color="ink")
        d.text(s, x + 72, BODY_Y0 + 24, w - 96, 32, p["head"], size=T_HEAD, bold=True, color="ink", anchor="m")
        has_proof = bool(p.get("proof"))
        d.text(s, x + 24, BODY_Y0 + 80, w - 48, h - (232 if has_proof else 104), mid(p, "text"), size=T_HEAD)
        if has_proof:
            by = BODY_Y0 + h
            d.line(s, x + 24, by - 128, x + w - 24, by - 128)
            d.text(s, x + 24, by - 120, w - 48, 56, p["proof"], size=36, bold=True, color="accent", anchor="m", fit=False)
            d.text(s, x + 24, by - 56, w - 48, 32, mid(p, "proof_label"), size=T_SMALL, color="muted")


def takeaway_hot(c: dict) -> int | None:
    """0-based index of the takeaway whose figure carries the accent: the one "highlight" names,
    else the one point whose figure the title quotes, else none."""
    pts = c.get("points") or []
    hi = c.get("highlight")
    if isinstance(hi, int) and not isinstance(hi, bool):
        return hi - 1 if 1 <= hi <= len(pts) and pts[hi - 1].get("number") else None
    title = str(c.get("title", ""))
    by_figure = [i for i, p in enumerate(pts) if p.get("number") and str(p["number"]) in title]
    return by_figure[0] if len(by_figure) == 1 else None


@layout("numbered_takeaways", "Numbered takeaways", "Summary",
        "What are the main points, in order of importance?",
        "Three to five conclusions of unequal weight, each with one line of evidence and an optional proving number.",
        "Points are parallel and equal (use three_pillars).",
        {"points": S("list", required=True, min_items=3, max_items=5, fields={"headline": 80, "detail": 130, "number": 10, "number_label": 22}),
         "highlight": S("int", note="1-based number of the point the title is about; its figure carries the accent. Left out, the point "
                        "whose figure the title quotes gets it, and no figure is coloured when the title covers them all")},
        {"title": "Queue time, not work time, explains the six-week onboarding",
         "points": [{"headline": "31 of 42 days are spent waiting between teams", "detail": "Each team starts only when the previous one finishes.", "number": "74%", "number_label": "of elapsed time"},
                    {"headline": "Suppliers send the same file three times on average", "detail": "Finance, quality and legal each ask separately.", "number": "3.1", "number_label": "repeat requests"},
                    {"headline": "No one owns the case end to end", "detail": "Stalled cases surface only when the supplier complains."},
                    {"headline": "The pilot removed most of the waiting", "detail": "Forty suppliers were onboarded in a median of 10 days.", "number": "10", "number_label": "days median"}],
         "source": "Process timing study and pilot tracker (placeholder data)"})
def numbered_takeaways(d: Deck, s, c):
    d.header(s, c)
    pts = c["points"]
    hot = takeaway_hot(c)
    gap = 16
    rh = (BODY_H - gap * (len(pts) - 1)) / len(pts)
    for i, p in enumerate(pts):
        y = BODY_Y0 + i * (rh + gap)
        d.box(s, X0, y, BODY_W, rh, fill="card", line="line")
        d.circle(s, X0 + 48, y + rh / 2, 16, i + 1, size=14, fill="panel", color="ink")
        num = p.get("number")
        tw = BODY_W - 96 - (230 if num else 24)
        d.text(s, X0 + 88, y + 8, tw, rh - 16, [[(p["headline"], {"bold": True, "size": T_HEAD})], [(mid(p, "detail"), {"color": "muted"})]],
               size=T_BODY, anchor="m", gap=4)
        if num:
            d.line(s, X1 - 224, y + 16, X1 - 224, y + rh - 16)
            d.text(s, X1 - 208, y + 6, 192, rh * 0.58, num, size=30, bold=True, color="accent" if i == hot else "ink", anchor="b", fit=False)
            d.text(s, X1 - 208, y + rh * 0.6 + 4, 192, rh * 0.36, mid(p, "number_label"), size=T_SMALL, color="muted")


# ------------------------------------------------------------------ numbers
@layout("big_number", "One big number with the working", "Numbers",
        "What is the one figure that proves the point, and how is it worked out?",
        "Cost, saving or benefit slides where one number carries the message and the reader will ask how you got it.",
        "There is no single headline figure, or its parts are unknown (never show a bare number with nothing behind it).",
        {"number": S(required=True, max_chars=12), "number_label": S(required=True, max_chars=60),
         "context": S(max_chars=75, note="Two centred lines under the number; a longer remark belongs in the lead or the note"), "working_heading": S(max_chars=36),
         "working": S("list", required=True, min_items=2, max_items=4, fields={"label": 44, "value": 22, "note": 70}),
         "result": S("row", fields={"label": 44, "value": 22})},
        {"title": "The pilot saves about 1,280 staff hours a year across two categories",
         "number": "1,280", "number_label": "staff hours saved a year",
         "context": "About 0.7 of a full-time role, freed for supplier quality work.",
         "working_heading": "How the number is worked out",
         "working": [{"label": "Suppliers onboarded a year", "value": "160", "note": "Two pilot categories, 2026 actuals"},
                     {"label": "Staff hours per supplier, before", "value": "11.5", "note": "Timed across five teams"},
                     {"label": "Staff hours per supplier, now", "value": "3.5", "note": "Median in the pilot"}],
         "result": {"label": "160 x (11.5 - 3.5)", "value": "1,280 hours"},
         "source": "Process timing study and pilot tracker (placeholder data)"})
def big_number(d: Deck, s, c):
    d.header(s, c)
    lw = 424
    d.box(s, X0, BODY_Y0, lw, BODY_H, fill="tint")
    d.text(s, X0 + 24, BODY_Y0 + 72, lw - 48, 152, c["number"], size=figure_size(c["number"], lw - 48), bold=True,
           color="accent", anchor="b", align="c", fit=False, wrap=False)
    d.text(s, X0 + 32, BODY_Y0 + 236, lw - 64, 64, c["number_label"], size=20, bold=True, align="c", floor=16)
    if c.get("context"):
        d.line(s, X0 + 152, BODY_Y0 + 318, X0 + lw - 152, BODY_Y0 + 318, color="accent", w=1.5)
        d.text(s, X0 + 24, BODY_Y0 + 338, lw - 48, 120, c["context"], size=15, color="ink", align="c", floor=12)
    x = X0 + lw + 32
    w = X1 - x
    cy = d.card(s, x, BODY_Y0, w, BODY_H, mid(c, "working_heading", "How the number is worked out"))
    rows = c["working"]
    res = c.get("result")
    avail = BODY_H - 72 - (92 if res else 0)
    rh = min(112, avail / len(rows))
    inner = w - 48

    def value(y, h, txt, color="ink"):
        """A value stays on one line: it takes the width it needs, at the large size where that
        leaves its label 40% of the row, and one size down otherwise. Returns the width it took."""
        size = next((sz for sz in (26, T_HEAD) if figure_width(txt, d.shown(sz)) + 16 <= inner * 0.6), T_HEAD)
        vw = min(inner * 0.6, max(120, figure_width(txt, d.shown(size)) * 1.08 + 16))
        d.text(s, x + w - 24 - vw, y, vw, h, txt, size=size, bold=True, color=color, align="r", anchor="m", fit=False)
        return vw

    for i, r in enumerate(rows):
        y = cy + 4 + i * rh
        vw = value(y + 4, rh - 12, r["value"])
        d.text(s, x + 24, y + 4, inner - vw - 16, rh - 12, [[(r["label"], {"size": 17, "bold": True})], [(mid(r, "note"), {"color": "muted", "size": T_BODY})]],
               size=17, anchor="m", gap=2)
        if i < len(rows) - 1 or not res:
            d.line(s, x + 24, y + rh - 4, x + w - 24, y + rh - 4)
    if res:
        y = BODY_Y1 - 96
        # A total row, as in a table: heavier rule above, value in the accent.
        # No filled block here, so the big number stays the one heavy element.
        d.line(s, x + 24, y, x + w - 24, y, color="ink", w=1.5)
        vw = value(y, 80, res["value"], "accent")
        d.text(s, x + 24, y, inner - vw - 16, 80, res["label"], size=17, color="muted", anchor="m")


@layout("kpi_dashboard", "KPI tiles with two detail panels", "Numbers",
        "How are we doing on the few measures that matter?",
        "Periodic reviews: three or four named metrics with direction, plus what is driving them and what happens next.",
        "A decision deck; a row of equal tiles hides which number matters (use big_number).",
        {"tiles": S("list", required=True, min_items=3, max_items=4, fields={"label": 28, "value": 10, "delta": 26, "good": None}),
         "panels": S("list", required=True, min_items=2, max_items=2, fields={"heading": 30}, sub={"points": (4, 80)})},
        {"title": "Onboarding time is on target; repeat requests still run above it",
         "tiles": [{"label": "Days to onboard", "value": "10", "delta": "Target 10", "good": True},
                   {"label": "Repeat requests", "value": "0.4", "delta": "Target 0.2", "good": False},
                   {"label": "Open cases over 15 days", "value": "3", "delta": "Down from 19", "good": True},
                   {"label": "Suppliers onboarded", "value": "40", "delta": "Jan to Mar", "good": None}],
         "panels": [{"heading": "What is driving it", "points": ["Parallel checks removed most queue time", "Repeat requests come from two legal templates"]},
                    {"heading": "What happens next", "points": ["Legal merges the two templates by 15 April", "Third category joins the pilot in May"]}],
         "source": "Pilot tracker, Mar 2027 (placeholder data)"})
def kpi_dashboard(d: Deck, s, c):
    d.header(s, c)
    tiles = c["tiles"]
    gap = 24
    w = (BODY_W - gap * (len(tiles) - 1)) / len(tiles)
    pw = (BODY_W - gap) / 2
    # The panels are as tall as their points need; the figures take the height that frees, so
    # neither half of the slide is left half empty when the points are few or short.
    size = d.shown(T_BODY)

    def rows_h(points):   # by printed width, so a line that fits is not counted as two
        return len(points) * (max(kit.bold_lines(str(q), pw - 64, size) for q in points) * size * 1.65 + 22) if points else 0
    need = 56 + max([rows_h(p.get("points") or []) for p in c["panels"]] or [0]) + 24
    full = BODY_Y1 - BODY_Y0 - gap
    th = int(max(168, min(328, full - math.ceil(need / 8) * 8)) // 8 * 8)
    for i, t in enumerate(tiles):
        x = X0 + i * (w + gap)
        d.box(s, x, BODY_Y0, w, th, fill="card", line="line")
        d.text(s, x + 24, BODY_Y0 + 16, w - 40, 24, t["label"], size=T_BODY, color="muted")
        d.text(s, x + 24, BODY_Y0 + 48, w - 40, th - 96, t["value"], size=48, bold=True, color="ink", anchor="m", fit=False)
        good = t.get("good")
        col = "alert" if good is False else "muted"  # only the miss is coloured, so it is what the eye finds
        # A dot is a mark of good or bad. A plain note under the figure is one line and takes none.
        dot = good is not None and bool(mid(t, "delta"))
        if dot:
            d.box(s, x + 24, BODY_Y0 + th - 40 + 8, 8, 8, fill=col, shape=MSO_SHAPE.OVAL)   # level with the middle of the line beside it
        d.text(s, x + (40 if dot else 24), BODY_Y0 + th - 40, w - (56 if dot else 40), 24, mid(t, "delta"), size=T_SMALL, color=col,
               bold=good is not None, anchor="m")
    py = BODY_Y0 + th + 24
    ph = BODY_Y1 - py
    for i, p in enumerate(c["panels"]):
        x = X0 + i * (pw + gap)
        cy = d.card(s, x, py, pw, ph, p["heading"], fill="panel" if i == 0 else "tint", line=None)
        d.bullets(s, x + 24, cy + 4, pw - 48, ph - 64, p.get("points") or [], size="auto")


@layout("chart_callout", "Bar chart with insight column", "Numbers",
        "Which item stands out, and what does that mean?",
        "A ranking or comparison of 3 to 8 categories where one bar proves the title and needs one to three short explanations.",
        "Time series, bridges or more than 8 categories; use the chart layouts in build_deck.py (line_chart, waterfall, chart_table).",
        {"categories": S("strings", required=True, min_items=3, max_items=8, item_chars=28),
         "values": S("numbers", required=True),
         "highlight": S("int", note="0-based index of the bar that carries the accent. Left out, it is the bar whose category the title names; if the title names none, no bar is accented"),
         "unit": S(max_chars=40), "number_format": S(max_chars=12),
         "insights": S("list", required=True, min_items=1, max_items=3, fields={"head": 44, "text": 120})},
        {"title": "Legal review holds a case longer than any other step, at 12 days",
         "categories": ["Legal review", "Quality audit", "Finance setup", "Category approval", "System entry"],
         "values": [12, 8, 6, 3, 2], "highlight": 0, "unit": "Median queue days per step",
         "insights": [{"head": "Legal waits for finance", "text": "The contract check starts only after the bank details are confirmed."},
                      {"head": "The two can run together", "text": "Neither check uses the other's output."}],
         "source": "Process timing study, 120 cases (placeholder data)"})
def chart_callout(d: Deck, s, c):
    d.header(s, c)
    cw = 740
    d.box(s, X0, BODY_Y0, cw, BODY_H, fill="card", line="line")
    if c.get("unit"):
        d.text(s, X0 + 24, BODY_Y0 + 16, cw - 48, 24, c["unit"], size=T_SMALL, color="muted")
    # The accent says "this is the bar the title is about". With no such bar, every bar stays grey.
    hot = c.get("highlight") if isinstance(c.get("highlight"), int) else named_in(c["title"], c["categories"])
    d.bar_chart(s, X0 + 12, BODY_Y0 + 48, cw - 24, BODY_H - 48, c["categories"], c["values"],
                highlight=-1 if hot is None else hot, fmt=c.get("number_format", "#,##0"))      # thousands are separated unless the slide names its own format
    x = X0 + cw + 24
    w = X1 - x
    ins = c["insights"]
    # The tint goes to the insight that carries the title's figure, wherever it stands; else the first.
    from modes import numbers
    lead = next((i for i, it in enumerate(ins) if numbers(c["title"]) & numbers(it)), 0)
    # One callout beside the chart, and no more: further notes are plain lines under a rule, so
    # the column never becomes a stack of text panels.
    n = len(ins)
    lead_h = BODY_H if n == 1 else BODY_H * (0.5 if n == 2 else 0.4)
    rest_h = (BODY_H - lead_h) / max(1, n - 1)
    y = BODY_Y0
    for i, it in enumerate(ins):
        if i == lead:
            d.box(s, x, y, w, lead_h, fill="tint")
            head = T_TITLE if n == 1 else 17
            d.text(s, x + 24, y + 16, w - 48, lead_h - 32, [[(it["head"], {"bold": True, "size": head, "color": "ink"})], [(mid(it, "text"), {})]],
                   size=15, anchor="m", gap=12 if n == 1 else 6, floor=12)
            y += lead_h
        else:
            if y > BODY_Y0:
                d.line(s, x, y + 16, x + w, y + 16)
            d.text(s, x, y + 32, w, rest_h - 40, [[(it["head"], {"bold": True, "color": "ink"})], [(mid(it, "text"), {"color": "muted"})]],
                   size=T_BODY, gap=6)
            y += rest_h


# --------------------------------------------------------------- comparison
@layout("before_after", "Before and after, row by row", "Comparison",
        "What exactly changes, aspect by aspect?",
        "Old versus new process, current versus target state, or two options compared on the same three to five aspects.",
        "The two sides do not share the same aspects (use option_cards).",
        {"left_label": S(required=True, max_chars=18), "right_label": S(required=True, max_chars=18),
         "rows": S("list", required=True, min_items=3, max_items=5, fields={"aspect": 26, "left": 80, "right": 80})},
        {"title": "The new process asks the supplier once and checks in parallel",
         "left_label": "Before", "right_label": "Now",
         "rows": [{"aspect": "Documents", "left": "Five teams each email a request", "right": "One form collects everything"},
                  {"aspect": "Ownership", "left": "Whoever holds the case this week", "right": "One named owner per category"},
                  {"aspect": "Checks", "left": "Finance, then quality, then legal", "right": "All three at the same time"},
                  {"aspect": "Elapsed time", "left": "42 days median", "right": "10 days median"}],
         "source": "Process maps and pilot tracker (placeholder data)"})
def before_after(d: Deck, s, c):
    d.header(s, c)
    aw = 192
    cw = (BODY_W - aw - 64) / 2
    xl, xr = X0 + aw, X0 + aw + cw + 64
    d.box(s, xl, BODY_Y0, cw, BODY_H, fill="panel")
    d.box(s, xr, BODY_Y0, cw, BODY_H, fill="tint")
    d.pill(s, xl + 24, BODY_Y0 + 16, c["left_label"], fill="muted")
    d.pill(s, xr + 24, BODY_Y0 + 16, c["right_label"])
    rows = c["rows"]
    top = BODY_Y0 + 64
    rh = (BODY_Y1 - top - 12) / len(rows)
    for i, r in enumerate(rows):
        y = top + i * rh
        d.text(s, X0, y, aw - 16, rh - 8, r["aspect"], size=15, bold=True, color="ink", anchor="m")
        d.tbox(s, xl + 16, y, cw - 32, rh - 8, r["left"], line=None, size=15, pad=16)
        d.tbox(s, xr + 16, y, cw - 32, rh - 8, [[(r["right"], B)]], line=None, size=15, pad=16)
        d.arrow(s, xl + cw + 8, y + (rh - 8) / 2, xr - 8, y + (rh - 8) / 2, color="muted", w=1.5)


@layout("option_cards", "Options side by side with the chosen one marked", "Comparison",
        "Which options did we consider, and why did one win?",
        "Two to four alternatives, each with a short verdict; one is chosen. Give each option its \"points\", or its "
        "\"pros\" and \"cons\" when the reader should see what speaks for and against each one.",
        "Options are scored on many criteria (use harvey_matrix or comparison_table in build_deck.py).",
        {"options": S("list", required=True, min_items=2, max_items=4, fields={"name": 28, "summary": 90, "verdict": 70, "chosen": None},
                      sub={"points": (3, 64), "pros": (3, 50), "cons": (3, 50)},
                      note="Each option lists \"points\", or \"pros\" and \"cons\" (drawn under their own labels), not both"),
         "chosen_label": S(max_chars=14), "pros_label": S(max_chars=14), "cons_label": S(max_chars=14)},
        {"title": "One intake form beats a shared inbox and a full portal on speed to start",
         "chosen_label": "Chosen",
         "options": [{"name": "Shared inbox", "summary": "All teams read supplier emails in one mailbox.", "points": ["No build needed", "Still five separate requests"], "verdict": "Does not remove repeat requests"},
                     {"name": "One intake form", "summary": "One form and one owner per category.", "points": ["Two weeks to set up", "Removes repeat requests", "Works with today's system"], "verdict": "Fastest way to reach 10 days", "chosen": True},
                     {"name": "Supplier portal", "summary": "Self-service portal linked to the ERP.", "points": ["Nine months to build", "Needs IT budget"], "verdict": "Right later, too slow now"}],
         "source": "Option review workshop (placeholder data)"})
def option_cards(d: Deck, s, c):
    d.header(s, c)
    ops = c["options"]
    gap = 24
    w = (BODY_W - gap * (len(ops) - 1)) / len(ops)
    big = on_screen(d)
    foot = 104 if any(o.get("verdict") for o in ops) else 16
    # Without a summary line (the screen drops it) the points start right under the name.
    tag = mid(c, "chosen_label", "Chosen")
    pw = d.pill_w(tag, 88)           # as wide as its word needs: "Recommended" is wider than "Chosen"
    # The mark sits beside the name where both fit on one line. Where they do not (a long word, the
    # larger screen type), it takes a row of its own above the names, in every card, so the names stay level.
    own_row = any(o.get("chosen") and figure_width(o["name"], d.shown(T_HEAD)) + pw + 8 > w - 48 for o in ops)
    up = 32 if own_row else 0
    # The summary takes the lines its longest text needs (two as a rule), so a third or fourth line does not run
    # into the rule under it.
    sum_lines = max((est_lines(mid(o, "summary"), w - 48, d.shown(T_BODY)) for o in ops if o.get("summary")), default=0)
    sum_h = max(56, sum_lines * d.shown(T_BODY) * 1.6 + 16) if sum_lines else 0
    head = 80 + sum_h + up
    lab_h = 36 if big else 28

    def groups(o):
        """What a card lists: its points, or its pros and its cons, each under a label."""
        if o.get("pros") or o.get("cons"):
            return [(lab, items) for lab, items in ((mid(c, "pros_label", "Pros"), o.get("pros")), (mid(c, "cons_label", "Cons"), o.get("cons"))) if items]
        return [("", o.get("points") or [])]

    def need(o, size):
        step = d.bullets_step([items for k in ops for _, items in groups(k)], w - 48, size)
        return sum((lab_h if lab else 0) + len(items) * step for lab, items in groups(o))

    # The larger size where every card's list fits at it, so a short list does not sit small in a tall card.
    size = T_HEAD if head + max(need(o, T_HEAD) for o in ops) + foot <= BODY_H else T_BODY
    h = fit_h(head + max(need(o, size) for o in ops) + foot)
    row = d.bullets_step([items for o in ops for _, items in groups(o)], w - 48, size)   # rows line up across the cards
    for i, o in enumerate(ops):
        x = X0 + i * (w + gap)
        on = bool(o.get("chosen"))
        d.box(s, x, BODY_Y0, w, h, fill="tint" if on else "card", line="accent" if on else "line", lw=1.75 if on else 0.75)
        d.text(s, x + 24, BODY_Y0 + 24 + up, w - 48 - (0 if own_row or not on else pw + 8), 24, o["name"], size=T_HEAD, bold=True, color="ink", anchor="m")
        if on:
            d.pill(s, x + w - 24 - pw, BODY_Y0 + (20 if own_row else 24), tag, w=pw)
        if any(k.get("summary") for k in ops):
            d.text(s, x + 24, BODY_Y0 + 56 + up, w - 48, sum_h, mid(o, "summary"), size=T_BODY, color="muted")
        d.line(s, x + 24, BODY_Y0 + head - 16, x + w - 24, BODY_Y0 + head - 16)
        y, room = BODY_Y0 + head, h - head - foot
        gs = groups(o)
        mine = need(o, size)
        # A short list opens up into the card, at most to one and a half times its natural spacing.
        stretch = min(1.5, room / mine) if mine else 1.0
        for lab, items in gs:
            if lab:
                d.text(s, x + 24, y, w - 48, lab_h - 8, lab, size=T_BODY, bold=True, color="accent" if on else "muted", anchor="m")
                y += lab_h
            part = len(items) * row * stretch
            d.bullets(s, x + 24, y, w - 48, part, items, size=size, spread=1.5, step=row)
            y += part
        if o.get("verdict"):
            d.tbox(s, x + 16, BODY_Y0 + h - 88, w - 32, 72, [[(o["verdict"], B)]], fill="accent" if on else "chip", line=None,
                   color="FFFFFF" if on else "ink", size=T_BODY + 1, align="c")


# ------------------------------------------------------------ process, time
def fills_body(height: float, least: float = 72) -> bool:
    """Whether content of this height nearly fills the body, so that it may take the little that is left."""
    import kit as _k
    return _k.BODY_Y1 - _k.BODY_Y0 - height < 2 * least


def centred_top(height: float, least: float = 72) -> float:
    """Where one big figure of this height starts so that the space above it (from the title) and below it (to the
    source line) is the same. Only for a slide that is one big figure: rows, tables, steps and every other picture
    start at BODY_Y0, under the title, and a short one leaves its blank space at the bottom."""
    import kit as _k
    if fills_body(height, least):
        return _k.BODY_Y0
    title_end, foot = _k.BODY_Y0 - 40, 668      # where the review measures from: the foot of the title box, and the source line
    return max(_k.BODY_Y0, (title_end + foot - height) / 2 // 8 * 8)


@layout("chevron_flow", "Arrow steps with details below", "Process",
        "How does it work, step by step?",
        "A process of three to six steps in one direction; each step has a name, an optional date or key number (drawn large at the top of its card) and up to three short details, written without bullets. A step may carry a \"state\" (done, in_progress, planned, late): its arrow then takes the shade of that state. An optional branch row shows exceptions.",
        "The flow has loops or many decision points (use the diagram layout), or several teams (use swimlane in build_deck.py).",
        {"steps": S("list", required=True, min_items=3, max_items=6, fields={"name": 18, "number": 6, "number_label": 22}, sub={"details": (3, 60)}),
         "branch": S("branch", fields={"label": 60}, max_items=3, item_chars=70,
                     note="Exceptions shown side by side. Add \"sequence\": true only when one follows the other; arrows are then drawn between them"),
         "highlight": HIGHLIGHT_STEP},
        {"title": "A supplier now moves from form to first order in five steps",
         "lead": "One owner follows the case from start to finish.",
         "steps": [{"name": "Submit form", "number": "1", "number_label": "form for everything", "details": ["Supplier fills one online form", "Uploads all documents once"]},
                   {"name": "Route", "number": "1", "number_label": "owner for the case", "details": ["Owner checks the form is complete", "Sends it to three teams at once"]},
                   {"name": "Check", "number": "3", "number_label": "checks in parallel", "details": ["Finance confirms bank details", "Quality reviews certificates", "Legal reviews the contract"]},
                   {"name": "Approve", "number": "1 day", "number_label": "to sign off", "details": ["Category head approves", "Owner tells the supplier"]},
                   {"name": "First order", "number": "10", "number_label": "days median", "details": ["Supplier is live in the system", "Buyer raises the first order"]}],
         "branch": {"label": "If a check fails", "sequence": True, "items": ["Owner asks the supplier for the missing item once", "Case pauses; the other checks continue", "After 15 days open, the case goes to the weekly review"]},
         "source": "Pilot process map (placeholder data)"})
def chevron_flow(d: Deck, s, c):
    d.header(s, c)
    steps = c["steps"]
    n = len(steps)
    br = c.get("branch")
    overlap = 16
    w = (BODY_W + overlap * (n - 1)) / n
    ch = 64
    hot = _hot(c, n)
    shades = _ramp(d, n, hot)
    bottom = BODY_Y1 - (124 if br else 0)
    spread = 1.5
    has_num = any(st.get("number") for st in steps)
    gap = 16
    cw = (BODY_W - gap * (n - 1)) / n  # cards share the arrows' outer edges
    rows = max(len(st.get("details") or []) for st in steps) or 1
    states = [kit.state_of(st.get("state")) for st in steps]
    avail = bottom - (BODY_Y0 + ch + 16) - 24 - (96 if has_num else 0) - (32 if any(states) else 0)
    natural = lambda sz: max(est_lines(str(t), cw - 48, sz) for st in steps for t in (st.get("details") or [""])) * sz * 1.65 + 24  # noqa: E731
    # A short list is set one size larger and opened up, so the cards reach down the slide
    # instead of stopping at the top third.
    size = T_HEAD if not on_screen(d) and rows * natural(T_HEAD) <= avail else T_BODY
    if rows * natural(T_BODY) > avail * 1.12:
        # More words than the cards can hold at the smallest text size: drawn anyway, the details print over each
        # other and over the key number. The slide is refused with what would make it fit.
        per_line = int((cw - 48) * 0.75 / (T_BODY * 0.5))
        fit_lines = max(1, int((avail / rows - 24) / (T_BODY * 1.65)))
        raise ValueError(f"chevron_flow: the details need {int(rows * natural(T_BODY))} px and {int(avail)} are left in the cards. With {n} steps a "
                         f"line holds about {per_line} characters and each of the {rows} details has room for {fit_lines} line"
                         f"{'s' if fit_lines > 1 else ''} (about {per_line * fit_lines} characters): shorten the details, give fewer of them"
                         + (", leave out the key numbers" if has_num else "") + (", leave out the branch" if br else "") + ", or use fewer steps.")
    if rows * natural(size) * spread < avail * 0.7:
        # Still short: taller arrows and wider spacing, so the steps use the slide they have.
        ch, spread = 96, 2.0
        avail -= 32
    row_h = min(avail / rows, natural(size) * spread)
    if on_screen(d) and rows * row_h < avail * 0.85:
        # On screen the words are cut to a phrase a line, so the cards open up to most of the
        # height instead of leaving the lower half of the slide empty.
        row_h = avail * 0.85 / rows
        spread = max(spread, row_h / natural(size))
    if not has_num and not br and not any(states) and rows <= 2 and rows * natural(T_HEAD) <= avail * 0.45:
        # A line or two under each step: the arrows are the picture. They are drawn large
        # with the words under them and no boxes, which would stand four fifths empty.
        big = on_screen(d)
        tsize = T_HEAD
        tw = w - overlap - 40                       # the words sit under the flat part of their own arrow
        line_h = tsize * (2.2 if big else 1.9)
        text_h = max(sum(est_lines(str(v), tw, d.shown(tsize)) for v in (st.get("details") or [])) for st in steps) * line_h
        ch = 128 if big else 112
        top = BODY_Y0       # a short picture starts under the title; the blank space stays at the bottom
        name_size = 24 if max(len(str(st["name"])) for st in steps) * 15 <= w - 88 else T_HEAD
        for i, st in enumerate(steps):
            last = i == hot
            ax = X0 + i * (w - overlap)
            d.chevron(s, ax, top, w, ch, st["name"], fill=shades[i], first=i == 0, overlap=overlap,
                      color="FFFFFF" if last else "ink", size=name_size)
            paras = [[(str(v), {"bold": last and k == 0})] for k, v in enumerate(st.get("details") or [])]
            if paras:
                d.text(s, ax + (8 if i == 0 else 32), top + ch + 24, tw, text_h + 8, paras, size=tsize, color="ink", gap=6, spacing=1.15)
        return
    # The card under each arrow leads with the step's date or key number, large, then its details as short
    # lines without bullets. A step with a "state" has its arrow in the shade of that state, with a key.
    lab_h = max([est_lines(str(mid(st, "number_label")), cw - 32, d.shown(T_SMALL)) for st in steps] or [1]) * d.shown(T_SMALL) * 1.6 + 4
    head = (52 + lab_h + 12) if has_num else 0
    num_size = min([figure_size(str(st["number"]), cw - 32, sizes=(36, 24)) for st in steps if st.get("number")] or [36])
    key_h = 32 if any(states) else 0
    card_h = min(bottom - (BODY_Y0 + key_h + ch + 16), 16 + head + rows * row_h + 6)  # as tall as the content, no taller
    top = BODY_Y0 + key_h
    if any(states):
        d.state_key(s, X0, top - 36, {v for v in states if v})
    y = top + ch + 16
    bottom_c = y + card_h
    for i, st in enumerate(steps):
        x = X0 + i * (w - overlap)
        last = i == hot
        look = d.state_style(states[i]) if states[i] else None
        arrow = d.chevron(s, x, top, w, ch, st["name"], fill=look["fill"] if look else shades[i], first=i == 0, overlap=overlap,
                          color=look["text"] if look else ("FFFFFF" if last else "ink"))
        if look and look["line"]:              # planned work is an outline, as in the key
            from pptx.util import Pt
            d.paint(arrow.line.color, look["line"])
            arrow.line.width = Pt(1.25)
        cx = X0 + i * (cw + gap)
        d.box(s, cx, y, cw, bottom_c - y, fill="card", line="line")
        ty = y + 16
        if st.get("number"):
            d.text(s, cx + 16, ty, cw - 32, 44, [[(str(st["number"]), B)]], size=num_size, color="accent" if last else "ink", anchor="m", fit=False)
            d.text(s, cx + 16, ty + 48, cw - 32, lab_h, mid(st, "number_label"), size=T_SMALL, color="muted", fit=False)
        if has_num and any(x_.get("details") for x_ in steps):
            d.line(s, cx + 16, ty + head - 8, cx + cw - 16, ty + head - 8)
        for k, line in enumerate(st.get("details") or []):
            d.text(s, cx + 16, ty + head + k * row_h + 4, cw - 32, row_h - 6, str(line), size=size, anchor="t", spacing=1.1)
    if br:
        y = bottom_c + 16
        d.box(s, X0, y, BODY_W, BODY_Y1 - y, fill="panel")
        d.text(s, X0 + 24, y, 168, BODY_Y1 - y, br["label"], size=15, bold=True, color="ink", anchor="m")
        items = br["items"]
        iw = (BODY_W - 208 - 14 * (len(items) - 1) - 16) / len(items)
        for i, it in enumerate(items):
            x = X0 + 208 + i * (iw + 16)
            d.tbox(s, x, y + 16, iw, BODY_Y1 - y - 24, it, size=T_BODY if d.mode == "present" else T_SMALL, pad=14)
            if i and br.get("sequence"):
                d.arrow(s, x - 13, y + (BODY_Y1 - y) / 2, x - 1, y + (BODY_Y1 - y) / 2, color="muted")
    _empty_below(d, bottom_c if not br else BODY_Y1,
                 "Add a \"branch\" row (what happens to the exceptions), a third detail or a key number for each step, or use a layout with fewer, larger parts.")


def _empty_below(d: Deck, used_to: float, fix: str):
    """Report a body whose lower part is left blank, so `check` names it before anyone renders the slide."""
    share = (BODY_Y1 - used_to) / BODY_H
    if share >= 0.3:
        d.advise(f"the lower {share:.0%} of the slide is empty. {fix}")


def _ramp(d: Deck, n: int, hot: int | None = None):
    """Light shades of the deck's own colour that deepen a little from first to last, so a change of
    palette carries the steps. At most one step carries the full accent: the step the title is about
    (`hot`, 0-based). With hot = -1 no step does."""
    hot = -1 if hot is None else hot
    return ["accent" if i == hot else kit.ramp(i, n, light=0.82, dark=0.58, accent=d.t.get("accent") if d is not None else None)[0] for i in range(n)]


def _hot(c: dict, n: int) -> int:
    """0-based index of the step that carries the accent, or -1 for none. Colour says "the title
    is about this": `highlight` (1-based) when given, else the one step the title names. A title
    about the whole set, and a `highlight` of 0, leave every step neutral."""
    h = c.get("highlight")
    if isinstance(h, int) and not isinstance(h, bool):
        return h - 1 if 1 <= h <= n else -1
    names = [st.get("name") for st in (c.get("steps") or c.get("phases") or [])][:n]
    hit = named_in(c.get("title", ""), names)
    return -1 if hit is None else hit



@layout("cause_chain", "What happened and what it led to", "Process",
        "Why is this a problem? What causes what?",
        "Two or three linked causes on the left, each with one or two effects to the right; good for explaining why the old way failed.",
        "Causes are quantified drivers of one metric (use driver_tree or waterfall in build_deck.py).",
        {"left_heading": S(max_chars=24), "right_heading": S(max_chars=24),
         "key_effect": S(max_chars=80, note="The one effect the title is about, word for word; it carries the accent"),
         "key_cause": S(max_chars=90, note="The one cause the title is about, word for word; it carries the accent. Use key_effect or key_cause, not both"),
         "chain": S("list", required=True, min_items=2, max_items=3, fields={"cause": 90, "fact": 50}, sub={"effects": (2, 80)}),
         "linked": S("bool", note="true only when each cause leads to the next one down; an arrow is then drawn between them. Separate causes get none")},
        {"title": "Asking in sequence pushed first orders past the season start",
         "left_heading": "What happened", "right_heading": "What it led to",
         "key_effect": "First orders slipped past the season start",
         "chain": [{"cause": "Five teams each asked the supplier for documents", "fact": "3.1 repeat requests per supplier", "effects": ["Suppliers sent the same file several times", "Three suppliers withdrew last year"]},
                   {"cause": "Each team started only when the previous one finished", "fact": "31 of 42 days were queue time", "effects": ["First orders slipped past the season start"]},
                   {"cause": "No one owned the case end to end", "effects": ["Stalled cases surfaced only on complaint", "Buyers chased status by phone"]}],
         "source": "Process timing study and supplier feedback (placeholder data)"})
def cause_chain(d: Deck, s, c):
    d.header(s, c)
    chain = c["chain"]
    lw = 384
    gap = 24
    big = on_screen(d)
    # A row is as tall as its longest text, and no taller: a short chain is drawn in the middle of the
    # slide as lines of cause, arrow and effect. Only what the title names gets a filled box.
    def need(text, w, size):
        return est_lines(str(text), w - 40, d.shown(size)) * d.shown(size) * 1.75

    rows_need = []
    for ch in chain:
        effs = ch.get("effects") or []
        ew = (X1 - (X0 + lw + 72) - 40 * (len(effs) - 1)) / max(1, len(effs))
        rows_need.append(max([need(ch["cause"], lw, 15) + (need(ch["fact"], lw, T_BODY) if ch.get("fact") else 0)] + [need(e, ew, 18) for e in effs]))
    full = (BODY_Y1 - BODY_Y0 - 40 - gap * (len(chain) - 1)) / len(chain)
    rh = min(full, max(80 if big else 72, max(rows_need) + 32) // 8 * 8)
    y_head = BODY_Y0
    d.text(s, X0, y_head, lw, 24, mid(c, "left_heading", "What happened"), size=T_SMALL, color="muted", bold=True)
    d.text(s, X0 + lw + 72, y_head, 400, 24, mid(c, "right_heading", "What it led to"), size=T_SMALL, color="muted", bold=True)
    top = y_head + 40                       # a filled first row stands clear of the rule above it
    d.line(s, X0, top - 12, X1, top - 12, color="ink")
    for i, ch in enumerate(chain):
        y = top + i * (rh + gap)
        main = ch["cause"] == c.get("key_cause")
        paras = [[(ch["cause"], {"size": 15, "bold": True})]] + ([[(ch["fact"], {"color": "FFFFFF" if main else "muted"})]] if ch.get("fact") else [])
        if main:
            d.tbox(s, X0, y, lw, rh, paras, fill="accent", line=None, size=T_BODY + 1, pad=20, gap=6, color="FFFFFF")
        else:
            d.text(s, X0, y, lw - 8, rh, paras, size=T_BODY + 1, gap=6, color="ink", anchor="m")
        if i < len(chain) - 1:
            if c.get("linked"):
                d.arrow(s, X0 + lw / 2, y + rh + 3, X0 + lw / 2, y + rh + gap - 3)
            else:
                d.line(s, X0, y + rh + gap / 2, X1, y + rh + gap / 2)
        effs = ch.get("effects") or []
        ex = X0 + lw + 72
        ew = (X1 - ex - 40 * (len(effs) - 1)) / max(1, len(effs))
        px = X0 + lw
        for j, e in enumerate(effs):
            x = ex + j * (ew + 40)
            d.arrow(s, px + 8, y + rh / 2, x - 8, y + rh / 2, color="muted", w=1.5)
            # The one effect the title is about carries the weight; the rest stay plain.
            key = e == c.get("key_effect")
            if key:
                d.tbox(s, x, y, ew, rh, [[(e, {"bold": True, "size": 18})]], size=15, pad=20, fill="accent", line=None, color="FFFFFF")
            else:
                d.text(s, x + 8, y, ew - 16, rh, e, size=15, color="ink", anchor="m")
            px = x + ew
    end = top + len(chain) * rh + gap * (len(chain) - 1)
    d.line(s, X0, end + 4, X1, end + 4, color="ink")


@layout("roadmap", "Phased roadmap with milestones", "Process",
        "What happens when?",
        "Implementation plan in three to five phases with dates, what each phase delivers and up to five dated milestones.",
        "Many overlapping tasks with owners (use timeline with a Gantt in build_deck.py).",
        {"phases": S("list", required=True, min_items=3, max_items=5, fields={"name": 22, "dates": 22}, sub={"items": (3, 56)}),
         "milestones": S("list", max_items=5, fields={"label": 32, "date": 14}), "highlight": HIGHLIGHT_STEP},
        {"title": "All eight categories can run on the new process by the end of September",
         "phases": [{"name": "Pilot", "dates": "Jan to Mar", "items": ["Two categories, 40 suppliers", "Timing measured weekly"]},
                    {"name": "Fix and decide", "dates": "April", "items": ["Merge the two legal templates", "Go or no-go on 30 April"]},
                    {"name": "Roll out", "dates": "May to Aug", "items": ["Three categories in May", "Three more in July", "Owners trained per category"]},
                    {"name": "Hand over", "dates": "September", "items": ["Procurement runs it as normal work", "Monthly KPI review starts"]}],
         "milestones": [{"label": "Pilot results", "date": "31 Mar"}, {"label": "Decision", "date": "30 Apr"}, {"label": "Half of categories live", "date": "31 May"}, {"label": "All live", "date": "30 Sep"}],
         "source": "Draft plan (placeholder dates)"})
def roadmap(d: Deck, s, c):
    d.header(s, c)
    ph = c["phases"]
    n = len(ph)
    ms = c.get("milestones") or []
    overlap = 16
    w = (BODY_W + overlap * (n - 1)) / n
    hot = _hot(c, n)
    shades = _ramp(d, n, hot)
    bottom = BODY_Y1 - (110 if ms else 0)
    cgap = 16
    cw = (BODY_W - cgap * (n - 1)) / n
    y = BODY_Y0 + 72
    size = T_HEAD if max(d.bullets_need(q.get("items") or [], cw - 16, T_HEAD) for q in ph) * 1.5 + 56 <= (bottom - y) * 0.6 else T_BODY
    need = max(d.bullets_need(q.get("items") or [], cw - 16, size) for q in ph)
    spread = 1.0
    block = 56 + need * spread
    # The arrows are the time axis. Under it each phase is a bar that starts where the one before
    # ends and sits one step lower, so the plan reads as work laid along time, not as cards.
    drop = max(0.0, min(96.0, (bottom - y - block) / max(1, n - 1)))
    drop = drop - drop % 8 if drop >= 16 else 0
    for i, p in enumerate(ph):
        x = X0 + i * (w - overlap)
        d.chevron(s, x, BODY_Y0, w, 56, p["name"], fill=shades[i], first=i == 0, overlap=overlap,
                  color="FFFFFF" if i == hot else "ink")
        cx = X0 + i * (cw + cgap)
        by = y + i * drop
        if drop:
            d.line(s, cx, BODY_Y0 + 56, cx, by, dash=True)
        d.box(s, cx, by, cw, 12, fill="accent" if i == hot else "grey", radius=0)
        d.text(s, cx, by + 20, cw, 24, mid(p, "dates"), size=T_HEAD, bold=True, color="accent" if i == hot else "ink")
        d.bullets(s, cx, by + 52, cw - 16, block - 52, p.get("items") or [], size=size, spread=spread)
    ch = (n - 1) * drop + block
    _empty_below(d, y + ch + (110 if ms else 0),
                 "Add dated \"milestones\" under the phases, or a third item to each phase.")
    if ms:
        y = min(BODY_Y1 - 46, BODY_Y0 + 72 + ch + 64)
        d.line(s, X0 + 8, y, X1 - 8, y, color="muted", w=1.5)
        step = (BODY_W - 24) / len(ms)
        for i, m in enumerate(ms):
            cx = X0 + 8 + step * (i + 0.5)
            d.box(s, cx - 8, y - 8, 16, 16, fill="muted", shape=MSO_SHAPE.DIAMOND)   # the accent belongs to the phase the title names
            d.text(s, cx - step / 2 + 6, y - 32, step - 12, 24, mid(m, "date"), size=T_SMALL, bold=True, color="ink", align="c")
            d.text(s, cx - step / 2 + 6, y + 16, step - 12, 40, m["label"], size=T_SMALL, align="c")


@layout("funnel", "Funnel with drop-off at each stage", "Process",
        "Where do we lose volume?",
        "Counts that shrink across three to six stages: sales pipeline, hiring, survey filtering, case completion.",
        "Stages are not subsets of the previous one, or there are no counts.",
        {"stages": S("list", required=True, min_items=3, max_items=6, fields={"label": 30, "value": None, "note": 70}),
         "highlight": S("int", note="0-based index of the stage the title names"), "unit": S(max_chars=30)},
        {"title": "Most supplier applications stall at the document stage, not at approval",
         "unit": "Suppliers, 2026",
         "stages": [{"label": "Invited to apply", "value": 240, "note": "All categories"},
                    {"label": "Started the documents", "value": 212, "note": ""},
                    {"label": "Documents complete", "value": 131, "note": "Repeat requests cause most of the drop"},
                    {"label": "Approved", "value": 124, "note": ""},
                    {"label": "First order placed", "value": 118, "note": ""}],
         "highlight": 2, "source": "Supplier register 2026 (placeholder data)"})
def funnel(d: Deck, s, c):
    d.header(s, c)
    st = c["stages"]
    n = len(st)
    top = float(st[0]["value"]) or 1.0
    hi = c.get("highlight")
    gap = 8
    rh = (BODY_H - gap * (n - 1)) / n
    lab_w, max_w = (248, 440) if on_screen(d) else (248, 520)
    cx = X0 + lab_w + max_w / 2 + 8
    if c.get("unit"):
        d.text(s, X1 - 304, BODY_Y0 - 24, 304, 24, c["unit"], size=T_SMALL, color="muted", align="r")
    for i, g in enumerate(st):
        y = BODY_Y0 + i * (rh + gap)
        v = float(g["value"])
        w = max(4, max_w * v / top)      # always to scale: a small stage is a thin bar, never a padded one
        on = hi is not None and i == int(hi)
        d.text(s, X0, y, lab_w, rh, g["label"], size=15, bold=on, anchor="m")
        b = d.box(s, cx - w / 2, y, w, rh, fill="accent" if on else "grey", radius=4 if w >= 16 else 0)
        figure = f"{g['value']:,}" if isinstance(g["value"], (int, float)) else str(g["value"])
        if w >= 28 + 14 * len(figure):
            d.text(s, 0, 0, w, rh, figure, size=20, bold=True, color="FFFFFF" if on else "ink", align="c", anchor="m", shape=b, fit=False)
        else:                            # too narrow to hold its figure: the figure sits beside the bar
            d.text(s, cx + w / 2 + 8, y, 96, rh, figure, size=20, bold=True, color="accent" if on else "ink", anchor="m", fit=False, wrap=False)
        nx = cx + max_w / 2 + 24
        pw = 128 if on_screen(d) else 96   # "of previous" stays on one line at the projected size
        if i:
            prev = float(st[i - 1]["value"]) or 1.0
            d.text(s, nx, y, pw, rh, [[(f"{v / prev:.0%}", {"size": 18, "bold": True, "color": "accent" if on else "ink"})],
                                      [("of previous", {"size": T_BODY, "color": "muted"})]], anchor="m", fit=False, wrap=False)
        if g.get("note"):
            d.text(s, nx + pw + 8, y, X1 - nx - pw - 8, rh, g["note"], size=T_SMALL, color="muted", anchor="m")


# ----------------------------------------------------------------- evidence
@layout("quote_evidence", "Quote beside the evidence", "Evidence",
        "What do people say, and do the numbers agree?",
        "Research or feedback findings: one real quote with attribution, backed by one to three facts.",
        "You have no real quote. Never write one yourself.",
        {"quote": S(required=True, max_chars=220), "attribution": S(required=True, max_chars=70),
         "evidence_heading": S(max_chars=30),
         "evidence": S("list", required=True, min_items=1, max_items=3, fields={"number": 8, "text": 90})},
        {"title": "Suppliers describe onboarding as being asked the same question by five people",
         "quote": "[Placeholder quote. Replace with the supplier's own words from the interview notes.]",
         "attribution": "Supplier, packaging category, interview of 12 Feb (placeholder)",
         "evidence_heading": "The numbers agree",
         "evidence": [{"number": "3.1", "text": "repeat document requests per supplier before the pilot"},
                      {"number": "27", "text": "of 40 suppliers named repeat requests as the main frustration"},
                      {"number": "0.4", "text": "repeat requests per supplier in the pilot"}],
         "source": "Supplier interviews and pilot tracker (placeholder data)"})
def quote_evidence(d: Deck, s, c):
    d.header(s, c)
    qw = 560
    d.box(s, X0, BODY_Y0, qw, BODY_H, fill="tint")
    d.text(s, X0 + 40, BODY_Y0 + 24, 80, 56, "\u201C", size=48, bold=True, color="accent", fit=False)
    d.text(s, X0 + 40, BODY_Y0 + 96, qw - 80, BODY_H - 208, c["quote"], size=24, floor=15)
    d.line(s, X0 + 40, BODY_Y1 - 88, X0 + 120, BODY_Y1 - 88, color="muted", w=1.5)
    d.text(s, X0 + 40, BODY_Y1 - 72, qw - 80, 50, c["attribution"], size=T_BODY, color="muted")
    x = X0 + qw + 32
    w = X1 - x
    cy = d.card(s, x, BODY_Y0, w, BODY_H, mid(c, "evidence_heading", "What the data shows"))
    ev = c["evidence"]
    rh = min(140, (BODY_H - 72) / len(ev))
    for i, e in enumerate(ev):
        y = cy + i * rh
        d.text(s, x + 24, y, 152, rh - 8, mid(e, "number"), size=48, bold=True, color="accent" if i == 0 else "ink", anchor="m", fit=False)
        d.text(s, x + 184, y, w - 208, rh - 8, e["text"], size=16, anchor="m", floor=12)
        if i < len(ev) - 1:
            d.line(s, x + 24, y + rh - 4, x + w - 24, y + rh - 4)


@layout("case_study", "Case study: context, approach, results", "Evidence",
        "Has this worked somewhere, and what did it take?",
        "One real example with its context, the steps taken and quantified results; optional key facts top right.",
        "The example is hypothetical; label it as such or leave it out.",
        {"meta": S("list", max_items=3, fields={"label": 16, "value": 22}),
         "context": S(required=True, max_chars=220), "context_heading": S(max_chars=24),
         "approach": S("strings", required=True, min_items=2, max_items=4, item_chars=70), "approach_heading": S(max_chars=24),
         "results": S("list", required=True, min_items=2, max_items=3, fields={"number": 8, "label": 60}), "results_heading": S(max_chars=24)},
        {"title": "The packaging category reached ten days within the first month of the pilot",
         "meta": [{"label": "Category", "value": "Packaging"}, {"label": "Period", "value": "Jan 2027"}, {"label": "Suppliers", "value": "22"}],
         "context_heading": "Context",
         "context": "Packaging had the longest onboarding of any category at 51 days, and two suppliers withdrew in 2026 while waiting.",
         "approach_heading": "Approach",
         "approach": ["Replaced five requests with one form", "Named one case owner", "Ran finance, quality and legal checks together", "Reviewed open cases every Monday"],
         "results_heading": "Results",
         "results": [{"number": "10", "label": "days median, down from 51"}, {"number": "0", "label": "suppliers withdrew"}, {"number": "22", "label": "suppliers onboarded in the month"}],
         "source": "Pilot tracker, packaging (placeholder data)"})
def case_study(d: Deck, s, c):
    meta = c.get("meta") or []
    d.header(s, {**c, "title": c["title"]})
    y0 = BODY_Y0
    if meta:
        mw = BODY_W
        d.box(s, X0, y0, mw, 56, fill="panel")
        cw = mw / len(meta)
        for i, m in enumerate(meta):
            x = X0 + i * cw
            if i:
                d.line(s, x, y0 + 12, x, y0 + 48)
            d.text(s, x + 24, y0, cw - 40, 56, [[(m["label"] + "   ", {"color": "muted"}), (m["value"], B)]], size=15, anchor="m")
        y0 += 72
    h = BODY_Y1 - y0
    w1, w2 = 330, 400
    cy = d.card(s, X0, y0, w1, h, mid(c, "context_heading", "Context"))
    d.text(s, X0 + 24, cy + 4, w1 - 40, h - 72, c["context"], size=15, floor=12)
    x = X0 + w1 + 24
    cy = d.card(s, x, y0, w2, h, mid(c, "approach_heading", "Approach"))
    ap = c["approach"]
    step = (h - 72) / len(ap)
    for i, a in enumerate(ap):
        yy = cy + 2 + i * step
        d.circle(s, x + 40, yy + (step - 8) / 2, 16, i + 1, fill="panel", color="ink")
        if i < len(ap) - 1:
            d.line(s, x + 40, yy + (step - 8) / 2 + 17, x + 40, yy + step + (step - 8) / 2 - 17)
        d.text(s, x + 64, yy, w2 - 90, step - 8, a, size=15, anchor="m", floor=12)
    x += w2 + 24
    w3 = X1 - x
    cy = d.card(s, x, y0, w3, h, mid(c, "results_heading", "Results"), fill="tint", line=None)
    rs = c["results"]
    step = (h - 72) / len(rs)
    for i, r in enumerate(rs):
        yy = cy + i * step
        d.text(s, x + 24, yy, 112, step - 8, r["number"], size=38, bold=True, color="accent", anchor="m", fit=False)
        d.text(s, x + 136, yy, w3 - 154, step - 8, r["label"], size=15, anchor="m", floor=12)


@layout("image_callouts", "Screenshot or photo with numbered callouts", "Evidence",
        "What does it actually look like?",
        "Showing a real output: a report page, screen, product photo or site picture, with up to four things to notice.",
        "You have no image. The slide marks the space as needed; do not generate a fake screenshot.",
        {"image": S("path", note="PNG or JPG; a marked space is drawn if missing"), "image_need": S(max_chars=70),
         "callouts_heading": S(max_chars=30),
         "callouts": S("list", required=True, min_items=1, max_items=4, fields={"head": 36, "text": 100})},
        {"title": "The weekly review page shows every open case and who holds it",
         "image_need": "screenshot of the weekly open-case review page",
         "callouts_heading": "What to notice",
         "callouts": [{"head": "One row per supplier", "text": "Sorted by days open, longest first."},
                      {"head": "The owner is named", "text": "No case is without a person."},
                      {"head": "Cases over 15 days are marked", "text": "These are discussed first on Monday."}],
         "source": "Pilot review page (placeholder)"})
def image_callouts(d: Deck, s, c):
    d.header(s, c)
    iw = 700
    d.box(s, X0, BODY_Y0, iw, BODY_H, fill="card", line="line")
    d.picture(s, X0 + 16, BODY_Y0 + 16, iw - 24, BODY_H - 24, c.get("image"), need=mid(c, "image_need", "image"))
    x = X0 + iw + 32
    w = X1 - x
    d.text(s, x, BODY_Y0, w, 24, mid(c, "callouts_heading", "What to notice"), size=T_HEAD, bold=True, color="ink")
    cs = c["callouts"]
    top = BODY_Y0 + 40
    gap = 16
    rh = min(140, (BODY_Y1 - top - gap * (len(cs) - 1)) / len(cs))
    for i, k in enumerate(cs):
        y = top + i * (rh + gap)
        d.box(s, x, y, w, rh, fill="panel")
        d.circle(s, x + 32, y + rh / 2, 16, i + 1, fill="card", color="ink", line="line")
        d.text(s, x + 64, y + 8, w - 88, rh - 16, [[(k["head"], {"bold": True, "size": 15})], [(mid(k, "text"), {})]], size=T_BODY, anchor="m", gap=3)


# -------------------------------------------------------------------- close
@layout("next_steps", "The ask with actions, owners and dates", "Close",
        "What do you need from us, and who does what by when?",
        "Closing slide of a decision deck: the ask on the left, three to five actions with owner and date on the right.",
        "Owners or dates are unknown and you would have to invent them; mark them [DATA NEEDED] instead.",
        {"ask_label": S(max_chars=20), "ask": S(required=True, max_chars=170), "ask_detail": S(max_chars=120),
         "actions": S("list", required=True, min_items=2, max_items=5, fields={"action": 80, "owner": 24, "due": 14})},
        {"title": "We ask for approval to extend the pilot to three more categories in May",
         "ask_label": "Decision needed", "ask": "Approve the roll-out to three more categories from 1 May.",
         "ask_detail": "No new budget. Each category names one case owner.",
         "actions": [{"action": "Merge the two legal templates", "owner": "Head of Legal", "due": "15 Apr"},
                     {"action": "Name a case owner in each new category", "owner": "Category heads", "due": "22 Apr"},
                     {"action": "Train the three owners on the form and review", "owner": "Pilot lead", "due": "29 Apr"},
                     {"action": "Report results of the wider pilot", "owner": "Pilot lead", "due": "30 Jun"}],
         "source": "Draft plan (placeholder owners and dates)"})
def next_steps(d: Deck, s, c):
    d.header(s, c)
    lw = 384
    d.box(s, X0, BODY_Y0, lw, BODY_H, fill="accent")
    d.text(s, X0 + 24, BODY_Y0 + 32, lw - 48, 24, mid(c, "ask_label", "Decision needed"), size=T_BODY, color="FFFFFF", bold=True, fit=False)
    # The ask and its detail read as one block, centred in the panel under the label.
    ask_h = min(230, est_lines(c["ask"], lw - 48, 24, True) * 24 * 1.2 / 0.75)
    det_h = (46 + est_lines(c["ask_detail"], lw - 48, 15) * 15 * 1.2 / 0.75) if c.get("ask_detail") else 0
    top = BODY_Y0 + 64 + max(0, (BODY_H - 64 - 40 - ask_h - det_h) / 2)
    d.text(s, X0 + 24, top, lw - 48, ask_h + 8, c["ask"], size=24, color="FFFFFF", bold=True, floor=17)
    if c.get("ask_detail"):
        ay = top + ask_h + 24
        d.line(s, X0 + 24, ay, X0 + 96, ay, color="FFFFFF", w=1.5)
        d.text(s, X0 + 24, ay + 16, lw - 48, BODY_Y1 - ay - 40, c["ask_detail"], size=15, color="FFFFFF", floor=12)
    x = X0 + lw + 32
    w = X1 - x
    acts = c["actions"]
    # An owner or a date still to be named is written "[DATA NEEDED: owner]". It is a gap to fill, not
    # content, so it is set small enough to stay on one line and never takes room from the action.
    open_item = lambda v: str(v).lstrip().startswith("[")   # noqa: E731
    ow, dw = (200 if d.mode == "present" else 168), 128   # the date column holds "31 Mar 2027" on one line
    if any(open_item(mid(a, "due")) for a in acts):
        dw = 144
    osize = {id(a): d.one_line_size(mid(a, "owner"), ow, (15 if d.mode == "present" else T_BODY + 1, T_BODY, T_CAPTION)) if open_item(mid(a, "owner"))
             else (15 if d.mode == "present" else T_BODY + 1) for a in acts}
    dsize = {id(a): d.one_line_size(mid(a, "due"), dw, (15, T_BODY, T_CAPTION), bold=True) for a in acts}
    # Every open item on the slide is set at one size, the smallest any of them needs, in a column it
    # does not run out of: two sizes of "[DATA NEEDED]" side by side read as two kinds of thing.
    opens = [osize[id(a)] for a in acts if open_item(mid(a, "owner"))] + [dsize[id(a)] for a in acts if open_item(mid(a, "due"))]
    if opens:
        one = min(min(opens), T_BODY)
        for a in acts:
            if open_item(mid(a, "owner")):
                osize[id(a)] = one
            if open_item(mid(a, "due")):
                dsize[id(a)] = one
    d.text(s, x + 64, BODY_Y0, 304, 24, "Action", size=T_SMALL, color="muted", bold=True)
    d.text(s, X1 - ow - dw - 16, BODY_Y0, ow, 24, "Owner", size=T_SMALL, color="muted", bold=True)
    d.text(s, X1 - dw - 16, BODY_Y0, dw, 24, "By", size=T_SMALL, color="muted", bold=True, align="r")
    top = BODY_Y0 + 32
    gap = 16
    rh = min(160, (BODY_Y1 - top - gap * (len(acts) - 1)) / len(acts))  # with 3+ rows the last ends level with the ask panel
    for i, a in enumerate(acts):
        y = top + i * (rh + gap)
        d.box(s, x, y, w, rh, fill="card", line="line")
        d.circle(s, x + 32, y + rh / 2, 15, i + 1, fill="panel", color="ink")
        d.text(s, x + 64, y + 6, w - ow - dw - 96, rh - 12, a["action"], size=15, bold=True, anchor="m", floor=12)
        gap_o, gap_d = open_item(mid(a, "owner")), open_item(mid(a, "due"))
        d.text(s, X1 - ow - dw - 16, y + 6, ow, rh - 12, mid(a, "owner"), size=osize[id(a)], floor=T_CAPTION if gap_o else T_BODY, anchor="m",
               color="muted" if gap_o else "ink", wrap=not gap_o)
        d.text(s, X1 - dw - 16, y + 6, dw, rh - 12, mid(a, "due"), size=dsize[id(a)], bold=not gap_d, color="muted" if gap_d else "ink", align="r",
               anchor="m", wrap=False, floor=T_CAPTION)


@layout("risk_pairs", "Risks paired with what we do about them", "Close",
        "What could go wrong, and what is the plan for each?",
        "Two to four named risks, each with a level and one mitigation.",
        "Many risks scored on likelihood and impact (use matrix_2x2 or rag_matrix in build_deck.py).",
        {"left_heading": S(max_chars=20), "right_heading": S(max_chars=28),
         "risks": S("list", required=True, min_items=2, max_items=4, fields={"risk": 90, "level": 8, "mitigation": 110})},
        {"title": "Three risks could slow the roll-out, and each has an owner and a response",
         "left_heading": "Risk", "right_heading": "What we do about it",
         "risks": [{"risk": "Case owners are pulled back to other work", "level": "High", "mitigation": "Category heads confirm 30% of the owner's time before the start."},
                   {"risk": "Legal templates are not merged in time", "level": "Medium", "mitigation": "Start the three categories on the older template and switch in June."},
                   {"risk": "Suppliers skip the form and email as before", "level": "Low", "mitigation": "Teams reply with the form link and do not process emailed documents."}],
         "source": "Roll-out risk review (placeholder)"})
def risk_pairs(d: Deck, s, c):
    d.header(s, c)
    rs = c["risks"]
    lw = 500
    rx = X0 + lw + 72
    gap = 16
    rh = min(150, (BODY_Y1 - BODY_Y0 - 32 - gap * (len(rs) - 1)) / len(rs))
    # Two or three risks do not fill the slide: the pairs keep their height and start under the title.
    y0 = BODY_Y0
    d.text(s, X0, y0, lw, 24, mid(c, "left_heading", "Risk"), size=T_SMALL, color="muted", bold=True)
    d.text(s, rx, y0, 400, 24, mid(c, "right_heading", "What we do about it"), size=T_SMALL, color="muted", bold=True)
    top = y0 + 32
    lvl = {"high": "alert", "medium": "amber", "low": "muted"}
    for i, r in enumerate(rs):
        y = top + i * (rh + gap)
        d.box(s, X0, y, lw, rh, fill="panel")
        level = mid(r, "level")
        d.text(s, X0 + 24, y + 8, lw - 48 - (110 if level else 0), rh - 16, r["risk"], size=16, bold=True, anchor="m", floor=13)
        if level:
            col = lvl.get(level.lower(), "muted")
            high = level.lower() == "high"  # only the high risk is filled, so it is found first
            d.pill(s, X0 + lw - 112, y + rh / 2 - 12, level, fill=col if high else "card", color="FFFFFF" if high else col,
                   line=None if high else col, w=88)
        d.arrow(s, X0 + lw + 8, y + rh / 2, rx - 8, y + rh / 2, color="muted", w=1.5)
        d.tbox(s, rx, y, X1 - rx, rh, r["mitigation"], size=15, pad=22)


@layout("four_box", "Four-box grid", "Comparison",
        "How does this split into four parts?",
        "SWOT, start/stop/continue/change, or any framework with four named boxes of two to four points each.",
        "Items are placed by score on two axes (use matrix_2x2 in build_deck.py).",
        {"boxes": S("list", required=True, min_items=4, max_items=4, fields={"heading": 30, "emphasis": None}, sub={"points": (4, 76)})},
        {"title": "The pilot's strengths are structural; its weaknesses are fixable before roll-out",
         "boxes": [{"heading": "Strengths", "points": ["One form removes repeat requests", "A named owner for every case", "Works with today's system"], "emphasis": True},
                   {"heading": "Weaknesses", "points": ["Two legal templates still in use", "Upload to the ERP is manual", "Case owners give 30% of their time"]},
                   {"heading": "Opportunities", "points": ["Six more categories can adopt it", "Same form can serve contract renewals", "Finance wants the same data"]},
                   {"heading": "Threats", "points": ["Owners pulled back to other work", "Suppliers revert to email", "The portal arrives late"]}],
         "source": "Pilot review workshop (placeholder)"})
def four_box(d: Deck, s, c):
    d.header(s, c)
    gap = 16
    w, h = (BODY_W - gap) / 2, (BODY_H - gap) / 2
    for i, b in enumerate(c["boxes"]):
        x, y = X0 + (i % 2) * (w + gap), BODY_Y0 + (i // 2) * (h + gap)
        on = bool(b.get("emphasis"))
        d.box(s, x, y, w, h, fill="tint" if on else "card", line="accent" if on else "line")
        d.pill(s, x + 24, y + 16, b["heading"], fill="accent" if on else "panel", color="FFFFFF" if on else "ink", size=T_SMALL)
        d.bullets(s, x + 24, y + 56, w - 48, h - 72, b.get("points") or [], size="auto")


def table_cells(row: dict, n: int) -> list:
    """A table row's cells. A row written with its first cell under "name" (as compare_rows has it)
    is read the same way, so the other cells do not move one column to the left."""
    cells = list(row.get("cells") or [])
    name = row.get("name") or row.get("label")
    return [name] + cells if name and len(cells) == n - 1 else cells


@layout("plain_table", "Plain table: rows and columns of words", "Comparison",
        "Who does what, who pays what, or what applies where, read row by row?",
        "Facts that are a grid by nature: two to five columns and up to seven rows of short text, such as who pays for what and how. "
        "One column or one row may be marked as the one the title is about.",
        "The cells are numbers to compare (use a chart or heat_table), a status per workstream (use rag_matrix), or exactly a before and an after (use before_after).",
        {"columns": S("strings", required=True, min_items=2, max_items=5, item_chars=28),
         "rows": S("list", required=True, min_items=1, max_items=7, fields={}, sub={"cells": (5, 70)}),
         "emphasis": S("int", note="1-based number of the column the title is about; it is set bold on a tinted band"),
         "highlight": S("int", note="1-based number of the row the title is about"),
         "highlight_reason": S(max_chars=40, note="Required with a highlight: why this row is marked, in a few words drawn on the marked row (\"Decision needed today\")")},
        {"title": "The team that asks for a change pays to build it, and all teams share the running cost",
         "columns": ["Cost", "Who pays", "How it is charged"], "emphasis": 2,
         "rows": [{"cells": ["Shared platform", "Central budget", "One yearly amount, set in the plan"]},
                  {"cells": ["Finding and testing ideas", "Central budget", "A fixed pot, capped per idea"]},
                  {"cells": ["Building a change", "The team that asks", "A one-time charge when the case is approved"]},
                  {"cells": ["Running it", "The teams that use it", "By measured use, split by share"]}],
         "source": "Draft funding rule (placeholder)"})
def plain_table(d: Deck, s, c):
    d.header(s, c)
    cols, rows = c["columns"], c["rows"]
    n = len(cols)
    cells = [table_cells(r, n) + [""] * n for r in rows]
    # The first column names the row and is narrower; the others share the rest by how much they hold.
    weight = [max([len(str(cols[j]))] + [len(str(r[j])) for r in cells]) for j in range(n)]
    weight = [min(max(wt, 14), 46) for wt in weight]
    gap = 16
    total = BODY_W - gap * (n - 1)
    widths = [total * wt / sum(weight) for wt in weight]
    xs = [X0 + sum(widths[:j]) + gap * j for j in range(n)]
    head_h = 40
    top = BODY_Y0 + head_h + 8
    # Rows share the body height, up to a height that still reads as a table and not as empty boxes.
    rh = min((BODY_Y1 - top) / len(rows), 136 if on_screen(d) else 128)   # four rows or more reach the foot of the slide
    foot = top + rh * len(rows)
    em = c.get("emphasis") - 1 if isinstance(c.get("emphasis"), int) and 1 <= c.get("emphasis") <= n else None
    hi = c.get("highlight") - 1 if isinstance(c.get("highlight"), int) and 1 <= c.get("highlight") <= len(rows) else None
    if em is not None:
        d.box(s, xs[em] - 8, BODY_Y0, widths[em] + 16, foot - BODY_Y0, fill="tint")
    if hi is not None:
        d.box(s, X0 - 8, top + hi * rh + 4, BODY_W + 16, rh - 8, fill="tint")
    for j, name in enumerate(cols):
        d.text(s, xs[j] + (8 if j else 0), BODY_Y0, widths[j] - 16, head_h, name, size=T_BODY, bold=True,
               color="accent" if j == em else "muted", anchor="m")
    d.line(s, X0, top - 4, X1, top - 4, color="ink", w=1)
    for i, r in enumerate(cells):
        y = top + i * rh
        if i:
            d.line(s, X0, y, X1, y)
        for j in range(n):
            strong = j == 0 or j == em or i == hi
            tag = 18 if i == hi and mid(c, "highlight_reason") else 0
            d.text(s, xs[j] + (8 if j else 0), y + 8 + tag, widths[j] - 16, rh - 16 - tag, str(r[j]), size=T_HEAD, bold=strong, anchor="m")
    if hi is not None:
        d.row_tag(s, X1, top + hi * rh + 4, mid(c, "highlight_reason"))
    d.line(s, X0, foot, X1, foot)
    if cols[1:2] != ["Assumed figure"]:   # the builder's own list of assumed figures is as long as it is
        _empty_below(d, foot, "Add the rows that are missing, or use option_cards or before_after if the content is not a grid.")
