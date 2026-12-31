"""Check the optional planning mode's instructions and handoff to both steps."""
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_engagement_is_optional_and_feeds_both_steps():
    skill = (ROOT / "SKILL.md").read_text(encoding="utf-8")
    intake, challenge = skill.split("**Challenge the recommendation", 1)
    challenge, story = challenge.split("**Choose the structure, then write the storyline", 1)
    story = story.split("**Build.**", 1)[0]
    assert "| `engagement` |" in intake
    assert "templates/ENGAGEMENT.md" in intake
    assert "Skip it for simple deck requests" in intake
    assert "engagement plan" in challenge and "competing explanations" in challenge
    assert "engagement plan" in story and "review points" in story

    plan = (ROOT / "templates" / "ENGAGEMENT.md").read_text(encoding="utf-8")
    for prompt in ("Decision", "Competing explanations", "Workstreams",
                   "Unresolved inputs", "Review points"):
        assert f"**{prompt}**" in plan
    assert "[DATA NEEDED]" in plan
    assert "Engagement plan" not in (ROOT / "templates" / "DECK.md").read_text(encoding="utf-8")
