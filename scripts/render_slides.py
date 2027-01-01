"""Render every slide of a .pptx to PNG for closed-loop visual QA.

Backends (auto-detected in order):
  1. Microsoft PowerPoint COM (Windows PowerShell) — exact pixel-accurate render.
  2. LibreOffice (soffice) + PyMuPDF (fitz) or pdftoppm — cross-platform render.
  3. Pillow wireframe (--wireframe or fallback) — proportional bounding-box & text
     layout QA preview when neither PowerPoint nor LibreOffice is installed.

Usage:
    python render_slides.py path/to/deck.pptx --out previews/
    python render_slides.py path/to/deck.pptx --out previews/ --wireframe
"""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE_TYPE


def try_powerpoint_com(pptx_path: Path, out_dir: Path, width: int = 1600) -> list[Path] | None:
    if sys.platform != "win32":
        return None
    ps = shutil.which("powershell")
    if not ps:
        return None
    abs_in = str(pptx_path.resolve()).replace("'", "''")
    abs_out = str(out_dir.resolve()).replace("'", "''")
    script = f"""
$ErrorActionPreference = 'Stop'
try {{
    $pp = New-Object -ComObject PowerPoint.Application
}} catch {{
    exit 42
}}
try {{
    $pres = $pp.Presentations.Open('{abs_in}', $true, $false, $false)
    $i = 1
    foreach ($slide in $pres.Slides) {{
        $name = ('slide_{{0:D2}}.png' -f $i)
        $dest = Join-Path '{abs_out}' $name
        $slide.Export($dest, 'PNG', {width})
        $i++
    }}
    $pres.Close()
}} finally {{
    $pp.Quit()
}}
"""
    res = subprocess.run([ps, "-NoProfile", "-Command", script], capture_output=True, text=True)
    if res.returncode != 0:
        return None
    imgs = sorted(out_dir.glob("slide_*.png"))
    return imgs if imgs else None


def find_soffice() -> str | None:
    found = shutil.which("soffice") or shutil.which("libreoffice")
    if found:
        return found
    for candidate in (
        r"C:\Program Files\LibreOffice\program\soffice.exe",
        r"C:\Program Files (x86)\LibreOffice\program\soffice.exe",
        "/Applications/LibreOffice.app/Contents/MacOS/soffice",
    ):
        if Path(candidate).exists():
            return candidate
    return None


def try_libreoffice(pptx_path: Path, out_dir: Path, dpi: int = 150) -> list[Path] | None:
    soffice = find_soffice()
    if not soffice:
        return None
    pdf_path = out_dir / f"{pptx_path.stem}.pdf"
    if pdf_path.exists():
        pdf_path.unlink()          # never read the PDF of an earlier run as this run's result
    # A profile of its own for each run. Two conversions that share the default profile at the same time make the
    # second one exit without a PDF, and the caller then drew wireframes without anyone noticing.
    import tempfile
    for _ in range(2):
        with tempfile.TemporaryDirectory(prefix="lo-profile-") as profile:
            res = subprocess.run(
                [soffice, f"-env:UserInstallation={Path(profile).as_uri()}", "--headless", "--convert-to", "pdf",
                 "--outdir", str(out_dir), str(pptx_path)],
                capture_output=True,
                text=True,
            )
        if res.returncode == 0 and pdf_path.exists():
            break
    else:
        return None

    # Prefer PyMuPDF if available
    try:
        import pymupdf  # type: ignore

        doc = pymupdf.open(str(pdf_path))
        imgs: list[Path] = []
        zoom = dpi / 72.0
        mat = pymupdf.Matrix(zoom, zoom)
        for i, page in enumerate(doc, start=1):
            pix = page.get_pixmap(matrix=mat)
            dest = out_dir / f"slide_{i:02d}.png"
            pix.save(str(dest))
            imgs.append(dest)
        doc.close()
        return imgs
    except Exception:
        pass

    pdftoppm = shutil.which("pdftoppm")
    if pdftoppm:
        prefix = str(out_dir / "slide_tmp")
        r2 = subprocess.run([pdftoppm, "-png", "-r", str(dpi), str(pdf_path), prefix], capture_output=True)
        if r2.returncode == 0:
            imgs = []
            for i, p in enumerate(sorted(out_dir.glob("slide_tmp-*.png")), start=1):
                dest = out_dir / f"slide_{i:02d}.png"
                p.replace(dest)
                imgs.append(dest)
            return imgs if imgs else None
    return None


