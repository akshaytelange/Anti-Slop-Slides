#!/usr/bin/env python3
"""Write invoice-exceptions.html: a diagram-design flowchart in the deck skin.

The HTML follows diagram-design's template and flowchart conventions (oval start/end,
diamond checks, labelled exits, one accent, masks behind arrow labels, 4px grid,
presentation type ramp). It is drawn at viewBox 1152x500, the size
build_deck.diagram_viewbox() gives for a full-width diagram with a note.
Colours and font come from the anti-slop-neutral-slate profile (scripts/diagram_profile.py).
Counts come from data/ap_pilot_invoices.csv.

Export with diagram-design's own scripts:
    python3 <skill>/scripts/self_check.py --offline invoice-exceptions.html
    python3 <skill>/scripts/export_png.py invoice-exceptions.html invoice-exceptions.png 2
    python3 <skill>/scripts/export_svg.py invoice-exceptions.html invoice-exceptions.svg --system-fonts
"""
import csv
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
rows = list(csv.DictReader(open(HERE.parent / "data" / "ap_pilot_invoices.csv")))
reasons = Counter(r["exception_reason"] for r in rows if r["outcome"] == "exception")
N, STP = len(rows), sum(r["outcome"] == "straight_through" for r in rows)
SCAN, PO, VEND = reasons["poor scan quality"], reasons["missing purchase order"], reasons["vendor master mismatch"]
OTHER = sum(reasons.values()) - SCAN - PO - VEND

P, INK, MUT, ACC = "#FFFFFF", "#1E293B", "#64748B", "#0F4C81"
TINT, RULE = "rgba(15,76,129,0.08)", "#CBD5E1"
F = "Calibri, Carlito, system-ui, sans-serif"
W, H = 1152, 500
Y = 96                       # main row centre
cols = [148, 360, 576, 792, 1004]
DW, DH = 176, 120            # diamond
EY, EH, EW = 288, 72, 196    # exception boxes
LY = 424                     # legend rule

out = []
a = out.append


def arrow(x1, y1, x2, y2, accent=False):
    a(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{ACC if accent else MUT}" stroke-width="1.2" '
      f'marker-end="url(#{"arrow-accent" if accent else "arrow"})"/>')


def label(x, y, text, anchor="middle", w=32):
    x0 = x - w / 2 if anchor == "middle" else x - 4
    a(f'<rect x="{x0:g}" y="{y - 13}" width="{w}" height="16" rx="2" fill="{P}"/>')
    a(f'<text x="{x}" y="{y}" fill="{MUT}" font-size="12" font-family="{F}" text-anchor="{anchor}" letter-spacing="0.06em">{text}</text>')


def name(x, y, text, fill=INK):
    a(f'<text x="{x}" y="{y}" fill="{fill}" font-size="16" font-weight="600" font-family="{F}" text-anchor="middle">{text}</text>')


def sub(x, y, text):
    a(f'<text x="{x}" y="{y}" fill="{MUT}" font-size="12" font-family="{F}" text-anchor="middle">{text}</text>')


