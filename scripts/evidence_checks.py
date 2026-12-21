"""JSON-only evidence checks. No change to the PPTX audit."""

from datetime import date
from decimal import Decimal, DecimalException, ROUND_HALF_UP
import re

if __package__:
    from . import time_series
    from .decision_review import number, issue
else:
    import time_series
    from decision_review import number, issue


def month(value):
    d = date.fromisoformat(value + "-01")
    return 12 * d.year + d.month


def pair_window(c):
    a, b = c["periods"]
    start, end = map(month, a)
    other, finish = map(month, b)
    if start > end or other > finish or end - start != finish - other:
        raise ValueError("Compare matching elapsed windows")
    if c["kind"] == "yoy" and other - start != 12:
        raise ValueError("Year-over-year needs the same months one year apart")
    if c["kind"] == "period" and other <= end:
        raise ValueError("Prior and current windows overlap")


def check_claim(s, c):
    """Recompute from chart points or explicit inputs. Never infer numbers from free prose."""
    kind = c["kind"]
    if kind == "scope":
        required = c["terms"]
        if not isinstance(required, list) or not required:
            raise ValueError("Supply the required measure, cohort or cutoff terms")
        heading = " ".join(s["title"].casefold().split())
        for term in required:
            phrase = " ".join(term.casefold().split())
            if not phrase or not re.search(
                r"(?<!\w)" + re.escape(phrase) + r"(?!\w)", heading
            ):
                raise ValueError(f"Headline omits the required scope: {term}")
        return
    if kind in ("yoy", "period"):
        pair_window(c)
    if kind in ("yoy", "period", "change"):
        i, j = c["points"]
        if type(i) is not int or type(j) is not int or i < 0 or i >= j:
            raise ValueError("Use chronological point indices")
        row = next(r for r in s["series"] if r["name"] == c["series"])
        a, b = number(row["values"][i]), number(row["values"][j])
        if kind in ("period", "yoy") and s.get("period_months") is not None:
            if [s["period_months"][k] for k in (i, j)] != [p[1] for p in c["periods"]]:
                raise ValueError("Date windows disagree with plotted dates")
        first = time_series.forecast_index(s)
        if first is not None and j >= first and not c.get("projected"):
            raise ValueError("Claim includes a forecast. Mark it as projected.")
        if c.get("relative"):
            if a <= 0:
                raise ValueError("Relative change requires a positive base")
            value = (b - a) * 100 / a
        else:
            value = b - a
    elif kind == "rate":
        n, d = number(c["count"]), number(c["eligible"])
        if not 0 <= n <= d or d <= 0:
            raise ValueError("Define a positive eligible base containing the count")
        value = n * 100 / d
    elif kind == "bridge":
        if c["basis"] != "additive" or not c["flows"]:
            raise ValueError("Only reconcile additive flows on a common basis")
        value = number(c["opening"]) + sum(map(number, c["flows"]))
    elif kind == "threshold":
        ok = number(c["actual"]) >= number(c["minimum"])
        if c["met"] is not ok:
            raise ValueError(
                "Unrounded observation disagrees with threshold conclusion"
            )
        return
    else:
        raise ValueError("Unknown evidence check")
    shown = str(c["display"])
    token = re.escape(shown)
    visible = " ".join(
        str(s.get(k, "")) for k in ("title", "chart_heading", "note", "ask")
    )
    for block in s.get("commentary") or []:
        if isinstance(block, dict):
            visible += " " + " ".join(str(block.get(k, "")) for k in ("heading", "body"))
    if "phrase" in c:
        phrase = c["phrase"]
        if shown not in phrase or phrase.casefold() not in visible.casefold():
            raise ValueError(
                "The specified phrase must contain the figure and appear on this slide"
            )
        visible = phrase
    if not re.search(r"(?<![\d.,+\-−])" + token + r"(?!\d|[.,]\d)", visible):
        raise ValueError(
            f"Expected displayed figure {shown} in the title, heading, note, commentary or ask"
        )
    raw = shown.replace("−", "-").rstrip("%")
    target = number(raw)
    if (
        value.quantize(
            Decimal(1).scaleb(target.as_tuple().exponent), rounding=ROUND_HALF_UP
        )
        != target
    ):
        raise ValueError(f"Displayed {shown} disagrees with calculated {value}")