def render_wireframe(pptx_path: Path, out_dir: Path, width: int = 1600) -> list[Path]:
    """Render proportional layout QA previews using Pillow (no Office needed)."""
    from PIL import Image, ImageDraw, ImageFont

    out_dir.mkdir(parents=True, exist_ok=True)
    prs = Presentation(str(pptx_path))
    sw_emu = prs.slide_width or 12192000
    sh_emu = prs.slide_height or 6858000
    height = int(round(width * (sh_emu / sw_emu)))
    sx = width / sw_emu
    sy = height / sh_emu

    def load_font(pt: float, bold: bool = False):
        px = max(10, int(round(pt * (width / 960.0))))
        candidates = (
            [r"C:\Windows\Fonts\calibrib.ttf", r"C:\Windows\Fonts\arialbd.ttf"]
            if bold
            else [r"C:\Windows\Fonts\calibri.ttf", r"C:\Windows\Fonts\arial.ttf"]
        )
        for c in candidates:
            if Path(c).exists():
                try:
                    return ImageFont.truetype(c, px)
                except Exception:
                    pass
        return ImageFont.load_default()

    def wrap_text(draw: ImageDraw.ImageDraw, text: str, font, max_w: int) -> list[str]:
        lines: list[str] = []
        for para in text.splitlines() or [""]:
            words = para.split()
            if not words:
                continue
            cur = words[0]
            for word in words[1:]:
                test = f"{cur} {word}"
                bbox = draw.textbbox((0, 0), test, font=font)
                if bbox[2] - bbox[0] <= max_w:
                    cur = test
                else:
                    lines.append(cur)
                    cur = word
            lines.append(cur)
        return lines

    def rgb_tuple(color_obj, default=(30, 41, 59)):
        try:
            rgb = color_obj.rgb
            return (rgb[0], rgb[1], rgb[2])
        except Exception:
            return default

    imgs: list[Path] = []
    for idx, slide in enumerate(prs.slides, start=1):
        img = Image.new("RGB", (width, height), (255, 255, 255))
        draw = ImageDraw.Draw(img)

        for sh in slide.shapes:
            x1 = int(round((sh.left or 0) * sx))
            y1 = int(round((sh.top or 0) * sy))
            x2 = int(round(((sh.left or 0) + (sh.width or 0)) * sx))
            y2 = int(round(((sh.top or 0) + (sh.height or 0)) * sy))

            if sh.shape_type == MSO_SHAPE_TYPE.AUTO_SHAPE:
                try:
                    if sh.fill.type is not None and int(sh.fill.type) == 1:
                        col = rgb_tuple(sh.fill.fore_color, (203, 213, 225))
                        draw.rectangle([x1, y1, max(x1 + 1, x2), max(y1 + 1, y2)], fill=col)
                except Exception:
                    pass
                continue

            if sh.has_chart:
                draw.rectangle([x1, y1, x2, y2], fill=(248, 250, 252), outline=(148, 163, 184), width=2)
                try:
                    ch = sh.chart
                    series_names = ", ".join((s.name or "series") for s in ch.series)
                    label = f"[NATIVE CHART: {ch.chart_type}]  {series_names}"
                except Exception:
                    label = "[NATIVE CHART]"
                fnt = load_font(11, bold=True)
                draw.text((x1 + 14, y1 + 12), label, fill=(71, 85, 105), font=fnt)
                continue

            if sh.has_text_frame:
                tf = sh.text_frame
                p = tf.paragraphs[0]
                text = "\n".join(par.text for par in tf.paragraphs if par.text.strip())
                if not text:
                    continue
                pt = 11.0
                bold = False
                col = (30, 41, 59)
                for run in p.runs:
                    if run.text.strip():
                        if run.font.size:
                            pt = run.font.size.pt
                        bold = bool(run.font.bold)
                        col = rgb_tuple(run.font.color, col)
                        break
                fnt = load_font(pt, bold=bold)
                box_w = max(20, x2 - x1)
                lines = wrap_text(draw, text, fnt, box_w)
                line_h = int(round(fnt.size * 1.2))
                cy = y1
                align = p.alignment
                for ln in lines:
                    bbox = draw.textbbox((0, 0), ln, font=fnt)
                    lw = bbox[2] - bbox[0]
                    if align == 2:  # CENTER
                        lx = x1 + (box_w - lw) // 2
                    elif align == 3:  # RIGHT
                        lx = x2 - lw
                    else:
                        lx = x1
                    draw.text((lx, cy), ln, fill=col, font=fnt)
                    cy += line_h

        # Subtle QA watermark corner label
        wf = load_font(8)
        draw.text((width - 230, 8), "WIREFRAME QA (NO OFFICE)", fill=(148, 163, 184), font=wf)

        dest = out_dir / f"slide_{idx:02d}.png"
        img.save(str(dest))
        imgs.append(dest)
    return imgs


