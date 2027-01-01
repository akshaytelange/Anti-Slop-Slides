"""Checks for the faults a person otherwise has to point out after the first draft.

A deck can pass every fit and wording check and still be wrong for its reader. These five rules
come from corrections people made to first drafts, each one stated for any deck:

  figures    every figure on a slide was given, sourced, assumed on request, or worked out and
             shown with its working; a rate or an average needs the person's own ask
  periods    one picture carries one period, unless comparing the periods is the message
  measures   two measures of the same things (count and value) are shown for every item or none
  reader     the deck names its reader, the questions that reader will ask and where each is
             answered, and uses no short form the reader would not know
  storyline  the few lines the person approves before anything is built (`storyline`)

`build_layouts.py check` runs them; `build` refuses a deck without its reader and its brief.
"""
from __future__ import annotations

import ast
import operator
import re

import checks
from checks import DATE, NUM, stems, strings

# Keys that hold structure (which row, which step), not a figure the reader sees as a claim.
STRUCT = ("layout", "type", "present", "assumed", "claim_basis", "no_picture", "section", "highlight", "highlight_from", "emphasis",
          "source", "brief_points", "lane", "stage", "fails", "parts", "part", "current", "sequence", "compares_periods", "researched",
          "one_measure_ok", "reader_asks", "rows_found", "stage_basis", "unconfirmed", "proves", "arrangement", "component", "x", "y", "size", "level", "score", "scores",
          # settings of the drawing, not figures the slide states
          "width", "widths", "col_widths", "min_value", "max_value", "decimals", "align", "chart_layout", "gap_width", "sort")
UNIT = r"%|percent|cr\b|crores?\b|lakhs?\b|lacs?\b|mn\b|bn\b|m\b|k\b|million\b|billion\b|thousand\b"
FIGURE = re.compile(rf"(?<![A-Za-z\d.,])(?P<cur>[£$€₹]\s?)?(?P<num>{NUM})(?P<unit>\s?(?:{UNIT}))?", re.I)
RATE = re.compile(r"(?<!\bin )(?<!\bwithin )(?<!\bfor )(?<!\bover )(?<!\bafter )(?<!\bin under )\b(?:per|a|an|each|every)\s+(?:month|week|day|year|quarter|hour|case|idea|item|person|head|unit|team|site|order|customer)\b"
                  r"|\baverages?\b|\bon average\b|\bavg\b|\bmean\b", re.I)
PLACEHOLDER = re.compile(r"\[(?:DATA|SOURCE) NEEDED[^\]]*\]|\[XX\]", re.I)
GUESS = re.compile(rf"\b(maybe|perhaps|probably|i think|i guess|not sure)\b[^.\d]{{0,30}}({NUM})", re.I)
GUESS_AFTER = re.compile(rf"({NUM})(?:\s+\w+){{0,2}}\s+or so\b", re.I)
SAMPLE = "layout_sample"   # a gallery or a sample of layouts: no brief, no reader


def _val(tok: str) -> float | None:
    try:
        return float(tok.replace(",", "").rstrip("."))
    except ValueError:
        return None


def _key(tok: str) -> str:
    v = _val(tok)
    return tok if v is None else f"{v:g}"


def figures(text: str) -> list[tuple[str, bool, str]]:
    """The figures a text states: (number, whether it carries a currency, a unit or a percent sign, the words as written)."""
    text = PLACEHOLDER.sub(" ", DATE.sub(" ", str(text)))
    return [(_key(m.group("num")), bool(m.group("cur") or m.group("unit")), m.group(0).strip()) for m in FIGURE.finditer(text)]


def _claims(tok: str, marked: bool) -> bool:
    """A figure worth tracing: one with a unit, a decimal, or a count too large to be "three options"."""
    v = _val(tok)
    return v is not None and (marked or v >= 13 or v != int(v))


def slide_texts(c: dict) -> list[str]:
    return strings({k: v for k, v in c.items()}, skip=STRUCT)


def known_numbers(text: str) -> set[str]:
    return {_key(n) for n in checks.numbers_in(text)}


# ----------------------------------------------------------- where every figure comes from
OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv, ast.USub: operator.neg}


def work_out(working: str) -> float | None:
    """The value of a working written as plain arithmetic ("50 / (15 / 50)", "25 - 5 - 3"). Units and
    words around the numbers are ignored; anything that is not arithmetic gives None."""
    txt = str(working).split("=")[0]
    txt = txt.replace("×", "*").replace("÷", "/").replace("−", "-").replace("–", "-").replace(",", "")
    txt = re.sub(r"(\d[\d.]*)\s?%", r"(\1/100)", txt)
    txt = re.sub(r"(?<=[\d)])\s*[xX]\s*(?=[\d(])", "*", txt)
    txt = re.sub(r"(?<=[A-Za-z])-|-(?=[A-Za-z])", " ", txt)   # a hyphen inside a word is not a minus
    txt = re.sub(r"[^\d.+\-*/() ]", " ", txt)
    if not re.search(r"\d\s*[-+*/]\s*[\d(]", txt):
        return None

    def ev(node):
        if isinstance(node, ast.Expression):
            return ev(node.body)
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
            return float(node.value)
        if isinstance(node, ast.BinOp) and type(node.op) in OPS:
            return OPS[type(node.op)](ev(node.left), ev(node.right))
        if isinstance(node, ast.UnaryOp) and type(node.op) in OPS:
            return OPS[type(node.op)](ev(node.operand))
        raise ValueError
    try:
        return ev(ast.parse(" ".join(txt.split()), mode="eval"))
    except (SyntaxError, ValueError, ZeroDivisionError, TypeError):
        return None


