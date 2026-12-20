"""Safe, non-destructive PPTX sanitizer for removing common AI visual slop.

What it cleans:
- Strips drop shadows (outerShdw / innerShdw) from every shape across all slides.
- Optional --font <name>: normalizes all text runs to one typeface.
- Optional --remove-edge-strips: removes narrow full-height bars on slide edges.

Always writes to a new output file (never overwrites the input unless identical).

Usage:
    python fix_deck.py input.pptx --out cleaned.pptx
    python fix_deck.py input.pptx --out cleaned.pptx --font Calibri --remove-edge-strips
"""

from __future__ import annotations

import argparse
from zipfile import BadZipFile

from lxml.etree import XMLSyntaxError
from pptx.exc import PackageNotFoundError
import sys
from pathlib import Path

from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE, MSO_SHAPE_TYPE
from pptx.oxml.ns import qn
from pptx.oxml.xmlchemy import OxmlElement

A_NS = "http://schemas.openxmlformats.org/drawingml/2006/main"


def strip_shadows_from_element(el) -> int:
    removed = 0
    for tag in (f"{{{A_NS}}}outerShdw", f"{{{A_NS}}}innerShdw"):
        for node in list(el.iter(tag)):
            parent = node.getparent()
            if parent is not None:
                parent.remove(node)
                removed += 1
    style = el.find(qn("p:style"))
    if style is not None:
        eff_ref = style.find(qn("a:effectRef"))
        if eff_ref is not None and eff_ref.get("idx") not in (None, "0"):
            eff_ref.set("idx", "0")
            removed += 1
    spPr = el.find(qn("p:spPr"))
    if spPr is not None and spPr.find(qn("a:effectLst")) is None:
        spPr.append(OxmlElement("a:effectLst"))
    return removed


def is_edge_strip(shape, slide_w_in: float, slide_h_in: float) -> bool:
    # Geometry alone also matches labels, pictures, arrows and navigation controls.
    if (shape.shape_type != MSO_SHAPE_TYPE.AUTO_SHAPE
            or shape.auto_shape_type != MSO_SHAPE.RECTANGLE
            or shape.text.strip() or shape._element.xpath(".//a:hlinkClick | .//a:hlinkHover")):
        return False
    # Count theme-styled fills too: inserted autoshapes have no explicit fill
    # but still paint the theme accent via p:style/a:fillRef.
    try:
        ftype = shape.fill.type
    except Exception:
        return False
    if ftype is not None:
        filled = int(ftype) in (1, 2, 3, 4, 6)
    else:
        spPr = shape._element.find(qn("p:spPr"))
        no_fill = spPr is not None and spPr.find(qn("a:noFill")) is not None
        fill_ref = shape._element.find(qn("p:style") + "/" + qn("a:fillRef"))
        filled = (not no_fill) and fill_ref is not None and fill_ref.get("idx", "0") != "0"
    if not filled:
        return False
    left = (shape.left or 0) / 914400.0
    w = (shape.width or 0) / 914400.0
    h = (shape.height or 0) / 914400.0
    right = left + w
    return h >= slide_h_in * 0.70 and w <= 0.45 and (left <= 0.25 or right >= slide_w_in - 0.25)


def fix_deck(in_path: Path, out_path: Path, font_name: str | None = None, remove_edge_strips: bool = False) -> None:
    _fix_presentation(Presentation(str(in_path)), out_path, font_name, remove_edge_strips)


def _fix_presentation(prs, out_path, font_name, remove_edge_strips):
    """Apply edits and save outside the input error handler."""
    slide_w = (prs.slide_width or 0) / 914400.0
    slide_h = (prs.slide_height or 0) / 914400.0

    shadows_removed = 0
    fonts_updated = 0
    strips_removed = 0

    for slide in prs.slides:
        to_remove = []
        for sh in slide.shapes:
            if remove_edge_strips and is_edge_strip(sh, slide_w, slide_h):
                to_remove.append(sh._element)
                continue

            shadows_removed += strip_shadows_from_element(sh._element)
            try:
                sh.shadow.inherit = False
            except Exception:
                pass

            if font_name:
                if sh.has_text_frame:
                    for p in sh.text_frame.paragraphs:
                        for r in p.runs:
                            if r.font.name != font_name:
                                r.font.name = font_name
                                fonts_updated += 1
                if sh.has_table:
                    for row in sh.table.rows:
                        for cell in row.cells:
                            for p in cell.text_frame.paragraphs:
                                for r in p.runs:
                                    if r.font.name != font_name:
                                        r.font.name = font_name
                                        fonts_updated += 1

        for el in to_remove:
            parent = el.getparent()
            if parent is not None:
                parent.remove(el)
                strips_removed += 1

    out_path.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(out_path))
    print(f"Cleaned -> {out_path}")
    print(f"  Shadows removed: {shadows_removed}")
    if font_name:
        print(f"  Font runs updated to {font_name}: {fonts_updated}")
    if remove_edge_strips:
        print(f"  Edge strips removed: {strips_removed}")


def _safe_console() -> None:
    """Never crash on a console that cannot show a character (e.g. Windows cp1252): replace it."""
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(errors="replace")


def main() -> None:
    _safe_console()
    parser = argparse.ArgumentParser(description="Strip shadows, normalize fonts, and remove edge strips from a .pptx.")
    parser.add_argument("input", type=Path, help="Input .pptx file")
    parser.add_argument("--out", type=Path, required=True, help="Output .pptx file")
    parser.add_argument("--font", type=str, default=None, help="Normalize all text runs to this font (e.g. Calibri)")
    parser.add_argument("--remove-edge-strips", action="store_true", help="Remove full-height edge strips")
    parser.add_argument("--strip-shadows", action="store_true", default=True, help="Strip drop/inner shadows (enabled by default)")
    args = parser.parse_args()
    try:
        prs = Presentation(str(args.input))
    except (PackageNotFoundError, BadZipFile, XMLSyntaxError, OSError, KeyError, ValueError) as exc:
        parser.error(f"Cannot read presentation. Use a valid, unencrypted .pptx file ({exc})")
    _fix_presentation(prs, args.out, args.font, args.remove_edge_strips)


if __name__ == "__main__":
    main()
