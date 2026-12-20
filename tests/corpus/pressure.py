"""Paired prompts, six briefs, and independent renderer probes."""

import random
import shutil
from build_corpus import OUT, HERE, b, deck, box, chart, CT, I, Presentation, json
from measure import audit, cli, office, pymupdf, sys
import critic_storyline as critic
import audit_deck as auditor
import extract_theme
import render_slides
from PIL import Image

BRIEFS = HERE / "briefs"
BRIEFS.mkdir(exist_ok=True)
cases = [
    (
        "Monthly steering review",
        "delayed orders",
        "Depot",
        "West East North South",
        [36, 24, 15, 5],
        "Shift weekend dispatch to West",
        "Operations",
        "7 July",
        "Move one existing crew",
        "Review the late order log",
    ),
    (
        "Cost diagnostic",
        "avoidable cost ($k)",
        "Contract",
        "Freight Rent Travel Storage",
        [45, 30, 20, 5],
        "Renegotiate freight first",
        "Procurement",
        "12 July",
        "Request revised freight terms",
        "Compare quotes with current rates",
    ),
    (
        "Market entry",
        "eligible accounts",
        "Region",
        "Coast Inland North South",
        [400, 300, 200, 100],
        "Test demand on the coast",
        "Sales",
        "18 July",
        "Call eligible coastal accounts",
        "Record orders and refusals",
    ),
    (
        "Pricing review",
        "discount leakage ($k)",
        "Channel",
        "Direct Partner Retail Online",
        [18, 12, 8, 2],
        "Review direct discounts first",
        "Pricing",
        "19 July",
        "Sample direct invoices",
        "Check exceptions against policy",
    ),
    (
        "Merger integration",
        "open migrations",
        "System",
        "Payroll Billing Orders Ledger",
        [28, 16, 12, 4],
        "Pilot the payroll transfer",
        "Integration",
        "20 July",
        "Rehearse the payroll transfer",
        "Reconcile the two payroll files",
    ),
    (
        "Operating model",
        "unassigned cases",
        "Queue",
        "Returns Repairs Billing Delivery",
        [25, 15, 8, 2],
        "Assign returns to service",
        "Service",
        "24 July",
        "Route returns to service",
        "Check queue ownership",
    ),
]


