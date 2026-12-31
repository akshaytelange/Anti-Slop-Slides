"""Two versions of every deck from one spec.

  read     The pre-read: sent as an attachment and read alone, at the reader's
           own pace. Full sentences, the lead under the title, every detail.
  present  The presentation: shown on a screen while someone talks. Larger
           type, fewer items, short phrases. Whatever leaves the slide goes
           into the speaker notes, so nothing is lost and the two decks tell
           the same story with the same numbers.

The spec is written once, for the pre-read. A slide may carry a "present"
block with shorter wording for the screen; without it the presentation slide
is derived by rule (see to_present). See references/two-versions.md.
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
# Reading sizes map to four projected sizes: 14 (source line only), 18 (body,
# the smallest text a room can read), 20 (headings) and 28 (title).
PRESENT_SIZES = (14, 18, 20, 28, 36, 48, 96)
P_CAPTION, P_BODY, P_HEAD, P_TITLE = 14, 18, 20, 28


def up(size: float) -> int:
    """The projected size for a reading size."""
    if size <= 11:
        return P_CAPTION
    if size <= 14:
        return P_BODY
    if size <= 20:
        return P_HEAD
    if size <= 34:
        return P_TITLE
    return min((v for v in PRESENT_SIZES if v >= 36), key=lambda v: abs(v - size))


def _present_snap(size: float) -> int:
    return min(PRESENT_SIZES, key=lambda v: (abs(v - size), v))


class PresentDeck(Deck):
    """Draws the same layouts with projected type sizes. Layout code is
    unchanged: every size a layout asks for is mapped on the way in."""

    mode = "present"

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
        paras = paras if isinstance(paras, list) else [paras]
        paras = [p if isinstance(p, str) else [(t, {**o, "size": up(o["size"])} if "size" in o else o) for t, o in p]
                 for p in paras]
        big = up(size)
        # Text may shrink one step, never under the smallest size of its kind.
        kw["floor"] = self._floor(big)
        text_of = lambda p: p if isinstance(p, str) else "".join(t for t, _ in p)  # noqa: E731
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
        return P_CAPTION if big <= P_CAPTION else (P_BODY if big <= P_HEAD else (24 if big == P_TITLE else big))

    def bullets(self, s, x, y, w, h, items, size=kit.T_BODY, color="ink"):
        return self._run(super().bullets, s, x, y, w, h, items, size=P_BODY if size == "auto" else up(size), color=color)

    @staticmethod
    def bullets_need(items, w, size=kit.T_BODY) -> float:
        return Deck.bullets_need(items, w, up(size))

    def pill(self, s, x, y, label, fill="accent", color="FFFFFF", h=26, size=kit.T_CAPTION + 1, w=None, **kw):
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
        ch.font.size = Pt(16)
        ch.plots[0].data_labels.font.size = Pt(P_BODY)
        return ch


# ---- what a projected slide holds ------------------------------------------
SHORT = 0.55      # share of the reading length a projected text may keep
# Fields that are already a word or a number keep their reading length.
KEEP = {"head", "name", "label", "heading", "value", "number", "unit", "owner", "date", "when", "level", "tag",
        "x", "y", "size", "low", "high", "base"}
# Slots that never appear on a projected slide: the presenter says them.
DROP = ("lead", "note")

# What each layout's projected version holds, where the general rule (about half
# the characters, three quarters of the items) is not right for it. A cap of 0
# removes a field from the slide: the presenter says it, and it is kept in the
# speaker notes. "as" names a lighter layout that replaces a dense one.
PRESENT: dict[str, dict] = {
    "cover_split": {"steps": {"fields": {"text": 0}}},
    "one_page_case": {"as": "before_now"},
    "scr_summary": {"columns": {"fields": {"headline": 50}, "sub": {"points": (1, 44)}}},
    "three_pillars": {"pillars": {"max_items": 3, "fields": {"text": 70, "proof_label": 24}}},
    "numbered_takeaways": {"points": {"max_items": 4, "fields": {"headline": 56, "detail": 0, "number_label": 16}}},
    "big_number": {"context": {"drop": True}, "working": {"max_items": 3, "fields": {"label": 30, "note": 0}}},
    "kpi_dashboard": {"tiles": {"max_items": 3, "fields": {"label": 20, "delta": 16}}, "panels": {"sub": {"points": (2, 44)}}},
    "chart_callout": {"categories": {"max_items": 6, "item_chars": 18}, "insights": {"max_items": 1, "fields": {"head": 30, "text": 70}}},
    "before_after": {"rows": {"max_items": 4, "fields": {"aspect": 16, "left": 40, "right": 40}}},
    "option_cards": {"options": {"max_items": 3, "fields": {"name": 20, "summary": 0, "verdict": 36}, "sub": {"points": (1, 36)}}},
    "chevron_flow": {"steps": {"max_items": 5, "fields": {"name": 14, "number_label": 14}, "sub": {"details": (1, 30)}},
                     "branch": {"drop": True}},
    "cause_chain": {"key_effect": {"max_chars": 50}, "chain": {"fields": {"cause": 50, "fact": 0}, "sub": {"effects": (1, 44)}}},
    "roadmap": {"phases": {"max_items": 4, "fields": {"name": 16, "dates": 14}, "sub": {"items": (1, 30)}},
                "milestones": {"max_items": 4, "fields": {"label": 18}}},
    "funnel": {"stages": {"max_items": 5, "fields": {"label": 22, "note": 40}}},
    "quote_evidence": {"quote": {"max_chars": 130}, "attribution": {"max_chars": 36},
                       "evidence": {"max_items": 2, "fields": {"text": 50}}},
    "case_study": {"context": {"max_chars": 120}, "approach": {"max_items": 3, "item_chars": 40},
                   "results": {"fields": {"label": 34}}},
    "image_callouts": {"callouts": {"max_items": 3, "fields": {"head": 30, "text": 0}}},
    "next_steps": {"ask": {"max_chars": 90}, "ask_detail": {"drop": True}, "actions": {"max_items": 4, "fields": {"action": 44, "owner": 16}}},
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
}


def present_slots(entry: dict) -> dict:
    """The capacity of a layout's projected version, derived from its reading capacity."""
    out = {}
    rules = PRESENT.get(entry["id"], {})
    for name, slot in entry["slots"].items():
        own = rules.get(name) or {}
        if name in DROP or own.get("drop"):
            continue
        s = copy.deepcopy(slot)
        if s["type"] == "text" and s.get("max_chars"):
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


