"""Faults found by the scenario check of the whole skill (made-up content)."""
import copy
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "layouts"))
sys.path.insert(0, str(ROOT / "scripts"))

import build_layouts as bl  # noqa: E402
import components  # noqa: E402
import modes  # noqa: E402
from library import REGISTRY  # noqa: E402


def screen(slide):
    said = []
    return modes.to_present(copy.deepcopy(slide), REGISTRY[slide["layout"]], said), said


# ---- A1: a table cell is never removed or moved on screen -------------------------------------
def test_a_long_cell_stays_under_its_heading_on_screen():
    long = "A deposit and three months of fuel before the first round is paid for"
    sl = {"layout": "plain_table", "title": "Vans cost least to start and most to run",
          "columns": ["Option", "What it costs to start", "Cost a loan"],
          "rows": [{"cells": ["Vans", long, "6.20"]}, {"cells": ["Kiosks", "Rent for a year", "4.10"]}, {"cells": ["Post", "Nothing", "9.80"]}]}
    made, _ = screen(sl)
    assert made[0]["rows"][0]["cells"] == ["Vans", long, "6.20"]
    assert any("rows[0].cells[1]" in p for p in bl.validate(made[0], 1, "present"))


# ---- A2: an ask is never cut; every other cut is named ----------------------------------------
def test_the_ask_is_not_cut_to_its_first_sentence():
    ask = "Each of the three branches gets a 90-day plan from today. We close any that does not break even by the end of September 2031."
    sl = {"layout": "next_steps", "title": "We ask for a plan at each branch and a date to close", "ask_label": "Decision needed", "ask": ask,
          "actions": [{"action": "Write the plans", "owner": "Branch leads", "due": "March"}, {"action": "Check the leases", "owner": "Finance", "due": "April"}]}
    made, _ = screen(sl)
    assert made[0]["ask"] == ask
    assert any("ask:" in p and "room for" in p for p in bl.validate(made[0], 1, "present"))


def test_a_text_cut_to_its_first_sentence_is_reported():
    sl = copy.deepcopy(bl.gallery_slide("whole_and_part"))
    sl["out_text"] = "Thirty-six depots were left out because their leases end this year. Four more are under review by the property team until June."
    made, said = screen(sl)
    assert made[0]["out_text"].startswith("Thirty-six depots") and "Four more" not in made[0]["out_text"]
    assert any("out_text" in m and "only the first sentence" in m and "Four more" in m for m in said)


# ---- A3: bars below zero are drawn ---------------------------------------------------------------
def test_negative_bars_get_room_below_zero(tmp_path):
    from pptx import Presentation
    sl = copy.deepcopy(bl.gallery_slide("chart_callout"))
    sl["values"] = [v if i else -abs(v) for i, v in enumerate(sl["values"])]
    out, _ = bl.build({"slides": [sl]}, tmp_path / "n.pptx")
    chart = next(sh.chart for sh in Presentation(str(out)).slides[0].shapes if sh.has_chart)
    assert chart.value_axis.minimum_scale < min(sl["values"])


# ---- A4: the bar the title names stays on screen ------------------------------------------------
def test_composed_keeps_the_highlighted_bar_on_screen():
    cap = components.COMPONENTS["bars"]["lists"]["bars"][2]
    bars = [{"label": f"Site {i}", "value": 10 * i} for i in range(1, cap + 2)]
    out = components.to_screen([{"component": "bars", "proves": "x", "bars": bars, "highlight": cap + 1}], lambda v, c: v)[0]
    assert len(out["bars"]) == cap and out["bars"][-1]["label"] == f"Site {cap + 1}" and out["highlight"] == cap


# ---- A5: a chart with commentary builds in both versions ------------------------------------------
def test_commentary_chart_becomes_full_width_on_screen():
    spec = {"layout_sample": True, "slides": [{"type": "line_chart", "title": "Visits rose every quarter", "chart_layout": "commentary",
                                               "commentary": [{"heading": "Why", "body": "Two new clinics opened."}],
                                               "categories": ["Q1", "Q2", "Q3", "Q4"], "series": [{"name": "Visits", "values": [4, 5, 7, 9]}]}]}
    new, _, _ = bl.present_spec(spec)
    assert new["slides"][0]["chart_layout"] == "full_width" and "commentary" not in new["slides"][0]
