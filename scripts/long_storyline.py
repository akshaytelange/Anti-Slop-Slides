"""Check the existing visible summary and ask fields of long JSON decks."""
import re
from collections import defaultdict

if __package__:
    from .decision_review import contains, issue, normalize
else:
    from decision_review import contains, issue, normalize


PAGES = re.compile(r"\b(?:pp?\.?|pages?|slides?)\s*(\d+)(?:\s*[-–]\s*(\d+))?\b", re.I)
EXCEPTION = re.compile(r"\bunless\b[^.;!?]*", re.I)


def check_sections(spec, index):
    slides = spec["slides"]
    page = index + 1
    items = slides[index].get("items", [])
    groups = defaultdict(list)
    for num, slide in enumerate(slides[index + 1:-1], page + 1):
        section = slide.get("section")
        if not section:
            yield issue(num, "Missing section", "Assign this evidence page to a summary section.")
        else:
            groups[section].append(num)

    declared = spec.get("sections", [])
    if not groups or any(item.get("section") not in groups for item in items):
        yield issue(page, "Section mapping", "Link each summary item to an existing evidence section.")
    for section in declared:
        if section not in groups and section != slides[-1].get("section"):
            yield issue(page, "Empty section", f"No evidence pages for {section}.")
    for section, pages in groups.items():
        if declared and section not in declared:
            yield issue(pages[0], "Unknown section", f"Add {section} to the deck sections.")
        rows = [item for item in items if item.get("section") == section]
        if len(rows) != 1:
            yield issue(page, "Section mapping", f"Map {section} to one executive summary item.")
            continue
        item = rows[0]
        question = item.get("headline", "").strip()
        detail = item.get("detail", "")
        if not question.endswith("?") or not re.search(r"\w", question):
            yield issue(page, "Section question", f"State the question for {section} in its headline.")
        ranges = PAGES.findall(detail)
        expected = (pages[0], pages[-1])
        shown = None
        if len(ranges) == 1:
            start, end = ranges[0]
            shown = (int(start), int(end or start))
        if shown != expected or len(pages) != pages[-1] - pages[0] + 1:
            yield issue(page, "Section page range",
                        f"Keep {section} together and show its actual pages ({pages[0]}–{pages[-1]}).")
        answer = PAGES.sub("", detail).strip(" ()[].,–-")
        if not answer or answer.endswith("?") or not any(
                contains(slides[n - 1].get("title", ""), answer) for n in pages):
            yield issue(page, "Section answer",
                        f"Give the answer for {section} in the detail and repeat it in a section title.")


def long_checks(spec):
    slides = list(spec.get("slides", []))
    while len(slides) > 1 and slides[-1].get("layout") == "thank_you":
        slides.pop()      # a thank-you slide comes after the closing slide, not in its place
    if len(slides) < 12:
        return
    index = next((i for i, s in enumerate(slides) if s.get("type") == "exec_summary"), None)
    opening = ""
    if index is None:
        # An agenda is the map of a long deck; only a deck with neither is asked for one.
        if not any(s.get("type") == "agenda" for s in slides):
            yield issue(1, "Missing section map", "Map questions, answers and pages in an executive summary, or open with an agenda.")
    else:
        yield from check_sections(spec, index)
        opening = slides[index].get("ask") or slides[index].get("title", "")

    decision = spec.get("decision")
    decision = decision if isinstance(decision, dict) else {}
    recommendation = decision.get("recommendation") or EXCEPTION.sub("", opening).rstrip(" ,.")
    close = slides[-1]
    text = normalize(f"{close.get('title', '')} {close.get('ask', '')}")
    if isinstance(recommendation, str) and not recommendation.strip():
        return             # nothing was recommended earlier in the deck, so there is nothing for the close to repeat
    if not isinstance(recommendation, str) or not contains(text, recommendation) or any(
            contains(text, prefix + recommendation) for prefix in ("not ", "never ", "don't ")):
        yield issue(len(slides), "Closing decision", "Repeat the recommendation in the closing title or ask.")
    conditions = decision.get("conditions", [])
    if not isinstance(conditions, list):
        yield issue(1, "Invalid conditions", "List exceptions as short phrases.")
        conditions = []
    for condition in dict.fromkeys([normalize(c) for c in conditions + EXCEPTION.findall(opening)]):
        if not contains(text, condition):
            yield issue(len(slides), "Closing exception", f"Carry through the exception '{condition}'.")