def to_present(slide: dict, entry: dict) -> list[dict]:
    """The projected slide (or slides) for one pre-read slide.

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
        c = {**base, **o}
        lighter = PRESENT.get(c["layout"], {}).get("as")
        if lighter and "layout" not in o and lighter in CONVERT:
            c = CONVERT[lighter](c)
        if c["layout"] != slide["layout"]:   # another layout: keep only the fields it has
            c = {k: v for k, v in c.items() if k == "layout" or k in REGISTRY[c["layout"]]["slots"]}
        made.append(_auto(c, REGISTRY[c["layout"]], explicit=set(o) - {"layout"}))
    return made


def _before_now(c: dict) -> dict:
    """The one-page case is five zones, too many for a screen. Its projected
    version shows the change and what it delivered; how it was done is spoken."""
    return {"layout": "before_now", "title": c["title"], "before": c["before"], "now": c["now"],
            "results": [{"label": r["label"], "value": r["value"]} for r in (c.get("results") or [])[:3]],
            "source": c.get("source")}


CONVERT = {"before_now": _before_now}


def _auto(c: dict, entry: dict, explicit=frozenset()) -> dict:
    slots = present_slots(entry)
    out = {"layout": c["layout"]}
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
            val = first_sentence(val, slot.get("max_chars"))
        elif kind == "strings":
            val = [first_sentence(v, slot.get("item_chars")) for v in val[: slot.get("max_items") or len(val)]]
        elif kind == "numbers":
            pass
        elif kind in ("card", "branch"):
            items = (val.get("items") or [])[: slot.get("max_items") or None]
            val["items"] = [first_sentence(v, slot.get("item_chars")) for v in items]
        elif kind == "row":
            val = {k: first_sentence(v, slot.get("fields", {}).get(k)) if isinstance(v, str) else v for k, v in val.items()}
        elif kind == "list":
            val = val[: slot.get("max_items") or len(val)]
            for item in val:
                for k, cap in slot.get("fields", {}).items():
                    if cap == 0:
                        item.pop(k, None)
                    elif isinstance(item.get(k), str):
                        item[k] = first_sentence(item[k], cap)
                for k, (mx, cap) in slot.get("sub", {}).items():
                    if item.get(k):
                        item[k] = [first_sentence(v, cap) for v in item[k][:mx]]
        out[name] = val
    # Lists that run in step (a chart's categories and its values) are cut to the same length.
    if "categories" in out and "values" in c:
        out["values"] = c["values"][: len(out["categories"])]
    return out


# ---- speaker notes ----------------------------------------------------------
HEADS = ("head", "name", "label", "heading", "headline", "title", "aspect", "cause", "risk", "action", "quote")


def _say(v, depth=0) -> list[str]:
    pad = "  " * depth
    if isinstance(v, dict):
        heads = [str(v[k]) for k in HEADS if v.get(k)]
        rest = {k: x for k, x in v.items() if k not in HEADS and x not in (None, "", []) and not isinstance(x, bool)}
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
                 "target", "native_chart", "unit", "number_format", "max_value", "low_is_dark")


def notes_for(slide: dict) -> str:
    """Everything the pre-read slide says, as speaker notes for the projected
    one: the lead first, then each block under its own heading, then the source."""
    lines = []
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
    if slide.get("source"):
        src = str(slide["source"])
        lines += ["", src if src.lower().startswith("source") else "Source: " + src]
    return "\n".join(lines).strip()


# ---- same story, same numbers ----------------------------------------------
NUM = re.compile(r"\d[\d,]*(?:\.\d+)?")


def numbers(obj) -> set[str]:
    if isinstance(obj, dict):
        return set().union(*[numbers(v) for k, v in obj.items() if k not in ("layout", "type", "current", "highlight", "chosen")] or [set()])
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
