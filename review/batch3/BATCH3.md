# Batch 3: D1 follow-up, B5, Q5 (approved)

All images are real LibreOffice renders. In each before/after image the left side is the Batch 2 code (commit c6b82a8) and the right side is the new code in the working tree.

- **D1 follow-up** needs new optional spec fields. Its right side uses the v3 spec: the v2 spec plus those fields, with no title changed.
- **Q5** changes the examples and the CSV converter. Its left side is the old example (or the old converter's output) built with the old code.

## What changed

| Item | Change | Files |
|---|---|---|
| D1 follow-up | Fills the four empty lower areas that Batch 2 left open:<br>• **Exec summary `ask`:** the ask sits apart at the foot of the page, under a rule and a "Decision needed" label, instead of as the last numbered finding.<br>• **Hero `metric_bar`:** a 100% bar under the big number; only the highlighted parts take the accent. Labels sit under the segments when they fit on one line; otherwise they go in a list below.<br>• **Timeline step `trigger`:** a "Starts when" line under each undated step; the block is centred vertically.<br>• **Decision `facts`:** up to four value + label pairs under "What the decision rests on". If they do not fit, the builder drops them and prints a warning, so they never overlap the actions.<br>• **Dumbbell:** when the before and after labels are the same, only one is drawn. | scripts/build_deck.py, tests |
| B5 | Critic (`critic_storyline.py`), four new MEDIUM checks:<br>• **Repeated exhibit:** the same bar data on two slides.<br>• **Repeated message:** the same two or more names in the titles of three or more analysis slides.<br>• **Unsupported recommendation:** the name in the closing title never leads an analysis title.<br>• **Overall status not in a title:** a status matrix or note gives an overall status that no title states.<br>"Unquantified title" now stays quiet on hypothesis decks (`hypothesis: true` or a "Hypothesis" sticker) and on slides that carry [DATA NEEDED] or [SOURCE NEEDED]. | scripts/critic_storyline.py, tests |
| Q5 | **Examples.**<br>• Showcase S4: the invented "illustrative" weekly trend becomes a dumbbell of the real rate against the 5% target.<br>• Showcase S5: the 2x2 points are placed by the data, with scaled axes.<br>• Showcase and delivery S3: the title carries 360 and 18%.<br>• Delivery S4: the left side shows order volume instead of repeating S3's excess bars.<br>• Delivery S5: the third "72%" slide becomes a waterfall from 2,530 to 1,670.<br>**CSV converter.**<br>• New `--target` flag: draws a target line instead of average lines.<br>• The rate note gives the volume-weighted rate: 7.4%, not the unweighted 8.3%. The converter finds the numerator and denominator columns itself.<br>• Thousands separators and the source's decimals are kept.<br>• Titles carry numbers. The hero slide names the top two and gets a composition bar.<br>• Text says "sites" instead of "rows"; "Rank flip detected" and "(editable chart)" are gone. | examples/*.json, scripts/csv_to_spec.py, tests |

### Differences from what REVIEW.md proposed

- **Q5, showcase S4.** REVIEW suggested a scenario table (the network rate if 2, 3 or 4 sites are fixed). Slide 3 of the same deck already has that scenario as a waterfall (2,530 to 1,670), so S4 shows the gap to target per site instead.
- **Q5, "merge the repeated slides".** I replaced the repeated slides instead of merging them, so `q2_delivery_spec` keeps 7 slides. S4 and S5 now carry new evidence: volume, and the scenario.
- **B5 does not catch everything REVIEW claimed.** REVIEW said v0 briefs 1 and 6 repeat one message on three slides.
  - Brief 1 v0 is now flagged, as a repeated exhibit (S3 and S4 chart the same bars).
  - **Brief 6 v0 is not flagged.** The repeated point ($1.1M, 4 hires, 8 people) sits on the exec summary (S2), the timeline (S3) and the decision slide (S5). The check counts only analysis slides, because an exec summary and a decision slide are meant to restate the answer, so one analysis slide is not enough to trigger it.
- **The repeated-exhibit and overall-status checks need the JSON spec.** On a .pptx the critic cannot read the chart data, so these checks do not run on the ChatGPT decks.
- **The scenario2 test changed.** One existing test asserted the old wording "Other (4 rows)". It now expects "Other (4 sites)". No other existing assertion changed.

## Images

| File | What it shows |
|---|---|
| `before_after/d1f_exec_ask.png` | Brief 1 S2: the ask moved out of the numbered list to a labelled band at the foot |
| `before_after/d1f_decision_facts.png` | Brief 4 S4: facts strip under the actions |
| `before_after/d1f_hero_bar.png` | Brief 4 S3: $0.3M shown against the $3.2M budget |
| `before_after/d1f_timeline_triggers.png` | Brief 5 S5: "Starts when" triggers on undated waves |
| `before_after/q5_showcase_dumbbell.png` | Showcase S4: invented trend replaced by real rate vs target |
| `before_after/q5_showcase_matrix.png` | Showcase S5: 2x2 points placed by the data |
| `before_after/q5_delivery_s4_s5.png` | Delivery S4 and S5: one exhibit per message |
| `before_after/q5_csv_deck.png` | CSV converter, whole deck, old vs new |

## Title changes (storyline)

The v3 briefs keep every v2 title. The examples changed:

| Deck / slide | Before | After |
|---|---|---|
| Showcase S2, Delivery S3 | North offers the most recoverable late orders, despite South's higher rate | North offers 360 recoverable late orders, the most, despite South's higher 18% rate |
| Showcase S4 (line → dumbbell) | Illustrative weekly trend shows North recovery drives most network gains | Four of six sites miss the 5% target, South by 13 points |
| Showcase S5 | Prioritize North and South first while keeping Central and East on watch | North and South hold 620 of 860 excess late orders; Central and East can wait |
| Delivery S4 | Ranking by count puts North first while ranking by rate puts South first | North has the most orders (12,000) while South has the highest late rate (18%) |
| Delivery S5 (hero → waterfall) | North and South together account for 72% of all recoverable late orders | Bringing four late sites to 5% removes 860 late orders, 34% of the Q2 total |
| CSV S3 | North ranks first in excess ahead of South | North has the most excess at 360, 42% of the 860 total |
| CSV S4 | North leads excess, while South leads rate | North has the most orders (12,000) while South has the highest rate (18%) |
| CSV S5 | Top two sites drive 72% of total excess | North and South hold 72% of total excess |

## Critic, old code vs new code (partner score; checks that fired)

| Deck | Old critic | New critic |
|---|---|---|
| v0 brief 1 | 70 · owner, deadline | 62 · owner, deadline, **repeated exhibit** |
| v0 brief 2 | 96 · unquantified title | 100 · none (that slide carries [DATA NEEDED]) |
| v0 brief 3 | 70 · owner, deadline | 62 · owner, deadline, **unsupported recommendation** |
| v0 brief 4 | 100 · none | 92 · **overall status not in a title** |
| v0 brief 5 | 58 · owner, deadline, unquantified ×3 | 62 · owner, deadline, unquantified ×2 |
| v0 brief 6 | 77 · long title, owner, unquantified | 77 · same (repetition sits on exec and decision slides, which the check skips) |
| v3 brief 1 | 85 · owner | 85 · owner |
| v3 brief 2 | 100 | 100 |
| v3 brief 3 | 66 · owner, deadline, unquantified | 70 · owner, deadline |
| v3 brief 4 | 100 | 100 |
| v3 brief 5 | 58 · owner, deadline, unquantified ×3 | 70 · owner, deadline (hypothesis deck) |
| v3 brief 6 | 85 · owner | 85 · owner |
| q2_delivery_spec, old example (before Q5) | 100 | 76 · **repeated exhibit** (S3/S4), **repeated message** (S3–S5), unquantified ×2 |
| q2_delivery_spec, new example | 100 | 100 |
| q2_showcase_v2_spec, old example | 96 · pyramid opening | 80 · pyramid opening, two claims, unquantified ×3 |
| q2_showcase_v2_spec, new example | 96 · pyramid opening | 96 · pyramid opening |
| CSV deck, `--target 5` | 70 · owner, deadline | 70 · owner, deadline |
| ChatGPT 01–06 (.pptx) | 66 / 62 / 70 / 70 / 46 / 65 | identical |

How to read the table:
- The new checks lower the v0 scores where a partner would object: briefs 1, 3 and 4.
- Three scores rise because "Unquantified title" no longer double-counts slides that are waiting for data: v0 brief 2 S5, brief 3 S4 and brief 5 S2. Each of those slides carries a [DATA NEEDED] placeholder that the auditor already lists as an open item. v0 brief 5 S4 has no placeholder and is still flagged.
- The v3 briefs now fail only on missing owners and deadlines. Those are real gaps in the briefs, and the skill must not invent them.

## Regression checks

**Builds and audits.**
- Every v0, v1, v2 and v3 spec, both examples and the two probe specs built with the old and the new code, with no build failure.
- Audits are identical, old vs new, for every deck: score, ship status, open items and issues.

| Specs | Audit result |
|---|---|
| v3 briefs | all 100 DRAFT (open items 8 / 5 / 7 / 7 / 4 / 6) |
| examples | 100 READY |
| v0 | unchanged (brief 1 97, brief 5 70 BLOCKED as before) |

**Pixel diff, old code vs new code.**
- Every v0, v1 and v2 spec, and `q2_delivery_spec`, renders pixel-identical.
- The only changed pixels: showcase S4 (the dumbbell's duplicate "5%" label) and, in the v3 specs, exactly the slides that use the new fields.
- Rendering five decks in parallel made LibreOffice fall back to the wireframe preview on some old renders. Those renders were redone one deck at a time before this diff.

**CLI.**

| Command | Result |
|---|---|
| `build_deck.py` with all four themes | builds; each audits 100 DRAFT |
| `audit_deck.py` plain / `--json` / `--final` | exit 0 / 0 / 1 (expected: the deck is a DRAFT) |
| `critic_storyline.py` on a spec and on a .pptx, with and without `--json` | exit 0; JSON keys unchanged (`file, issues, partner_score, slides_count, storyline, verdict`) |
| `fix_deck.py --out` | exit 0 |
| `render_slides.py --wireframe` | exit 0 |
| `csv_to_spec.py` with the old flags (`--label`, `--metric`, `--direction`), with no flags, and with the new `--target 5` | exit 0; each builds and audits 100 DRAFT |
| `extract_theme.py --name probe --dry-run` | exit 0; themes.json untouched |
| `build_starter_deck.py --help` | exit 0 |

**Tests.** 21/21 pass. Two tests are new:
- `test_batch3_d1_followup_ask_band_metric_bar_facts_and_triggers`
- `test_batch3_q5_csv_target_weighted_rate_and_plain_wording`

The B5 test (`test_batch3_b5_critic_redundancy_support_status_and_no_data`) was already added during development.

## Partner red-pen on v3 (same reviewer, same standard)

| Brief | v2 | v3 | Cleared in v3 | Still open |
|---|---|---|---|---|
| 1 | 8 | 6 | exec summary lower third (ask band); decision slide lower third (facts) | owners and dates; North capacity cost; accent on a table cell; and the rest of the v2 list |
| 2 | 7 | 6 | empty decision lower third | one-off costs; route optimisation unmapped; gap between the waterfall heading and the plot |
| 3 | 4 | 4 | none (facts added, but no comment was about space) | decision conditional on missing data; owners and dates |
| 4 | 6 | 5 | empty lower half on the hero slide | meeting date; Procurement impact unknown; owners |
| 5 | 4 | 4 | waves without triggers | High/Low text where Harvey balls fit; owners; **newly counted:** the decision slide's lower half is empty (no data means no facts strip) |
| 6 | 5 | 4 | empty decision lower third | weak hero exhibit (still no bar: the composition is not known); owners |
| **Total** | **34 / 32 = 1.06** | **29 / 32 = 0.91** | | |

These counts are my judgement as reviewer.

## Honest notes

- **Facts restate earlier numbers.** The facts strip repeats numbers the reader has already seen. That is the convention for a decision page, but it adds no new evidence.
- **Timelines are balanced, not filled.** Centring the timeline balances the white space; it does not remove it. Brief 5 S5 still has white above and below the block.
- **Brief 5's decision slide and brief 6's hero slide are still sparse.** I left them sparse rather than invent data to fill them.
- **The CSV dual chart can still repeat.** The new layout applies only when the CSV has a rate column whose numerator and denominator are both present. A generic CSV without that pair still repeats the count chart on the left of the dual slide.
- **The showcase 2x2 points were hand-placed before.** Q5 fixes this too: the new points are data-scaled, which moves South into "Act first".
