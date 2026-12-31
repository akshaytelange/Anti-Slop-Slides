"""Checks on what a deck says, run by `build_layouts.py check` and `coverage`.

They look for faults a clean-looking deck can still carry: a figure that lost its "over" or
"about", a chart that does not show the figure its title states, a closing ask whose "actions"
are the parts of one decision, and points, steps or figures of the brief that reached no slide.
They read wording, not truth, so each message names the slide and what to compare."""

from __future__ import annotations

import re

NUMBER_WORDS = {w: str(i) for i, w in enumerate("zero one two three four five six seven eight nine ten eleven twelve".split())}
NUM = r"\d[\d,]*(?:\.\d+)?"
# Words that set a bound. "About 1,280" beside a large "1,280" is a rounding the reader sees;
# "over 40%" beside a large "40%" is a different claim.
QUAL = (r"over|more than|at least|up to|under|less than|fewer than|above|below|at most|no more than|as many as|as much as")
QUALIFIED = re.compile(rf"\b({QUAL})\s+((?:[£$€₹]\s?)?{NUM}\s?%?)", re.I)
BARE = re.compile(rf"^\s*(?:[£$€₹]\s?)?({NUM})\s?(%?)")
SYMBOL = re.compile(r"^\s*(?:[<>~≥≤≈+]|c\.)")
DATE = re.compile(r"\b\d{1,2}(?:st|nd|rd|th)?\s+(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.?(?:\s+\d{4})?\b|"
                  r"\b(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.?\s+\d{4}\b|\b(?:19|20)\d\d\b", re.I)
STOP = set("""a an the is are was were be been of to in on for and or nor but what how who which why when do does did we it its this that
these those with by at as from our us you your they their them he she his her i not no yes so than then there here have has had will would
can could should may might must shall into out up down over under about after before between each every any all some one two more most less
per via also only just very own same other such if else while where whose whom am being both either neither once again further too
january february march april may june july august september october november december jan feb mar apr jun jul aug sep sept oct nov dec""".split())
SKIP_KEYS = ("layout", "type", "present", "assumed", "claim_basis", "section", "highlight", "highlight_from", "emphasis", "source", "brief_points")


def _num(tok: str) -> str:
    return tok.replace(",", "").rstrip(".")


def numbers_in(text: str, words: bool = True) -> set[str]:
    """The numbers a text states, with "nine" read as 9. Dates and years are not figures."""
    text = DATE.sub(" ", str(text))
    out = {_num(m) for m in re.findall(NUM, text)}
    if words:
        out |= {NUMBER_WORDS[w] for w in re.findall(r"[a-z]+", text.lower()) if w in NUMBER_WORDS and w not in ("one",)}
    return out


def strings(obj, skip=SKIP_KEYS) -> list[str]:
    if isinstance(obj, dict):
        return [s for k, v in obj.items() if k not in skip for s in strings(v, skip)]
    if isinstance(obj, list):
        return [s for v in obj for s in strings(v, skip)]
    if isinstance(obj, bool) or obj is None:
        return []
    return [str(obj)]


def stems(text: str) -> set[str]:
    """The words of a text that carry its subject: no small words, plural and tense endings off."""
    out = set()
    for w in re.findall(r"[a-z][a-z\-']+|\d[\d,.]*%?", str(text).lower()):
        if w in STOP or len(w) < 3:
            continue
        for end in ("ing", "ed", "es", "s"):
            if w.endswith(end) and len(w) - len(end) >= 4:
                w = w[: -len(end)]
                break
        out.add(w.rstrip(".,"))
    return out


