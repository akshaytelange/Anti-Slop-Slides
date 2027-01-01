"""Partner-level Storyline & Synthesis Critic for JSON deck specs or .pptx files.

Reads the ghost-deck storyline and checks optional decision inputs in JSON specs
to pressure-test argument strength before or after building slides:
  - Missing quantification ($, %, numbers) on body/analytical titles
  - Weak hedging verbs ("may", "could", "might", "explore", "consider")
  - Generic/label titles ("Overview", "Next Steps", "Appendix")
  - Compound two-claim titles ("while", "whereas") that should be split
  - Long hard-to-scan titles (>16 words)
  - Layout repetition (3+ consecutive slides with the same type)
  - Weak closing ask (missing owner, due date, or concrete decision)
  - Repeated exhibit or message (same chart data twice; same names in 3+ analysis titles)
  - Unsupported recommendation (the closing slide's subject leads no evidence slide)
  - Overall status missing from titles on a status (RAG) deck
  - Agenda page in a deck shorter than 8 slides (an agenda before the exec summary is fine)
  - Qualitative claims to trace: absences, absolutes, rankings and ratings (JSON specs only)

"Unquantified title" stays quiet on slides that carry [DATA NEEDED] / [SOURCE NEEDED]
and on decks marked as hypotheses ("hypothesis": true, or a "Hypothesis" sticker),
so the critic never pushes an agent to invent numbers. Agenda and RACI titles are never
asked for a number.

Usage:
    python critic_storyline.py spec.json
    python critic_storyline.py deck.pptx --json
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

from pptx import Presentation

if __package__:
    from . import claim_checks, decision_review, evidence_checks, long_storyline
else:
    import claim_checks
    import decision_review
    import evidence_checks
    import long_storyline

HEDGE_RE = re.compile(r"\b(may|might|could|potentially|explore|consider|possibly|somewhat|various|several)\b", re.IGNORECASE)
QUANT_RE = re.compile(r"(\$|€|£|₹|\d+(?:\.\d+)?%|\b\d+(?:,\d{3})*(?:\.\d+)?\s*(?:pp|bps|M|B|K|x|hrs?|days?|weeks?|months?|sites?|rows?|tickets?)?\b|\b(?:two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|twenty|thirty|forty|fifty|hundred|thousand|half|third|quarter|double|twice|both)\b)", re.IGNORECASE)
COMPOUND_RE = re.compile(r"\b(while|whereas|and\s+also)\b", re.IGNORECASE)
LABEL_TITLES = {
    "overview",
    "summary",
    "executive summary",
    "key insights",
    "insights",
    "findings",
    "next steps",
    "introduction",
    "agenda",
    "background",
    "conclusion",
    "challenges and future prospects",
    "thank you",
}
GAP_RE = re.compile(r"\[(?:DATA|SOURCE) NEEDED", re.IGNORECASE)
PLACEHOLDER_RE = re.compile(r"\[(?:DATA|SOURCE) NEEDED[^\]]*\]", re.IGNORECASE)
# Layout-library slides ("layout") that play the same storyline role as a build_deck type.
THANKS_RE = re.compile(r"^(thank you|thanks|many thanks|thank you for your time)[.!]?$", re.I)
LAYOUT_ROLES = {"cover_split": "cover", "cover_hero": "cover", "one_page_case": "exec_summary", "scr_summary": "exec_summary", "numbered_takeaways": "exec_summary", "section_divider": "agenda", "next_steps": "decision_ask", "roadmap": "timeline"}
# The shape of the argument, chosen from the brief before titles are written
# (references/brief-and-structure.md). Absent means answer first.
STRUCTURES = {
    "answer_first": "answer and ask, reasons, evidence, ask",
    "story_arc": "setting, what changed, rising evidence, turning point, proposal, ask",
    "exception_report": "status, what is off track, decisions needed, what is next",
    "reference": "by topic, in lookup order",
    "teaching": "why it matters, idea, example, practice, recap",
}
ANALYSIS_TYPES_EXCLUDED = {"cover", "agenda", "exec_summary", "decision_ask", "timeline", "unknown"}
# Pages whose job is navigation or accountability, not a number: no "Unquantified title"
NO_NUMBER_TYPES = {"timeline", "decision_ask", "agenda", "raci",
                   # who does what, who reports to whom, what others do: the title names people and roles, not a figure
                   "org_chart", "team", "strategy_house", "hub_spoke", "plain_table", "quote_wall", "cover"}
NAME_STOP = {
    "January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
    "November", "December", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "We", "Our", "The",
}
STATUS_WORD_RE = re.compile(r"\b(red|amber|green|at risk|on track|off track|delayed|on plan|behind plan|ahead of plan|on schedule|behind schedule|late)\b", re.IGNORECASE)
STATUS_SUBJECT_RE = re.compile(r"\b(programme|program|project|portfolio|overall|rollout|roll-out|delivery|initiative|migration|launch|workstream|plan)\b", re.IGNORECASE)
DECISION_RE = re.compile(r"\b(approve|confirm|decide|assign|freeze|fund|launch|cut|stop|prioritize|prioritise|lock|ship|agree|move|close|choose|pick|adopt|extend|delay|postpone|"
                         r"hire|buy|sign|start|pause|replace|keep|release|appoint|back|commit|ask)\b", re.IGNORECASE)


def _exhibit_signature(s: dict[str, Any]) -> tuple | None:
    """The chart data a slide shows, as a comparable tuple (None if it has no bar data)."""
    groups = []
    side = lambda k: s.get(k) if isinstance(s.get(k), dict) else {}   # noqa: E731  (a custom layout may use "left" for a number)
    for bars in (s.get("bars"), side("left").get("bars"), side("right").get("bars")):
        if bars:
            groups.append(tuple(sorted((str(b.get("label")), float(b.get("value", 0))) for b in bars)))
    return tuple(groups) if groups else None


def _words(title: str) -> list[str]:
    return [re.sub(r"'s$", "", w) for w in re.findall(r"[A-Za-z][A-Za-z']*", title)]


def _names(title: str, known: set[str] | None = None) -> list[str]:
    """Capitalised names in a title, skipping acronyms and calendar words.

    The first word is capitalised anyway, so it counts only if it is in `known`
    (names the deck capitalises mid-sentence somewhere).
    """
    words = _words(title)
    out = []
    for k, w in enumerate(words):
        if k == 0 and w not in (known or set()):
            continue
        if w[0].isupper() and not w.isupper() and w not in NAME_STOP and w not in out:
            out.append(w)
    return out


def _is_hypothesis_deck(data, slides: list[dict[str, Any]]) -> bool:
    if data is not None:
        return bool(data.get("hypothesis")) or bool(re.search(r"hypothes", str(data.get("sticker", "")), re.IGNORECASE))
    return sum(bool(re.search(r"\bHypothesis\b", s["raw_text"])) for s in slides) >= 2


def _load_slides(path: Path, data) -> list[dict[str, Any]]:
    if data is not None:
        out = []
        for idx, s in enumerate(data.get("slides", []), start=1):
            out.append({
                "exhibit": _exhibit_signature(s),
                "slide": idx,
                "type": s.get("type") or LAYOUT_ROLES.get(s.get("layout"), s.get("layout", "unknown")),
                "title": (s.get("title") or "").strip(),
                # With no actions the closing slide still needs an owner and deadline.
                # Otherwise action_and_repeat_checks reports gaps individually.
                "has_owner": bool(s.get("actions")),
                "has_due": bool(s.get("actions")),
                "raw_text": json.dumps(s, ensure_ascii=False),
            })
        return out

    prs = Presentation(str(path))
    slides = []
    for idx, sl in enumerate(prs.slides, start=1):
        texts = []
        best_title = ""
        best_pt = -1.0
        for sh in sl.shapes:
            if not sh.has_text_frame:
                continue
            t = " ".join(p.text.strip() for p in sh.text_frame.paragraphs if p.text.strip())
            if not t:
                continue
            texts.append(t)
            pt = max((r.font.size.pt for p in sh.text_frame.paragraphs for r in p.runs if r.font.size), default=12.0)
            if pt > best_pt:
                best_pt = pt
                best_title = t
        joined = " ".join(texts)
        slides.append({
            "slide": idx,
            "type": "cover" if (idx == 1 and len(prs.slides) > 1) else "slide",
            "title": best_title,
            "has_owner": bool(re.search(r"\bowner\b", joined, re.IGNORECASE)) and "[DATA NEEDED]" not in joined,
            "has_due": bool(re.search(r"\b(due|deadline|by\s+\w+\s+\d{1,2})\b", joined, re.IGNORECASE)) and "[DATA NEEDED]" not in joined,
            "raw_text": joined,
            "exhibit": None,
        })
    return slides


_STOP = {"the", "a", "an", "and", "or", "of", "for", "to", "in", "on", "at", "by", "with", "is", "are", "its", "it"}


def _content_words(text: str) -> set[str]:
    return {w for w in re.findall(r"[a-z0-9$%]+", str(text).casefold()) if w not in _STOP}


def summary_checks(spec_slides: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Ledger rules for executive summaries in JSON specs."""
    out = []
    for page, s in enumerate(spec_slides, 1):
        if s.get("type") != "exec_summary":
            continue
        items = s.get("items") or []
        if not items:
            continue
        title_w = _content_words(s.get("title", ""))
        first_w = _content_words(items[0].get("headline", ""))
        if title_w and first_w and len(title_w & first_w) / len(first_w) >= 0.6:
            out.append({"slide": page, "severity": "MEDIUM", "check": "Summary repeats title",
                        "message": "The first summary row restates the title. Use the row for the first reason instead."})
        labels = [str(it.get("question") or "").strip() for it in items]
        asked = [l for l in labels if l]
        if asked and (len(asked) != len(labels) or len({l.endswith("?") for l in asked}) > 1):
            out.append({"slide": page, "severity": "MEDIUM", "check": "Mixed summary labels",
                        "message": "Give every row a label of the same kind: all questions (preferred) or all claims."})
        for i, it in enumerate(items, 1):
            num = it.get("number")
            if not num:
                continue
            row = f"{it.get('headline', '')} {it.get('detail', '')}"
            digits = re.findall(r"\d+(?:\.\d+)?", str(num))
            if digits and not all(re.search(r"(?<![\d.])" + re.escape(d) + r"(?![\d])", row) for d in digits):
                out.append({"slide": page, "severity": "MEDIUM", "check": "Unsupported summary number",
                            "message": f"Row {i} pulls out {num}, which its claim and evidence never state."})
        if len(items) > 5:
            out.append({"slide": page, "severity": "LOW", "check": "Long summary",
                        "message": f"{len(items)} rows. Keep 3 to 5 and move the rest to a second summary page."})
    return out


