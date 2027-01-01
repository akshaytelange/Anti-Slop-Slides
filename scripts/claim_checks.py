"""List the qualitative claims in a JSON spec that need a basis.

Numbers are checked elsewhere. Words are where an invented claim hides: a "None" in a table
cell reads like a measurement even when nobody measured it. This module finds the wording
that states an absence, an absolute, a ranking or a rating, and asks where it comes from.
It cannot tell whether a claim is true, or whether a stated basis is honest.

Record the answer on the slide:
    "claim_basis": [{"claim": "None", "basis": "ap_pilot_invoices.csv, error column"}]
Once any slide has a `claim_basis`, the critic scores every claim that still lacks one.
"""

import re

# Fields that are names, sources or settings, not claims
SKIP_KEYS = {"type", "id", "source", "section", "sticker", "tracker", "image", "svg", "theme", "owner", "due", "when", "start",
             "end", "categories", "columns", "table_columns", "claim_basis", "highlight", "layout", "chart_layout", "align",
             "footnote", "alt", "kind", "period_months", "unit", "prefix", "suffix", "legend", "roles"}
CELL_ABSENCE = re.compile(r"(none|no|nil|zero|never|n/?a|not applicable|no (?:risk|impact|cost|errors?|issues?))\.?", re.I)
CELL_RATING = re.compile(r"(?:very )?(high|medium|moderate|low|strong|weak|good|poor|excellent|easy|hard|fast|slow)\.?", re.I)
ABSENCE = re.compile(r"\b(never|nobody|no one|risk-free|zero (?:risk|errors?|impact|downtime)|"
                     r"(?:no|without) (?:risks?|errors?|impact|downside|disruption|effect|issues?|alternatives?|competitors?))\b", re.I)
ABSOLUTE = re.compile(r"\b(always|guarantee[sd]?|proven|certain to|at any|in every case|in all cases|under all)\b", re.I)
RANKING = re.compile(r"\b(best|worst|fastest|slowest|cheapest|safest|easiest|simplest|strongest|weakest|"
                     r"(?:most|least) (?:reliable|important|effective|efficient|attractive|critical|risky|mature|likely))\b", re.I)
JUDGEMENT = re.compile(r"\b(judge?ments?|estimates?|estimated|assum\w+|expect\w*|our view|not measured|hypothes\w+)\b", re.I)


# A rate or a multiple in a title is worked out from other figures, so it is a claim to trace like
# any other: the slide shows the working, or the basis is recorded.
DERIVED = re.compile(r"\b\d+(?:\.\d+)?\s?%|\b(?:twice|thrice|doubl\w+|tripl\w+|halv\w+|half|\d+(?:\.\d+)?\s?(?:x|times))\b", re.I)
WORKING_KEYS = ("working", "result", "values", "bars", "series", "stages", "rows", "points", "tiles", "items", "segments", "groups", "drivers")


def computed_in_title(slide):
    """Rates and multiples the title states that the slide itself does not show or work out."""
    title = str(slide.get("title") or "")
    body = " ".join(str(t) for k in WORKING_KEYS if slide.get(k) for t, _ in _texts({k: slide[k]})) + " " + _numbers_of({k: slide.get(k) for k in WORKING_KEYS})
    out = []
    for m in DERIVED.finditer(title):
        word = m.group(0)
        digits = re.sub(r"[^\d.]", "", word)
        if digits and re.search(rf"(?<![\d.]){re.escape(digits)}(?![\d])", body):
            continue
        if not digits and re.search(rf"\b{re.escape(word)}\b", body, re.I):
            continue
        out.append(word)
    return out


def _numbers_of(node) -> str:
    if isinstance(node, dict):
        return " ".join(_numbers_of(v) for v in node.values())
    if isinstance(node, list):
        return " ".join(_numbers_of(v) for v in node)
    return f"{node:g}" if isinstance(node, (int, float)) and not isinstance(node, bool) else ""


