import json
from copy import deepcopy
from pathlib import Path
from zipfile import ZipFile

import pytest
from pptx import Presentation
from pptx.oxml.ns import qn
import build_deck as b
import critic_storyline as critic
import evidence_checks as checks
import storyboard as story

EXAMPLES = Path(__file__).resolve().parents[1] / "examples" / "charts"


def spec(name):
    return json.loads((EXAMPLES / (name + ".json")).read_text(encoding="utf8"))


def line(vals, **extra):
    return dict(
        title="Service capacity",
        type="line_chart",
        id="trend",
        categories=list("ABCD"[: len(vals)]),
        series=[dict(name="Units", values=vals)],
        **extra
    )


def shapes(s):
    p = Presentation()
    p.slide_width = b.SLIDE_W
    slide = p.slides.add_slide(p.slide_layouts[6])
    b.RENDERERS[s["type"]](slide, b.load_theme("neutral_slate"), s, 1, "Synthetic")
    return list(slide.shapes)


def chart(s):
    return next(o.chart for o in shapes(s) if o.has_chart)


@pytest.mark.parametrize(
    "data", [[None, None], [float("nan"), 1], [True, 3], [1, float("inf")]]
)
def test_bad_numbers(data):
    with pytest.raises(ValueError):
        shapes(line(data))


@pytest.mark.parametrize("cut", [0, -1, 3, True, "1", 1.5])
def test_bad_cutoff(cut):
    with pytest.raises(ValueError):
        shapes(line([1, 2, 3], first_forecast=cut))


def test_length():
    s = line([1, 2])
    s["categories"].append("extra")
    with pytest.raises(ValueError, match="one value"):
        chart(s)
    assert list(checks.checks(dict(slides=[s])))[0]["check"] == "Time series"


@pytest.mark.parametrize("data", [[None, 0, 10], [0, None, 3], [1, 0, None]])
def test_missing_is_not_zero(data):
    c = chart(line(data))
    assert list(c.series[0].values) == data
    assert c._chartSpace.find(".//" + qn("c:dispBlanksAs")).get("val") == "gap"


@pytest.mark.parametrize("cut", [1, 2, 3])
def test_first_prediction_is_dashed(cut):
    data = [4, 8, 12, 16][: cut + 1]
    c = chart(line(data, first_forecast=cut))
    assert list(c.series[0].values) == data[:-1] + [None]
    assert list(c.series[1].values) == [None] * (cut - 1) + data[-2:]
    assert c.series[1]._element.find(".//" + qn("a:prstDash")).get("val") == "dash"


def test_gap_before_estimate():
    c = chart(line([0, None, 7], first_forecast=2))
    assert list(c.series[1].values) == [None, None, 7]


@pytest.mark.parametrize("scale,grid", [(True, False), (False, False), (True, True)])
def test_guides(scale, grid):
    c = chart(line([1, 2, 3], gridlines=grid, show_scale=scale))
    assert c.value_axis.has_major_gridlines == grid
    assert c.value_axis.visible == scale


def test_events_are_native():
    c = chart(spec("visuals")["slides"][2])
    labels = c.series[0]._element.findall(".//" + qn("c:dLbl"))
    assert len(labels) == 1 and labels[0].find(qn("c:idx")).get("val") == "4"
    assert "Logging restarted" in labels[0].xml
    with pytest.raises(ValueError):
        chart(line([1, None], events=[dict(index=1, series="Units", text="Lost")]))


def test_panels_and_matrix():
    a, m = spec("visuals")["slides"][-2:]
    panels = [o.chart for o in shapes(a) if o.has_chart]
    assert len(panels) == 5 and {
        (p.value_axis.minimum_scale, p.value_axis.maximum_scale) for p in panels
    } == {(65, 100)}
    t = next(o.table for o in shapes(m) if o.has_table)
    assert t.cell(4, 4).text == "77%"
    assert t.cell(4, 0).text == "East"
    assert t.cell(0, 4).text == "Jun"


def test_saved_chart_workbooks(tmp_path):
    p = tmp_path / "x.pptx"
    b.build_from_spec(EXAMPLES / "visuals.json", p, None)
    with ZipFile(p) as z:
        assert len([x for x in z.namelist() if x.endswith(".xlsx")]) == 8
    assert len(Presentation(str(p)).slides) == 5


