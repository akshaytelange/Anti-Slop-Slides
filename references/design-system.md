# Consulting Slide Design System Spec (`16:9`)

Explicit spacing, grid, typography, and color rules shared across Python builders, M365 Copilot prompts, and manual PowerPoint edits.

---

## 1. Canvas & Grid (`13.333 × 7.5 in`)

| Zone | Top / Position | Height / Width | Purpose |
|---|---|---|---|
| **Outer margins** | Left `0.65 in`, Right `0.65 in` | Content width `12.03 in` | Never place body text closer than `0.65 in` to slide edge |
| **Title band** | `0.38 in` → `1.04 in` | `0.66 in` max (1–2 lines) | Single full-sentence action title; nothing above it |
| **Title rule** | `1.12 in` | `1.25 pt` solid ink | Flat (`effectRef idx="0"`), zero shadow |
| **Body canvas** | `1.32 in` → `6.78 in` | `5.46 in` height | Target **25–35% open whitespace** |
| **Footer band** | `7.06 in` → `7.32 in` | `0.26 in` | Source/definitions left; page number right |
| **Column gutter** | Between panels | `0.35–0.45 in` | Minimum clean breathing space between side-by-side elements |

---

## 2. Spacing & Rhythm Rules

- **Element padding:** Minimum `0.16 in` vertical gap between a heading and the exhibit below it.
- **Row heights:**
  - Compact table rows: `0.30–0.38 in`
  - Standard executive table rows: `0.48–0.62 in`
  - Swimlane / timeline rows: `0.52–0.60 in`
- **Boxes only where they carry meaning:** In chart and table layouts use whitespace, alignment, and `0.75 pt` horizontal hairlines (`#CBD5E1` / `#E2E8F0`). Bordered cards and tinted panels are for the visual layouts in `layouts/`, where a box groups related content.
- **No drop shadows:** Every shape, line, rule, and connector uses `shadow.inherit = False` and `<a:effectRef idx="0">`.
- **Alignment:** Left-align body text and labels; right-align numbers in tables; center short labels directly over bars or inside narrow segments.

---

## 3. Typography Scale (One Sans-Serif Family)

Default typeface: **`Calibri`** (or **`Arial`** / firm brand font). Regular and Bold only. No serif + sans mixing, no italic flourish words inside titles.

| Role | Size | Weight | Color |
|---|---|---|---|
| **Cover title** | `36 pt` | Bold | Primary Ink |
| **Slide action title** | `24 pt` | Bold | Primary Ink |
| **Section / exhibit heading** | `15 pt` | Bold | Primary Ink |
| **Body / table cells / bar labels** | `12.5–13 pt` | Regular (Bold on focal row only) | Primary Ink / Muted |
| **Compact labels / footers** | `10 pt` | Regular (Bold on table column headers) | Muted Gray |
| **Hero display metric** *(max 1–2 per slide)* | `48–80 pt` | Bold | Accent |

---

## 4. Color Hierarchy (CEO Executive / Restrained Semantic Palette)

| Token | Hex | Strict Usage |
|---|---|---|
| **Canvas** | `#FFFFFF` | Pure white slide background |
| **Primary Ink** | `#0F1F38` (or `#1E293B`) | Action titles, totals, bold focal text |
| **Body / Muted** | `#475569` / `#64748B` | Secondary copy, axis labels, source footers |
| **Hairline / Track** | `#CBD5E1` / `#E2E8F0` | Dividers, subtle tints (`#F8FAFC` / `#F1F5F9`), bar tracks |
| **Primary Accent** | `#007A6E` (Teal) or `#0F4C81` (Slate Blue) | Focal bar, live value, target, hero metric (*1 focal role per slide*) |
| **Semantic Alert** | `#991B1B` (Muted Crimson) | *Only* for negative value drops, blockers, or schedule slips |

*Never use purple glows, gradients, frosted glass, neon colors, or 3+ competing chart accents.*
