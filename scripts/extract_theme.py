"""Extract palette & font from a real reference .pptx into themes.json.

Use this once you have an official corporate deck (e.g., your firm's sample deck)
so build_deck.py matches its exact font, dark ink, and primary accent color.

Usage:
    python extract_theme.py reference.pptx --name my_firm_official
"""

from __future__ import annotations

import argparse
import colorsys
import json
import sys
from collections import Counter
from pathlib import Path

from pptx import Presentation

SCRIPT_DIR = Path(__file__).resolve().parent
THEMES_PATH = SCRIPT_DIR.parent / "themes.json"


def rgb_to_hex(rgb) -> str:
    return f"#{rgb[0]:02X}{rgb[1]:02X}{rgb[2]:02X}"


def extract_theme(pptx_path: Path) -> dict[str, str]:
    prs = Presentation(str(pptx_path))
    fonts: Counter[str] = Counter()
    saturated: Counter[str] = Counter()
    darks: Counter[str] = Counter()

    for slide in prs.slides:
        for sh in slide.shapes:
            # Shapes fills
            try:
                if sh.fill.type is not None and int(sh.fill.type) == 1:
                    rgb = sh.fill.fore_color.rgb
                    if rgb is not None:
                        r, g, b = rgb[0] / 255.0, rgb[1] / 255.0, rgb[2] / 255.0
                        _, s, v = colorsys.rgb_to_hsv(r, g, b)
                        hx = rgb_to_hex(rgb)
                        if s >= 0.35 and v >= 0.25:
                            saturated[hx] += 1
                        elif v <= 0.30:
                            darks[hx] += 1
            except Exception:
                pass
            # Text fonts & ink colors
            if sh.has_text_frame:
                for p in sh.text_frame.paragraphs:
                    for r in p.runs:
                        if r.font.name:
                            fonts[r.font.name] += 1
                        try:
                            rgb = r.font.color.rgb
                            if rgb is not None:
                                rr, gg, bb = rgb[0] / 255.0, rgb[1] / 255.0, rgb[2] / 255.0
                                _, s, v = colorsys.rgb_to_hsv(rr, gg, bb)
                                if v <= 0.32 and s < 0.45:
                                    darks[rgb_to_hex(rgb)] += 1
                        except Exception:
                            pass

    font = fonts.most_common(1)[0][0] if fonts else "Calibri"
    accent = saturated.most_common(1)[0][0] if saturated else "#0F4C81"
    ink = darks.most_common(1)[0][0] if darks else "#1E293B"

    return {
        "label": f"Extracted from {pptx_path.name}",
        "font": font,
        "bg": "#FFFFFF",
        "ink": ink,
        "muted": "#595959",
        "rule": "#D4D4D8",
        "track": "#EDEDED",
        "bar_ctx": "#8E8E96",
        "bar_total": "#3F3F46",
        "accent": accent,
    }


def _safe_console() -> None:
    """Never crash on a console that cannot show a character (e.g. Windows cp1252): replace it."""
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(errors="replace")


def main() -> None:
    _safe_console()
    parser = argparse.ArgumentParser(description="Extract font & colors from a reference .pptx into themes.json.")
    parser.add_argument("pptx", type=Path, help="Reference .pptx file")
    parser.add_argument("--name", type=str, required=True, help="Theme key to save in themes.json")
    parser.add_argument("--dry-run", action="store_true", help="Print extracted JSON without editing themes.json")
    args = parser.parse_args()

    theme = extract_theme(args.pptx)
    print(json.dumps({args.name: theme}, indent=2))
    if not args.dry_run:
        themes = json.loads(THEMES_PATH.read_text(encoding="utf-8"))
        themes[args.name] = theme
        THEMES_PATH.write_text(json.dumps(themes, indent=2) + "\n", encoding="utf-8")
        print(f"Saved theme '{args.name}' -> {THEMES_PATH}")


if __name__ == "__main__":
    main()
