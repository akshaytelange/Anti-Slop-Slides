"""Synthetic controls and paired mutations for decision review."""
import json
from copy import deepcopy

import pytest

from critic_storyline import critique_storyline


@pytest.fixture
def spec():
    return {
        "decision": {
            "recommendation": "Defer automation",
            "metric": {"name": "NPV", "op": "npv", "value": -6.12,
                       "inputs": {"rate": 0.10, "cash_flows": [-690, 275, 275, 275]}},
            "test": {"op": ">", "value": 0},
            "alternative": "Paid trial", "breakpoint": "Gross above 352.46",
            "conditions": [], "owners": ["Finance"], "dates": ["3 May"]
        },
        "slides": [
            {"type": "cover", "title": "Defer automation"},
            {"type": "exec_summary", "title": "NPV of −6.12 warrants deferral", "items": []},
            {"type": "comparison_table", "title": "A paid trial limits upfront spending",
             "rows": [["Gross above 352.46", "Reconsider"]]},
            {"type": "decision_ask", "title": "Confirm deferral", "ask": "Defer automation at NPV -6.12",
             "actions": [{"owner": "Finance", "action": task, "due": "3 May"}
                         for task in ("Check costs", "Review savings")]}
        ]
    }


def critique(spec, tmp_path):
    path = tmp_path / "deck.json"
    path.write_text(json.dumps(spec), encoding="utf-8")
    return critique_storyline(path)


def checks(spec, tmp_path):
    return [i["check"] for i in critique(spec, tmp_path)["issues"]]


def test_action_penalty_caps_preserve_every_finding(spec, tmp_path):
    del spec["decision"]
    actions = spec["slides"][-1]["actions"]
    initial = critique(spec, tmp_path)["partner_score"]
    for action in actions:
        action["owner"] = ""
    report = critique(spec, tmp_path)
    assert report["partner_score"] == initial - 15
    assert checks(spec, tmp_path).count("Missing owner") == 2
    for action in actions:
        action["due"] = "[DATA NEEDED]"
    assert critique(spec, tmp_path)["partner_score"] == initial - 30
    assert checks(spec, tmp_path).count("Missing deadline") == 2


def test_action_cap_across_slides_does_not_discount_other_checks(spec, tmp_path):
    spec["slides"][2]["title"] = "A paid trial limits spending to 100"
    initial = critique(spec, tmp_path)["partner_score"]
    spec["slides"][2]["actions"] = [dict(action="Verify", owner="", due="3 May")]
    spec["slides"][-1]["actions"][0]["owner"] = ""
    assert critique(spec, tmp_path)["partner_score"] == initial - 30
    spec["slides"][-1]["actions"][1]["due"] = ""
    assert critique(spec, tmp_path)["partner_score"] == initial - 30
    spec["decision"]["metric"]["value"] = 16.12
    assert critique(spec, tmp_path)["partner_score"] == initial - 45


@pytest.mark.parametrize("fault,expected", [
    ("reverse", "Approval fails test"),
    ("alternative", "Missing alternative"),
    ("threshold", "Missing breakpoint"),
    ("math", "Displayed value mismatch"),
    ("owner", "Missing owner"),
    ("due", "Missing deadline"),
    ("date", "Unsupported date"),
    ("repeat", "Repeated slide"),
    ("unknown", "Unsupported owner"),
    ("summary", "Missing decisive number"),
    ("ask", "Missing decisive number"),
    ("record", "Decision value mismatch"),
])
def test_paired_faults(spec, tmp_path, fault, expected):
    assert expected not in checks(spec, tmp_path)
    cover, summary, evidence, close = spec["slides"]
    if fault == "reverse":
        close["ask"] = "Approve automation at NPV -6.12"
    elif fault == "alternative":
        evidence["title"] = "Review spending"
    elif fault == "threshold":
        evidence["rows"] = []
    elif fault == "math":
        summary["title"] = "NPV of 16.12 warrants approval"
    elif fault in ("owner", "due"):
        close["actions"][1][fault] = " "
    elif fault == "date":
        cover["title"] += " by 14 June"
    elif fault == "repeat":
        spec["slides"].insert(-1, dict(deepcopy(evidence), id=5, section="Other"))
    elif fault == "unknown":
        close["actions"][0]["owner"] = "Sales"
    elif fault == "summary":
        summary["title"] = "Defer automation"
    elif fault == "ask":
        close["ask"] = "Defer automation"
    elif fault == "record":
        spec["decision"]["metric"]["value"] = 16.12
    assert expected in checks(spec, tmp_path)


def test_stale_signed_value(spec, tmp_path):
    spec["decision"]["metric"] = dict(name="Signed plan", op="sum", value=100,
                                      inputs={"values": [60, 40]})
    rows = spec["slides"][2]["rows"]
    rows.extend([["Old sales", "150 net"], ["Signed plan", "100 net"]])
    assert "Displayed value mismatch" not in checks(spec, tmp_path)
    rows[-1][1] = "150 net"
    assert "Displayed value mismatch" in checks(spec, tmp_path)