def derived(spec: dict) -> list[dict]:
    return [d for d in spec.get("derived") or [] if isinstance(d, dict)]


def _first_figure(text) -> str | None:
    got = figures(str(text))
    return got[0][0] if got else None


def _quoted_in(quote: str, brief: str) -> bool:
    need = {w for w in stems(quote) if not w[0].isdigit()}
    return bool(need) and len(need & stems(brief)) >= 0.6 * len(need)


def derived_problems(spec: dict, brief: str | None) -> list[str]:
    """A figure the author worked out is a claim nobody gave them. Each needs its working, which
    must give the figure, and the assumption the working rests on. A rate or an average also
    needs the person's own words asking for it, because it treats unlike things as alike."""
    out = []
    given = known_numbers(brief or "")
    mine = {_first_figure(d.get("figure")) for d in derived(spec)}
    assumed = {n for c in spec.get("slides") or [] for a in (c.get("assumed") if isinstance(c.get("assumed"), list) else [])
               for n, _, _ in figures(a.get("figure") if isinstance(a, dict) else a)}
    for i, d in enumerate(derived(spec), 1):
        fig, name = _first_figure(d.get("figure")), str(d.get("figure") or f"entry {i}")
        if fig is None:
            out.append(f"derived {i}: \"figure\" must state the figure as the slide writes it (\"about 175\").")
            continue
        got = work_out(d.get("working") or "")
        if got is None:
            out.append(f"derived \"{name}\": \"working\" must be the arithmetic that gives it, written with the figures it starts from "
                       "(\"50 / (15 / 50)\"), so that anyone can check it.")
        else:
            want = _val(fig)
            loose = bool(re.search(r"about|around|roughly|nearly|almost|~|≈|c\.", name, re.I))
            if "%" in name and abs(got * 100 - want) < abs(got - want):
                got *= 100   # a share worked out as a fraction and written as a percentage
            if abs(got - want) > max(abs(want) * (0.06 if loose else 0.006), 0.5 if loose else 0.05):
                out.append(f"derived \"{name}\": the working gives {got:g}, not {want:g}. Correct the figure or the working; a total and "
                           "its parts must add up before the person sees them.")
            if brief is not None:
                loose_ends = [n for n, _, _ in figures(str(d.get("working")).split("=")[0]) if n not in given | mine | assumed and _val(n) not in (100.0, 1.0)]
                if loose_ends:
                    out.append(f"derived \"{name}\": the working starts from {', '.join(loose_ends)}, which the brief does not give. "
                               "Start from the person's figures, or declare that figure too.")
        if len(str(d.get("assumes") or "").split()) < 4:
            out.append(f"derived \"{name}\": \"assumes\" must say, in four words or more, what has to be true for the working to hold (\"the same share passes "
                       "next year\"), or \"nothing: it is the rest of the total\". The person knows whether it is true; you do not.")
        if RATE.search(f"{name} {d.get('what') or ''}") and not (brief and _quoted_in(str(d.get("asked") or ""), brief)):
            out.append(f"derived \"{name}\": a rate or an average treats every item as the same size, and the person may know they are not. "
                       "Keep it only if they asked for it: quote their words in \"asked\". Otherwise take it off the slides, and if you "
                       "think it helps, offer it as a question.")
    return out


def figure_problems(spec: dict, brief: str) -> list[str]:
    """Every figure on a slide is one the person gave, one from a named outside source, one they
    asked to have assumed, or one that was worked out and declared. Anything else was made up
    along the way, however reasonable it looks."""
    out = []
    given = known_numbers(brief)
    worked = {_first_figure(d.get("figure")) for d in derived(spec)}
    asked_rates = {_first_figure(d.get("figure")) for d in derived(spec) if _quoted_in(str(d.get("asked") or ""), brief)}
    for n, c in enumerate(spec.get("slides") or [], 1):
        if c.get("researched") or c.get("assumed") is True or (c.get("layout") or c.get("type")) in ("cover", "cover_split", "cover_hero"):
            continue
        marked = {num for a in (c.get("assumed") if isinstance(c.get("assumed"), list) else [])
                  for num, _, _ in figures(a.get("figure") if isinstance(a, dict) else a)}
        new, rates = {}, {}
        for text in slide_texts(c):
            found = figures(text)
            for num, unit, written in found:
                if _claims(num, unit) and num not in given | worked | marked:
                    new.setdefault(num, written)
            if RATE.search(text) and not RATE.search(brief):
                for num, _, written in found:
                    if num not in asked_rates:
                        rates.setdefault(num, text.strip()[:60])
        if new:
            shown = ", ".join(sorted(new.values(), key=lambda w: _val(_first_figure(w) or "0") or 0))
            out.append(f"slide {n}: shows {shown}, which the brief does not give and the spec does not declare. If you worked it out, list "
                       "it under \"derived\" with its \"working\" and what it \"assumes\", so the person sees it before the slides. If the "
                       "person gave it later, add their words to the brief file. If it comes from an outside source, set \"researched\": "
                       "true on the slide and name the source. If the person asked for an assumed figure, mark it \"assumed\". "
                       "If nobody asked for it, take it out.")
        if rates:
            out.append(f"slide {n}: states a rate or an average (\"{next(iter(rates.values()))}\") that the brief does not. It treats every "
                       "item as the same size. Take it out, or declare it under \"derived\" with the person's own words in \"asked\".")
    return out


# ----------------------------------------------------------- one period on one picture
PERIODS = (("last", r"\blast (?:year|quarter|month)\b|\bprevious (?:year|quarter)\b|\bprior year\b"),
           ("now", r"\bthis (?:year|quarter|month)\b|\bcurrent (?:year|quarter)\b|\bso far\b|\bto date\b|\bytd\b"),
           ("next", r"\bnext (?:year|quarter|month)\b|\bfollowing year\b|\bnext fy\b"))
