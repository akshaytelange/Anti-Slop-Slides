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
    if size <= 26:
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
        one_line = len(paras) == 1 and kit.est_lines(paras[0] if isinstance(paras[0], str) else "".join(t for t, _ in paras[0]),
                                                     w - 2 * kw.get("pad", 0), big, kw.get("bold", False)) == 1
        if one_line and kw.get("anchor", "t") == "t" and kw.get("shape") is None and h:
            h = max(h, big * 1.2 / 0.75)   # a one-line label needs the height of its larger type
        return self._run(super().text, s, x, y, w, h, paras, size=big, **kw)

    @staticmethod
    def _floor(big):
        # Text may shrink one step, never under the smallest size of its kind.
        return P_CAPTION if big <= P_CAPTION else (P_BODY if big <= P_HEAD else (24 if big == P_TITLE else big))

    def bullets(self, s, x, y, w, h, items, size=kit.T_BODY, color="ink"):
        return self._run(super().bullets, s, x, y, w, h, items, size=up(size), color=color)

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
# Most items a projected slide shows, where that differs from three quarters of the reading limit.
PRESENT_MAX: dict[str, dict[str, int]] = {}
# Slots that never appear on a projected slide: the presenter says them.
DROP = ("lead", "note")


def present_slots(entry: dict) -> dict:
    """The capacity of a layout's projected version, derived from its reading capacity."""
    out = {}
    for name, slot in entry["slots"].items():
        if name in DROP:
            continue
        s = copy.deepcopy(slot)
        own = (entry.get("present") or {}).get(name) or {}
        if s["type"] == "text" and s.get("max_chars"):
            s["max_chars"] = 90 if name == "title" else (s["max_chars"] if name in KEEP or name.endswith("_heading")
                                                         else math.ceil(s["max_chars"] * SHORT))
        if s.get("item_chars"):
            s["item_chars"] = math.ceil(s["item_chars"] * SHORT)
        if s.get("fields"):
            s["fields"] = {k: (v if k in KEEP or not v else math.ceil(v * SHORT)) for k, v in s["fields"].items()}
        if s.get("max_items"):
            cap = PRESENT_MAX.get(entry["id"], {}).get(name, math.ceil(s["max_items"] * 0.75))
            s["max_items"] = max(cap, s.get("min_items") or 1)
        if s.get("sub"):
            s["sub"] = {k: (max(1, mx // 2), math.ceil(cap * SHORT)) for k, (mx, cap) in s["sub"].items()}
        for k, v in own.items():
            if isinstance(v, dict) and isinstance(s.get(k), dict):
                s[k].update(v)
            else:
                s[k] = v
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
    dense reading slide into several projected ones. Without it, the rule is:
    drop the lead and the note, keep the first items up to the projected limit,
    and keep only the first sentence of a long text."""
    over = slide.get("present")
    base = {k: v for k, v in slide.items() if k != "present"}
    if isinstance(over, list):
        return [_auto({**base, **o}, entry, explicit=set(o)) for o in over]
    return [_auto({**base, **(over or {})}, entry, explicit=set(over or {}))]


def _auto(c: dict, entry_or_registry, explicit=frozenset()) -> dict:
    entry = entry_or_registry
    if c.get("layout") != entry["id"]:
        from library import REGISTRY
        entry = REGISTRY[c["layout"]]
    slots = present_slots(entry)
    out = {"layout": c["layout"]}
    for name, slot in slots.items():
        val = c.get(name)
        if val in (None, "", []) or name in DROP and name not in explicit:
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
        elif kind in ("card", "branch"):
            items = (val.get("items") or [])[: slot.get("max_items") or None]
            val["items"] = [first_sentence(v, slot.get("item_chars")) for v in items]
        elif kind == "row":
            val = {k: first_sentence(v, slot.get("fields", {}).get(k)) if isinstance(v, str) else v for k, v in val.items()}
        elif kind == "list":
            val = val[: slot.get("max_items") or len(val)]
            for item in val:
                for k, cap in slot.get("fields", {}).items():
                    if isinstance(item.get(k), str):
                        item[k] = first_sentence(item[k], cap)
                for k, (mx, cap) in slot.get("sub", {}).items():
                    if item.get(k):
                        item[k] = [first_sentence(v, cap) for v in item[k][:mx]]
        out[name] = val
    for k, v in c.items():       # numbers, flags and other fields without a slot type above
        if k not in out and k not in DROP and k in entry["slots"]:
            out[k] = v
    return out


# ---- speaker notes ----------------------------------------------------------
def _say(v, depth=0) -> list[str]:
    pad = "  " * depth
    if isinstance(v, dict):
        heads = [str(v[k]) for k in ("head", "name", "label", "heading", "title") if v.get(k)]
        rest = {k: x for k, x in v.items() if k not in ("head", "name", "label", "heading", "title") and x not in (None, "", [])}
        simple = [str(x) for x in rest.values() if not isinstance(x, (list, dict))]
        line = ": ".join([" ".join(heads)] * bool(heads) + [". ".join(simple)] * bool(simple))
        out = [pad + "- " + line] if line else []
        for x in rest.values():
            if isinstance(x, (list, dict)):
                out += _say(x, depth + 1)
        return out
    if isinstance(v, list):
        return [ln for x in v for ln in _say(x, depth)]
    return [pad + "- " + str(v)]


def notes_for(slide: dict) -> str:
    """Everything the pre-read slide says, as speaker notes for the projected one."""
    lines = []
    if slide.get("lead"):
        lines.append(str(slide["lead"]))
    for k, v in slide.items():
        if k in ("layout", "type", "title", "lead", "source", "note", "present", "image", "current", "highlight", "chosen") or v in (None, "", []):
            continue
        if isinstance(v, (list, dict)):
            body = _say(v)
            if body:
                lines += ["", k.replace("_", " ").capitalize() + ":"] + body
        elif isinstance(v, str):
            lines += ["", k.replace("_", " ").capitalize() + ": " + v]
    if slide.get("note"):
        lines += ["", str(slide["note"])]
    if slide.get("source"):
        lines += ["", "Source: " + str(slide["source"])]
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
