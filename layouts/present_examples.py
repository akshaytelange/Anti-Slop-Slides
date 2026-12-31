"""Example wording for the presentation version of each layout's example.

A slide's "present" block holds the words for the screen: shorter than the
pre-read, same facts, same numbers. These are the blocks for the gallery; they
show the kind of shortening a projected slide needs. Lists are given whole,
because a "present" field replaces the pre-read field.
"""
import library_more  # noqa: F401  (the added layouts must be registered first)
import library_extra  # noqa: F401
import library_frames  # noqa: F401
import library_present  # noqa: F401
import library_screen  # noqa: F401
import library_pictures  # noqa: F401
from library import REGISTRY

PRESENT_EXAMPLES = {
    "rising_bars_ask": {"points": ["One crew fitted 6 depots in eight months", "A second crew doubles the pace from April"]},
    "cover_split": {"subtitle": "Why it takes six weeks, and what would change it"},
    "three_pillars": {"pillars": [
        {"head": "Ask once", "text": "One form collects every document.", "proof": "1", "proof_label": "form, not 5 requests"},
        {"head": "One owner", "text": "A named person routes the case.", "proof": "2", "proof_label": "owners in the pilot"},
        {"head": "Check in parallel", "text": "All three reviews at once.", "proof": "31", "proof_label": "queue days removed"}]},
    "big_number": {"working": [{"label": "Suppliers a year", "value": "160"}, {"label": "Hours each, before", "value": "11.5"},
                               {"label": "Hours each, now", "value": "3.5"}]},
    "one_page_case": {"how": {"heading": "How we got here", "items": ["Mapped every hand-off", "Tested with eight suppliers", "One owner per category"]},
                      "what": {"heading": "What changed", "items": ["One form for all", "One named owner", "Checks in parallel"]}},
    "kpi_dashboard": {"tiles": [{"label": "Days to onboard", "value": "10", "delta": "Target 10", "good": True},
                                {"label": "Repeat requests", "value": "0.4", "delta": "Target 0.2", "good": False},
                                {"label": "Cases over 15 days", "value": "3", "delta": "Down from 19", "good": True}],
                      "panels": [{"heading": "What is driving it", "points": ["Parallel checks removed queue time", "Two legal templates cause repeats"]},
                                 {"heading": "What happens next", "points": ["Legal merges the templates by 15 April", "Third category joins in May"]}]},
    "chevron_flow": {"steps": [{"name": "Submit form", "details": ["One online form", "Documents uploaded once"], "number": "1", "number_label": "form"},
                               {"name": "Route", "details": ["Owner checks it is complete", "Missing items asked once"]},
                               {"name": "Check", "details": ["Three checks at once", "Finance, quality, legal"], "number": "3", "number_label": "in parallel"},
                               {"name": "Approve", "details": ["Category head signs", "Exceptions go to the review"]},
                               {"name": "First order", "details": ["Live in the system", "Buyer told the same day"], "number": "10", "number_label": "days median"}]},
    "cause_chain": {"chain": [{"cause": "Five teams each asked for documents", "effects": ["Suppliers sent the same file several times"]},
                              {"cause": "Each team waited for the one before", "effects": ["First orders slipped past the season start"]},
                              {"cause": "No one owned the case end to end", "effects": ["Stalled cases surfaced only on complaint"]}]},
    "roadmap": {"phases": [{"name": "Pilot", "dates": "Jan to Mar", "items": ["Two categories"]},
                           {"name": "Fix and decide", "dates": "April", "items": ["Merge legal templates"]},
                           {"name": "Roll out", "dates": "May to Aug", "items": ["Three more categories"]},
                           {"name": "Hand over", "dates": "September", "items": ["Normal procurement work"]}]},
    "quote_evidence": {"attribution": "Supplier, packaging (placeholder)",
                       "evidence": [{"number": "3.1", "text": "repeat requests per supplier, before"}]},
    "case_study": {"context": "Packaging had the longest onboarding, 51 days.",
                   "approach": ["One form, not five requests", "One named case owner", "Three checks at once"]},
    "image_callouts": {"image_need": "screenshot of the weekly review page"},
    "next_steps": {"ask": "Approve the roll-out to three more categories from 1 May.", "ask_detail": "No new budget. Each category names one owner.",
                   "actions": [{"action": "Merge the two legal templates", "owner": "Head of Legal", "due": "15 Apr"},
                               {"action": "Name a case owner in each category", "owner": "Category heads", "due": "22 Apr"},
                               {"action": "Train the three owners", "owner": "Pilot lead", "due": "29 Apr"},
                               {"action": "Report the wider pilot's results", "owner": "Pilot lead", "due": "30 Jun"}]},
    "risk_pairs": {"risks": [{"risk": "Case owners are pulled back to other work", "level": "High", "mitigation": "Heads confirm 30% of the owner's time"},
                             {"risk": "Legal templates are not merged in time", "level": "Medium", "mitigation": "Start on the older template, switch in June"},
                             {"risk": "Suppliers skip the form and email", "level": "Low", "mitigation": "Teams reply with the form link"}]},
    "tornado": {"drivers": [{"name": "Suppliers a year", "low": 960, "high": 1600}, {"name": "Hours each, before", "low": 1040, "high": 1520},
                            {"name": "Hours each, now", "low": 1120, "high": 1360}, {"name": "Repeat suppliers", "low": 1200, "high": 1330}]},
    "share_bars": {"segments": ["Legal", "Quality", "Finance", "Other"], "highlight": "Legal"},
    "scatter_bubble": {"insights": [{"head": "Start with packaging", "text": "Most suppliers and the longest wait."}]},
    "before_now": {"before": "Five teams each asked the supplier for documents."},
    "pros_cons": {"verdict": "Roll out now: the upload costs two hours a week."},
    "issue_tree": {"branches": [{"head": "Is there too much work?", "leaves": ["Under 12 hours of effort", "Same in fast and slow cases"]},
                                {"head": "Is the work badly ordered?", "leaves": ["31 of 42 days are queue time", "Teams start one after another"]},
                                {"head": "Are suppliers slow to respond?", "leaves": ["Median reply is two days", "No difference by size"]}]},
    "cycle_loop": {"centre": "No case waits unseen"},
    "maturity_stairs": {"title": "Onboarding is at level two of four; level three is within reach this year",
                        "levels": [{"name": "Ad hoc", "text": "Each team asks by email"}, {"name": "Defined", "text": "Written steps, one request at a time"},
                                   {"name": "Coordinated", "text": "One form, one owner"}, {"name": "Self-service", "text": "Supplier portal"}]},
    "pyramid": {"levels": [{"name": "Ten-day onboarding", "text": "The result the supplier sees"},
                           {"name": "Parallel checks", "text": "Three reviews from the same file"},
                           {"name": "One named owner", "text": "Routes the case and chases gaps"}]},
    "quote_wall": {"quotes": [{"quote": "[Placeholder quote. Replace with a real one.]", "who": "Small, packaging"},
                              {"quote": "[Placeholder quote. Replace with a real one.]", "who": "Mid-size, logistics"},
                              {"quote": "[Placeholder quote. Replace with a real one.]", "who": "Large, raw materials"}]},
    "journey_map": {"stages": [{"name": "Invitation", "what": "Buyer sends the form"},
                               {"name": "Form", "what": "Supplier fills it in"},
                               {"name": "Document check", "what": "Three teams ask in turn"},
                               {"name": "Audit", "what": "Site visit is booked"},
                               {"name": "First order", "what": "Supplier is live"}]},
    "hub_spoke": {"parts": [{"name": "Intake form", "text": "Half the cases come back incomplete"},
                            {"name": "Quality audit", "text": "Booked only after finance"},
                            {"name": "Vendor master", "text": "Typed in again by hand"},
                            {"name": "Tax check", "text": "Waits for missing documents"}]},
    "waffle": {"groups": [{"value": 26, "label": "of suppliers drop out before the first order"},
                          {"value": 61, "label": "of forms come back incomplete"},
                          {"value": 8, "label": "of cases finish within the target"}]},
}

for _id, _block in PRESENT_EXAMPLES.items():
    REGISTRY[_id]["present_example"] = _block
