# Consulting Storyline & Chart Playbook

Pairs the Analyst Academy *"1,000 McKinsey Slides"* chapters with the *"Remove the AI slop"* rules.

---

## 1. Storyline Architecture (Before Opening PowerPoint)

### Use SCQA for the Opening
- **Situation:** The undisputed fact your audience already accepts.
- **Complication:** What changed or broke, creating tension or opportunity.
- **Question:** The specific business question this deck answers.
- **Answer:** Your recommendation in one sentence (becomes the Executive Summary title).

### Apply Horizontal & Vertical Logic
- **Horizontal logic (Ghost Deck test):** Read *only* the slide titles from Slide 2 to the end. They must read like a complete, logical 30-second memo with zero gaps.
- **Vertical logic:** On every slide, the exhibit (chart, table, diagram) must *prove* the title — nothing extra, nothing missing.

### Vary the Rhythm
Avoid dense-dense-dense walls. Alternate:
1. Quiet frame (Executive summary / section anchor)
2. Dense evidence (Chart + sorted table)
3. Visual contrast (Dual ranked comparison)
4. Quiet punch (Single hero metric + 2 implications)
5. Action close (Decision / Ask with owner + deadline)

---

## 2. Action-Title Formulas (Zero Colon Titles, Zero Labels)

| Weak (Label / AI Default) | Strong (Consulting Action Title) |
|---|---|
| `Q2 Delivery Overview` | `North offers the most recoverable late orders, despite South's higher rate` |
| `Revenue: The Path Forward` | `Two enterprise accounts drove 78% of Q3 revenue growth` |
| `Market Challenges` | `Onboarding delays cost three weeks of billable time per new hire` |
| `Next Steps` | `Approve two analysts for North by Friday to cut Q3 late orders to 5%` |

Rules:
- Aim for **8 to 15 words**. One active verb. Specific noun + number when available.
- No colons (`:`), no em-dash pivots (`—`), no generic nouns as titles.

---

## 3. Chart Selection Matrix

Pick the exhibit that matches the **comparison**, never the prettiest visual.

| Question you are answering | Best exhibit | Anti-slop formatting rule |
|---|---|---|
| Which item is largest / smallest? | **Column (`< 7` items) or sorted horizontal bar (`7+` / long labels)** | Sort rationally. Drop redundant Y-axis/gridlines. Accent only #1 or focal bars; mute rest in charcoal/gray. |
| Why do two rankings flip (e.g., count vs rate)? | **Dual ranked bars** | Sort *each* side independently. Add a vertical target reference line. |
| What is the breakdown AND exact math? | **Chart + sorted table** | Chart left, table right, **same row order**, numbers right-aligned, zero row shadows. Omit table if it adds only one `%` column. |
| How did a metric move from A to B? | **Waterfall / bridge** | Gray start/end bars, dashed step connectors, accent only on key drivers. |
| How did composition shift over time for one group? | **Stacked column + CAGR callout** | Gray base + single accent segment, totals above every bar. Never cram 3 small-multiples onto one slide—split into 2 focused slides. |
| How did sentiment / Likert survey answers split? | **Diverging stacked bar (`diverging_bar`)** | Center on positive/negative boundary, sort best→worst, outer totals on both ends, dashed box around focal row. |
| What changed over time (momentum / forecast)? | **Simple line chart (`index = 100` for unequal sizes)** | Direct-label lines at the end; drop floating legend. Mark the first projection with `first_forecast`. Keep the original cutoff on existing charts. See [chart design](chart-design.md). |
| How do 15–40 categories compare without clutter? | **Dot plot / lollipop / dumbbell / slope chart** | Replaces dense bars with minimal ink; dumbbells highlight 2-period deltas, slope charts highlight rank/rate shifts. |
| How are we performing against a target? | **Bullet chart (bars + target line)** | Show actual, target line, and performance context in one compact visual. |
| Where should we focus? | **2x2 or plain comparison table** | No decorative bubbles or rounded card grids. Plain thin gray rules. |
| How did 5+ categories shift Before vs After? | **Grouped vertical columns + `% change` row** | Never use two stacked horizontal bars with connector lines. Gray context (`Before`) vs single accent (`After`), direct labels above every bar, magnitude-shaded `% change` row below. |
| What happened in sequence? | **Horizontal timeline (3–5 steps)** | Real dates/owners/milestones only. Flat markers, zero 3D arrows. |
| One big number proves the point? | **Single hero metric (asymmetric)** | One number large (`68–78pt`) + plain-text context column. Never 4–6 equal KPI tiles. |
| Precision table with scannable patterns? | **Heatmap / RAG status matrix** | Subtle cell tints with meaningful status words (`Ready`, `Follow-up`, `Blocked`) or subtle intensity scale—never redundant color names. |