FISCAL = re.compile(r"\bFY\s?'?(\d{2,4})(?:[-/]\d{2,4})?\b", re.I)
# Layouts whose shape is a run through time or a before and an after: there the periods are the axis.
TIME_LAYOUTS = {"from_to", "line_chart", "line_panels", "column_line", "maturity_stairs", "dumbbell", "chevron_flow", "roadmap", "timeline",
                "journey_map", "flow_focus", "cycle_loop", "stage_steps", "gantt", "grouped_column", "stacked_column", "time_matrix", "before_after",
                "before_now", "waterfall", "histogram", "bullet", "hub_cadence"}
SUMMARIES = {"scr_summary", "exec_summary", "one_page_case", "numbered_takeaways", "text_points"}


def periods_on(c: dict) -> list[str]:
    text = " ".join(slide_texts(c))
    seen = [name for name, pat in PERIODS if re.search(pat, text, re.I)]
    seen += sorted({"FY" + m[-2:] for m in FISCAL.findall(text)})
    return seen


def period_notes(c: dict, n: int) -> list[str]:
    """Figures of two periods on one picture read as one run: this year's result beside next
    year's target looks like progress towards it. One picture, one period, unless the
    comparison is the message, and then the slide says why."""
    kind = c.get("layout") or c.get("type")
    if kind in TIME_LAYOUTS | SUMMARIES | checks.NOT_CONTENT:
        return []
    seen = periods_on(c)
    if len(seen) < 2 or len({num for t in slide_texts(c) for num, unit, _ in figures(t)}) < 2:
        return []
    if len(str(c.get("compares_periods") or "").split()) >= 5:
        return []
    words = {"last": "last period", "now": "this period", "next": "next period"}
    return [f"slide {n} ({kind}): carries figures for {' and '.join(words.get(p, p) for p in seen)} in one picture. A reader takes them as "
            "one run, so a result and a later target look like parts of the same total. Give each period its own slide. If comparing "
            "the periods is the message, say why in \"compares_periods\" on the slide (a sentence), keep the periods visibly apart, "
            "and tell the person in the storyline."]


# ----------------------------------------------------------- measures that belong together
def _measures(item: dict) -> tuple[set[str], set[str], bool]:
    money, bare = set(), set()
    texts = strings(item, skip=STRUCT)
    for t in texts:
        for num, unit, written in figures(t):
            if "%" in written or "percent" in written.lower():
                continue   # a share is a third kind of measure, and is not paired here
            (money if unit else bare).add(num)
    return money, bare - money, any(PLACEHOLDER.search(t) for t in texts)


def paired_notes(c: dict, n: int) -> list[str]:
    """Where some items of a list give a count and a value ("25 cases, 15 Cr") and others only one,
    the reader cannot follow either measure through. Show both for every item, or ask."""
    if c.get("one_measure_ok") or c.get("researched") or c.get("layout") == "compare_rows":
        return []   # an outside source states what it states; unknown cells say so
    out = []
    for key, val in c.items():
        items = [it for it in val if isinstance(it, dict)] if isinstance(val, list) and key not in STRUCT else []
        if len(items) < 2:
            continue
        got = [(it, *_measures(it)) for it in items]
        both = [it for it, money, bare, _ in got if money and bare]
        half = [it for it, money, bare, open_ in got if bool(money) != bool(bare) and not open_]
        if both and half:
            name = lambda it: str(next((it.get(k) for k in ("label", "name", "head", "stage", "heading") if it.get(k)), "an item"))  # noqa: E731
            out.append(f"slide {n} ({c.get('layout') or c.get('type')}) {key}: {', '.join(name(it) for it in both[:2])} "
                       f"{'gives' if len(both) == 1 else 'give'} both a count and a value, and {', '.join(name(it) for it in half[:3])} "
                       f"{'gives' if len(half) == 1 else 'give'} only one. Measures of the same things travel together: show both for "
                       "every item. If the person did not give the other one, ask for it, or write [DATA NEEDED: ...] in its place. "
                       "If one measure is all this slide is about, drop the other everywhere or set \"one_measure_ok\": \"why\".")
    return out


# ----------------------------------------------------------- the reader
KNOWN_TERMS = set("""CEO CFO CIO COO CTO CMO CHRO CXO MD VP HR IT AI UK US USA EU UAE FY YTD KPI ROI OK ID PDF TV VAT GST USD INR EUR GBP
AM PM NA TBC TBD FAQ DATA NEEDED SOURCE XX II III IV""".split())
TERM = re.compile(r"(?<![A-Za-z\d&-])([A-Z][A-Z&]{1,4})s?(?![A-Za-z\d-])")
SMALL = {"of", "and", "the", "for", "to", "in", "on", "a", "an"}


def _spelled_out(term: str, text: str) -> bool:
    words = [w for w in re.findall(r"[A-Za-z]+", text) if w.lower() not in SMALL]
    letters = [w[0].upper() for w in words]
    k = len(term.replace("&", ""))
    want = list(term.replace("&", ""))
    return any(letters[i:i + k] == want for i in range(len(letters) - k + 1))