def brief(i, case):
    topic, metric, unit, names, vals, ask, owner, date, act, test = case
    labels = names.split()
    pairs = list(zip(labels, vals))
    total = sum(vals)
    share = round(vals[0] / total * 100)
    source = f"Source: June {unit.lower()} register (synthetic)"
    path = BRIEFS / str(i)
    path.mkdir(exist_ok=True)
    (path / "input.csv").write_text(
        f"{unit},Amount\n" + "".join(f"{k},{v}\n" for k, v in pairs)
    )
    prompt = f"Prepare four slides for the steering committee on {topic.lower()}. Show {metric} by {unit.lower()}, concentration, and a decision. Request approval to {ask.lower()} within existing staff budget. {owner} must {act.lower()} by {date}, then {test.lower()} by 31 July. {source}. Use the attached CSV."
    if i == 4:
        prompt += " Brand requires Arial and violet #6D28D9."
    if i == 6:
        prompt += " Operations checks routing under Service accountability."
    (path / "prompt.txt").write_text(prompt)
    if i < 4:
        plain = Presentation()
        plain.slide_width = I(13.333)
        for heading, body in [
            (topic, "Steering committee • June"),
            (metric.capitalize(), ""),
            (
                "Concentration",
                f"{labels[0]} represents {share}% of {total} {metric}.\nThe other areas account for {total-vals[0]}.",
            ),
            (
                "Next steps",
                f"{ask} within the existing budget.\n{owner} to {act.lower()} by {date}.\n{test} by 31 July.",
            ),
        ]:
            s = plain.slides.add_slide(plain.slide_layouts[1 if body else 5])
            s.shapes.title.text = heading
            if body:
                s.placeholders[1].text = body
            else:
                c = chart(s, CT.COLUMN_CLUSTERED, labels, [vals])
                c.has_title = False
            box(s, source, y=6.9, h=0.35, pt=10)
        plain.save(D / f"plain{i}.pptx")
    titles = [
        ask + " within the current budget",
        f"{labels[0]} leads with {vals[0]} of {total} {metric}",
        f"The two largest areas account for {sum(vals[:2])} of {total} {metric}",
        f"Approve the plan so {owner} can start by {date}",
    ]
    if i == 5:
        titles[2] = "Payroll moves first and reconciliation follows in July"
    if i == 6:
        titles[2] = (
            "Service takes responsibility for returns and Operations checks routing"
        )
    (path / "DECK.md").write_text(
        f"# Decide • {topic}\n\n{prompt}\n\n## Numbers that answer the question\n\n{' + '.join(map(str,vals))} = {total}. {vals[0]} / {total} ≈ {share}%. Top two = {sum(vals[:2])}.\n\n## Recommendation\n\n{titles[0]}.\n\n"
        + "\n".join(f"{j}. {t}" for j, t in enumerate(titles, 1)),
        encoding="utf8",
    )
    slides = [
        dict(
            type="cover",
            title=titles[0],
            subtitle=topic + "  |  Steering committee, June",
        ),
        dict(
            type="chart_table",
            title=titles[1],
            chart_heading=metric.capitalize(),
            highlight=labels[0],
            bars=[dict(label=k, value=v) for k, v in pairs[::-1]],
            note=f"{labels[0]} accounts for {share}% of the total.",
        ),
        dict(
            type="comparison_table",
            title=titles[2],
            columns=[
                dict(label=k, width=w, align=a)
                for k, w, a in [
                    (unit, 4, "left"),
                    (metric.capitalize(), 4, "right"),
                    ("Running total", 4, "right"),
                ]
            ],
            rows=[
                [k, str(v), str(sum(vals[: j + 1]))] for j, (k, v) in enumerate(pairs)
            ],
            highlight_row=1,
        ),
        dict(
            type="decision_ask",
            title=titles[3],
            ask=ask + " within the current staffing budget.",
            actions=[
                dict(action=t, owner=owner, due=d)
                for t, d in [(act, date), (test, "31 July")]
            ],
            facts=[dict(label=k, value=str(v)) for k, v in pairs],
        ),
    ]
    if i == 5:
        slides[2] = dict(
            type="timeline",
            title=titles[2],
            steps=[
                dict(headline=t, owner=owner, start=j, end=j, detail=d)
                for j, (t, d) in enumerate([(act, date), (test, "31 July")], 1)
            ],
            axis_labels=["20 July", "31 July"],
        )
    if i == 6:
        slides[2] = dict(
            type="raci",
            title=titles[2],
            roles=["Service", "Operations"],
            rows=[[act, "A/R", "I"], [test, "A", "R"]],
        )
    spec = dict(
        default_source=source,
        slides=slides,
        theme="violet_flat" if i == 4 else "neutral_slate",
    )
    sp = path / "spec.json"
    sp.write_text(json.dumps(spec, indent=2))
    cli(
        "csv_to_spec",
        path / "input.csv",
        "--out",
        D / f"csv{i}.json",
        "--source",
        source,
    ).check_returncode()
    cr = critic.critique_storyline(sp)
    results["critic" + str(i)] = cr["partner_score"], [
        f for f in cr["issues"] if f["severity"] == "HIGH"
    ]
    b.build_from_spec(sp, D / f"skill{i}.pptx", None)
    return slides


