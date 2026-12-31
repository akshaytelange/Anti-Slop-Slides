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
    assert "go with your defaults" in step1 and "at most five" in step1 and "I will also assume" in step1
    assert "two storylines" in step3 and "Build only after they approve" in step3
    page = (ROOT / "references/brief-and-structure.md").read_text(encoding="utf-8")
    assert len(re.findall(r"^\| \d \|", page, flags=re.M)) == 9
    assert "Ask at most five" in page
    # The guide lists the same nine in the same order as the reference
    assert len(re.findall(r"^   \d\. ", step1, flags=re.M)) == 9


def placeholder_report(tmp_path, **extra):
    slides = [dict(type="cover", title="Rollout update"),
              dict(type="rag_matrix", title="Site 2 is three weeks behind the plan",
                   lead="Overall status: [DATA NEEDED: red, amber or green]", columns=["Scope"],
                   rows=[dict(label="Site 2", cells=["Blocked"])]),
              dict(type="comparison_table", title="Budget left is 0.5m of 1.2m")]
    return run(dict(slides=slides, **extra), tmp_path)


def test_a_placeholder_is_not_read_as_a_status(tmp_path):
    found = {i["check"] for i in placeholder_report(tmp_path)["issues"]}
    assert "Overall status not in a title" not in found


def test_exception_report_needs_a_status_or_an_open_item_for_it(tmp_path):
    marked = placeholder_report(tmp_path, structure="exception_report")
    assert "No overall status" not in {i["check"] for i in marked["issues"]}
    spec = dict(structure="exception_report", slides=[
        dict(type="cover", title="Rollout update"),
        dict(type="comparison_table", title="Site 2 is three weeks behind the plan"),
        dict(type="comparison_table", title="Budget left is 0.5m of 1.2m")])
    assert "No overall status" in checks(spec, tmp_path)
    spec["slides"][1]["title"] = "The rollout is at risk because site 2 is three weeks behind"
    assert "No overall status" not in checks(spec, tmp_path)


def test_report_counts_open_items_and_always_shows_the_claims_section(tmp_path, capsys):
    critic.print_report(placeholder_report(tmp_path))
    out = capsys.readouterr().out
    assert "Open items: 1 placeholder" in out and "CLAIMS TO TRACE" in out
    critic.print_report(run(arc_deck(structure="story_arc"), tmp_path))
    assert "Open items" not in capsys.readouterr().out


def test_suggest_offers_a_summary_for_a_question_in_several_parts():
    import sys
    sys.path.insert(0, str(ROOT / "layouts"))
    import build_layouts
    build_layouts.load_custom()
    top = build_layouts.suggest("What is the new process, why does it change, and what do you need from the director?")
    assert sum(e["family"] == "Summary" for _, e in top) >= 3
    plain = build_layouts.suggest("Which site has the most late orders?")
    assert sum(e["family"] == "Summary" for _, e in plain) <= 1


def test_status_title_may_name_the_rollout(tmp_path):
    slides = [dict(type="cover", title="Rollout update"),
              dict(type="rag_matrix", title="The rollout is amber because site 2 is three weeks late",
                   overall="Amber", columns=["Scope"], rows=[dict(label="Site 2", cells=["Blocked"])]),
              dict(type="comparison_table", title="Budget left is 0.5m of 1.2m")]
    assert "Overall status not in a title" not in checks(dict(slides=slides), tmp_path)