# 1. Arrows first, so nodes sit on top
arrow(228, Y, cols[1] - DW // 2, Y)
for i in (1, 2):
    arrow(cols[i] + DW // 2, Y, cols[i + 1] - DW // 2, Y)
arrow(cols[3] + DW // 2, Y, cols[4] - 80, Y)
for i in (1, 2, 3):
    arrow(cols[i], Y + DH // 2, cols[i], EY, accent=(i == 3))
for i in (1, 2):
    label((cols[i] + DW // 2 + cols[i + 1] - DW // 2) // 2, Y - 10, "YES")
label((cols[3] + DW // 2 + cols[4] - 80) // 2, Y - 10, "YES")
for i in (1, 2, 3):
    label(cols[i] + 12, (Y + DH // 2 + EY) // 2 + 4, "NO", anchor="start")


# 2. Nodes
def oval(cx, w, nm, sb):
    x = cx - w // 2
    a(f'<rect x="{x}" y="{Y - 36}" width="{w}" height="72" rx="20" fill="{P}"/>')
    a(f'<rect x="{x}" y="{Y - 36}" width="{w}" height="72" rx="20" fill="rgba(30,41,59,0.04)" stroke="{INK}" stroke-width="1"/>')
    name(cx, Y - 2, nm)
    sub(cx, Y + 18, sb)


oval(cols[0], 160, "Invoice arrives", f"{N:,} in the pilot")
oval(cols[4], 160, "Posted", f"{STP:,} with no staff touch")
checks = {1: ["Scan readable?"], 2: ["PO found?"], 3: ["Vendor record", "matches?"]}
for i, lines in checks.items():
    cx, acc = cols[i], i == 3
    pts = f"{cx},{Y - DH // 2} {cx + DW // 2},{Y} {cx},{Y + DH // 2} {cx - DW // 2},{Y}"
    a(f'<polygon points="{pts}" fill="{P}"/>')
    a(f'<polygon points="{pts}" fill="{TINT if acc else P}" stroke="{ACC if acc else INK}" stroke-width="{1.2 if acc else 1}"/>')
    for k, t in enumerate(lines):
        name(cx, Y + 6 - 10 * (len(lines) - 1) + 20 * k, t)
exc = {1: ("Request a rescan", f"{SCAN} poor scans"), 2: ("Chase the buyer", f"{PO} missing POs"),
       3: ("Fix vendor record", f"{VEND} mismatches, the most")}
for i, (nm, sb) in exc.items():
    cx, acc = cols[i], i == 3
    x = cx - EW // 2
    a(f'<rect x="{x}" y="{EY}" width="{EW}" height="{EH}" rx="6" fill="{P}"/>')
    a(f'<rect x="{x}" y="{EY}" width="{EW}" height="{EH}" rx="6" fill="{TINT if acc else P}" stroke="{ACC if acc else INK}" stroke-width="{1.2 if acc else 1}"/>')
    name(cx, EY + 32, nm, ACC if acc else INK)
    sub(cx, EY + 52, sb)

# 3. Legend
a(f'<line x1="68" y1="{LY}" x2="1092" y2="{LY}" stroke="{RULE}" stroke-width="1"/>')
a(f'<text x="68" y="{LY + 24}" fill="{MUT}" font-size="8" font-family="{F}" letter-spacing="0.18em">LEGEND</text>')
keys = [(160, f'<rect x="160" y="{LY + 14}" width="24" height="16" rx="8" fill="none" stroke="{INK}"/>', "Start / end"),
        (300, f'<rect x="300" y="{LY + 14}" width="24" height="16" rx="3" fill="none" stroke="{INK}"/>', "Exception, sent to staff"),
        (500, f'<polygon points="512,{LY + 12} 524,{LY + 22} 512,{LY + 32} 500,{LY + 22}" fill="none" stroke="{INK}"/>', "Check"),
        (600, f'<rect x="600" y="{LY + 14}" width="24" height="16" rx="3" fill="{TINT}" stroke="{ACC}" stroke-width="1.2"/>', "Largest exception")]
for x, shape, text in keys:
    a(shape)
    a(f'<text x="{x + 32}" y="{LY + 26}" fill="{MUT}" font-size="11" font-family="{F}">{text}</text>')

title = "Where pilot invoices leave straight-through processing"
desc = (f"Of {N:,} pilot invoices, three checks send {SCAN} poor scans, {PO} without a purchase order and {VEND} "
        f"with a vendor record mismatch to staff; {STP} post with no staff touch and {OTHER} other exceptions are not shown.")
body = "\n        ".join(out)
html = f'''<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Invoice exceptions</title>
  <style>
    *, *::before, *::after {{ box-sizing: border-box; margin: 0; padding: 0; }}
    :root {{ --color-paper: {P}; --color-ink: {INK}; --color-muted: {MUT}; --color-accent: {ACC}; --font-sans: {F}; }}
    body {{ font-family: var(--font-sans); background: var(--color-paper); color: var(--color-ink);
           min-height: 100vh; display: flex; align-items: center; justify-content: center; padding: 3rem 2rem; }}
    .frame {{ max-width: 1200px; width: 100%; }}
    .diagram-container {{ width: 100%; overflow-x: auto; }}
    .eyebrow {{ font-size: 0.66rem; font-weight: 500; letter-spacing: 0.18em; text-transform: uppercase;
               color: var(--color-muted); margin-bottom: 0.5rem; }}
    h1 {{ font-size: 2rem; font-weight: 600; line-height: 1.15; margin-bottom: 1.5rem; }}
    svg {{ width: 100%; min-width: {W}px; display: block; }}
    @media print {{ .diagram-container {{ overflow-x: visible; }} svg {{ min-width: 0; }} }}
  </style>
</head>
<body>
  <div class="frame">
    <p class="eyebrow">Flowchart · Diagram Design</p>
    <h1>{title}</h1>
    <div class="diagram-container">
      <svg viewBox="0 0 {W} {H}" xmlns="http://www.w3.org/2000/svg" role="img" aria-labelledby="invoice-exceptions-title invoice-exceptions-desc">
        <title id="invoice-exceptions-title">{title}</title>
        <desc id="invoice-exceptions-desc">{desc}</desc>
        <defs>
          <marker id="arrow" markerWidth="8" markerHeight="6" refX="7" refY="3" orient="auto"><polygon points="0 0, 8 3, 0 6" fill="{MUT}"/></marker>
          <marker id="arrow-accent" markerWidth="8" markerHeight="6" refX="7" refY="3" orient="auto"><polygon points="0 0, 8 3, 0 6" fill="{ACC}"/></marker>
        </defs>
        <rect width="100%" height="100%" fill="{P}"/>
        {body}
      </svg>
    </div>
  </div>
</body>
</html>
'''
(HERE / "invoice-exceptions.html").write_text(html, encoding="utf-8")
print(f"wrote invoice-exceptions.html ({N} invoices: {STP} straight through, {SCAN}/{PO}/{VEND} shown, {OTHER} other)")
