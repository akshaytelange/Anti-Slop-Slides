"""Draw numbered partner red-pen marks on a rendered slide PNG.

Review tooling only (not part of the skill). Coordinates are in the pixel space
of the 2000x1125 LibreOffice render (150 dpi on a 13.333 x 7.5 in slide).

Usage:
    python annotate.py marks.json
marks.json: [{"src": "...png", "out": "...png", "label": "...",
              "marks": [{"box": [x1, y1, x2, y2], "text": "..."}]}]
"""

from __future__ import annotations

import json
import sys
import textwrap
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

RED = (214, 40, 40)
INK = (30, 41, 59)
MUTED = (100, 116, 139)
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FONT_B = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
OUT_W = 1400


def annotate(item: dict) -> Path:
    img = Image.open(item["src"]).convert("RGB")
    draw = ImageDraw.Draw(img)
    badge_f = ImageFont.truetype(FONT_B, 30)
    for i, m in enumerate(item["marks"], start=1):
        x1, y1, x2, y2 = m["box"]
        draw.rounded_rectangle([x1 - 6, y1 - 6, x2 + 6, y2 + 6], radius=10, outline=RED, width=5)
        r = 22
        cx, cy = x1 - 6, y1 - 6
        cx, cy = max(cx, r + 2), max(cy, r + 2)
        draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=RED)
        tw = draw.textlength(str(i), font=badge_f)
        draw.text((cx - tw / 2, cy - 18), str(i), fill=(255, 255, 255), font=badge_f)

    scale = OUT_W / img.width
    img = img.resize((OUT_W, int(img.height * scale)), Image.Resampling.LANCZOS)

    body_f = ImageFont.truetype(FONT, 19)
    num_f = ImageFont.truetype(FONT_B, 19)
    head_f = ImageFont.truetype(FONT_B, 21)
    lines: list[tuple[str, str]] = []
    for i, m in enumerate(item["marks"], start=1):
        wrapped = textwrap.wrap(m["text"], width=118)
        for j, w in enumerate(wrapped):
            lines.append((f"{i}." if j == 0 else "", w))
    pad = 24
    line_h = 27
    panel_h = pad + 34 + len(lines) * line_h + pad
    canvas = Image.new("RGB", (OUT_W, img.height + panel_h), (255, 255, 255))
    canvas.paste(img, (0, 0))
    d = ImageDraw.Draw(canvas)
    d.rectangle([0, img.height, OUT_W, img.height + 2], fill=(203, 213, 225))
    y = img.height + pad
    d.text((pad, y), item["label"], fill=INK, font=head_f)
    y += 34
    for num, txt in lines:
        if num:
            d.text((pad, y), num, fill=RED, font=num_f)
        d.text((pad + 34, y), txt, fill=INK, font=body_f)
        y += line_h
    out = Path(item["out"])
    out.parent.mkdir(parents=True, exist_ok=True)
    canvas = canvas.quantize(colors=128, method=Image.Quantize.MEDIANCUT)
    canvas.save(out, optimize=True)
    return out


def main() -> int:
    items = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    for it in items:
        p = annotate(it)
        print(f"{p}  {p.stat().st_size // 1024} KB")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
