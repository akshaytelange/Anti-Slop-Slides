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


# ---- B6: a CSV data file is read by column --------------------------------------------------------
def test_csv_figures_are_read_cell_by_cell(tmp_path):
    import draft_checks
    (tmp_path / "d.csv").write_text("branch,revenue,profit,staff\nOld Town,3480,290,410\nQuay, 1260, 70, 64\n\"Hill, upper\",\"1,310\",15,9\n")
    text = bl.data_text({"data_files": ["d.csv"]}, tmp_path)
    known = draft_checks.known_numbers(text)
    assert {"290", "410", "3480", "1260", "70", "64"} <= known and "290410" not in known
    assert draft_checks.known_numbers("1,310") <= known      # a quoted cell with a thousands separator stays one figure


# ---- B7: settings of the drawing are not figures ----------------------------------------------------
def test_column_widths_and_axis_limits_are_not_traced_as_figures():
    import draft_checks
    spec = {"slides": [{"type": "dumbbell", "title": "Harbour fell the most", "min_value": -150, "max_value": 450,
                        "columns": [{"label": "Branch", "width": 1.6}], "rows": [{"label": "Harbour", "before": 160, "after": 95}]}]}
    out = " ".join(draft_checks.figure_problems(spec, "Harbour went from 160 to 95."))
    assert "150" not in out and "450" not in out and "1.6" not in out


# ---- B10: a slip in the spec gets a message that names the slide and the field, never a traceback --
def _slips(example):
    """For the first item of every list of items: one field dropped, one set to null, one number for a text."""
    for key, val in example.items():
        if isinstance(val, list) and val and isinstance(val[0], dict):
            for field, v in val[0].items():
                for how in ("drop", "null", "number"):
                    if how == "number" and not isinstance(v, str):
                        continue
                    c = copy.deepcopy(example)
                    if how == "drop":
                        del c[key][0][field]
                    else:
                        c[key][0][field] = None if how == "null" else 5
                    yield f"{key}[0].{field} {how}", c


def test_slips_in_any_layout_are_reported_in_words(tmp_path):
    crashed = []
    for lid in REGISTRY:
        for what, c in _slips(bl.gallery_slide(lid)):
            try:
                bl.build({"slides": [c]}, tmp_path / "s.pptx", strict=False)
            except (bl.SpecError, SystemExit) as e:
                assert "slide 1" in str(e), (lid, what, str(e))
            except Exception as e:   # noqa: BLE001
                crashed.append((lid, what, type(e).__name__, str(e)[:80]))
    assert crashed == []


def test_a_missing_field_is_named(tmp_path):
    import pytest
    c = copy.deepcopy(bl.gallery_slide("gantt"))
    del c["rows"][2]["end"]
    with pytest.raises(bl.SpecError, match=r"slide 1 \(gantt\) rows\[2\]\.end: missing"):
        bl.build({"slides": [c]}, tmp_path / "s.pptx", strict=False)


def test_a_number_where_a_text_belongs_is_drawn(tmp_path):
    c = copy.deepcopy(bl.gallery_slide("big_number"))
    c["number"] = 5
    out, _ = bl.build({"slides": [c]}, tmp_path / "s.pptx", strict=False)
    assert out.exists()


def test_a_table_row_with_too_few_cells_is_reported_and_a_named_row_keeps_its_columns():
    import library
    sl = {"layout": "plain_table", "title": "Each team brings one thing", "columns": ["Team", "What it brings", "Due"],
          "rows": [{"name": "Finance", "cells": ["The budget", "4 May"]}, {"cells": ["Sales", "The forecast", "6 May"]}, {"cells": ["People", "The hiring list"]}]}
    assert library.table_cells(sl["rows"][0], 3) == ["Finance", "The budget", "4 May"]
    found = bl.validate(sl, 1)
    assert any("rows[2].cells: 2 cells for 3 columns" in p for p in found) and not any("rows[0]" in p for p in found)
