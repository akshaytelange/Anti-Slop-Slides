# Anti-Slop Slides Pack — Portable Setup Guide

Set the pack up on any machine. It contains only synthetic example data.

## 1. Install as an Agent Skill
Clone or unzip this repo as `anti-slop-slides/` into:
- **Windows:** `C:\Users\<YOUR_USER>\.agents\skills\anti-slop-slides\`
- **Mac/Linux:** `~/.agents/skills/anti-slop-slides/`

Agents that read `~/.agents/skills/` (for example Antigravity) pick it up automatically whenever you ask to build, rewrite, or audit slides. For other agents, point them at `SKILL.md`.

## 2. Requirements (Optional — for Python Scripts Only)
```bash
pip install python-pptx pillow numpy
pip install pymupdf   # optional: render slides to PNG through LibreOffice
```

## 3. Core Commands
```bash
# Build any deck in two versions from one JSON spec: a pre-read to send and a presentation to show
python3 layouts/build_layouts.py check examples/two_versions_spec.json
python3 layouts/build_layouts.py both examples/two_versions_spec.json out/deck.pptx

# Build a chart-only deck from a JSON spec (swap theme anytime)
python scripts/build_deck.py examples/q2_delivery_spec.json --out my_deck.pptx --theme neutral_slate
python scripts/build_deck.py examples/q2_delivery_spec.json --out my_deck_violet.pptx --theme violet_flat

# Render every slide and list what a designer would look at
python3 scripts/design_review.py my_deck.pptx --out review/

# Audit & score any .pptx (0-100)
python scripts/audit_deck.py my_deck.pptx

# Safely strip drop shadows, normalize fonts, and remove edge strips
python scripts/fix_deck.py messy.pptx --out cleaned.pptx --font Calibri --remove-edge-strips
```

## 4. On a Locked-Down Corporate Laptop (No Python / No Antigravity)
You can still use the three zero-install files immediately:
1. `references/copilot-prompt.md` — Paste into Microsoft 365 Copilot, Claude, or ChatGPT before building any deck.
2. `references/checklist.md` — Run a 2-minute QA pass before sending slides to a manager or client.
3. `examples_pptx/neutral_slate_starter.pptx` — Copy-paste clean flat layouts directly in PowerPoint. Replace every `[DATA NEEDED: ...]` placeholder before you share it (the auditor reports the deck as `DRAFT` with open items, and `--final` blocks it, until you do).