def critique_storyline(path: Path) -> dict[str, Any]:
    spec = json.loads(path.read_text(encoding="utf-8")) if path.suffix.lower() == ".json" else None
    slides = _load_slides(path, spec)
    # A thank-you slide the person asked for is not part of the argument: the deck still closes on the slide before it.
    while len(slides) > 1 and THANKS_RE.match(str(slides[-1].get("title") or "").strip()):
        slides.pop()
    issues: list[dict[str, Any]] = []
    n = len(slides)
    hypothesis_deck = _is_hypothesis_deck(spec, slides)
    to_trace: list[dict[str, Any]] = []
    structure = spec.get("structure") if isinstance(spec, dict) else None
    if structure is not None and structure not in STRUCTURES:
        issues.append({
            "slide": 1, "severity": "MEDIUM", "check": "Unknown structure",
            "message": f'"structure" is "{structure}"; use one of: {", ".join(STRUCTURES)}.',
        })
        structure = None
    # A reference or training deck argues nothing, so it may end without an ask,
    # under the same guard as a monitoring report: it must hold no actions.
    monitoring = bool(
        spec and (spec.get("purpose") == "monitor" or structure in ("reference", "teaching"))
        and "decision" not in spec
        and not any(s.get("actions") or s.get("ask") or s.get("type") == "decision_ask"
                    for s in spec.get("slides", []))
    )
    # The person may have taken the ask out of the deck (a review that informs and asks for nothing). Their reason is
    # recorded in "no_closing_ask" at the top of the spec, and the closing slide is then not held to an ask.
    if spec and len(str(spec.get("no_closing_ask") or "").split()) >= 3 and "decision" not in spec:
        monitoring = True
    if spec is not None:
        issues.extend(decision_review.action_and_repeat_checks(spec.get("slides", [])))
        issues.extend(summary_checks(spec.get("slides", [])))
        if "decision" in spec:
            issues.extend(decision_review.decision_checks(spec))
        for finding in long_storyline.long_checks(spec):
            if not monitoring or finding["check"] not in ("Closing decision", "Closing exception"):
                issues.append(finding)
        issues.extend(evidence_checks.checks(spec))
        to_trace, claim_issues = claim_checks.review(spec)
        issues.extend(claim_issues)

    live_pairs = evidence_checks.transitions(spec or {})
    # Check consecutive layout repetition (for JSON specs with explicit type)
    run_len = 1
    for i in range(1, n):
        t_cur = slides[i]["type"]
        t_prev = slides[i - 1]["type"]
        if (i, i + 1) in live_pairs:
            run_len = 1
            continue
        if t_cur not in ("cover", "slide", "unknown") and t_cur == t_prev:
            run_len += 1
            if run_len == 3:
                issues.append({
                    "slide": slides[i]["slide"],
                    "severity": "MEDIUM",
                    "check": "Layout pacing",
                    "message": f"Slides {i - 1}–{i + 1} repeat '{t_cur}' 3 times in a row. Rotate layouts for pacing.",
                })
        else:
            run_len = 1

    # Check exec_summary right after cover on 5+ slide JSON decks
    # An agenda may sit between the cover and the answer
    opener = (slides[2] if n >= 6 and slides[1]["type"] == "agenda" else slides[1]) if n >= 2 else None
    # A story arc, a reference document and training do not open on the answer
    answer_opens = structure not in ("story_arc", "reference", "teaching")
    # The first-draft rules refuse a text summary in a layout-library deck of eight content slides or fewer:
    # there the first content slide carries the answer as a picture, so it is not asked to be a summary.
    raw = (spec or {}).get("slides") or []
    k = slides.index(opener) if opener in slides else 1
    picture_opener = n < 10 and k < len(raw) and isinstance(raw[k], dict) and "layout" in raw[k] and "type" not in raw[k]
    # A report by exception opens on the status: a status table, or a title that states it, is its answer.
    status_opener = structure == "exception_report" and opener is not None and (
        opener["type"] in ("rag_matrix", "harvey_matrix") or bool(STATUS_WORD_RE.search(opener["title"])))
    if answer_opens and n >= 5 and not picture_opener and not status_opener and slides[0]["type"] == "cover" and opener["type"] not in ("exec_summary", "slide"):
        issues.append({
            "slide": 2,
            "severity": "LOW",
            "check": "Pyramid opening",
            "message": f"Deck has {n} slides and opens with '{slides[1]['type']}' instead of an executive summary / answer-first slide.",
        })

    # An agenda earns its page only in a long deck; short decks use the tracker and exec summary
    agenda_idx = [s_["slide"] for s_ in slides if s_["type"] == "agenda"]
    if agenda_idx and n < 8:
        issues.append({
            "slide": agenda_idx[0],
            "severity": "LOW",
            "check": "Agenda in a short deck",
            "message": f"A {n}-slide deck does not need an agenda page; the section tracker and the executive summary already show the route.",
        })

    # Cross-slide consistency: Exec Summary figures must be backed up on later slides
    ex_i = 2 if n >= 3 and opener is slides[2] else 1
    if n >= 4 and slides[ex_i]["type"] == "exec_summary":
        later_text = " ".join(s["raw_text"] for s in slides[ex_i + 1:])
        exec_nums = sorted({
            m.group(0)
            for m in re.finditer(r"(?:[\$€£₹]\d+(?:,\d{3})*(?:\.\d+)?[MBK]?|\d+(?:\.\d+)?%)", slides[ex_i]["title"])
        })
        for tok in exec_nums:
            num_core = re.sub(r"[^\d.]", "", tok)
            if num_core and num_core not in later_text:
                issues.append({
                    "slide": ex_i + 1,
                    "severity": "MEDIUM",
                    "check": "Orphan exec summary figure",
                    "message": f'Exec summary title cites "{tok}", which is not backed up on any later slide.',
                })

    # Cross-slide currency consistency (ignore if deck explicitly discloses FX conversion)
    full_deck_text = " ".join(s["raw_text"] for s in slides)
    currencies_found = sorted({sym for sym in ("$", "€", "£", "₹") if sym in full_deck_text})
    if len(currencies_found) >= 2 and not re.search(r"\b(fx|exchange\s+rate|converted|usd\s+equiv|eur\s+equiv)\b", full_deck_text, re.IGNORECASE):
        issues.append({
            "slide": 1,
            "severity": "LOW",
            "check": "Mixed currencies across deck",
            "message": f"Deck mixes currency symbols ({', '.join(currencies_found)}) without an FX conversion note.",
        })

    # Action coverage check: exec_summary mentioning N >= 3 actions vs closing decision_ask count
    if n >= 4 and slides[1]["type"] == "exec_summary" and slides[-1]["type"] == "decision_ask":
        m_act = re.search(r"\b([3-6]|three|four|five|six)\s+(?:actions?|decisions?|priorities|steps|fixes)\b", slides[1]["title"], re.IGNORECASE)
        if m_act:
            word_map = {"three": 3, "four": 4, "five": 5, "six": 6}
            raw_n = m_act.group(1).lower()
            promised = int(raw_n) if raw_n.isdigit() else word_map.get(raw_n, 0)
            # Count distinct action tags or owner occurrences on closing slide JSON
            closing_raw = slides[-1]["raw_text"]
            actual_actions = len(re.findall(r'"action"\s*:', closing_raw))
            if promised >= 3 and 0 < actual_actions < promised:
                issues.append({
                    "slide": slides[-1]["slide"],
                    "severity": "MEDIUM",
                    "check": "Action coverage gap",
                    "message": f'Exec summary references {promised} actions, but closing slide only lists {actual_actions}.',
                })

    # Repeated exhibit: the same chart data drawn on two slides
    seen: dict[tuple, int] = {}
    for s in slides:
        sig = s.get("exhibit")
        if not sig:
            continue
        for grp in sig:
            if grp in seen and seen[grp] != s["slide"]:
                issues.append({
                    "slide": s["slide"],
                    "severity": "MEDIUM",
                    "check": "Repeated exhibit",
                    "message": f"Slide {s['slide']} charts the same data as slide {seen[grp]}. Show something new or merge the slides.",
                })
                break
            seen.setdefault(grp, s["slide"])

    # Repeated message: the same names carry the titles of 3+ analysis slides
    analysis = [s for s in slides if s["type"] not in ANALYSIS_TYPES_EXCLUDED and not (s["slide"] == 1 and n > 1)]
    known = {w for s in slides if not (s["slide"] == 1 and n > 1) for w in _names(s["title"])}
    by_names: dict[tuple, list[int]] = {}
    for s in analysis:
        nm = tuple(sorted(_names(s["title"], known)))
        if len(nm) >= 2:
            by_names.setdefault(nm, []).append(s["slide"])
    for nm, idxs in by_names.items():
        if len(idxs) >= 3:
            issues.append({
                "slide": idxs[-1],
                "severity": "MEDIUM",
                "check": "Repeated message",
                "message": f"Slides {', '.join(map(str, idxs))} all make their point about {' and '.join(nm)}. Merge them or give each a new finding.",
            })

    # Unsupported recommendation: the closing decision's subject must lead an evidence slide title
    if n >= 3 and slides[-1]["type"] in ("decision_ask", "slide"):
        rec = _names(slides[-1]["title"], known)
        if rec:
            subject = rec[0]
            led = [s for s in analysis if subject in _words(s["title"])[:3]]
            if analysis and not led:
                issues.append({
                    "slide": slides[-1]["slide"],
                    "severity": "MEDIUM",
                    "check": "Unsupported recommendation",
                    "message": f'The ask is about {subject}, but no evidence slide leads with {subject}. Add the slide that shows why {subject}.',
                })

    # Status decks: an overall RAG status stated on a status slide must reach a title
    titles_text = [s["title"] for s in slides]
    for s in slides:
        if s["type"] != "rag_matrix":
            continue
        # A placeholder that lists the choices ("[DATA NEEDED: red, amber or green]") states no status
        body = PLACEHOLDER_RE.sub(" ", s["raw_text"])
        m = re.search(r'"overall"\s*:\s*"([^"]+)"', body) or re.search(r"overall[^.\"]{0,40}?" + STATUS_WORD_RE.pattern, body, re.IGNORECASE)
        if not m:
            continue
        stated = any(STATUS_SUBJECT_RE.search(t) and STATUS_WORD_RE.search(t) for t in titles_text)
        if not stated:
            issues.append({
                "slide": s["slide"],
                "severity": "MEDIUM",
                "check": "Overall status not in a title",
                "message": f'The overall status ("{m.group(m.lastindex)}") appears only in the slide body. State it in a title, e.g. "The programme is amber because ...".',
            })
        break

    for s in slides:
        idx = s["slide"]
        stype = s["type"]
        title = s["title"]
        is_cover = idx == 1 and n > 1 and stype == "cover"
        is_closing = idx == n and n >= 3 and not monitoring
        if is_cover:
            continue

        wc = len(title.split())
        low = title.lower().strip().rstrip(".!?:")

        if not title:
            issues.append({"slide": idx, "severity": "HIGH", "check": "Missing title", "message": "Slide has no action title."})
            continue
        if low in LABEL_TITLES:
            issues.append({"slide": idx, "severity": "HIGH", "check": "Label title", "message": f'"{title}" is a topic label, not an insight sentence.'})
        # Ignore numeric/year en-dash ranges like "17–21" or "2012–2021"
        title_no_ranges = re.sub(r"\d\s*[–-]\s*\d", "", title)
        if ":" in title_no_ranges or "—" in title_no_ranges or "–" in title_no_ranges:
            issues.append({"slide": idx, "severity": "MEDIUM", "check": "Colon/dash title", "message": f'Rewrite "{title}" as one plain active sentence.'})
        if wc > 16:
            issues.append({"slide": idx, "severity": "LOW", "check": "Long title", "message": f"Title has {wc} words (target 8–15 for instant scanning)."})
        # Keep genuine hedges even when a title also mentions the month of May.
        claim = re.sub(r"(?i:\b(?:in|by|through|during|from|since|until|to))\s+May\b", "", title)
        m = HEDGE_RE.search(claim)
        if m:
            issues.append({"slide": idx, "severity": "MEDIUM", "check": "Hedged claim", "message": f'Avoid hedging ("{m.group(0)}") in title: take a clear point of view.'})
        if COMPOUND_RE.search(title) and stype not in ("dual_ranked", "dumbbell", "bullet", "grouped_column"):
            m = COMPOUND_RE.search(title)
            issues.append({"slide": idx, "severity": "LOW", "check": "Two claims on one slide", "message": f'Title joins two clauses with "{m.group(0)}" — check whether it should split into 2 slides.'})
        if (not is_closing and stype not in NO_NUMBER_TYPES and not QUANT_RE.search(title)
                and not hypothesis_deck and not GAP_RE.search(s["raw_text"])):
            issues.append({"slide": idx, "severity": "LOW", "check": "Unquantified title", "message": f'Title lacks a specific number ($, %, count): "{title}". Quantify the "so what?".'})

        if is_closing:
            if not DECISION_RE.search(title) and not re.match(r"^hold\b.+\buntil\b", low):
                issues.append({"slide": idx, "severity": "MEDIUM", "check": "Weak closing ask", "message": f'Closing title lacks a decisive verb (approve/assign/fund/stop): "{title}".'})
            if not s["has_owner"]:
                issues.append({"slide": idx, "severity": "HIGH", "check": "Missing owner", "message": "Closing slide is missing confirmed action owner(s)."})
            if not s["has_due"]:
                issues.append({"slide": idx, "severity": "HIGH", "check": "Missing deadline", "message": "Closing slide is missing confirmed due date(s)."})

    # A report by exception opens on the overall status. Ask for it, or for an
    # open item that says it is missing; never accept silence, never suggest a rating.
    if structure == "exception_report":
        everything = " ".join(s["raw_text"] for s in slides)
        stated = any(STATUS_WORD_RE.search(PLACEHOLDER_RE.sub(" ", t)) for t in titles_text)
        marked = any(re.search(r"status|rating|red|amber|green", m_.group(0), re.IGNORECASE)
                     for m_ in PLACEHOLDER_RE.finditer(everything))
        if not stated and not marked:
            issues.append({
                "slide": 2 if n >= 2 else 1, "severity": "MEDIUM", "check": "No overall status",
                "message": "A report by exception opens on the overall status (for example on track, at risk, delayed). "
                           "State the one the user gave in a title, or mark it [DATA NEEDED: overall status]. Do not choose one for them.",
            })

    open_items = sum(len(PLACEHOLDER_RE.findall(s["raw_text"])) for s in slides)

    penalties = {"HIGH": 15, "MEDIUM": 8, "LOW": 4}
    # Keep every action finding visible, but charge once per field type on
    # each slide and at most 30 points across the deck for these two checks.
    action_gaps = set()
    deductions = 0
    for finding in issues:
        if finding["check"] in {"Missing owner", "Missing deadline"}:
            action_gaps.add((finding["slide"], finding["check"]))
        else:
            deductions += penalties.get(finding["severity"], 4)
    deductions += min(30, penalties["HIGH"] * len(action_gaps))
    score = max(0, 100 - deductions)
    verdict = "Partner-Ready" if score >= 90 else ("Tighten Storyline" if score >= 70 else "Rewrite Argument First")

    return {
        "file": str(path),
        "slides_count": n,
        "partner_score": score,
        "verdict": verdict,
        "open_items": open_items,
        "claims_checked": spec is not None,
        "structure": structure,
        "structure_stated": spec is None or structure is not None,
        "storyline": [{"slide": s["slide"], "type": s["type"], "title": s["title"]} for s in slides],
        "issues": issues,
        "claims_to_trace": to_trace,
    }


