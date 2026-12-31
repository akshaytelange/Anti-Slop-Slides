"""The structure of the argument is chosen from the brief and read by the critic."""
import json
import re
from pathlib import Path

import pytest

import critic_storyline as critic

ROOT = Path(__file__).resolve().parents[1]


def arc_deck(**extra):
    """Six slides that open on the setting, not on the answer."""
    body = [dict(type="chart_table", title=f"Returns rose to {20 + i}% in month {i}") for i in range(1, 4)]
    body[1]["type"] = "line_chart"
    return dict(slides=[
        dict(type="cover", title="Returns review"),
        *body,
        dict(type="exec_summary", title="A second check at dispatch removes 60% of returns"),
        dict(type="decision_ask", title="Approve the dispatch check for 3 sites by 1 June",
             actions=[dict(action="Start the check", owner="Operations", due="1 June")]),
    ], **extra)


def run(spec, tmp_path):
    path = tmp_path / "deck.json"
    path.write_text(json.dumps(spec), encoding="utf-8")
    return critic.critique_storyline(path)


def checks(spec, tmp_path):
    return {i["check"] for i in run(spec, tmp_path)["issues"]}


def test_answer_first_is_the_default(tmp_path):
    assert "Pyramid opening" in checks(arc_deck(), tmp_path)
    assert "Pyramid opening" in checks(arc_deck(structure="answer_first"), tmp_path)
    assert "Pyramid opening" in checks(arc_deck(structure="exception_report"), tmp_path)


def test_story_arc_may_hold_the_answer_back_but_not_the_ask(tmp_path):
    assert "Pyramid opening" not in checks(arc_deck(structure="story_arc"), tmp_path)
    spec = arc_deck(structure="story_arc")
    del spec["slides"][-1]["actions"]
    assert "Missing owner" in checks(spec, tmp_path)


@pytest.mark.parametrize("structure", ["reference", "teaching"])
def test_reference_and_teaching_need_no_ask_unless_they_hold_actions(structure, tmp_path):
    slides = [dict(type="cover", title="Returns handbook")] + [
        dict(type="comparison_table", title=f"Rule {i} applies to {i * 10}% of orders") for i in range(1, 5)]
    found = checks(dict(structure=structure, slides=slides), tmp_path)
    assert not {"Pyramid opening", "Missing owner", "Missing deadline", "Weak closing ask"} & found
    slides[-1]["actions"] = [{"action": "Publish"}]
    assert "Missing owner" in checks(dict(structure=structure, slides=slides), tmp_path)


def test_unknown_structure_is_reported(tmp_path):
    assert "Unknown structure" in checks(arc_deck(structure="heros_journey"), tmp_path)


def test_report_names_the_structure_or_says_it_is_missing(tmp_path, capsys):
    critic.print_report(run(arc_deck(structure="story_arc"), tmp_path))
    assert "Structure: story_arc" in capsys.readouterr().out
    critic.print_report(run(arc_deck(), tmp_path))
    assert "Structure: not stated" in capsys.readouterr().out


def test_guide_and_critic_name_the_same_structures():
    """SKILL.md, the reference page and the spec fields must not drift from the critic."""
    for name in ("SKILL.md", "references/brief-and-structure.md", "references/spec-fields.md", "templates/DECK.md"):
        text = (ROOT / name).read_text(encoding="utf-8")
        for value in critic.STRUCTURES:
            assert f"`{value}`" in text, f"{name} does not name {value}"


def test_skill_asks_then_waits_before_building():
    skill = (ROOT / "SKILL.md").read_text(encoding="utf-8")
    step1 = skill[skill.index("1. **Intake"):skill.index("2. **Analyse")]
    step3 = skill[skill.index("3. **Choose the structure"):skill.index("4. **Build.**")]
    assert "go with your defaults" in step1 and "only those it leaves open" in step1
    assert "two storylines" in step3 and "Build only after they approve" in step3
    page = (ROOT / "references/brief-and-structure.md").read_text(encoding="utf-8")
    assert len(re.findall(r"^\| \d \|", page, flags=re.M)) == 9
