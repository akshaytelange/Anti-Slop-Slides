"""Spec-only decision checks. Never change the visual audit or slide output."""

import operator
import re
from decimal import Decimal, DecimalException, ROUND_HALF_UP

OPS = {">": operator.gt, ">=": operator.ge, "<": operator.lt, "<=": operator.le,
       "==": operator.eq}
MONTH = (r"(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|"
         r"Jul(?:y)?|Aug(?:ust)?|Sep(?:t(?:ember)?)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)")
DATE = re.compile(
    rf"\b(?:\d{{4}}-\d{{1,2}}-\d{{1,2}}|\d{{1,2}}/\d{{1,2}}/\d{{2,4}}|"
    rf"(?:\d{{1,2}} {MONTH}|{MONTH} \d{{1,2}})(?:,? \d{{4}})?)\b", re.I)
GAP = re.compile(r"\[DATA NEEDED|\[SOURCE NEEDED|^(?:TBD|unassigned|unscheduled)$", re.I)
NUMBER = r"[-+−]?\s*[$£€₹]?\s*[-−]?\d+(?:,\d{3})*(?:\.\d+)?%?"
APPROVE = re.compile(r"\bapprove\b(?!\s+(?:only if|if|once|when)\b)", re.I)


def issue(page, check, message):
    return dict(slide=page, severity="HIGH", check=check, message=message)


def normalize(text):
    return " ".join(str(text).casefold().split())


def contains(text, phrase):
    return bool(phrase and re.search(r"(?<!\w)" + re.escape(normalize(phrase)) + r"(?!\w)", normalize(text)))


def fields(obj):
    """Walk content values, excluding layout, navigation and private notes."""
    if isinstance(obj, list):
        for value in obj:
            yield from fields(value)
    elif isinstance(obj, dict):
        for key, value in sorted(obj.items()):
            if key not in {"type", "section", "source", "notes", "sticker", "id",
                            "width", "align", "highlight_row", "color", "decimals"}:
                if isinstance(value, (dict, list)):
                    yield from fields(value)
                elif value is not None:
                    yield key, str(value)
    elif obj is not None:
        yield "", str(obj)


def content(slide):
    return " ".join(value for _, value in fields(slide))


def action_and_repeat_checks(slides):
    seen = {}
    for page, slide in enumerate(slides, 1):
        signature = normalize(content(slide))
        if signature and signature in seen:
            yield issue(page, "Repeated slide", f"Content repeats slide {seen[signature]}.")
        seen.setdefault(signature, page)
        for i, action in enumerate(slide.get("actions", []), 1):
            for field, check in (("owner", "Missing owner"), ("due", "Missing deadline")):
                value = str(action.get(field) or "").strip()
                if not value or GAP.search(value):
                    label = "due date" if field == "due" else field
                    yield issue(page, check, f"Action {i} needs a confirmed {label}.")


def number(value):
    result = Decimal(str(value))
    if not result.is_finite():
        raise ValueError("Expected a finite number")
    return result


def recompute(metric):
    inputs = metric["inputs"]
    op = metric["op"]
    if op == "ratio":
        return number(inputs["numerator"]) / number(inputs["denominator"])
    if op == "sum":
        values = inputs["values"]
        if isinstance(values, list) and values:
            return sum(map(number, values))
    if op == "npv":
        rate = number(inputs["rate"])
        flows = inputs["cash_flows"]
        if rate > -1 and isinstance(flows, list) and len(flows) >= 2:
            return sum(number(v) / (1 + rate) ** t for t, v in enumerate(flows))
    raise ValueError("Check operation, rate and cash flow or value list")


def matches_display(token, expected):
    clean = re.sub(r"[\s,$£€₹]", "", token).replace("−", "-")
    if clean.endswith("%"):
        expected *= 100
        clean = clean[:-1]
    if not re.fullmatch(r"[-+]?\d+(?:\.\d+)?", clean):
        raise ValueError("Expected a displayed decimal")
    shown = number(clean)
    return shown == expected.quantize(Decimal(1).scaleb(shown.as_tuple().exponent), rounding=ROUND_HALF_UP)


def displays(slide, name):
    """Read named claims, including table rows and value-first fact pairs."""
    pattern = re.compile(r"(?<!\w)" + re.escape(name) +
                         rf"(?!\w)\s*(?:of|is|=|:|at)?\s*({NUMBER})", re.I)
    for _, text in fields(slide):
        yield from (m[1] for m in pattern.finditer(text))
    for row in slide.get("rows", []):
        if isinstance(row, list) and len(row) > 1 and normalize(row[0]) == normalize(name):
            match = re.match(NUMBER, str(row[1]))
            if match:
                yield match[0]
    for item in (slide.get("facts") or []) + (slide.get("bars") or []):
        if normalize(item.get("label")) == normalize(name):
            yield str(item["value"])
    if normalize(slide.get("metric_label")) == normalize(name):
        yield str(slide["metric"])