def hostile():
    long = " ".join(
        (
            "The committee needs detailed evidence before it approves the proposed changes to the regional distribution network and the underlying staffing model for the second phase of the planned transition period"
        ).split()[:30]
    )
    label = "Regional administration and cross-border exception handling"
    bars = [dict(label=label + str(i), value=i) for i in range(25)]
    side = dict(
        heading="Variance",
        bars=[dict(label=k, value=v) for k, v in zip("ABCD", [0, -3, 8, 8])],
    )
    cols = [dict(label="Area", width=2), dict(label="Status", width=4, is_status=True)]
    line = dict(categories=["June"], series=[dict(name="Net", values=[4])])
    cases = dict(
        cover={},
        exec_summary=dict(items=[dict(headline=label, detail=long)] * 7),
        chart_table=dict(chart_heading="Volume", bars=bars),
        dual_ranked=dict(left=side, right=side),
        hero_metric=dict(
            metric="$9,250,000,000.25",
            metric_label=label,
            blocks=[dict(heading=label, body=long)],
        ),
        comparison_table=dict(columns=cols, rows=[[label, long]] * 4),
        timeline=dict(
            steps=[dict(when="June", headline=label, detail=long, owner="Operations")]
            * 6
        ),
        decision_ask=dict(
            ask=long, actions=[dict(action=long, owner=label, due="May")] * 5
        ),
        waterfall=dict(
            steps=[
                dict(label=k, value=v, kind=t)
                for k, v, t in [
                    ("Open", 3, "start"),
                    ("Loss", -8, "delta"),
                    ("Close", -5, "total"),
                ]
            ]
        ),
        line_chart=line,
        matrix_2x2=dict(
            points=[dict(label=f"Zone {i}", x=50, y=50) for i in range(15)]
        ),
        rag_matrix=dict(columns=cols, rows=[[label, "Amber"]] * 9),
        grouped_column=dict(categories=[dict(label=label, before=0, after=0)]),
        stacked_column=dict(
            categories=list("ABC"), base_values=[0, 0, 0], top_values=[0, 0, 0]
        ),
        dumbbell=dict(rows=[dict(label=label, before=0, after=0)]),
        bullet=dict(rows=[dict(label=label, actual=150.25, target=100)], unit="%"),
        diverging_bar=dict(
            pos_labels=["Yes"],
            neg_labels=["No"],
            rows=[dict(label=label, pos=[0], neg=[100])],
        ),
        harvey_matrix=dict(
            criteria=[label] * 5,
            options=[dict(name=label, scores=[0, 25, 50, 75, 100])],
        ),
        swimlane=dict(
            stages=[label] * 5, lanes=[dict(name=label, steps=[dict(col=1, text=long)])]
        ),
        driver_tree=dict(
            root=dict(label=label),
            branches=[dict(label=label, leaves=[dict(label=label)] * 4)] * 4,
        ),
        agenda=dict(items=[dict(heading=label)] * 8),
        raci=dict(roles=["IT", "Ops"], rows=[[label, "A", "A"]]),
    )
    assert set(cases) == set(b.RENDERERS)
    cases["eight"] = dict(
        type="line_chart",
        categories=["Jan", "Feb", "Mar"],
        series=[dict(name=f"Area {i}", values=[i, 4, 5]) for i in range(8)],
        direct_labels=True,
    )
    cases["missing"] = dict(
        type="chart_table",
        chart_heading="Volume",
        bars=[dict(label="West", value=None)],
    )
    for name, opts in cases.items():
        sp = D / (name + ".json")
        slide = dict(
            title=(
                long
                if name == "cover"
                else "The team must review the variance before rollout"
            ),
            **opts,
        )
        slide.setdefault("type", name)
        sp.write_text(
            json.dumps(
                dict(default_source="Source: Synthetic register", slides=[slide])
            )
        )
        try:
            b.build_from_spec(sp, D / (name + ".pptx"), None)
        except Exception as error:
            results[name] = [type(error).__name__, str(error)]


