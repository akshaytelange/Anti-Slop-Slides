"""Generate synthetic cases locally. Run from the repository root."""

import io
import json
import sys
import zipfile
from pathlib import Path

import msoffcrypto
from PIL import Image, ImageDraw
from pptx import Presentation
from pptx.chart.data import CategoryChartData, XyChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE as CT
from pptx.enum.shapes import MSO_SHAPE as S
from pptx.enum.text import PP_ALIGN
from pptx.oxml.xmlchemy import OxmlElement
from pptx.util import Inches as I, Pt

HERE = Path(__file__).resolve().parent
OUT = HERE / "out"
OUT.mkdir(exist_ok=True)
sys.path.insert(0, str(Path("scripts").resolve()))
import build_deck as b

manifest = []
ink = "1E293B"


def deck(width=13.333):
    p = Presentation()
    p.slide_width = I(width)
    return p


def box(
    s, t, x=0.6, y=0.4, w=12, h=0.64, pt=24, fill=None, kind=S.RECTANGLE, color=ink
):
    args = list(map(I, (x, y, w, h)))
    if fill:
        sh = s.shapes.add_shape(kind, *args)
        sh.fill.solid()
        sh.fill.fore_color.rgb = RGBColor.from_string(fill)
        sh.line.fill.background()
        sh.shadow.inherit = False
    else:
        sh = s.shapes.add_textbox(*args)
    sh.text_frame.word_wrap = True
    sh.text = t
    for para in sh.text_frame.paragraphs:
        para.alignment = PP_ALIGN.LEFT
        para.font.name = "Calibri"
        para.font.size = Pt(pt)
        for r in para.runs:
            r.font.name = "Calibri"
            r.font.size = Pt(pt)
            r.font.bold = pt >= 22
            r.font.color.rgb = RGBColor.from_string(color)
    return sh


def page(p, name, note, title="", tells=()):
    s = p.slides.add_slide(p.slide_layouts[6])
    label = {"clean": "clean_consulting", "slop": "ai_slop"}.get(
        name.split("_")[0], "edge_case"
    )
    manifest.append(
        dict(
            deck=name + ".pptx",
            slide=len(p.slides),
            label=label,
            expected_tells=list(tells),
            should_ship=not tells and note != "empty",
            notes=note,
        )
    )
    if title:
        box(s, title, w=p.slide_width / I(1) - 1)
    if label == "clean_consulting" and title:
        box(s, "Source: Operations review, June | Synthetic", y=6.91, pt=10, h=0.35)
    return s


def chart(s, kind, labels, values, default=False):
    if kind == CT.XY_SCATTER:
        data = XyChartData()
        series = data.add_series("Hours vs cost")
        for pair in [(1, 8), (3, 12), (6, 19), (7, 26)]:
            series.add_data_point(*pair)
    else:
        data = CategoryChartData()
        data.categories = labels
        for i, v in enumerate(values):
            data.add_series("Series 1" if default else ["Local", "Export"][i], v)
    c = s.shapes.add_chart(kind, I(0.7), I(1.5), I(10), I(4.8), data).chart
    c.has_legend = len(values) > 1
    if kind != CT.XY_SCATTER:
        c.plots[0].has_data_labels = True
    if default:
        c.chart_title.text_frame.text = "Chart Title"
    return c