def reader_problems(spec: dict) -> list[str]:
    """Before anything is built, the deck names who reads it, the questions that reader will ask
    on seeing it, and the slide that answers each. A question with no slide is an open item the
    person hears about, not a surprise in the room."""
    if spec.get(SAMPLE):
        return []
    r = spec.get("reader")
    how = ('Add at the top of the spec: "reader": {"who": "<the audience, by role>", "asks": [{"q": "<a question they will ask>", '
           '"slide": <number>}, {"q": "...", "open": "<why the deck cannot answer it yet>"}], "knows": ["<short forms they use>"]}.')
    if not isinstance(r, dict) or not str(r.get("who") or "").strip():
        return [f"deck: no reader is named. Read the deck as the person it is for: what will they ask, doubt, or not understand? {how}"]
    out = []
    asks = [a for a in r.get("asks") or [] if isinstance(a, dict) and len(str(a.get("q") or "").split()) >= 4]
    total = len(spec.get("slides") or [])
    if len(asks) < 3:
        out.append(f"deck: \"reader\" needs at least three questions that {r['who']} will ask, each a full question. {how}")
    for a in asks:
        if a.get("slide") is None and len(str(a.get("open") or "").split()) < 3:
            out.append(f"deck: the reader's question \"{a['q'][:60]}\" names neither the slide that answers it nor, under \"open\", why "
                       "the deck cannot answer it yet.")
        elif a.get("slide") is not None and (not isinstance(a["slide"], int) or not 1 <= a["slide"] <= total):
            out.append(f"deck: the reader's question \"{a['q'][:60]}\" points to slide {a['slide']}, and the deck has {total} slides.")
    if len(asks) >= 3 and len({a.get("slide") for a in asks if a.get("slide")}) <= 1 and total > 3:
        out.append("deck: every reader question points to the same slide. Ask what they would want to know about each part of the deck.")
    return out


def term_notes(spec: dict, brief: str | None = None) -> list[str]:
    """A short form the reader has to decode stops them reading. Each one is spelled out once in
    the deck, or listed as one this reader uses."""
    if spec.get(SAMPLE):
        return []
    r = spec.get("reader") if isinstance(spec.get("reader"), dict) else {}
    knows = KNOWN_TERMS | {str(k).upper() for k in r.get("knows") or []}
    slides = spec.get("slides") or []
    deck = " ".join(s for c in slides for s in slide_texts(c))
    where: dict[str, int] = {}
    for n, c in enumerate(slides, 1):
        for text in slide_texts(c):
            for term in TERM.findall(PLACEHOLDER.sub(" ", text)):
                if term not in knows and not _spelled_out(term, deck) and not text.isupper():
                    where.setdefault(term, n)
    if not where:
        return []
    listed = ", ".join(f"{t} (slide {n})" for t, n in sorted(where.items(), key=lambda kv: kv[1]))
    return [f"deck: {listed} {'is' if len(where) == 1 else 'are'} never spelled out. Would {r.get('who') or 'the reader'} know "
            f"{'it' if len(where) == 1 else 'each one'} at a glance? Write the words in full where it first appears, or, if the reader "
            "uses the short form daily, list it under \"reader\": {\"knows\": [...]}."]


def handover_problems(spec: dict, has_brief: bool) -> list[str]:
    """What a deck made from a brief must carry before it is built: the brief itself and its reader."""
    if spec.get(SAMPLE):
        return []
    out = reader_problems(spec) + ask_choice_notes(spec) + short_deck_notes(spec)
    if not has_brief:
        out.append("deck: no brief file. Save the brief and every answer the person gave, word for word, as a text file beside the spec "
                   "and name it in \"brief_file\". The figures on the slides are checked against it. (Only a gallery or a sample of "
                   f"layouts, with no brief and no reader, sets \"{SAMPLE}\": true.)")
    return out


# ----------------------------------------------------------- stages in the order of the work
_FIRST_STAGE = re.compile(r"\b(ideas?|requirements?|planned|plan|backlog|not started|to do|discovery|identified|proposed|scoping|design)\b", re.I)
_LAST_STAGE = re.compile(r"\b(live|go-live|done|complete|completed|finished|closed|delivered|rolled out|in use|every \w+)\b", re.I)


def stage_order_notes(c: dict, n: int) -> list[str]:
    """Stages are read left to right as the order of the work. A list that opens on the finished state and
    ends on the first one has been turned round to put the good news first."""
    lid = c.get("layout")
    key, field = {"compare_rows": ("stages", None), "whole_and_part": ("parts", "label"), "chevron_flow": ("steps", "name"),
                  "stage_steps": ("steps", "name")}.get(lid, (None, None))
    items = c.get(key) if key else None
    if not isinstance(items, list):
        return []
    names = [str(x.get(field) or "") if field and isinstance(x, dict) else str(x) for x in items]
    if lid == "whole_and_part" and c.get("furthest") == "first":
        return []
    if len(names) >= 2 and _LAST_STAGE.search(names[0]) and _FIRST_STAGE.search(names[-1]) and not _FIRST_STAGE.search(names[0]):
        return [f"slide {n} ({lid}): the stages run from \"{names[0]}\" to \"{names[-1]}\", the finished state first. Write them in the "
                "order of the work, first stage on the left and the finished one last, so the picture reads as progress."
                + (" (\"furthest\": \"first\" keeps this order on purpose.)" if lid == "whole_and_part" else "")]
    return []


# ----------------------------------------------------------- a marked row says why it is marked
ROW_MARKS = ("compare_rows", "plain_table", "coverage_marks")



# ---- dates stand in their own column; a process card leads with its date or number ----
_DATE = re.compile(r"\b(\d{1,2}(?:st|nd|rd|th)?\s+(?:jan|feb|mar|apr|may|jun|jul|aug|sep|sept|oct|nov|dec)[a-z]*|(?:jan|feb|mar|apr|may|jun|jul|aug|sep|sept|oct|nov|dec)[a-z]*\s+\d{1,2}\b|"
                   r"\d{1,2}[/.]\d{1,2}[/.]\d{2,4}|\d{4}-\d{2}-\d{2})", re.I)
