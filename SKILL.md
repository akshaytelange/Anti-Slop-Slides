---
name: anti-slop-slides
description: Build, rewrite, and audit consulting-grade PowerPoint decks and slide storylines without AI slop. Use whenever creating, reviewing, auditing, or refactoring business presentations, work reports, executive decks, or .pptx files.
---

# Anti-Slop Slides

Create clear, human-made, consulting-grade presentations that avoid repetitive AI design and writing defaults. Grounded in Analyst Academy's 100 AI vs 100 real consulting slides analysis (31 tells), structured with tiered quality gates (`FLOOR` / `REFLEX` / `FINISH`), explicit command modes, and per-project `DECK.md` persistence.

## Core Principles

- **The brief wins:** Official firm brand standards (your firm's guidelines, pinned fonts, approved colors) always override generic anti-slop warnings.
- **Refinement preserves; redesign replaces:** During a cleanup or polish pass, never alter verified numbers, sources, or factual meaning.
- **Surface modes:** Lock the deck's mode in `DECK.md` before building:
  - `Decide` — Recommendation-first, clean visuals, ends on decision/ask with owners + deadlines.
  - `Deep-Dive` — Analytical detail, paired charts + right-aligned tables, appendix-ready math.
  - `Read` — Pre-read memo deck; fuller sentence titles and self-contained plain-text annotations.

## Command Modes

| Mode | Trigger | Behavior |
|---|---|---|
| `storyline` | "outline / draft titles" | Output `DECK.md` ghost deck (full-sentence action titles in order) only — no slides yet. |
| `build` | "build deck from..." | Confirm/lock `DECK.md`, generate JSON spec (`csv_to_spec.py` if CSV), build `.pptx`, run `audit_deck.py` + `render_slides.py`. |
| `audit` | "audit / review / judge" | Run `audit_deck.py` (or visual rubric for screenshots) and report `FLOOR / REFLEX / FINISH` gates + `0–100` score. |
| `distill` | "simplify / hatchet / cut clutter" | Cut ~50% of words per pass while preserving every number, owner, and date (repeatable); enforce one point per slide. |
| `clarify` | "rewrite copy / titles" | Replace labels, buzzwords, and colon/em-dash titles with plain active sentences and specific nouns. |
| `polish` | "final QA / ship check" | Run `fix_deck.py`, `audit_deck.py`, and `render_slides.py`; fix alignment, zero-value artifacts, and `FINISH` issues. |
| `redesign` | "overhaul AI-slop deck" | Run Unslop staged passes in order: `data check → copy → layout → spacing → color → typography`. |
| `study` | "match this reference deck" | Run `extract_theme.py` on a real `.pptx` sample, update `themes.json` and `DECK.md`. |

## Default Palette: Neutral Corporate Slate

Use this flat, restrained palette unless the user supplies brand colors or reference decks:

- **Background:** `#FFFFFF` (pure white)
- **Primary Text / Ink:** `#1E293B` (dark slate charcoal)
- **Muted Gray (context / captions / rules):** `#64748B` (slate gray), light rule `#CBD5E1`, subtle track `#E2E8F0`
- **Single Accent (highlights only):** `#0F4C81` (corporate slate blue) — use *only* on the one bar, number, or element that proves the slide title. If you cannot explain why something uses the accent, make it gray.

**Brand-swap rule:** To switch to a firm palette later (for example, your firm's brand color), replace only `ACCENT` in `scripts/build_starter_deck.py`. Keep the flat, restrained discipline: no glow gradients, no frosted glass, and no accent color splashed on every heading or icon.

**Typography:** One typeface (`Calibri` or `Arial`, or brand font), Regular and Bold only. Four boardroom-readable sizes across the deck:
- Title: 24 pt Bold
- Section / Exhibit header: 15 pt Bold
- Body / Table: 12.5–13 pt Regular (Bold sparingly for lead row or key figure)
- Caption / Source footer: 10 pt Regular, muted gray

## Required 4-Step Workflow

1. **Gather real inputs first.** Ask for or extract: audience, objective / decision or ask, real numbers & sources, and brand colors (if any). **Never invent statistics, quotes, sources, or examples.** Leave `[DATA NEEDED: ...]` or `[SOURCE NEEDED: ...]` placeholders when missing.
2. **Write the storyline as full-sentence titles before building slides.** List every slide title in order. Test: *If someone reads only the titles, do they get the entire argument?*
   - One idea per slide.
   - Titles are full-sentence takeaways, never labels like `"Overview"` or `"Key Insights"`.
   - Prefer plain active statements over colon titles (`"Growth: The Path Forward"`) or em-dash pivots.
   - End on the **decision or ask**, not `"Challenges and Future Prospects"`.
3. **Build slides with varied, flat consulting layouts.** Rotate layouts to fit the content instead of repeating one template:
   - **Minimal cover:** Title + short metadata line (audience, date) or nothing. Never a full-sentence subtitle.
   - **Executive summary:** Plain numbered list of sentence takeaways (no cards, no eyebrows).
   - **Chart + Data Table (recommended):** Sorted exhibit on the left (only #1/key series accented; context in charcoal/gray) + right-aligned table on the right matching the **exact same sort order**, plus a plain-text note below.
   - **Dual ranked comparison:** Two sorted bar charts with a target reference line when comparing rank flips (e.g., count vs. rate).
   - **Asymmetric 2-column:** One dominant element (60–65% width) + concise context column (35–40%).
   - **Plain horizontal-rule table:** Thin gray horizontal lines only, zero row shadows, right-aligned numbers.
   - **Decision / Ask closing:** Clear action, owner, and deadline.

### Raw Text → Layout Selector (Use First on Unstructured Inputs)

Match the **shape of the data in the raw notes** to one layout (rotate layouts—avoid 3+ identical exhibits in a row):

| What the raw text contains | Best `build_deck.py` `type` |
|---|---|
| Deck title, audience, date | `cover` |
| 3–4 top-level takeaways / agenda-free summary | `exec_summary` |
| Ranked single metric (`%` or count); omit table if it only repeats share | `chart_table` (table-free or paired) |
| Count + rate where top rank flips | `dual_ranked` |
| One headline stat + 2 short implications | `hero_metric` |
| Options, risks, or vendors across 3–5 columns | `comparison_table` |
| Launch/program status by workstream (`Ready` / `Follow-up` / `Blocked`) | `rag_matrix` |
| Phased milestones with dates and owners (3–5 steps) | `timeline` |
| Starting value → +/- drivers → ending total | `waterfall` |
| Time trend (add `forecast_from` for shaded dashed projections; index to 100 for unequal sizes) | `line_chart` |
| 5–8 categories compared Before vs After with `% change` row | `grouped_column` |
| 1 group's 2-part composition over time + CAGR split | `stacked_column` |
| 5–12 categories comparing Before → After delta cleanly | `dumbbell` |
| Actuals vs targets (executive scorecard) | `bullet` |
| Survey / Likert sentiment (positive vs negative scale) | `diverging_bar` |
| Initiatives scored on 2 axes (Impact vs Ease) | `matrix_2x2` |
| Vendors/options scored qualitatively (`Full`/`High`/`Partial`/`Low`) | `harvey_matrix` |
| Operating model / cross-team workflow across stages | `swimlane` (for complex cross-lane process flows, hand off to [diagram-design](https://github.com/cathrynlavery/diagram-design)) |
| Metric decomposition (Root KPI → drivers → root causes) | `driver_tree` |
| Final ask, owners, and due dates | `decision_ask` |
4. **Audit and fix before delivering.**
   - Run `scripts/audit_deck.py <path-to-deck.pptx>` on every generated or reviewed `.pptx`.
   - Walk through `references/checklist.md`, fixing the 5 strongest diagnostic signals first.
   - Report any `[DATA NEEDED: ...]` placeholders left unfilled.

## Top 5 Diagnostic AI Tells (Fix First)

These 5 separated **80% of AI slides** from **21% of real consulting slides**:
1. **Anything above the title** (46% vs 8%) — No ALL-CAPS eyebrows, kickers, breadcrumbs, or pills. Start every slide with its title.
2. **Same-shape sentences** (40% vs 19%) — No colon-title stacks or em-dash pivots. Write short sentences you would say out loud.
3. **Production slips** (30% vs 7%) — Zero overlap, overflow, clipped labels, leftover placeholders (`xxx`, `[Detail]`, `Series 1`), or title/chart mismatches.
4. **Takeaway box or bottom banner** (18% vs 3%) — Put the takeaway in the title. No filled `"Key takeaway"` / `"So what"` strip at the bottom.
5. **Full-height colored edge strip** (17% vs 1%) — Leave slide edges clean; margins already frame the content.

## Hard Bans

- **No drop shadows** anywhere (bars, lines, cards, table dividers).
- **No rounded boxes with colored left/top accent lines**, no floating cards, no cards inside cards, no pills/badges/status dots.
- **No rows of equal stat tiles** — show the one proving number large or in a chart; put the rest in a table.
- **No decorative icons, emojis, icons in circles, or stock 3D blobs.**
- **No accent color on every bar/heading** — highlight only the key point.
- **No banned AI words:** `unlock`, `elevate`, `delve`, `dive in`, `leverage`, `empower`, `harness`, `seamless`, `robust`, `game-changer`, `cutting-edge`, `transformative`, `synergy`, `journey` (unless literal travel), `"in today's fast-paced world"`, `"let's explore"`, `"pivotal"`, `"a testament to"`, `"plays a crucial role"`, `"broader trend"`, `"experts say"`, `"studies show"`, `"many believe"`, `"it's not just X, it's Y"`.

## Included Pack Resources

- `themes.json` — Swappable flat palettes (`neutral_slate` default, `violet_flat`, `executive_charcoal`, `forest_ops`).
- `templates/DECK.md` — Per-project design & storyline lock (keeps Slide 18 consistent with Slide 2).
- `references/gates.md` — Tiered `FLOOR / REFLEX / FINISH` quality gates (`FLOOR` blocks shipping).
- `references/rules-31-tells.md` — Full catalog of all 31 tells, signal ratings, fixes, and brand-swap notes.
- `references/storyline-and-charts.md` — SCQA, horizontal/vertical logic, action-title formulas, chart-selection matrix, and layout catalog.
- `references/checklist.md` — Before-you-present QA checklist ordered by signal strength.
- `references/copilot-prompt.md` — Copy-paste prompt for Microsoft 365 Copilot, ChatGPT, and Claude.
- `scripts/csv_to_spec.py` — One-step CSV → JSON deck spec profiler (auto-computes ranks, totals, top-2 share, picks layouts, marks `[DATA NEEDED]` for missing owners).
- `scripts/extract_theme.py` — Extracts real font, ink, and primary accent color from any reference `.pptx` (e.g., your firm's sample deck) straight into `themes.json`.
- `scripts/critic_storyline.py` — Partner-level storyline critic for JSON specs or `.pptx` files (scores argument strength `0–100`, flags hedged/unquantified/label/compound titles, layout pacing, and missing closing owners/deadlines).
- `scripts/build_deck.py` — General-purpose JSON-to-PPTX builder (**20 flat consulting layouts**: `cover`, `exec_summary`, `chart_table`, `dual_ranked`, `hero_metric`, `comparison_table`, `timeline`, `decision_ask`, `waterfall`, `line_chart` with `forecast_from`, `matrix_2x2`, `rag_matrix`, `grouped_column`, `stacked_column`, `dumbbell`, `bullet`, `diverging_bar`, **`harvey_matrix`**, **`swimlane`**, and **`driver_tree`**) + `--theme` switcher + **`--template firm.pptx`** Slide Master support.
- `scripts/render_slides.py` — Multi-backend slide-to-PNG renderer (PowerPoint COM → LibreOffice → Pillow wireframe QA fallback) with `--sheet` contact sheet export for fast visual inspection.
- `scripts/audit_deck.py` — Automated `.pptx` auditor returning a **0–100 Anti-Slop Score**, top 3 priority fixes, storyline printout, **title-vs-data math cross-check**, and chart/density/color/shadow checks.
- `scripts/fix_deck.py` — Safe non-destructive `.pptx` sanitizer (strips drop shadows, normalizes fonts, removes full-height edge strips).
- `examples/q2_delivery_spec.json` — Worked 7-slide JSON spec.
- `examples/q2_showcase_v2_spec.json` — Worked 6-slide showcase with native editable bar, waterfall, line chart, and 2×2 matrix.
- `scripts/build_starter_deck.py` — Legacy standalone starter generator.