@pytest.mark.parametrize(
    "c",
    [
        dict(kind="rate", count=80, eligible=0, display="80%"),
        dict(kind="rate", count=12, eligible=60, display="80%"),
        dict(kind="bridge", basis="median", opening=1, flows=[2], display="3"),
        dict(kind="threshold", actual=59.6, minimum=60, met=True),
        dict(
            kind="period",
            periods=[["2024-01", "2024-12"], ["2025-01", "2025-09"]],
            series="Units",
            points=[0, 1],
            display="3",
        ),
        dict(
            kind="yoy",
            periods=[["2024-08", "2024-08"], ["2025-07", "2025-07"]],
            series="Units",
            points=[0, 1],
            display="3",
        ),
        dict(kind="change", series="Units", points=[0, 1], display="42"),
    ],
)
def test_bad_claim(c):
    findings = list(
        checks.checks(
            dict(
                slides=[line([2, 5], note="80% and 3")],
                evidence_checks=[dict(c, slide="trend")],
            )
        )
    )
    assert findings[0]["check"] == "Evidence check"


def test_good_claims():
    s = line([2, 5], note="80% and 3")
    for c in [
        dict(kind="rate", count=4, eligible=5, display="80%"),
        dict(kind="bridge", basis="additive", opening=5, flows=[-3, 1], display="3"),
        dict(kind="threshold", actual=59.6, minimum=60, met=False),
        dict(
            kind="yoy",
            periods=[["2024-07", "2024-07"], ["2025-07", "2025-07"]],
            series="Units",
            points=[0, 1],
            display="3",
        ),
    ]:
        checks.check_claim(s, c)


def test_claim_targets_stable_ids(tmp_path):
    s = spec("rollout")
    s["evidence_checks"][0]["count"] = 73
    s["slides"][1], s["slides"][2] = s["slides"][2], s["slides"][1]
    p = tmp_path / "changed.json"
    p.write_text(json.dumps(s))
    assert any(
        x["slide"] == 2 and x["check"] == "Evidence check"
        for x in critic.critique_storyline(p)["issues"]
    )


def test_live_and_read():
    s = spec("rollout")
    orig = deepcopy(s)
    a, b2, notes = story.compile_pair(s)
    assert s == orig and len(a["slides"]) == 6 and len(b2["slides"]) == 4
    assert checks.transitions(a) == {(3, 4), (4, 5)}
    assert not list(checks.checks(a)) and not list(checks.checks(b2))
    assert a["slides"][-1] == b2["slides"][-1]
    assert s["storyboard"]["mechanism"] in notes
    assert "Scoring-key" not in story.reader_test(s["storyboard"]["questions"])


def test_do_not_excuse_duplicate(tmp_path):
    a = story.compile_pair(spec("rollout"))[0]
    a["slides"][3] = dict(a["slides"][2], id=a["slides"][3]["id"])
    p = tmp_path / "duplicate.json"
    p.write_text(json.dumps(a))
    issues = {i["check"] for i in critic.critique_storyline(p)["issues"]}
    assert {"Repeated slide", "Invalid reveal"} <= issues


@pytest.mark.parametrize("fault", ["condition", "mechanism", "reveal"])
def test_missing_story_step(fault):
    d = spec("rollout")
    if fault == "condition":
        d["storyboard"]["conditions"].append("unless shutdown")
    if fault == "mechanism":
        d["storyboard"]["mechanism"] = "An unsupported mechanism"
    if fault == "reveal":
        d["storyboard"]["steps"]["learning"]["reveals"][1]["add"] = [0]
    with pytest.raises(ValueError):
        story.compile_pair(d)


def test_monitor_does_not_hide_actions(tmp_path):
    p = tmp_path / "report.json"

    def issues(slides):
        p.write_text(json.dumps(dict(purpose="monitor", slides=slides)))
        return {x["check"] for x in critic.critique_storyline(p)["issues"]}

    s = spec("visuals")["slides"][:3]
    assert "Missing owner" not in issues(s)
    s[-1]["actions"] = [{"action": "Release"}]
    assert "Missing owner" in issues(s)