_DATE_HEAD = re.compile(r"\b(due|date|dates|by|deadline|when|go[- ]live)\b", re.I)
DATED_ROWS = {"progress_to_total": "items", "compare_rows": "rows", "plain_table": "rows", "rag_matrix": "rows", "coverage_marks": "groups"}


def date_column_notes(c: dict, n: int) -> list[str]:
    """Rows with due dates written inside their notes. A reader of a status slide asks "by when?" of every row, and
    looks for the answer in one place: a column of its own, with "No date set" where there is none."""
    lid = c.get("layout") or c.get("type")
    key = DATED_ROWS.get(lid)
    rows = [r for r in (c.get(key) or []) if isinstance(r, dict)] if key else []
    if len(rows) < 3 or c.get("dates_in_notes_ok"):
        return []
    heads = [str(h.get("head") or h.get("name") or "") if isinstance(h, dict) else str(h) for h in (c.get("columns") or c.get("measures") or [])]
    if any(_DATE_HEAD.search(h) for h in heads):
        return []
    hit = [r for r in rows if any(isinstance(v, str) and _DATE.search(v) for k, v in r.items() if k not in ("name", "label"))]
    if len(hit) < 2:
        return []
    how = ("add \"columns\": [\"Due\"] and give each item \"cells\": [\"<date>\"]; an item with no date is drawn as \"No date set\"" if lid == "progress_to_total"
           else "add a column headed \"Due\" and write \"No date set\" where there is none")
    return [f"slide {n} ({lid}): {len(hit)} of {len(rows)} rows carry a date inside a note or a cell of words. Give the dates a column of their own: {how}. "
            "The reader asks \"by when?\" of every row and should find the answer in one place. If the dates are not due dates, set \"dates_in_notes_ok\": \"<why>\" on the slide."]


def step_number_notes(c: dict, n: int) -> list[str]:
    """Some steps of a process with a date or key number and some without: the cards of those without stand empty at the top."""
    if c.get("layout") != "chevron_flow":
        return []
    steps = [s for s in (c.get("steps") or []) if isinstance(s, dict)]
    have = [s for s in steps if str(s.get("number") or "").strip()]
    if not have or len(have) == len(steps):
        return []
    missing = ", ".join(f"\"{s.get('name')}\"" for s in steps if s not in have)
    return [f"slide {n} (chevron_flow): {len(have)} of {len(steps)} steps have a date or key number; {missing} {'has' if len(steps) - len(have) == 1 else 'have'} none. "
            "Each card leads with that figure, so a card without one starts with an empty band. Give every step its date or number, or leave them all out."]


def mark_notes(c: dict, n: int) -> list[str]:
    """A band of colour across one row makes the reader ask why that row. The title alone does not always answer:
    the reason is written on the row, or the row is not marked."""
    lid = c.get("layout")
    if lid not in ROW_MARKS:
        return []
    marked = any(isinstance(g, dict) and g.get("highlight") for g in c.get("groups") or []) if lid == "coverage_marks" else bool(c.get("highlight"))
    if marked and len(str(c.get("highlight_reason") or "").strip()) < 3:
        return [f"slide {n} ({lid}): a row is highlighted and the slide does not say why. Write the reason in \"highlight_reason\", a few words "
                "drawn on the marked row (\"Decision needed today\", \"Furthest behind\"), or take the highlight off. Colour with no stated "
                "reason reads as decoration."]
    return []


# ----------------------------------------------------------- a like-for-like comparison
def compare_notes(c: dict, n: int) -> list[str]:
    """Rows are compared only on what every row states. A comparison starts from the question the
    reader asks of each row; every column answers it, and an unknown cell says so."""
    if c.get("layout") != "compare_rows":
        return []
    out = []
    cols = c.get("columns") or []
    if len(str(c.get("reader_asks") or "").split()) < 4:
        out.append(f"slide {n} (compare_rows) reader_asks: write the question the reader asks of every row (\"How far has each one got?\"). "
                   "The columns are the measures that answer it.")
    for i, row in enumerate(c.get("rows") or []):
        cells = row.get("cells") or []
        if len(cells) != len(cols):
            out.append(f"slide {n} (compare_rows) rows[{i}]: {len(cells)} cells for {len(cols)} columns. Every row states every measure.")
        elif any(not str(x).strip() or str(x).strip() in ("-", "–", "—", "n/a", "N/A") for x in cells):
            out.append(f"slide {n} (compare_rows) rows[{i}] ({row.get('name')}): a cell is empty. Say what is known: \"Not published\", "
                       "\"None yet\", or [DATA NEEDED: ...]. Never estimate a figure for someone else.")
        st = row.get("stage")
        if i == 0 and c.get("stages") and len(str(c.get("stage_basis") or "").split()) < 8:
            out.append(f"slide {n} (compare_rows) stage_basis: a stage is your reading, and the reader will doubt a score with no rule behind "
                       "it. Say in one line what published evidence puts a row at each stage. If you cannot, leave the stages out.")
        if c.get("stages") and (not isinstance(st, int) or isinstance(st, bool) or not 1 <= st <= len(c["stages"])):
            out.append(f"slide {n} (compare_rows) rows[{i}].stage: a number from 1 to {len(c['stages'])}, the stage this row has reached.")
    return out


