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
    table_rows = [[r.get(c, "") for c in display_cols] for r in shown_rows]
    if hidden_rows and not is_pct_metric:
        other_sum = sum(parse_number(r.get(mcol, "")) or 0.0 for r in hidden_rows)
        other_row = [f"Other ({len(hidden_rows)} rows)"] + ["—" for _ in display_cols[1:-1]] + [fmt_num(other_sum, is_pct_metric, is_currency_metric, currency_sym)]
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
        f"Showing top {len(bars)} of {len(sorted_rows)} rows (remaining {len(hidden_rows)} summarized as Other)."
        if hidden_rows
        else f"Showing all {len(bars)} rows sorted descending by {m_label}."
    )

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
                        else f"Focus initial review on {top1_name} out of {fmt_num(total_metric, is_pct_metric, is_currency_metric, currency_sym)} total across {len(sorted_rows)} rows."
                    ),
                },
                {
                    "headline": (
                        f"{top1_name} and {top2_name} together drive {top2_share}% of total {m_lower}."
                        if top2_name and not is_pct_metric
                        else f"{top2_name} ranks second at {fmt_num(top2_val, is_pct_metric, is_currency_metric, currency_sym)}."
                    ),
                    "detail": f"Combined top two value: {fmt_num(top1_val + top2_val, is_pct_metric, is_currency_metric, currency_sym)}." if not is_pct_metric else "Compare lagging rows against your target SLA or benchmark.",
                },
                {
                    "headline": f"Confirm operational drivers and owners across all {len(sorted_rows)} rows.",
                    "detail": "Fill in owner and target date fields on the final decision slide before presenting.",
                },
            ],
        },
        {
            "type": "chart_table",
            "native_chart": True,
            "number_format": chart_num_fmt,
            "title": f"{top1_name} ranks first in {m_lower} ahead of {top2_name}" if top2_name else f"{top1_name} leads in {m_lower}",
            "chart_heading": f"{m_label} by {l_label} (editable chart)",
            "highlight": bar_highlight,
            "max_value": max(metric_vals) if metric_vals else 1,
            "bars": bars,
            "table_heading": f"{l_label} detail (sorted by {m_label})",
            "table_columns": table_columns,
            "table_rows": table_rows,
            "note": reconcile_note,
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
            sec_avg = sum(sec_vals) / len(sec_vals) if sec_vals else 0.0
            m_avg = sum(metric_vals) / len(metric_vals) if metric_vals else 0.0
            sec_lbl = humanize_col(sec_col)
            dual_n = min(6, len(sorted_rows))
            left_bars = [
                {"label": r.get(lcol, ""), "value": parse_number(r.get(mcol, "")) or 0.0, "value_label": fmt_num(parse_number(r.get(mcol, "")) or 0.0, is_pct_metric, is_currency_metric)}
                for r in sorted_rows[:dual_n]
            ]
            right_bars = [
                {"label": r.get(lcol, ""), "value": parse_number(r.get(sec_col, "")) or 0.0, "value_label": fmt_num(parse_number(r.get(sec_col, "")) or 0.0, sec_is_pct, sec_is_cur)}
                for r in sec_sorted[:dual_n]
            ]
            slides.append({
                "type": "dual_ranked",
                "title": f"{top1_name} leads {m_lower}, while {sec_top1} leads {sec_lbl.lower()}",
                "left": {
                    "heading": f"{m_label} (top {dual_n})",
                    "highlight": top1_name,
                    "max_value": max(metric_vals) * 1.08 if metric_vals else 1,
                    "bars": left_bars,
                    "ref_line": {"value": round(m_avg, 1), "label": f"Avg {fmt_num(m_avg, is_pct_metric, is_currency_metric)}"},
                    "note": f"Average across all {len(sorted_rows)} rows: {fmt_num(m_avg, is_pct_metric, is_currency_metric)}.",
                },
                "right": {
                    "heading": f"{sec_lbl} (top {dual_n})",
                    "highlight": sec_top1,
                    "max_value": max(sec_vals) * 1.08 if sec_vals else 1,
                    "bars": right_bars,
                    "ref_line": {"value": round(sec_avg, 1), "label": f"Avg {fmt_num(sec_avg, sec_is_pct, sec_is_cur)}"},
                    "note": f"Rank flip detected: {sec_top1} leads {sec_lbl.lower()} instead of {top1_name}.",
                },
            })

    if not is_pct_metric and total_metric > 0 and top2_name:
        slides.append({
            "type": "hero_metric",
            "title": f"Top two sites drive {top2_share}% of total {m_lower}",
            "metric": f"{top2_share}%",
            "metric_label": f"{fmt_num(top1_val + top2_val, is_pct_metric, is_currency_metric)} of {fmt_num(total_metric, is_pct_metric, is_currency_metric)} total {m_lower} sit in the top two rows.",
            "metric_note": f"{top1_name} ({fmt_num(top1_val, is_pct_metric, is_currency_metric)}) + {top2_name} ({fmt_num(top2_val, is_pct_metric, is_currency_metric)})",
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
                "action": f"Validate follow-up targets for {focus_second or 'remaining rows'} in the next ops review.",
                "owner": "[DATA NEEDED]",
                "due": "[DATA NEEDED]",
            },
        ],
        "ask": "Decision requested today: Confirm owners and target date for Action 1.",
    })

    return {
        "theme": "neutral_slate",
        "default_source": src,
        "slides": slides,
    }


def main() -> None:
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
    )
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(spec, indent=2), encoding="utf-8")
    print(f"Wrote {len(spec['slides'])}-slide spec -> {args.out}")


if __name__ == "__main__":
    main()