def _texts(node, key=""):
    """Yield (text, is_cell) for every visible string on a slide."""
    if isinstance(node, dict):
        for k, v in node.items():
            if k not in SKIP_KEYS:
                yield from _texts(v, k)
    elif isinstance(node, list):
        for v in node:
            if isinstance(v, list):  # a table row: the first cell names the row
                yield from ((str(c), True) for c in v[1:] if isinstance(c, str))
            else:
                yield from _texts(v, key)
    elif isinstance(node, str):
        yield node, False


def claims_on(slide):
    """[(kind, wording, full text)] for the claims on one slide."""
    found = []
    for text, cell in _texts(slide):
        text = text.strip()
        if cell and CELL_ABSENCE.fullmatch(text):
            found.append(("absence", text, text))
        elif cell and CELL_RATING.fullmatch(text):
            found.append(("rating", text, text))
        else:
            for sentence in re.split(r"(?<=[.!?;])\s+", text):
                for kind, pattern in (("absence", ABSENCE), ("absolute", ABSOLUTE), ("ranking", RANKING)):
                    m = pattern.search(sentence)
                    # A ranking with its figure beside it can be checked against the exhibit
                    if m and not (kind == "ranking" and re.search(r"\d", sentence)):
                        found.append((kind, m.group(0), sentence))
                        break
    for word in computed_in_title(slide):
        found.append(("computed figure", word, f"{word} in the title: show the working on the slide, or record what it is worked out from"))
    if slide.get("type") == "harvey_matrix":
        found.append(("rating", "scores", "the Harvey ball scores"))
    return found


def _digits(text) -> set[str]:
    return {m.replace(",", "") for m in re.findall(r"\d[\d,]*(?:\.\d+)?", str(text))}


def review(spec):
    """(claims still to trace, issues). Issues are only raised once the deck uses `claim_basis`."""
    slides = spec.get("slides", [])
    strict = any("claim_basis" in s for s in slides)
    todo, issues = [], []
    declared = set().union(*[_digits(d.get("figure")) for d in (spec.get("derived") or []) if isinstance(d, dict)] or [set()])

    def issue(page, check, message):
        issues.append({"slide": page, "severity": "MEDIUM", "check": check, "message": message})

    for page, s in enumerate(slides, 1):
        if s.get("type") in ("cover", "agenda"):
            continue
        entries = s.get("claim_basis") or []
        if not isinstance(entries, list) or not all(isinstance(e, dict) for e in entries):
            issue(page, "Claim basis", "claim_basis must be a list of {claim, basis} objects")
            continue
        claims = claims_on(s)
        shown = " \n ".join([t for t, _ in _texts(s)] + [c[2] for c in claims]).casefold()
        covered = []
        for e in entries:
            claim, basis = str(e.get("claim") or "").strip(), str(e.get("basis") or "").strip()
            if not claim or not basis:
                issue(page, "Claim basis", "Each claim_basis entry needs a claim and a basis")
            elif claim.casefold() not in shown:
                issue(page, "Claim basis", f'"{claim}" is not on this slide. Update or remove its basis')
            else:
                covered.append(claim.casefold())
                visible = " ".join([t for t, _ in _texts(s)] + [str(s.get("footnote", ""))])
                if JUDGEMENT.search(basis) and not JUDGEMENT.search(visible):
                    issue(page, "Unlabelled judgement",
                          f'"{claim}" rests on a judgement, but the slide does not say so. Say it is an estimate, a judgement or not measured')
        open_claims = {}
        for kind, word, text in claims:
            if kind == "computed figure" and _digits(word) & declared:
                continue      # its working is declared under "derived" and shown to the person in the storyline
            if not any(c in text.casefold() or c == word.casefold() for c in covered):
                open_claims.setdefault((kind, word if kind == "rating" else text), None)
        for kind, text in open_claims:
            todo.append({"slide": page, "kind": kind, "claim": text})
        if strict and open_claims:
            words = "; ".join(f'"{t[:60]}"' for _, t in list(open_claims)[:3])
            more = f" and {len(open_claims) - 3} more" if len(open_claims) > 3 else ""
            issue(page, "Claim without a basis", f"{words}{more}. Name the data or source, or say it was not measured")
    return todo, issues