# ----------------------------------------------------------- the text the person approves
def storyline(spec: dict, brief: str | None, names: dict[str, str]) -> str:
    """The storyline as the person should see it before anything is built: a few short lines a
    slide, and under them everything the author added that the person did not say."""
    lines = []
    if spec.get("structure"):
        lines.append(f"Structure: {str(spec['structure']).replace('_', ' ')}")
    if spec.get("governing_thought"):
        lines.append(f"In one sentence: {spec['governing_thought']}")
    r = spec.get("reader") if isinstance(spec.get("reader"), dict) else {}
    slides = spec.get("slides") or []
    lines.append("")
    for n, c in enumerate(slides, 1):
        kind = c.get("layout") or c.get("type")
        lines.append(f"{n}. {c.get('title', '')}  [{names.get(kind, kind)}]")
        worked = [d for d in derived(spec) if _on_slide(d, c)]
        for d in worked:
            lines.append(f"   Worked out by me: {d.get('figure')} = {d.get('working')}. Holds if: {d.get('assumes')}")
        a = c.get("assumed")
        if a is True:
            lines.append("   Assumed: every figure on this slide")
        elif isinstance(a, list) and a:
            lines.append("   Assumed: " + ", ".join(str(x.get("figure") if isinstance(x, dict) else x) for x in a))
        if c.get("compares_periods"):
            lines.append(f"   Two periods on one picture because: {c['compares_periods']}")
        for u in unconfirmed(c):
            lines.append(f"   Shown as not yet confirmed: {u.get('fact')} (to confirm with {u.get('confirm_with')})")
        if c.get("reader_asks"):
            lines.append(f"   Each row answers: {c['reader_asks']} Compared on: {', '.join(map(str, c.get('columns') or []))}")
        if isinstance(c.get("no_picture"), dict):
            lines.append(f"   Words in boxes because: {c['no_picture'].get('new_layout', '')}")
        opens = sorted({m for t in slide_texts(c) for m in PLACEHOLDER.findall(t)})
        if opens:
            lines.append("   Needed from you: " + "; ".join(dict.fromkeys((o.strip("[]").split(":", 1)[1].strip() if ":" in o else "") or "a value still open" for o in opens)))
    if r.get("who"):
        lines += ["", f"What {r['who']} will ask:"]
        for a in r.get("asks") or []:
            if isinstance(a, dict):
                lines.append(f"- {a.get('q')} " + (f"(slide {a['slide']})" if a.get("slide") else f"(not answered: {a.get('open')})"))
    if brief:
        guessed = sorted({m.group(2) for m in GUESS.finditer(brief)} | {m.group(1) for m in GUESS_AFTER.finditer(brief)}, key=lambda x: _val(x) or 0)
        if guessed:
            lines += ["", "You gave these as a guess; confirm before they are shown as fact: " + ", ".join(guessed)]
        deck_nums = {num for c in slides for t in slide_texts(c) for num, _, _ in figures(t)}
        body = "\n".join(ln for ln in brief.splitlines() if not ln.strip().startswith("#"))
        lost = sorted({num for num, unit, _ in figures(body) if _claims(num, unit)} - deck_nums, key=lambda x: _val(x) or 0)
        if lost:
            lines += ["", "Figures you gave that are on no slide: " + ", ".join(lost)]
    return "\n".join(lines)


def _on_slide(d: dict, c: dict) -> bool:
    """A worked-out figure is on a slide when a line states its number together with what it counts
    ("8 warehouses" is not "8 million")."""
    num = _first_figure(d.get("figure"))
    words = {w for w in stems(str(d.get("figure") or "")) if not w[0].isdigit()} - {"about", "around", "roughly", "nearly"}
    return any(num in {n for n, _, _ in figures(t)} and (not words or words & stems(t)) for t in slide_texts(c))


# ----------------------------------------------------------- an ask that asks for something
NO_CHOICE = re.compile(r"\b(?:one|which|any) of (?:the |these |our )?(?:two|three|four|\d|options|approaches|routes|ways)\b"
                       r"|\b(?:choose|decide|select|pick)\b[^.]{0,40}\b(?:between|among|which|whether)\b"
                       r"|\bdecide (?:on )?(?:the|an?) (?:approach|option|route|way forward|supplier|vendor)\b", re.I)
OPTION_LAYOUTS = {"who_serves_whom": "options", "option_cards": "options"}


def ask_choice_notes(spec: dict) -> list[str]:
    """"Approve one of three approaches" hands the work back to the reader. They will ask "which
    one do you recommend?", so the deck says it: one option marked as chosen, and an ask that
    names it. Where the person gave no pick, propose one and say that it is your proposal."""
    if spec.get("no_recommendation"):
        return []
    out = []
    slides = spec.get("slides") or []
    for n, c in enumerate(slides, 1):
        kind = c.get("layout") or c.get("type")
        opts = [o for o in c.get(OPTION_LAYOUTS.get(kind, "")) or [] if isinstance(o, dict)]
        if len(opts) >= 2 and not any(o.get("chosen") for o in opts):
            out.append(f"slide {n} ({kind}): {len(opts)} options and none is marked as chosen. The reader's first question is \"which one "
                       "do you recommend?\". Mark one (\"chosen\": true) and let the title say why it wins. If the person gave no "
                       "pick, propose one and tell them it is your proposal. Only when the person wants the options left open, set "
                       "\"no_recommendation\": \"<their reason>\" at the top of the spec.")
        if kind in ("next_steps", "decision_ask"):
            said = " ".join(str(c.get(k) or "") for k in ("title", "ask", "ask_detail", "decision"))
            hit = NO_CHOICE.search(said)
            if hit:
                out.append(f"slide {n} ({kind}): the ask says \"{hit.group(0)}\" and names no choice. An ask says exactly what is "
                           "approved: the option, its scope, and what it releases. Name the option you recommend.")
    return out


