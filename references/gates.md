# Quality Gates (`FLOOR` / `REFLEX` / `FINISH`)

Adapted from Hallmark's tiered design-gate model, tuned for consulting PowerPoint decks.

---

## `FLOOR` — Hard Block (Never Ships)
If any `FLOOR` gate fails, `audit_deck.py` returns **`BLOCKED`** (exit code `1`). Fix before presenting.

- Zero overlapping text boxes
- Zero out-of-bounds shapes extending past the slide edge
- Zero leftover placeholders (`Click to add`, `[Detail]`, `xxx`, `Series 1`, `Lorem ipsum`)
- Open items (`[DATA NEEDED]`, `[SOURCE NEEDED]`, `[XX]`, `TBD`) are honest gaps, not slips. A draft audit lists them and returns **`DRAFT (N open items)`** with no score cost and exit code `0`. `audit_deck.py --final` treats them as `FLOOR` placeholders, so a deck cannot be presented until they are filled.
- Zero default native chart titles (`Chart Title`) or series names (`Series 1`)
- Real data & sources only — never invent numbers, quotes, or examples
- `"The brief wins"`: never alter client/employer factual copy or verified numbers during a visual refactor

---

## `REFLEX` — Diagnostic AI Tells (Fix First After `FLOOR`)
Patterns that separate AI-generated decks from real consulting decks.

- Anything above the title (ALL-CAPS eyebrow, kicker, breadcrumb, pill)
- Colon-title stacks (`Growth: The Path Forward`) or em-dash pivots
- Bottom `"Key takeaway"` / `"So what"` / `"Bottom line"` boxes or filled bottom banners
- Full-height colored vertical edge strips
- Banned AI buzzwords (`unlock`, `elevate`, `delve`, `leverage`, `seamless`, `robust`, `game-changer`, `synergy`, `transformative`, etc.)
- Inflated significance (`pivotal`, `testament to`, `crucial role`, `broader trend`)
- Bullet walls (6+ bullets in a single box)
- Tidy `"Challenges and Future Prospects"` closing slide (end on a decision or ask)
- Symmetric 3-icon grids, stock 3D blobs, emojis, decorative icons
- Tinted cards with thick colored left or top accent stripes (use pure white + typography + thin gray hairlines instead)

---

## `FINISH` — Craft & Executive Polish
Refinements that move a clean deck from good (80/100) to consulting-grade (95–100/100).

- Zero drop shadows (direct XML and theme `<a:effectRef idx="0">`)
- One typeface, Regular + Bold only, 3–4 consistent sizes across the deck
- Restrained palette: white canvas, charcoal ink, muted gray, **one** accent (unless brand brief specifies otherwise)
- Action titles 8–15 words; every title number supported by slide body/table/chart
- Right-aligned numbers in tables; matching sort order across paired charts and tables
- RAG / status matrices: put meaningful status words (`Ready`, `Follow-up`, `Blocked`) inside colored cells—never redundant color names (`Green`, `Amber`, `Red`). Skip color-word legends; use a swatch or define only non-obvious terms in one plain line.
- Waterfall / bridge charts: center bar labels, add dashed step connectors and a baseline rule, keep units visible at top left, and show net delta once without duplicating the ending total.
- Line / trend charts: put direct labels at the dots (not below the X-axis), drop horizontal gridlines when directly labeled, snap target/peak labels directly to their line or dot, say `pp` / `percentage points` (not ambiguous `"points"`), and note any truncated Y-axis in the footer (`Y-axis starts at 70%`). Never truncate bar charts.
- Bare proportional bars: when showing shares of a total (`57% / 25% / 18%`), omit background tracks unless representing progress toward an explicit target—tracks imply a misleading hidden denominator.
- Unified exhibits & exec zoom: never stack two disconnected tables the reader must mentally link; merge them or move granular detail (e.g., 10-function keyword lists) to 1:1 workshop decks or an Appendix.
- One message per governance slide: do not stack operating model + guardrails + full roadmap onto one slide; keep typography on pure white with thin hairlines.
- Concise slide density (target <=120 body words)
- Clean direct labels on line charts; minimal gridlines; zero crowded pie/donut charts (>4 slices)


## Consulting exceptions

`--allow no_sources` is for a deck whose spec sets `"source_lines": false` because the user chose a deck without source lines; it takes off the "no clear source line" finding and nothing else.

Use only when the brief requires the convention. Document the reason in DECK.md and repeat the flags on every audit, including `--final`. For example, `--allow tracker --allow dashboard` applies to matching content throughout the deck, regardless of slide order.

| Kind | What qualifies |
|---|---|
| tracker | #19 breadcrumb with a separator such as / or › at the top left in the first half inch |
| sticker | #19 Preliminary, Draft, Draft for discussion, Illustrative or Hypothesis in the top half inch |
| appendix | #7 when a body table of at least five rows and two columns accounts for most words and other copy stays within 140 words. Bullet walls still count. |
| rag | #25 red, amber or green marks in a Status or RAG column aligned with named rows under Workstream. Other uses of those colors still count. |
| dashboard | #28 four to six named metric tiles in the upper body with monthly or KPI context |

JSON lists requests under `allow` and matches under `exceptions`. No exception waives FLOOR.