def test_scenario_text_is_not_the_decisive_value(spec, tmp_path):
    _, summary, evidence, close = spec["slides"]
    summary["items"] = [{"headline": "Build only", "detail": "NPV of 83.88"},
                        {"headline": "Under stress NPV is -136.68"}]
    evidence.update(title="Build only: NPV of 83.88",
                    rows=[["Build only", "NPV of 83.88"], ["Defer", "NPV of 0"],
                          ["Result", "NPV of -136.68"]])
    close["actions"][0]["action"] = "Compare with NPV of 0"
    close["facts"] = [{"label": "Stress NPV", "value": "-136.68"},
                      {"label": "NPV", "value": "-136.68 under stress"},
                      {"label": "NPV", "value": "83.88", "scenario": "Build only"}]
    assert "Displayed value mismatch" not in checks(spec, tmp_path)
    summary["title"] = "Stress case NPV of -136.68"
    assert "Missing decisive number" in checks(spec, tmp_path)


def test_mixed_summary_retains_base_claim(spec, tmp_path):
    summary = spec["slides"][1]
    summary["title"] = "NPV of -6.12 versus stress NPV of -136.68"
    assert "Missing decisive number" not in checks(spec, tmp_path)
    assert "Displayed value mismatch" not in checks(spec, tmp_path)
    summary["title"] = "NPV of 16.12 versus stress NPV of -136.68"
    assert checks(spec, tmp_path).count("Displayed value mismatch") == 1


@pytest.mark.parametrize("location", ["title", "item", "ask", "row", "fact"])
def test_direct_claims_still_checked(spec, tmp_path, location):
    _, summary, evidence, close = spec["slides"]
    if location == "title":
        evidence["title"] = "The project has NPV of 16.12"
    elif location == "item":
        summary["items"] = [{"headline": "Project economics", "detail": "NPV is 16.12"}]
    elif location == "ask":
        close["ask"] = "Defer at NPV 16.12"
    elif location == "row":
        evidence["rows"].append(["NPV", "16.12"])
    elif location == "fact":
        close["facts"] = [{"label": "NPV", "value": "16.12"}]
    assert checks(spec, tmp_path).count("Displayed value mismatch") == 1


def test_portfolio_inputs_and_scenarios_are_not_totals(spec, tmp_path):
    spec["decision"]["metric"] = dict(name="EAC", op="sum", value=179,
                                      inputs={"values": [15, 100, 64]})
    evidence = spec["slides"][2]
    evidence["rows"] = [["EAC", "105 cash and 6 crews", "179 net"],
                        ["EAC", "105 cash required", "No longer feasible"],
                        ["EAC", "15 plus 60 plus 64", "139 net"],
                        ["EAC", "139 net under stress", "Second place"]]
    assert "Displayed value mismatch" not in checks(spec, tmp_path)
    evidence.update(title="Under stress the choice changes", rows=[["EAC", "139"]])
    assert "Displayed value mismatch" not in checks(spec, tmp_path)
    evidence.update(title="Portfolio value", columns=[{"label": "Plan"}, {"label": "Downside"}])
    assert "Displayed value mismatch" not in checks(spec, tmp_path)


def test_ratio_and_strict_test(spec, tmp_path):
    d = spec["decision"]
    d["metric"] = dict(name="Active", op="ratio", value=0.8,
                       inputs={"numerator": 80, "denominator": 100})
    d["test"]["value"] = 0.8
    spec["slides"][1]["title"] = "Active 80%"
    spec["slides"][-1]["ask"] = "Do not approve at Active 80%"
    spec["inputs"] = {"owners": d.pop("owners"), "dates": d.pop("dates")}
    assert checks(spec, tmp_path) == ["Unquantified title"]
    d["recommendation"] = "Approve"
    assert "Approval fails test" in checks(spec, tmp_path)
    d["test"]["op"] = ">="
    assert "Approval fails test" not in checks(spec, tmp_path)
    d["metric"]["inputs"]["denominator"] = 0
    assert "Invalid decision" in checks(spec, tmp_path)


def test_no_block_still_checks_actions_and_copies(spec, tmp_path):
    del spec["decision"]
    spec["slides"][-1]["ask"] = "Approve at NPV 16.12"
    spec["slides"][-1]["actions"][1].update(owner="[DATA NEEDED]", due="")
    spec["slides"].insert(1, deepcopy(spec["slides"][0]))
    result = checks(spec, tmp_path)
    assert {"Missing owner", "Missing deadline", "Repeated slide"} <= set(result)
    assert "Displayed value mismatch" not in result


def test_a_library_closing_slide_counts_as_the_ask(spec, tmp_path):
    """next_steps is the catalog's closing layout, so the decision review reads the ask from it."""
    base = checks(spec, tmp_path)
    old = spec["slides"][-1]
    spec["slides"][-1] = {"layout": "next_steps", "title": old["title"], "ask": old["ask"],
                          "actions": [{"action": a["action"], "owner": a["owner"], "date": a["due"]} for a in old["actions"]]}
    after = checks(spec, tmp_path)
    assert "Missing decisive number" not in after
    assert after.count("Missing decisive number") == base.count("Missing decisive number")
    spec["slides"][-1]["ask"] = "Defer automation"
    assert "Missing decisive number" in checks(spec, tmp_path)