def clean():
    for j, (note, title, typ, extra) in enumerate(
        [
            (
                "columns",
                "The west depot processes the most orders",
                CT.COLUMN_CLUSTERED,
                [],
            ),
            ("rank", "West ships twice as many orders as East", CT.BAR_CLUSTERED, []),
            (
                "mix",
                "Local orders account for most shipments in the west",
                CT.BAR_STACKED_100,
                [[40, 55, 70]],
            ),
            ("line", "Weekly volume halves over the pilot", CT.LINE, []),
            ("scatter", "Longer jobs cost more to deliver", CT.XY_SCATTER, []),
            (
                "tornado",
                "Demand has the largest effect on profit",
                CT.BAR_STACKED,
                [[-60, -45, -30]],
            ),
        ]
    ):
        p = deck()
        name = "clean_" + note
        s = page(p, name, note, title)
        labels = {3: ["Week A", "Week B", "Week C"], 5: ["Demand", "Price", "Mix"]}.get(
            j, ["West", "Central", "East"]
        )
        c = chart(s, typ, labels, [[60, 45, 30]] + extra)
        if j in (1, 5):
            c.category_axis.reverse_order = True
        if j == 3:
            box(s, "Local orders", 10.8, 3.6, 2, 0.5, 14)
        if j == 4:
            box(s, "Job cost ($) by hours worked", y=1.04, pt=13)
        p.save(OUT / (name + ".pptx"))
    p = deck()
    s = page(
        p, "clean_mixarea", "Marimekko", "West has the largest share of local shipments"
    )
    x = 0.7
    for region, w, v in [("West", 6, 0.8), ("Central", 4, 0.5), ("East", 2, 0.25)]:
        box(s, region, x, 1.3, w, 0.5, 14)
        box(s, f"Export {1-v:.0%}", x, 1.9, w, 4 * (1 - v), 14, "CFDCE6")
        box(
            s,
            f"Local {v:.0%}",
            x,
            1.9 + 4 * (1 - v),
            w,
            4 * v,
            14,
            "27496B",
            color="FFFFFF",
        )
        x += w
    box(s, "Width represents total shipments", y=6, pt=13)
    p.save(OUT / "clean_mixarea.pptx")
    for i, (title, body) in enumerate(
        [
            (
                "Approve the depot trial before leases renew",
                "Demand is steady. Rent rises in July. Can we share space? Test a shared depot in June.",
            ),
            (
                "The service lead should own dispatch exceptions",
                "Operations director\n    Dispatch lead     •     Service lead     •     Depot lead\n                                       Returns and exceptions",
            ),
            (
                "Reachable accounts support a limited sales trial",
                "TAM   800 accounts × $500 = $400,000\nSAM   300 eligible × $500 = $150,000\nSOM   30 wins × $500 = $15,000",
            ),
            (
                "The upgrade pays back in two years",
                "Outlay $100. Annual cash flow $50 for three years. Payback 100 / 50 = 2 years.\nNPV at 10% = 50 / 1.1 + 50 / 1.21 + 50 / 1.331 − 100 = $24.34",
            ),
            (
                "Buyers need a reliable delivery window",
                "“I can plan around a late truck if I know when it will arrive.”\nBuyer interview, June",
            ),
            (
                "Buyers prefer earlier notice to faster delivery",
                "Five of seven buyers asked for advance notice. Two preferred shorter lead times.",
            ),
            ("Capacity constraints explain the delays", "Operations   /   Dispatch"),
            (
                "The team needs a decision on staffing",
                "Review demand     /     Test capacity     /     Approve staffing",
            ),
            (
                "Dispatch needs a second review",
                "The night shift has no backup dispatcher.",
            ),
            (
                "The pilot needs another week",
                "The last depot has yet to submit its log.",
            ),
            (
                "Local teams can share dispatch",
                "One dispatcher covers both depots on alternating shifts.",
            ),
            ("The service team is missing its targets", ""),
            ("Procurement should test the cheaper bid", ""),
        ]
    ):
        note = "SCQA org sizing NPV quote synthesis divider agenda tracker sticker illustrative dashboard RAG".split()[
            i
        ]
        p = deck()
        s = page(p, "clean_" + note, note, title)
        if body:
            box(s, body, 0.75, 2.2, 11.7, 3, 19)
        if 8 <= i <= 10:
            box(
                s,
                ["Review / Capacity", "Preliminary", "Illustrative"][i - 8],
                0.55,
                0.02,
                2.8,
                0.34,
                10,
            )
        if i == 11:
            for k, t in enumerate(
                ["Orders  340", "Late  32", "Returns  14", "Backlog  75"]
            ):
                box(s, t, 0.65 + 3 * k, 2, 2.7, 1.45, 17, "DFE8EF")
            box(
                s,
                "Late orders exceed the monthly limit of 20. The backlog limit is 50.",
                y=4,
                pt=16,
            )
        if i == 12:
            for k, (t, col) in enumerate(
                [
                    ("Quality   Pass", "1E8252"),
                    ("Price   Review", "D59A16"),
                    ("Safety   Fail", "C12834"),
                ]
            ):
                box(s, "", 0.7, 2 + k, 0.3, 0.3, 12, col, S.OVAL)
                box(s, t, 1.2, 1.88 + k, 5, 0.6, 16)
        p.save(OUT / ("clean_" + note + ".pptx"))
    for note, title, rows in [
        (
            "harvey",
            "The lower bid has weaker support",
            ["Bid|Price|Support", "A|●|◔", "B|◑|●"],
        ),
        (
            "vendor",
            "Bid A has the highest weighted score",
            ["Bid|Cost / 50|Speed / 50|Score", "A|45|42|87", "B|40|40|80"],
        ),
        (
            "benchmark",
            "West clears orders faster than peers",
            ["Hours|West|Peers", "Pick|3|5", "Pack|1|2"],
        ),
        (
            "risk",
            "The lease deadline puts launch at risk",
            [
                "Risk|Owner|Response|Due",
                "Expiry|Legal|Renew|June",
                "Delay|Ops|Reserve space|May",
            ],
        ),
        (
            "appendix",
            "Depot teams log each exception before dispatch",
            ["Depot|Control|Review"]
            + [
                f"Site {i}|Check order count against the signed manifest|Shift lead reviews each missing parcel before release"
                for i in range(9)
            ],
        ),
    ]:
        p = deck()
        s = page(p, "clean_" + note, note, title)
        n = len(rows[0].split("|"))
        table = s.shapes.add_table(len(rows), n, I(0.6), I(1.4), I(12), I(5)).table
        if note == "appendix":
            for col, w in zip(table.columns, [1.4, 5, 5.6]):
                col.width = I(w)
        for i, row in enumerate(rows):
            for j, t in enumerate(row.split("|")):
                cell = table.cell(i, j)
                cell.text = t
                para = cell.text_frame.paragraphs[0]
                para.font.size = Pt(11 if len(rows) > 5 else 16)
                para.alignment = PP_ALIGN.RIGHT if j else PP_ALIGN.LEFT
        p.save(OUT / ("clean_" + note + ".pptx"))
    for note, root, a, d in [
        ("MECE", "Late orders", "Late pick", "Late transit"),
        ("value", "Profit", "Revenue", "Cost"),
        ("hypothesis", "Lost sales", "Price too high", "Product unavailable"),
    ]:
        exhibit(
            note,
            "driver_tree",
            root + " depends on two factors",
            root=dict(label=root),
            branches=[
                dict(label=k, leaves=[dict(label=z) for z in ("Local", "Export")])
                for k in (a, d)
            ],
        )
    for note in ("bridge", "savings"):
        exhibit(
            note,
            "waterfall",
            "Lower rent cuts annual costs from $50 to $40",
            prefix="$",
            chart_heading="Annual cost",
            steps=[
                dict(label=l, value=v, kind=k)
                for l, v, k in [
                    ("Start", 50, "start"),
                    ("Rent", -10, "delta"),
                    ("End", 40, "total"),
                ]
            ],
        )
    exhibit(
        "gantt",
        "timeline",
        "The pilot precedes the rollout",
        steps=[
            dict(headline=t, start=i, end=i + 1, owner=o, detail=t)
            for i, t, o in [(1, "Pilot", "Ops"), (3, "Rollout", "IT")]
        ],
    )
    exhibit(
        "raci",
        "raci",
        "Operations owns the launch",
        roles=["Ops", "IT"],
        rows=[["Launch", "A", "R"], ["Test", "C", "A/R"]],
    )
    exhibit(
        "process",
        "swimlane",
        "Operations approves orders before dispatch",
        stages=["Check", "Release"],
        lanes=[
            dict(name=t, steps=[dict(col=i, text=v)])
            for i, (t, v) in enumerate([("Ops", "Approve"), ("Depot", "Dispatch")])
        ],
    )
    exhibit(
        "ask",
        "decision_ask",
        "Approve the pilot this week",
        ask="Approve the June pilot within budget",
        actions=[dict(action="Start pilot", owner="Ops", due="1 June")],
    )