def build_contact_sheet(imgs: list[Path], out_path: Path, cols: int = 3, thumb_w: int = 640, pad: int = 24) -> Path:
    """Tile rendered slide PNGs into a single labeled contact sheet for fast visual QA."""
    from PIL import Image, ImageDraw, ImageFont

    if not imgs:
        raise ValueError("No slide images to combine into a contact sheet.")

    first = Image.open(imgs[0]).convert("RGB")
    ratio = first.height / max(first.width, 1)
    thumb_h = int(round(thumb_w * ratio))
    header_h = 26
    n = len(imgs)
    cols = max(1, min(cols, n))
    rows = (n + cols - 1) // cols

    canvas_w = pad + cols * (thumb_w + pad)
    canvas_h = pad + rows * (thumb_h + header_h + pad)
    sheet = Image.new("RGB", (canvas_w, canvas_h), (241, 245, 249))
    draw = ImageDraw.Draw(sheet)

    font = ImageFont.load_default()
    for cand in (r"C:\Windows\Fonts\calibrib.ttf", r"C:\Windows\Fonts\arialbd.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"):
        if Path(cand).exists():
            try:
                font = ImageFont.truetype(cand, 16)
                break
            except Exception:
                pass

    for idx, p in enumerate(imgs):
        r, c = divmod(idx, cols)
        x = pad + c * (thumb_w + pad)
        y = pad + r * (thumb_h + header_h + pad)
        draw.text((x, y + 4), f"Slide {idx + 1}", fill=(30, 41, 59), font=font)
        im = Image.open(p).convert("RGB").resize((thumb_w, thumb_h), Image.Resampling.LANCZOS)
        sheet.paste(im, (x, y + header_h))
        draw.rectangle([x, y + header_h, x + thumb_w - 1, y + header_h + thumb_h - 1], outline=(203, 213, 225), width=1)

    sheet.save(str(out_path))
    return out_path


def _safe_console() -> None:
    """Never crash on a console that cannot show a character (e.g. Windows cp1252): replace it."""
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(errors="replace")


def main() -> int:
    _safe_console()
    parser = argparse.ArgumentParser(description="Render .pptx slides to PNGs for visual QA.")
    parser.add_argument("pptx", type=Path, help="Input .pptx file")
    parser.add_argument("--out", type=Path, default=Path("slide_previews"), help="Output folder")
    parser.add_argument("--width", type=int, default=1600, help="Target PNG width in px")
    parser.add_argument("--wireframe", action="store_true", help="Force Pillow wireframe QA render")
    parser.add_argument("--sheet", action="store_true", help="Also generate contact_sheet.png tiling all slides")
    parser.add_argument("--cols", type=int, default=3, help="Columns per row in contact_sheet.png (default: 3)")
    args = parser.parse_args()

    if not args.pptx.exists():
        print(f"Error: file not found: {args.pptx}", file=sys.stderr)
        return 2

    args.out.mkdir(parents=True, exist_ok=True)
    for old in args.out.glob("slide_*.png"):
        old.unlink()
    old_sheet = args.out / "contact_sheet.png"
    if old_sheet.exists():
        old_sheet.unlink()

    imgs: list[Path] | None = None
    backend = "Pillow wireframe"
    if not args.wireframe:
        imgs = try_powerpoint_com(args.pptx, args.out, width=args.width)
        if imgs:
            backend = "Microsoft PowerPoint COM"
        else:
            imgs = try_libreoffice(args.pptx, args.out)
            if imgs:
                backend = "LibreOffice"

    if not imgs and not args.wireframe and find_soffice():
        # LibreOffice is installed and produced nothing: wireframes here would pass for real pictures in a review.
        print("ERROR: LibreOffice is installed but did not convert this file (tried twice, each with its own profile). "
              "No pictures were written. Run again, or pass --wireframe to get outline pictures on purpose.", file=sys.stderr)
        return 2
    if not imgs:
        imgs = render_wireframe(args.pptx, args.out, width=args.width)
        print(f"Rendered {len(imgs)} wireframe QA preview(s) via Pillow -> {args.out}")
        print("Note: Install Microsoft PowerPoint or LibreOffice for pixel-exact chart rendering.")
    else:
        print(f"Rendered {len(imgs)} slide(s) via {backend} -> {args.out}")

    if args.sheet:
        sheet_path = build_contact_sheet(imgs, args.out / "contact_sheet.png", cols=args.cols)
        print(f"Wrote contact sheet ({len(imgs)} slides) -> {sheet_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
