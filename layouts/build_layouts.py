#!/usr/bin/env python3
"""Layout library command line.

  build_layouts.py build spec.json out.pptx   Build a deck from a spec (--mode read, present or both)
  build_layouts.py both spec.json out.pptx    Build the pre-read and the presentation version together:
                                              out-pre-read.pptx and out-presentation.pptx
  build_layouts.py check spec.json            Check content against each layout's capacity, in both versions
  build_layouts.py limits LAYOUT              What each field holds in the pre-read and on screen, before you write
  build_layouts.py assumptions spec.json      List every figure the spec marks as assumed
  build_layouts.py coverage spec.json         List every point of the brief with the slide it landed on
  build_layouts.py suggest "question the slide answers" [--items N]
  build_layouts.py gallery out.pptx           One example slide per layout
  build_layouts.py catalog                    Rewrite catalog.json and CATALOG.md
  build_layouts.py theme NAME --accent "#0F5A5E" [--font Arial] [--background "#FFFFFF"]
                                              Add a colour theme from one brand colour

Spec: {"theme": "warm_teal", "slides": [{"layout": "chevron_flow", "title": "...", ...}]}
"""
from __future__ import annotations

import argparse
import importlib.util
import contextlib
import json
import math
import re
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import kit  # noqa: E402
from kit import Deck  # noqa: E402
import library  # noqa: E402
from library import COMMON, REGISTRY  # noqa: E402
import library_more  # noqa: E402,F401  (registers the added layouts)
import library_extra  # noqa: E402,F401  (registers the seven layouts added last)
import library_frames  # noqa: E402,F401  (registers the seven structure layouts)
import library_present  # noqa: E402,F401  (registers the presentation layouts)
import library_screen  # noqa: E402,F401  (registers the five layouts drawn for a room)
import library_pictures  # noqa: E402,F401  (registers the three layouts that draw the message instead of listing it)
import library_plans  # noqa: E402,F401  (registers the plan, coverage, progress and long ranking layouts)
import library_status  # noqa: E402,F401  (registers the summary panel and projects by stage)
import library_compose  # noqa: E402,F401  (registers the layout that combines components)
import modes  # noqa: E402
import present_examples  # noqa: E402,F401  (example wording for the presentation version)


def load_custom():
    """Import every layout saved in layouts/custom/ (files starting with _ are skipped)."""
    for f in sorted((HERE / "custom").glob("*.py")):
        if f.name.startswith("_"):
            continue
        spec = importlib.util.spec_from_file_location(f"custom_{f.stem}", f)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        sys.modules[spec.name] = mod   # so body_from moves its body start like a library layout's


def builder_layouts() -> list[dict]:
    return json.loads((HERE / "builder_layouts.json").read_text())


# ------------------------------------------------------------- validation
def _chars(where, val, cap, out):
    if cap and val is not None and len(str(val)) > cap:
        out.append(f"{where}: {len(str(val))} characters, room for {cap}. Shorten it or pick a roomier layout.")


def _count(where, items, slot, out):
    lo, hi = slot.get("min_items"), slot.get("max_items")
    if lo and len(items) < lo:
        out.append(f"{where}: {len(items)} items, needs at least {lo}. Pick another layout rather than padding.")
    if hi and len(items) > hi:
        out.append(f"{where}: {len(items)} items, holds at most {hi}. Split the slide or pick another layout.")


# Where each layout keeps the items a highlight can point at, and the form the layout itself reads.
HL_NUMBER = {"numbered_takeaways": "points", "chevron_flow": "steps", "roadmap": "phases", "plain_table": "rows", "issue_tree": "branches",
             "pyramid": "levels", "waffle": "groups", "stage_steps": "steps", "stage_points": "points", "hub_cadence": "cadence",
             "flow_focus": "steps", "compare_rows": "rows"}                       # 1-based number on the slide
HL_ZERO = {"chart_callout": "categories", "funnel": "stages"}                    # 0-based number on the slide
HL_NAME = {"range_bars": "rows", "team": "members", "org_chart": "reports", "hub_spoke": "parts", "value_chain": "primary",
           "nine_box": "items", "tile_map": "tiles"}                             # the item's name on the slide
HL_FLAG = {"gantt": "rows", "progress_to_total": "items", "coverage_marks": "groups", "ranked_bars_long": "items",
           "whole_and_part": "parts"}                                            # "highlight": true on the item


def _item_name(it) -> str:
    if isinstance(it, dict):
        cells = it.get("cells")
        for k in ("name", "label", "head", "headline", "heading", "when", "title"):
            if isinstance(it.get(k), str):
                return it[k]
        return str(cells[0]) if isinstance(cells, list) and cells else ""
    return str(it[0]) if isinstance(it, list) and it else str(it)


# Layouts whose highlight must be one of the names drawn: a name found nowhere on the slide marks nothing.
HL_STRICT = {"marimekko": "segments", "share_bars": "segments", "scatter_bubble": "points"}


def normalize_highlight(c: dict, n: int = 0) -> list[str]:
    """A highlight is written in four ways across the layouts: a number from 1, a number from 0, the item's name,
    or "highlight": true on the item. An author cannot keep them apart, so every layout takes any of them and this
    turns it into the form the layout reads. One that points at nothing is reported, never ignored."""
    lid = c.get("layout")
    if lid in ("plain_table", "compare_rows") and isinstance(c.get("rows"), list):
        # A table row written as a plain list, as most people write one, is read as the row it means.
        for i, r in enumerate(c["rows"]):
            if isinstance(r, list):
                cells = ["" if v is None else str(v) for v in r]
                c["rows"][i] = {"cells": cells} if lid == "plain_table" else {"name": cells[0] if cells else "", "cells": cells[1:]}
    if lid == "flow_bands" and isinstance(c.get("highlight"), str) and isinstance(c.get("flows"), list):
        ends = {str(f.get(k)) for f in c["flows"] if isinstance(f, dict) for k in ("from", "to") if f.get(k)}
        if ends and c["highlight"].strip().casefold() not in {x.casefold() for x in ends}:
            return [f"slide {n} ({lid}) highlight: \"{c['highlight']}\" is no source or destination on the slide. They are: "
                    + ", ".join(f'"{x}"' for x in sorted(ends)[:10]) + "."]
    key = HL_NUMBER.get(lid) or HL_ZERO.get(lid) or HL_NAME.get(lid) or HL_FLAG.get(lid) or HL_STRICT.get(lid)
    items = c.get(key) if key else None
    if not isinstance(items, list) or not items:
        return []
    names = [_item_name(it) for it in items]
    base = 0 if lid in HL_ZERO else 1
    where = f"slide {n} ({lid}) highlight"
    flagged = [i for i, it in enumerate(items) if isinstance(it, dict) and it.get("highlight") is True]
    h = c.get("highlight")
    idx, out = None, []
    if isinstance(h, bool):
        return [f"{where}: true says a highlight is wanted but not which one. Give the number of the item (from {base}) or its name."] if h else []
    if isinstance(h, float) and not h.is_integer():
        return [f"{where}: {h:g} is not a whole number. Give the number of the item (from {base}) or its name."]
    if isinstance(h, (int, float)):
        h = int(h)
        idx = h - base
        if lid in HL_NUMBER and h == 0:
            return []                                        # 0 is the documented way to ask for no highlight
        if not 0 <= idx < len(items):
            return [f"{where}: {h} points at no item; there are {len(items)}, numbered from {base}."]
    elif isinstance(h, str) and h.strip():
        low = [x.strip().casefold() for x in names]
        if h.strip().casefold() in low:
            idx = low.index(h.strip().casefold())
        elif lid not in HL_NAME or key == "rows" or lid in HL_STRICT:
            return [f"{where}: \"{h}\" is the name of no item on the slide. The items are: " + ", ".join(f'"{x}"' for x in names[:8]) + "."]
    elif flagged and lid not in HL_FLAG:
        idx = flagged[0]
        if len(flagged) > 1:
            out.append(f"{where}: {len(flagged)} items are marked and this layout marks one. Keep the one the title is about.")
    if idx is None:
        return out
    if lid in HL_FLAG:
        if h is not None:
            c.pop("highlight", None)
            items[idx]["highlight"] = True if isinstance(items[idx], dict) else None
    else:
        for it in items:
            if isinstance(it, dict) and it.get("highlight") is True:
                del it["highlight"]
        c["highlight"] = names[idx] if lid in HL_NAME or lid in HL_STRICT else idx + base
    return out


def scaled_note(c: dict, n: int, found: list[str]) -> list[str]:
    """A layout made for one deck states its limits once, for the pre-read, and the presentation version takes a share
    of them. The first message about such a field says where its limit comes from, and how the layout sets its own."""
    lid = c.get("layout")
    if not is_custom(lid):
        return found
    slots, now, told, out = REGISTRY[lid]["slots"], modes.present_slots(REGISTRY[lid]), set(), []
    for p in found:
        m = re.search(rf"\({re.escape(lid)}\) (\w+)", p)
        name = m.group(1) if m else None
        if name in slots and name not in told and name not in COMMON and slots[name].get("screen") is None and _cap(slots[name]) != _cap(now.get(name)):
            told.add(name)
            p += (f" The presentation limits of \"{name}\" are worked out from the layout's own (pre-read: {_cap(slots[name])}; presentation: {_cap(now.get(name))}), "
                  "because larger type leaves less room. If the drawing holds more on screen, write that on the field in the layout: S(..., screen=\"same\"), "
                  "or screen={\"max_chars\": ..., \"max_items\": ..., \"fields\": {...}}.")
        out.append(p)
    return out


