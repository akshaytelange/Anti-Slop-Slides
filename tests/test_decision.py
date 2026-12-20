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


def checks(spec, tmp_path):
    path = tmp_path / "deck.json"
    path.write_text(json.dumps(spec), encoding="utf-8")
    return [i["check"] for i in critique_storyline(path)["issues"]]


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
