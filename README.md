# anti-slop-slides

Consulting-grade PowerPoint skill, automated auditor, and JSON-to-PPTX builder designed to eliminate repetitive AI slide defaults.

## What's Inside
- **`SKILL.md`** — Portable agent skill (works in Antigravity, Claude Code, Cursor, Codex, Gemini CLI, Windsurf, Copilot).
- **`themes.json`** — Swappable flat palettes (`neutral_slate` default, `accenture_flat`, `executive_charcoal`, `forest_ops`).
- **`templates/DECK.md`** — Per-project design & storyline lock so Slide 18 matches Slide 2.
- **`references/`**
  - `gates.md` — Tiered `FLOOR / REFLEX / FINISH` ship gates.
  - `rules-31-tells.md` — Complete catalog of 31 AI slide tells.
  - `design-system.md` — Explicit 16:9 grid, spacing, color, and boardroom typography scale.
  - `storyline-and-charts.md` — SCQA, action-title formulas, and chart-selection matrix.
  - `checklist.md` — 2-minute before-you-present QA checklist.
  - `copilot-prompt.md` — Copy-paste prompt for M365 Copilot, ChatGPT, and Claude web.
- **`scripts/`**
  - `build_deck.py` — JSON-to-PPTX builder (11 flat consulting layouts + native editable bar, waterfall, and line charts + 2×2 matrix).
  - `audit_deck.py` — 0–100 Anti-Slop Score, `READY | BLOCKED (FLOOR)` ship status, storyline printout, and title-vs-data math verifier.
  - `fix_deck.py` — Non-destructive shadow (XML + theme `effectRef`), font, and edge-strip sanitizer.
  - `render_slides.py` — Multi-backend PNG renderer (PowerPoint COM → LibreOffice + PyMuPDF → Pillow wireframe).
  - `csv_to_spec.py` — One-step CSV → JSON deck spec profiler.
  - `extract_theme.py` — Extracts font, ink, and primary accent from any reference `.pptx` into `themes.json`.
- **`examples/` & `examples_pptx/`** — Synthetic demo datasets and rendered example decks.

## Quick Start
```bash
pip install python-pptx
python scripts/build_deck.py examples/q2_delivery_spec.json --out demo.pptx --theme neutral_slate
python scripts/audit_deck.py demo.pptx
python scripts/render_slides.py demo.pptx --out previews/
```

See `SETUP.md` for full installation instructions across Antigravity, other coding agents, and locked-down corporate laptops.
