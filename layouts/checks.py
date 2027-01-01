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
# Words a spoken or dictated brief is full of and a slide never repeats, and unit words a slide
# abbreviates ("crore" in the brief, "Cr" on the slide). Neither says what a point is about.
STOP |= set("""around roughly approximately almost nearly maybe perhaps probably basically actually really simply quite rather pretty
initially currently presently already still yet now today later soon like kind sort etc okay well right please thanks just
something anything everything thing things stuff lot lots bit couple few several many much
want wants wanted need needs needed think thinks know knows mean means say says said tell tells told talk mention mentions
see look going gonna get gets got let lets put make makes made show shows shown showing give gives given include includes take takes
slide slides deck presentation page pages
crore crores lakh lakhs lac lacs million millions billion billions thousand thousands percent percentage rupee rupees inr usd dollars""".split())
SKIP_KEYS = ("layout", "type", "present", "assumed", "claim_basis", "no_picture", "section", "highlight", "highlight_from", "emphasis", "source", "brief_points", "proves", "arrangement", "component", "unconfirmed")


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
        # A numeric "value" is what a bar is drawn to; the figure the reader sees is written beside it.
        own = {k: str(v) for k, v in block.items() if isinstance(v, (str, int, float)) and not isinstance(v, bool) and k not in SKIP_KEYS
               and not (k == "value" and isinstance(v, (int, float)))}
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
        for text in strings(c, skip=("layout", "type", "present", "assumed", "claim_basis", "no_picture", "section", "highlight", "emphasis")):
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


# A sentence that speaks to whoever makes the deck, about the deck: feedback on an earlier version or an instruction
# on how to draw it. It has to be followed, but it is not content that a slide must carry.
TO_THE_MAKER = re.compile(r"\b(slides?(?: number)? \d+|this slide|that slide|version \d+|layouts?|templates?|"
                          r"colou?rs?|fonts?|bullet points?|the header|the title|look(?:s|ed|ing)? (?:better|good|natural|dry|boxy|plain)|please|can you|could you|"
                          r"i (?:want|wanted|like|liked|am liking|think|feel|had|would)|you (?:have|had|can|could|should|did)|make (?:it|sure|this|the)|"
                          r"remove the|redo|rework|feedbacks?)\b", re.I)


def to_the_maker(sentence: str) -> bool:
    return bool(TO_THE_MAKER.search(sentence))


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
            if len(stems(sent)) >= 3 and not to_the_maker(sent):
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
    deck_words = stems(" ".join(strings(slides, skip=("layout", "type", "assumed", "claim_basis", "no_picture", "highlight", "emphasis"))))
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
    deck_nums = set().union(*[numbers_in(s) for s in strings(slides, skip=("layout", "type", "claim_basis", "no_picture", "highlight", "emphasis"))] or [set()])
    body = "\n".join(LIST_ITEM.sub("", ln) for ln in brief.splitlines() if not ln.strip().startswith("#"))
    lost = sorted(numbers_in(body, words=False) - deck_nums, key=lambda x: float(x) if re.fullmatch(r"[\d.]+", x) else 0)
    advice = [f"brief: these figures of the brief are on no slide: {', '.join(lost)}. Check each one was left out on purpose."] if lost else []
    return problems, advice


def point_on_slides(point: str, slides: list[dict]) -> bool:
    """A brief point is covered by the slides it names only if they say something about it."""
    need = {w for w in stems(point) if not w[0].isdigit()}
    have = stems(" ".join(strings(slides, skip=("layout", "type", "assumed", "claim_basis", "no_picture", "highlight", "emphasis"))))
    return not need or bool(need & have)


# ----------------------------------------------------------- space left empty on a drawn slide
# The layouts measured after they are drawn: cards and charts of boxes whose size does not follow
# their content. Other layouts report their own empty areas as they draw.
SPACE_CHECKED = {"scr_summary", "option_cards", "strategy_house", "org_chart", "four_box"}