def exhibit(note, kind, title, **kwargs):
    p = deck()
    s = page(p, "clean_" + note, note)
    b.RENDERERS[kind](
        s,
        b.load_theme("neutral_slate"),
        dict(title=title, **kwargs),
        1,
        "Source: Synthetic cost ledger",
    )
    p.save(OUT / ("clean_" + note + ".pptx"))


def tiles(s, n):
    for i in range(n):
        sh = box(
            s,
            ["◆  Reach", "✦  Speed", "●  Growth", "★  Quality"][i] + f"\n{21+i}%",
            0.7 + i * 12 / n,
            2,
            11 / n,
            1.8,
            18,
            "D9C7FF",
            S.ROUNDED_RECTANGLE,
        )
        for para in sh.text_frame.paragraphs:
            para.alignment = PP_ALIGN.CENTER
        eff = sh._element.spPr.find(b.qn("a:effectLst"))
        sd = OxmlElement("a:outerShdw")
        sd.set("dist", "50000")
        sd.append(OxmlElement("a:srgbClr"))
        sd[0].set("val", "663399")
        eff.append(sd)


def probes():
    for n in range(3):
        name = f"slop_{n}"
        p = deck()
        s = page(
            p,
            name,
            "cards",
            "Growth: Unlock the next wave" if n == 0 else "Strategy — a pivotal shift",
            [19, 12, 31, 30, 24, 8, 2, 9, 3, 4 if n == 0 else 13]
            + ([5, 17] if n == 0 else [28]),
        )
        box(s, "STRATEGY", 0.55, 0.02, 3, 0.31, 12)
        strip = box(s, "", 0, 0, 0.17, 7.5, 12, "7722DD")
        strip.fill.gradient()
        for stop, c in zip(strip.fill.gradient_stops, ["6600DD", "CB91FF"]):
            stop.color.rgb = RGBColor.from_string(c)
        tiles(s, 3 if n == 0 else 4)
        glow = OxmlElement("a:glow")
        glow.set("rad", "85000")
        glow.append(OxmlElement("a:srgbClr"))
        glow[0].set("val", "7722DD")
        strip._element.spPr.find(b.qn("a:effectLst")).append(glow)
        box(s, "Key takeaway: Accelerate growth", 0.5, 6, 12.3, 0.8, 18, "CEB4FF")
        s = page(
            p, name, "wall", "Performance: Reach 94.73% adoption", [12, 29, 8, 7, 2, 4]
        )
        box(
            s,
            "\n".join(
                "🚀 Leverage " + t + " across markets"
                for t in ["insights", "talent", "resources", "speed", "scale", "data"]
            ),
            0.6,
            1.6,
            11,
            4,
            18,
        )
        s = page(p, name, "pie", "Challenges and Future Prospects", [11, 15, 29])
        chart(s, CT.PIE, list("ABCDEFGHI"), [list(range(1, 10))], True)
        p.save(OUT / (name + ".pptx"))
    p = deck()
    name = "edge_Δ review"

    def edge(note, *ids):
        return page(p, name, note, "The pilot needs more time", ids)

    s = edge("group", 28, 24, 2, 9, 8)
    tiles(s, 4)
    s.shapes.add_group_shape(list(s.shapes)[1:])
    s = edge("image", 30)
    buf = io.BytesIO()
    im = Image.new("RGB", (500, 60), "white")
    ImageDraw.Draw(im).text((10, 10), "Key takeaway: Grow faster", fill="black")
    im.save(buf, "PNG")
    s.shapes.add_picture(io.BytesIO(buf.getvalue()), I(1), I(3), I(9))
    s = edge("table tiles", 28, 8)
    tab = s.shapes.add_table(1, 4, I(0.6), I(2), I(12), I(2)).table
    for i in range(4):
        tab.cell(0, i).text = f"Sales {i+1}%"
    s = edge("notes")
    s.notes_slide.notes_text_frame.text = "Unlock leverage pivotal"
    edge("hidden")._element.set("show", "0")
    box(edge("ghost", 29), "[XX]   Source: TBD", y=2)
    page(p, name, "empty")
    s = edge("content rail")
    box(s, "Q", 0, 0, 0.32, 7.5, 12, "DDDDDD")
    box(s, "", 12.99, 0, 0.3, 7.5, 12, "DDDDDD", S.UP_ARROW)
    s = edge("RTL")
    box(s, "خطة العمل", y=2)._element.txBody.p_lst[0].get_or_add_pPr().set("rtl", "1")
    page(
        p,
        name,
        "long",
        "The team needs " + ("another week of field testing " * 9),
        [12, 29],
    )
    p.save(OUT / (name + ".pptx"))
    for note in ["master", "layout", "dark", "timing"]:
        name = "edge_" + note
        p = deck(10 if note == "dark" else 13.333)
        for i in range(80 if note == "timing" else 1):
            s = page(
                p,
                name,
                note,
                "Operations must approve the pilot",
                {"master": [31], "layout": [19]}.get(note, []),
            )
        if note == "dark":
            s.background.fill.solid()
            s.background.fill.fore_color.rgb = RGBColor.from_string("112233")
            s.shapes[0].text_frame.paragraphs[0].runs[0].font.color.rgb = (
                RGBColor.from_string("FFFFFF")
            )
        if note in ("layout", "master"):
            sh = (
                box(s, "OVERVIEW", 0.5, 0, 3, 0.35, 12)
                if note == "layout"
                else box(s, "", 0, 0, 0.2, 7.5, 12, "336699")
            )
            if note == "layout":
                sh._element.nvSpPr.nvPr.append(OxmlElement("p:ph"))
            dest = s.slide_layout if note == "layout" else s.slide_layout.slide_master
            sh._element.nvSpPr.cNvPr.set("id", "900")
            dest.shapes._spTree.append(sh._element)
        p.save(OUT / (name + ".pptx"))
    from diagram import diagram

    p = deck()
    diagram(page(p, "edge_diagram", "SmartArt data part", "The team must review demand", [4]))
    p.save(OUT / "edge_diagram.pptx")
    src = OUT / "edge_dark.pptx"
    (OUT / "broken.pptx").write_bytes(b"PK broken")
    with src.open("rb") as f, (OUT / "locked.pptx").open("wb") as g:
        msoffcrypto.OfficeFile(f).encrypt("synthetic", g)
    with zipfile.ZipFile(src) as z, zipfile.ZipFile(OUT / "sample.potx", "w") as out:
        for k in z.namelist():
            out.writestr(
                k,
                z.read(k).replace(
                    b"presentationml.presentation.main", b"presentationml.template.main"
                ),
            )
    manifest.append(dict(next(r for r in manifest if r["notes"] == "dark"), deck="sample.potx", notes="template"))


if __name__ == "__main__":
    clean()
    probes()
    (HERE / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf8")