def print_report(rep: dict[str, Any]) -> None:
    print(f"=== PARTNER STORYLINE CRITIC: {Path(rep['file']).name} ===")
    print(f"Score: {rep['partner_score']}/100 ({rep['verdict']}) | Slides: {rep['slides_count']} | Issues: {len(rep['issues'])}")
    gaps = rep.get("open_items", 0)
    if gaps:
        print(f"Open items: {gaps} placeholder(s) still to fill. The score judges the wording only and exempts "
              "these gaps, so it does not mean the deck is ready. Do not quote it to the user.")
    print()
    if rep.get("structure"):
        print(f"Structure: {rep['structure']} ({STRUCTURES[rep['structure']]})\n")
    elif not rep.get("structure_stated", True):
        print('Structure: not stated. Choose one and set "structure" (references/brief-and-structure.md).\n')
    print("--- GHOST DECK (read titles aloud in 30 seconds) ---")
    for s in rep["storyline"]:
        tag = f"[{s['type']}]" if s["type"] != "slide" else ""
        print(f"  {s['slide']}. {s['title']} {tag}".rstrip())
    if rep["issues"]:
        print("\n--- PARTNER FEEDBACK ---")
        for i in rep["issues"]:
            print(f"  [{i['severity']}] Slide {i['slide']} · {i['check']}: {i['message']}")
    else:
        print("\n--- PARTNER FEEDBACK ---\n  No storyline gaps flagged. "
              + ("Fill the open items before presenting." if gaps else "Ready to build/present."))
    if rep["claims_to_trace"]:
        print("\n--- CLAIMS TO TRACE (where does each come from?) ---")
        for c in rep["claims_to_trace"]:
            print(f"  Slide {c['slide']} · {c['kind']}: {c['claim'][:110]}")
        print("  Record each basis in the slide's claim_basis, or reword it (e.g. \"Not measured\").")
    elif rep.get("claims_checked"):
        print("\n--- CLAIMS TO TRACE ---\n  None found.")


def _safe_console() -> None:
    """Never crash on a console that cannot show a character (e.g. Windows cp1252): replace it."""
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(errors="replace")


def main() -> int:
    _safe_console()
    parser = argparse.ArgumentParser(description="Pressure-test a deck's storyline like a consulting partner.")
    parser.add_argument("input", type=Path, help="JSON deck spec or .pptx file")
    parser.add_argument("--json", action="store_true", help="Output machine-readable JSON")
    args = parser.parse_args()
    rep = critique_storyline(args.input)
    if args.json:
        print(json.dumps(rep, indent=2))
    else:
        print_report(rep)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
