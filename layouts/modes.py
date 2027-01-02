"""Two versions of every deck from one spec.

  read     The pre-read: sent as an attachment and read alone, at the reader's
           own pace.
  present  The presentation: shown on a screen while someone talks. By default
           it is the pre-read slide for slide: the same layout, the same
           structure and the same content, set in larger type (12, 14, 18 and
           24 pt where the pre-read uses 10, 12.5, 15 and 24). Nothing is
           dropped, so the two decks cannot drift apart.

A slide moves to a simpler screen composition (fewer items, short phrases, one
of the stage layouts) only when it is too dense to follow in a room, or when
its author asks for that with "present": {"simple": true}. The build says so
each time, and whatever leaves the slide goes into the speaker notes.

A slide may carry a "present" block with other wording for the screen. See
references/two-versions.md.
"""
from __future__ import annotations

import copy
import math
import re

import kit
from kit import Deck
from pptx.util import Pt

MODES = ("read", "present")

# ---- type on a projected slide --------------------------------------------
# Reading sizes map to four projected sizes: 14 (source line, small labels), 18 (body),
# 20 (headings) and 28 (title). They are the sizes of a slide read from the back of a room.
# The pre-read's words do not fit at these sizes, so the presentation keeps each slide's
# picture and cuts the words inside it (to_present). Change the sizes and the title length
# here; nothing else depends on the numbers.
P_CAPTION, P_BODY, P_HEAD, P_TITLE = 14, 18, 20, 28
PRESENT_SIZES = (P_CAPTION, P_BODY, P_HEAD, P_TITLE, 36, 48, 72, 96)
SCREEN_TITLE_CHARS = 54   # a title this long stays on one line at P_TITLE
DENSE_WORDS = 150   # body words above which a slide kept whole is too dense to follow while someone talks


def up(size: float) -> int:
    """The projected size for a reading size."""
    if size <= 11:
        return P_CAPTION
    if size <= 14:
        return P_BODY
    if size <= 20:
        return P_HEAD
    if size <= 28:
        return P_TITLE
    return min((v for v in PRESENT_SIZES if v >= 36), key=lambda v: abs(v - size))


def _present_snap(size: float) -> int:
    return min(PRESENT_SIZES, key=lambda v: (abs(v - size), v))


class PresentDeck(Deck):
    """Draws the same layouts with projected type sizes. Layout code is
    unchanged: every size a layout asks for is mapped on the way in."""

    mode = "present"
    big_type = True    # layouts may draw a roomier arrangement for the larger type
    title_pt = P_TITLE

    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        self._mapped = 0

    def _run(self, fn, *a, **kw):
        self._mapped += 1
        old = kit.snap
        kit.snap = _present_snap
        try:
            return fn(*a, **kw)
        finally:
            kit.snap = old
            self._mapped -= 1

    def text(self, s, x, y, w, h, paras, size=kit.T_BODY, **kw):
        if self._mapped:
            kw["floor"] = max(kw.get("floor") or 0, self._floor(size))
            return super().text(s, x, y, w, h, paras, size=size, **kw)
        paras = [[(t, {**o, "size": up(o["size"])} if "size" in o else o) for t, o in p] for p in kit.clean_paras(paras)]
        big = up(size)
        # Text may shrink one step, never under the smallest size of its kind.
        # ...or down to the projected size of the floor the layout itself allows, if that is lower.
        kw["floor"] = min(self._floor(big), up(kw["floor"])) if kw.get("floor") else self._floor(big)
        text_of = lambda p: "".join(t for t, _ in p)  # noqa: E731
        one_line = len(paras) == 1 and kit.est_lines(text_of(paras[0]), w - 2 * kw.get("pad", 0), big, kw.get("bold", False)) == 1
        before = len(self.warnings)
        out = self._run(super().text, s, x, y, w, h, paras, size=big, **kw)
        if one_line:
            # A one-line label in larger type may stand a few pixels taller than
            # its box. It still reads on one line, so it is not an overflow.
            del self.warnings[before:]
        return out

    @staticmethod
    def _floor(big):
        # Text may shrink one step, never under the smallest size of its kind.
        return P_CAPTION if big <= P_BODY else (P_BODY if big <= P_HEAD else big)

    def bullets(self, s, x, y, w, h, items, size=kit.T_BODY, color="ink", spread=1.0, step=None):
        return self._run(super().bullets, s, x, y, w, h, items, size=P_BODY if size == "auto" else up(size), color=color, spread=spread, step=step)

    @staticmethod
    def bullets_step(lists, w, size=kit.T_BODY) -> float:
        return Deck.bullets_step(lists, w, up(size))

    @staticmethod
    def bullets_need(items, w, size=kit.T_BODY) -> float:
        return Deck.bullets_need(items, w, up(size))

    def shown(self, size: float) -> float:
        return up(size)

    def pill_w(self, label, least=64, size=kit.T_CAPTION):
        # Measured at the size the pill is drawn at, so a layout that reserves room for it reserves enough.
        return super().pill_w(label, least, P_CAPTION)

    def pill(self, s, x, y, label, fill="accent", color="FFFFFF", h=26, size=kit.T_CAPTION + 1, w=None, **kw):
        if w:   # a width chosen for the reading size is too narrow for projected type
            w = max(w, self.pill_w(label, size=P_CAPTION))
        return self._run(super().pill, s, x, y, label, fill=fill, color=color, h=h, size=P_CAPTION, w=w, **kw)

    def circle(self, s, cx, cy, r, label="", fill="accent", color="FFFFFF", size=kit.T_SMALL, line=None):
        size = P_BODY if r >= 15 else P_CAPTION
        return self._run(super().circle, s, cx, cy, r, label, fill=fill, color=color, size=size, line=line)

    def chevron(self, s, x, y, w, h, label, fill="accent", color="FFFFFF", first=False, size=kit.T_HEAD, overlap=0):
        sh = self._run(super().chevron, s, x, y, w, h, label, fill=fill, color=color, first=first,
                       size=up(size), overlap=overlap)
        return sh

    def bar_chart(self, *a, **kw):
        ch = super().bar_chart(*a, **kw)
        ch.font.size = Pt(P_BODY)
        ch.plots[0].data_labels.font.size = Pt(P_BODY)
        return ch