**Split-slide trigger:** If a slide title joins two independent claims with `"while"` / `"whereas"` or requires 3 small-multiples charts, split it into **two focused single-message slides**.

Never use:
- Dark/busy background photos behind data exhibits (pure white canvas only)
- 3D charts of any kind
- Pie / donut charts with more than 3 slices (best only for a single `%` of whole; otherwise use sorted bars, 100% stacked bar, or waffle grid)
- Full gridlines, heavy borders, or drop shadows on bars
- Zero-value sliver bars (skip drawing the bar fill when value == 0)
- Stacked area charts with 7+ categories (put the largest/most stable series at the bottom)

---

## 4. Layout Catalog Supported by `build_deck.py`

Use these exact `type` keys inside a JSON deck spec:

1. `cover` — Minimal cover (title + short metadata line)
2. `exec_summary` — Numbered plain-text sentence takeaways (no cards)
3. `chart_table` — Sorted horizontal bar chart + matching-order right-aligned table (or omit table for a clean single bar exhibit)
4. `dual_ranked` — Two independently sorted bar charts with optional target line
5. `hero_metric` — Single dominant number + asymmetric right context blocks
6. `comparison_table` — Full-width clean horizontal-rule table (for options, vendors, risks, statuses)
7. `timeline` — Flat milestone sequence with dates, actions, and owners
8. `decision_ask` — Closing slide with concrete actions, owners, right-aligned due dates, and the ask
9. `waterfall` — Native stacked-column bridge chart with dashed step connectors and thin-bar spacer labels
10. `line_chart` — Multi-series trend chart with direct end labels and optional inline point labels
11. `matrix_2x2` — Flat 2×2 prioritization matrix with smart non-overlapping labels
12. `rag_matrix` — Flat status matrix with meaningful words (`Ready`, `Follow-up`, `Blocked`) inside muted tinted cells
13. `grouped_column` — Before-vs-After grouped vertical column chart with direct labels and magnitude-shaded `% change` row
14. `stacked_column` — Two-series stacked column chart with totals above bars and optional right-side CAGR summary
15. `dumbbell` — Connected dot plot (`Before` gray dot → `After` accent dot) with outside labels and right-aligned delta column
16. `bullet` — Compact actual-vs-target executive scorecard with muted performance bands and target marker line
17. `diverging_bar` — Centered diverging Likert/sentiment stacked bar chart with outer totals and dashed focal-row highlight
18. `harvey_matrix` — Flat vendor/option comparison matrix using vector Harvey balls (`0/25/50/75/100`)
19. `swimlane` — Flat horizontal operating-model / process-flow swimlanes (3–5 functional lanes with stage headers, no branches; for decisions, loops or larger flows use the `diagram` layout with [cathrynlavery/diagram-design](https://github.com/cathrynlavery/diagram-design))
20. `driver_tree` — Flat horizontal value-driver / issue decomposition tree (`Root → L1 → L2`) with orthogonal connectors
21. `agenda` — Numbered agenda (decks of 8+ slides); with `current` it becomes a section divider
22. `raci` — Activities × roles with R/A/C/I letters, exactly one `A` per row

Optional fields (tracker, sticker, lead, callouts, Gantt timelines, waterfall bracket and broken axis, hero composition bar, decision facts and criteria) are listed in `references/spec-fields.md`.