def test_evidence_scope_and_linked_text():
    s = line([1, 2], note="East reached 80% and West reached 20%.")
    checks.check_claim(s, dict(kind="scope", terms=["service"]))
    with pytest.raises(ValueError):
        checks.check_claim(s, dict(kind="scope", terms=["signed accounts"]))
    with pytest.raises(ValueError):
        checks.check_claim(
            s,
            dict(
                kind="rate",
                count=4,
                eligible=5,
                display="80%",
                phrase="West reached 80%",
            ),
        )


def test_time_chronology():
    s = line([1, 2], period_months=["2025-01", "2025-03"])
    assert list(checks.checks(dict(slides=[s])))[0]["check"] == "Time series"
    s["period_months"][1] = "2025-02"
    assert not list(checks.checks(dict(slides=[s])))
    with pytest.raises(ValueError):
        checks.check_claim(
            s,
            dict(
                kind="period",
                periods=[["2025-02"] * 2, ["2025-03"] * 2],
                points=[0, 1],
                series="Units",
                display="1",
            ),
        )


def test_reveals_recompute_page_ranges():
    d = spec("rollout")
    d["slides"][1]["items"][0].update(
        section="training", detail="Training evidence (p. 3)"
    )
    d["slides"][2]["section"] = "training"
    d["storyboard"]["mechanism"] = "Team A has qualified"
    a, b, _ = story.compile_pair(d)
    assert a["slides"][1]["items"][0]["detail"].endswith("(pp. 3–5)")
    assert b["slides"][1]["items"][0]["detail"].endswith("(p. 3)")


def test_no_negated_decision():
    d = spec("rollout")
    d["slides"][-1]["title"] = "Do not hold the rollout until both teams qualify"
    with pytest.raises(ValueError):
        story.compile_pair(d)


def test_unsubstantiated_projection():
    with pytest.raises(ValueError, match="actual"):
        chart(line([None, 1, 2], first_forecast=1))
    with pytest.raises(ValueError, match="forecast"):
        checks.check_claim(
            line([1, 2, 3], first_forecast=2),
            dict(kind="change", points=[0, 2], series="Units", display="2"),
        )


def test_read_version_preserves_shared_story():
    a, b, _ = story.compile_pair(spec("rollout"))
    assert a["slides"][0] is not b["slides"][0]
    assert len(b["slides"][2]["series"][0]["label_points"]) == 3
    assert b["slides"][2]["note"] != a["slides"][4]["note"]


@pytest.mark.parametrize("options", [{}, {"gridlines": False}])
def test_existing_forecast_keeps_last_observed_point(options):
    s = line([4, 5, 8, 10], forecast_from=2, **options)
    c = chart(s)
    assert list(c.series[0].values) == [4, 5, 8, None]
    assert list(c.series[1].values) == [None, None, 8, 10]
    s["note"] = "The measured change was 4 units."
    checks.check_claim(s, dict(kind="change", series="Units", points=[0, 2], display="4"))
    with pytest.raises(ValueError, match="forecast"):
        checks.check_claim(s, dict(kind="change", series="Units", points=[0, 3], display="6"))


def test_ambiguous_cutoff():
    with pytest.raises(ValueError, match="either"):
        chart(line([1, 3, 4], forecast_from=1, first_forecast=2))


def test_evidence_can_be_in_commentary():
    s = line([3, 19], commentary=[{"heading": "Net gain", "body": "We added 16 units."}])
    checks.check_claim(s, dict(kind="change", series="Units", points=[0, 1], display="16"))


def test_month_name_and_conditional_hold_are_not_false_alarms(tmp_path):
    live, _, _ = story.compile_pair(spec("rollout"))
    path = tmp_path / "story.json"

    def findings():
        path.write_text(json.dumps(live), encoding="utf8")
        return {i["check"] for i in critic.critique_storyline(path)["issues"]}

    assert not {"Hedged claim", "Weak closing ask"} & findings()
    live["slides"][3]["title"] = "In May the teams may have qualified 60 staff"
    live["slides"][-1]["title"] = "A hold is one option"
    assert {"Hedged claim", "Weak closing ask"} <= findings()