def validate(c: dict, n: int = 0, mode: str = "read") -> list[str]:
    """Check one slide against its layout's capacity. In "present" mode the
    slide is checked against the smaller capacity of the projected version."""
    lid = c.get("layout")
    if lid not in REGISTRY:
        return [f"slide {n}: unknown layout '{lid}'. Run 'suggest', or add a custom layout."]
    out: list[str] = normalize_highlight(c, n)
    slots = REGISTRY[lid]["slots"] if mode == "read" else modes.present_slots(REGISTRY[lid])
    for name, slot in slots.items():
        where, val, kind = f"slide {n} ({lid}) {name}", c.get(name), slot["type"]
        if val in (None, "", []):
            if slot.get("required"):
                out.append(f"{where}: required, but missing.")
            continue
        if kind == "text":
            _chars(where, val, slot.get("max_chars"), out)
        elif kind in ("strings", "numbers"):
            _count(where, val, slot, out)
            for i, v in enumerate(val):
                _chars(f"{where}[{i}]", v, slot.get("item_chars"), out)
        elif kind in ("card", "branch"):
            for k, cap in slot.get("fields", {}).items():
                _chars(f"{where}.{k}", val.get(k), cap, out)
            _count(f"{where}.items", val.get("items") or [], slot, out)
            for i, v in enumerate(val.get("items") or []):
                _chars(f"{where}.items[{i}]", v, slot.get("item_chars"), out)
        elif kind == "row":
            for k, cap in slot.get("fields", {}).items():
                _chars(f"{where}.{k}", val.get(k), cap, out)
        elif kind == "list":
            if not (name == "rows" and is_assumed_list(c)):   # the builder's own list holds more, shorter rows
                _count(where, val, slot, out)
            for i, item in enumerate(val):
                for k, cap in slot.get("fields", {}).items():
                    _chars(f"{where}[{i}].{k}", item.get(k), cap, out)
                for k, (mx, cap) in slot.get("sub", {}).items():
                    sub = item.get(k) or []
                    if len(sub) > mx:
                        out.append(f"{where}[{i}].{k}: {len(sub)} items, holds at most {mx}.")
                    for j, v in enumerate(sub):
                        before = len(out)
                        _chars(f"{where}[{i}].{k}[{j}]", v, cap, out)
                        if len(out) > before:   # both limits in one line, so the rewrite is done once
                            out[-1] = out[-1].replace(f"room for {cap}.", f"room for {cap} (\"{k}\" holds at most {mx} items of {cap} characters each).")
                if lid == "option_cards":
                    for i, item in enumerate(val):
                        if item.get("points") and (item.get("pros") or item.get("cons")):
                            out.append(f"{where}[{i}]: give \"points\", or \"pros\" and \"cons\", not both.")
    if lid == "who_serves_whom":
        if not isinstance(c.get("parts"), int) or not 2 <= c["parts"] <= 8:
            out.append(f"slide {n} ({lid}) parts: a whole number from 2 to 8.")
        for i, o in enumerate(c.get("options") or []):
            provs = o.get("providers") or []
            if not provs:
                out.append(f"slide {n} ({lid}) options[{i}].providers: required, the names of who does the work under this option.")
            if o.get("fails") is not None and (not isinstance(o["fails"], int) or isinstance(o["fails"], bool) or not 1 <= o["fails"] <= len(provs)):
                out.append(f"slide {n} ({lid}) options[{i}].fails: the number of the provider that fails, 1 to {len(provs)} (1 is the first). "
                           "Leave it out when none is shown failing.")
    import icons
    out += icons.icon_notes(c, n)
    if lid == "roles_along_flow":
        seen = set()
        for i, a in enumerate(c.get("acts") or []):
            if (a.get("lane"), a.get("stage")) in seen:
                out.append(f"slide {n} ({lid}) acts[{i}]: a second entry for lane {a.get('lane')} at stage {a.get('stage')}. One line a role a stage.")
            seen.add((a.get("lane"), a.get("stage")))
            for key, top in (("lane", len(c.get("lanes") or [])), ("stage", len(c.get("stages") or []))):
                if not isinstance(a.get(key), int) or not 1 <= a[key] <= top:
                    out.append(f"slide {n} ({lid}) acts[{i}].{key}: a number from 1 to {top}.")
    num_ = lambda v: isinstance(v, (int, float)) and not isinstance(v, bool)   # noqa: E731
    if lid == "gantt":
        whole = lambda v: isinstance(v, int) and not isinstance(v, bool)   # noqa: E731
        periods, labels, units = c.get("periods") or [], c.get("unit_labels") or [], c.get("units")
        bad = False
        if periods and not all(whole(p.get("units")) and p["units"] >= 1 for p in periods):
            out.append(f"slide {n} ({lid}) periods: every period needs \"units\", how many steps of the scale it spans (a whole number).")
            bad = True
        if not (labels or periods or whole(units)):
            out.append(f"slide {n} ({lid}): give the time scale: \"units\" (how many days, weeks, months or quarters), \"unit_labels\", or \"periods\" with their \"units\".")
            bad = True
        if not labels and not str(c.get("unit_name") or "").strip():
            out.append(f"slide {n} ({lid}) unit_name: the scale is written as bare numbers (1, 2, 3), so say what one step is: "
                       "\"unit_name\": \"Week\", \"Sprint\", \"Day\" or \"Week of month\". Or name the steps with \"unit_labels\".")
        if not bad:
            total = library_plans.gantt_total(c)
            if periods and sum(p["units"] for p in periods) != total:
                out.append(f"slide {n} ({lid}) periods: they span {sum(p['units'] for p in periods)} steps and the scale has {total}. The periods cover the whole scale.")
            if whole(units) and units != total:
                out.append(f"slide {n} ({lid}) units: {units}, but the labels or periods give {total}. Leave \"units\" out or make them agree.")
            if not 2 <= total <= 53:
                out.append(f"slide {n} ({lid}): the scale has {total} steps and holds 2 to 53. Use a coarser unit (months for weeks, quarters for months), or roadmap for a longer plan.")
            else:
                for i, r in enumerate(c.get("rows") or []):
                    a_, b_ = r.get("start"), r.get("end")
                    if not (whole(a_) and whole(b_) and 1 <= a_ <= b_ <= total):
                        out.append(f"slide {n} ({lid}) rows[{i}]: \"start\" and \"end\" are step numbers from 1 to {total}, start first.")
                    ms_ = r.get("milestone")
                    if ms_ is not None and not all(whole(m_) and 1 <= m_ <= total for m_ in (ms_ if isinstance(ms_, list) else [ms_])):
                        out.append(f"slide {n} ({lid}) rows[{i}].milestone: a step number from 1 to {total}, or a list of them.")
                    for eb_ in r.get("more_bars") or []:
                        if not (isinstance(eb_, dict) and whole(eb_.get("start")) and whole(eb_.get("end")) and 1 <= eb_["start"] <= eb_["end"] <= total):
                            out.append(f"slide {n} ({lid}) rows[{i}].more_bars: each is {{\"start\", \"end\"}} in step numbers from 1 to {total}, start first.")
                    if r.get("milestone_at") not in (None, "start", "middle", "end"):
                        out.append(f"slide {n} ({lid}) rows[{i}].milestone_at: \"start\", \"middle\" or \"end\", not \"{r['milestone_at']}\".")
                import kit as _kit
                rows_ = c.get("rows") or []
                named = [r for r in rows_ if r.get("state") is not None]
                for i, r in enumerate(rows_):
                    if r.get("state") is not None and not _kit.state_of(r["state"]):
                        out.append(f"slide {n} ({lid}) rows[{i}].state: \"{r['state']}\" is not a state. Use done, in_progress, planned or late.")
                    elif named and r.get("state") is None and not r.get("provisional"):
                        out.append(f"slide {n} ({lid}) rows[{i}]: other rows give a \"state\" and this one does not, so its bar would read as planned. "
                                   "Give every row its state (done, in_progress, planned, late).")
                    du = r.get("done_until")
                    if du is not None and not (whole(du) and whole(r.get("start")) and whole(r.get("end")) and r["start"] <= du <= r["end"]):
                        out.append(f"slide {n} ({lid}) rows[{i}].done_until: the last finished step, a number from the row's start to its end.")
                if named and any(r.get("highlight") for r in rows_):
                    out.append(f"slide {n} ({lid}): the bars are coloured by state, so \"highlight\" has no colour left to use. Take it off; "
                               "the title and the state say which row matters.")
                if c.get("today") is not None and not (whole(c["today"]) and 1 <= c["today"] <= total):
                    out.append(f"slide {n} ({lid}) today: a step number from 1 to {total}.")
    # Data that is wrong and would still be drawn: a blank row for a missing value, a funnel that widens, shares that
    # are not a whole, a range that ends before it starts. Each is said here, because the picture would not show it.
    if lid not in ("whole_and_part", "progress_to_total", "composed"):
        for key, items in c.items():
            if isinstance(items, list):
                for i, it in enumerate(items):
                    if isinstance(it, dict) and "value" in it and it["value"] is None:
                        out.append(f"slide {n} ({lid}) {key}[{i}].value: empty, so \"{_item_name(it)}\" would be drawn as a blank. Give the "
                                   "number, or take the item out and say on the slide that it is not known.")
    for key, items in c.items():                    # a plain list of figures with a hole in it
        if key in ("values", "series") and isinstance(items, list) and items and any(v is None for v in items) \
                and all(v is None or num_(v) for v in items):
            k = items.index(None)
            out.append(f"slide {n} ({lid}) {key}[{k}]: empty, so that bar or point would be drawn as a blank. Give the number, or take "
                       "the item out and say on the slide that it is not known.")
    if lid == "who_serves_whom" and mode == "read" and isinstance(c.get("options"), list) and c["options"]:
        # What a line of pros and cons holds depends on how many options share the width, and how many lines fit
        # depends on how many wrap. The limits of one field cannot say that, so the sum is checked here.
        n_opt = len(c["options"])
        per_line = int(((1156 - 16 * (n_opt - 1)) / n_opt - 76) * 0.75 / 6.25)
        for i, o in enumerate(c["options"]):
            if isinstance(o, dict):
                lines_ = [str(x) for x in (o.get("pros") or []) + (o.get("cons") or [])]
                tall = sum(-(-len(x) // per_line) * 20 + 8 for x in lines_)
                if tall > 188:
                    out.append(f"slide {n} ({lid}) options[{i}]: its {len(lines_)} pros and cons take {sum(-(-len(x) // per_line) for x in lines_)} lines "
                               f"and the card holds about 6. With {n_opt} options a line holds about {per_line} characters: keep each "
                               "point to one line, or give fewer points.")
    if lid == "two_options":
        if c.get("recommended") not in (None, 0, 1, 2):
            out.append(f"slide {n} ({lid}) recommended: 1 or 2, the option the title recommends.")
        opts_ = [o for o in c.get("options") or [] if isinstance(o, dict)]
        if c.get("recommended") in (1, 2) and len(opts_) == 2:
            # The band must stand on the option the title argues for: a title that names only the other one contradicts it.
            from library import QUIET_WORDS
            starts = lambda text: {w[:3] for w in re.findall(r"[a-z]{3,}", str(text).lower()) if w not in QUIET_WORDS}   # noqa: E731  "buy" meets "buying"
            mine, other = (starts(opts_[k].get("name", "")) for k in ((0, 1) if c["recommended"] == 1 else (1, 0)))
            said = starts(c.get("title", ""))
            if said & (other - mine) and not said & (mine - other):
                out.append(f"slide {n} ({lid}) recommended: the title names \"{opts_[2 - c['recommended']].get('name')}\" and the band is on "
                           f"\"{opts_[c['recommended'] - 1].get('name')}\". Mark the option the title recommends, or correct the title.")
        for i, r in enumerate(c.get("measures") or []):
            if isinstance(r, dict):
                if not isinstance(r.get("values"), list) or len(r["values"]) != 2 or any(v is None or str(v).strip() == "" for v in r["values"]):
                    out.append(f"slide {n} ({lid}) measures[{i}].values: two values, the first option's first. Write what is known "
                               "(\"Not known\") where one is missing, so no value stands under the wrong option.")
                if r.get("better") not in (None, 0, 1, 2):
                    out.append(f"slide {n} ({lid}) measures[{i}].better: 1 or 2, the option that wins on this measure, or leave it out.")
    if lid == "funnel":
        vals = [s_.get("value") for s_ in c.get("stages") or [] if isinstance(s_, dict)]
        for i in range(1, len(vals)):
            if num_(vals[i]) and num_(vals[i - 1]) and vals[i] > vals[i - 1]:
                out.append(f"slide {n} ({lid}) stages[{i}].value: {vals[i]:g} is more than the stage before it ({vals[i - 1]:g}). A funnel "
                           "only narrows; check the order of the stages or the figures.")
    if lid in ("share_bars", "marimekko"):
        for i, r in enumerate(c.get("rows" if lid == "share_bars" else "columns") or []):
            sh_ = r.get("shares") if isinstance(r, dict) else None
            if isinstance(sh_, list) and sh_ and all(num_(v) for v in sh_) and abs(sum(sh_) - 100) > 1.5:
                out.append(f"slide {n} ({lid}) \"{_item_name(r)}\": the shares add up to {sum(sh_):g}, not 100. Correct them, or add the "
                           "part that is missing (\"Other\").")
    if lid == "range_bars":
        for i, r in enumerate(c.get("rows") or []):
            if isinstance(r, dict) and num_(r.get("low")) and num_(r.get("high")) and r["low"] > r["high"]:
                out.append(f"slide {n} ({lid}) rows[{i}] (\"{_item_name(r)}\"): low ({r['low']:g}) is above high ({r['high']:g}). Swap them.")
    if lid == "plain_table" and mode == "read":
        import library
        cols = len(c.get("columns") or [])
        for i, r in enumerate(c.get("rows") or []):
            got = len(library.table_cells(r, cols)) if isinstance(r, dict) else 0
            if got != cols:
                out.append(f"slide {n} ({lid}) rows[{i}].cells: {got} cells for {cols} columns. Give every row one cell a column "
                           "(\"\" for a cell that is empty on purpose), so no cell stands under the wrong heading.")
    if lid == "coverage_marks":
        for i, g in enumerate(c.get("groups") or []):
            tot, cov = g.get("total"), g.get("covered")
            if not (isinstance(tot, int) and isinstance(cov, int) and not isinstance(tot, bool) and 1 <= tot <= 20 and 0 <= cov <= tot):
                out.append(f"slide {n} ({lid}) groups[{i}]: \"total\" is a whole number from 1 to 20 and \"covered\" from 0 to the total. "
                           "For larger groups use progress_to_total.")
    if lid == "progress_to_total":
        for i, it in enumerate(c.get("items") or []):
            unknown = "done" in it and it["done"] is None and num_(it.get("total")) and it["total"] > 0
            no_total = "total" in it and it["total"] is None and (it.get("done") is None or (num_(it.get("done")) and it["done"] >= 0))
            if not unknown and not no_total and not (num_(it.get("done")) and num_(it.get("total")) and it["total"] > 0 and 0 <= it["done"] <= it["total"]):
                out.append(f"slide {n} ({lid}) items[{i}]: needs numeric \"done\" and \"total\", with the total above zero and done no larger than it. "
                           "For a count nobody has reported write \"done\": null, which is drawn as not reported and not as zero; for an item that has no total yet "
                           "write \"total\": null, which is drawn as \"No total set\" with no bar.")
    if lid == "ranked_bars_long":
        its = c.get("items") or []
        if not all(num_(it.get("value")) and it["value"] >= 0 for it in its):
            out.append(f"slide {n} ({lid}) items: every item needs a numeric \"value\" of zero or more to be drawn to scale.")
        if sum(1 for it in its if it.get("highlight")) > 3:
            out.append(f"slide {n} ({lid}) items: more than three are highlighted. The accent is for the few the title names.")
    if lid == "composed":
        import components
        out += components.problems(c, n, mode)
    if lid == "funnel_and_forecast":
        num = lambda v: isinstance(v, (int, float)) and not isinstance(v, bool)   # noqa: E731
        vals = [t.get("value") for t in c.get("stages") or []]
        if not all(num(v) and v > 0 for v in vals):
            out.append(f"slide {n} ({lid}) stages: every stage needs a numeric \"value\" above zero to be drawn to scale.")
        elif any(b > a for a, b in zip(vals, vals[1:])):
            out.append(f"slide {n} ({lid}) stages: a later stage is larger than the one before it. A funnel's values fall or stay level.")
        steps = c.get("steps") or []
        if any(not num(p.get("value")) or p["value"] <= 0 for p in steps if not p.get("dotted")):
            out.append(f"slide {n} ({lid}) steps: every step that is not \"dotted\" needs a numeric \"value\" above zero to be drawn to scale.")
        if sum(1 for p in steps if p.get("dotted")) > 1 or any(p.get("dotted") for p in steps[:-1]):
            out.append(f"slide {n} ({lid}) steps: only the last step may be \"dotted\" (what is still to come).")
    if lid == "rising_bars_ask":
        vals = [b.get("value") for b in c.get("bars") or []]
        if not all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in vals):
            out.append(f"slide {n} ({lid}) bars: every bar needs a numeric \"value\" to be drawn to scale.")
        elif vals and vals[-1] != max(vals):
            out.append(f"slide {n} ({lid}) bars: the last bar is the target and must be the largest. For amounts that do not rise to a target use chart_callout.")
    for key, slot in REGISTRY[lid]["slots"].items():
        # A layout is chosen for content that exists. One whose main text is only a placeholder is an open item, not a slide.
        if slot.get("required") and isinstance(c.get(key), str) and re.fullmatch(r"\s*\[(?:DATA|SOURCE) NEEDED[^\]]*\]\s*", c[key]) \
                and key in ("quote", "number", "value", "ask", "goal", "centre", "statement"):
            out.append(f"slide {n} ({lid}) {key}: the layout's main content is a placeholder. Do not build a slide around content you do not "
                       "have: leave it out and list the item as open in the handover, or show what you do have with a layout that fits it.")
    if lid == "quote_wall" and any(re.fullmatch(r"\s*\[(?:DATA|SOURCE) NEEDED[^\]]*\]\s*", str(q.get("quote") or "")) for q in c.get("quotes") or []):
        out.append(f"slide {n} ({lid}) quotes: a quote is a placeholder. Show only the quotes you have, or leave the slide out and list it as open.")
    if lid == "stream_flow":
        vals = [x.get("value") for x in (c.get("stages") or []) + (c.get("outlets") or [])]
        st = [x.get("value") for x in c.get("stages") or []]
        if not all(isinstance(v, (int, float)) and not isinstance(v, bool) and v > 0 for v in vals):
            out.append(f"slide {n} ({lid}): every stage and outlet needs a numeric \"value\" above zero to be drawn to scale.")
        elif st != sorted(st, reverse=True):
            out.append(f"slide {n} ({lid}) stages: the stream only narrows, so the values must fall from left to right.")
        if len(c.get("gates") or []) != max(0, len(st) - 1):
            out.append(f"slide {n} ({lid}) gates: one filter between each pair of stages, so {max(0, len(st) - 1)} for {len(st)} stages.")
    if lid == "whole_and_part":
        num = lambda v: isinstance(v, (int, float)) and not isinstance(v, bool) and v > 0   # noqa: E731
        tot, kept = (c.get("total") or {}).get("value"), (c.get("kept") or {}).get("value")
        raw = [p.get("value") for p in c.get("parts") or []]
        vals = [v for v in raw if v is not None]
        if not (num(tot) and num(kept) and vals and all(num(v) for v in vals)):
            out.append(f"slide {n} ({lid}): the total and the kept part need a numeric \"value\" above zero in the main measure, and at "
                       "least one state needs one. A state whose amount is not known takes \"value\": null and is drawn as not yet split; "
                       "never draw a guess.")
        elif len(vals) < len(raw) and sum(vals) >= kept:
            out.append(f"slide {n} ({lid}) parts: the known states already add up to {sum(vals):g} of {kept:g}, so nothing is left for the "
                       "states marked as not known.")
        elif kept > tot:
            out.append(f"slide {n} ({lid}) kept: the kept part ({kept:g}) is larger than the whole ({tot:g}).")
        elif len(vals) == len(raw) and abs(sum(vals) - kept) > 0.005 * kept:
            out.append(f"slide {n} ({lid}) parts: the states add up to {sum(vals):g}, and the kept part is {kept:g}. The reader will add "
                       "them up. Correct the split, or ask the person for the missing part.")
    if lid == "chart_callout" and len(c.get("categories") or []) != len(c.get("values") or []):
        out.append(f"slide {n} ({lid}): categories and values differ in length.")
    # claim_basis and section are read by the storyline critic and the tracker, not drawn by the layout.
    known = set(REGISTRY[lid]["slots"]) | {"layout", "present", "claim_basis", "section", "backup", "sequence", "no_picture", "compares_periods", "researched", "one_measure_ok", "rows_found", "unconfirmed", "speaker_notes", "dates_in_notes_ok"}
    for k in c:
        if k not in known:
            out.append(f"slide {n} ({lid}): field '{k}' is not used by this layout.")
    foot = " ".join(str(c[k]) for k in ("note", "source") if c.get(k))
    if mode == "read" and len(foot) > Deck.FOOT_CHARS:
        out.append(f"slide {n} ({lid}) note and source: {len(foot)} characters together, and the footer line holds {Deck.FOOT_CHARS}. "
                   "Shorten one of them, or move the note into the lead.")
    if mode == "present":
        out = [p.replace(f"slide {n} (", f"slide {n}, presentation version (") + (" Put shorter wording in the slide's \"present\" block; the pre-read keeps its wording and every step." if "characters" in p else "") for p in out]
    return out


# ------------------------------------------------------- assumed figures
ASSUMED_PER_SLIDE = 10   # rows of the list on one pre-read slide: one line a figure
ASSUMED_TITLE = re.compile(r"figures? in this deck (?:is|are) assumed", re.I)
NUMBER_WORDS = {w: str(i) for i, w in enumerate("zero one two three four five six seven eight nine ten eleven twelve".split())}


def is_assumed_list(c: dict) -> bool:
    """The list of assumed figures that the builder adds after the last slide of the pre-read."""
    return c.get("layout") == "plain_table" and (c.get("columns") or [])[1:2] == ["Assumed figure"]


def _figure_key(fig: str) -> str:
    """"Nine of 14" and "9 of 14" are one figure."""
    return " ".join(NUMBER_WORDS.get(w, w) for w in re.sub(r"[^\w%.]+", " ", fig.casefold()).split())


def assumed_figures(spec: dict) -> list[tuple[list[int], str, str]]:
    """The assumed figures of a deck, each listed once: (slides it is on, figure, what it stands for).
    A figure the deck repeats (in the summary, on its own slide, in the ask) is one line, not three."""
    seen: dict[str, list] = {}
    for n, fig, what in assumed_rows(spec):
        row = seen.setdefault(_figure_key(fig) or f"slide {n}", [[], fig, what])
        if n not in row[0]:
            row[0].append(n)
        row[2] = row[2] or what
    return [(nums, fig, what) for nums, fig, what in seen.values()]


def figures_on(c: dict) -> set[str]:
    """The distinct figures a slide shows, dates and years apart."""
    import checks
    return set().union(*[checks.numbers_in(s, words=False) for s in checks.strings({k: v for k, v in c.items() if k != "title"})] or [set()]) \
        | checks.numbers_in(c.get("title") or "", words=False)


def assumed_count(spec: dict) -> int:
    """How many figures the deck marks as assumed. A slide marked whole counts every figure on it,
    so the list's title does not say "4 figures" for four slides full of them."""
    total = 0
    for nums, fig, _ in assumed_figures(spec):
        whole = [n for n in nums if spec["slides"][n - 1].get("assumed") is True]
        total += sum(max(1, len(figures_on(spec["slides"][n - 1]))) for n in whole) if whole else 1
    return total


def assumed_text(spec: dict) -> str:
    """The list as plain text: for the presenter's notes and for the reply to the person."""
    return "\n".join(f"- {fig}" + (f": {what}" if what else "") + f" (slide {', '.join(map(str, nums))})" for nums, fig, what in assumed_figures(spec))


def assumed_rows(spec: dict) -> list[tuple[int, str, str]]:
    """Every figure the spec marks as assumed: (slide number, figure, what it stands for)."""
    rows = []
    for n, c in enumerate(spec["slides"], 1):
        a = c.get("assumed")
        if a is True:
            k = len(figures_on(c))
            rows.append((n, f"All {k} figures" if k > 1 else "The figure", "Every figure on this slide"))
        for it in a if isinstance(a, list) else []:
            it = it if isinstance(it, dict) else {"figure": it}
            rows.append((n, str(it.get("figure") or ""), str(it.get("what") or "")))
    return rows


def brief_rows(spec: dict) -> list[tuple[str, list[int], list[str]]]:
    """Every point of the brief with the slides it landed on: (point, slide numbers, their titles).
    The spec lists them under "brief_points": [{"point": "...", "slides": [4, 9]}]."""
    slides = spec.get("slides") or []
    rows = []
    for p in spec.get("brief_points") or []:
        p = p if isinstance(p, dict) else {"point": str(p)}
        nums = [n for n in p.get("slides") or [] if isinstance(n, int)]
        rows.append((str(p.get("point", "")), nums, [str(slides[n - 1].get("title", "")) for n in nums if 1 <= n <= len(slides)]))
    return rows


def brief_problems(spec: dict) -> list[str]:
    """A point the brief asked for must land on a slide before the deck is handed over, and the
    slide named for it must say something about it."""
    import checks
    out, slides = [], spec.get("slides") or []
    last = len(slides)
    for point, nums, _ in brief_rows(spec):
        if not nums:
            out.append(f"brief point \"{point[:60]}\" is on no slide. Add a slide for it, or name the slide that covers it in \"brief_points\".")
        out += [f"brief point \"{point[:60]}\" names slide {n}, and the deck has {last} slides." for n in nums if not 1 <= n <= last]
        named = [slides[n - 1] for n in nums if 1 <= n <= last]
        if named and not checks.point_on_slides(point, named):
            out.append(f"brief point \"{point[:60]}\" names slide {', '.join(map(str, nums))}, which shares no word with it. "
                       "Name the slide that covers the point, or add one.")
    return out


def brief_text(spec: dict, spec_dir: Path | None, path: str | None = None) -> str | None:
    """The brief as the person wrote it: the file given to `coverage --brief`, or "brief_file" in the spec."""
    name = path or spec.get("brief_file")
    if not name:
        return None
    f = Path(name) if Path(name).is_absolute() or path else (spec_dir or Path.cwd()) / name
    if not f.exists():
        raise SystemExit(f"The brief file {f} does not exist. Save the brief word for word as a text file and name it in \"brief_file\".")
    return f.read_text(encoding="utf-8")


def data_text(spec: dict, spec_dir: Path | None) -> str:
    """Tables and extracts the figures come from ("data_files" in the spec). Figures on the slides are
    traced to them as they are to the brief, but they are not points the deck has to cover: a
    sentence in a 300-line extract is not something the person asked to see on a slide."""
    names = spec.get("data_files") or []
    names = [names] if isinstance(names, str) else names
    out = []
    for name in names:
        f = Path(name) if Path(name).is_absolute() else (spec_dir or Path.cwd()) / name
        if not f.exists():
            raise SystemExit(f"The data file {f} named in \"data_files\" does not exist.")
        text = f.read_text(encoding="utf-8-sig", errors="replace")
        if f.suffix.lower() in (".csv", ".tsv", ".tab"):
            text = table_text(text, "\t" if f.suffix.lower() != ".csv" else None)
        out.append(text)
    return "\n".join(out)


def table_text(text: str, delimiter: str | None = None) -> str:
    """A CSV or TSV file as text in which every cell stands alone. Read as plain text, "290,410,31"
    is one number with thousands separators; read by column it is three figures."""
    import csv
    import io
    if delimiter is None:
        try:
            delimiter = csv.Sniffer().sniff(text[:4096], delimiters=",;\t|").delimiter
        except csv.Error:
            delimiter = ","
    rows = csv.reader(io.StringIO(text), delimiter=delimiter, skipinitialspace=True)
    return "\n".join(" ; ".join(cell.strip() for cell in row) for row in rows)


def pre_read_only(spec: dict) -> bool:
    """"versions": "pre-read" in the spec: the person asked for the pre-read alone."""
    return str(spec.get("versions") or "").lower().replace("_", "-") in ("pre-read", "preread", "read")


def assumed_problems(spec: dict) -> list[str]:
    """Assumed figures are allowed only when the person asked for them, and each must be named."""
    out = []
    rows = assumed_rows(spec)
    if rows and spec.get("assumed_figures") is not True:
        out.append(f"deck: slide {rows[0][0]} marks assumed figures, but the spec does not say the person asked for them. "
                   "Set \"assumed_figures\": true at the top of the spec only if they did. Otherwise write [DATA NEEDED: ...] and chart nothing invented.")
    for n, c in enumerate(spec["slides"], 1):
        a = c.get("assumed")
        if a in (None, False, []):
            continue
        if a is not True and not isinstance(a, list):
            out.append(f"slide {n}: \"assumed\" is true or a list of {{\"figure\": ..., \"what\": ...}}.")
            continue
        if "layout" in c and "assumed" not in REGISTRY.get(c["layout"], {}).get("slots", {}):
            out.append(f"slide {n} ({c['layout']}): this layout has no footer, so it cannot show the mark for assumed figures. "
                       "Mark them on the slide that shows the figure with its source.")
        have = modes.numbers({k: v for k, v in c.items() if k not in ("assumed", "present")})
        for it in a if isinstance(a, list) else []:
            it = it if isinstance(it, dict) else {"figure": it}
            fig, what = str(it.get("figure") or ""), str(it.get("what") or "")
            if not fig or not what:
                out.append(f"slide {n}: each assumed figure needs \"figure\" and \"what\" (what it stands for).")
            if len(fig) > 22 or len(what) > 44:
                out.append(f"slide {n}: assumed figure \"{fig[:30]}\": figure holds 22 characters and what holds 44, so the list fits one line on screen.")
            if fig and not modes.numbers(fig) <= have:
                out.append(f"slide {n}: assumed figure \"{fig}\" is not on the slide. List only figures the slide shows.")
    return out


def with_assumed(spec: dict, mode: str = "read") -> dict:
    """Mark and list the assumed figures. A chart slide from build_deck.py has no footer mark of its
    own, so its source line carries it. The pre-read then gets the list as an appendix after its
    last slide, one line a figure. The presentation gets no list slide, so the ask stays the last
    thing the room sees; its list is in the speaker notes of the last slide (see present_spec)."""
    rows = assumed_figures(spec)
    if not rows or spec.get("_assumed_listed"):
        return spec
    from kit import ASSUMED_MARK, without_assumed_echo
    slides = []
    for c in spec["slides"]:
        if "type" in c and c.get("assumed"):
            src = without_assumed_echo(re.sub(r"^\s*sources?\s*:\s*", "", str(c.get("source") or ""), flags=re.I))
            c = {k: v for k, v in c.items() if k != "assumed"}
            c["source"] = (ASSUMED_MARK + " " + src).strip()
        slides.append(c)
    # The list is for the author, not the reader: it goes in the notes of the last slide of both versions and in the
    # hand-over message (`assumptions`). Only a deck that asks for it gets it as an appendix slide of the pre-read.
    chunks = [rows[i:i + ASSUMED_PER_SLIDE] for i in range(0, len(rows), ASSUMED_PER_SLIDE)] if mode == "read" and spec.get("assumed_appendix") else []
    n = assumed_count(spec)
    for k, chunk in enumerate(chunks, 1):
        slide = {"layout": "plain_table",
                 "title": f"{n} figures in this deck are assumed, not measured" if n > 1 else "One figure in this deck is assumed, not measured",
                 "columns": ["Slide", "Assumed figure", "What it stands for"], "emphasis": 2,
                 "rows": [{"cells": [", ".join(map(str, nums)), fig, what]} for nums, fig, what in chunk],
                 "source": "Marked \"assumed\" in the deck spec. Replace each one before the deck is used."}
        if len(chunks) > 1:
            slide["part"] = f"{k} of {len(chunks)}"
        slides.append(slide)
    return {**spec, "slides": slides, "_assumed_listed": True, "_assumed_text": assumed_text(spec)}


# ------------------------------------------------------- deck-level looks
QUIET = {"cover_split", "cover_hero", "section_divider", "thank_you", "appendix_divider"}


def one_look(slides: list[dict], version: str) -> list[str]:
    """A deck that shows the same composition again and again reads as one long list, even when
    those slides are not next to each other. Report a look that carries too much of the deck."""
    looks = [c.get("layout") or c.get("type") for c in slides if (c.get("layout") or c.get("type")) not in QUIET
             and not is_assumed_list(c)
             and str(c.get("part") or "1 of").startswith("1 of")]   # a list continued on a second slide counts once
    out = []
    for look in sorted(set(looks)):
        k = looks.count(look)
        if k >= 4 and k * 3 > len(looks):
            out.append(f"deck, {version}: {k} of {len(looks)} slides use the same look ({look}). Give some of them the shape of what they "
                       "show: a process as steps (chevron_flow, roadmap), volumes as a funnel, a comparison as before_after or a chart.")
    return out


BODY_TOP_LEAD_ONE_LINE = 136   # content start under a one-line title with a lead
BODY_TOP_ONE_LINE, BODY_TOP_TWO_LINES = 112, 144   # where the content starts under a title with no lead


def body_top(d, c: dict) -> int:
    """Where the content of a slide starts. The title is at the same place on every slide. With a
    lead under it the content starts at the usual line; with no lead it starts higher and uses
    the freed height, so the slide has no empty band between its title and its content."""
    import kit
    if not c.get("title"):
        return kit.BODY_TOP
    if c.get("lead"):   # under a one-line title the lead sits closer and the content starts higher
        return BODY_TOP_LEAD_ONE_LINE if d.title_lines(c) == 1 else kit.BODY_TOP
    if d.title_lines(c) == 1:
        return BODY_TOP_ONE_LINE
    # On screen the title is set larger, so its second line ends lower and the content starts lower with it.
    return BODY_TOP_TWO_LINES + (16 if getattr(d, "big_type", False) else 0)


@contextlib.contextmanager
def body_from(y: int):
    """Draw one slide with its body area starting at y. Every layout reads the body area from
    the names BODY_Y0 and BODY_H, so the names are set for the length of one slide."""
    import kit
    # Custom layouts load as "custom_<name>"; they import BODY_Y0 as the template shows, so they are moved too.
    mods = [m for name, m in sys.modules.items() if name == "kit" or name.startswith(("library", "custom_"))]
    old = [(m, m.__dict__.get("BODY_Y0"), m.__dict__.get("BODY_H")) for m in mods]
    try:
        for m, y0, h in old:
            if y0 is not None:
                m.BODY_Y0 = y
            if h is not None:
                m.BODY_H = kit.BODY_Y1 - y
        yield
    finally:
        for m, y0, h in old:
            if y0 is not None:
                m.BODY_Y0 = y0
            if h is not None:
                m.BODY_H = h


def accents(c: dict) -> list[str]:
    """The elements of a slide that carry the accent colour, by name."""
    from library import _hot, named_in
    lid, out = c.get("layout"), []
    pick = lambda items, i, key: [str(items[i].get(key))] if isinstance(i, int) and not isinstance(i, bool) and 0 <= i < len(items) else []  # noqa: E731
    if lid in ("chevron_flow", "roadmap", "stage_steps"):
        steps = c.get("steps") or c.get("phases") or []
        out += pick(steps, _hot(c, len(steps)), "name")
    elif lid == "chart_callout":
        cats = c.get("categories") or []
        i = c.get("highlight") if isinstance(c.get("highlight"), int) else named_in(c.get("title", ""), cats)
        out += [str(cats[i])] if isinstance(i, int) and 0 <= i < len(cats) else []
    elif lid == "funnel":
        out += pick(c.get("stages") or [], c.get("highlight"), "label")
    elif lid == "numbered_takeaways":
        from library import takeaway_hot
        out += pick([p for p in c.get("points") or []], takeaway_hot(c), "headline")
    elif lid == "stage_points":
        out += pick(c.get("points") or [], (c.get("highlight") or 0) - 1, "head")
    elif lid == "flow_focus":
        steps = c.get("steps") or []
        hot = c.get("focus") if c.get("focus") and c.get("panel") else c.get("highlight")
        out += pick(steps, hot - 1 if isinstance(hot, int) else None, "name")
    elif lid == "hub_cadence":
        out += pick(c.get("cadence") or [], c["highlight"] - 1 if isinstance(c.get("highlight"), int) else None, "when")
    elif lid == "who_pays":
        i = c.get("focus_payer")
        out += [str(c["payers"][i - 1])] if isinstance(i, int) and 1 <= i <= len(c.get("payers") or []) else []
    elif lid == "org_chart" and c.get("highlight"):
        out.append(str(c["highlight"]))
    elif lid == "cause_chain":
        out += [str(c[k]) for k in ("key_cause", "key_effect") if c.get(k)]
    elif lid == "option_cards":
        out += [str(o.get("name")) for o in c.get("options") or [] if o.get("chosen")]
    elif lid == "plain_table":
        cols, rows = c.get("columns") or [], c.get("rows") or []
        if isinstance(c.get("emphasis"), int) and 1 <= c["emphasis"] <= len(cols):
            out.append(str(cols[c["emphasis"] - 1]))
        if isinstance(c.get("highlight"), int) and 1 <= c["highlight"] <= len(rows):
            out.append(str((rows[c["highlight"] - 1].get("cells") or [""])[0]))
    return [a for a in out if a and a != "None"]


def accent_notes(c: dict, n: int) -> list[str]:
    """Colour is used sparingly: the accent marks the one element the title is about. Name each
    accented element, and say when the title does not point to it or when two compete."""
    from library import points_to
    marks = accents(c)
    out = [f"slide {n} ({c.get('layout')}): the accent is on \"{m}\", but the title does not point to it. Colour only what the title is "
           "about: reword the title, move the accent, or take it off." for m in marks if not points_to(c.get("title", ""), m)]
    if c.get("layout") == "cause_chain" and not out:
        # A shared word is not enough here: the title may be about the cause while the effect is coloured, or the reverse.
        from library import _stems
        title = _stems(c.get("title", ""))
        for key, other, word in (("key_effect", "cause", "cause"), ("key_cause", "effects", "effect")):
            for row in c.get("chain") or []:
                effects = [str(e) for e in row.get("effects") or []]
                mine = c.get(key)
                if not mine or (mine not in effects if key == "key_effect" else mine != row.get("cause")):
                    continue
                rivals = [str(row.get("cause"))] if key == "key_effect" else effects
                best = max(rivals, key=lambda r: len(title & _stems(r)), default="")
                if len(title & _stems(best)) > len(title & _stems(mine)):
                    out.append(f"slide {n} (cause_chain): the accent is on the {'effect' if key == 'key_effect' else 'cause'} \"{mine}\", but the title is "
                               f"about its {word} \"{best}\". Colour what the title is about: use "
                               f"\"{'key_cause' if key == 'key_effect' else 'key_effect'}\" instead, or reword the title.")
    if len(marks) > 1:
        out.append(f"slide {n} ({c.get('layout')}): two elements carry the accent (" + ", ".join(f'"{m}"' for m in marks)
                   + "). They pull the eye in two directions; keep the one the title is about.")
    return out


NAMED_NUMBER = re.compile(r"\b(?:phase|part|step|stage|wave|round|release|version|sprint|tier|level|lot|batch|option|scenario|horizon|week|day|quarter|"
                          r"line|site|plant|unit|zone|no\.?|number)\s+\d{1,3}\b|\b[QH][1-4]\b|\bFY\s?\d{2,4}\b", re.I)


def title_figures(c: dict, made: list[dict], n: int) -> list[str]:
    """The figure a title quotes must be on the screen under it, not only in the speaker notes."""
    # What the parts of a bar are labelled with is on the slide too (whole_and_part writes each part's figure).
    body = lambda sl: (modes.numbers({k: v for k, v in sl.items() if k not in ("title", "present", "source", "part", "assumed")})  # noqa: E731
                       | modes.numbers(sl.get("parts") if isinstance(sl.get("parts"), list) else None))
    # A date in the title ("by 31 March 2027") is not a figure the slide has to prove.
    title = re.sub(r"\b\d{1,2}(?:st|nd|rd|th)?\s+(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\b|\b(?:19|20)\d\d\b", " ", str(c.get("title") or ""))
    title = NAMED_NUMBER.sub(" ", title)      # "Phase 2" names a phase; it is not a figure the slide has to show
    want = modes.numbers(title) & body(c)
    shown = set().union(*[body(m) for m in made] or [set()])
    lost = sorted(want - shown)
    if not lost:
        return []
    return [f"slide {n}, presentation version: the title quotes {', '.join(lost)}, which the pre-read slide shows but the screen does not. "
            "It was in content the screen drops. Put it in a field the screen draws, in the slide's \"present\" block."]


LAST_SPOKEN: list[str] = []   # words the last present_spec left to the presenter: information for `check`, not faults
CHART_TALK = ("lead", "footnote", "commentary")   # text on a chart slide that the presenter says instead


def present_spec(spec: dict) -> tuple[dict, list[str], list[str]]:
    """The presentation version of a pre-read spec: the new spec, the speaker
    notes for each of its slides, and anything that needs the author's attention."""
    slides, notes, problems = [], [], []
    LAST_SPOKEN.clear()
    # "presentation": "same" keeps every pre-read slide whole on screen; "simple" moves the whole
    # deck to the simpler screen layouts; the default keeps each picture and cuts its words.
    rule = spec.get("presentation") if spec.get("presentation") in ("same", "simple") else "cut"
    simple_all = rule == "simple"
    for n, c in enumerate(spec["slides"], 1):
        full = modes.notes_for(c)
        said: list[str] = []
        at = len(problems)
        over = c.get("present") if isinstance(c.get("present"), dict) else {}
        known = "type" in c or c.get("layout") in REGISTRY
        kept = modes.keep_slide(c, said, simple_all) if known and (rule == "same" or over.get("simple") is False) else None
        if kept is not None:
            # The default: the pre-read slide itself, in larger type. Wording from a "present"
            # block is checked against the same capacity as the pre-read.
            made = kept
            if over and "layout" in c:
                problems += [p.replace(f"slide {n} (", f"slide {n}, presentation version (") for p in validate(made[0], n)]
        elif "type" in c:    # a chart or table slide from build_deck.py in its simpler form: the exhibit without the side text
            if over.get("layout") in REGISTRY:
                # The author moved this slide to a library layout for the screen.
                lay = {"title": c.get("title"), "source": c.get("source"), **{k: v for k, v in over.items() if k != "simple"}}
                made = [{k: v for k, v in lay.items() if v not in (None, "")}]
                problems += [p.replace(f"slide {n} (", f"slide {n}, presentation version (") for p in validate(made[0], n)]
            elif c["type"] == "exec_summary" and rule == "cut" and over.get("simple") is not True:
                made = [{k: v for k, v in {**c, **over}.items() if k not in ("present", "simple")}]   # the summary keeps its rows
            elif c["type"] == "exec_summary" and not {k for k in over if k != "simple"} and modes.summary_slide(c):
                made = modes.summary_slide(c)
            else:
                made = [{k: v for k, v in {**c, **over}.items() if k not in ("present", "simple") and (k not in CHART_TALK or k in over)}]
                for m in made:       # the commentary is spoken, so the chart takes the width it leaves
                    if m.get("chart_layout") == "commentary" and not m.get("commentary"):
                        m["chart_layout"] = "full_width"
                        LAST_SPOKEN.append(f"slide {n} ({c.get('type')}) commentary: the presentation slide shows the chart at full width; "
                                           "its commentary is only in the speaker notes." + modes.SPOKEN)
            problems += [p for m in made if "layout" in m and m.get("layout", "").startswith("stage_") for p in validate(m, n, "present")]
        elif c.get("layout") in REGISTRY:
            made = modes.to_present(c, REGISTRY[c["layout"]], said, simple=simple_all or (rule == "same" and not modes.simple_asked(c)))
            problems += [p for m in made for p in validate(m, n, "present")]
        problems += [f"slide {n} {m}" for m in said if not m.endswith(modes.SPOKEN)]
        LAST_SPOKEN.extend(f"slide {n} {m}" for m in said if m.endswith(modes.SPOKEN))
        problems[at:] = scaled_note(c, n, problems[at:])
        if kept is None and "type" not in c and c.get("layout") not in REGISTRY:
            made = [c]
        problems += modes.same_story(c, made, n)
        if "layout" in c:
            problems += title_figures(c, made, n)
        slides += made
        notes += [full] + ["(Continued from the previous slide.)\n\n" + full] * (len(made) - 1)
    problems += one_look(slides, "presentation version")
    if spec.get("_assumed_text") and notes:
        notes[-1] = (notes[-1] + "\n\nAssumed figures in this deck (not measured):\n" + spec["_assumed_text"]).strip()
    return {**spec, "slides": slides}, notes, problems


def screen_titles(spec: dict) -> list[str]:
    """Advice, not a fault: a screen title that will not stay on one line. Write a shorter one
    in the slide's "present" block; a wrapped title still starts at the same place."""
    out = []
    for n, c in enumerate(spec.get("slides") or [], 1):
        over = c.get("present")
        titles = [o.get("title") or c.get("title") for o in (over if isinstance(over, list) else [over or {}])]
        for t in titles:
            if t and kit.bold_lines(t, kit.BODY_W, modes.P_TITLE) > 1:   # by printed width, as the builder decides it
                out.append(f"slide {n}: the title has {len(t)} characters and wraps on screen (one line holds about {modes.SCREEN_TITLE_CHARS}). "
                           "Give a shorter \"title\" in its \"present\" block.")
    return out


INFO = " Nothing to fix: the pre-read keeps them all on one slide."   # ends a line that reports and asks for nothing


def content_notes(spec: dict) -> list[str]:
    """What the slides say, checked slide by slide: a figure that lost its qualifier, a chart that
    does not show the figure its title states, a closing ask that is one decision cut in parts."""
    import checks
    import draft_checks
    library_deck = any("layout" in c and "type" not in c for c in spec.get("slides") or [])
    out = []
    for n, c in enumerate(spec.get("slides") or [], 1):
        # The storyline critic and the audit of the built deck both reject this, so say it before the build.
        for where, title in (("", c.get("title")), (", presentation version", (c.get("present") or {}).get("title") if isinstance(c.get("present"), dict) else None)):
            plain = re.sub(r"\d\s*[–:-]\s*\d", "", str(title or ""))
            if (c.get("layout") or c.get("type")) not in ("cover", "cover_split", "cover_hero") and re.search(r":|—|–", plain):
                out.append(f"slide {n}{where}: the title is split by a colon or a dash (\"{str(title)[:60]}\"). Write it as one plain sentence: "
                           "say the point, not a label and then the point.")
        out += checks.qualifier_notes(c, n) + checks.title_proof_notes(c, n) + checks.ask_notes(c, n, library_deck) + checks.padding_notes(c, n)
        out += draft_checks.content_notes(c, n)
    return out


def check(spec: dict, spec_dir: Path | None = None) -> list[str]:
    """Everything `check` reports: content against capacity in both versions, assumed figures,
    what the slides say against their titles and the brief, and what the layouts notice only
    when they draw (an area left empty, text that may not fit)."""
    import tempfile
    import checks
    import draft_checks
    only_read = pre_read_only(spec)
    brief = brief_text(spec, spec_dir)
    probs = draft_checks.handover_problems(spec, bool(brief)) + assumed_problems(spec) + brief_problems(spec) + content_notes(spec)
    data = data_text(spec, spec_dir)
    given = (brief or "") + ("\n" + data if data else "")     # where a figure may come from: the brief and the data files
    probs += draft_checks.derived_problems(spec, given or brief) + draft_checks.term_notes(spec, brief)
    if brief:
        probs += checks.brief_text_problems(spec, brief)[0] + draft_checks.figure_problems(spec, given) + draft_checks.few_more_notes(spec, brief)
    spec = with_assumed(spec)
    probs += [p for i, sl in enumerate(spec["slides"], 1) if "type" not in sl for p in validate(sl, i)]
    probs += [p for i, sl in enumerate(spec["slides"], 1) if "layout" in sl for p in accent_notes(sl, i)]
    probs += one_look(spec["slides"], "pre-read") + ([] if only_read else present_spec(spec)[2])
    probs += checks.no_picture_problems(spec["slides"], {e["id"] for e in all_entries()})
    import icons
    probs += icons.undecided_notes([sl for sl in spec["slides"] if sl.get("layout") in REGISTRY])
    if not spec.get("words_in_boxes_ok"):
        probs += checks.boxes_notes(spec["slides"], "pre-read")
    probs += checks.variety_notes(spec)
    probs += checks.section_notes(spec)
    probs += checks.backup_notes(spec)
    if not any("unknown layout" in p or "required, but missing" in p for p in probs):
        import contextlib
        import io
        said = io.StringIO()   # the chart builder prints as it goes; only its "check:" lines belong in the answer
        with tempfile.TemporaryDirectory() as tmp:
            try:
                with contextlib.redirect_stdout(said):
                    done = build_both(spec, Path(tmp) / "deck.pptx", strict=False, spec_dir=spec_dir)
                probs += [ln.split("check:", 1)[1].strip() for ln in said.getvalue().splitlines() if "check:" in ln]
                for m, (_, notes) in done.items():
                    tag = "pre-read" if m == "read" else "presentation version"
                    for w in notes:
                        w = w if "presentation version" in w or "pre-read" in w else re.sub(r"^(slide \d+)", rf"\1, {tag}", w)
                        if w not in probs:
                            probs.append(w)
            except SystemExit as e:
                probs.append(str(e))
            except SpecError as e:
                probs.append(str(e))
            except ValueError as e:
                # The chart builder stops at the first slide that does not fit; list what it said instead of a traceback.
                probs += [ln.strip() for ln in str(e).splitlines()[1:] if ln.strip() and ln.strip() not in probs] or [str(e)]
    return list(dict.fromkeys(probs))


def read_spec(spec: dict) -> dict:
    return {**spec, "slides": [{k: v for k, v in c.items() if k != "present"} for c in spec["slides"]]}


def _lines(txt: str, width: float, size: float, bold: bool, font: str = "Calibri") -> int:
    """Lines a paragraph takes in a box `width` px wide, from the stored character widths. A text that fits takes
    one; one that wraps loses about a tenth of each line to the words that do not fit on it."""
    total = 0
    for part in str(txt).replace("\v", "\n").split("\n"):
        w = kit.bold_width(part, size, font) * (1 if bold else 0.93)
        total += 1 if w <= width else math.ceil(w / (width * 0.9))
    return max(1, total)


def _would_touch(slide, sh, more: float) -> bool:
    """Would this text, `more` px taller than its box, reach another shape? It grows away from its anchor: down
    from the top, up from the bottom, both ways from the middle. Shapes it already lies on (a band behind a row, a
    bar under its label) do not count, because it is meant to be there."""
    from pptx.enum.text import MSO_ANCHOR
    px = lambda v: (v or 0) / 9525   # noqa: E731
    x0, y0, x1, y1 = px(sh.left), px(sh.top), px(sh.left) + px(sh.width), px(sh.top) + px(sh.height)
    anchor = sh.text_frame.vertical_anchor
    up = more if anchor == MSO_ANCHOR.BOTTOM else more / 2 if anchor == MSO_ANCHOR.MIDDLE else 0
    strips = [(y0 - up, y0), (y1, y1 + more - up)]
    if y1 + more - up > 672:                       # the source line and the page number stand below this
        return True
    for other in slide.shapes:
        if other is sh or other.top is None:
            continue
        a0, b0, a1, b1 = px(other.left), px(other.top), px(other.left) + px(other.width), px(other.top) + px(other.height)
        if a1 <= x0 + 2 or a0 >= x1 - 2:
            continue                                # beside it, not above or below
        if b0 < y1 - 2 and b1 > y0 + 2:
            continue                                # already under or behind the text: a band, a bar, a cell fill
        if any(b0 < hi - 1 and b1 > lo + 1 for lo, hi in strips if hi - lo > 1):
            return True
    return False


def _grow_chart_text(slide, qn) -> int:
    """Chart slides are drawn at reading sizes in boxes sized for them. Their text is set to the projected sizes
    afterwards, and the boxes do not move: a text that would then take more lines than it was given prints over
    its neighbour. Such a text keeps its reading size, and the caller says so. Returns how many were kept."""
    stay = set()            # reading sizes of which one text would wrap: every text of that size stays, so one kind of text has one size
    import build_deck
    chrome = [sh for sh in slide.shapes if sh.top is not None and not build_deck.TITLE_RULE_Y <= sh.top < build_deck.CONTENT_BOTTOM]
    fixed = []
    if slide.name == "chart_layout":
        # A full-width or commentary chart is drawn once, at 18 and 20 pt, with its lines already broken: only the
        # title, the source line and the page number take the projected sizes.
        import build_deck
        fixed = [sh for sh in slide.shapes if sh.top is not None and build_deck.TITLE_RULE_Y <= sh.top < build_deck.CONTENT_BOTTOM]
    for sh in slide.shapes:
        if not (getattr(sh, "has_text_frame", False) and sh.width and sh.text_frame.word_wrap is not False) or sh in fixed or sh in chrome:
            continue
        width, room = sh.width / 9525 - 8, (sh.height or 0) / 9525
        need, wrapped, last, broken = 0.0, set(), 0.0, False
        for para in sh.text_frame.paragraphs:
            txt = "".join(r.text for r in para.runs)
            sizes = [r.font.size.pt for r in para.runs if r.font.size]
            need += sum(v.pt for v in (para.space_before, para.space_after) if v is not None and hasattr(v, "pt")) / 0.75
            # A line is the font's own height (about 1.22 of its size) times the paragraph's line spacing.
            tall = 1.22 * (para.line_spacing if isinstance(para.line_spacing, float) else 1.0) / 0.75
            if not txt.strip() or not sizes:
                need += last * tall                  # an empty paragraph is a line of space
                continue
            bold = any(r.font.bold for r in para.runs)
            font = next((r.font.name for r in para.runs if r.font.name and not r.font.name.startswith("+")), None) or "Calibri"
            now, then = max(sizes), modes.up(max(sizes))
            lines, last = _lines(txt, width, then, bold, font), then
            need += lines * then * tall
            word = max((kit.bold_width(w_, then, font) * (1 if bold else 0.93) for w_ in txt.split()), default=0)
            if then > now and now < 22 and (lines > _lines(txt, width, now, bold, font) or word > width):
                wrapped.add(round(now * 100))
                broken = broken or word > width      # a word that no longer fits its box is cut in two wherever it stands
        # A text that wraps inside a box with room for it (a table cell in a tall row) harms nothing, and neither
        # does one that leaves its box into empty space. Only one that would reach what is drawn beside it holds
        # its size back.
        if wrapped and (broken or (need > room + 4 and _would_touch(slide, sh, need - room))):
            stay |= wrapped
    for sh in slide.shapes:
        if sh in fixed:
            continue
        for el in sh._element.iter(qn("a:rPr"), qn("a:endParaRPr"), qn("a:defRPr")):
            if el.get("sz") and (int(el.get("sz")) not in stay or sh in chrome):
                el.set("sz", str(int(modes.up(int(el.get("sz")) / 100) * 100)))
    return len(stay)


def _fit_source(slide):
    """The source line of a chart slide has one line's height at the foot. Projected larger it can need two: it then
    starts one line higher, so it ends where it always ends, and the exhibit above gives it that room."""
    import build_deck
    from pptx.util import Emu, Inches
    foot = next((sh for sh in slide.shapes if sh.has_text_frame and sh.top is not None and sh.top >= build_deck.CONTENT_BOTTOM
                 and sh.width > build_deck.CONTENT_W * 0.5 and sh.text_frame.text.strip()), None)
    if foot is None:
        return
    run = next((r for p in foot.text_frame.paragraphs for r in p.runs if r.font.size), None)
    size = run.font.size.pt if run else 10
    lines = min(3, kit.est_lines(foot.text_frame.text.strip(), foot.width / 9525 - 8, size, False))
    if lines < 2:
        return
    more = int((lines - 1) * size * 1.2 / 0.75 * 9525)
    lowest = max((sh.top + sh.height for sh in slide.shapes if sh is not foot and sh.top is not None and sh.height
                  and build_deck.TITLE_RULE_Y < sh.top < build_deck.CONTENT_BOTTOM), default=0)
    over = lowest - (foot.top - more - Inches(0.08))
    if over > 0:                                   # before the source line moves, or it would be moved with the exhibit
        build_deck._move_content(slide, build_deck.BODY_TOP, build_deck.BODY_TOP, build_deck.CONTENT_BOTTOM, build_deck.CONTENT_BOTTOM - over)
    foot.top, foot.height = Emu(foot.top - more), Emu(foot.height + more)


def _clear_tall_title(slide):
    """A chart slide's title grows with the projected type and its body does not move. When the larger title
    takes two lines it ends just above the body, so the body gives it a little room."""
    import build_deck
    from pptx.util import Inches
    titled = [sh for sh in slide.shapes if sh.has_text_frame and sh.top is not None and sh.top < build_deck.TITLE_RULE_Y - Inches(0.2)
              and sh.width > build_deck.CONTENT_W * 0.8 and sh.text_frame.text.strip()]
    if not titled:
        return
    title = titled[0]
    run = next((r for p in title.text_frame.paragraphs for r in p.runs if r.font.size), None)
    size = run.font.size.pt if run else modes.up(24)
    font = (run.font.name if run and run.font.name and not run.font.name.startswith("+") else None) or "Calibri"
    if kit.bold_lines(title.text_frame.text.strip(), title.width / 9525, size, font) >= 2:
        build_deck._move_content(slide, build_deck.BODY_TOP, build_deck.BODY_TOP + Inches(0.16), build_deck.CONTENT_BOTTOM, build_deck.CONTENT_BOTTOM)


def _finish_present(path: Path, notes: list[str], chart_slides: set[int] = frozenset()):
    """Write the speaker notes. Slides drawn by build_deck.py (chart_slides,
    0-based) are set in reading sizes, so their text is moved to the projected
    sizes here; native charts get projected label sizes on every slide."""
    from pptx import Presentation
    from pptx.oxml.ns import qn
    from pptx.util import Pt
    prs = Presentation(str(path))
    for i, (slide, note) in enumerate(zip(prs.slides, notes)):
        if note:
            slide.notes_slide.notes_text_frame.text = note
        for sh in slide.shapes:
            if getattr(sh, "has_chart", False):
                # A small chart (one panel of several) has no room for labels at the full projected size: a label
                # such as "87%" breaks in two. It takes the smaller projected size.
                aim = modes.P_BODY if sh.height >= 1828800 else 14
                if sh.chart.font.size is None or sh.chart.font.size < Pt(aim):
                    sh.chart.font.size = Pt(aim)
                for el in sh.chart._chartSpace.iter(qn("a:defRPr"), qn("a:rPr")):
                    if el.get("sz") and int(el.get("sz")) < aim * 100:
                        el.set("sz", str(aim * 100))
        if i in chart_slides:
            kept = _grow_chart_text(slide, qn)
            if kept:
                LAST_SPOKEN.append(f"slide {i + 1}, presentation version: {kept} of this chart slide's text sizes stay as in the pre-read, "
                                   "because at the projected size a text would wrap onto the line below it. Shorten the longest texts in the "
                                   "slide's \"present\" block to have them projected larger.")
            _clear_tall_title(slide)
            _fit_source(slide)
            if not str(getattr(slide, "name", "") or "").startswith("chart"):
                sys.modules["build_deck"]._snap_gaps(slide)
    prs.save(str(path))


def _build_mixed(spec: dict, out: Path, theme: str | None, spec_dir: Path, present: bool):
    """Decks with chart slides ("type") go through build_deck.py, which reads a spec file."""
    import tempfile
    sys.path.insert(0, str(HERE.parent / "scripts"))
    import build_deck
    import build_layouts as shared   # the copy build_deck.py imports, which may differ from __main__
    fd, name = tempfile.mkstemp(suffix=".json", prefix=".spec-", dir=spec_dir)
    os.close(fd)   # Windows cannot delete a file that still has an open handle
    tmp = Path(name)
    old, old_validate = shared.Deck, shared.validate
    kit.LAST_WARNINGS = []
    try:
        tmp.write_text(json.dumps(spec, ensure_ascii=False), encoding="utf-8")
        shared.Deck = modes.PresentDeck if present else old
        if present:
            # The projected slides were already checked against the projected capacity
            # (present_spec), and anything too long is reported by name. build_deck.py
            # would check them again against the reading capacity and stop without a deck.
            shared.validate = lambda *a, **k: []
        build_deck.build_from_spec(tmp, out, theme or spec.get("theme") or "white_teal")
    finally:
        shared.Deck, shared.validate = old, old_validate
        tmp.unlink(missing_ok=True)
    return list(getattr(kit, "LAST_WARNINGS", []))


def build_mode(spec: dict, out: Path, mode: str = "read", strict: bool = True, spec_dir: Path | None = None) -> tuple[Path, list[str]]:
    """Build one version of a deck. mode "read" is the pre-read, "present" the presentation."""
    bad = assumed_problems(spec)
    if bad and strict:
        raise SystemExit("Assumed figures are not marked correctly:\n  " + "\n  ".join(bad))
    # Each version works on its own copy. Drawing rewrites a slide in place (a highlight written as a flag on an item
    # becomes the number the layout reads), and the copy the pre-read had changed reached the presentation version
    # without its highlight.
    import copy as _copy
    spec = with_assumed(_copy.deepcopy(spec), mode)
    if spec.get("logo"):
        # The logo is named from the spec's folder; from here on every builder reads one absolute path.
        lg = {"file": spec["logo"]} if isinstance(spec["logo"], str) else dict(spec["logo"])
        if lg.get("file") and not Path(str(lg["file"])).is_absolute():
            lg["file"] = str((spec_dir or Path.cwd()) / str(lg["file"]))
        spec["logo"] = lg
    mixed = any("type" in sl for sl in spec["slides"])
    if mode == "read":
        made, notes, problems = read_spec(spec), None, one_look(spec["slides"], "pre-read")
    else:
        made, notes, problems = present_spec(spec)
    if mixed:
        warnings = _build_mixed(made, out, spec.get("theme"), spec_dir or Path.cwd(), mode == "present")
    else:
        out, warnings = build(made, out, strict=strict and mode == "read", deck_class=modes.PresentDeck if mode == "present" else Deck)
    if notes is None and any(modes.own_notes(c) for c in made["slides"]):
        # The presenter's own notes are in the pre-read file as well, so either file can be presented from.
        from pptx import Presentation
        prs = Presentation(str(out))
        for slide, c in zip(prs.slides, made["slides"]):
            if modes.own_notes(c):
                slide.notes_slide.notes_text_frame.text = modes.own_notes(c)
        prs.save(str(out))
    if notes is not None:
        _finish_present(out, notes, {i for i, c in enumerate(made["slides"]) if "type" in c})
    elif spec.get("_assumed_text") and not spec.get("assumed_appendix"):
        from pptx import Presentation
        prs = Presentation(str(out))
        if len(prs.slides):
            tf = prs.slides[len(prs.slides) - 1].notes_slide.notes_text_frame
            tf.text = (tf.text + "\n\nAssumed figures in this deck (not measured):\n" + spec["_assumed_text"]).strip()
            prs.save(str(out))
    return out, bad + problems + [w for w in warnings if w not in problems]


def both_paths(out: Path) -> tuple[Path, Path]:
    stem = out.with_suffix("")
    return Path(f"{stem}-pre-read.pptx"), Path(f"{stem}-presentation.pptx")


def build_both(spec: dict, out: Path, strict: bool = True, spec_dir: Path | None = None) -> dict:
    """Every brief gets both versions: the pre-read to send and the presentation to show."""
    read_out, present_out = both_paths(Path(out))
    # A slide can fit the pre-read and not the screen, where type is larger. Both versions are tried before anything
    # is refused, so one run names every slide that does not fit and says in which version.
    refused, read_notes = [], []
    try:
        _, read_notes = build_mode(spec, read_out, "read", strict, spec_dir)
    except SpecError as e:
        refused.append("In the pre-read:\n  " + str(e))
    if pre_read_only(spec):   # the person asked for the pre-read alone, so the screen version is not built or checked
        if refused:
            raise SpecError(refused[0].split("\n  ", 1)[1])
        return {"read": (read_out, read_notes)}
    try:
        _, present_notes = build_mode(spec, present_out, "present", strict, spec_dir)
    except SpecError as e:
        refused.append("In the presentation version (larger type, so a slide can fit the pre-read and not the screen; "
                       "shorten the text in the slide's \"present\" block or in the slide):\n  " + str(e))
    if refused:
        raise SpecError("\n".join(refused))
    return {"read": (read_out, read_notes), "present": (present_out, present_notes)}


def load_spec(path: Path) -> dict:
    """The spec file as a dict with a list of slides, or a plain message saying what is wrong with it."""
    try:
        spec = json.loads(path.read_text(encoding="utf-8-sig"))
    except FileNotFoundError:
        raise SystemExit(f"There is no spec file at {path}.")
    except json.JSONDecodeError as e:
        raise SystemExit(f"{path.name} is not valid JSON: {e.msg} at line {e.lineno}, column {e.colno}.")
    if isinstance(spec, list) and all(isinstance(c, dict) for c in spec):
        spec = {"slides": spec}                    # a bare list of slides is a deck
    if not isinstance(spec, dict) or not isinstance(spec.get("slides"), list) or not spec["slides"]:
        raise SystemExit(f"{path.name}: a spec is an object with a \"slides\" list of at least one slide.")
    bad = [i for i, c in enumerate(spec["slides"], 1) if not isinstance(c, dict) or not (c.get("layout") or c.get("type"))]
    if bad:
        raise SystemExit(f"{path.name}: slide {', '.join(map(str, bad))} has no \"layout\" (or \"type\"). Every slide is an object that names one.")
    return spec


def spec_fault(spec: dict, exc: Exception) -> str:
    """For an error raised outside the drawing: the slides whose values could explain it."""
    out = []
    for n, c in enumerate(spec.get("slides") or [], 1):
        line = draw_fault(c, n, exc)
        if "could not be drawn" not in line and "needs it." not in line.split(":")[0]:
            out.append(line)
    return "\n  ".join(out[:6]) or (f"{type(exc).__name__}: {exc}. A field holds a value of the wrong kind (a number where a text belongs, "
                                    "or the other way round); compare the slide with its example in layouts/CATALOG.md.")


class SpecError(ValueError):
    """A slide whose content cannot be drawn, said in words the author can act on."""


DRAW_ERRORS = (KeyError, TypeError, AttributeError, IndexError, ZeroDivisionError, ValueError)


def _walk(v, path=""):
    if isinstance(v, dict):
        for k, x in v.items():
            if k != "present":
                yield from _walk(x, f"{path}.{k}" if path else k)
    elif isinstance(v, list):
        yield path, v
        for i, x in enumerate(v):
            yield from _walk(x, f"{path}[{i}]")
    else:
        yield path, v


def draw_fault(c: dict, n: int, exc: Exception) -> str:
    """Why a slide could not be drawn, naming the slide and the field instead of a Python traceback."""
    lid = c.get("layout") or c.get("type")
    head = f"slide {n} ({lid})"
    found = []
    if isinstance(exc, KeyError) and exc.args and isinstance(exc.args[0], str):
        key = exc.args[0]
        for path, v in _walk(c):
            if isinstance(v, list) and v and all(isinstance(x, dict) for x in v):
                miss = [i for i, x in enumerate(v) if x.get(key) in (None, "")]
                if miss and (len(miss) < len(v) or key in (REGISTRY.get(lid, {}).get("slots", {}).get(path.split(".")[-1], {}).get("fields") or {})):
                    found += [f"{path}[{i}].{key}: missing, and the drawing needs it" for i in miss]
        if not found:
            found.append(f"\"{key}\": missing, and the drawing needs it")
    else:
        for path, v in _walk(c):
            if v is None:
                found.append(f"{path}: is null. Give it a value or leave the field out")
            elif isinstance(v, list) and v and all(isinstance(x, list) for x in v) and len({len(x) for x in v}) > 1:
                found.append(f"{path}: its rows have {sorted({len(x) for x in v})} items; give every row the same number")
            elif isinstance(v, list) and v and all(isinstance(x, dict) for x in v):
                # a number where the others give a text, or the other way round
                for k in {k for x in v for k in x}:
                    kinds = {i: type(x.get(k)) for i, x in enumerate(v) if x.get(k) is not None and not isinstance(x.get(k), bool)}
                    if len(set(kinds.values()) - {int, float}) + bool(set(kinds.values()) & {int, float}) > 1:
                        odd = [i for i, ty in kinds.items() if list(kinds.values()).count(ty) == 1]
                        found += [f"{path}[{i}].{k}: is a {kinds[i].__name__}, unlike the other items" for i in odd]
        if not found and isinstance(exc, ValueError) and str(exc).startswith(f"{lid}:"):
            found.append("does not fit. " + str(exc).split(":", 1)[1].strip())      # the layout's own words for what to change, in full
            return "; ".join(f"{head} {f}" for f in found[:4])
        if not found:
            what = str(exc).strip() or type(exc).__name__
            found.append(f"could not be drawn ({type(exc).__name__}: {what[:120]}). Compare its fields with `limits {lid}` and the example in layouts/CATALOG.md")
    return "; ".join(f"{head} {f}" for f in found[:4]) + "."


def draw_slide(d, s, c: dict, n: int):
    try:
        normalize_highlight(c, n)
        if hasattr(d, "_kinds"):
            d._kinds = []
        REGISTRY[c["layout"]]["fn"](d, s, c)
        if hasattr(d, "level_text"):
            d.level_text()
    except SpecError:
        raise
    except DRAW_ERRORS as exc:
        raise SpecError(draw_fault(c, n, exc)) from exc


def build(spec: dict, out: Path, strict: bool = True, deck_class=Deck) -> tuple[Path, list[str]]:
    import checks
    import kit
    mode = getattr(deck_class, "mode", "read")
    problems = [p for i, c in enumerate(spec["slides"], 1) for p in validate(c, i, mode)]
    if problems and strict:
        raise SystemExit("Content does not fit:\n  " + "\n  ".join(problems))
    d = deck_class(spec.get("theme"))
    d.assumed_ok = spec.get("assumed_figures") is True
    try:
        d.settings(spec)
    except ValueError as e:
        raise SpecError(str(e)) from e
    refused = []
    for n, c in enumerate(spec["slides"], 1):
        s = d.slide()
        y0 = body_top(d, c)
        try:
            with body_from(y0):
                draw_slide(d, s, c, n)
        except SpecError as e:
            # Every slide that cannot be drawn is named in one run, and the slides that can are still checked, so the
            # author does not fix one slide only to meet the next refusal on the run after.
            refused.append(str(e))
            continue
        if c["layout"] in checks.SPACE_CHECKED and not any(w.startswith(f"slide {d._n}:") and "empty" in w for w in d.warnings):
            for note in checks.space_notes(s, lambda v: v / kit.EMU_PER_PX, y0, kit.BODY_Y1):
                d.advise(f"({c['layout']}) {note}")
    if refused:
        also = [w for w in d.warnings if w not in refused]
        raise SpecError("\n  ".join(refused + ([f"On the slides that can be drawn ({len(also)} notes):"] + also if also else [])))
    d.save(out)
    # The presentation was checked slide by slide against the screen capacity before it was drawn
    # (present_spec), under the pre-read's slide numbers; it is not reported a second time here.
    return out, ([] if mode == "present" else problems) + d.warnings


def gallery_slide(lid: str) -> dict:
    """A layout's example, with its example wording for the presentation version."""
    e = REGISTRY[lid]
    c = {"layout": lid, **e["example"]}
    if e.get("present_example"):
        c["present"] = e["present_example"]
    return c


# --------------------------------------------------------------- catalog
def public(entry: dict) -> dict:
    out = {k: v for k, v in entry.items() if k != "fn"}
    # On screen a slide is the pre-read slide in larger type. "simple" says what the simpler
    # screen version holds, for a slide too dense for a room or an author who asks for it.
    out["screen"] = "Same slide, larger type"
    if entry["id"] in modes.STAGE_NOTE:
        out["simple"] = "Becomes " + modes.STAGE_NOTE[entry["id"]]
    elif entry.get("family") != "Presentation":
        ps = modes.present_slots(entry)
        out["simple"] = holds({"slots": ps})
        out["simple_slots"] = ps
    return out


def _cap(slot: dict | None) -> str:
    if slot is None:
        return "not shown (spoken)"
    bits = []
    if slot.get("max_chars"):
        bits.append(f"{slot['max_chars']} characters")
    if slot.get("max_items"):
        lo = slot.get("min_items")
        bits.append(f"{lo}-{slot['max_items']} items" if lo and lo != slot["max_items"] else f"up to {slot['max_items']} items")
    if slot.get("item_chars"):
        bits.append(f"{slot['item_chars']} characters each")
    for k, v in (slot.get("fields") or {}).items():
        bits.append(f"{k} {v}" if v else (f"{k} not shown" if v == 0 else k))
    for k, (mx, cap) in (slot.get("sub") or {}).items():
        bits.append(f"{k}: {mx} x {cap}" if mx else f"{k} not shown")
    return ", ".join(bits) or (slot.get("note") or slot["type"])[:54]


def limits(lid: str) -> str:
    """What every field of a layout holds, in the pre-read and in the presentation version. The presentation keeps the
    picture and its larger type leaves less room for words, so its limits are smaller."""
    e = REGISTRY[lid]
    lines = [f"{lid}: {e['name']}", f"{'field':<16}{'pre-read':<66}presentation version"]
    staged = lid in modes.STAGE_NOTE
    ps = modes.present_slots(e)
    for name, slot in e["slots"].items():
        if name in ("part", "assumed"):
            continue
        screen = _cap(ps.get(name))
        lines.append(f"{name:<16}{_cap(slot):<66}{screen}")
    if staged:
        lines.append("The simpler screen version is " + modes.STAGE_NOTE[lid])
    if is_custom(lid) and any(s.get("screen") is None for k, s in e["slots"].items() if k not in COMMON):
        lines.append("The presentation limits of this custom layout are worked out from its pre-read limits. Where the drawing holds more or "
                     "less on screen, write them on the field: S(..., screen=\"same\") or S(..., screen={\"max_chars\": ...}).")
    lines.append(f"A slide of more than {modes.DENSE_WORDS} words takes the simpler screen version, and the build says so. "
                 "Ask for it on one slide with \"present\": {\"simple\": true}.")
    return "\n".join(lines)


def chart_limits(lid: str) -> str:
    """What is known about a chart or table layout ("type" slides, drawn by scripts/build_deck.py): what it holds,
    the rows of references/spec-fields.md that name it, and where a full example is."""
    entry = next((e for e in all_entries() if e["id"] == lid and e.get("engine") != "layouts"), None)
    if not entry:
        raise SystemExit(f"Unknown layout '{lid}'. Run 'suggest' or read layouts/CATALOG.md.")
    lines = [f"{lid}: {entry['name']} (a chart or table layout: write \"type\": \"{lid}\", not \"layout\")",
             f"holds: {entry.get('holds') or 'see the example'}", f"use when: {entry.get('use_when', '')}", f"not when: {entry.get('avoid_when', '')}"]
    ref = HERE.parent / "references" / "spec-fields.md"
    rows = [ln for ln in ref.read_text(encoding="utf-8").splitlines() if ln.startswith("|") and f"`{lid}`" in ln] if ref.exists() else []
    if rows:
        lines.append("fields that name it in references/spec-fields.md:")
        for ln in rows[:14]:
            cells = [x.strip() for x in ln.strip("|").split("|")]
            lines.append(f"  {cells[0]}: {cells[-1][:230]}")
    lines.append(f"A full example of every chart and table layout is in examples/ (search the spec files for \"type\": \"{lid}\"). "
                 "Its text has no character limits of its own: build both versions and look at the slide, and on screen a text that "
                 "would leave its box keeps its pre-read size, which check reports.")
    return "\n".join(lines)


def all_entries() -> list[dict]:
    return [public(e) for e in REGISTRY.values()] + builder_layouts()


def is_custom(layout_id: str) -> bool:
    """A layout saved in layouts/custom/ for one deck, not part of the shared library."""
    fn = REGISTRY.get(layout_id, {}).get("fn")
    return bool(fn) and str(getattr(fn, "__module__", "")).startswith("custom_")


def write_catalog():
    # The tracked catalog lists the shared library only. A deck's own layouts in layouts/custom/ are
    # found by `suggest` and `limits` as usual, and never change the files under version control.
    entries = [e for e in all_entries() if not is_custom(e["id"])]
    (HERE / "catalog.json").write_text(json.dumps(entries, indent=1, ensure_ascii=False) + "\n")
    lines = ["# Layout catalog", "",
             "Generated by `python3 layouts/build_layouts.py catalog`. Do not edit by hand.", "",
             f"{len(entries)} layouts. Engine `layouts` is drawn by `layouts/build_layouts.py`; "
             "engine `build_deck` is drawn by `scripts/build_deck.py` (use `--theme warm_teal` to match).", "",
             "The presentation version of a slide is the same slide in larger type. The last-but-one column is the "
             "what it holds on screen, where larger type leaves less room; \"Becomes ...\" names the simpler layout a slide takes only when it is too dense for a room or its author asks for it.", ""]
    fams: dict[str, list[dict]] = {}
    for e in entries:
        fams.setdefault(e["family"], []).append(e)
    for fam, es in fams.items():
        lines += [f"## {fam}", "", "| Layout | The question it answers | Use when | Not when | Holds (pre-read and screen) | Simpler screen version | Engine |", "|---|---|---|---|---|---|---|"]
        for e in es:
            lines.append(f"| `{e['id']}` {e['name']} | {e['answers']} | {e['use_when']} | {e['avoid_when']} | {holds(e)} | {e.get('simple', 'same slide')} | {e['engine']} |")
        lines.append("")
    (HERE / "CATALOG.md").write_text("\n".join(lines))
    return len(entries)


def holds(e: dict) -> str:
    if "holds" in e:
        return e["holds"]
    bits = []
    for name, slot in e["slots"].items():
        if slot["type"] in ("list", "strings", "card", "branch") and slot.get("max_items"):
            lo = slot.get("min_items")
            bits.append(f"{name} {lo}-{slot['max_items']}" if lo and lo != slot["max_items"] else f"{name} {'up to ' if not lo else ''}{slot['max_items']}")
    return ", ".join(bits) or "text only"


STOP = set("a an the is are was of to in on for and or what how who which do does did we it this that with by at be as from our us you i "
           "have has had many much two three four five six could would should can will go goes going get gets there their them they "
           "these those than then so if not no about into over per".split())
# What a plain question means in the words the catalog uses. "How have loans grown" has no word of any description in it,
# so the nouns decided and a Venn came first; the verb says it is a trend.
MEANS = [(r"\b(?:grow\w*|grew|increas\w*|decreas\w*|declin\w*|fall\w*|fell|ris(?:e|en|ing)|rose|trend\w*|since|over the (?:year|month|quarter)s?)\b", "changed time"),
         (r"\b(?:split|divid\w*|allocat\w*|break ?down|made up|composition|spent|spend)\b", "share mix whole part"),
         (r"\b(?:next steps?|actions?|owns?|owners?|by when)\b", "need who does when"),
         (r"\b(?:plan|schedule|timeline|calendar|months?|weeks?|quarters?)\b.{0,30}\b(?:next|coming|ahead)\b|\b(?:next|coming)\b.{0,30}\b(?:months?|weeks?|quarters?)\b|\bschedule|timeline\b", "task runs when happens"),
         (r"\b(?:most|biggest|largest|highest|lowest|smallest|top|worst)\b", "rank highest lowest"),
         (r"\b(?:choose|chose|choice|select|pick|prefer|recommend\w*|best|should we (?:use|buy|take|go)|which (?:option|supplier|vendor|partner|tool|route|plan|site))\b",
          "options consider win compare criterion"),
         (r"\b(?:differ\w*|versus|vs|against each other|side by side)\b", "options compare criterion measures"),
         (r"\bwho does what\b|\b(?:responsib\w*|accountab\w*|roles?)\b", "responsible accountable consulted informed role does"),
         (r"\brisks?\b|\bgo wrong\b", "wrong risk"),
         (r"\bhow many\b|\bhow much\b", "figure number")]
TWO_ASK = re.compile(r"\b(?:two|both) (?:options?|plans?|routes?|suppliers?|vendors?|offers?|choices|alternatives|bids|sites|tools)\b|\beither\b"
                     r"|\b(?:lease|rent|build|make|buy|partner|keep|replace|repair|hire|outsource|insource|stay|move) or "
                     r"(?:lease|rent|build|make|buy|partner|keep|replace|repair|hire|outsource|insource|stay|move)\b", re.I)
# Covers, dividers and the thank-you slide answer a question about the deck, never one about its content.
FURNITURE = {"cover_hero", "cover_split", "cover", "section_divider", "thank_you", "appendix_divider", "agenda"}
FURNITURE_ASK = re.compile(r"\b(?:cover|opening|title slide|first slide|divider|section|agenda|thank|closing slide|last slide)\b", re.I)


SUMMARY_ASK = re.compile(r"\b(summary|summarise|summarize|one slide|single slide|one page|whole story|overview)\b", re.IGNORECASE)


def words(t: str) -> set[str]:
    return {w.rstrip("s") for w in re.findall(r"[a-z0-9]+", t.lower()) if w not in STOP and len(w) > 1}


EACH_ASK = re.compile(r"\b(?:compare[sd]?|side by side|(?:where|how far|what stage|status|progress|standing)\b.{0,40}\b(?:each|every)"
                      r"|(?:each|every)\b.{0,40}\b(?:stand|stands|got|reached|delivered|status)|who owns (?:each|every|which)"
                      r"|owns? each|furthest along)\b", re.I)
# funnel_and_forecast was drawn for one scenario: a funnel whose pass rate gives next period's figure. Outside it, it is not offered.
FUNNEL_WORDS = re.compile(r"\b(?:funnel|filter\w*|pass(?:ed|es)?|dropp?\w*|screen\w*)\b", re.I)
FORECAST_WORDS = re.compile(r"\b(?:next (?:year|quarter|period|month)|forecast|impl(?:y|ies)|needs? to find|pass rate)\b", re.I)
ONE_AMOUNT_ASK = re.compile(r"\b(?:how much|how many|share of|grown|growth|trend|over (?:time|\w+ years)|steps? to|largest|smallest|biggest)\b", re.I)


# "How did the quote move after each review", "how did the estimate get from the first figure to this one": one figure
# that was revised in steps. A bridge ("how do we get from last year's cost to this year's") is left to the waterfall.
JOURNEY_ASK = re.compile(r"(?=.*\b(?:estimates?|quotes?|quotations?|bids?|offers?|requests?|forecasts?|figure|number|cost|price|budget|amount)\b)"
                         r"(?=.*\b(?:moved?|changed?|revised|revisions?|get to|got to|went|rose|fell|journey)\b)"
                         r"(?=.*\b(?:first|each|step by step|review|rounds?|versions?|revised|revisions?|get to|got to|journey)\b)", re.I | re.S)


def suggest(query: str, items: int | None = None, top: int = 5) -> list[tuple[float, dict]]:
    q = words(query)
    for pattern, meaning in MEANS:
        if re.search(pattern, query.lower()):
            q |= words(meaning)
    parts = len(re.findall(r"\b(?:what|why|how|who|when|which)\b", query.lower()))
    scored = []
    for e in all_entries():
        score = 3 * len(q & words(e["answers"])) + 2 * len(q & words(e["name"] + " " + e["id"].replace("_", " "))) \
            + len(q & words(e["use_when"])) - len(q & words(e["avoid_when"]))
        # A question with several parts ("what is it, why, and what do you need?") or one that
        # asks for the whole story on a page is a summary, whatever its nouns are
        if e.get("family") == "Summary" and (parts >= 3 or SUMMARY_ASK.search(query)):
            score += 4
        # "Where does each one stand", "who owns each", "how do these compare": the same questions
        # asked of every item of one kind, whatever the items are. A question about one amount,
        # a trend, a share or steps in order is left to the chart or the flow.
        if e["id"] == "compare_rows":
            score += -4 if ONE_AMOUNT_ASK.search(query) else 4 if EACH_ASK.search(query) else 0
        if e["id"] == "two_options":                    # a choice between exactly two; with three or more it is the wrong picture
            score += 8 if TWO_ASK.search(query) else -4
        if e["id"] == "number_journey":
            score += 8 if JOURNEY_ASK.search(query) else -4
        if e["id"] == "funnel_and_forecast" and not (FUNNEL_WORDS.search(query) and FORECAST_WORDS.search(query)):
            score -= 8
        # A question with two parts of different shapes ("where does each stand, and what meeting moves them") is a composition.
        if e["id"] == "composed":
            score += 2 if parts == 2 or (parts < 2 and re.search(r",? and (?:what|how|who|which|where)\b|; ", query.lower())) else -2
        if e["id"] in FURNITURE and not FURNITURE_ASK.search(query):
            score = 0
        if items and e["engine"] == "layouts":
            caps = [(s.get("min_items") or 1, s["max_items"]) for s in e["slots"].values() if s.get("required") and s.get("max_items")]
            if caps and not any(lo <= items <= hi for lo, hi in caps):
                score -= 3
        if score > 0:
            scored.append((score, e))
    ranked = sorted(scored, key=lambda x: -x[0])
    if len(ranked) > 1 and ranked[0][1]["id"] == "composed":   # a single layout that fits is always offered before a composition
        ranked[0], ranked[1] = ranked[1], ranked[0]
    return ranked[:top]


def add_theme(name: str, accent: str, font: str = "Calibri", background: str = "#FFFFFF") -> dict:
    """Write a full theme to themes.json from one brand colour. Neutrals are
    cool greys with a trace of the accent so panels sit well beside it."""
    from kit import THEMES_PATH, _mix
    a, bg = accent.lstrip("#").upper(), background.lstrip("#").upper()
    if not re.fullmatch(r"[0-9A-F]{6}", a) or not re.fullmatch(r"[0-9A-F]{6}", bg):
        raise SystemExit("Colours must be six-digit hex, for example #0F5A5E.")
    grey = lambda v, t=0.06: "#" + _mix(_mix(v, a, t), bg, 0.0)  # noqa: E731
    theme = {"label": f"{name} (from accent #{a})", "font": font, "bg": "#" + bg,
             "ink": grey("222426"), "muted": grey("62686B"), "rule": grey("D2D6D8"), "track": grey("EEF0F1", 0.03),
             "bar_ctx": grey("A8AEB1"), "bar_total": grey("3D4346"), "accent": "#" + a,
             "card": "#FFFFFF", "panel": "#" + _mix(_mix("F0F1F2", a, 0.03), bg, 0.0),
             "tint": "#" + _mix(a, "FFFFFF", 0.88), "chip": "#" + _mix("F0F1F2", a, 0.03)}
    themes = json.loads(THEMES_PATH.read_text())
    themes[name] = theme
    THEMES_PATH.write_text(json.dumps(themes, indent=2) + "\n")
    return theme


def main():
    load_custom()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build"); b.add_argument("spec"); b.add_argument("out"); b.add_argument("--theme")
    b.add_argument("--loose", action="store_true", help="Build even when content exceeds a layout's capacity")
    b.add_argument("--mode", choices=["read", "present", "both"], default="read",
                   help="read: the pre-read. present: the presentation. both: one file of each")
    bo = sub.add_parser("both"); bo.add_argument("spec"); bo.add_argument("out"); bo.add_argument("--theme")
    bo.add_argument("--loose", action="store_true")
    c = sub.add_parser("check"); c.add_argument("spec")
    g = sub.add_parser("gallery"); g.add_argument("out"); g.add_argument("--theme")
    g.add_argument("--mode", choices=["read", "present"], default="read")
    sub.add_parser("catalog")
    li = sub.add_parser("limits"); li.add_argument("layout")
    asm = sub.add_parser("assumptions"); asm.add_argument("spec")
    st = sub.add_parser("storyline", help="The few lines to show the person before anything is built"); st.add_argument("spec")
    cov = sub.add_parser("coverage"); cov.add_argument("spec")
    cov.add_argument("--brief", help="The brief as the person wrote it, saved as a text file. Its points, steps and figures are compared with the slides.")
    sub.add_parser("shapes")
    sub.add_parser("components")
    sub.add_parser("icons")
    sg = sub.add_parser("suggest"); sg.add_argument("query"); sg.add_argument("--items", type=int)
    th = sub.add_parser("theme"); th.add_argument("name"); th.add_argument("--accent", required=True)
    th.add_argument("--font", default="Calibri"); th.add_argument("--background", default="#FFFFFF")
    a = ap.parse_args()
    if a.cmd == "theme":
        add_theme(a.name, a.accent, a.font, a.background)
        print(f"Added theme '{a.name}' to themes.json. Use it with --theme {a.name}.")
        return
    if a.cmd in ("build", "check", "both"):
        spec = load_spec(Path(a.spec))
        if a.cmd == "check":
            try:
                found = check(spec, Path(a.spec).resolve().parent)
            except DRAW_ERRORS as e:      # last resort: say which slide holds the value a check could not read
                raise SystemExit("check stopped on a value it could not read.\n  " + spec_fault(spec, e))
            probs = [p for p in found if not p.endswith(INFO)]
            print("\n".join(probs) or ("All content fits in the pre-read." if pre_read_only(spec) else "All content fits, in the pre-read and in the presentation version."))
            for line in [p for p in found if p.endswith(INFO)] + list(LAST_SPOKEN):
                print("note:", line)
            for line in [] if pre_read_only(spec) else screen_titles(spec):
                print("advice:", line)
            if not spec.get("brief_points") or not spec.get("brief_file"):
                print("advice: coverage was not checked against the brief. Save the brief as a text file, name it in \"brief_file\", "
                      "list its points in \"brief_points\", and run this again.")
            sys.exit(1 if probs else 0)
        if a.theme:
            spec["theme"] = a.theme
        import checks
        unproved = checks.no_picture_problems(spec["slides"], {e["id"] for e in all_entries()})
        if unproved and not a.loose:
            raise SystemExit("Not built: a text box is the last resort and needs its record.\n  " + "\n  ".join(unproved))
        import draft_checks
        unread = draft_checks.handover_problems(spec, bool(brief_text(spec, Path(a.spec).resolve().parent)))
        if unread and not a.loose:
            raise SystemExit("Not built: a deck is built for a named reader, from a saved brief.\n  " + "\n  ".join(unread))
        mode = "both" if a.cmd == "both" else a.mode
        spec_dir = Path(a.spec).resolve().parent
        try:
            if mode == "both":
                done = build_both(spec, Path(a.out), strict=not a.loose, spec_dir=spec_dir)
            else:
                done = {mode: build_mode(spec, Path(a.out), mode, strict=not a.loose, spec_dir=spec_dir)}
        except ValueError as e:      # a slide that cannot be drawn: its own words, no traceback
            raise SystemExit(f"Not built.\n  {e}")
        for m, (out, notes) in done.items():
            print(f"Wrote {out} ({'pre-read' if m == 'read' else 'presentation'})")
            for n in notes:
                print("  check:", n)
    elif a.cmd == "gallery":
        spec = {"theme": a.theme, "slides": [gallery_slide(k) for k in REGISTRY]}
        out, notes = build_mode(spec, Path(a.out), a.mode)
        print(f"Wrote {out} ({len(spec['slides'])} layouts, {'pre-read' if a.mode == 'read' else 'presentation'} version)")
        for n in notes:
            print("  check:", n)
    elif a.cmd == "limits":
        if a.layout not in REGISTRY:
            print(chart_limits(a.layout))
        else:
            print(limits(a.layout))
    elif a.cmd == "coverage":
        import checks
        spec = json.loads(Path(a.spec).read_text())
        rows = brief_rows(spec)
        brief = brief_text(spec, Path(a.spec).resolve().parent, a.brief)
        if not rows:
            print("The spec lists no brief points. Add \"brief_points\": [{\"point\": \"...\", \"slides\": [n]}] with every point the brief asked for: "
                  "each sentence and list item that has content, not only its headings.")
        for point, nums, titles in rows:
            where = "; ".join(f"slide {n}: {t}" for n, t in zip(nums, titles)) or "ON NO SLIDE"
            print(f"- {point}\n    {where}")
        bad = brief_problems(spec)
        advice = []
        if brief:
            more, advice = checks.brief_text_problems(spec, brief)
            bad += more
            items = checks.brief_items(brief)
            if rows and len(rows) * 3 < len(items):
                advice.append(f"brief: it has about {len(items)} sentences and list items, and \"brief_points\" lists {len(rows)}. "
                              "Headings are not points; list what each section asks for.")
        else:
            advice.append("the brief itself was not read. Save it word for word as a text file and pass it with --brief (or name it in "
                          "\"brief_file\"), so the check does not rest on the list above alone.")
        for line in bad:
            print("MISSING:", line)
        for line in advice:
            print("advice:", line)
        sys.exit(1 if bad or not rows else 0)
    elif a.cmd == "storyline":
        import draft_checks
        spec = json.loads(Path(a.spec).read_text())
        names = {e["id"]: e["name"] for e in all_entries()}
        print(draft_checks.storyline(spec, brief_text(spec, Path(a.spec).resolve().parent), names))
    elif a.cmd == "assumptions":
        spec = json.loads(Path(a.spec).read_text())
        rows = assumed_figures(spec)
        print("\n".join(assumed_problems(spec)) or ("No figure is marked as assumed." if not rows else f"{assumed_count(spec)} assumed figure(s):"))
        print(assumed_text(spec))
    elif a.cmd == "catalog":
        print(f"Wrote catalog.json and CATALOG.md ({write_catalog()} layouts)")
    elif a.cmd == "icons":
        import icons
        print(icons.decisions_text([e["id"] for e in all_entries()]))
    elif a.cmd == "components":
        import components
        print(components.listing())
    elif a.cmd == "shapes":
        import checks
        print("What does the slide's message show? Match it to a row, then compare that row's layouts (limits <layout>, CATALOG.md).\n")
        for what, drawn, ids in checks.SHAPES:
            print(f"{what}\n    drawn as: {drawn}\n    layouts:  {', '.join(ids)}")
        print("\nNo row fits, or every layout in the row fails: draw a new layout for this message (layouts/custom/_template.py, "
              "references/layout-library.md section 2).\nWords in boxes come last, and only with a \"no_picture\" record on the slide.")
    elif a.cmd == "suggest":
        import checks
        hits = suggest(a.query, a.items, top=8)
        # Pictures first: a text box is listed last whatever its score, and only as the last resort.
        hits = [h for h in hits if h[1]["id"] not in checks.TEXT_BOXES][:5] + [h for h in hits if h[1]["id"] in checks.TEXT_BOXES][:2]
        if not hits:
            print("No layout fits. Compose a new one: copy layouts/custom/_template.py (see references/layout-library.md).")
        said_last = False
        for score, e in hits:
            if e["id"] in checks.TEXT_BOXES and not said_last:
                said_last = True
                print("LAST RESORT (words in boxes; needs a \"no_picture\" record of the pictures tried and the new drawing considered):")
            print(f"{e['id']:<20} [{e['engine']}] {e['name']}\n{'':<20} answers: {e['answers']}\n{'':<20} not when: {e['avoid_when']}")
        if hits:
            # The ranking matches words, so it always returns its nearest layouts, fitting or not.
            print("\nThese are the nearest matches by wording, not a verdict. If none of them answers the slide's question, or the "
                  "content would have to be bent to fit: when the title has two or three parts, put a component for each on one "
                  "`composed` slide (`build_layouts.py components`); when one part has no drawing at all, write a new layout: copy "
                  "layouts/custom/_template.py (see references/layout-library.md, section 2).")


if __name__ == "__main__":
    main()
