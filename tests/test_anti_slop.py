"""Regression test suite for anti-slop-slides scripts.

Run locally or in CI:
    python -m unittest discover -s tests -v
"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN
from pptx.oxml.ns import qn
from pptx.oxml.xmlchemy import OxmlElement
from pptx.util import Inches, Pt

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = REPO_ROOT / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

import audit_deck  # noqa: E402
import build_deck  # noqa: E402
import csv_to_spec  # noqa: E402


def _run_cli(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run([sys.executable, *args], capture_output=True, text=True)


def _add_explicit_shadow(shape) -> None:
    spPr = shape._element.find(qn("p:spPr"))
    if spPr is None:
        return
    eff = spPr.find(qn("a:effectLst"))
    if eff is None:
        eff = OxmlElement("a:effectLst")
        spPr.append(eff)
    shdw = OxmlElement("a:outerShdw")
    shdw.set("blurRad", "50800")
    shdw.set("dist", "38100")
    shdw.set("dir", "2700000")
    srgb = OxmlElement("a:srgbClr")
    srgb.set("val", "000000")
    eff.append(shdw)
    shdw.append(srgb)


def _make_slop_deck(path: Path) -> None:
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]

    def tb(slide, x, y, w, h, text, size=14, font="Calibri", bold=False, color=(30, 41, 59), align=PP_ALIGN.LEFT):
        sh = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
        sh.text_frame.word_wrap = True
        p = sh.text_frame.paragraphs[0]
        p.alignment = align
        r = p.add_run()
        r.text = text
        r.font.name = font
        r.font.size = Pt(size)
        r.font.bold = bold
        r.font.color.rgb = RGBColor(*color)
        return sh

    # Slide 1: cover with long subtitle & edge strip
    s1 = prs.slides.add_slide(blank)
    strip = s1.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(0.25), Inches(7.5))
    strip.fill.solid()
    strip.fill.fore_color.rgb = RGBColor(124, 58, 237)
    _add_explicit_shadow(strip)
    tb(s1, 0.9, 2.3, 10.5, 0.9, "Service Desk Review", size=38, font="Georgia", bold=True)
    tb(s1, 0.9, 3.5, 10.0, 0.9, "How our team will unlock transformative support synergies across four regions in FY2027.", size=18)

    # Slide 2: eyebrow + stat tiles + buzzwords + takeaway banner
    s2 = prs.slides.add_slide(blank)
    tb(s2, 0.65, 0.2, 4.0, 0.3, "STRATEGIC IMPERATIVE", size=10, color=(239, 68, 68), bold=True)
    tb(s2, 0.65, 0.58, 11.0, 0.6, "Executive Overview", size=26, font="Georgia", bold=True)
    for i, (num, lbl) in enumerate([("42%", "Growth"), ("1,240", "Backlog"), ("18 hrs", "SLA"), ("$1.4M", "Cost")]):
        bx = s2.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.65 + i * 3.0), Inches(1.8), Inches(2.7), Inches(1.6))
        bx.fill.solid()
        bx.fill.fore_color.rgb = RGBColor(245, 243, 255)
        bx.text_frame.text = f"{num}\n{lbl}"
    tb(s2, 0.65, 4.1, 11.5, 1.0, "Studies show teams who leverage robust automation unlock seamless synergies.")
    banner = s2.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.65), Inches(6.05), Inches(12.0), Inches(0.8))
    banner.fill.solid()
    banner.fill.fore_color.rgb = RGBColor(234, 88, 12)
    banner.text_frame.text = "Key takeaway: Act now."

    # Slide 3: colon title + 6-slice unlabeled pie + default title/series + bullet wall + overlap
    s3 = prs.slides.add_slide(blank)
    tb(s3, 0.65, 0.4, 12.0, 0.6, "Growth: The Path Forward", size=24, bold=True)
    cd = CategoryChartData()
    cd.categories = ["A", "B", "C", "D", "E", "F"]
    cd.add_series("Series 1", (340, 290, 210, 175, 130, 95))
    gf = s3.shapes.add_chart(XL_CHART_TYPE.PIE, Inches(0.65), Inches(1.4), Inches(5.8), Inches(4.5), cd)
    gf.chart.has_title = True
    gf.chart.chart_title.text_frame.text = "Chart Title"
    bw = s3.shapes.add_textbox(Inches(6.9), Inches(1.5), Inches(5.5), Inches(4.0))
    for i in range(7):
        p = bw.text_frame.paragraphs[0] if i == 0 else bw.text_frame.add_paragraph()
        p.text = f"• Bullet item {i + 1}"
    tb(s3, 7.1, 3.0, 4.0, 0.6, "Overlapping note", size=11)

    # Slide 4: Comic Sans + em-dash + OOB + placeholder + theme shadow
    s4 = prs.slides.add_slide(blank)
    tb(s4, 0.65, 0.4, 12.0, 0.6, "Model — A Pivotal Shift", size=27, font="Comic Sans MS", bold=True)
    tb(s4, 0.65, 1.5, 11.0, 1.0, "[Detail] TBD owner. It's not just cost, it's velocity.", size=17)
    oob = s4.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(12.3), Inches(3.2), Inches(1.4), Inches(1.2))
    oob.fill.solid()
    oob.fill.fore_color.rgb = RGBColor(22, 163, 74)
    oob.text_frame.text = "FY27"
    # Theme-inherited shadow (no explicit fill/effectLst override)
    s4.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.8), Inches(3.5), Inches(4.0), Inches(1.2)).text_frame.text = "Theme shadow"

    # Slide 5: wrong title math
    s5 = prs.slides.add_slide(blank)
    tb(s5, 0.65, 0.4, 12.0, 0.6, "Backlog jumped 42% despite flat staff", size=24, bold=True)
    tb(s5, 0.8, 2.0, 10.0, 0.8, "South: 18% QoQ increase | Source: Q3 export", size=14)

    # Slide 6: tidy future-outlook ending
    s6 = prs.slides.add_slide(blank)
    tb(s6, 0.65, 0.4, 12.0, 0.6, "Challenges and Future Prospects", size=24, bold=True)
    tb(s6, 0.8, 1.8, 10.0, 1.0, "Automation plays a crucial role ahead.", size=16)

    prs.save(str(path))


def score_apart_from_empty_area(report: dict) -> int:
    """The score without the "large empty area" note. Several fixtures here end on a slide with
    one row on purpose; that note is tested on its own in test_layout_faults.py."""
    empty = sum(i["count"] for i in report["top_issues"] if i["tell"] == "#34 Large empty area")
    return report["score"] + 3 * empty


class TestAntiSlopSlides(unittest.TestCase):
    def test_scenario1_all_executive_layouts_score_100_and_honors_spec_theme(self) -> None:
        spec = {
            "theme": "executive_charcoal",
            "title": "Q3 2026 Pricing Review",
            "default_source": "Source: Internal Finance & CRM, Q3 2026",
            "slides": [
                {"type": "cover", "title": "Q3 2026 Pricing Review", "subtitle": "Exec Committee  |  Oct 22, 2026"},
                {
                    "type": "exec_summary",
                    "title": "Discounting and AI usage drove $12.6M of Q3 margin leakage",
                    "items": [
                        {"headline": "EBITDA fell $5.7M from $42.5M to $36.8M.", "detail": "Discounting (-$9.4M) and AI compute (-$3.2M) erased gains."},
                        {"headline": "Core NRR dropped 7.8 pp since Q1 2025.", "detail": "Moved from 109.0% to 101.2%."},
                        {"headline": "Expansion and support savings returned $6.9M.", "detail": "Expansion $5.1M and support $1.8M."},
                    ],
                },
                {
                    "type": "waterfall",
                    "title": "Renewal discounting cut EBITDA by $9.4M against a $5.7M net drop",
                    "chart_heading": "Q2 to Q3 EBITDA bridge ($M)",
                    "steps": [
                        {"label": "Q2", "value": 42.5, "kind": "start"},
                        {"label": "Expansion", "value": 5.1, "kind": "delta"},
                        {"label": "Support", "value": 1.8, "kind": "delta"},
                        {"label": "Discounting", "value": -9.4, "kind": "delta"},
                        {"label": "AI compute", "value": -3.2, "kind": "delta"},
                        {"label": "Q3", "value": 36.8, "kind": "total"},
                    ],
                },
                {
                    "type": "line_chart",
                    "title": "Core Platform retention fell to 101.2%, converging with Mid-Market",
                    "chart_heading": "Quarterly NRR (%)",
                    "categories": ["Q1 '25", "Q2 '25", "Q3 '25", "Q4 '25"],
                    "min_value": 96,
                    "max_value": 115,
                    "unit": "%",
                    "direct_labels": True,
                    "series": [
                        {"name": "Strategic Accounts", "values": [112.0, 110.0, 107.0, 104.6], "highlight": False},
                        {"name": "Core Platform", "values": [109.0, 106.2, 103.0, 101.2], "highlight": True},
                        {"name": "Mid-Market", "values": [101.0, 100.5, 100.7, 100.8], "highlight": False},
                    ],
                },
                {
                    "type": "matrix_2x2",
                    "title": "Prioritize discount floor and AI metering before legacy migrations",
                    "x_label": "Ease of Execution",
                    "y_label": "Impact",
                    "quadrant_labels": {"top_left": "Major Bets", "top_right": "Act Now", "bottom_left": "Defer", "bottom_right": "Opportunistic"},
                    "points": [
                        {"label": "Multi-Year Floor Policy", "x": 78, "y": 88, "highlight": True},
                        {"label": "Legacy Seat Migration", "x": 86, "y": 46, "highlight": False},
                        {"label": "AI Usage Metering", "x": 45, "y": 82, "highlight": True},
                    ],
                    "side_heading": "Rationale",
                    "side_body": "Start with policy fixes.",
                },
                {
                    "type": "timeline",
                    "title": "Four milestones recover margin across Q4 2026 to Q3 2027",
                    "steps": [
                        {"when": "Q4 2026", "headline": "Lock floor", "detail": "Cap at 12%", "owner": "Dana Patel"},
                        {"when": "Q1 2027", "headline": "Pilot metering", "detail": "Top 25 renewals", "owner": "Priya Nair"},
                    ],
                },
                {
                    "type": "decision_ask",
                    "title": "Approve two guardrails before Q4 renewals close",
                    "actions": [
                        {"tag": "Decision 1", "action": "Freeze flat-fee AI quotes.", "owner": "Carlos Vega", "due": "Oct 31, 2026"},
                        {"tag": "Decision 2", "action": "Enforce 12% discount cap.", "owner": "Dana Patel", "due": "Nov 1, 2026"},
                    ],
                    "ask": "Approve Decisions 1-2 today.",
                },
            ],
        }
        with tempfile.TemporaryDirectory() as tmp:
            sp = Path(tmp) / "s1.json"
            out = Path(tmp) / "s1.pptx"
            sp.write_text(json.dumps(spec), encoding="utf-8")
            # Intentionally omit --theme to verify spec["theme"] is honored
            res = _run_cli(str(SCRIPTS_DIR / "build_deck.py"), str(sp), "--out", str(out))
            self.assertEqual(res.returncode, 0, res.stderr)
            self.assertIn("[executive_charcoal]", res.stdout)

            report = audit_deck.audit_pptx(out)
            self.assertEqual(score_apart_from_empty_area(report), 100, report["slides"])
            self.assertEqual(report["ship_status"], "READY")

    def test_scenario2_csv_currency_reconciliation_and_direction(self) -> None:
        csv_text = "\n".join([
            "Site,Region,Orders,On_Time_Pct,Damaged_Cost",
            'Chicago North Distribution,Midwest,"14,250",91.4%,"$148,500"',
            'Dallas-Fort Worth Hub,South,"12,800",93.8%,"$112,200"',
            'Atlanta Cold-Chain Center,South,"9,400",89.2%,"$84,600"',
            'Newark Port Facility,Northeast,"11,600",94.5%,"$61,400"',
            'Phoenix Desert Depot,West,"8,950",95.1%,"$42,800"',
            'Seattle Maritime Annex,West,"7,300",92.0%,"$39,500"',
            'Denver Mountain Terminal,West,"6,800",96.2%,"$28,400"',
            'Columbus Regional Cross-Dock,Midwest,"8,100",94.9%,"$24,100"',
            'Memphis Air Cargo Hub,South,"5,900",90.8%,"$21,600"',
            'Boston Bio-Storage Annex,Northeast,"4,600",97.4%,"$14,900"',
            'Miami Perishables Gate,South,"4,100",88.5%,"$12,300"',
            'Salt Lake Auxiliary Site,West,"3,200",96.8%,"$7,700"',
        ])
        with tempfile.TemporaryDirectory() as tmp:
            csv_p = Path(tmp) / "ops.csv"
            csv_p.write_text(csv_text, encoding="utf-8")

            # High-is-bad currency metric
            spec_dmg = csv_to_spec.build_spec_from_csv(csv_p, "Cold-Chain Damage", "Ops", "Q3 2026")
            self.assertIn("$148,500", spec_dmg["slides"][1]["title"])
            self.assertEqual(spec_dmg["slides"][2]["number_format"], '"$"#,##0')
            self.assertTrue(spec_dmg["slides"][2]["table_rows"][-1][0].startswith("Other (4 sites)"))
            # Rank-flip detection auto-adds a dual_ranked slide comparing Damaged Cost vs On Time %
            slide_types = [sl["type"] for sl in spec_dmg["slides"]]
            self.assertIn("dual_ranked", slide_types)
            dmg_json = Path(tmp) / "dmg.json"
            dmg_pptx = Path(tmp) / "dmg.pptx"
            dmg_json.write_text(json.dumps(spec_dmg), encoding="utf-8")
            build_deck.build_from_spec(dmg_json, dmg_pptx, "forest_ops")
            rep_dmg = audit_deck.audit_pptx(dmg_pptx)
            self.assertEqual(rep_dmg["gate_counts"]["REFLEX"], 0)
            self.assertEqual(rep_dmg["gate_counts"]["FINISH"], 0)
            # Only Slide 5 intentional [DATA NEEDED] placeholders should block
            for s in rep_dmg["slides"][:-1]:
                self.assertEqual(s["findings"], [], f"Unexpected findings on slide {s['slide']}: {s['findings']}")

            # High-is-good rate metric should target the LAGGING site (Miami 88.5%)
            spec_ot = csv_to_spec.build_spec_from_csv(csv_p, "On-Time Review", "Ops", "Q3 2026", metric_col="On_Time_Pct")
            self.assertEqual(spec_ot["slides"][2]["number_format"], '0.0"%"')
            self.assertIn("Miami Perishables Gate", spec_ot["slides"][-1]["title"])

    def test_scenario3_slop_detection_fix_deck_and_redesign(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            slop = Path(tmp) / "slop.pptx"
            fixed = Path(tmp) / "fixed.pptx"
            _make_slop_deck(slop)

            rep = audit_deck.audit_pptx(slop)
            self.assertEqual(rep["score"], 0)
            self.assertTrue(rep["ship_status"].startswith("BLOCKED"))
            all_tells = {f["tell"] for f in rep["deck_findings"]}
            for s in rep["slides"]:
                all_tells.update(f["tell"] for f in s["findings"])
            for expected in (
                "#23 Unprofessional display font",
                "#11 Unlabeled chart",
                "#19 Eyebrow above title",
                "#31 Full-height edge strip",
                "#24 Drop shadows",
                "#29 Out-of-bounds shape",
                "#29 Leftover placeholder",
                "#29 Verify title number",
            ):
                self.assertIn(expected, all_tells)

            # Verify --strip-shadows CLI flag works (regression test)
            res = _run_cli(
                str(SCRIPTS_DIR / "fix_deck.py"),
                str(slop),
                "--out",
                str(fixed),
                "--strip-shadows",
                "--font",
                "Calibri",
                "--remove-edge-strips",
            )
            self.assertEqual(res.returncode, 0, res.stderr)
            rep_fixed = audit_deck.audit_pptx(fixed)
            self.assertEqual(rep_fixed["fonts_used"], ["Calibri"])

            # Clean redesign (single bar chart, dual_ranked, comparison_table, decision_ask)
            redesign_spec = {
                "theme": "violet_flat",
                "default_source": "Source: Q3 Service Desk export (1,240 tickets)",
                "slides": [
                    {"type": "cover", "title": "Service Desk Backlog Review", "subtitle": "Support Leadership  |  Q3 2026"},
                    {
                        "type": "chart_table",
                        "title": "Billing and SSO make up 630 of 1,240 open tickets",
                        "chart_heading": "Open tickets by root cause",
                        "highlight": "Billing",
                        "max_value": 360,
                        "bars": [
                            {"label": "Billing", "value": 340, "value_label": "340 (27%)"},
                            {"label": "SSO Login", "value": 290, "value_label": "290 (23%)"},
                            {"label": "API", "value": 210, "value_label": "210 (17%)"},
                        ],
                    },
                    {
                        "type": "dual_ranked",
                        "title": "South leads volume at 480 tickets and grew 18%",
                        "left": {
                            "heading": "Count",
                            "highlight": "South",
                            "bars": [{"label": "South", "value": 480, "value_label": "480"}, {"label": "North", "value": 290, "value_label": "290"}],
                            "ref_line": {"value": 310, "label": "Avg 310"},
                        },
                        "right": {
                            "heading": "QoQ %",
                            "highlight": "South",
                            "bars": [{"label": "South", "value": 18, "value_label": "18%"}, {"label": "North", "value": 6, "value_label": "6%"}],
                            "ref_line": {"value": 10, "label": "Target 10%"},
                        },
                    },
                    {
                        "type": "comparison_table",
                        "title": "Three fixes address 840 tickets across existing teams",
                        "columns": [
                            {"label": "Cause", "width": 1.6, "align": "left"},
                            {"label": "Tickets", "width": 0.9, "align": "right"},
                            {"label": "Share", "width": 0.8, "align": "right"},
                            {"label": "Driver", "width": 2.4, "align": "left"},
                        ],
                        "rows": [
                            ["Billing", "340", "27%", "Invoice PDF defect"],
                            ["SSO Login", "290", "23%", "Token refresh loop"],
                            ["API", "210", "17%", "Connection pool cap"],
                        ],
                    },
                    {
                        "type": "decision_ask",
                        "title": "Assign owners to top three fixes before Q4 freeze",
                        "actions": [{"tag": "Action 1", "action": "Ship Billing fix (340 tickets).", "owner": "Elena Brooks", "due": "Nov 7, 2026"}],
                        "ask": "Approve defect-first freeze today.",
                    },
                ],
            }
            rsp = Path(tmp) / "redesign.json"
            rout = Path(tmp) / "redesign.pptx"
            rsp.write_text(json.dumps(redesign_spec), encoding="utf-8")
            build_deck.build_from_spec(rsp, rout, None)
            rep_red = audit_deck.audit_pptx(rout)
            self.assertEqual(score_apart_from_empty_area(rep_red), 100, rep_red["slides"])
            self.assertEqual(rep_red["ship_status"], "READY")

    def test_zero_gap_column_jam_detected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "jam.pptx"
            prs = Presentation()
            prs.slide_width = Inches(13.333)
            prs.slide_height = Inches(7.5)
            s = prs.slides.add_slide(prs.slide_layouts[6])
            a = s.shapes.add_textbox(Inches(2.0), Inches(2.0), Inches(1.0), Inches(0.4))
            a.text_frame.paragraphs[0].alignment = PP_ALIGN.RIGHT
            a.text_frame.paragraphs[0].text = "27%"
            b = s.shapes.add_textbox(Inches(3.0), Inches(2.0), Inches(2.5), Inches(0.4))
            b.text_frame.paragraphs[0].alignment = PP_ALIGN.LEFT
            b.text_frame.paragraphs[0].text = "Invoice PDF defect"
            prs.save(str(p))

            rep = audit_deck.audit_pptx(p, first_slide_is_cover=False)
            tells = {f["tell"] for f in rep["slides"][0]["findings"]}
            self.assertIn("#29 Zero-gap column jam", tells)

    def test_contact_sheet_wireframe_generation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "mini.pptx"
            out_dir = Path(tmp) / "previews"
            spec = {
                "theme": "neutral_slate",
                "slides": [
                    {"type": "cover", "title": "Mini Deck", "subtitle": "QA Test"},
                    {"type": "decision_ask", "title": "Confirm launch owner", "actions": [{"action": "Approve plan", "owner": "Alex", "due": "Dec 1"}]},
                ],
            }
            sp = Path(tmp) / "mini.json"
            sp.write_text(json.dumps(spec), encoding="utf-8")
            build_deck.build_from_spec(sp, p, None)
            res = _run_cli(str(SCRIPTS_DIR / "render_slides.py"), str(p), "--out", str(out_dir), "--wireframe", "--sheet", "--cols", "2")
            self.assertEqual(res.returncode, 0, res.stderr)
            self.assertTrue((out_dir / "contact_sheet.png").exists())

    def test_rag_matrix_layout_and_repetitive_layout_check(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            rag_spec = {
                "theme": "neutral_slate",
                "default_source": "Source: Q4 Program Tracker",
                "slides": [
                    {"type": "cover", "title": "Launch Readiness Review", "subtitle": "Steering Committee  |  Dec 2026"},
                    {
                        "type": "rag_matrix",
                        "title": "Two of four launch workstreams are ready while Security is blocked",
                        "columns": [
                            {"label": "Workstream", "width": 2.1, "align": "left"},
                            {"label": "Owner", "width": 1.6, "align": "left"},
                            {"label": "Build", "width": 1.2, "is_status": True},
                            {"label": "QA", "width": 1.2, "is_status": True},
                            {"label": "Go-Live", "width": 1.2, "is_status": True},
                        ],
                        "rows": [
                            ["Billing Migration", "Dana Patel", "Ready", "Ready", "Ready"],
                            ["SSO Rollout", "Marcus Lee", "Ready", "Follow-up", "Follow-up"],
                            ["Security Review", "Priya Nair", "Ready", "Blocked", "Blocked"],
                            ["Support Enablement", "Hannah Ortiz", "Done", "Ready", "Ready"],
                        ],
                        "note": "Readiness reflects exit-gate status as of Dec 15, 2026.",
                    },
                    {
                        "type": "decision_ask",
                        "title": "Clear the Security Review blocker before Dec 22 freeze",
                        "actions": [{"tag": "Action 1", "action": "Resolve pen-test finding.", "owner": "Priya Nair", "due": "Dec 20, 2026"}],
                        "ask": "Approve conditional launch plan pending Security sign-off.",
                    },
                ],
            }
            sp = Path(tmp) / "rag.json"
            out = Path(tmp) / "rag.pptx"
            sp.write_text(json.dumps(rag_spec), encoding="utf-8")
            build_deck.build_from_spec(sp, out, None)
            rep = audit_deck.audit_pptx(out)
            self.assertEqual(score_apart_from_empty_area(rep), 100, rep["slides"])
            self.assertEqual(rep["ship_status"], "READY")

            # 3 consecutive chart slides should trigger #23 Repetitive consecutive layout
            rep_p = Path(tmp) / "rep_charts.pptx"
            prs = Presentation()
            prs.slide_width = Inches(13.333)
            prs.slide_height = Inches(7.5)
            for idx in range(4):
                sl = prs.slides.add_slide(prs.slide_layouts[6])
                if idx == 0:
                    sl.shapes.add_textbox(Inches(1), Inches(2), Inches(6), Inches(1)).text_frame.text = "Cover"
                    continue
                cd = CategoryChartData()
                cd.categories = ["A", "B"]
                cd.add_series("Cost", (10, 20))
                sl.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(1), Inches(1.5), Inches(6), Inches(4), cd)
            prs.save(str(rep_p))
            rep_check = audit_deck.audit_pptx(rep_p)
            deck_tells = {f["tell"] for f in rep_check["deck_findings"]}
            self.assertIn("#23 Repetitive consecutive layout", deck_tells)

    def test_grouped_column_before_after_layout(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            gc_spec = {
                "theme": "neutral_slate",
                "default_source": "Source: Bain survey (N=2,131)",
                "slides": [
                    {
                        "type": "grouped_column",
                        "title": "Customers cut outdoor time by half while shifting 47% more into digital",
                        "chart_heading": "Hours spent per day by activity",
                        "before_label": "Pre Covid",
                        "after_label": "Now",
                        "accent_color": "#CC0000",
                        "delta_label": "Change (%)",
                        "categories": [
                            {"label": "Outdoor", "detail": "Exercise, jogging", "before": 1.6, "after": 0.7, "delta_pct": -53},
                            {"label": "Transport", "detail": "Public or own", "before": 1.6, "after": 0.9, "delta_pct": -46},
                            {"label": "Work & study", "detail": "Meetings, tasks", "before": 6.7, "after": 5.0, "delta_pct": -23},
                            {"label": "Daily needs", "detail": "Sleep, eat", "before": 8.0, "after": 9.0, "delta_pct": 11},
                            {"label": "Digital", "detail": "Mobile, TV, gaming", "before": 3.0, "after": 4.4, "delta_pct": 47},
                        ],
                        "note": "Percentages from unrounded survey hours.",
                    }
                ],
            }
            sp = Path(tmp) / "gc.json"
            out = Path(tmp) / "gc.pptx"
            sp.write_text(json.dumps(gc_spec), encoding="utf-8")
            build_deck.build_from_spec(sp, out, None)
            rep = audit_deck.audit_pptx(out, first_slide_is_cover=False)
            self.assertEqual(rep["gate_counts"]["FLOOR"], 0, rep["slides"])
            self.assertEqual(rep["gate_counts"]["REFLEX"], 0, rep["slides"])

    def test_stacked_column_layout_with_cagr(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            sc_spec = {
                "theme": "neutral_slate",
                "default_source": "Source: Capital IQ; illustrative test data",
                "slides": [
                    {
                        "type": "stacked_column",
                        "title": "Japan-based firms used overseas growth to offset domestic losses",
                        "chart_heading": "Japan-based consumer products companies (n=21)",
                        "chart_subheading": "Yearly revenue ($B), 2012-2021",
                        "base_label": "Domestic",
                        "top_label": "Overseas",
                        "accent_color": "#CC0000",
                        "categories": ["2012", "2013", "2014", "2015", "2016", "2017", "2018", "2019", "2020", "2021"],
                        "base_values": [146, 128, 118, 116, 117, 117, 123, 120, 114, 107],
                        "top_values": [39, 37, 38, 39, 40, 42, 47, 48, 49, 53],
                        "cagr": {"label": "CAGR\n(2012-21)", "total": "-1%", "top": "6%", "base": "-4%"},
                    }
                ],
            }
            sp = Path(tmp) / "sc.json"
            out = Path(tmp) / "sc.pptx"
            sp.write_text(json.dumps(sc_spec), encoding="utf-8")
            build_deck.build_from_spec(sp, out, None)
            rep = audit_deck.audit_pptx(out, first_slide_is_cover=False)
            self.assertEqual(rep["gate_counts"]["FLOOR"], 0, rep["slides"])
            self.assertEqual(rep["gate_counts"]["REFLEX"], 0, rep["slides"])

    def test_dumbbell_and_bullet_layouts_score_100(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            spec = {
                "theme": "neutral_slate",
                "default_source": "Source: Quarterly Ops Snapshot, Q3 2026",
                "slides": [
                    {"type": "cover", "title": "Q3 Service & Target Review", "subtitle": "Ops Leadership  |  Q3 2026"},
                    {
                        "type": "dumbbell",
                        "title": "Digital adoption rose 18 pp while branch visits fell 12 pp",
                        "chart_heading": "Channel share (% of interactions)",
                        "before_label": "Q3 2025",
                        "after_label": "Q3 2026",
                        "unit": "%",
                        "min_value": 0,
                        "max_value": 80,
                        "delta_heading": "YoY change",
                        "rows": [
                            {"label": "Mobile app", "before": 34, "after": 52, "delta_label": "+18 pp", "highlight": True},
                            {"label": "Web self-serve", "before": 28, "after": 33, "delta_label": "+5 pp"},
                            {"label": "Phone support", "before": 44, "after": 36, "delta_label": "-8 pp"},
                            {"label": "Branch visits", "before": 26, "after": 14, "delta_label": "-12 pp"},
                        ],
                    },
                    {
                        "type": "bullet",
                        "title": "Support SLA and value perception lag targets entering Q4",
                        "chart_heading": "Q3 performance against target",
                        "unit": "%",
                        "max_value": 100,
                        "ranges": [60, 80, 100],
                        "rows": [
                            {"label": "Order accuracy", "actual": 96, "target": 95},
                            {"label": "On-time delivery", "actual": 92, "target": 90},
                            {"label": "Customer support SLA", "actual": 74, "target": 88, "highlight": True},
                            {"label": "Value for money score", "actual": 66, "target": 78, "highlight": True},
                        ],
                    },
                    {
                        "type": "decision_ask",
                        "title": "Assign owners to close SLA and value gaps before Q4 peak",
                        "actions": [{"tag": "Action 1", "action": "Add tier-2 support coverage.", "owner": "Hannah Ortiz", "due": "Nov 15, 2026"}],
                        "ask": "Approve staffing plan today.",
                    },
                ],
            }
            sp = Path(tmp) / "db.json"
            out = Path(tmp) / "db.pptx"
            sp.write_text(json.dumps(spec), encoding="utf-8")
            build_deck.build_from_spec(sp, out, None)
            rep = audit_deck.audit_pptx(out)
            self.assertEqual(score_apart_from_empty_area(rep), 100, rep["slides"])
            self.assertEqual(rep["ship_status"], "READY")

    def test_forecast_line_and_diverging_bar_layouts(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            spec = {
                "theme": "neutral_slate",
                "default_source": "Source: Illustrative Survey & UN-style Projection",
                "slides": [
                    {"type": "cover", "title": "Forecast & Sentiment Demo", "subtitle": "QA Test  |  2026"},
                    {
                        "type": "line_chart",
                        "title": "Projected India population stays near 1.5B while China falls to 0.6B",
                        "chart_heading": "Population in billions (1950-2100)",
                        "categories": ["1950", "1975", "2000", "2025", "2050", "2075", "2100"],
                        "forecast_from": 3,
                        "min_value": 0,
                        "max_value": 1.8,
                        "unit": "B",
                        "series": [
                            {"name": "India", "values": [0.3, 0.6, 1.0, 1.4, 1.7, 1.6, 1.5], "highlight": True},
                            {"name": "China", "values": [0.5, 0.9, 1.3, 1.4, 1.3, 0.9, 0.6], "highlight": False},
                            {"name": "USA", "values": [0.2, 0.2, 0.3, 0.3, 0.4, 0.4, 0.4], "highlight": False},
                        ],
                    },
                    {
                        "type": "diverging_bar",
                        "title": "Mining trails all sectors in attracting young talent",
                        "chart_heading": "Share of respondents (ages 15-30) who would consider each sector (%)",
                        "pos_labels": ["Definitely would", "Probably would", "Might consider"],
                        "neg_labels": ["Probably would not", "Definitely would not"],
                        "rows": [
                            {"label": "Healthcare", "pos": [16, 19, 31], "neg": [21, 13]},
                            {"label": "High tech", "pos": [13, 22, 31], "neg": [21, 13]},
                            {"label": "Manufacturing", "pos": [5, 14, 31], "neg": [32, 18]},
                            {"label": "Oil and gas", "pos": [5, 9, 20], "neg": [29, 37]},
                            {"label": "Mining", "pos": [4, 7, 19], "neg": [28, 42], "highlight": True},
                        ],
                    },
                    {
                        "type": "decision_ask",
                        "title": "Assign owner for talent-perception campaign before Q2 hiring",
                        "actions": [{"tag": "Action 1", "action": "Launch university outreach pilot.", "owner": "Dana Patel", "due": "Mar 1, 2027"}],
                        "ask": "Approve budget today.",
                    },
                ],
            }
            sp = Path(tmp) / "fd.json"
            out = Path(tmp) / "fd.pptx"
            sp.write_text(json.dumps(spec), encoding="utf-8")
            build_deck.build_from_spec(sp, out, None)
            rep = audit_deck.audit_pptx(out)
            self.assertEqual(rep["gate_counts"]["FLOOR"], 0, rep["slides"])
            self.assertEqual(rep["gate_counts"]["REFLEX"], 0, rep["slides"])

    def test_round4_currency_neg_waterfall_bullet_scale_and_groups(self) -> None:
        import render_slides

        with tempfile.TemporaryDirectory() as tmp:
            tp = Path(tmp)
            # 1. Euro / GBP / INR currency CSVs parse cleanly and keep symbol
            for tag, sym in (("eur", "€"), ("gbp", "£"), ("inr", "₹")):
                cp = tp / f"{tag}.csv"
                cp.write_text(f'Unit,Cost\nA,"{sym}120,000"\nB,"{sym}80,000"\n', encoding="utf-8")
                sp = csv_to_spec.build_spec_from_csv(cp, tag, "Exec", "FY26")
                self.assertIn(f"{sym}120,000", sp["slides"][1]["title"])
                self.assertEqual(sp["slides"][2]["number_format"], f'"{sym}"#,##0')

            # 2. Different chart families (bar -> waterfall -> line) are NOT flagged as repetitive
            showcase = REPO_ROOT / "examples" / "q2_showcase_v2_spec.json"
            if showcase.exists():
                sc_out = tp / "showcase.pptx"
                build_deck.build_from_spec(showcase, sc_out, None)
                sc_rep = audit_deck.audit_pptx(sc_out)
                deck_tells = {f["tell"] for f in sc_rep["deck_findings"]}
                self.assertNotIn("#23 Repetitive consecutive layout", deck_tells)

            # 3. Negative-crossing waterfall & bullet actual > max_value render cleanly
            ex_spec = {
                "theme": "neutral_slate",
                "default_source": "Source: Internal QA fixture, FY26",
                "slides": [
                    {"type": "cover", "title": "Signed Waterfall & Bullet", "subtitle": "QA"},
                    {
                        "type": "waterfall",
                        "title": "Operating income fell from $5M into a $3M loss on write-downs",
                        "chart_heading": "Bridge crossing zero ($M)",
                        "steps": [
                            {"label": "Start", "value": 5.0, "kind": "start"},
                            {"label": "Write-down", "value": -10.0, "kind": "delta"},
                            {"label": "Recovery", "value": 2.0, "kind": "delta"},
                            {"label": "End", "value": -3.0, "kind": "total"},
                        ],
                    },
                    {
                        "type": "bullet",
                        "title": "Enterprise Sales hit 140% of target while Support lagged",
                        "unit": "%",
                        "max_value": 100,
                        "ranges": [60, 85, 100],
                        "rows": [
                            {"label": "Enterprise Sales", "actual": 140, "target": 100},
                            {"label": "Support SLA", "actual": 72, "target": 90},
                        ],
                    },
                ],
            }
            ex_j = tp / "ex.json"
            ex_p = tp / "ex.pptx"
            ex_j.write_text(json.dumps(ex_spec), encoding="utf-8")
            build_deck.build_from_spec(ex_j, ex_p, None)
            ex_rep = audit_deck.audit_pptx(ex_p)
            self.assertEqual(ex_rep["gate_counts"]["FLOOR"], 0, ex_rep["slides"])
            # Negative end bar "-3" must actually exist as a text box
            prs_ex = Presentation(str(ex_p))
            wf_texts = [sh.text_frame.text for sh in prs_ex.slides[1].shapes if sh.has_text_frame]
            self.assertIn("-3", wf_texts)

            # 4. render_wireframe creates missing out_dir automatically
            wf_dir = tp / "new_nested" / "wf"
            imgs = render_slides.render_wireframe(ex_p, wf_dir)
            self.assertTrue(imgs and imgs[0].exists())

            # 5. Grouped shape text is seen by audit_deck
            gp = tp / "grp.pptx"
            gprs = Presentation()
            gprs.slide_width = Inches(13.333)
            gprs.slide_height = Inches(7.5)
            gs = gprs.slides.add_slide(gprs.slide_layouts[6])
            grp = gs.shapes.add_group_shape()
            grp.shapes.add_textbox(Inches(1), Inches(2), Inches(4), Inches(1)).text_frame.text = "Grouped callout TBD"
            gprs.save(str(gp))
            grep = audit_deck.audit_pptx(gp, first_slide_is_cover=False)
            # Draft audit: TBD is an open item, not a FLOOR finding
            self.assertEqual([o["text"] for o in grep["open_items"]], ["TBD"])
            self.assertTrue(grep["ship_status"].startswith("DRAFT"))
            # Final audit: the same text blocks shipping
            grep_final = audit_deck.audit_pptx(gp, first_slide_is_cover=False, final=True)
            gtells = {f["tell"] for f in grep_final["slides"][0]["findings"]}
            self.assertIn("#29 Leftover placeholder", gtells)
            self.assertTrue(grep_final["ship_status"].startswith("BLOCKED"))

    def test_critic_template_and_consulting_diagrams(self) -> None:
        import critic_storyline

        with tempfile.TemporaryDirectory() as tmp:
            tp = Path(tmp)
            # 1. Partner Storyline Critic catches weak titles & missing owner/due
            weak_spec = {
                "slides": [
                    {"type": "cover", "title": "Review"},
                    {"type": "chart_table", "title": "Overview"},
                    {"type": "chart_table", "title": "Revenue may grow"},
                    {"type": "chart_table", "title": "Challenges and Future Prospects"},
                ]
            }
            wp = tp / "weak.json"
            wp.write_text(json.dumps(weak_spec), encoding="utf-8")
            wrep = critic_storyline.critique_storyline(wp)
            self.assertLess(wrep["partner_score"], 70)
            checks = {i["check"] for i in wrep["issues"]}
            self.assertIn("Label title", checks)
            self.assertIn("Hedged claim", checks)
            self.assertIn("Missing owner", checks)
            self.assertIn("Missing deadline", checks)
            self.assertIn("Layout pacing", checks)

            # 2. Build a dummy firm template .pptx with 1 pre-existing slide and build on top of it
            tpl_p = tp / "firm_tpl.pptx"
            tprs = Presentation()
            tprs.slide_width = Inches(13.333)
            tprs.slide_height = Inches(7.5)
            tprs.slides.add_slide(tprs.slide_layouts[6]).shapes.add_textbox(Inches(1), Inches(1), Inches(4), Inches(1)).text_frame.text = "Old sample"
            tprs.save(str(tpl_p))

            diag_spec = {
                "theme": "neutral_slate",
                "default_source": "Source: Internal Strategy Analysis, Q4 2026",
                "slides": [
                    {"type": "cover", "title": "Operating Model & Vendor Review", "subtitle": "Executive Committee  |  Dec 2026"},
                    {
                        "type": "exec_summary",
                        "title": "Vendor A saves 22% while cutting approval cycle time by 4 days",
                        "items": [
                            {"headline": "Vendor A scores highest on security and speed.", "detail": "Full marks on 3 of 4 core criteria."},
                            {"headline": "Finance sign-off drives 60% of cycle delay.", "detail": "Streamlining >$50K approvals removes 4 days."},
                        ],
                    },
                    {
                        "type": "harvey_matrix",
                        "title": "Vendor A leads 3 of 4 evaluation criteria at competitive pricing",
                        "criteria": ["Cost", "Speed", "Security", "API"],
                        "options": [
                            {"name": "Vendor A", "scores": [75, 100, 100, 100], "note": "Recommended; 22% lower TCO", "highlight": True},
                            {"name": "Vendor B", "scores": [100, 50, 75, 50], "note": "Lowest price; slower rollout"},
                            {"name": "Vendor C", "scores": [25, 75, 75, 100], "note": "Strong API; highest cost"},
                        ],
                    },
                    {
                        "type": "swimlane",
                        "title": "Target workflow cuts 4 handoffs across Sales, Finance, and Legal",
                        "stages": ["Intake", "Review", "Approve", "Execute"],
                        "lanes": [
                            {"name": "Sales", "steps": [{"col": 0, "text": "Submit quote"}, {"col": 3, "text": "Close deal"}]},
                            {"name": "Finance", "steps": [{"col": 1, "text": "Check margin >20%"}, {"col": 2, "text": "Approve exception", "highlight": True}]},
                            {"name": "Legal", "steps": [{"col": 1, "text": "Standard MSA"}, {"col": 2, "text": "Sign-off"}]},
                        ],
                    },
                    {
                        "type": "driver_tree",
                        "title": "Discounting drives $9.4M of the $12.6M Q3 EBITDA leakage",
                        "root": {"label": "Q3 Margin Leakage", "value": "-$12.6M"},
                        "branches": [
                            {
                                "label": "Price & Discounting",
                                "value": "-$9.4M",
                                "highlight": True,
                                "leaves": [
                                    {"label": "Renewal cap overrides", "value": "-$6.1M", "highlight": True},
                                    {"label": "Multi-year concessions", "value": "-$3.3M"},
                                ],
                            },
                            {
                                "label": "Cloud COGS",
                                "value": "-$3.2M",
                                "leaves": [
                                    {"label": "Unmetered AI tokens", "value": "-$2.4M"},
                                    {"label": "Idle staging GPU", "value": "-$0.8M"},
                                ],
                            },
                        ],
                    },
                    {
                        "type": "decision_ask",
                        "title": "Approve Vendor A contract and new discount workflow today",
                        "actions": [
                            {"tag": "Decision 1", "action": "Sign Vendor A MSA and begin Q1 rollout.", "owner": "Dana Patel", "due": "Jan 15, 2027"},
                            {"tag": "Decision 2", "action": "Enforce CRM exception gate for >12% discounts.", "owner": "Carlos Vega", "due": "Jan 22, 2027"},
                        ],
                        "ask": "Decision requested today: Approve Decisions 1-2.",
                    },
                ],
            }
            sp = tp / "diag.json"
            out = tp / "diag.pptx"
            sp.write_text(json.dumps(diag_spec), encoding="utf-8")
            build_deck.build_from_spec(sp, out, None, template_path=tpl_p, clear_template_slides=True)

            # Confirm old template slide was cleared (exact 6 slides built)
            self.assertEqual(len(Presentation(str(out)).slides), 6)
            rep = audit_deck.audit_pptx(out)
            self.assertEqual(rep["gate_counts"]["FLOOR"], 0, rep["slides"])
            self.assertEqual(rep["gate_counts"]["REFLEX"], 0, rep["slides"])
            crep = critic_storyline.critique_storyline(sp)
            self.assertGreaterEqual(crep["partner_score"], 90, crep["issues"])

            # 3. Numeric en-dash ranges ("17–21") must NOT trigger Colon/dash pivot warnings
            rng_spec = {
                "slides": [
                    {"type": "cover", "title": "Range Check"},
                    {"type": "bullet", "title": "Two KPIs trail Q4 targets by 17–21 percentage points"},
                    {"type": "decision_ask", "title": "Approve staffing plan today", "actions": [{"action": "Hire 2", "owner": "Dana", "due": "Jan 5, 2027"}]},
                ]
            }
            rp = tp / "rng.json"
            rp.write_text(json.dumps(rng_spec), encoding="utf-8")
            r_crit = critic_storyline.critique_storyline(rp)
            self.assertNotIn("Colon/dash title", {i["check"] for i in r_crit["issues"]})
            r_out = tp / "rng.pptx"
            # Also verify audit_deck ignores numeric en-dash range
            rprs = Presentation()
            rprs.slide_width = Inches(13.333)
            rprs.slide_height = Inches(7.5)
            rs = rprs.slides.add_slide(rprs.slide_layouts[6])
            rtb = rs.shapes.add_textbox(Inches(0.65), Inches(0.4), Inches(11), Inches(0.6))
            rr = rtb.text_frame.paragraphs[0].add_run()
            rr.text = "Two KPIs trail Q4 targets by 17–21 percentage points"
            rr.font.size = Pt(24)
            rprs.save(str(r_out))
            r_aud = audit_deck.audit_pptx(r_out, first_slide_is_cover=False)
            r_tells = {f["tell"] for f in r_aud["slides"][0]["findings"]}
            self.assertNotIn("#12 Em/en-dash pivot in title", r_tells)

    def test_cross_slide_orphan_figure_and_mixed_currency_checks(self) -> None:
        import critic_storyline

        with tempfile.TemporaryDirectory() as tmp:
            sp = Path(tmp) / "cross.json"
            spec = {
                "slides": [
                    {"type": "cover", "title": "Cross-Slide Test"},
                    {"type": "exec_summary", "title": "Churn erased €9.9M of EBITDA in FY26"},
                    {"type": "waterfall", "title": "Bridge shows $3.1M net change"},
                    {"type": "decision_ask", "title": "Approve plan today", "actions": [{"action": "Act", "owner": "Dana", "due": "Jan 10, 2027"}]},
                ]
            }
            sp.write_text(json.dumps(spec), encoding="utf-8")
            rep = critic_storyline.critique_storyline(sp)
            checks = {i["check"] for i in rep["issues"]}
            self.assertIn("Orphan exec summary figure", checks)
            self.assertIn("Mixed currencies across deck", checks)

    def test_native_grouped_stacked_and_corporate_template(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tp = Path(tmp)
            # Realistic messy corporate template with 2 pre-existing sample slides + Slide Master
            tpl = tp / "corp_master.pptx"
            tprs = Presentation()
            tprs.slide_width = Inches(13.333)
            tprs.slide_height = Inches(7.5)
            tprs.core_properties.author = "Corporate Brand Team"
            tprs.slides.add_slide(tprs.slide_layouts[6]).shapes.add_textbox(Inches(1), Inches(2), Inches(5), Inches(1)).text_frame.text = "Sample 1"
            tprs.slides.add_slide(tprs.slide_layouts[6]).shapes.add_textbox(Inches(1), Inches(2), Inches(5), Inches(1)).text_frame.text = "Sample 2"
            tprs.save(str(tpl))

            spec = {
                "theme": "neutral_slate",
                "default_source": "Source: Internal Finance, FY26",
                "slides": [
                    {"type": "cover", "title": "Native Editable Charts Demo", "subtitle": "Board Finance  |  FY26"},
                    {
                        "type": "grouped_column",
                        "native_chart": True,
                        "title": "Digital rose to 4.4 hrs while outdoor fell to 0.7 hrs",
                        "chart_heading": "Hours per day (editable Excel chart)",
                        "before_label": "Pre",
                        "after_label": "Now",
                        "categories": [
                            {"label": "Outdoor", "before": 1.6, "after": 0.7},
                            {"label": "Work", "before": 6.7, "after": 5.0},
                            {"label": "Daily", "before": 8.0, "after": 9.0},
                            {"label": "Digital", "before": 3.0, "after": 4.4},
                        ],
                    },
                    {
                        "type": "stacked_column",
                        "native_chart": True,
                        "title": "Overseas growth offset domestic decline to hold 160 in FY21",
                        "chart_heading": "Revenue ($B, editable Excel chart)",
                        "base_label": "Domestic",
                        "top_label": "Overseas",
                        "categories": ["2018", "2019", "2020", "2021"],
                        "base_values": [123, 120, 114, 107],
                        "top_values": [47, 48, 49, 53],
                        "cagr": {"label": "CAGR", "total": "-1%", "top": "6%", "base": "-4%"},
                    },
                    {
                        "type": "decision_ask",
                        "title": "Approve FY27 budget allocation today",
                        "actions": [{"tag": "Action 1", "action": "Lock overseas investment.", "owner": "Dana Patel", "due": "Jan 15, 2027"}],
                        "ask": "Approve budget.",
                    },
                ],
            }
            sp = tp / "native.json"
            out = tp / "native.pptx"
            sp.write_text(json.dumps(spec), encoding="utf-8")
            build_deck.build_from_spec(sp, out, None, template_path=tpl, clear_template_slides=True)

            prs = Presentation(str(out))
            self.assertEqual(len(prs.slides), 4)
            self.assertTrue(any(sh.has_chart for sh in prs.slides[1].shapes))
            self.assertTrue(any(sh.has_chart for sh in prs.slides[2].shapes))
            rep = audit_deck.audit_pptx(out)
            self.assertEqual(rep["gate_counts"]["FLOOR"], 0, rep["slides"])
            self.assertEqual(rep["gate_counts"]["REFLEX"], 0, rep["slides"])

    def test_batch1_chart_defaults_title_band_and_draft_status(self) -> None:
        """Bars sort largest first, labels sit at bar ends, waterfall labels share one format,
        the title rule never moves, and open items give DRAFT instead of BLOCKED."""
        spec = {
            "slides": [
                {"type": "cover", "title": "Probe deck"},
                {"type": "chart_table", "title": "B leads the three sites with 9 units", "chart_heading": "Units by site",
                 "highlight": "B", "bars": [{"label": "Other (2 sites)", "value": 12, "value_label": "12"},
                                            {"label": "A", "value": 1, "value_label": "1"},
                                            {"label": "B", "value": 9, "value_label": "9"},
                                            {"label": "C", "value": 4, "value_label": "4"}]},
                {"type": "chart_table", "title": "Quarters stay in time order when sort is off", "chart_heading": "Units by quarter",
                 "sort": False, "bars": [{"label": "Q1", "value": 2, "value_label": "2"}, {"label": "Q2", "value": 5, "value_label": "5"}]},
                {"type": "waterfall", "title": "Cost falls from $48.0M to $41.5M after three levers", "chart_heading": "Cost bridge",
                 "prefix": "$", "suffix": "M", "decimals": 1,
                 "steps": [{"label": "Start", "value": 48, "kind": "start"}, {"label": "Lever 1", "value": -3, "kind": "delta"},
                           {"label": "Lever 2", "value": -2.2, "kind": "delta"}, {"label": "Lever 3", "value": -1.3, "kind": "delta"},
                           {"label": "End", "value": 41.5, "kind": "total"}]},
                {"type": "decision_ask", "title": "Approve the plan for all three sites this quarter with named owners",
                 "actions": [{"tag": "Decision", "action": "Approve the plan", "owner": "[DATA NEEDED]", "due": "[DATA NEEDED]"}],
                 "ask": "Decision requested today."},
            ]
        }
        with tempfile.TemporaryDirectory() as tmp:
            sp = Path(tmp) / "s.json"
            out = Path(tmp) / "s.pptx"
            sp.write_text(json.dumps(spec), encoding="utf-8")
            build_deck.build_from_spec(sp, out, None)
            prs = Presentation(str(out))

            def texts(slide):
                return [sh for sh in slide.shapes if sh.has_text_frame and sh.text_frame.text.strip()]

            # Sort: B (9), C (4), A (1), then "Other" last
            s2 = prs.slides[1]
            labels = [sh for sh in texts(s2) if sh.text_frame.text in ("A", "B", "C", "Other (2 sites)")]
            order = [sh.text_frame.text for sh in sorted(labels, key=lambda sh: sh.top)]
            self.assertEqual(order, ["B", "C", "A", "Other (2 sites)"])
            # Label at bar end: the "1" label for A sits left of the "9" label for B
            v1 = next(sh for sh in texts(s2) if sh.text_frame.text == "1")
            v9 = next(sh for sh in texts(s2) if sh.text_frame.text == "9")
            self.assertLess(v1.left, v9.left)

            # sort: false keeps spec order
            s3 = prs.slides[2]
            q = sorted((sh for sh in texts(s3) if sh.text_frame.text in ("Q1", "Q2")), key=lambda sh: sh.top)
            self.assertEqual([sh.text_frame.text for sh in q], ["Q1", "Q2"])

            # Waterfall labels: one format with units
            wf = prs.slides[3]
            chart = next(sh.chart for sh in wf.shapes if sh.has_chart)
            lbls = []
            for ser in chart.series:
                for pt_idx in range(len(list(ser.values))):
                    dl = ser.points[pt_idx].data_label
                    if dl.has_text_frame and dl.text_frame.text:
                        lbls.append(dl.text_frame.text)
            for expected in ("$48.0M", "-$3.0M", "-$2.2M", "-$1.3M", "$41.5M"):
                self.assertIn(expected, lbls)

            # Title rule at the same height on every content slide
            rule_tops = set()
            for slide in list(prs.slides)[1:]:
                rules = [sh for sh in slide.shapes if not sh.has_text_frame or not sh.text_frame.text.strip()]
                thin = [sh for sh in rules if sh.height <= Pt(2) and sh.width > Inches(10)]
                rule_tops.add(min(sh.top for sh in thin))
            self.assertEqual(rule_tops, {build_deck.TITLE_RULE_Y})

            # Draft vs final audit
            rep = audit_deck.audit_pptx(out)
            self.assertEqual(rep["gate_counts"]["FLOOR"], 0, rep["slides"])
            self.assertTrue(rep["ship_status"].startswith("DRAFT (2 open items)"), rep["ship_status"])
            rep_final = audit_deck.audit_pptx(out, final=True)
            self.assertTrue(rep_final["ship_status"].startswith("BLOCKED"))

        # Themes: light context grey for bars, dark fill for totals
        theme = build_deck.load_theme("neutral_slate")
        self.assertEqual(str(theme["bar_ctx"]), "8A96A6")
        self.assertEqual(str(theme["bar_total"]), "334155")

    def _build_probe(self, tmp: str, slides: list, **deck) -> Presentation:
        spec = {"default_source": "Source: Synthetic probe data", **deck,
                "slides": [{"type": "cover", "title": "Probe deck"}] + slides}
        sp = Path(tmp) / "s.json"
        out = Path(tmp) / "s.pptx"
        sp.write_text(json.dumps(spec), encoding="utf-8")
        build_deck.build_from_spec(sp, out, None)
        self._last_out = out
        return Presentation(str(out))

    @staticmethod
    def _texts(slide):
        return [sh for sh in slide.shapes if sh.has_text_frame and sh.text_frame.text.strip()]

    def _find(self, slide, text):
        return next(sh for sh in self._texts(slide) if sh.text_frame.text == text)

    def test_batch2_d1_page_furniture(self) -> None:
        """Tracker and sticker sit in the top margin (not above the title text), a footnote sits
        above the source, covers carry none, the ask sits under the actions, and the auditor
        does not read the furniture as an eyebrow."""
        slides = [
            {"type": "chart_table", "title": "B leads the three sites with 9 units", "chart_heading": "Units by site",
             "section": "Diagnosis", "footnote": "Units are synthetic.", "highlight": "B",
             "bars": [{"label": "A", "value": 1, "value_label": "1"}, {"label": "B", "value": 9, "value_label": "9"},
                      {"label": "C", "value": 4, "value_label": "4"}]},
            {"type": "decision_ask", "title": "Approve the plan for all three sites this quarter with named owners",
             "section": "Decision",
             "actions": [{"tag": "Decision", "action": "Approve the plan", "owner": "Ops lead", "due": "Week 2"}],
             "ask": "Approve the plan today."},
        ]
        with tempfile.TemporaryDirectory() as tmp:
            prs = self._build_probe(tmp, slides, sections=["Diagnosis", "Plan", "Decision"], sticker="Preliminary")
            self.assertFalse(any("Preliminary" in sh.text_frame.text for sh in self._texts(prs.slides[0])))
            s2 = prs.slides[1]
            tracker = next(sh for sh in self._texts(s2) if "Diagnosis" in sh.text_frame.text)
            self.assertIn("Decision", tracker.text_frame.text)
            self.assertLessEqual(tracker.top + tracker.height, Inches(0.5))
            bold = [r.text for p in tracker.text_frame.paragraphs for r in p.runs if r.font.bold]
            self.assertEqual(bold, ["Diagnosis"])
            sticker = self._find(s2, "Preliminary")
            self.assertLess(sticker.left + sticker.width, tracker.left + 1)
            self.assertGreater(self._find(s2, "Units are synthetic.").top, Inches(6.5))
            # Decision: the ask sits directly under the last action
            s3 = prs.slides[2]
            ask = self._find(s3, "Approve the plan today.")
            owner = self._find(s3, "Owner: Ops lead")
            self.assertLess(ask.top - (owner.top + owner.height), Inches(0.9))
            rep = audit_deck.audit_pptx(self._last_out)
            self.assertEqual(score_apart_from_empty_area(rep), 100, rep["top_issues"])
            self.assertEqual(rep["ship_status"], "READY")

    def test_batch2_q4_builder_fixes(self) -> None:
        """Gantt bars follow duration, the 2x2 accent follows highlight_quadrant, grouped columns
        carry no ovals, and a long due date gets a wider column."""
        slides = [
            {"type": "timeline", "title": "The platform is live in month 3 and use cases follow from month 4",
             "unit_label": "M",
             "steps": [{"headline": "Build platform", "detail": "Base.", "start": 1, "end": 3},
                       {"headline": "Deliver use cases", "detail": "Three.", "start": 4, "end": 8}],
             "milestones": [{"at": 3, "label": "Platform live"}]},
            {"type": "matrix_2x2", "title": "Frequent low-judgement work is the place to start automating",
             "x_label": "Volume", "y_label": "Judgement", "highlight_quadrant": "bottom_right",
             "quadrant_labels": {"top_left": "Keep", "top_right": "Augment", "bottom_left": "Drop", "bottom_right": "Automate"},
             "points": [{"label": "Research", "x": 80, "y": 20, "highlight": True}, {"label": "Advice", "x": 30, "y": 85}]},
            {"type": "grouped_column", "title": "Every site improved after the change, led by North",
             "chart_heading": "Late rate by site (%)", "before_label": "Before", "after_label": "After",
             "delta_label": "Change (%)",
             "categories": [{"label": "North", "before": 8, "after": 5, "delta_pct": -38},
                            {"label": "South", "before": 6, "after": 5, "delta_pct": -17}]},
            {"type": "decision_ask", "title": "Approve the plan for all three sites this quarter with named owners",
             "actions": [{"tag": "Decision", "action": "Approve the plan", "owner": "Ops lead", "due": "End of week 2 of Q3"}]},
        ]
        with tempfile.TemporaryDirectory() as tmp:
            prs = self._build_probe(tmp, slides)
            accent = build_deck.load_theme("neutral_slate")["accent"]
            s2 = prs.slides[1]
            self.assertIn("Platform live", " ".join(sh.text_frame.text for sh in self._texts(s2)))
            widths = sorted({round(sh.width / Inches(1), 2) for sh in s2.shapes
                             if sh.shape_type == 1 and not sh.text_frame.text.strip()
                             and sh.height < Inches(0.5) and sh.width > Inches(1)})
            self.assertTrue(any(abs(w2 / w1 - 5 / 3) < 0.05 for w1 in widths for w2 in widths), widths)
            s3 = prs.slides[2]
            self.assertEqual(self._find(s3, "Automate").text_frame.paragraphs[0].runs[0].font.color.rgb, accent)
            self.assertNotEqual(self._find(s3, "Augment").text_frame.paragraphs[0].runs[0].font.color.rgb, accent)
            s4 = prs.slides[3]
            self.assertFalse(any(getattr(sh, "auto_shape_type", None) == MSO_SHAPE.OVAL
                                 for sh in s4.shapes if sh.shape_type == 1))
            self.assertEqual(self._find(s4, "-38%").text_frame.paragraphs[0].runs[0].font.color.rgb, accent)
            due = self._find(prs.slides[4], "End of week 2 of Q3")
            self.assertGreater(due.width, Inches(1.85))
            rep = audit_deck.audit_pptx(self._last_out)
            self.assertEqual(score_apart_from_empty_area(rep), 100, rep["top_issues"])

    def test_batch2_b2_lead_callouts_and_waterfall_bracket(self) -> None:
        """A lead sits under the title rule with content below it; a callout is accent text after the
        highlighted bar's label; the waterfall shows a bracket and discloses a broken axis."""
        steps = [{"label": "Start", "value": 48, "kind": "start"}, {"label": "Lever 1", "value": -3.0, "kind": "delta"},
                 {"label": "Lever 2", "value": -2.2, "kind": "delta"}, {"label": "Lever 3", "value": -1.3, "kind": "delta"},
                 {"label": "End", "value": 41.5, "kind": "total"}]
        wf = {"type": "waterfall", "title": "Cost falls from $48.0M to $41.5M after three levers", "chart_heading": "Cost bridge",
              "prefix": "$", "suffix": "M", "decimals": 1, "bracket": True, "axis_from": 30, "steps": steps}
        slides = [
            {"type": "chart_table", "title": "B leads the three sites with 9 units", "chart_heading": "Units by site",
             "lead": "B is small in rate but large in volume.", "highlight": "B",
             "callouts": [{"target": "B", "text": "Half of all units"}],
             "bars": [{"label": "A", "value": 1, "value_label": "1"}, {"label": "B", "value": 9, "value_label": "9"},
                      {"label": "C", "value": 4, "value_label": "4"}]},
            wf,
        ]
        with tempfile.TemporaryDirectory() as tmp:
            prs = self._build_probe(tmp, slides)
            accent = build_deck.load_theme("neutral_slate")["accent"]
            s2 = prs.slides[1]
            lead = self._find(s2, "B is small in rate but large in volume.")
            self.assertGreater(lead.top, build_deck.TITLE_RULE_Y)
            self.assertGreater(self._find(s2, "Units by site").top, lead.top + lead.height)
            call = self._find(s2, "Half of all units")
            self.assertEqual(call.text_frame.paragraphs[0].runs[0].font.color.rgb, accent)
            self.assertGreater(call.left, self._find(s2, "9").left)
            all3 = " ".join(sh.text_frame.text for sh in self._texts(prs.slides[2]))
            self.assertIn("Value axis starts at $30.0M, not zero.", all3)
            self.assertIn("-$6.5M", all3)
            self.assertIn("(-13.5%)", all3)
            rep = audit_deck.audit_pptx(self._last_out)
            self.assertEqual(score_apart_from_empty_area(rep), 100, rep["top_issues"])
            # axis_from at or above the lowest bar bottom is refused
            with self.assertRaises(ValueError):
                self._build_probe(tmp, [dict(wf, axis_from=45)])

    def test_batch3_b5_critic_redundancy_support_status_and_no_data(self) -> None:
        """The critic flags a repeated exhibit, a repeated message, an unsupported recommendation and a
        missing overall status, and stays quiet about numbers on data-gap slides and hypothesis decks."""
        import critic_storyline

        def checks(spec):
            with tempfile.TemporaryDirectory() as tmp:
                sp = Path(tmp) / "c.json"
                sp.write_text(json.dumps(spec), encoding="utf-8")
                rep = critic_storyline.critique_storyline(sp)
            return [(i["slide"], i["check"]) for i in rep["issues"]]

        bars = [{"label": "North", "value": 360}, {"label": "South", "value": 260}]
        close = {"type": "decision_ask", "title": "Approve North capacity this quarter",
                 "actions": [{"action": "Add capacity", "owner": "Ops lead", "due": "Week 2"}]}
        repeated = {"slides": [
            {"type": "cover", "title": "Deck"},
            {"type": "chart_table", "title": "North has 360 excess late orders, ahead of South", "bars": bars},
            {"type": "dual_ranked", "title": "Ranking by count puts North first and by rate puts South first",
             "left": {"bars": bars}, "right": {"bars": [{"label": "South", "value": 18}, {"label": "North", "value": 8}]}},
            {"type": "hero_metric", "title": "North and South hold 72% of the 860 excess"},
            close,
        ]}
        got = checks(repeated)
        self.assertIn((3, "Repeated exhibit"), got)
        self.assertIn((4, "Repeated message"), got)
        self.assertNotIn("Unsupported recommendation", {c for _, c in got})

        unsupported = {"slides": [
            {"type": "cover", "title": "Deck"},
            {"type": "chart_table", "title": "Indonesia is the largest market at $0.9B, Thailand second at $0.6B"},
            {"type": "decision_ask", "title": "Approve a Thailand-first entry plan for the $0.6B market",
             "actions": [{"action": "Enter", "owner": "CEO", "due": "Q1"}]},
        ]}
        self.assertIn((3, "Unsupported recommendation"), checks(unsupported))
        unsupported["slides"][1]["title"] = "Thailand is the second-largest market at $0.6B, a quarter of the region"
        self.assertNotIn((3, "Unsupported recommendation"), checks(unsupported))

        status = {"slides": [
            {"type": "cover", "title": "SteerCo"},
            {"type": "rag_matrix", "title": "Integration is blocked with 3 of 11 interfaces failing",
             "note": "Overall programme status: amber."},
            close,
        ]}
        self.assertIn((2, "Overall status not in a title"), checks(status))
        status["slides"][1]["title"] = "The programme is amber because 3 of 11 interfaces are failing"
        self.assertNotIn((2, "Overall status not in a title"), checks(status))

        no_data = {"slides": [
            {"type": "cover", "title": "Deck"},
            {"type": "comparison_table", "title": "Research and drafting change most",
             "rows": [["Research", "[DATA NEEDED: hours]"]]},
            {"type": "chart_table", "title": "Client work changes least"},
            close,
        ]}
        got = checks(no_data)
        self.assertNotIn((2, "Unquantified title"), got)  # data gap on the slide
        self.assertIn((3, "Unquantified title"), got)
        no_data["hypothesis"] = True
        self.assertNotIn("Unquantified title", {c for _, c in checks(no_data)})

    def test_batch3_d1_followup_ask_band_metric_bar_facts_and_triggers(self) -> None:
        """Exec summary ask band, hero composition bar, decision facts strip and timeline triggers
        draw only what the spec gives, stay inside the page, and audit clean."""
        slides = [
            {"type": "exec_summary", "title": "Three levers cut cost by $6.5M a year, 13.5% of the $48M base",
             "items": [{"headline": "Freight is $22M of the $48M base.", "detail": "Largest category."},
                       {"headline": "Three levers save $6.5M a year.", "detail": "Freight $3.0M first."}],
             "ask": "Approve phase 1 in Q1."},
            {"type": "hero_metric", "title": "Only $0.3M of the $3.2M budget is left after $2.9M spent",
             "metric": "$0.3M", "metric_label": "Budget left of $3.2M",
             "blocks": [{"heading": "The ask needs a price", "body": "Cost not yet known."}],
             "metric_bar": {"heading": "Budget, $M", "highlight": "Left",
                            "parts": [{"label": "Spent", "value": 2.9, "value_label": "$2.9M"},
                                      {"label": "Left", "value": 0.3, "value_label": "$0.3M"}]}},
            {"type": "timeline", "title": "Change arrives in three waves, each starting when the last one proves out",
             "steps": [{"when": "Year 1", "headline": "Drafting tools", "detail": "Drafts move to AI.", "trigger": "Pilots report."},
                       {"when": "Year 2", "headline": "Delivery model", "detail": "Smaller teams.", "trigger": "Pilot data holds."}]},
            {"type": "decision_ask", "title": "Approve a Q1 start for phase 1 of the $6.5M programme",
             "actions": [{"tag": "Decision", "action": "Approve phase 1", "owner": "CFO", "due": "Q1"}],
             "ask": "Approve a Q1 start today.",
             "facts": [{"value": "$48M", "label": "annual logistics cost"}, {"value": "$6.5M", "label": "savings a year"}]},
        ]
        with tempfile.TemporaryDirectory() as tmp:
            prs = self._build_probe(tmp, slides)
            accent = build_deck.load_theme("neutral_slate")["accent"]
            s2 = prs.slides[1]
            ask = self._find(s2, "Approve phase 1 in Q1.")
            # Claim and evidence share one box in the ledger
            last_item = self._find(s2, "Three levers save $6.5M a year.\nFreight $3.0M first.")
            self.assertGreater(ask.top, last_item.top + last_item.height)
            self.assertIn("Decision needed", [sh.text_frame.text for sh in self._texts(s2)])
            s3 = prs.slides[2]
            # The hero number and the bar label share text; the bar label is the lower one.
            labels = [sh for sh in self._texts(s3) if sh.text_frame.text == "$0.3M"]
            self.assertEqual(len(labels), 2)
            bar_lbl = max(labels, key=lambda sh: sh.top)
            self.assertEqual(bar_lbl.text_frame.paragraphs[0].runs[0].font.color.rgb, accent)
            self.assertLess(bar_lbl.top + bar_lbl.height, build_deck.CONTENT_BOTTOM)
            s4 = prs.slides[3]
            trig = [sh for sh in self._texts(s4) if sh.text_frame.text == "Starts when"]
            self.assertEqual(len(trig), 2)
            self.assertGreater(self._find(s4, "Pilots report.").top, self._find(s4, "Drafts move to AI.").top)
            s5 = prs.slides[4]
            fact = self._find(s5, "$48M")
            self.assertGreater(fact.top, self._find(s5, "Approve a Q1 start today.").top)
            self.assertLess(fact.top, build_deck.CONTENT_BOTTOM)
            self.assertIn("What the decision rests on", [sh.text_frame.text for sh in self._texts(s5)])
            rep = audit_deck.audit_pptx(self._last_out)
            self.assertEqual(score_apart_from_empty_area(rep), 100, rep["top_issues"])

    def test_batch3_q5_csv_target_weighted_rate_and_plain_wording(self) -> None:
        """The CSV path quotes the volume-weighted rate, draws a target line instead of averages,
        keeps thousands separators, names the leaders and avoids 'rows' wording."""
        with tempfile.TemporaryDirectory() as tmp:
            csv_p = REPO_ROOT / "examples" / "q2_delivery_data.csv"
            spec = csv_to_spec.build_spec_from_csv(csv_p, "Q2 Delivery Review", "Ops", "Q2 2026",
                                                   label_col="Site", metric_col="Excess", target=5)
            text = json.dumps(spec)
            for banned in ("Avg ", " rows", "Rank flip", "editable chart", "Top two sites"):
                self.assertNotIn(banned, text)
            table = next(sl for sl in spec["slides"] if sl["type"] == "chart_table")["table_rows"]
            self.assertEqual(table[0][:2], ["North", "12,000"])
            dual = next(sl for sl in spec["slides"] if sl["type"] == "dual_ranked")
            self.assertIn("Overall rate: 7.4% (2,530 of 34,000 orders)", dual["right"]["note"])
            self.assertEqual(dual["right"]["ref_line"], {"value": 5, "label": "5% target"})
            self.assertEqual(dual["left"]["heading"], "Orders")  # volume, not a repeat of the count chart
            hero = next(sl for sl in spec["slides"] if sl["type"] == "hero_metric")
            self.assertEqual(hero["title"], "North and South hold 72% of total excess")
            self.assertEqual([p["value"] for p in hero["metric_bar"]["parts"]], [360.0, 260.0, 240.0])
            sp = Path(tmp) / "c.json"
            sp.write_text(text, encoding="utf-8")
            import critic_storyline
            checks = {i["check"] for i in critic_storyline.critique_storyline(sp)["issues"]}
            self.assertFalse(checks & {"Repeated exhibit", "Repeated message", "Unquantified title"}, checks)
            out = Path(tmp) / "c.pptx"
            build_deck.build_from_spec(sp, out, None)
            self.assertEqual(audit_deck.audit_pptx(out)["score"], 100)
        # The examples chart no invented data
        for name in ("q2_showcase_v2_spec.json", "q2_delivery_spec.json"):
            self.assertNotIn("llustrative", (REPO_ROOT / "examples" / name).read_text(encoding="utf-8"))

    def test_batch4_d1_finish_waterfall_headroom_criteria_and_hero_balance(self) -> None:
        """Waterfall headroom fits the labels, decision 'criteria' fill a no-data closing page,
        and a hero number starts under the title like every other slide."""
        wf = {"type": "waterfall", "title": "Three levers take cost from $48M to $41.5M", "chart_heading": "Cost bridge",
              "prefix": "$", "suffix": "M", "decimals": 1,
              "steps": [{"label": "Now", "value": 48, "kind": "start"}, {"label": "Freight", "value": -3},
                        {"label": "Sites", "value": -2.2}, {"label": "Routes", "value": -1.3},
                        {"label": "Target", "value": 41.5, "kind": "total"}], "axis_from": 30}
        dec = {"type": "decision_ask", "title": "Approve two pilots to test the hypotheses",
               "actions": [{"action": "Pick two pilot areas", "owner": "COO", "due": "Q1"}],
               "ask": "Approve the two pilots.", "criteria_heading": "What the pilots must measure",
               "criteria": [{"heading": "Analyst hours", "text": "By task, before and after."},
                            {"heading": "Duration", "text": "Weeks per project."}]}
        both = dict(dec, facts=[{"value": "$1.1M", "label": "cost"}])
        hero = {"type": "hero_metric", "title": "$1.1M funds the first year of the analytics team", "metric": "$1.1M", "metric_label": "Year-one cost",
                "blocks": [{"heading": "What it buys", "body": "A platform."}]}
        with tempfile.TemporaryDirectory() as tmp:
            prs = self._build_probe(tmp, [wf, hero, both, dec])
            chart = next(sh.chart for sh in prs.slides[1].shapes if sh.has_chart)
            self.assertLessEqual(chart.value_axis.maximum_scale, 30 + 18 * 1.05)  # no label near the top: ~4% headroom, not 18%
            heads = [sh.text_frame.text for sh in self._texts(prs.slides[4])]
            self.assertIn("What the pilots must measure", heads)
            self.assertIn("Analyst hours", heads)
            heads3 = [sh.text_frame.text for sh in self._texts(prs.slides[3])]
            self.assertIn("What the decision rests on", heads3)  # facts win over criteria
            self.assertNotIn("Analyst hours", heads3)
            metric = self._find(prs.slides[2], "$1.1M")
            self.assertLess(metric.top, Inches(2.0))      # starts under the title like every other slide, not centred
            rep = audit_deck.audit_pptx(self._last_out)
            self.assertEqual(score_apart_from_empty_area(rep), 100, rep["top_issues"])

    def test_batch4_agenda_and_raci_layouts(self) -> None:
        """Agenda rows (explicit or from deck sections, with a 'current' divider) and a RACI chart
        that refuses rows without exactly one accountable person."""
        import critic_storyline
        agenda = {"type": "agenda", "title": "This review answers three questions, ending with one decision",
                  "items": [{"heading": "Status", "text": "Against plan", "pages": "Page 3"},
                            {"heading": "Ownership"}, {"heading": "Decision"}]}
        divider = {"type": "agenda", "title": "Ownership comes next, after the status review of the programme", "current": 2}
        raci = {"type": "raci", "title": "One person is accountable for each go-live task",
                "roles": ["Lead", "IT", "Vendor"],
                "rows": [["Fix interfaces", "A", "R", "R"], ["Confirm date", "A/R", "C", "I"]]}
        with tempfile.TemporaryDirectory() as tmp:
            close = {"type": "decision_ask", "title": "Approve the RACI today so each task has one accountable owner",
                     "actions": [{"action": "Approve the RACI", "owner": "SteerCo", "due": "Today"}]}
            prs = self._build_probe(tmp, [agenda, divider, raci, close], sections=["Status", "Ownership", "Decision"])
            t2 = [sh.text_frame.text for sh in self._texts(prs.slides[1])]
            for want in ("1", "2", "3", "Status", "Against plan", "Page 3"):
                self.assertIn(want, t2)
            theme = build_deck.load_theme("neutral_slate")
            s3 = prs.slides[2]
            self.assertEqual(self._find(s3, "Ownership").text_frame.paragraphs[0].runs[0].font.color.rgb, theme["ink"])
            self.assertEqual(self._find(s3, "Decision").text_frame.paragraphs[0].runs[0].font.color.rgb, theme["muted"])
            t4 = [sh.text_frame.text for sh in self._texts(prs.slides[3])]
            self.assertIn("A/R", t4)
            self.assertTrue(any(x.startswith("R  does the work") for x in t4))
            self.assertEqual(score_apart_from_empty_area(audit_deck.audit_pptx(self._last_out)), 100)
            for bad in (["Fix", "R", "R", "I"], ["Fix", "A", "A", "I"], ["Fix", "A", "X", "I"], ["Fix", "A", "R"]):
                with self.assertRaises(ValueError):
                    self._build_probe(tmp, [dict(raci, rows=[bad])])
            with self.assertRaises(ValueError):
                self._build_probe(tmp, [dict(agenda, items=[{"heading": str(i)} for i in range(8)])])

            # Critic: agenda and RACI titles are not asked for numbers; an agenda before the exec
            # summary still counts as answer-first; an agenda in a short deck is flagged.
            exec_s = {"type": "exec_summary", "title": "Go-live holds if two interfaces are fixed by 1 March",
                      "items": [{"headline": "Two interfaces fail."}]}
            def crit(slides):
                sp = Path(tmp) / "c.json"
                sp.write_text(json.dumps({"slides": [{"type": "cover", "title": "X"}] + slides}), encoding="utf-8")
                return critic_storyline.critique_storyline(sp)["issues"]
            long_deck = [agenda, exec_s, raci, dict(raci, title="Vendor tasks stay with the IT lead"),
                         dict(raci, title="Finance signs off every budget change"), divider, close]
            issues = crit(long_deck)
            self.assertFalse([i for i in issues if i["check"] in ("Pyramid opening", "Agenda in a short deck")
                              or (i["check"] == "Unquantified title" and i["slide"] in (2, 4, 5, 6, 7))], issues)
            short = {i["check"] for i in crit([agenda, exec_s, raci, close])}
            self.assertIn("Agenda in a short deck", short)

    def test_batch4_clis_survive_a_cp1252_console(self) -> None:
        """Windows consoles often use cp1252; text output with characters outside it must not crash."""
        import os
        spec = {"default_source": "Source: Synthetic", "slides": [
            {"type": "cover", "title": "Revenue → ₹ plan"},
            {"type": "exec_summary", "title": "Revenue rises 12% → ahead of plan (₹)", "items": [{"headline": "x ≥ y"}]},
            {"type": "decision_ask", "title": "Approve → today", "actions": [{"action": "Go", "owner": "CFO", "due": "Q1"}]}]}
        env = dict(os.environ, PYTHONIOENCODING="cp1252")
        with tempfile.TemporaryDirectory() as tmp:
            sp, out = Path(tmp) / "u.json", Path(tmp) / "u.pptx"
            sp.write_text(json.dumps(spec, ensure_ascii=False), encoding="utf-8")
            for args in ([str(SCRIPTS_DIR / "build_deck.py"), str(sp), "--out", str(out)],
                         [str(SCRIPTS_DIR / "audit_deck.py"), str(out)],
                         [str(SCRIPTS_DIR / "critic_storyline.py"), str(sp)],
                         [str(SCRIPTS_DIR / "critic_storyline.py"), str(out)]):
                r = subprocess.run([sys.executable, *args], capture_output=True, env=env)
                self.assertNotIn(b"UnicodeEncodeError", r.stderr, args)
                self.assertIn(r.returncode, (0, 1), (args, r.stderr[-300:]))

    def test_starter_deck_follows_the_delivery_spec_storyline(self) -> None:
        """build_starter_deck.py tells the same story as examples/q2_delivery_spec.json (same
        slide titles in order), audits clean, and stays DRAFT only for its owner placeholders."""
        spec = json.loads((REPO_ROOT / "examples" / "q2_delivery_spec.json").read_text(encoding="utf-8"))
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "starter.pptx"
            r = _run_cli(str(SCRIPTS_DIR / "build_starter_deck.py"), "--out", str(out))
            self.assertEqual(r.returncode, 0, r.stderr[-300:])
            prs = Presentation(str(out))
            titles = []
            for sl in prs.slides:
                best = max((sh for sh in sl.shapes if sh.has_text_frame and sh.text_frame.text.strip()),
                           key=lambda sh: max((run.font.size.pt for p in sh.text_frame.paragraphs for run in p.runs if run.font.size), default=0))
                titles.append(best.text_frame.text)
            self.assertEqual(titles, [s["title"] for s in spec["slides"]])
            r = _run_cli(str(SCRIPTS_DIR / "audit_deck.py"), str(out))
            self.assertIn("Score: 100/100", r.stdout)
            self.assertIn("DRAFT (3 open items)", r.stdout)


if __name__ == "__main__":
    unittest.main()
