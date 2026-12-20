# Batch 2: D1, Q4, B2 (approved)

All images are real renders from LibreOffice. In each before/after image the left side is the Batch 1 code (commit 9fac0f8) and the right side is the new code in the working tree. Q4a, Q4c and Q4d use the same spec on both sides. D1, Q4b and B2 need new spec fields (`sections`, `sticker`, `lead`, `callouts`, `start`/`end`, `bracket`, `axis_from`), so the right side uses the v2 spec. A v2 spec is the v1 spec plus those fields; no title or number changed.

## What changed

| Item | Change | Files |
|---|---|---|
| D1 | **Page furniture.** Optional deck `sections` + slide `section` give a right-aligned tracker in the top margin, with the current section in bold. Optional `sticker` (deck or slide) gives an outlined status label such as "Preliminary" or "Hypothesis" next to it. Optional `footnote` gives a 10 pt line above the source. Covers carry none of these. **Fuller exhibits.** The content area now runs to 6.98 in; chart rows, table rows and decision rows grow to fill it, and bars thicken with the row. **Decision slide.** The ask is a labelled "Ask" row directly under the last action, not a line floating near the footer. **Auditor.** A short text box in the top margin of the right half (the tracker or sticker) is no longer read as an eyebrow (#19). | scripts/build_deck.py, scripts/audit_deck.py, tests |
| Q4 | (a) The 2x2 quadrant label accent follows `highlight_quadrant`. (b) If every timeline step has `start` and `end`, the timeline is drawn as a Gantt on a unit axis (`axis_labels`, or `unit_label` + number), with optional dashed `milestones`. (c) Grouped-column % change values are plain bold text, with only the largest change in the accent; the ovals are gone. (d) The due-date column widens to fit the longest date (1.85 to 3.2 in). | scripts/build_deck.py, tests |
| B2 | Optional `lead`: one 15 pt sentence under the title rule; the content moves down to make room. Optional `callouts: [{"target", "text"}]` on `chart_table` and `dual_ranked` bars: a thin leader and one line of accent text after the value label. Waterfall `bracket`: a vertical bracket from the start level to the end bar, labelled with the gap and its share. Waterfall `axis_from`: starts the value axis above zero, draws break marks on the start and total bars, adds "Value axis starts at X, not zero." to the note, and raises an error if the value would cut a lever bar. | scripts/build_deck.py, tests |

### Differences from what REVIEW.md and my Batch 2 proposal said

- **D1 is partial.** I proposed a 12-column grid, a larger exhibit area, a tracker, exhibit headers, a sticker and footnote markers. Built: the tracker, the sticker, the footnote line and the larger exhibit area. **Not built:**
  - **Exhibit numbering ("Exhibit 3").** It needs a deck-level counter and conflicts with the chart heading line, which already names the exhibit.
  - **Superscript footnote markers.** These need run-level markup in every text field.
  - **A formal 12-column grid.** The existing fixed margins stayed.
- **Empty lower areas remain on four layouts:** hero metric (brief 4 S3, brief 6 S4), timelines without dates (brief 5 S5), exec summaries, and decision slides with only two or three rows. Moving the ask up exposed the empty space on decision slides that the floating ask used to hide.
- **The lead is ink, not muted grey.** REVIEW.md said 15 pt muted. In the renders, muted grey at that size read as a caption rather than the "so what", so it is ink.
- **Callouts work on bar charts only.** REVIEW.md also listed waterfall and line charts. The waterfall gets the bracket instead; line-chart callouts are not built.
- **The auditor exemption overlaps item B4** (tracker false alarms). Without it, the Batch 1 auditor scores the v2 decks 0 to 55 REVIEW, every finding being "#19 Eyebrow above title" on the tracker or sticker (table below). I put the exemption here because D1 cannot ship without it. Commit it with D1, or hold D1 for B4: your call.
- **One bug found while writing the test, and fixed.** A callout on the longest bar overlapped the value label's text box, because the box was wider than its text. The brief decks did not trigger it. The test deck did (the audit flagged a #29 overlap), so callout rows now size the value box to its text.

## Images

| File | Shows |
|---|---|
| `before_after/d1_page_anatomy.png` | Tracker, sticker, fuller exhibit (brief 2 S3) |
| `before_after/d1_brief1_deck.png` | Whole brief 1 deck, v1 vs v2 |
| `before_after/q4a_matrix_accent.png` | Same spec; accent moves to the named quadrant |
| `before_after/q4b_gantt.png` | Even columns vs Gantt to scale (brief 6 S3) |
| `before_after/q4c_no_pills.png` | Same spec (synthetic probe); ovals become plain text |
| `before_after/q4d_due_and_ask.png` | Same spec (brief 4 v0 S4); due date on one line, ask attached |
| `before_after/b2a_lead_callout.png` | Lead-in and callout (brief 1 S3) |
| `before_after/b2b_waterfall_bracket.png` | Bracket and broken axis (brief 2 S4) |

## Audit and critic, v1 vs v2

| Deck | v1 audit (Batch 1 code) | v2 audit (new code) | Open items | Critic v1 | Critic v2 |
|---|---|---|---|---|---|
| Brief 1 | 100 DRAFT | 100 DRAFT | 8 | 85 | 85 |
| Brief 2 | 100 DRAFT | 100 DRAFT | 5 | 100 | 100 |
| Brief 3 | 100 DRAFT | 100 DRAFT | 7 | 66 | 66 |
| Brief 4 | 100 DRAFT | 100 DRAFT | 7 | 100 | 100 |
| Brief 5 | 100 DRAFT | 100 DRAFT | 4 | 58 | 58 |
| Brief 6 | 100 DRAFT | 100 DRAFT | 6 | 85 | 85 |

The v2 decks have no findings at all, so every open item is a missing owner, date or cost. Titles are identical to v1, so the critic scores do not move and the title-only test is still 6/6. Batch 2 changes the page, not the storyline.

The same v2 pptx files under the Batch 1 auditor score 0, 0, 0, 55, 0 and 55, all REVIEW, and every finding is "#19 Eyebrow above title" on the tracker or sticker. The new auditor's furniture exemption brings them to 100.

## Regression checks

- **Same specs, Batch 1 code vs new code, both audited with the new auditor:**
  - v0 specs: identical, except brief 4 goes from 97 to 100 because the due date no longer overflows (Q4d). Brief 5 v0 is still BLOCKED by its two pre-existing label overlaps on slide 4.
  - v1 specs plus the unsorted-bars probe: identical, all 100.
  - Examples: `csv_spec` 100 DRAFT, `q2_delivery_spec` 100 READY, `q2_showcase_v2_spec` 100 READY, all identical.
  - The grouped-column probe is 100 READY on both.
- **Visual check under the new code (v1 briefs 3 and 4, and the three examples; contact sheets only):** rows and bars are taller and the ask sits under the actions. No overlaps, clipping or new wraps were seen.
- **The v2 specs fail on the Batch 1 code**, as expected: its timeline has no Gantt mode and steps without `when` raise KeyError.
- **ChatGPT decks:** the old and new auditor give identical scores (91, 76, 91, 67, 88, 10). Their left-aligned eyebrows are still flagged, because the exemption only covers short boxes in the top margin of the right half.
- **CLI, all run on the new code:**
  - `build_deck.py` with all 4 themes, on the showcase example and on brief 2 v2
  - `audit_deck.py` plain, `--json`, `--final`, `--strict` and `--no-cover`
  - `critic_storyline.py` plain and `--json`
  - `fix_deck.py --strip-shadows --remove-edge-strips`
  - `render_slides.py --wireframe --sheet --width`
  - `csv_to_spec.py` with `--metric/--label/--direction`, then a build
  - `extract_theme.py --dry-run`
  - `build_starter_deck.py --help`
  
  All ran. `--final` exits 1 on a deck with open items, as designed.
- **JSON keys:** `audit_deck.py --json` returns the same 17 keys as after Batch 1.
- **Tests:** 18/18 pass: the 15 from Batch 1, plus 3 new tests, one per item, each committed with its item. Together they cover:
  - tracker position and bold section, sticker placement, lead and footnote placement, content below the lead
  - callout colour and position
  - the waterfall axis note, bracket labels, and the error on a bad `axis_from`
  - Gantt bar length matching duration, and the milestone
  - the 2x2 accent label, and no ovals in grouped columns
  - due-column width, and the ask under the actions
  - a 100 READY audit, so the furniture is not read as an eyebrow

## Partner red-pen on v2 (same reviewer, same standard)

| Brief | v1 | v2 | Cleared in v2 | Still open |
|---|---|---|---|---|
| 1 | 9 | 8 | the plan slide's empty lower area (now a Gantt) | exec summary lower third; owners and dates; North capacity cost; accent on a table cell; the floating ask is fixed but the decision slide's lower third is now visibly empty |
| 2 | 8 | 7 | zero-based slivers; no total bracket | one-off costs; route optimisation unmapped; empty decision lower third (replaces the floating ask); new: a gap between the waterfall heading and the plot |
| 3 | 5 | 4 | the bar chart's empty lower third on S3 | decision conditional on missing data; owners and dates |
| 4 | 6 | 6 | none | meeting date; Procurement impact unknown; empty lower half on the hero slide; owners |
| 5 | 5 | 4 | 2x2 accent label | High/Low text where Harvey balls fit; waves without triggers or dates; owners |
| 6 | 6 | 5 | timeline not to scale | weak hero exhibit; owners; empty decision lower third (replaces the floating ask) |
| **Total** | **39 / 32 = 1.22** | **34 / 32 = 1.06** | | |

These counts are my judgement as reviewer. Batch 1 did not save its 39 comments as a numbered list, so this recount works from its "what is left" column. A comment that changed form (floating ask, then an empty area) still counts once. Data gaps still count.
