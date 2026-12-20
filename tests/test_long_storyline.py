import json

import pytest

from critic_storyline import critique_storyline


@pytest.fixture
def deck():
    decision = "Reserve A unless a crew is lost"
    items = [
        dict(section="Capacity", headline="Can we launch?", detail="Six crews cover A (pp. 3–6)"),
        dict(section="Cost", headline="Can we fund A?", detail="A costs 105 (pages 7-11)"),
    ]
    body = [dict(type="comparison_table", title=f"Finding {i} supports the plan",
                 section="Capacity" if i < 7 else "Cost") for i in range(3, 12)]
    body[0]["title"] = "Six crews cover A with no spare staff"
    body[4]["title"] = "A costs 105 within the budget"
    return dict(sections=["Capacity", "Cost"], slides=[
        dict(type="cover", title="Launch review"),
        dict(type="exec_summary", title="Choose A", items=items, ask=decision),
        *body,
        dict(type="decision_ask", title="Confirm launch", ask=decision,
             actions=[dict(action="Lock capacity", owner="Operations", due="3 May")])
    ])


def checks(deck, tmp_path):
    path = tmp_path / "long.json"
    path.write_text(json.dumps(deck), encoding="utf-8")
    return {i["check"] for i in critique_storyline(path)["issues"]}


def test_reorder_and_boundary(deck, tmp_path):
    slides = deck["slides"]
    assert not any("section" in x.lower() or "Closing" in x for x in checks(deck, tmp_path))
    slides[5], slides[6] = slides[6], slides[5]
    assert "Section page range" in checks(deck, tmp_path)
    del slides[3]
    assert "Section page range" not in checks(deck, tmp_path)


@pytest.mark.parametrize("field,value,finding", [
    ("section", "Other", "Section mapping"),
    ("headline", "Capacity", "Section question"),
    ("detail", "Six crews cover A (pp. 3–8)", "Section page range"),
    ("detail", "Four crews cover A (pp. 3–6)", "Section answer"),
])
def test_visible_section_map(deck, tmp_path, field, value, finding):
    deck["slides"][1]["items"][0][field] = value
    assert finding in checks(deck, tmp_path)


def test_lost_exception_and_decision(deck, tmp_path):
    deck["slides"][-1]["ask"] = "Reserve A"
    assert "Closing exception" in checks(deck, tmp_path)
    deck["slides"][-1]["ask"] = "Reserve B unless a crew is lost"
    assert "Closing decision" in checks(deck, tmp_path)
    deck["decision"] = dict(recommendation="Reserve B", conditions=["only if costs hold"],
                            metric=dict(name="Cost", op="sum", value=105, inputs={"values": [105]}),
                            test={"op": "<=", "value": 110}, alternative="Reserve A", breakpoint="110")
    result = checks(deck, tmp_path)
    assert "Closing exception" in result and "Closing decision" not in result
    deck["slides"][-1]["ask"] += ", only if costs hold"
    assert "Closing exception" not in checks(deck, tmp_path)