OPEN_TERMS = re.compile(r"\b(?:fees?|costs?|budget|price|firms?|vendors?|suppliers?|partners?)\b", re.I)
NOT_SET = re.compile(r"\bnot (?:yet )?(?:set|known|agreed|chosen|named|decided)\b|\bto be (?:set|agreed|chosen|named|decided)\b", re.I)
IN_PRINCIPLE = re.compile(r"\bin principle\b|\bsubject to\b|\bcome back\b|\breturn(?:ing)? (?:with|by|on)\b|\bprovided that\b", re.I)


def approvable_notes(c: dict, n: int) -> list[str]:
    """The reader can only say yes to what is stated. An ask to approve something whose cost or
    supplier the same slide calls open cannot be approved today."""
    if (c.get("layout") or c.get("type")) not in ("next_steps", "decision_ask"):
        return []
    said = " ".join(str(c.get(k) or "") for k in ("title", "ask", "ask_detail", "decision"))
    rest = " ".join(strings({k: v for k, v in c.items() if k not in ("title", "ask", "decision")}, skip=("layout", "type", "present", "source")))
    still_open = [m.group(0) for part in re.split(r"(?<=[.;])\s+|\n", rest) if OPEN_TERMS.search(part)
                  for m in list(NOT_SET.finditer(part)) + list(PLACEHOLDER.finditer(part))]
    actions = " ".join(str(a.get("action") or a.get("text") or "") for a in c.get("actions") or [] if isinstance(a, dict))
    if re.search(r"\b(?:bring|work out|get|confirm|agree)\b[^.]{0,30}" + OPEN_TERMS.pattern, actions, re.I):
        still_open.append("an action that still has to bring the cost or the supplier")
    if still_open and re.search(r"\bapprove\b|\bfund\b|\brelease\b|\bsign off\b", said, re.I) and not IN_PRINCIPLE.search(said):
        return [f"slide {n}: the ask is to approve something whose cost or supplier this slide still calls open ({still_open[0]}). Nobody "
                "can say yes to that today. Ask for what can be given now: agreement in principle to the recommended option, and the "
                "date you return with the cost and the names. Or get the missing part from the person first."]
    return []


def amount_drawn_notes(c: dict, n: int) -> list[str]:
    """When an amount and a count both exist, the reader is held to the amount. A picture sized by
    the count makes a large amount in few items look small."""
    if (c.get("layout") or c.get("type")) not in ("stream_flow", "funnel", "share_bars", "waffle", "rising_bars_ask"):
        return []
    for key, val in c.items():
        for it in val if isinstance(val, list) else []:
            if not isinstance(it, dict) or not isinstance(it.get("value"), (int, float)) or isinstance(it.get("value"), bool):
                continue
            money, bare, _ = _measures({k: v for k, v in it.items() if k != "value"})
            drawn = f"{it['value']:g}"
            if money and drawn in bare and drawn not in money:
                return [f"slide {n} ({c.get('layout')}) {key}: the picture is drawn to the count ({drawn}) while an amount is written beside "
                        f"it ({', '.join(sorted(money))}). Draw the amount and write the count: the reader is held to the amount, and a "
                        "large amount in few items looks small when sized by the count. whole_and_part draws a whole, the part kept and "
                        "its states by amount, with a state whose amount is not known drawn as not yet split."]
    return []


def short_deck_notes(spec: dict) -> list[str]:
    """In a short deck a summary slide says what the ask slide says, in rows of text. The first
    content slide's title carries the answer and the ask closes."""
    if spec.get(SAMPLE) or spec.get("summary_ok"):
        return []
    slides = spec.get("slides") or []
    content = [c for c in slides if (c.get("layout") or c.get("type")) not in checks.NOT_CONTENT]
    has_ask = any((c.get("layout") or c.get("type")) in ("next_steps", "decision_ask") for c in slides)
    for n, c in enumerate(slides, 1):
        if (c.get("layout") or c.get("type")) in ("scr_summary", "exec_summary", "one_page_case") and has_ask and len(content) <= 8:
            return [f"slide {n}: a text summary in a deck of {len(content)} content slides that also ends on an ask. The two say the same "
                    "thing, and the summary says it in rows of text. Leave it out: let the first content slide's title give the answer "
                    "and the closing slide the ask. A summary earns its place from nine content slides up, or when the person asks "
                    "for one (\"summary_ok\": \"<their words>\")."]
    return []


def few_more_notes(spec: dict, brief: str) -> list[str]:
    """"These two and a few more" asks for at least three more. A comparison answered with fewer
    rows than the person asked for is thinner than the brief."""
    if not re.search(r"\b(?:a few|some|several) (?:more|others?)\b|\band (?:a few |some )?others\b|\band more\b", brief, re.I):
        return []
    out = []
    for n, c in enumerate(spec.get("slides") or [], 1):
        rows = c.get("rows") or []
        if c.get("layout") == "compare_rows" and len(rows) < 5 and len(str(c.get("rows_found") or "").split()) < 6:
            out.append(f"slide {n} (compare_rows): {len(rows)} rows, and the brief asks for the ones it names \"and a few more\". That means "
                       "at least three beyond those named, the closest to the reader's own business first. Find them. If fewer have "
                       "published anything, say what you searched in \"rows_found\" and tell the person.")
    return out


def working_notes(c: dict, n: int) -> list[str]:
    """A working panel shows how a figure is reached. Rows that repeat one figure, or only restate
    the figure itself, show nothing."""
    if c.get("layout") != "big_number":
        return []
    rows = [r for r in c.get("working") or [] if isinstance(r, dict)]
    vals = [_first_figure(r.get("value")) for r in rows] + [_first_figure((c.get("result") or {}).get("value"))]
    vals = [v for v in vals if v]
    main = _first_figure(c.get("number"))
    if len(vals) != len(set(vals)) or (rows and all(v == main for v in vals)):
        return [f"slide {n} (big_number): the working repeats a figure ({', '.join(sorted(set(v for v in vals if vals.count(v) > 1)) or [main or ''])}). "
                "A working shows the steps from what is known to the figure; rows that restate it prove nothing. If the figure was "
                "given and not worked out, show what it means with a picture to scale (rising_bars_ask, whole_and_part, chart_callout)."]
    return []


