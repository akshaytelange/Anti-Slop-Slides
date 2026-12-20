"""Compose a BEFORE/AFTER image from two real renders (review tooling only).

Usage:
  python before_after.py pairs.json

pairs.json: [{"left": png, "right": png, "out": png, "title": str,
              "mistake": str, "revision": str,
              "crop": [x1, y1, x2, y2] (optional, applied to both),
              "strip": [[left_png, right_png], ...] (optional: stack several crops),
              "labels": [left_label, right_label] (optional; default old code / new code)}]
Left is always the old version, right the new one. Nothing is drawn on the renders.
"""
from __future__ import annotations

import json
import sys
import textwrap

from PIL import Image, ImageDraw, ImageFont

FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
W = 1400  # width of each panel
GAP = 24
INK = (30, 41, 59)
RED = (214, 40, 40)
GREEN = (21, 128, 61)


def _load(path: str, crop):
    im = Image.open(path).convert("RGB")
    if crop:
        im = im.crop(tuple(crop))
    return im


def _panel(item, side: str) -> Image.Image:
    if item.get("strip"):
        parts = [_load(p[0 if side == "left" else 1], item.get("crop")) for p in item["strip"]]
        h = sum(p.height for p in parts) + 6 * (len(parts) - 1)
        im = Image.new("RGB", (parts[0].width, h), (226, 232, 240))
        y = 0
        for p in parts:
            im.paste(p, (0, y))
            y += p.height + 6
    else:
        im = _load(item[side], item.get("crop"))
    scale = W / im.width
    return im.resize((W, int(im.height * scale)), Image.LANCZOS)


def compose(item) -> None:
    left, right = _panel(item, "left"), _panel(item, "right")
    f_h = ImageFont.truetype(BOLD, 30)
    f_lbl = ImageFont.truetype(BOLD, 26)
    f_txt = ImageFont.truetype(FONT, 24)
    f_txtb = ImageFont.truetype(BOLD, 24)
    total_w = 2 * W + GAP + 2 * 32
    lines_m = textwrap.wrap(item["mistake"], 150)
    lines_r = textwrap.wrap(item["revision"], 150)
    text_h = 40 * (len(lines_m) + len(lines_r)) + 50
    img_h = max(left.height, right.height)
    out = Image.new("RGB", (total_w, 70 + 46 + img_h + 30 + text_h), "white")
    d = ImageDraw.Draw(out)
    d.text((32, 22), item["title"], font=f_h, fill=INK)
    left_lbl, right_lbl = item.get("labels", ["old code", "new code"])
    d.text((32, 76), f"BEFORE ({left_lbl})", font=f_lbl, fill=RED)
    d.text((32 + W + GAP, 76), f"AFTER ({right_lbl})", font=f_lbl, fill=GREEN)
    y0 = 116
    out.paste(left, (32, y0))
    out.paste(right, (32 + W + GAP, y0))
    d.rectangle([32, y0, 32 + W - 1, y0 + left.height - 1], outline=(203, 213, 225), width=2)
    d.rectangle([32 + W + GAP, y0, 32 + 2 * W + GAP - 1, y0 + right.height - 1], outline=(203, 213, 225), width=2)
    y = y0 + img_h + 30
    for i, ln in enumerate(lines_m):
        if i == 0:
            d.text((32, y), "Mistake:", font=f_txtb, fill=RED)
            d.text((160, y), ln, font=f_txt, fill=INK)
        else:
            d.text((160, y), ln, font=f_txt, fill=INK)
        y += 40
    y += 10
    for i, ln in enumerate(lines_r):
        if i == 0:
            d.text((32, y), "Revision:", font=f_txtb, fill=GREEN)
        d.text((160, y), ln, font=f_txt, fill=INK)
        y += 40
    out = out.resize((out.width * 2 // 3, out.height * 2 // 3), Image.LANCZOS)
    out.quantize(colors=128, method=Image.Quantize.MEDIANCUT).save(item["out"], optimize=True)
    print(item["out"])


if __name__ == "__main__":
    for it in json.load(open(sys.argv[1], encoding="utf-8")):
        compose(it)