# ---- what a projected slide holds ------------------------------------------
SHORT = 0.55      # share of the reading length a projected text may keep
# Fields that are already a word or a number keep their reading length.
KEEP = {"head", "name", "label", "heading", "value", "number", "unit", "owner", "date", "when", "level", "tag", "part",
        "x", "y", "size", "low", "high", "base"}
# Slots that never appear on a projected slide: the presenter says them.
DROP = ("lead", "note")

# What each layout's projected version holds, where the general rule (about half
# the characters, three quarters of the items) is not right for it. A cap of 0
# removes a field from the slide: the presenter says it, and it is kept in the
# speaker notes. Layouts with a composition of their own for the screen are in STAGE below.
PRESENT: dict[str, dict] = {
    "cover_split": {"subtitle": {"max_chars": 80}, "meta": {"max_chars": 60}, "steps": {"fields": {"text": 44}}},
    "scr_summary": {"columns": {"fields": {"headline": 50}, "sub": {"points": (3, 44)}}},
    "three_pillars": {"pillars": {"max_items": 3, "fields": {"text": 70, "proof_label": 24}}},
    "numbered_takeaways": {"points": {"max_items": 4, "fields": {"headline": 56, "detail": 0, "number_label": 16}}},
    "big_number": {"context": {"drop": True}, "working": {"max_items": 4, "fields": {"label": 30, "note": 0}}},
    "kpi_dashboard": {"tiles": {"max_items": 3, "fields": {"label": 20, "delta": 16}}, "panels": {"sub": {"points": (2, 44)}}},
    "chart_callout": {"categories": {"max_items": 6, "item_chars": 18}, "insights": {"max_items": 1, "fields": {"head": 30, "text": 70}}},
    "plain_table": {"columns": {"item_chars": 22}, "rows": {"max_items": 5, "sub": {"cells": (5, 44)}}},
    "separate_or_joined": {"left": {"fields": {"name": 30, "verdict": 44, "centre": 20}}, "right": {"fields": {"name": 30, "verdict": 44, "centre": 20}},
                           "left_points": {"max_items": 2, "item_chars": 34}, "right_points": {"max_items": 2, "item_chars": 34}},
    "before_after": {"rows": {"max_items": 5, "fields": {"aspect": 16, "left": 40, "right": 40}}},
    "option_cards": {"options": {"max_items": 3, "fields": {"name": 20, "summary": 0, "verdict": 36},
                                 "sub": {"points": (3, 40), "pros": (2, 26), "cons": (2, 26)}}},
    "chevron_flow": {"steps": {"max_items": 5, "fields": {"name": 14, "number_label": 14}, "sub": {"details": (2, 30)}},
                     "branch": {"drop": True}},
    "cause_chain": {"key_effect": {"max_chars": 50}, "chain": {"fields": {"cause": 50, "fact": 0}, "sub": {"effects": (1, 44)}}},
    "roadmap": {"phases": {"max_items": 4, "fields": {"name": 16, "dates": 14}, "sub": {"items": (2, 30)}},
                "milestones": {"max_items": 4, "fields": {"label": 24}}},
    "funnel": {"stages": {"max_items": 5, "fields": {"label": 22, "note": 40}}},
    "quote_evidence": {"quote": {"max_chars": 130}, "attribution": {"max_chars": 36},
                       "evidence": {"max_items": 2, "fields": {"text": 50}}},
    "case_study": {"context": {"max_chars": 120}, "approach": {"max_items": 3, "item_chars": 40},
                   "results": {"fields": {"label": 34}}},
    "image_callouts": {"callouts": {"max_items": 3, "fields": {"head": 30, "text": 0}}},
    "next_steps": {"ask": {"max_chars": 90}, "ask_detail": {"max_chars": 60}, "actions": {"max_items": 4, "fields": {"action": 44, "owner": 22, "due": 14}}},
    "risk_pairs": {"risks": {"max_items": 3, "fields": {"risk": 50, "mitigation": 60}}},
    "four_box": {"boxes": {"sub": {"points": (2, 40)}}},
    "tornado": {"drivers": {"max_items": 6, "fields": {"name": 24, "range": 0}}, "base_label": {"max_chars": 40}},
    "scatter_bubble": {"points": {"max_items": 8}, "insights": {"max_items": 1, "fields": {"head": 30, "text": 70}},
                       "x_label": {"max_chars": 40}, "y_label": {"max_chars": 40}},
    "marimekko": {"segments": {"max_items": 5, "item_chars": 14}, "columns": {"max_items": 5}, "total_label": {"max_chars": 40}},
    "share_bars": {"segments": {"max_items": 4, "item_chars": 14}, "rows": {"max_items": 4}},
    "heat_table": {"columns": {"max_items": 6, "item_chars": 12}, "rows": {"max_items": 6}, "scale_note": {"max_chars": 60}},
    "text_points": {"points": {"max_items": 4, "fields": {"head": 70, "text": 0}}},
    "pros_cons": {"pros": {"max_items": 3, "item_chars": 50}, "cons": {"max_items": 3, "item_chars": 50}, "verdict": {"max_chars": 70}},
    "issue_tree": {"question": {"max_chars": 60}, "branches": {"max_items": 4, "fields": {"head": 36}, "sub": {"leaves": (2, 40)}}},
    "cycle_loop": {"steps": {"max_items": 5, "fields": {"text": 0}}, "centre": {"max_chars": 30}},
    "maturity_stairs": {"levels": {"fields": {"text": 44}}},
    "pyramid": {"levels": {"fields": {"text": 60}}},
    "quote_wall": {"quotes": {"max_items": 3, "fields": {"quote": 100, "who": 26}}},
    "column_line": {"categories": {"max_items": 12, "item_chars": 10}},
    "histogram": {"insight": {"drop": True}, "bins": {"max_items": 12, "fields": {"label": 10}}, "x_label": {"max_chars": 40}},
    "range_bars": {"rows": {"max_items": 5, "fields": {"name": 26, "note": 0}}, "marker_label": {"max_chars": 30}},
    "flow_bands": {"flows": {"max_items": 9, "fields": {"from": 18, "to": 18}}},
    "venn": {"circles": {"max_items": 3, "fields": {"text": 0}}, "overlap": {"max_chars": 14}, "overlap_head": {"max_chars": 44},
             "overlap_text": {"max_chars": 100}},
    "tile_map": {"tiles": {"max_items": 40}, "scale_note": {"max_chars": 60}, "insights": {"max_items": 1, "fields": {"head": 30, "text": 70}}},
    "team": {"members": {"max_items": 4, "fields": {"role": 30}, "sub": {"points": (1, 40)}}},
    "org_chart": {"top": {"fields": {"role": 40}}, "reports": {"max_items": 4, "fields": {"name": 18, "role": 22}, "sub": {"team": (3, 22)}}},
    "hub_spoke": {"centre": {"max_chars": 40}, "parts": {"max_items": 6, "fields": {"text": 50}}},
    "journey_map": {"stages": {"max_items": 5, "fields": {"name": 14, "what": 40, "feel": 0}},
                    "touchpoints": {"max_items": 12, "fields": {"label": 20}}},
    "waffle": {"groups": {"max_items": 3, "fields": {"label": 44, "note": 0}}},
    "nine_box": {"reading": {"drop": True}, "items": {"max_items": 9}, "x_levels": {"item_chars": 10}, "y_levels": {"item_chars": 10}},
    "strategy_house": {"goal": {"max_chars": 60}, "base": {"drop": True}, "base_name": {"max_chars": 28},
                       "pillars": {"max_items": 4, "sub": {"points": (2, 44)}}},
    "stream_flow": {"stages": {"max_items": 4, "fields": {"note": 40}}, "gates": {"max_items": 3, "fields": {"name": 18, "drop": 14}},
                    "outlets": {"max_items": 4, "fields": {"label": 22, "note": 0}}},
    "rising_bars_ask": {"bars": {"max_items": 4, "fields": {"label": 26, "note": 0, "group": 20}}, "ask": {"max_chars": 70}, "gap_label": {"max_chars": 12},
                        "points": {"max_items": 2, "item_chars": 60}},
    "who_serves_whom": {"options": {"max_items": 3, "fields": {"name": 22, "caption": 50}, "sub": {"providers": (2, 10), "pros": (2, 30), "cons": (1, 30)}}},
    "roles_along_flow": {"stages": {"max_items": 6, "item_chars": 10}, "lanes": {"max_items": 4, "fields": {"name": 24, "role": 0}},
                         "acts": {"max_items": 24, "fields": {"text": 26}}, "outputs": {"max_items": 6, "item_chars": 14},
                         "meeting": {"fields": {"name": 26, "sub": 50}}, "agenda": {"max_items": 3, "fields": {"head": 24, "text": 0}}},
    "whole_and_part": {"total": {"fields": {"figure": 30, "sub": 30}}, "kept": {"fields": {"label": 34}}, "out_text": {"max_chars": 80},
                       "parts": {"max_items": 5, "fields": {"figure": 22, "label": 20, "sub": 24}}},
    "funnel_and_forecast": {"stages": {"max_items": 4, "fields": {"figure": 14, "label": 26, "sub": 0}},
                            "next": {"fields": {"heading": 16, "lead": 44, "figure": 10, "working": 90}}, "strip_heading": {"max_chars": 66},
                            "steps": {"max_items": 5, "fields": {"label": 14, "figure": 10, "sub": 0}}},
    "composed": {"arrangement": {"max_chars": 14}},
    "gantt": {"rows": {"max_items": 10, "fields": {"name": 28, "group": 12, "label": 0}}, "periods": {"max_items": 4}, "unit_labels": {"max_items": 24, "item_chars": 6}},
    "summary_panel": {"points": {"max_items": 4, "fields": {"figure": 10, "figure_label": 22, "head": 40, "text": 80}}, "ask": {"max_chars": 100}},
    "projects_by_stage": {"groups": {"max_items": 5, "fields": {"name": 40, "total": 34}}},
    "coverage_marks": {"groups": {"max_items": 6, "fields": {"name": 22, "note": 40}}},
    "progress_to_total": {"items": {"max_items": 6, "fields": {"name": 24, "figure": 24, "note": 0}}},
    "ranked_bars_long": {"items": {"max_items": 30, "fields": {"name": 18, "figure": 10}}},
    "compare_rows": {"reader_asks": {"max_chars": 90}, "stage_basis": {"max_chars": 110}, "columns": {"max_items": 3, "item_chars": 20}, "stages": {"item_chars": 14},
                     "rows": {"max_items": 5, "fields": {"name": 22, "sub": 0}, "sub": {"cells": (3, 34)}}},
    "value_chain": {"support": {"fields": {"text": 0}}, "primary": {"max_items": 5, "fields": {"figure": 10, "text": 0}}},
    # Both values of every measure stay: a pair with one side missing compares nothing.
    "two_options": {"options": {"max_items": 2, "fields": {"name": 24, "note": 40}}, "decides": {"max_chars": 90},
                    "measures": {"max_items": 5, "fields": {"name": 24}, "sub": {"values": (2, 30)}}},
}