def _text_height(sh, px) -> float:
    """Rough height in px of the text a shape holds, as kit.est_lines counts it."""
    tf = sh.text_frame
    w = px(sh.width) - px(tf.margin_left or 0) - px(tf.margin_right or 0)
    total = 0.0
    for p in tf.paragraphs:
        txt = "".join(r.text for r in p.runs)
        if not txt.strip():
            continue
        size = max((r.font.size.pt for r in p.runs if r.font.size), default=12.5)
        bold = any(r.font.bold for r in p.runs)
        per_line = max(1.0, w * 0.75 / (size * (0.54 if bold else 0.50))) if tf.word_wrap is not False else 10 ** 6
        total += max(1, -(-len(txt) // int(per_line))) * size * 1.2 / 0.75
    return total


def space_notes(slide, px, body_y0: float, body_y1: float) -> list[str]:
    """What a drawn slide leaves blank: the lower part of the body, or the inside of its boxes.
    A box drawn to the foot of the slide with two lines at its top is as empty as a blank band,
    so the measure is where the words and marks are, not where the frames end."""
    from pptx.enum.text import MSO_ANCHOR
    items = []   # (x, y, w, h, top of what it shows, bottom of what it shows, is a frame)
    for sh in slide.shapes:
        if not sh.width or not sh.height:
            x, y, w, h = px(sh.left), px(sh.top), px(sh.width or 0), px(sh.height or 0)
            if body_y0 - 20 <= y < body_y1:
                items.append([x, y, w, h, y, y + h, False])   # a rule or a connector
            continue
        x, y, w, h = px(sh.left), px(sh.top), px(sh.width), px(sh.height)
        if not (body_y0 - 20 <= y < body_y1):
            continue
        top, bottom, frame = y, y + h, False
        if getattr(sh, "has_text_frame", False) and sh.has_text_frame and sh.text_frame.text.strip():
            th = min(h, _text_height(sh, px))
            anchor = sh.text_frame.vertical_anchor
            if anchor == MSO_ANCHOR.MIDDLE:
                top, bottom = y + (h - th) / 2, y + (h + th) / 2
            elif anchor == MSO_ANCHOR.BOTTOM:
                top = y + h - th
            else:
                bottom = y + th
            frame = h >= 160 and w >= 160 and th < h * 0.5   # a tall panel with a few words in it
        elif sh.shape_type == 1 and h >= 120 and w >= 120:   # an autoshape with no text: a frame if it holds others
            frame = True
        items.append([x, y, w, h, top, bottom, frame])
    inside = lambda a, b: a is not b and b[0] <= a[0] + a[2] / 2 <= b[0] + b[2] and b[1] - 1 <= a[1] + a[3] / 2 <= b[1] + b[3] + 1  # noqa: E731
    frames = [f for f in items if f[6] and any(inside(o, f) for o in items)]
    marks = [it for it in items if it not in frames or (it[6] and it[5] < it[1] + it[3])]   # a frame's own words count
    marks = [it for it in marks if not (it[6] and it[4] == it[1] and it[5] == it[1] + it[3])] or marks
    if not marks:
        return []
    out, body_h = [], body_y1 - body_y0
    lowest = max(it[5] for it in marks if not (it in frames and it[5] == it[1] + it[3]))
    hollow = []
    for f in frames:
        if f[3] < 200:
            continue
        spans = sorted((o[4], o[5]) for o in items if inside(o, f) and not (o[6] and o in frames and o[5] == o[1] + o[3]))
        if f[5] < f[1] + f[3]:
            spans = sorted(spans + [(f[4], f[5])])
        if not spans:
            continue
        gaps, at = [], f[1]
        for a, b in spans:
            gaps.append(a - at)
            at = max(at, b)
        gaps.append(f[1] + f[3] - at)
        gap = max(gaps)
        if gap >= 0.45 * f[3] and gap >= 140:
            hollow.append(gap / f[3])
    share = (body_y1 - lowest) / body_h
    tall = [f for f in frames if f[3] >= 200]
    if hollow and len(hollow) * 2 >= len(tall):   # one short card among full ones is how lists are; most of them empty is a fault
        out.append(f"{len(hollow)} of its boxes {'is' if len(hollow) == 1 else 'are'} about half empty (the widest blank band is {max(hollow):.0%} of the box). "
                   "Say more in them (`limits <layout>` prints what each field holds in both versions), or pick a layout that suits "
                   "this much content. Do not fill the space with lines that say nothing.")
    elif share >= 0.35:
        out.append(f"the lower {share:.0%} of the slide is empty. Give the slide the content the layout is drawn for, or pick a layout "
                   "that suits this much content. Do not fill the space with lines that say nothing.")
    return out


# ----------------------------------------------------------- lines that only fill space
FILL_KEYS = ("points", "details", "items", "team", "leaves", "effects", "pros", "cons")


def padding_notes(c: dict, n: int) -> list[str]:
    """The same line under every card ("Status today: to be confirmed") tells the reader nothing
    the first time and less each time after. It is there to fill boxes, and it is reported."""
    seen: dict[str, int] = {}
    for d in _dicts({k: v for k, v in c.items() if k not in ("present", "assumed")}):
        for key in FILL_KEYS:
            for line in d.get(key) or []:
                if isinstance(line, str) and len(line.split()) >= 3 and not line.lstrip().startswith("["):
                    seen[line.strip().casefold()] = seen.get(line.strip().casefold(), 0) + 1
    out = []
    for line, k in seen.items():
        if k >= 3 or (k == 2 and re.search(r"\b(to be confirmed|to be decided|to be defined|tbc|tbd|not yet known)\b", line)):
            out.append(f"slide {n} ({c.get('layout') or c.get('type')}): \"{line[:50]}\" is written {k} times. A line repeated in every box says "
                       "nothing and only fills space. Delete it, say it once in the lead or the note, or write [DATA NEEDED: ...] once.")
    return out


# ----------------------------------------------------------- a deck of words in boxes
# Layouts whose body is words in cards, lists or table cells, with no drawn shape of what they say.
TEXT_BOXES = {"scr_summary", "three_pillars", "numbered_takeaways", "text_points", "before_now", "one_page_case", "option_cards",
              "four_box", "plain_table", "pros_cons", "before_after", "strategy_house", "case_study", "quote_wall", "risk_pairs",
              "team", "stage_points", "exec_summary", "comparison_table"}
# Slides that are not content to be pictured: covers, dividers, the agenda and the closing ask.
NOT_CONTENT = {"cover", "cover_split", "cover_hero", "section_divider", "thank_you", "appendix_divider", "agenda", "next_steps", "decision_ask", "stage_statement"}

# What a message can show, and the layouts that draw it. `shapes` prints this; a slide is matched
# to a row before any layout is chosen, and a text box is what is left when no row applies.
SHAPES = [
    ("amounts, or a gap between amounts", "lengths and areas to scale",
     ["big_number", "chart_callout", "rising_bars_ask", "range_bars", "bullet", "dumbbell", "waterfall", "tornado", "kpi_dashboard", "ranked_bars_long", "progress_to_total"]),
    ("a share of a whole", "one whole cut into its parts",
     ["whole_and_part", "waffle", "share_bars", "marimekko", "stacked_column", "venn", "coverage_marks", "progress_to_total"]),
    ("a change between two states or over time", "the two states joined, or a line through time",
     ["from_to", "line_chart", "line_panels", "column_line", "maturity_stairs", "dumbbell"]),
    ("a flow that loses or splits amounts", "a band whose width is the amount",
     ["stream_flow", "funnel", "funnel_and_forecast", "flow_bands", "waterfall"]),
    ("steps in an order, or dates", "marks along a line, in order",
     ["chevron_flow", "roadmap", "gantt", "timeline", "journey_map", "flow_focus", "cycle_loop", "stage_steps"]),
    ("who does what, and when", "roles as rows across the stages",
     ["roles_along_flow", "swimlane", "raci", "hub_cadence"]),
    ("who serves, owns or reports to whom", "nodes and the links between them",
     ["org_chart", "hub_spoke", "who_serves_whom", "who_pays", "value_chain", "separate_or_joined"]),
    ("causes, or a breakdown into parts", "a tree or a chain",
     ["issue_tree", "driver_tree", "cause_chain", "pyramid"]),
    ("positions on one or two scales", "marks placed on the scale",
     ["matrix_2x2", "nine_box", "scatter_bubble", "heat_table", "harvey_matrix", "rag_matrix", "speed_control", "tile_map"]),
    ("the same measures for several items of one kind", "one row an item (company, project, vendor, department, risk), one column a measure, circles for the stage where there is one",
     ["compare_rows", "heat_table", "harvey_matrix", "range_bars", "dumbbell", "rag_matrix"]),
    ("a choice between two options", "one column an option, one row a measure, the better value of each pair in bold and the recommended option on a band",
     ["two_options", "dumbbell"]),
    ("evidence in someone's words or a picture", "the quote or the image itself, with the finding beside it",
     ["quote_evidence", "image_callouts", "stage_quote"]),
]
NO_PICTURE = "no_picture"


def box_slides(slides: list[dict]) -> list[tuple[int, dict]]:
    """Content slides drawn as words in boxes (the list of assumed figures and continuation pages are not counted)."""
    return [(n, c) for n, c in enumerate(slides, 1)
            if (c.get("layout") or c.get("type")) in TEXT_BOXES and str(c.get("part") or "1 of").startswith("1 of")
            and not (c.get("layout") == "plain_table" and (c.get("columns") or [])[1:2] == ["Assumed figure"])]


def no_picture_problems(slides: list[dict], known: set[str]) -> list[str]:
    """A text box is the last resort. Each one must record what its message shows, the picture
    layouts that were compared and why each fails, and the new drawing that was considered.
    Without that record the deck does not pass."""
    out, seen = [], {}
    how = ('Record it on the slide: "no_picture": {"shows": "<what the message shows>", "tried": [{"layout": "<picture layout>", '
           '"why_not": "<why it cannot carry this slide>"}, {...}], "new_layout": "<the drawing you considered and why it fails>"}. '
           "Run `build_layouts.py shapes` for the picture layouts by what a message shows.")
    for n, c in box_slides(slides):
        lid = c.get("layout") or c.get("type")
        rec = c.get(NO_PICTURE)
        if not isinstance(rec, dict):
            out.append(f"slide {n} ({lid}): words in boxes with no record of the pictures tried first. Work out what the message shows, "
                       f"compare at least two picture layouts, then consider drawing a new one; keep the boxes only if all of that fails. {how}")
            continue
        bad = []
        if len(str(rec.get("shows") or "").split()) < 4:
            bad.append('"shows" must say in a sentence what the message shows')
        tried = [t for t in rec.get("tried") or [] if isinstance(t, dict)]
        ids = {t.get("layout") for t in tried}
        wrong = sorted(str(i) for i in ids if i not in known or i in TEXT_BOXES or i in NOT_CONTENT)
        if wrong:
            bad.append(f'"tried" names {", ".join(wrong)}, which {"is" if len(wrong) == 1 else "are"} not a picture layout in the catalog')
        if len(ids - set(wrong)) < 2:
            bad.append('"tried" needs at least two different picture layouts')
        if any(len(str(t.get("why_not") or "").split()) < 5 for t in tried):
            bad.append('every "tried" entry needs its own "why_not" of a few words')
        if len({str(t.get("why_not")).strip().lower() for t in tried}) < len(tried):
            bad.append('the "why_not" lines repeat; each layout fails for its own reason')
        if len(str(rec.get("new_layout") or "").split()) < 8:
            bad.append('"new_layout" must describe the drawing you considered and why it fails')
        key = (str(rec.get("shows") or "").strip().lower(), str(rec.get("new_layout") or "").strip().lower())
        if not bad and key in seen:
            bad.append(f"the record is the same as slide {seen[key]}'s; each slide is judged on its own message")
        seen.setdefault(key, n)
        if bad:
            out.append(f"slide {n} ({lid}) no_picture: " + "; ".join(bad) + ".")
    return out


def boxes_notes(slides: list[dict], version: str) -> list[str]:
    """A deck where most slides are cards and tables of words reads as dry, however tidy each one
    is. Report it, and say what to ask of each slide before it is left as a card."""
    looks = [(n, c.get("layout") or c.get("type")) for n, c in enumerate(slides, 1)
             if (c.get("layout") or c.get("type")) not in NOT_CONTENT and str(c.get("part") or "1 of").startswith("1 of")
             and not (c.get("layout") == "plain_table" and (c.get("columns") or [])[1:2] == ["Assumed figure"])]
    boxes = [(n, look) for n, look in looks if look in TEXT_BOXES]
    if len(boxes) < 3 or len(boxes) * 2 <= len(looks):
        return []
    named = ", ".join(f"{n} ({look})" for n, look in boxes)
    return [f"deck, {version}: {len(boxes)} of {len(looks)} content slides are words in boxes: slides {named}. A deck of cards and tables "
            "reads as dry. Ask of each one what its content is: amounts (chart_callout, range_bars, waffle, big_number), a sequence "
            "(chevron_flow, roadmap, funnel), a structure (org_chart, hub_spoke, issue_tree) or positions on a scale (nine_box, "
            "heat_table, matrix_2x2), and draw that. Keep a card layout only where the content is a list of points and nothing else. "
            "If that is true of this deck, set \"words_in_boxes_ok\": \"<why>\" at the top of the spec."]


# ---- variety: a deck of one layout reads as one slide shown many times -----------------------
ROWS_AND_TABLES = {"compare_rows", "two_options", "plain_table", "comparison_table", "heat_table", "harvey_matrix", "rag_matrix", "raci", "table"}
IN_A_ROW = 3          # this many slides of one look in a row is a run
SHARE_OF_DECK = 1 / 3  # one look on more than this share of a deck of six or more content slides


def _look(c: dict) -> str | None:
    lid = c.get("layout") or c.get("type")
    if not lid or lid in NOT_CONTENT or not str(c.get("part") or "1 of").startswith("1 of"):
        return None
    if c.get("layout") == "plain_table" and (c.get("columns") or [])[1:2] == ["Assumed figure"]:
        return None
    return "rows and tables" if lid in ROWS_AND_TABLES else lid


SECTIONS_FROM = 12     # slides: from here a deck with an agenda of three or more parts marks where each part starts


def _kind(c: dict) -> str:
    return str(c.get("layout") or c.get("type") or "")


def _part_names(c: dict) -> list[str]:
    """The names a slide gives its own parts: column heads, or the heading of each item in a list."""
    out = [str(x) for x in c.get("columns") or [] if isinstance(x, str)]
    for v in c.values():
        if isinstance(v, list) and len(v) >= 3 and all(isinstance(x, list) and x and isinstance(x[0], str) for x in v):
            out += [x[0] for x in v]                      # table rows written as lists: the first cell names the row
        if isinstance(v, list) and v and all(isinstance(x, dict) for x in v):
            for x in v:
                name = next((x[k] for k in ("heading", "head", "name", "label", "title") if isinstance(x.get(k), str)), None)
                cells = x.get("cells")
                if not name and isinstance(cells, list) and cells and isinstance(cells[0], str):
                    name = cells[0]
                if name:
                    out.append(name)
    return out


def section_notes(spec: dict) -> list[str]:
    """A long deck tells its reader when one part ends and the next begins, and keeps the order it promised.
    The agenda is the promise: each later part opens on the agenda again with that part marked, and a slide
    that lists the same parts lists them in the agenda's order."""
    slides = [c for c in spec.get("slides") or [] if isinstance(c, dict)]
    first = next(((i, c) for i, c in enumerate(slides, 1) if _kind(c) == "agenda" and c.get("current") is None), None)
    if not first:
        return []
    at, agenda = first
    items = agenda.get("items") or [{"heading": x} for x in spec.get("sections") or []]
    names = [str(it.get("heading") or it.get("name") or "").strip() for it in items if isinstance(it, dict)]
    n, out = len(names), []
    marks = [(i, c.get("current")) for i, c in enumerate(slides, 1)
             if i > at and ((_kind(c) == "agenda" and c.get("current") is not None) or _kind(c) == "section_divider")]
    got = [cur for _, cur in marks]
    if n >= 3 and len(slides) >= SECTIONS_FROM and not spec.get("no_section_slides"):
        missing = [k for k in range(2, n + 1) if k not in got]
        if missing:
            which = ", ".join(f"{k} (\"{names[k - 1]}\")" for k in missing)
            out.append(f"the agenda on slide {at} names {n} parts and the deck has {len(slides)} slides, but no slide marks where part {which} "
                       "begins. Before each part, repeat the agenda with \"current\" set to that part's number, so the reader knows the "
                       "subject has changed. (\"no_section_slides\" with a reason waives this, for a deck read as one run.)")
    if any(not (isinstance(g, int) and 1 <= g <= max(n, 1)) for g in got if n):
        out.append(f"a section slide names a part that the agenda on slide {at} does not have: \"current\" runs from 1 to {n}.")
    elif got != sorted(got):
        out.append(f"the section slides come in the order {got}, and the agenda on slide {at} promises 1 to {n}. Move the parts into the "
                   "agenda's order, or reorder the agenda.")
    key = lambda s: "".join(ch for ch in str(s).casefold() if ch.isalnum())   # noqa: E731
    keys = [key(x) for x in names]
    for i, c in enumerate(slides, 1):
        if i <= at or _kind(c) in ("agenda", "section_divider"):
            continue
        seen = []
        for part in _part_names(c):
            k = key(part)
            hit = next((j for j, a in enumerate(keys) if len(a) >= 4 and len(k) >= 4 and (a == k or a in k or k in a)), None)
            if hit is not None and hit not in seen:
                seen.append(hit)
        if len(seen) >= 3 and seen != sorted(seen):
            out.append(f"slide {i} ({_kind(c)}) lists the deck's parts as " + ", ".join(f"\"{names[j]}\"" for j in seen)
                       + f", and the agenda on slide {at} has them in another order. Keep one order through the deck: the agenda's.")
    return out


def backup_notes(spec: dict) -> list[str]:
    """Backup slides stand behind one divider. A backup slide is any slide after the thank-you slide, and any slide
    marked "backup": true with everything after it. Without a divider the reader cannot tell where the talk ends,
    and the first backup page reads as one more slide of the story."""
    slides = [c for c in spec.get("slides") or [] if isinstance(c, dict)]
    kinds = [_kind(c) for c in slides]
    out = []
    thanks = next((i for i, k in enumerate(kinds) if k == "thank_you"), None)
    flagged = next((i for i, c in enumerate(slides) if c.get("backup") is True), None)
    starts = [i for i in (thanks + 1 if thanks is not None and thanks + 1 < len(slides) else None, flagged) if i is not None]
    dividers = [i for i, k in enumerate(kinds) if k == "appendix_divider"]
    if len(dividers) > 1:
        out.append(f"slides {', '.join(str(i + 1) for i in dividers)} are all appendix dividers. A deck has one, before its first backup slide.")
    if dividers and dividers[0] == len(slides) - 1:
        out.append(f"slide {dividers[0] + 1} (appendix_divider) is the last slide: nothing follows it. Remove it, or add the backup slides.")
    if not starts:
        return out
    first = min(starts)
    if kinds[first] != "appendix_divider" and not (first and kinds[first - 1] == "appendix_divider"):
        why = "follows the thank-you slide" if thanks is not None and first == thanks + 1 else "is marked as backup"
        out.append(f"slide {first + 1} ({kinds[first]}) {why}, and nothing tells the reader that the talk has ended and backup material "
                   f"begins. Put {{\"layout\": \"appendix_divider\", \"title\": \"Appendix\"}} before it.")
    return out


def variety_notes(spec: dict) -> list[str]:
    """The same look three times in a row, or on more than a third of the deck. Each slide may be
    right on its own; together the reader stops seeing them. Waived with "similar_slides_ok"."""
    if spec.get("similar_slides_ok") or spec.get("layout_sample"):
        return []
    looks = [(n, _look(c)) for n, c in enumerate(spec.get("slides") or [], 1)]
    looks = [(n, k) for n, k in looks if k]
    out, run = [], []
    how = ("Ask of each what its message shows (`build_layouts.py shapes`): one of them is usually a ranking, a share, a change or a "
           "sequence and has a drawing of its own; two that answer one question may be one slide, or one composed slide "
           "(`build_layouts.py components`). If the deck really is a set of like-for-like tables, say why in \"similar_slides_ok\" at the top of the spec.")
    for n, k in looks + [(0, None)]:
        if run and k == run[-1][1]:
            run.append((n, k))
            continue
        if len(run) >= IN_A_ROW:
            out.append(f"deck: slides {', '.join(str(a) for a, _ in run)} are {len(run)} in a row drawn as {run[0][1].replace('_', ' ')}. {how}")
        run = [(n, k)]
    if len(looks) >= 6 and not out:
        for k in dict.fromkeys(k for _, k in looks):
            mine = [n for n, kk in looks if kk == k]
            if len(mine) > 3 and len(mine) > len(looks) * SHARE_OF_DECK:
                out.append(f"deck: {len(mine)} of {len(looks)} content slides are drawn as {k.replace('_', ' ')} (slides {', '.join(map(str, mine))}). {how}")
    return out