# ----------------------------------------------------------- a figure that lost its qualifier
def _dicts(obj):
    if isinstance(obj, dict):
        yield obj
        for k, v in obj.items():
            if k not in ("present", "assumed"):
                yield from _dicts(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from _dicts(v)


def qualifier_notes(c: dict, n: int) -> list[str]:
    """"Over 40%" and "40%" are different claims. Where one block of a slide says the figure with
    its qualifier and shows it large without, the large figure is wrong."""
    out = []
    for block in _dicts({k: v for k, v in c.items() if k not in ("present", "assumed")}):
        own = {k: str(v) for k, v in block.items() if isinstance(v, (str, int, float)) and not isinstance(v, bool) and k not in SKIP_KEYS}
        said = {}
        for text in own.values():
            for q, fig in QUALIFIED.findall(text):
                said[(_num(BARE.match(fig).group(1)), "%" in fig)] = f"{q} {fig}".strip()
        for key, text in own.items():
            m = BARE.match(text)
            if not m or len(text.strip()) > 16 or SYMBOL.match(text) or QUALIFIED.search(text):
                continue
            hit = said.get((_num(m.group(1)), bool(m.group(2))))
            if hit:
                out.append(f"slide {n}: \"{key}\" shows \"{text.strip()}\", but the same block says \"{hit}\". The qualifier is part of the "
                           f"figure: write \"{hit[0].upper() + hit[1:]}\" (or a sign such as \">\" or \"~\"), or the slide states more than the source does.")
    return list(dict.fromkeys(out))


def brief_qualifier_notes(spec: dict, brief: str) -> list[str]:
    """A figure the brief gives only with a qualifier must not appear in the deck without one."""
    out = []
    only_qualified = {}
    for q, fig in QUALIFIED.findall(brief):
        only_qualified[(_num(BARE.match(fig).group(1)), "%" in fig)] = f"{q} {fig}"
    plain = re.sub(QUALIFIED, " ", brief)
    for m in re.finditer(rf"(?<![\w.])(?:[£$€₹]\s?)?({NUM})\s?(%?)", plain):
        only_qualified.pop((_num(m.group(1)), bool(m.group(2))), None)
    for n, c in enumerate(spec.get("slides") or [], 1):
        for text in strings(c, skip=("layout", "type", "present", "assumed", "claim_basis", "section", "highlight", "emphasis")):
            m = BARE.match(text)
            if not m or len(text.strip()) > 16 or SYMBOL.match(text) or QUALIFIED.search(text):
                continue
            hit = only_qualified.get((_num(m.group(1)), bool(m.group(2))))
            if hit:
                out.append(f"slide {n}: shows \"{text.strip()}\", and the brief says \"{hit}\". Keep the qualifier on the figure.")
    return list(dict.fromkeys(out))


# ----------------------------------------------------------- the picture proves the title
def _chart_numbers(c: dict) -> tuple[set[str], str] | None:
    """The numbers a reader can see on the exhibit of a bar chart slide, and what the chart is of."""
    if c.get("type") == "chart_table":
        bars = c.get("bars") or []
        vals = [b.get("value") for b in bars if isinstance(b.get("value"), (int, float))]
        seen = [strings(b) for b in bars] + [strings(c.get(k)) for k in ("table_rows", "callouts", "bracket", "ref_line", "max_value")]
        what = str(c.get("chart_heading") or "the bars")
    elif c.get("layout") == "chart_callout":
        vals = [v for v in c.get("values") or [] if isinstance(v, (int, float))]
        seen = [strings(c.get("categories")), strings(c.get("values"))]
        what = str(c.get("chart_heading") or c.get("unit") or "the bars")
    else:
        return None
    nums = set().union(*[numbers_in(" ".join(s), words=False) for s in seen] or [set()])
    if vals:
        nums |= {f"{sum(vals):g}", f"{len(vals)}"}
        nums |= {f"{a - b:g}" for a in vals for b in vals if a > b} | {f"{v:g}" for v in vals}
    return nums, what


def title_proof_notes(c: dict, n: int) -> list[str]:
    """The exhibit must show the figure the title states. A chart of another split, with the
    title's figure only in a side note or nowhere, does not prove the title."""
    got = _chart_numbers(c)
    title = str(c.get("title") or "")
    if got is None or not title:
        return []
    nums, what = got
    # The claim this looks for is a count of a total ("nine of 14", "9 of the 14"). Other title
    # figures are often worked out from the bars (a sum, a share, a gap) and are left to the reader.
    words = "|".join(NUMBER_WORDS)
    lost = []
    for part, _ in re.findall(rf"\b({NUM}|{words})\s+of\s+(?:the\s+|our\s+)?({NUM}|{words})\b", DATE.sub(" ", title), re.I):
        part = NUMBER_WORDS.get(part.lower(), _num(part))
        if part not in nums:
            lost.append(part)
    if not lost:
        return []
    return [f"slide {n} ({c.get('type') or c.get('layout')}): the title states {', '.join(lost)} of a total, and the chart ({what}) does not show "
            f"{'it' if len(lost) == 1 else 'them'}. A side note is not proof. Show what the title claims: make that figure the largest thing on "
            "the slide with its working beside it (big_number), or chart the split the title states. Or change the title to what this chart shows."]


# ----------------------------------------------------------- the closing ask
def ask_notes(c: dict, n: int, library_deck: bool) -> list[str]:
    out = []
    actions = [a for a in c.get("actions") or [] if isinstance(a, dict)]
    kind = c.get("type") or c.get("layout")
    if kind in ("decision_ask", "next_steps") and len(actions) >= 3:
        owners = {str(a.get("owner") or "").strip().lower() for a in actions}
        dues = {str(a.get("due") or "").strip().lower() for a in actions}
        if len(owners) == 1 and len(dues) == 1 and "" not in owners | dues and not any("needed" in x for x in owners | dues):
            out.append(f"slide {n} ({kind}): all {len(actions)} actions have the same owner and the same date, so they are the parts of one "
                       "decision, not actions. State the decision once (the \"ask\"), and list under it what happens after it is approved, "
                       "each action with its own owner and date ([DATA NEEDED: owner] where nobody is named yet).")
    if c.get("type") == "decision_ask" and library_deck and not c.get("criteria"):
        out.append(f"slide {n} (decision_ask): this is the plain table from the chart builder, in a deck drawn with the layout library. For an ask "
                   "with actions, owners and dates use the library's next_steps (the decision in a panel, the actions beside it); the figures "
                   "the decision rests on belong in its \"ask_detail\" or on the slide before. Keep decision_ask for an ask that rests on \"criteria\".")
    return out


# ----------------------------------------------------------- the brief against the deck
LIST_ITEM = re.compile(r"^\s*(?:[-*•]|\(?\d{1,2}[.)]|\(?[a-z]\))\s+")


def brief_items(brief: str) -> list[str]:
    """The brief cut into the points a reader would tick off: each list item and each sentence
    of running text. Headings and lines with nothing to cover are left out."""
    items = []
    for line in brief.splitlines():
        line = line.strip()
        if not line or line.startswith("#") or set(line) <= set("-=_* "):
            continue
        if len(re.findall(r"→|->|=>", line)) >= 2:   # a process written as arrows is compared step by step (chain_problems)
            continue
        line = LIST_ITEM.sub("", line)
        for sent in re.split(r"(?<=[.;!?])\s+(?=[A-Z(])", line):
            sent = sent.strip()
            if len(stems(sent)) >= 3:
                items.append(sent)
    return items


def chains(brief: str) -> list[list[str]]:
    """Processes the brief writes as steps joined by arrows: the name of each step, in order."""
    out = []
    for line in brief.splitlines():
        if len(re.findall(r"→|->|=>", line)) < 2:
            continue
        parts = re.split(r"\s*(?:→|->|=>)\s*", re.sub(r"\([^()]*\)", "", line))
        names = [re.split(r"[:.]\s", p.strip())[-1 if i == 0 else 0].strip(" .-*") for i, p in enumerate(parts)]
        names = [nm for nm in names if nm]
        if len(names) >= 3:
            out.append(names)
    return out


STEP_KEYS = ("steps", "phases", "stages", "chain", "points", "items", "rows", "lanes")


def chain_problems(spec: dict, brief: str) -> list[str]:
    """A process keeps every step the brief gives it. Merging two steps so the screen version fits
    takes the step out of the pre-read as well."""
    out = []
    slides = spec.get("slides") or []
    for names in chains(brief):
        want = [stems(nm) for nm in names]
        best = None
        for n, c in enumerate(slides, 1):
            for key in STEP_KEYS:
                steps = [st for st in c.get(key) or [] if isinstance(st, dict)]
                heads = [stems(" ".join(str(st.get(k) or "") for k in ("name", "label", "head", "heading", "phase", "stage", "cause"))) for st in steps]
                hit = sum(1 for wn in want if wn and any(wn & h for h in heads))
                if steps and hit * 2 >= len(want) and (best is None or hit > best[0]):
                    best = (hit, n, heads, [str(next((st.get(k) for k in ("name", "label", "head", "heading") if st.get(k)), "")) for st in steps])
        if best and len(best[2]) < len(names):
            merged = [nm for nm in best[3] if sum(1 for wn in want if wn & stems(nm)) >= 2]
            out.append(f"slide {best[1]}: the brief gives this process {len(names)} steps ({', '.join(names)}), and the slide shows {len(best[2])}"
                       + (f" (merged: {', '.join(merged)})" if merged else "") + ". The pre-read keeps every step. If the screen version is "
                       "too full, that is solved in the slide's \"present\" block or by a second slide, never by merging steps.")
    return out


def brief_text_problems(spec: dict, brief: str) -> tuple[list[str], list[str]]:
    """Read the brief itself, so coverage does not rest on the list the author chose to write.
    Returns (problems, advice): points of the brief whose words reach no slide, steps that were
    merged, qualifiers that were dropped; and figures of the brief that are on no slide."""
    slides = spec.get("slides") or []
    deck_words = stems(" ".join(strings(slides, skip=("layout", "type", "assumed", "claim_basis", "highlight", "emphasis"))))
    waived = [stems(w if isinstance(w, str) else w.get("point", "")) for w in spec.get("brief_not_on_slides") or []]
    problems = []
    for item in brief_items(brief):
        need = stems(item)
        words_only = {w for w in need if not w[0].isdigit()}
        if not words_only:
            continue
        share = len(words_only & deck_words) / len(words_only)
        if share >= 0.6 or any(len(need & w) >= 0.6 * min(len(need), len(w) or 1) for w in waived if w):
            continue
        missing = sorted(words_only - deck_words)[:6]
        problems.append(f"brief: \"{item[:110]}\" is on no slide (not found: {', '.join(missing)}). Put it on a slide, or, if it is an "
                        "instruction and not content, list it under \"brief_not_on_slides\" in the spec.")
    problems += chain_problems(spec, brief) + brief_qualifier_notes(spec, brief)
    deck_nums = set().union(*[numbers_in(s) for s in strings(slides, skip=("layout", "type", "claim_basis", "highlight", "emphasis"))] or [set()])
    body = "\n".join(LIST_ITEM.sub("", ln) for ln in brief.splitlines() if not ln.strip().startswith("#"))
    lost = sorted(numbers_in(body, words=False) - deck_nums, key=lambda x: float(x) if re.fullmatch(r"[\d.]+", x) else 0)
    advice = [f"brief: these figures of the brief are on no slide: {', '.join(lost)}. Check each one was left out on purpose."] if lost else []
    return problems, advice


def point_on_slides(point: str, slides: list[dict]) -> bool:
    """A brief point is covered by the slides it names only if they say something about it."""
    need = {w for w in stems(point) if not w[0].isdigit()}
    have = stems(" ".join(strings(slides, skip=("layout", "type", "assumed", "claim_basis", "highlight", "emphasis"))))
    return not need or bool(need & have)