# Layouts drawn for both sizes: they hold the same words on screen and leave out their own detail lines there.
SAME_ON_SCREEN = {"speed_control", "idea_grid", "who_pays", "hub_cadence", "flow_focus"}


def present_slots(entry: dict) -> dict:
    """The capacity of a layout's projected version, derived from its reading capacity."""
    out = {}
    rules = PRESENT.get(entry["id"], {})
    if entry.get("family") == "Presentation" or entry["id"] in SAME_ON_SCREEN:   # its capacity is already the projected one
        return {k: copy.deepcopy(v) for k, v in entry["slots"].items() if k not in DROP}
    for name, slot in entry["slots"].items():
        screen = slot.get("screen")       # what a layout itself says this field holds on screen; nothing is scaled then
        own = rules.get(name) or (screen if isinstance(screen, dict) else {})
        if name in DROP or own.get("drop"):
            continue
        s = copy.deepcopy(slot)
        if name == "source":      # the source line is never shortened: it may carry what the figures rest on
            out[name] = s
            continue
        s.pop("screen", None)
        if screen is not None:    # the author's own limits: the pre-read's, with the ones written for the screen in their place
            for k, v in own.items():
                s[k] = {**s[k], **v} if isinstance(v, dict) and isinstance(s.get(k), dict) else v
            if s.get("max_items") and s.get("min_items"):
                s["min_items"] = min(s["min_items"], s["max_items"])
            out[name] = s
            continue
        if s["type"] == "text" and s.get("max_chars") and s.get("setting"):
            pass      # a setting ("first", "last") is a keyword, not wording for the screen: its room is not cut
        elif s["type"] == "text" and s.get("max_chars"):
            s["max_chars"] = 90 if name == "title" else (s["max_chars"] if name in KEEP or name.endswith(("_heading", "_label"))
                                                         else math.ceil(s["max_chars"] * SHORT))
        if s.get("item_chars"):
            s["item_chars"] = math.ceil(s["item_chars"] * SHORT)
        if s.get("fields"):
            s["fields"] = {k: (v if k in KEEP or not v else math.ceil(v * SHORT)) for k, v in s["fields"].items()}
        if s.get("max_items"):
            s["max_items"] = max(math.ceil(s["max_items"] * 0.75), s.get("min_items") or 1)
        if s.get("sub"):
            s["sub"] = {k: (max(1, mx // 2), math.ceil(cap * SHORT)) for k, (mx, cap) in s["sub"].items()}
        for k, v in own.items():
            if isinstance(v, dict) and isinstance(s.get(k), dict):
                s[k].update(v)
            else:
                s[k] = v
        if s.get("max_items") and s.get("min_items"):
            s["min_items"] = min(s["min_items"], s["max_items"])
        out[name] = s
    return out


def first_sentence(text: str, cap: int) -> str:
    """Shorten by whole sentences only, so the meaning is never cut mid-thought."""
    text = str(text)
    if not cap or len(text) <= cap:
        return text
    parts = re.split(r"(?<=[.!?])\s+", text)
    return parts[0].rstrip(".") if len(parts) > 1 and len(parts[0]) <= cap + 1 else text


# Layouts whose main list is a set of independent rows: when the screen holds
# fewer than the pre-read, the rest continue on a second slide.
SPLIT = {"chevron_flow": "steps", "roadmap": "phases", "before_after": "rows", "risk_pairs": "risks", "quote_wall": "quotes", "team": "members",
         "waffle": "groups", "range_bars": "rows", "plain_table": "rows", "compare_rows": "rows"}


def _chunks(items: list, cap: int, lo: int) -> list[list] | None:
    """Split a list into the fewest even parts of at most `cap` items, each with at least `lo`."""
    k = math.ceil(len(items) / cap)
    size = math.ceil(len(items) / k)
    parts = [items[i:i + size] for i in range(0, len(items), size)]
    if len(parts[-1]) < lo and len(parts) > 1:       # even out the last two parts
        both = parts[-2] + parts[-1]
        half = math.ceil(len(both) / 2)
        parts[-2:] = [both[:half], both[half:]]
    return parts if all(lo <= len(x) <= cap for x in parts) else None


# Commentary beside an exhibit: the screen keeps the first and the presenter says the rest,
# which is the documented rule (two-versions.md), so it is not reported.
TALK = {"insights", "evidence", "approach", "milestones"}


def _cut_notes(c: dict, slots: dict, explicit) -> list[str]:
    """Name every list of content the screen limit would shorten, so nothing leaves the slide unnoticed."""
    out = []
    for name, slot in slots.items():
        val, cap = c.get(name), slot.get("max_items")
        if name in explicit or name in TALK or not cap:
            continue
        items = val.get("items") if isinstance(val, dict) else val
        if isinstance(items, list) and len(items) > cap:
            out.append(f"({c['layout']}) {name}: the presentation slide shows the first {cap} of {len(items)}; the other "
                       f"{len(items) - cap} are only in the speaker notes. Split the slide, or choose what the screen shows in a \"present\" block.")
    return out


def body_words(c: dict) -> int:
    return sum(len(v.split()) for _, v in _leaves({k: x for k, x in c.items() if k not in ("title", "source", "present", "layout", "type")}))


def simple_asked(slide: dict) -> bool:
    over = slide.get("present")
    return isinstance(over, list) or (isinstance(over, dict) and (over.get("simple") is True or "layout" in over))


def keep_slide(slide: dict, messages: list[str] | None = None, simple: bool = False) -> list[dict] | None:
    """The default presentation slide: the pre-read slide itself, whole. A "present" block may
    replace wording. Returns None when the slide must take the simpler screen composition:
    its author asked for it, the deck asks for it everywhere, or it is too dense for a room."""
    if simple or simple_asked(slide):
        return None
    over = slide.get("present") or {}
    c = {**{k: v for k, v in slide.items() if k != "present"}, **{k: v for k, v in over.items() if k != "simple"}}
    n = body_words(c)
    if n > DENSE_WORDS and over.get("simple") is not False:
        if messages is not None:
            messages.append(f"({slide.get('layout') or slide.get('type')}) {n} words is too dense to follow on a screen (limit {DENSE_WORDS}), so the "
                            "presentation shows a simpler screen layout and the rest is in the speaker notes. To keep the "
                            "pre-read layout on screen, trim the wording, split the slide, or set \"present\": {\"simple\": false}.")
        return None
    return [{k: v for k, v in c.items() if v not in (None, "", [])}]


def to_present(slide: dict, entry: dict, messages: list[str] | None = None, simple: bool = False) -> list[dict]:
    """The presentation slide (or slides) for one pre-read slide: the same slide by default,
    the simpler screen composition when asked for or when the slide is too dense."""
    asked = simple or simple_asked(slide)
    if isinstance(slide.get("present"), dict):
        slide = {**slide, "present": {k: v for k, v in slide["present"].items() if k != "simple"}}
    # The default keeps the picture and cuts the words inside it: the same layout, the lead and
    # the secondary lines in the speaker notes, each cell one short phrase.
    return to_simple(slide, entry, messages, stage=asked, deck_wide=simple)


def to_simple(slide: dict, entry: dict, messages: list[str] | None = None, stage: bool = True, deck_wide: bool = False) -> list[dict]:
    """The simpler screen composition (one slide or more) for one pre-read slide.

    "present" in the slide is the author's own wording for the screen: a dict of
    fields that replace the reading ones, or a list of such dicts to split one
    dense reading slide into several projected ones. It may name another
    "layout". Without it, the rule is: drop the lead and the note, keep the
    first items up to the projected limit, drop the fields the presenter says
    aloud, and keep only the first sentence of a long text."""
    from library import REGISTRY
    over = slide.get("present")
    base = {k: v for k, v in slide.items() if k != "present"}
    made = []
    for o in (over if isinstance(over, list) else [over or {}]):
        c = {**base, **{k: v for k, v in o.items() if k != "layout"}}
        if "layout" in o:                      # the author chose the composition
            c["layout"] = o["layout"]
            parts = [c]
        elif stage and c["layout"] in STAGE:   # the simpler composition, when the author or the deck asks for it
            parts = STAGE[c["layout"]](c)
            _parts(parts)
        else:
            parts = [c]
            key = SPLIT.get(c["layout"])
            if key and key not in o and isinstance(c.get(key), list):
                slot = present_slots(entry)[key]
                cap, lo = slot.get("max_items"), slot.get("min_items") or 1
                rows = _chunks(c[key], cap, lo) if cap and len(c[key]) > cap else None
                if rows:
                    parts = [{**c, key: part} for part in rows]
                    _parts(parts)
                    if messages is not None:
                        messages.append(f"({c['layout']}) {key}: {len(c[key])} do not fit one presentation slide, so they "
                                        f"continue on {len(rows) - 1} more slide(s) with the same title. Nothing to fix: the pre-read keeps them all on one slide.")
        drawn = []
        for part in parts:
            part = {k: v for k, v in part.items() if v not in (None, "", [])}
            if part["layout"] == "chart_callout" and "insights" not in o:
                part = _lead_insight(part)
            if part["layout"] != slide["layout"]:   # another layout: keep only the fields it has
                part = {k: v for k, v in part.items() if k == "layout" or k in REGISTRY[part["layout"]]["slots"]}
            keep = set(o) - {"layout"} if part["layout"] == slide["layout"] else set()
            if messages is not None:
                messages += _cut_notes(part, present_slots(REGISTRY[part["layout"]]), keep)
            drawn.append(_auto(part, REGISTRY[part["layout"]], explicit=keep, cuts=messages))
        # Wording written for the picture is not held against a deck that asked for the simpler layouts everywhere.
        if messages is not None and o and not (deck_wide and "layout" not in o):
            messages += _undrawn(o, drawn, slide["layout"])
        made += drawn
    return made


def _parts(parts: list[dict]):
    """Slides that continue one list say which part they are: "(1 of 2)" after the title."""
    if len(parts) > 1:
        for k, part in enumerate(parts, 1):
            part["part"] = f"{k} of {len(parts)}"


def _lead_insight(c: dict) -> dict:
    """The screen keeps one insight beside the chart: the one that carries the title's number,
    wherever the author wrote it, and the first one when none does."""
    ins = c.get("insights") or []
    want = numbers(c.get("title"))
    for i, it in enumerate(ins):
        if i and want & numbers(it) and not want & numbers(ins[0]):
            return {**c, "insights": [it] + ins[:i] + ins[i + 1:]}
    return c


def _leaves(v, path=""):
    if isinstance(v, dict):
        for k, x in v.items():
            yield from _leaves(x, f"{path}.{k}" if path else k)
    elif isinstance(v, list):
        for i, x in enumerate(v):
            yield from _leaves(x, f"{path}[{i}]")
    elif isinstance(v, str) and v.strip():
        yield path, v


def _undrawn(over: dict, drawn: list[dict], layout: str) -> list[str]:
    """Wording the author wrote for the screen that the screen does not draw. A "present" block
    is a promise that its words appear; a composition that ignores a field must say so."""
    shown = " \n ".join(v for d in drawn for _, v in _leaves({k: x for k, x in d.items() if k != "layout"}))
    by = sorted({d["layout"] for d in drawn})
    lost: dict[str, list[str]] = {}
    for path, val in _leaves({k: v for k, v in over.items() if k not in ("layout", "source", "note", "lead")}):
        if val in shown or re.split(r"(?<=[.!?])\s+", val)[0].rstrip(".") in shown:
            continue
        lost.setdefault(re.sub(r"\[\d+\]", "[]", path), []).append(val)
    out = []
    for path, vals in lost.items():
        more = f" and {len(vals) - 1} more" if len(vals) > 1 else ""
        out.append(f"({layout}) present.{path}: \"{vals[0][:50]}\"{more} is written for the screen but is not drawn there"
                   + (f" ({' and '.join(by)} has no place for it)" if by != [layout] else " (over the limit, or the field is dropped)")
                   + ". It is only in the speaker notes. Move it to a field the screen draws, or name another \"layout\" in the present block.")
    return out


def _short(text, cap: int) -> str:
    return first_sentence(text or "", cap)


def _case(c: dict) -> list[dict]:
    """The one-page case is five zones, too many for a screen. Shown, it is the
    change in its headline figure; how it was done is spoken."""
    res = (c.get("results") or [{}])[0]
    m = re.fullmatch(r"(.+?)\s+to\s+(.+)", str(res.get("value") or ""))
    if m and max(len(m.group(1)), len(m.group(2))) <= 12:
        return [{"layout": "from_to", "title": c["title"], "label": res.get("label"), "from_value": m.group(1), "to_value": m.group(2),
                 "before": _short(c.get("before"), 80), "now": _short(c.get("now"), 80), "source": c.get("source")}]
    return [{"layout": "before_now", "title": c["title"], "before": c["before"], "now": c["now"],
             "results": [{"label": r["label"], "value": r["value"]} for r in (c.get("results") or [])[:3]], "source": c.get("source")}]


def _number(c: dict) -> list[dict]:
    result = c.get("result") or {}
    return [{"layout": "stage_number", "title": c["title"], "number": c["number"], "number_label": c.get("number_label") or "",
             "formula": result.get("label"), "source": c.get("source"),
             "working": [{"label": w["label"], "value": w["value"]} for w in (c.get("working") or [])[:3]]}]


def _steps(c: dict) -> list[dict]:
    """Arrow steps and roadmap phases keep their shape on screen: the arrows, and under each a
    figure or what the step does or delivers, a second line, and its dates. More than five steps
    make two slides; each shows the whole row of steps small, so the room sees where it is."""
    steps = []
    for st in c.get("steps") or c.get("phases") or []:
        lines = [str(x) for x in (st.get("details") or st.get("items") or [])]
        step = {"name": st["name"]}
        if st.get("number"):
            step.update(big=st["number"], text=st.get("number_label") or "")
            if lines:
                step["more"] = lines[0]
        else:
            step["text"] = lines[0] if lines else (st.get("dates") or "")
            if len(lines) > 1:
                step["more"] = lines[1]
        if st.get("dates") and step.get("text") != st["dates"]:
            step["when"] = st["dates"]
        steps.append({k: v for k, v in step.items() if v not in (None, "")})
    half = len(steps) // 2 + len(steps) % 2
    parts = [steps] if len(steps) <= 5 else [steps[:half], steps[half:]]
    parts = [part for part in parts if len(part) >= 3] or [steps[:5]]
    # The step the title names keeps the accent. On a list split over two slides it is marked on
    # the slide that holds it; the other slide marks no step it does not have.
    from library import _hot
    hot = _hot(c, len(steps)) + 1          # 1-based; 0 when the title is about no single step
    out, start = [], 0
    for part in parts:
        slide = {"layout": "stage_steps", "title": c["title"], "steps": part, "source": c.get("source")}
        if len(parts) > 1:
            slide.update(all_steps=[st["name"] for st in steps], first=start + 1)
        slide["highlight"] = hot - start if start < hot <= start + len(part) else 0
        out.append(slide)
        start += len(part)
    return out


def _points(key, head, text=None, number=None, number_label=None, tag=None, mark=None):
    """Lists of takeaways, pillars, tiles or options: each becomes one large line. More than four make two slides."""
    def convert(c: dict) -> list[dict]:
        pts, hi = [], 0
        for i, it in enumerate(c.get(key) or []):
            p = {"head": it.get(head) or ""}
            for field, src in (("text", text), ("number", number), ("number_label", number_label), ("tag", tag)):
                if src and it.get(src) not in (None, ""):
                    p[field] = it[src]
            if p.get("number") and len(str(p["number"])) > 12:   # a sentence, not a figure
                p["text"] = " ".join(str(x) for x in (p.pop("number"), p.pop("number_label", "")) if x)
            if mark and it.get(mark):
                hi = i + 1
            pts.append(p)
        # The line under each head is shown only when every one fits the screen; otherwise it is spoken.
        if text and any(len(first_sentence(q.get("text", ""), 64)) > 64 for q in pts):
            for q in pts:
                q.pop("text", None)
        elif text:
            for q in pts:
                if q.get("text"):
                    q["text"] = first_sentence(q["text"], 64)
        parts = [pts] if len(pts) <= 4 else [pts[:(len(pts) + 1) // 2], pts[(len(pts) + 1) // 2:]]
        out = []
        for k, part in enumerate(parts):
            sl = {"layout": "stage_points", "title": c["title"], "points": part, "source": c.get("source")}
            start = sum(len(x) for x in parts[:k])
            if start < hi <= start + len(part):
                sl["highlight"] = hi - start
            out.append(sl)
        return out
    return convert


def _ask(c: dict) -> list[dict]:
    return [{"layout": "stage_statement", "title": c["title"], "label": c.get("ask_label"), "statement": c["ask"],
             "detail": c.get("ask_detail"), "source": c.get("source")}]


def _quote(c: dict) -> list[dict]:
    ev = (c.get("evidence") or [{}])[0]
    return [{"layout": "stage_quote", "title": c["title"], "quote": c["quote"], "who": c.get("attribution") or "",
             "number": ev.get("number"), "number_text": ev.get("text"), "source": c.get("source")}]


_summary_points = _points("items", "headline", number="number", number_label="number_label")


def summary_slide(c: dict) -> list[dict] | None:
    """The screen version of the chart builder's executive summary (type exec_summary).

    Its ledger is written to be read: a question, a claim, the evidence and a figure on every
    row. Enlarged to screen sizes those rows run into each other, so on screen it becomes the
    claims alone, large, with their figures (stage_points); questions, evidence and the ask are
    spoken and kept in the speaker notes. More than four rows make two slides."""
    items = c.get("items") or []
    if len(items) < 2 or not all(isinstance(it, dict) and it.get("headline") for it in items):
        return None
    entry = __import__("library").REGISTRY["stage_points"]
    parts = _summary_points({**c, "items": [{**it, "headline": str(it["headline"]).rstrip(".")} for it in items]})
    hot = c.get("highlight")
    if isinstance(hot, int) and len(parts) == 1 and 1 <= hot <= len(items):
        parts[0]["highlight"] = hot
    return [_auto({k: v for k, v in part.items() if v not in (None, "", [])}, entry) for part in parts]


# The presentation composition of a pre-read layout, where it is a different
# picture and not the same one with less on it. Each returns one slide or more.
STAGE = {
    "one_page_case": _case,
    "big_number": _number,
    "chevron_flow": _steps,
    "roadmap": _steps,
    "numbered_takeaways": _points("points", "headline", number="number", number_label="number_label"),
    "text_points": _points("points", "head"),
    "three_pillars": _points("pillars", "head", text="text", number="proof", number_label="proof_label"),
    "scr_summary": _points("columns", "headline", tag="label"),
    "kpi_dashboard": _points("tiles", "label", number="value", number_label="delta"),
    "option_cards": _points("options", "name", text="verdict", mark="chosen"),
    "next_steps": _ask,
    "quote_evidence": _quote,
}


# What each of those compositions draws from the pre-read slide, and what it leaves to the
# presenter. Printed by `limits` and in the catalog, so the spec can be written once.
STAGE_NOTE = {
    "one_page_case": "from_to (first result written \"X to Y\", with before and now) or before_now. Approach and the other zones are spoken.",
    "big_number": "stage_number: number, number_label, result.label and the first 3 working rows (label 30, value 12). Context and notes are spoken.",
    "chevron_flow": "stage_steps: per step name 18, number with number_label, first detail as text 48, second detail as more 60. "
                    "The branch row and further details are spoken. Six steps make two slides.",
    "roadmap": "stage_steps: per phase name 18, dates as when 22, first item as text 48, second item as more 60. Milestones and further items are spoken.",
    "numbered_takeaways": "stage_points: per point headline 90, number 12, number_label 22. The detail is spoken. More than four points make two slides.",
    "text_points": "stage_points: per point head 90. The text under it is spoken.",
    "three_pillars": "stage_points: per pillar head 90, proof 12, proof_label 22, and the text when every pillar's is 64 or shorter. Otherwise the text is spoken.",
    "scr_summary": "stage_points: per column label 16 and headline 90. The points under each are spoken.",
    "kpi_dashboard": "stage_points: per tile label 90, value 12, delta 22. The two panels are spoken.",
    "option_cards": "stage_points: per option name 90 and verdict 64 (when every verdict is that short); the chosen one is marked. Summary and points are spoken.",
    "next_steps": "stage_statement: ask_label 24, ask 110, ask_detail 90. The action list is spoken.",
    "quote_evidence": "stage_quote: quote 150, attribution 50, first evidence number 8 and text 44. Other evidence is spoken.",
}


# A text the deck exists to get agreed. The screen never shortens it: when it is over the limit,
# `check` reports the length and the author writes the screen wording.
NEVER_CUT = ("ask", "statement", "decision", "recommendation")
SPOKEN = " Nothing to fix if the presenter says it; to show it, write the screen wording in a \"present\" block."
# Lists whose items are positions (a table row's cells): every one is kept, in place.
POSITIONAL = ("cells", "values")   # lists whose place carries meaning: a cell under its column, a value under its option


def _auto(c: dict, entry: dict, explicit=frozenset(), cuts: list | None = None) -> dict:
    slots = present_slots(entry)
    out = {"layout": c["layout"]}

    def short(v, cap, where):
        """The first sentence of a text over the screen limit; every cut is named in `cuts`."""
        if not isinstance(v, str) or where.split(".")[-1].split("[")[0] in NEVER_CUT:
            return v
        new = first_sentence(v, cap)
        if new != v and cuts is not None:
            cuts.append(f"({c['layout']}) {where}: the presentation slide shows only the first sentence (\"{new[:60]}\"); the rest "
                        f"(\"{v[len(new):].strip(' .')[:60]}\") is only in the speaker notes." + SPOKEN)
        return new

    for name, slot in slots.items():
        val = c.get(name)
        if val in (None, "", []):
            continue
        if name in explicit:
            out[name] = val
            continue
        kind = slot["type"]
        val = copy.deepcopy(val)
        if kind == "text":
            val = short(val, slot.get("max_chars"), name)
        elif kind == "strings":
            val = [short(v, slot.get("item_chars"), f"{name}[{i}]") for i, v in enumerate(val[: slot.get("max_items") or len(val)])]
        elif kind == "numbers":
            pass
        elif kind == "components":
            import components
            val = components.to_screen(val, lambda v, cap: short(v, cap, name))
        elif kind in ("card", "branch"):
            items = (val.get("items") or [])[: slot.get("max_items") or None]
            val["items"] = [short(v, slot.get("item_chars"), f"{name}.items[{i}]") for i, v in enumerate(items)]
        elif kind == "row":
            val = {k: short(v, slot.get("fields", {}).get(k), f"{name}.{k}") if isinstance(v, str) else v for k, v in val.items()}
        elif kind == "list":
            val = val[: slot.get("max_items") or len(val)]
            for i, item in enumerate(val):
                if not isinstance(item, dict):
                    continue
                for k, cap in slot.get("fields", {}).items():
                    if cap == 0:
                        item.pop(k, None)
                    elif isinstance(item.get(k), str):
                        item[k] = short(item[k], cap, f"{name}[{i}].{k}")
                for k, (mx, cap) in slot.get("sub", {}).items():
                    if isinstance(item.get(k), list) and item[k]:
                        lines = [short(v, cap, f"{name}[{i}].{k}[{j}]") for j, v in enumerate(item[k])]
                        if k in POSITIONAL:
                            # A cell belongs under its column heading: none is removed or moved. One that is
                            # too long for the screen is reported by `check` like any other text over its limit.
                            item[k] = lines
                            continue
                        # The screen keeps the first line and, up to its limit, the further lines short
                        # enough for it. A line too long for the screen is spoken; it is in the notes.
                        kept = (lines[:1] + [v for v in lines[1:] if not cap or len(str(v)) <= cap])[:mx]
                        gone = [v for v in lines[1:mx] if v not in kept]
                        if gone and cuts is not None:
                            cuts.append(f"({c['layout']}) {name}[{i}].{k}: \"{str(gone[0])[:50]}\"" + (f" and {len(gone) - 1} more" if len(gone) > 1 else "")
                                        + f" is over {cap} characters and is left off the presentation slide; it is only in the speaker notes." + SPOKEN)
                        item[k] = kept
        out[name] = val
    # Lists that run in step (a chart's categories and its values) are cut to the same length.
    if "categories" in out:
        n = len(out["categories"])
        for key in ("values", "columns", "line"):
            if isinstance(c.get(key), list):
                out[key] = c[key][:n]
    return out


# ---- speaker notes ----------------------------------------------------------
HEADS = ("head", "name", "label", "heading", "headline", "title", "aspect", "cause", "risk", "action", "quote")


def _say(v, depth=0) -> list[str]:
    pad = "  " * depth
    if isinstance(v, dict):
        heads = [str(v[k]) for k in HEADS if v.get(k)]
        rest = {k: x for k, x in v.items() if k not in HEADS and k not in DRAWING_KEYS and x not in (None, "", []) and not isinstance(x, bool)}
        simple = [str(x) for x in rest.values() if not isinstance(x, (list, dict))]
        line = ": ".join([" ".join(heads)] * bool(heads) + [", ".join(simple)] * bool(simple))
        out = [pad + "- " + line] if line else []
        for x in rest.values():
            if isinstance(x, (list, dict)):
                out += _say(x, depth + 1)
        return out
    if isinstance(v, list):
        return [ln for x in v for ln in _say(x, depth)]
    return [pad + "- " + str(v)]


SKIP_IN_NOTES = ("layout", "type", "title", "lead", "source", "note", "present", "image", "current", "highlight", "chosen",
                 "target", "native_chart", "unit", "number_format", "max_value", "low_is_dark", "part", "all_steps", "first",
                 "assumed", "emphasis", "linked", "status_words", "claim_basis", "section", "focus", "focus_payer", "parts", "no_picture",
                 "reader_asks", "compares_periods", "researched", "one_measure_ok", "rows_found", "speaker_notes")
# How a table is drawn (width, alignment), not what it says.
DRAWING_KEYS = {"width", "align", "is_status", "bold", "color", "fill", "numeric"}


def own_notes(slide: dict) -> str:
    """The presenter's own speaker notes for a slide ("speaker_notes": a text or a list of lines). They go into the
    notes of both versions as written and are never drawn on the slide."""
    v = slide.get("speaker_notes")
    if isinstance(v, list):
        v = "\n".join(str(x) for x in v if x not in (None, ""))
    return str(v or "").strip()


def notes_for(slide: dict) -> str:
    """Everything the pre-read slide says, as speaker notes for the projected
    one: the lead first, then each block under its own heading, then the source."""
    lines = []
    own = own_notes(slide)
    if own:                      # what the presenter wrote to say comes first, apart from what the slide itself holds
        lines += [own, "", "On the pre-read slide:"]
    if slide.get("lead"):
        lines.append(str(slide["lead"]))
    for k, v in slide.items():
        if k in SKIP_IN_NOTES or k.endswith(("_heading", "_label")) or v in (None, "", []) or isinstance(v, bool):
            continue
        name = slide.get(f"{k}_heading") or k.replace("_", " ").capitalize()
        if isinstance(v, dict) and v.get("heading") and "items" in v:
            name, v = v["heading"], v["items"]
        if isinstance(v, (list, dict)):
            body = _say(v)
            if body:
                lines += ["", name + ":"] + body
        else:
            label = " ".join(str(slide[x]) for x in (f"{k}_label",) if slide.get(x))
            lines += ["", f"{name}: {v}" + (f" {label}" if label else "")]
    if slide.get("note"):
        lines += ["", str(slide["note"])]
    if slide.get("assumed"):
        lines += ["", kit.assumed_mark(slide["assumed"])]
    if slide.get("source"):
        src = str(slide["source"])
        lines += ["", src if src.lower().startswith("source") else "Source: " + src]
    return "\n".join(lines).strip()


# ---- same story, same numbers ----------------------------------------------
NUM = re.compile(r"\d[\d,]*(?:\.\d+)?")


def numbers(obj) -> set[str]:
    if isinstance(obj, dict):
        return set().union(*[numbers(v) for k, v in obj.items() if k not in ("layout", "type", "current", "highlight", "chosen", "part", "first", "emphasis", "focus", "focus_payer", "payer", "lane", "stage", "fails", "parts", "no_picture", "speaker_notes")] or [set()])
    if isinstance(obj, list):
        return set().union(*[numbers(v) for v in obj] or [set()])
    if isinstance(obj, bool) or obj is None:
        return set()
    if isinstance(obj, (int, float)):
        return {f"{obj:g}"}
    return {m.replace(",", "").rstrip(".") for m in NUM.findall(str(obj))}


def same_story(read_slide: dict, present_slides: list[dict], n: int = 0) -> list[str]:
    """A projected slide may say less than the pre-read slide, never something else."""
    out = []
    have = numbers({k: v for k, v in read_slide.items() if k != "present"})
    for p in present_slides:
        extra = sorted(numbers(p) - have)
        if extra:
            out.append(f"slide {n}: the presentation version shows {', '.join(extra)}, which the pre-read slide does not. "
                       "Both versions must use the same numbers.")
    return out
