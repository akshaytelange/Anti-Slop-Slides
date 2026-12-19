# Anti-Slop Slides Pack — Portable Setup Guide

Take this pack with you when switching laptops. Zero employer data inside.

## 1. Reinstall the Antigravity Skill (Personal Laptop)
Unzip `anti-slop-slides/` into:
- **Windows:** `C:\Users\<YOUR_USER>\.agents\skills\anti-slop-slides\`
- **Mac/Linux:** `~/.agents/skills/anti-slop-slides/`

Once placed there, Antigravity picks it up automatically whenever you ask to build, rewrite, or audit slides.

## 2. Requirements (Optional — for Python Scripts Only)
```bash
pip install python-pptx
```

## 3. Core Commands
```bash
# Build a 7-slide consulting deck from a JSON spec (swap theme anytime)
python scripts/build_deck.py examples/q2_delivery_spec.json --out my_deck.pptx --theme neutral_slate
python scripts/build_deck.py examples/q2_delivery_spec.json --out my_deck_purple.pptx --theme accenture_flat

# Audit & score any .pptx (0-100)
python scripts/audit_deck.py my_deck.pptx

# Safely strip drop shadows, normalize fonts, and remove edge strips
python scripts/fix_deck.py messy.pptx --out cleaned.pptx --font Calibri --remove-edge-strips
```

## 4. On a Locked-Down Corporate Laptop (No Python / No Antigravity)
You can still use the three zero-install files immediately:
1. `references/copilot-prompt.md` — Paste into Microsoft 365 Copilot, Claude, or ChatGPT before building any deck.
2. `references/checklist.md` — Run a 2-minute QA pass before sending slides to a manager or client.
3. `neutral_slate_starter.pptx` — Copy-paste clean flat layouts directly in PowerPoint.
