"""A small set of icons drawn from plain PowerPoint shapes.

They stay editable, take the theme's colours and need no licence. An icon is
allowed only where it helps the reader find a recurring actor or thing again
(a role, a team, a meeting, a system, a document, a site): always beside its
label, one size and one colour on a slide, at most MAX_ICONS a slide, and never
on bullets, numbers or charts. Off unless the spec asks for it, and only the
layouts in ICON_LAYOUTS take the field. `build_layouts.py check` enforces this.
"""
from __future__ import annotations

from pptx.enum.shapes import MSO_SHAPE

KINDS = {"person": "one named role", "people": "a group or a team", "gear": "a team that runs or builds things",
         "calendar": "a regular meeting", "document": "a document or a sign-off", "screen": "a system", "building": "a site, plant or office"}
MAX_ICONS = 5
# layout -> where its optional "icon" fields sit: (list field, ...)
ICON_LAYOUTS = {"roles_along_flow": ("lanes",), "hub_cadence": ("reports",), "summary_panel": ("points",)}


def draw(d, s, kind, x, y, size=40, col="ink", back="FFFFFF"):
    """Draw one icon in a square of `size` px at x, y. `back` is the colour behind it."""
    k = size / 40
    X = lambda v: x + v * k   # noqa: E731
    Y = lambda v: y + v * k   # noqa: E731
    if kind in ("person", "people"):
        for dx in ((0,) if kind == "person" else (-9, 9)):
            d.circle(s, X(20 + dx), Y(11), 7 * k, fill=col)
            d.box(s, X(8 + dx), Y(22), 24 * k, 16 * k, fill=col, shape=MSO_SHAPE.ROUND_2_SAME_RECTANGLE)
    elif kind == "gear":
        d.box(s, X(2), Y(2), 36 * k, 36 * k, fill=col, shape=MSO_SHAPE.GEAR_6)
        d.circle(s, X(20), Y(20), 6 * k, fill=back)
    elif kind == "calendar":
        d.box(s, X(2), Y(6), 36 * k, 32 * k, fill=back, line=col, radius=4, lw=1.5)
        d.box(s, X(2), Y(6), 36 * k, 10 * k, fill=col, radius=0)
        for i in range(6):
            d.circle(s, X(11 + (i % 3) * 9), Y(23 + (i // 3) * 8), 2 * k, fill=col)
    elif kind == "document":
        d.box(s, X(7), Y(2), 26 * k, 36 * k, fill=back, line=col, radius=2, lw=1.5)
        for i in range(3):
            d.box(s, X(12), Y(11 + i * 8), (16 if i < 2 else 10) * k, 2.5 * k, fill=col, radius=0)
    elif kind == "screen":
        d.box(s, X(2), Y(5), 36 * k, 24 * k, fill=back, line=col, radius=3, lw=1.5)
        d.box(s, X(17), Y(29), 6 * k, 5 * k, fill=col, radius=0)
        d.box(s, X(11), Y(34), 18 * k, 3 * k, fill=col, radius=0)
    elif kind == "building":
        d.box(s, X(6), Y(4), 28 * k, 34 * k, fill=col, radius=0)
        for i in range(6):
            d.box(s, X(11 + (i % 2) * 11), Y(9 + (i // 2) * 8), 7 * k, 5 * k, fill=back, radius=0)
    else:
        raise ValueError(f"unknown icon '{kind}'")


def icon_notes(c: dict, n: int) -> list[str]:
    """Problems with a slide's icons: an unknown kind, a layout that takes none, some rows with and some without, or too many."""
    lid = c.get("layout")
    out, count = [], 0
    for key, val in c.items():
        if not isinstance(val, list):
            continue
        with_icon = [v for v in val if isinstance(v, dict) and v.get("icon")]
        if not with_icon:
            continue
        if key not in ICON_LAYOUTS.get(lid, ()):
            out.append(f"slide {n} ({lid}) {key}: this layout draws no icons. Icons are for a recurring role, team, meeting or system the reader "
                       f"has to find again; the layouts that take them are {', '.join(sorted(ICON_LAYOUTS))}. Remove \"icon\".")
            continue
        for v in with_icon:
            if v["icon"] not in KINDS:
                out.append(f"slide {n} ({lid}) {key}: unknown icon \"{v['icon']}\". Use one of: {', '.join(KINDS)}.")
        if len(with_icon) != len([v for v in val if isinstance(v, dict)]):
            out.append(f"slide {n} ({lid}) {key}: {len(with_icon)} of {len(val)} have an icon. Give every one an icon or none, so the icon is a "
                       "key the reader can rely on and not decoration.")
        count += len(with_icon)
    if count > MAX_ICONS:
        out.append(f"slide {n} ({lid}): {count} icons, at most {MAX_ICONS} a slide.")
    return out


# ------------------------------------------------------------- the decision for every layout
# One test for every layout, old or new: does the slide name a few recurring actors or things
# (roles, teams, meetings, systems, sites) that the reader has to find again? If not, no icons.
# Every layout in the catalog is listed once. A new layout records its answer with decide().
WITH_ICONS = {
    "roles_along_flow": "each role is a row the reader looks up again and again; the meeting band carries a calendar",
    "hub_cadence": "each part of the team is named once and referred to in the reviews below",
    "summary_panel": "one icon a point, only when no point has a figure to lead with; every point or none",
}
WITHOUT_ICONS = {
    "The data is the picture; an icon would compete with the bars, marks or figure": [
        "big_number", "chart_callout", "column_line", "flow_bands", "heat_table", "histogram", "idea_grid", "kpi_dashboard", "marimekko",
        "range_bars", "scatter_bubble", "share_bars", "speed_control", "stream_flow", "tile_map", "tornado", "waffle", "whole_and_part",
        "rising_bars_ask", "funnel_and_forecast", "composed", "projects_by_stage", "number_journey", "coverage_marks", "progress_to_total", "ranked_bars_long", "from_to", "stage_number", "bullet", "chart_table", "diverging_bar", "driver_tree", "dual_ranked", "dumbbell",
        "grouped_column", "hero_metric", "line_chart", "line_panels", "stacked_column", "waterfall", "time_matrix"],
    "The shape of the diagram already carries the meaning (arrows, levels, a loop, a tree)": [
        "cause_chain", "chevron_flow", "cycle_loop", "flow_focus", "funnel", "hub_spoke", "issue_tree", "journey_map", "maturity_stairs",
        "pyramid", "roadmap", "gantt", "strategy_house", "value_chain", "venn", "stage_steps", "diagram", "timeline", "swimlane"],
    "Text points and summaries: an icon on each point is a decorated bullet": [
        "before_now", "numbered_takeaways", "one_page_case", "scr_summary", "text_points", "three_pillars", "stage_points",
        "stage_statement", "next_steps", "risk_pairs", "pros_cons", "option_cards", "agenda", "exec_summary", "decision_ask"],
    "Rows or cells of one kind: the same icon on every row tells the reader nothing": [
        "before_after", "compare_rows", "two_options", "four_box", "nine_box", "plain_table", "who_pays", "comparison_table", "harvey_matrix",
        "matrix_2x2", "raci", "rag_matrix"],
    "The parties are already drawn as marks, boxes or photos": [
        "who_serves_whom", "separate_or_joined", "org_chart", "team"],
    "The quote, photo or screenshot is the picture": [
        "case_study", "image_callouts", "quote_evidence", "quote_wall", "stage_quote"],
    "Covers and dividers: an icon there is decoration": [
        "cover_hero", "cover_split", "section_divider", "thank_you", "appendix_divider"],
}
_DECIDED: dict[str, str] = {}


def decide(layout_id: str, answer: str):
    """Record the icon decision for a new layout: "none: <reason>" or "yes: <what the icon stands for>".
    Call it in the layout's module, next to the @layout entry."""
    if not answer.lower().startswith(("none:", "yes:")) or len(answer.split()) < 4:
        raise ValueError(f"icons.decide('{layout_id}', ...): write \"none: <reason>\" or \"yes: <what the icon stands for>\".")
    _DECIDED[layout_id] = answer


def decision(layout_id: str) -> str | None:
    if layout_id in WITH_ICONS:
        return "yes: " + WITH_ICONS[layout_id]
    for why, ids in WITHOUT_ICONS.items():
        if layout_id in ids:
            return "none: " + why
    return _DECIDED.get(layout_id)


def undecided_notes(slides: list[dict]) -> list[str]:
    out = []
    for lid in dict.fromkeys(s.get("layout") for s in slides if s.get("layout")):
        if decision(lid) is None:
            out.append(f"layout '{lid}' has no icon decision. Ask of it what is asked of every layout: does the slide name a few recurring actors or "
                       f"things the reader has to find again? Then add icons.decide(\"{lid}\", \"none: <reason>\") or \"yes: ...\" to its module.")
    return out


def decisions_text(ids: list[str]) -> str:
    lines = ["Icons: " + ", ".join(sorted(WITH_ICONS)) + ".", "", f"Kinds: {', '.join(KINDS)}. At most {MAX_ICONS} a slide.", ""]
    for lid, why in WITH_ICONS.items():
        lines.append(f"  with icons   {lid}: {why}")
    for why, group in WITHOUT_ICONS.items():
        lines += ["", f"No icons. {why} ({len(group)}):", "  " + ", ".join(sorted(group))]
    rest = [i for i in ids if decision(i) is None]
    extra = [f"  {i}: {_DECIDED[i]}" for i in ids if i in _DECIDED]
    if extra:
        lines += ["", "Added layouts:"] + extra
    if rest:
        lines += ["", "NOT DECIDED: " + ", ".join(rest)]
    return "\n".join(lines)
