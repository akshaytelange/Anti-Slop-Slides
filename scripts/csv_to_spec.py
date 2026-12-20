"""One-step CSV -> Anti-Slop JSON deck spec profiler.

Reads any CSV table, computes ranks, totals, top-1 / top-2 concentration,
and drafts a consulting-grade JSON deck spec with native editable charts.

Usage:
    python csv_to_spec.py data.csv --out spec.json --title "Q2 Performance Review"
    python csv_to_spec.py data.csv --out spec.json --label Site --metric Excess --audience "Ops Leadership"
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path
from typing import Any


CURRENCY_SYMBOLS = ("$", "€", "£", "₹")


def detect_currency_symbol(raw_cells: list[str]) -> str:
    for sym in CURRENCY_SYMBOLS:
        if raw_cells and all(sym in v for v in raw_cells):
            return sym
    return ""


def parse_number(raw: str) -> float | None:
    s = (raw or "").strip().replace(",", "").replace("%", "")
    for sym in CURRENCY_SYMBOLS:
        s = s.replace(sym, "")
    s = s.strip()
    if not s:
        return None
    try:
        return float(s)
    except ValueError:
        return None


def fmt_num(val: float, is_pct: bool = False, is_currency: bool = False, currency_symbol: str = "$") -> str:
    if is_pct:
        return f"{val:.0f}%" if abs(val - round(val)) < 1e-6 else f"{val:.1f}%"
    prefix = currency_symbol if is_currency else ""
    if abs(val - round(val)) < 1e-6:
        return f"{prefix}{int(round(val)):,}"
    return f"{prefix}{val:,.1f}"


def fmt_cell(raw: str) -> str:
    """Table cell as a reader expects it: thousands separators, source decimals, % and currency kept."""
    v = parse_number(raw)
    if v is None or "%" in raw:
        return raw
    sym = next((c for c in CURRENCY_SYMBOLS if c in raw), "")
    core = raw.replace(",", "").replace(sym, "").strip()
    decimals = len(core.split(".")[-1]) if "." in core else 0
    return f"{'-' if v < 0 else ''}{sym}{abs(v):,.{decimals}f}"


def pluralize(word: str) -> str:
    w = word.strip()
    if not w:
        return "items"
    if w.endswith(("s", "x", "ch", "sh")):
        return w + "es"
    if w.endswith("y") and w[-2:-1] not in "aeiou":
        return w[:-1] + "ies"
    return w + "s"


def find_ratio_pair(rows: list[dict[str, str]], rate_col: str, cols: list[str]) -> tuple[str, str] | None:
    """Columns (numerator, denominator) whose ratio x 100 reproduces rate_col on every row.

    Lets the deck quote the weighted overall rate (sum of numerators / sum of denominators)
    instead of an unweighted mean of row rates.
    """
    for num in cols:
        for den in cols:
            if num == den or rate_col in (num, den):
                continue
            ok = True
            for r in rows:
                a, b, rate = parse_number(r.get(num, "")), parse_number(r.get(den, "")), parse_number(r.get(rate_col, ""))
                if a is None or not b or rate is None or abs(100.0 * a / b - rate) > 0.6:
                    ok = False
                    break
            if ok:
                return num, den
    return None


def humanize_col(name: str) -> str:
    """Turn snake_case CSV headers into plain readable English labels."""
    s = name.replace("_", " ").replace("-", " ").strip()
    s = " ".join(s.split())
    s = s.replace("Pct", "%").replace("pct", "%")
    return s


HIGH_IS_GOOD_KEYWORDS = ("on_time", "ontime", "sla", "retention", "nrr", "csat", "nps", "accuracy", "uptime", "yield", "completion", "pass_rate", "attainment")


def detect_direction(mcol: str, direction: str) -> str:
    if direction in ("high-is-good", "high-is-bad"):
        return direction
    low = mcol.lower()
    if any(k in low for k in HIGH_IS_GOOD_KEYWORDS):
        return "high-is-good"
    return "high-is-bad"


def detect_columns(headers: list[str], rows: list[dict[str, str]]) -> tuple[str, list[str]]:
    label_col = headers[0]
    numeric_cols: list[str] = []
    for h in headers:
        vals = [parse_number(r.get(h, "")) for r in rows]
        if vals and sum(v is not None for v in vals) >= max(1, int(len(vals) * 0.7)):
            numeric_cols.append(h)
        elif label_col == headers[0] and h != headers[0]:
            continue
    if label_col in numeric_cols and len(headers) > len(numeric_cols):
        for h in headers:
            if h not in numeric_cols:
                label_col = h
                break
    return label_col, [c for c in numeric_cols if c != label_col]


def build_spec_from_csv(
    csv_path: Path,
    deck_title: str,
    audience: str,
    period: str,
    label_col: str | None = None,
    metric_col: str | None = None,
    source_label: str | None = None,
    direction: str = "auto",
    target: float | None = None,
) -> dict[str, Any]:
    with csv_path.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        if not reader.fieldnames:
            raise ValueError("CSV has no header row.")
        headers = [h.strip() for h in reader.fieldnames if h]
        rows = [{k.strip(): (v or "").strip() for k, v in row.items() if k} for row in reader]

    if not rows:
        raise ValueError("CSV has no data rows.")

    auto_label, num_cols = detect_columns(headers, rows)
    lcol = label_col or auto_label
    if not num_cols:
        raise ValueError("No numeric metric columns detected in CSV.")
    mcol = metric_col or num_cols[-1]
    if mcol not in headers:
        raise ValueError(f"Metric column '{mcol}' not found. Available: {', '.join(headers)}")

    raw_metric_cells = [r.get(mcol, "") for r in rows if r.get(mcol, "").strip()]
    is_pct_metric = bool(raw_metric_cells) and all("%" in v for v in raw_metric_cells)
    currency_sym = detect_currency_symbol(raw_metric_cells)
    is_currency_metric = bool(currency_sym)
    m_label = humanize_col(mcol)
    m_lower = m_label.lower()
    l_label = humanize_col(lcol)
    l_plural = pluralize(l_label.lower())
    resolved_dir = detect_direction(mcol, direction)
    # Excel number_format (CSV stores 97.4 rather than 0.974, so use literal "%" suffix)
    if is_pct_metric:
        chart_num_fmt = '0.0"%"'
    elif is_currency_metric:
        chart_num_fmt = f'"{currency_sym}"#,##0'
    else:
        chart_num_fmt = '#,##0'

    # Sort rows descending by focal metric (highest first in chart & table)
    def sort_key(r: dict[str, str]) -> float:
        v = parse_number(r.get(mcol, ""))
        return v if v is not None else float("-inf")

    sorted_rows = sorted(rows, key=sort_key, reverse=True)
    metric_vals = [parse_number(r.get(mcol, "")) or 0.0 for r in sorted_rows]
    total_metric = sum(metric_vals)
    top1_name = sorted_rows[0][lcol]
    top1_val = metric_vals[0]
    top2_val = metric_vals[1] if len(metric_vals) > 1 else 0.0
    top2_name = sorted_rows[1][lcol] if len(sorted_rows) > 1 else ""
    bot1_name = sorted_rows[-1][lcol]
    bot1_val = metric_vals[-1]
    bot2_name = sorted_rows[-2][lcol] if len(sorted_rows) > 1 else ""
    top2_share = round(((top1_val + top2_val) / total_metric) * 100) if total_metric > 0 and not is_pct_metric else 0

    src = source_label or f"Source: {csv_path.name}  |  {period}"

    # Pick compact table columns (max 5 columns for clean consulting layout)
    display_cols = [lcol] + [c for c in num_cols if c != mcol][:3] + [mcol]
    table_columns = []
    for c in display_cols:
        table_columns.append({
            "label": humanize_col(c),
            "width": 2.15 if c == lcol else 0.95,
            "align": "left" if c == lcol else "right",
        })
    max_rows = 8 if len(sorted_rows) > 10 else 10
    shown_rows = sorted_rows[:max_rows]
    hidden_rows = sorted_rows[max_rows:]
    table_rows = [[r.get(c, "") if c == lcol else fmt_cell(r.get(c, "")) for c in display_cols] for r in shown_rows]
    if hidden_rows and not is_pct_metric:
        other_sum = sum(parse_number(r.get(mcol, "")) or 0.0 for r in hidden_rows)
        other_row = [f"Other ({len(hidden_rows)} {l_plural})"] + ["—" for _ in display_cols[1:-1]] + [fmt_num(other_sum, is_pct_metric, is_currency_metric, currency_sym)]
        table_rows.append(other_row)
    bars = [
        {"label": r.get(lcol, ""), "value": parse_number(r.get(mcol, "")) or 0.0, "value_label": fmt_num(parse_number(r.get(mcol, "")) or 0.0, is_pct_metric, is_currency_metric, currency_sym)}
        for r in shown_rows
    ]

    focus_name = bot1_name if resolved_dir == "high-is-good" else top1_name
    focus_val = bot1_val if resolved_dir == "high-is-good" else top1_val
    focus_second = bot2_name if resolved_dir == "high-is-good" else top2_name
    bar_highlight = focus_name if resolved_dir == "high-is-bad" else top1_name
    reconcile_note = (
        f"Top {len(bars)} of {len(sorted_rows)} {l_plural}; the other {len(hidden_rows)} are grouped as Other in the table."
        if hidden_rows
        else f"All {len(bars)} {l_plural}, largest first."
    )
    if not is_pct_metric and total_metric > 0:
        reconcile_note = f"{reconcile_note} Total across all {len(sorted_rows)}: {fmt_num(total_metric, is_pct_metric, is_currency_metric, currency_sym)}."
    if is_pct_metric and target is not None:
        reconcile_note = f"{reconcile_note} Line shows the {fmt_num(target, True)} target."

    slides: list[dict[str, Any]] = [
        {
            "type": "cover",
            "title": deck_title,
            "subtitle": f"{audience}  |  {period}",
        },
        {
            "type": "exec_summary",
            "title": (
                f"{top1_name} leads {m_lower} at {fmt_num(top1_val, is_pct_metric, is_currency_metric, currency_sym)} while {bot1_name} trails at {fmt_num(bot1_val, is_pct_metric, is_currency_metric, currency_sym)}"
                if is_pct_metric and resolved_dir == "high-is-good"
                else f"{top1_name} leads {m_lower} with {fmt_num(top1_val, is_pct_metric, is_currency_metric, currency_sym)} of {fmt_num(total_metric, is_pct_metric, is_currency_metric, currency_sym)} total"
            ),
            "items": [
                {
                    "headline": (
                        f"{top1_name} ranks highest at {fmt_num(top1_val, is_pct_metric, is_currency_metric, currency_sym)}; {bot1_name} is lowest at {fmt_num(bot1_val, is_pct_metric, is_currency_metric, currency_sym)}."
                        if resolved_dir == "high-is-good"
                        else f"{top1_name} ranks first with {fmt_num(top1_val, is_pct_metric, is_currency_metric, currency_sym)} in {m_lower}."
                    ),
                    "detail": (
                        f"Prioritize review on {bot1_name} to close the gap with {top1_name}."
                        if resolved_dir == "high-is-good"
                        else f"Focus initial review on {top1_name}, out of {fmt_num(total_metric, is_pct_metric, is_currency_metric, currency_sym)} across {len(sorted_rows)} {l_plural}."
                    ),
                },
                {
                    "headline": (
                        f"{top1_name} and {top2_name} together drive {top2_share}% of total {m_lower}."
                        if top2_name and not is_pct_metric
                        else f"{top2_name} ranks second at {fmt_num(top2_val, is_pct_metric, is_currency_metric, currency_sym)}."
                    ),
                    "detail": (f"{top1_name} and {top2_name} together: {fmt_num(top1_val + top2_val, is_pct_metric, is_currency_metric, currency_sym)}." if not is_pct_metric
                               else (f"Target: {fmt_num(target, True)}." if target is not None else f"Compare the lowest {l_plural} with your target.")),
                },
                {
                    "headline": f"Confirm drivers and owners for all {len(sorted_rows)} {l_plural}.",
                    "detail": "Fill in owner and target date fields on the final decision slide before presenting.",
                },
            ],
        },
        {
            "type": "chart_table",
            "native_chart": True,
            "number_format": chart_num_fmt,
            "title": (
                f"{top1_name} has the most {m_lower} at {fmt_num(top1_val, is_pct_metric, is_currency_metric, currency_sym)}, {round(top1_val / total_metric * 100)}% of the {fmt_num(total_metric, is_pct_metric, is_currency_metric, currency_sym)} total"
                if not is_pct_metric and total_metric > 0
                else f"{top1_name} ranks first in {m_lower} at {fmt_num(top1_val, is_pct_metric, is_currency_metric, currency_sym)}; {bot1_name} is lowest at {fmt_num(bot1_val, is_pct_metric, is_currency_metric, currency_sym)}"
            ),
            "chart_heading": f"{m_label} by {l_label.lower()}",
            "highlight": bar_highlight,
            "max_value": max(metric_vals) if metric_vals else 1,
            "bars": bars,
            "table_heading": f"{l_label} detail, sorted by {m_label.lower()}",
            "table_columns": table_columns,
            "table_rows": table_rows,
            "note": reconcile_note,
            **({"ref_line": {"value": target, "label": f"{fmt_num(target, True)} target"}} if is_pct_metric and target is not None else {}),
        },
    ]

    # Detect a complementary secondary metric (prefer % rate vs count/cost) for a rank-flip dual_ranked slide
    secondary_candidates = [c for c in num_cols if c != mcol]
    pct_candidates = [
        c for c in secondary_candidates
        if any("%" in (r.get(c, "")) for r in rows) or detect_direction(c, "auto") == "high-is-good"
    ]
    sec_col = pct_candidates[0] if pct_candidates else (secondary_candidates[0] if secondary_candidates else None)
    if sec_col and len(sorted_rows) >= 3:
        sec_raw = [r.get(sec_col, "") for r in rows if r.get(sec_col, "").strip()]
        sec_is_pct = bool(sec_raw) and all("%" in v for v in sec_raw)
        sec_is_cur = bool(sec_raw) and all("$" in v for v in sec_raw)
        sec_sorted = sorted(rows, key=lambda r: parse_number(r.get(sec_col, "")) or float("-inf"), reverse=True)
        sec_top1 = sec_sorted[0][lcol]
        if sec_top1 != top1_name:
            sec_vals = [parse_number(r.get(sec_col, "")) or 0.0 for r in sec_sorted]
            sec_lbl = humanize_col(sec_col)
            dual_n = min(6, len(sorted_rows))
            top_tag = f" (top {dual_n})" if dual_n < len(sorted_rows) else ""
            left_bars = [
                {"label": r.get(lcol, ""), "value": parse_number(r.get(mcol, "")) or 0.0, "value_label": fmt_num(parse_number(r.get(mcol, "")) or 0.0, is_pct_metric, is_currency_metric, currency_sym)}
                for r in sorted_rows[:dual_n]
            ]
            right_bars = [
                {"label": r.get(lcol, ""), "value": parse_number(r.get(sec_col, "")) or 0.0, "value_label": fmt_num(parse_number(r.get(sec_col, "")) or 0.0, sec_is_pct, sec_is_cur)}
                for r in sec_sorted[:dual_n]
            ]
            # When the rate is numerator / denominator, show the denominator (volume) on the left:
            # volume x rate explains the ranking, and the count chart is already on the previous slide.
            pair = find_ratio_pair(rows, sec_col, [c for c in num_cols if c != sec_col]) if sec_is_pct else None
            left_heading, left_hi, left_vals = f"{m_label}{top_tag}", top1_name, metric_vals
            left_note = f"{top1_name} has the most {m_lower}; {sec_top1} has the highest {sec_lbl.lower()}."
            dual_title = f"{top1_name} leads {m_lower}, while {sec_top1} leads {sec_lbl.lower()}"
            if pair and pair[1] != mcol:
                den_sorted = sorted(rows, key=lambda r: parse_number(r.get(pair[1], "")) or float("-inf"), reverse=True)
                den_lbl = humanize_col(pair[1])
                left_vals = [parse_number(r.get(pair[1], "")) or 0.0 for r in den_sorted]
                left_bars = [
                    {"label": r.get(lcol, ""), "value": parse_number(r.get(pair[1], "")) or 0.0, "value_label": fmt_num(parse_number(r.get(pair[1], "")) or 0.0)}
                    for r in den_sorted[:dual_n]
                ]
                den_top = den_sorted[0][lcol]
                left_heading, left_hi = f"{den_lbl}{top_tag}", den_top
                left_note = f"{den_top} has {fmt_num(left_vals[0])} {den_lbl.lower()}, {round(left_vals[0] / max(sum(left_vals), 1e-9) * 100)}% of the total."
                dual_title = (f"{den_top} has the most {den_lbl.lower()} ({fmt_num(left_vals[0])}) while {sec_top1} has the "
                              f"highest {sec_lbl.lower()} ({fmt_num(sec_vals[0], True)})")
            right: dict[str, Any] = {
                "heading": f"{sec_lbl}{top_tag}",
                "highlight": sec_top1,
                "max_value": max(sec_vals) * 1.08 if sec_vals else 1,
                "bars": right_bars,
            }
            # A rate's overall value is weighted by volume, never the mean of the row rates
            notes = []
            if pair:
                num_tot = sum(parse_number(r.get(pair[0], "")) or 0.0 for r in rows)
                den_tot = sum(parse_number(r.get(pair[1], "")) or 0.0 for r in rows)
                if den_tot:
                    notes.append(f"Overall {sec_lbl.lower()}: {100.0 * num_tot / den_tot:.1f}% ({fmt_num(num_tot)} of {fmt_num(den_tot)} {humanize_col(pair[1]).lower()}).")
            if sec_is_pct and target is not None:
                right["ref_line"] = {"value": target, "label": f"{fmt_num(target, True)} target"}
                notes.append(f"Line shows the {fmt_num(target, True)} target.")
            if notes:
                right["note"] = " ".join(notes)
            slides.append({
                "type": "dual_ranked",
                "title": dual_title,
                "left": {
                    "heading": left_heading,
                    "highlight": left_hi,
                    "max_value": max(left_vals) * 1.08 if left_vals else 1,
                    "bars": left_bars,
                    "note": left_note,
                },
                "right": right,
            })

    if not is_pct_metric and total_metric > 0 and top2_name:
        slides.append({
            "type": "hero_metric",
            "title": f"{top1_name} and {top2_name} hold {top2_share}% of total {m_lower}",
            "metric": f"{top2_share}%",
            "metric_label": f"{fmt_num(top1_val + top2_val, is_pct_metric, is_currency_metric, currency_sym)} of {fmt_num(total_metric, is_pct_metric, is_currency_metric, currency_sym)} total {m_lower} are at the top two {l_plural}.",
            "metric_note": f"{top1_name} {fmt_num(top1_val, is_pct_metric, is_currency_metric, currency_sym)}, {top2_name} {fmt_num(top2_val, is_pct_metric, is_currency_metric, currency_sym)}.",
            "metric_bar": {
                "heading": f"{m_label}, all {len(sorted_rows)} {l_plural}",
                "parts": [
                    {"label": top1_name, "value": top1_val, "value_label": fmt_num(top1_val, is_pct_metric, is_currency_metric, currency_sym)},
                    {"label": top2_name, "value": top2_val, "value_label": fmt_num(top2_val, is_pct_metric, is_currency_metric, currency_sym)},
                    {"label": f"Other {len(sorted_rows) - 2} {l_plural}", "value": max(total_metric - top1_val - top2_val, 0.0),
                     "value_label": fmt_num(max(total_metric - top1_val - top2_val, 0.0), is_pct_metric, is_currency_metric, currency_sym)},
                ],
                "highlight": [top1_name, top2_name],
            },
            "blocks": [
                {
                    "heading": f"Review {top1_name} first",
                    "body": f"{top1_name} alone represents {round((top1_val / total_metric) * 100)}% of total {m_lower}. Confirm root causes before scaling broadly.",
                },
                {
                    "heading": f"Track {top2_name} in parallel",
                    "body": f"{top2_name} accounts for {round((top2_val / total_metric) * 100)}% of total {m_lower}. Assign an owner and weekly checkpoint.",
                },
            ],
        })

    slides.append({
        "type": "decision_ask",
        "title": f"Confirm owners and target dates to improve {focus_name} first",
        "source": "Decision slide  |  Fill owner and deadline placeholders before presenting",
        "actions": [
            {
                "tag": "Action 1",
                "action": f"Review root causes and action plan for {focus_name} ({fmt_num(focus_val, is_pct_metric, is_currency_metric)} {m_lower}).",
                "owner": "[DATA NEEDED]",
                "due": "[DATA NEEDED]",
            },
            {
                "tag": "Action 2",
                "action": f"Validate follow-up targets for {focus_second or 'the remaining ' + l_plural} in the next ops review.",
                "owner": "[DATA NEEDED]",
                "due": "[DATA NEEDED]",
            },
        ],
        "ask": "Decision requested today: confirm owners and target dates for action 1.",
    })

    return {
        "theme": "neutral_slate",
        "default_source": src,
        "slides": slides,
    }


def _safe_console() -> None:
    """Never crash on a console that cannot show a character (e.g. Windows cp1252): replace it."""
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(errors="replace")


def main() -> None:
    _safe_console()
    parser = argparse.ArgumentParser(description="Profile a CSV into a consulting JSON deck spec.")
    parser.add_argument("csv", type=Path, help="Input CSV file path")
    parser.add_argument("--out", type=Path, required=True, help="Output JSON spec path")
    parser.add_argument("--title", type=str, default="Business Performance Review", help="Cover slide title")
    parser.add_argument("--audience", type=str, default="Leadership", help="Cover audience metadata")
    parser.add_argument("--period", type=str, default="Current Period", help="Reporting period metadata")
    parser.add_argument("--label", type=str, default=None, help="Override label/category column name")
    parser.add_argument("--metric", type=str, default=None, help="Override focal numeric metric column name")
    parser.add_argument("--source", type=str, default=None, help="Override footer source citation")
    parser.add_argument("--direction", choices=["auto", "high-is-bad", "high-is-good"], default="auto", help="Whether high metric values need fixing or represent best performance")
    parser.add_argument("--target", type=float, default=None, help="Target for the rate (%%) column, e.g. 5 for 5%%; drawn as a target line")
    args = parser.parse_args()

    spec = build_spec_from_csv(
        args.csv,
        deck_title=args.title,
        audience=args.audience,
        period=args.period,
        label_col=args.label,
        metric_col=args.metric,
        source_label=args.source,
        direction=args.direction,
        target=args.target,
    )
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(spec, indent=2), encoding="utf-8")
    print(f"Wrote {len(spec['slides'])}-slide spec -> {args.out}")


if __name__ == "__main__":
    main()
