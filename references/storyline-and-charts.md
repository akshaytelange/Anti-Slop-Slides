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
| Which item is largest / smallest? | **Sorted horizontal bar** | Sort descending. Accent only #1 or the focal bar. Mute rest in charcoal/gray. |
| Why do two rankings flip (e.g., count vs rate)? | **Dual ranked bars** | Sort *each* side independently. Add a vertical target reference line. |
| What is the breakdown AND exact math? | **Chart + sorted table** | Chart left, table right, **same row order**, numbers right-aligned, zero row shadows. |
| How did a metric move from A to B? | **Waterfall / bridge** | Gray start/end bars, accent only on the largest driver. |
| What changed over time? | **Simple line chart** | Direct-label lines at the end; drop the floating legend. Highlight one series. |
| Where should we focus? | **2x2 or plain comparison table** | No decorative bubbles or rounded card grids. Plain thin gray rules. |
| How did 5+ categories shift Before vs After? | **Grouped vertical columns + `% change` row** | Never use two stacked horizontal bars with connector lines. Gray context (`Before`) vs single accent (`After`), direct labels above every bar, magnitude-shaded `% change` row below. |
| What happened in sequence? | **Horizontal timeline (3–5 steps)** | Real dates/owners/milestones only. Flat markers, zero 3D arrows. |
| One big number proves the point? | **Single hero metric (asymmetric)** | One number large (`68–78pt`) + plain-text context column. Never 4–6 equal KPI tiles. |

Never use:
- 3D charts of any kind
- Pie / donut charts with more than 3 slices (use a sorted bar instead)
- Full gridlines, heavy borders, or drop shadows on bars
- Zero-value sliver bars (skip drawing the bar fill when value == 0)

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
