"""Executive summary: argument ledger (default), pillars option and the critic's summary rules."""
import json

import pytest
from pptx import Presentation

import audit_deck
import build_deck
import critic_storyline

LEDGER = [
    {"question": "Why not the business cases?", "headline": "Pilots cut both savings estimates in half",
     "detail": "The bot cleared 52% of invoices, not 85%.", "number": "52%", "number_label": "of invoices cleared"},
    {"question": "Why add the cleanup?", "headline": "Bad vendor data causes 44% of exceptions",
     "detail": "Fixing it adds $83k of NPV.", "number": "+$83k", "number_label": "NPV the cleanup adds"},
    {"question": "What could change the answer?", "headline": "A cleanup that fixes under 26% of mismatches",
     "detail": "Then fund the bot alone.", "number": "26%", "number_label": "fix rate where it flips"},
]


def summary(**kw):
    s = {"type": "exec_summary", "title": "Fund the invoice bot and cleanup for $250k and defer the agent",
         "items": LEDGER, "ask": "Approve $250k for the bot and cleanup.", "source": "Synthetic pilots"}
    s.update(kw)
    return s


def build(tmp_path, slide):
    src, out = tmp_path / "s.json", tmp_path / "s.pptx"
    src.write_text(json.dumps({"title": "T", "slides": [slide]}), encoding="utf-8")
    build_deck.build_from_spec(src, out, None)
    return out, Presentation(out).slides[0]


def texts(slide):
    return [sh.text_frame.text for sh in slide.shapes if sh.has_text_frame]


def box(slide, text):
    return next(sh for sh in slide.shapes if sh.has_text_frame and sh.text_frame.text.startswith(text)
                and build_deck.TITLE_RULE_Y < sh.top < build_deck.CONTENT_BOTTOM)


def test_ledger_draws_questions_numbers_and_decision_zone(tmp_path):
    out, slide = build(tmp_path, summary(ask_label="Decision today", ask_detail="Then name an owner."))
    t = texts(slide)
    for item in LEDGER:
        assert item["question"] in t and item["number"] in t and item["number_label"] in t
    assert "Decision today" in t
    assert "Approve $250k for the bot and cleanup.\nThen name an owner." in t
    # Questions left, claims in the middle, numbers right-aligned at the margin
    q, claim, num = box(slide, "Why add"), box(slide, "Bad vendor"), box(slide, "+$83k")
    assert q.left < claim.left < num.left
    assert num.left + num.width == build_deck.SLIDE_W - build_deck.M_RIGHT
    # Rows run top to bottom and stay above the decision zone
    tops = [box(slide, it["question"]).top for it in LEDGER]
    assert tops == sorted(tops)
    assert box(slide, "What could").top + box(slide, "What could").height < box(slide, "Decision today").top
    rep = audit_deck.audit_pptx(out, first_slide_is_cover=False)
    assert rep["ship_status"] == "READY", rep


def test_ledger_without_questions_keeps_numbered_rows(tmp_path):
    items = [{"headline": "North holds the largest pool", "detail": "360 orders."},
             {"headline": "South has the highest rate", "detail": "18%."}]
    _, slide = build(tmp_path, summary(items=items, ask=None))
    t = texts(slide)
    assert "1" in t and "2" in t
    assert box(slide, "1").left < box(slide, "North").left


def test_pillars_layout(tmp_path):
    items = [dict(question=q, headline=h, points=["One point.", "Another point."])
             for q, h in [("Why", "Claim one"), ("Why not", "Claim two"), ("What could change it", "Claim three")]]
    out, slide = build(tmp_path, summary(layout="pillars", items=items))
    lefts = [box(slide, h).left for h in ("Claim one", "Claim two", "Claim three")]
    assert lefts == sorted(lefts) and len(set(lefts)) == 3
    assert len({box(slide, h).top for h in ("Claim one", "Claim two", "Claim three")}) == 1
    assert audit_deck.audit_pptx(out, first_slide_is_cover=False)["ship_status"] == "READY"


def test_pillars_needs_three_items(tmp_path):
    with pytest.raises(ValueError, match="exactly three"):
        build(tmp_path, summary(layout="pillars", items=LEDGER[:2]))


def checks(slide):
    return {f["check"] for f in critic_storyline.summary_checks([slide])}


def test_clean_ledger_passes_summary_checks():
    assert checks(summary()) == set()


def test_first_row_repeating_title_is_flagged():
    items = [{"headline": "Fund the invoice bot and cleanup for $250k"}] + LEDGER[1:]
    assert "Summary repeats title" in checks(summary(items=items))


def test_mixed_labels_are_flagged():
    items = [dict(LEDGER[0]), dict(LEDGER[1], question="Cleanup pays"), dict(LEDGER[2])]
    assert "Mixed summary labels" in checks(summary(items=items))
    items[1].pop("question")
    assert "Mixed summary labels" in checks(summary(items=items))


def test_number_not_in_row_is_flagged():
    items = [dict(LEDGER[0]), dict(LEDGER[1], detail="Fixing it lifts straight-through."), dict(LEDGER[2])]
    found = critic_storyline.summary_checks([summary(items=items)])
    assert [f["message"] for f in found if f["check"] == "Unsupported summary number"] == [
        "Row 2 pulls out +$83k, which its claim and evidence never state."]


def test_long_summary_is_flagged():
    assert "Long summary" in checks(summary(items=LEDGER * 2))