def transitions(spec):
    """Only contiguous frames with identical data and cumulative new labels qualify."""
    if spec.get("delivery") != "live":
        return set()
    slides = spec.get("slides", [])
    valid = set()
    for group in spec.get("reveal_groups", {}).values():
        pages = [i for i, s in enumerate(slides, 1) if s.get("id") in group]
        if len(pages) < 2 or [slides[i - 1].get("id") for i in pages] != group:
            continue
        for a, b in zip(pages, pages[1:]):
            first, last = slides[a - 1], slides[b - 1]
            if (
                b != a + 1
                or first.get("title") == last.get("title")
                or first.get("note") == last.get("note")
            ):
                continue
            if any(
                s.get("type") != "line_chart"
                or len(s.get("series", [])) != 1
                or s.get("direct_labels")
                or s.get("end_labels", True)
                for s in [first, last]
            ):
                continue
            if any(
                first.get(k) != last.get(k)
                for k in (
                    "categories",
                    "min_value",
                    "max_value",
                    "forecast_from",
                    "first_forecast",
                    "unit",
                    "show_scale",
                    "gridlines",
                    "chart_layout",
                    "commentary",
                )
            ):
                continue
            if ("chart_layout" in first or "commentary" in first) and any(
                first.get(k) != last.get(k)
                for k in ("lead", "footnote", "source", "chart_heading", "chart_subheading", "sticker", "tracker")
            ):
                continue
            u, v = first["series"][0], last["series"][0]
            if (
                u["name"] == v["name"]
                and u["values"] == v["values"]
                and set(u.get("label_points", [])) < set(v.get("label_points", []))
            ):
                valid.add((a, b))
    return valid


def checks(spec):
    slides = spec.get("slides", [])
    for page, s in enumerate(slides, 1):
        if s.get("type") in {"line_chart", "time_matrix", "line_panels"}:
            try:
                time_series.validate(s)
                dates = s.get("period_months")
                if dates is not None:
                    months = list(map(month, dates))
                    if len(months) != len(s["categories"]) or any(
                        b - a != 1 for a, b in zip(months, months[1:])
                    ):
                        raise ValueError(
                            "Provide one consecutive month per category, including gaps"
                        )
            except (ValueError, TypeError, AttributeError, KeyError) as exc:
                yield issue(page, "Time series", str(exc))
    if spec.get("delivery") == "live":
        for ids in spec.get("reveal_groups", {}).values():
            pages = [i for i, s in enumerate(slides, 1) if s.get("id") in ids]
            if (
                len(ids) < 2
                or len(pages) != len(ids)
                or any(pair not in transitions(spec) for pair in zip(pages, pages[1:]))
            ):
                yield issue(
                    1,
                    "Invalid reveal",
                    "Keep data and scale fixed, add new evidence, and advance the explanation",
                )
    evidence = spec.get("evidence_checks", [])
    if not isinstance(evidence, list):
        yield issue(1, "Evidence check", "Supply a list of evidence checks")
        return
    for c in evidence:
        if not isinstance(c, dict):
            yield issue(1, "Evidence check", "Expected a claim object")
            continue
        matches = [
            (i, s)
            for i, s in enumerate(slides, 1)
            if s.get("id") and s["id"] == c.get("slide")
        ]
        if len(matches) != 1:
            yield issue(
                1, "Claim reference", "Use a unique slide ID for each checked exhibit"
            )
            continue
        page, s = matches[0]
        try:
            check_claim(s, c)
        except (
            KeyError,
            IndexError,
            StopIteration,
            DecimalException,
            AttributeError,
            TypeError,
            ValueError,
        ) as exc:
            yield issue(
                page,
                "Evidence check",
                f"{c.get('kind','Unknown')} on {s['id']}: {str(exc) or 'check inputs'}",
            )