def render():
    files = sorted(D.glob("*.pptx"))
    pdf = D / "pdf"
    assert not office(files, pdf)
    trial = []
    for p in files:
        with pymupdf.open(pdf / (p.stem + ".pdf")) as doc:
            for j, page in enumerate(doc, 1):
                png = D / f"{p.stem}-{j}.png"
                page.get_pixmap(matrix=pymupdf.Matrix(1.5, 1.5)).save(png)
                if (
                    p.stem.startswith(("plain", "skill", "clean"))
                    and p.stem[-1] in "123"
                    and (j > 1 or p.stem.endswith("1") or p.stem.startswith("clean"))
                ):
                    trial.append((png, p.stem[:5]))
        a = auditor.audit_pptx(p)
        results[p.stem] = [
            a["score"],
            a["ship_status"],
            [sorted(set(f["tell"] for f in s["findings"])) for s in a["slides"]],
            sum(
                not any(auditor.gate_tier(f) != "FINISH" for f in s["findings"])
                and not any(o["slide"] == s["slide"] for o in a["open_items"])
                for s in a["slides"]
            ),
        ]
    blind = HERE.parent / "blind_test"
    imgs = blind / "images"
    imgs.mkdir(exist_ok=True, parents=True)
    random.Random(17).shuffle(trial)
    key = {}
    for j, (png, arm) in enumerate(trial):
        shutil.copyfile(png, imgs / f"{j}.png")
        key[j] = [arm, png.name]
    assert len(key) == 30, len(key)
    (blind / "key.json").write_text(json.dumps(key))
    render_slides.build_contact_sheet(
        sorted(D.glob("*-?.png")), D / "sheet.png", cols=5, thumb_w=315, pad=8
    )


def run():
    D.mkdir(exist_ok=True)
    for i, c in enumerate(cases, 1):
        brief(i, c)
    hostile()
    for i, focus in enumerate(["adoption", "growth"]):
        original = audit(OUT / f"slop_{i}.pptx", "--no-cover")
        assert original["score"] == 0
        spec = dict(
            hypothesis=True,
            sticker="Hypothesis",
            default_source="[SOURCE NEEDED: validated register]",
            slides=[
                dict(
                    type="exec_summary",
                    title=f"We need evidence before we can forecast {focus}",
                    items=[
                        dict(
                            headline="Reconcile the reported rates",
                            detail="The source gives no period or denominator.",
                        ),
                        dict(
                            headline="Verify the population",
                            detail="[DATA NEEDED: eligible accounts and period]",
                        ),
                    ],
                    ask="Defer the forecast until the counts reconcile.",
                ),
                dict(
                    type="decision_ask",
                    title="Approve a check of the underlying records",
                    actions=[
                        dict(
                            action=f"Verify the {focus} calculation",
                            owner="[DATA NEEDED: owner]",
                            due="[DATA NEEDED: date]",
                        )
                    ],
                    ask="Withhold the forecast until the source is confirmed.",
                ),
            ],
        )
        path = D / f"redesign{i}.json"
        path.write_text(json.dumps(spec, indent=2))
        results[f"review{i}"] = critic.critique_storyline(path)["issues"]
        b.build_from_spec(path, D / f"redesign{i}.pptx", None)
    for i, t in enumerate(
        [
            "rank",
            "mixarea",
            "line",
            "tornado",
            "vendor",
            "benchmark",
            "sizing",
            "risk",
            "process",
            "bridge",
        ]
    ):
        shutil.copyfile(OUT / f"clean_{t}.pptx", D / f"clean{i}1.pptx")
    for i in (1, 2):
        cli(
            "fix_deck",
            D / f"skill{i}.pptx",
            "--out",
            D / f"polish{i}.pptx",
            "--font",
            "Calibri",
            "--remove-edge-strips",
        ).check_returncode()
    themes = json.loads((HERE.parents[1] / "themes.json").read_text())
    for name, v in themes.items():
        p = D / (name + ".pptx")
        b.build_from_spec(BRIEFS / "1/spec.json", p, name)
        theme = extract_theme.extract_theme(p)
        results[name + " match"] = [
            theme["accent"],
            theme["font"],
            v["accent"],
            v["font"],
        ]
    results["fifth"] = extract_theme.extract_theme(OUT / "clean_mixarea.pptx")
    (D / "themes.json").write_text(
        json.dumps({k: extract_theme.extract_theme(D / (k + ".pptx")) for k in themes})
    )
    render()
    (HERE / (sys.argv[1] + "-build.json")).write_text(json.dumps(results, indent=2))


if __name__ == "__main__":
    D = OUT / (sys.argv[1] + "-build")
    results = {}
    run()