def commitments(spec, decision):
    allowed = {"owner": set(), "date": set()}
    metric = decision.get("metric")
    numeric_inputs = metric.get("inputs") if isinstance(metric, dict) else None
    for source in (decision, spec.get("inputs"), decision.get("inputs"), numeric_inputs):
        for key, bucket in (("owners", "owner"), ("dates", "date")):
            if isinstance(source, dict):
                values = source.get(key)
                if isinstance(values, list):
                    allowed[bucket].update(normalize(x) for x in values)
        for key, text in fields(source):
            if key == "owner":
                allowed["owner"].add(normalize(text))
            if key in ("due", "date"):
                allowed["date"].add(normalize(text))
            allowed["date"].update(normalize(x) for x in DATE.findall(text))
    for page, slide in enumerate(spec["slides"], 1):
        found = {"owner": set(), "date": set()}
        for key, text in fields(slide):
            if GAP.fullmatch(text) or text.startswith("[DATA NEEDED"):
                continue
            if key == "owner":
                found["owner"].add(text.strip())
            if key in ("due", "date"):
                found["date"].add(text.strip())
            found["date"].update(DATE.findall(text))
            found["owner"].update(re.findall(r"\bowner:\s*([^,.;|\n]+)", text, re.I))
        for row in slide.get("rows", []):
            if isinstance(row, list):
                for col, cell in zip(slide.get("columns", []), row):
                    label = col.get("label") if isinstance(col, dict) else col
                    if normalize(label) == "owner" and not GAP.search(str(cell)):
                        found["owner"].add(str(cell))
        for kind, values in found.items():
            for value in sorted(values):
                if value and normalize(value) not in allowed[kind]:
                    yield issue(page, "Unsupported " + kind, f"Confirm {kind} '{value}' or use [DATA NEEDED].")


def decision_checks(spec):
    slides = spec.get("slides", [])
    d = spec["decision"]
    if not isinstance(d, dict):
        yield issue(1, "Invalid decision", "Supply a decision object.")
        return
    for key in ("alternative", "breakpoint"):
        phrase = d.get(key)
        if not phrase or GAP.search(str(phrase)) or not any(contains(content(s), phrase) for s in slides):
            yield issue(1, "Missing " + key, f"Show the {key} on a slide ({phrase or '[DATA NEEDED]'}).")
    yield from commitments(spec, d)
    try:
        metric, test = d["metric"], d["test"]
        name = metric["name"].strip()
        if not name or not isinstance(d.get("recommendation"), str) or not d["recommendation"].strip():
            raise ValueError("Name the metric and recommendation")
        result = recompute(metric)
        passes = OPS[test["op"]](result, number(test["value"]))
        if not matches_display(str(metric["value"]), result):
            yield issue(1, "Decision value mismatch", f"{name} recomputes to {result:.8g}.")
    except (DecimalException, KeyError, TypeError, ValueError, AttributeError) as exc:
        yield issue(1, "Invalid decision", f"Cannot verify decision inputs or test ({exc}).")
        return

    required = {"exec_summary", "decision_ask"}
    for page, slide in enumerate(slides, 1):
        kind = slide.get("type")
        required.discard(kind)
        try:
            values = list(displays(slide, name))
            missing_ask = kind == "decision_ask" and not list(displays({"ask": slide.get("ask")}, name))
            if missing_ask or (kind == "exec_summary" and not values):
                yield issue(page, "Missing decisive number", f"Show {name} and its value in the {kind}.")
            for value in sorted(set(values)):
                if not matches_display(value, result):
                    yield issue(page, "Displayed value mismatch",
                                f"{name} shows {value}, but inputs give {result:.8g}.")
        except (DecimalException, ValueError, KeyError):
            yield issue(page, "Invalid display", f"Cannot read the displayed {name}.")
        claims = [slide.get("title", ""), slide.get("ask", "")]
        if page == 1:
            claims.append(d["recommendation"])
        if kind == "exec_summary":
            claims.extend(text for _, text in fields(slide.get("items", [])))
        if not passes and any(APPROVE.search(re.sub(r"\b(?:not|never|don't) approve\b", "", c, flags=re.I))
                              for c in claims if c):
            yield issue(page, "Approval fails test", f"Do not approve. {name} fails the stated test.")
    for kind in sorted(required):
        yield issue(1, "Missing decisive number", f"Add a {kind} with {name} and its value.")
