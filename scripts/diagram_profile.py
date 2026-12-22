#!/usr/bin/env python3
"""Write a diagram-design profile that matches a deck theme.

diagram-design (https://github.com/cathrynlavery/diagram-design) draws flowcharts,
architecture, sequence and other diagrams as HTML/SVG. This script turns one of
this skill's themes into a diagram-design profile so the diagram uses the deck's
background, ink, muted and accent colours and its font, and so the picture does
not show as a grey box on a white slide.

    python3 scripts/diagram_profile.py --theme neutral_slate \\
        --skill-dir ~/.claude/skills/diagram-design [--marker-dir .]

It reads the installed skill's references/style-guide.md (the profile format is
that file's full body with a metadata header), replaces the light-skin semantic
role values, the typography families and the font source, and writes
~/.diagram-design/profiles/<slug>.md. With --marker-dir it also writes the
project marker `.diagram-design` (one line, `profile: <slug>`), which lets the
skill skip its first-run style question.

Two deliberate departures from diagram-design's own skin rules, both because the
diagram sits on a slide rather than a web page:
- paper is the slide background (pure white in most themes), so the figure has
  no visible box; its rule "paper is warm-neutral" is for pages.
- every role uses the deck font, so labels match the slide; the serif title is
  never exported with the diagram anyway.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SLUG = re.compile(r"[a-z0-9][a-z0-9-]{0,63}")
HEADER = re.compile(r"\A<!-- diagram-design-profile\n.*?\n-->\n\n?", re.S)
TEXT_ROLES = ("ink", "muted", "soft", "link", "accent")


def _rgb(hex_: str) -> tuple[int, int, int]:
    h = hex_.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def contrast(fg: str, bg: str) -> float:
    def lum(c):
        ch = [v / 255 for v in _rgb(c)]
        ch = [v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4 for v in ch]
        return 0.2126 * ch[0] + 0.7152 * ch[1] + 0.0722 * ch[2]
    a, b = sorted((lum(fg), lum(bg)), reverse=True)
    return (a + 0.05) / (b + 0.05)


def roles_for(theme: dict) -> dict[str, str]:
    """diagram-design semantic roles (light skin) from a deck theme."""
    r, g, b = _rgb(theme["ink"])
    ar, ag, ab = _rgb(theme["accent"])
    return {
        "paper": theme["bg"],
        "paper-2": theme["track"],
        "ink": theme["ink"],
        "ink-strong": "#111111",
        "muted": theme["muted"],
        "soft": theme["muted"],
        "rule": f"rgba({r},{g},{b},0.12)",
        "rule-solid": theme["rule"],
        "accent": theme["accent"],
        "accent-tint": f"rgba({ar},{ag},{ab},0.08)",
        "link": theme.get("bar_total", theme["ink"]),
    }


def check_contrast(roles: dict[str, str]) -> list[str]:
    bad = []
    for role in TEXT_ROLES:
        ratio = contrast(roles[role], roles["paper"])
        if ratio < 4.5:
            bad.append(f"{role} {roles[role]} is {ratio:.2f}:1 on paper {roles['paper']}; diagram-design needs 4.5:1")
    return bad


def build_profile(style_guide: str, theme_name: str, theme: dict, today: str) -> tuple[str, str]:
    slug = "anti-slop-" + theme_name.replace("_", "-").lower()
    if not SLUG.fullmatch(slug):
        raise ValueError(f"Theme name gives an invalid profile slug: {slug!r}")
    body = HEADER.sub("", style_guide, count=1)
    roles = roles_for(theme)
    bad = check_contrast(roles)
    if bad:
        raise ValueError("; ".join(bad))

    def role_row(m: re.Match) -> str:
        cells = m.group(0).split("|")  # ['', ' `role` ', ' purpose ', ' light ', ' dark ', '']
        role = cells[1].strip().strip("`")
        cells[3] = f" `{roles[role]}` "
        return "|".join(cells)

    sec = re.search(r"### Semantic roles\n(.*?)\n(?=#)", body, re.S)
    if not sec:
        raise ValueError("style-guide.md has no '### Semantic roles' table; the skill version is not supported")
    table = re.sub(r"(?m)^\| `(" + "|".join(map(re.escape, roles)) + r")` \|.*\|$", role_row, sec.group(1))
    missing = [r for r in roles if f"| `{r}` |" not in table]
    if missing:
        raise ValueError(f"style-guide.md semantic roles table is missing: {', '.join(missing)}")
    body = body[:sec.start(1)] + table + body[sec.end(1):]

    typo = re.search(r"## Typography\n(.*?)\n(?=#)", body, re.S)
    if not typo:
        raise ValueError("style-guide.md has no '## Typography' table; the skill version is not supported")
    font = theme["font"]
    fonts = re.sub(r"(?m)^(\| `[a-z-]+` \| )([^|]+?)( \|)", lambda m: m.group(1) + (font + " *italic*" if "italic" in m.group(2) else font) + m.group(3),
                   typo.group(1))
    body = body[:typo.start(1)] + fonts + body[typo.end(1):]

    body, n = re.subn(r"(?m)^Font source: `\w+`$", "Font source: `system`", body)
    if n != 1:
        raise ValueError("style-guide.md has no single 'Font source:' line; the skill version is not supported")

    header = "\n".join([
        "<!-- diagram-design-profile",
        f"name: Anti-Slop Slides {theme.get('label', theme_name)}".replace("--", "-"),
        f"slug: {slug}",
        "source-url: none",
        f"created: {today}",
        f"updated: {today}",
        "notes: Matches the deck theme. Paper is the slide background so the figure shows no box; all roles use the deck font.",
        "-->",
        "",
    ])
    return slug, header + "\n" + body


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--theme", default="neutral_slate")
    ap.add_argument("--skill-dir", required=True, type=Path, help="installed diagram-design skill folder (holds references/style-guide.md)")
    ap.add_argument("--profiles-dir", type=Path, default=Path.home() / ".diagram-design" / "profiles")
    ap.add_argument("--marker-dir", type=Path, help="project folder to bind to the profile with a .diagram-design marker")
    args = ap.parse_args(argv)

    themes = json.loads((ROOT / "themes.json").read_text(encoding="utf-8"))
    if args.theme not in themes:
        ap.error(f"unknown theme {args.theme!r}; available: {', '.join(themes)}")
    guide = args.skill_dir.expanduser() / "references" / "style-guide.md"
    if not guide.is_file():
        ap.error(f"{guide} not found; point --skill-dir at the diagram-design skill folder")
    try:
        slug, text = build_profile(guide.read_text(encoding="utf-8"), args.theme, themes[args.theme], dt.date.today().isoformat())
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    out = args.profiles_dir.expanduser() / f"{slug}.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text, encoding="utf-8")
    print(f"profile: {out}")
    if args.marker_dir:
        marker = args.marker_dir / ".diagram-design"
        marker.write_text(f"profile: {slug}\n", encoding="utf-8")
        print(f"marker: {marker}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