def summary_title_notes(c: dict, n: int) -> list[str]:
    """A summary may cover every period in its rows; its title is one message and carries one."""
    if (c.get("layout") or c.get("type")) not in SUMMARIES:
        return []
    title = str(c.get("title") or "")
    marked = [num for num, unit, _ in figures(title) if _claims(num, unit)]
    if len(marked) >= 2 and re.search(r"\bnext (?:year|quarter)\b|\btarget\b|\bneeds?\b", " ".join(slide_texts(c)), re.I) \
            and re.search(r"\bdelivered\b|\bso far\b|\bto date\b|\bthis year\b|\bhas (?:saved|reached|achieved)\b", title, re.I) \
            and re.search(r"\bneeds?\b|\btarget\b|\bnext\b|\bmust\b", title, re.I) and not c.get("compares_periods"):
        return [f"slide {n} ({c.get('layout') or c.get('type')}): the title joins a result so far with a later target in one sentence. "
                "Lead with the answer or the ask; let the result and the target each have their own row or slide."]
    return []


AUTHOR_NOTE = re.compile(r"\b(?:in|from|by|per) the brief\b|\bthe brief (?:says|gives|names|asks)\b|\b(?:deck )?spec\b(?=[ .,;])|\bto be confirmed\b"
                         r"|\b(?:is|are) (?:our|my) draft\b|\bproject lead'?s? (?:estimate|reply)\b|\bis a sketch\b", re.I)


UNCONFIRMED_WORDS = re.compile(r"\bto be confirmed\b", re.I)


def unconfirmed(c: dict) -> list[dict]:
    return [u for u in (c.get("unconfirmed") or []) if isinstance(u, dict)]


def unconfirmed_notes(c: dict, n: int) -> list[str]:
    """A fact the person expects but has not had confirmed may be shown, said once and plainly: the
    slide writes "to be confirmed" beside it, and the spec records which fact and who confirms it.
    The record is what tells it apart from a note the author left for the person."""
    recs = unconfirmed(c)
    if not recs:
        return []
    out = []
    text = " ".join(strings(c, skip=("layout", "type", "present", "assumed", "claim_basis", "no_picture", "brief_points", "unconfirmed",
                                    "compares_periods", "one_measure_ok", "reader_asks", "proves")))
    for i, u in enumerate(recs):
        fact, who = str(u.get("fact") or ""), str(u.get("confirm_with") or "")
        if len(fact.split()) < 2 or len(who.split()) < 1:
            out.append(f"slide {n} unconfirmed[{i}]: needs \"fact\" (the words on the slide that are not yet confirmed) and \"confirm_with\" "
                       "(the person or team who can confirm it).")
        elif fact.lower() not in text.lower():
            out.append(f"slide {n} unconfirmed[{i}]: \"{fact}\" is not written on the slide. Quote the slide's own words.")
    if len(recs) > 2:
        out.append(f"slide {n}: {len(recs)} unconfirmed facts on one slide. A slide that rests on more than two is not ready to show; "
                   "confirm them first or take them off.")
    if not UNCONFIRMED_WORDS.search(text):
        out.append(f"slide {n}: it records an unconfirmed fact and does not say so. Write \"to be confirmed\" beside the fact, or in the "
                   "note line with who confirms it (\"Go-live date to be confirmed by the supplier\").")
    return out


def author_note_notes(c: dict, n: int) -> list[str]:
    """The reader never saw the brief or the spec. A line that says where the author got something
    ("as given in the brief", "our draft, to be confirmed") is a note to the person who asked for
    the deck; it goes in the covering message, and the slide carries only sources and definitions.
    "To be confirmed" is accepted on a slide that records the fact under "unconfirmed"."""
    if (c.get("layout") or c.get("type")) in ("cover", "cover_split", "cover_hero"):
        return []
    recorded = bool(unconfirmed(c))
    hits = [m.group(0) for t in strings(c, skip=("layout", "type", "present", "assumed", "claim_basis", "no_picture", "brief_points", "unconfirmed",
                                                  "compares_periods", "one_measure_ok", "reader_asks"))
            for m in AUTHOR_NOTE.finditer(PLACEHOLDER.sub(" ", t)) if not (recorded and UNCONFIRMED_WORDS.fullmatch(m.group(0)))]
    if not hits:
        return []
    more = (" If it is a fact the person expects and has not had confirmed, record it on the slide: \"unconfirmed\": [{\"fact\": \"<the "
            "words on the slide>\", \"confirm_with\": \"<who>\"}]; then \"to be confirmed\" may stay." if UNCONFIRMED_WORDS.search(hits[0]) else "")
    return [f"slide {n}: \"{hits[0]}\" is a note to the person who asked for the deck, and the reader has never seen the brief or the spec. "
            "Take it off the slide and put it in your message to the person. A footer carries the source and definitions only." + more]


def content_notes(c: dict, n: int) -> list[str]:
    return author_note_notes(c, n) + unconfirmed_notes(c, n) + approvable_notes(c, n) + amount_drawn_notes(c, n) + period_notes(c, n) + paired_notes(c, n) + mark_notes(c, n) + date_column_notes(c, n) + step_number_notes(c, n) + stage_order_notes(c, n) + compare_notes(c, n) + working_notes(c, n) + summary_title_notes(c, n)
