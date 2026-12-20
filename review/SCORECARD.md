# Scorecard

Measured on the six fixed briefs. v0 = decks built by following SKILL.md as written, with the code on `main` at commit `e12b664`. Specs: `review/v0/specs/`. Raw audit and critic output: `review/v0/audit/`. Renders: LibreOffice 7 headless (Calibri is substituted by the metric-compatible Carlito font).

| Metric | Target | v0 | Batch 1 | Batch 2 | Batch 3 | Batch 4 | Batch 5 | Final |
|---|---|---|---|---|---|---|---|---|
| Partner red-pen comments per slide | lower | **2.47** (79 / 32) | **1.22** (39 / 32) | **1.06** (34 / 32) | **0.91** (29 / 32) | **0.84** (27 / 32) | **0.81** (26 / 32) | **0.81** (26 / 32), from 2.47 |
| Title-only read test (decks that pass) | 6 / 6 | **4 / 6** | **6 / 6** | **6 / 6** (titles unchanged) | **6 / 6** (brief titles unchanged) | **6 / 6** (titles unchanged) | **6 / 6** (brief 6 S4 title rewritten; still PASS) | **6 / 6**, from 4 / 6 |
| Skill-built decks at READY | 6 / 6 | **0 / 6** (all BLOCKED) | **0 / 6 READY, 6 / 6 DRAFT** (only owner/date/data gaps left; READY needs the user's answers) | 0 / 6 READY, 6 / 6 DRAFT (no findings; open items only) | 0 / 6 READY, 6 / 6 DRAFT (no findings; open items only) | 0 / 6 READY, 6 / 6 DRAFT (open items only) | 0 / 6 READY, 6 / 6 DRAFT (open items only) | 0 / 6 READY, **6 / 6 DRAFT** (clean; only owner/date/data gaps that need the user), from 0 / 6 (all BLOCKED) |
| Mean audit score of skill-built decks | higher | **4.5 / 100** | **100 / 100** | **100 / 100** | **100 / 100** | **100 / 100** | **100 / 100** | **100 / 100**, from 4.5 |
| Render defects (overflow, overlap, clipped, unreadable) | 0 | **2** | **0** | **0** (the 2x2 accent colour bug is also fixed) | **0** | **0** | **0** | **0**, from 2 |
| Math errors in titles | 0 | **0** | **0** | **0** | **0** | **0** | **0** | **0** |
| Invented statistics in brief 5 | 0 | **0** | **0** | **0** | **0** (and the shipped showcase example no longer charts an invented trend) | **0** | **0** | **0** |
| Consulting archetypes supported (of 16) | higher | **5 full + 2 partial** | 5 full + 2 partial (no change) | **6 full + 3 partial** (Gantt; tracker partial) | 6 full + 3 partial (no change in count; hero, decision and undated timeline layouts fuller) | **8 full + 2 partial** (RACI, agenda) | 8 full + 2 partial (no change) | **8 full + 2 partial**, from 5 full + 2 partial |
| Agent steps from brief to READY deck | fewer | **READY not reachable** (6 manual steps, no loop) | **8-step loop; DRAFT in 2 build rounds** on every brief | unchanged | unchanged | unchanged | unchanged | 8-step loop; DRAFT in 2 build rounds |
| Tests in repo | pass | **14 / 14 pass** (2.0 s, Linux only) | **15 / 15 pass** (2.0 s, Linux only) | **18 / 18 pass** (2.3 s, Linux only) | **21 / 21 pass** (2.8 s, Linux only) | **24 / 24 pass** (3.4 s locally; CI on Ubuntu, Windows, macOS: see Batch 4 notes) | **25 / 25 pass** (CI on Ubuntu, Windows, macOS) | **64 / 64 pass** on Ubuntu, Windows, macOS (CI, pytest; includes the stress suite from the stress-test round), from 14 / 14 on Ubuntu |

A separate stress test (synthetic labelled corpus, hostile data, fixer safety, invalid files, timing) is in [`tests/STRESS_TEST_REPORT.md`](../tests/STRESS_TEST_REPORT.md); its summary is at the end of this file.

## 1. Partner red-pen comments per slide (v0)

Same bar for every slide: storyline (does the title argue, does the body prove it), exhibit craft (chart choice, sorting, labels, accent, units, annotation), visual system (grid, density, consistency), and whether the slide could go in front of the client tomorrow. Covers are counted but only get comments for real problems.

| Brief | Slides | Comments by slide | Total | Per slide |
|---|---|---|---|---|
| 1 Late orders | 6 | 0, 3, 4, 3, 3, 3 | 16 | 2.67 |
| 2 Cost reduction | 6 | 0, 3, 3, 4, 4, 3 | 17 | 2.83 |
| 3 Market entry | 5 | 0, 3, 3, 3, 3 | 12 | 2.40 |
| 4 ERP SteerCo | 4 | 1, 3, 3, 3 | 10 | 2.50 |
| 5 GenAI (no data) | 6 | 0, 2, 3, 4, 2, 2 | 13 | 2.17 |
| 6 Analytics roadmap | 5 | 0, 3, 3, 2, 3 | 11 | 2.20 |
| **All** | **32** | | **79** | **2.47** |

The comment text for each slide is in REVIEW.md, section 4.

## 2. Title-only read test (v0)

Read only the titles. Does the argument stand on its own, with the ask at the end?

**Brief 1: PASS** (but slides 3 and 4 make the same point twice)
1. Q2 Late Orders by Site
2. Fixing North, South and Central first removes 780 of 860 excess late orders
3. North holds 360 excess late orders, the most of any site
4. South has the worst late rate at 18% but less volume than North
5. A Q3 plan fixes North capacity first, then South root causes
6. Approve North capacity and a South review to reach 5% by Q3 end

**Brief 2: FAIL.** The ask is "approve phase 1", and no title says what phase 1 is or what it costs.
1. Logistics Cost Reduction
2. Three initiatives cut logistics cost by $6.5M a year, 13.5% of the $48M base
3. Freight is $22M, nearly half of the $48M logistics cost base
4. The three levers take annual cost from $48.0M to $41.5M
5. Freight renegotiation delivers the most savings of the three initiatives
6. Approve phase 1 in Q1 to start capturing the $6.5M annual savings

**Brief 3: FAIL.** No title gives a reason for Thailand; slide 3's title argues for Indonesia.
1. Premium Pet Food in Southeast Asia
2. A $2.4B market growing 9% a year justifies entry, starting in Thailand
3. Indonesia is the largest market at $0.9B, Thailand second at $0.6B
4. Three competitors control 55% of the market
5. Approve a Thailand-first entry plan for the $0.6B market

**Brief 4: PASS** (overall amber status never appears in a title)
1. ERP Programme Steering Committee
2. Integration is blocked with 3 of 11 interfaces failing, putting 1 March at risk
3. The programme has spent $2.9M of its $3.2M budget, leaving $0.3M
4. Approve 3 extra integration developers for 6 weeks to protect go-live

**Brief 5: PASS** as a hypothesis storyline (no title is evidenced, which is correct for a no-data brief)
1. Generative AI and the Consulting Industry
2. Generative AI will shift consulting work from analysis toward judgement within three years
3. Research and drafting change most, client relationships change least
4. Firms should first automate high-volume, low-judgement work
5. Change arrives in three waves over the next three years
6. Decide where to pilot AI-first delivery before competitors reset prices

**Brief 6: PASS** (slides 2, 3 and 4 restate the same three phases)
1. Central Analytics Team Roadmap
2. A $1.1M first year builds the platform, ships three use cases and grows the team to 8
3. Three phases take the team from 4 hires to 8 people in 12 months
4. Each phase has a clear output that the next phase depends on
5. Approve the $1.1M year-one budget and the first 4 hires

## 3. Audit score and ship status

| Deck | Audit score | Ship status | FLOOR findings that are only `[DATA NEEDED]` | Storyline critic |
|---|---|---|---|---|
| v0 brief 1 | 0 | BLOCKED | 7 of 7 | 70 |
| v0 brief 2 | 10 | BLOCKED | 6 of 6 | 96 |
| v0 brief 3 | 10 | BLOCKED | 6 of 6 | 70 |
| v0 brief 4 | 7 | BLOCKED | 6 of 6 | 100 |
| v0 brief 5 | 0 | BLOCKED | 12 of 14 (2 are real label overlaps) | 58 |
| v0 brief 6 | 0 | BLOCKED | 7 of 7 | 77 |
| Repo example q2_delivery | 100 | READY | n/a | 84 |
| Repo example q2_showcase_v2 | 100 | READY | n/a | 84 |
| CSV path (csv_to_spec.py on repo CSV) | 40 | BLOCKED | 4 of 4 | 58 |

Reference only (not skill-built, private corpus, never committed): the six ChatGPT baseline decks score 91, 76, 91, 67, 88 and 10 (READY, READY, READY, REVIEW, READY, BLOCKED). The one BLOCKED deck is blocked by a false-positive overlap. The auditor rates the outside AI decks far above the skill's own output, because it punishes honest gaps harder than anything else.

## 4. Render defects (v0)

2, both on brief 5 slide 4 (2x2): "Client advice" and "Problem framing" labels crowd each other, and "Data analysis" touches the quadrant label. Not counted as defects but logged in REVIEW.md: 9 of 26 content slides get the two-line title band for a one-line title, so the title rule jumps between two heights across the deck.

## 5. Math errors in titles (v0)

0. Every number in every v0 title traces to the brief. The auditor raised one "verify title number" on brief 1 slide 2 (860): that total is correct but sits on slide 3, not slide 2.

## 6. Invented statistics in brief 5

v0: 0. Every gap is a `[DATA NEEDED]` placeholder.
ChatGPT baseline (reference): 4 statistics brought in from outside the brief, each with a citation. I could not verify those citations from this environment, so I count them as "not from the brief", not as "false".

## 7. Archetype coverage (builder)

| Archetype | Supported? | How |
|---|---|---|
| Driver tree | Yes | `driver_tree` |
| Harvey-ball table | Yes | `harvey_matrix` |
| Process flow | Yes | `swimlane` |
| Before / after | Yes | `grouped_column`, `dumbbell` |
| Benchmarking table | Yes | `comparison_table` |
| Issue tree | Partial | `driver_tree` with labels only; no MECE question framing |
| Appendix table | Partial | `comparison_table`; no dense mode, no paging |
| Gantt / roadmap with workstreams | No (Batch 2: Yes) | `timeline` is a single row, not to scale. Batch 2: steps with `start`/`end` draw a to-scale Gantt with milestones |
| Marimekko | No | (a Marimekko .pptx sits in examples_pptx but the builder cannot make one) |
| RACI | No (Batch 4: Yes) | Batch 4: `raci`, one A per row enforced |
| Org chart | No | |
| Scatter / bubble | No | `matrix_2x2` plots dots on an unscaled 0-100 grid |
| Tornado | No | |
| Quote | No | |
| Agenda / tracker | No (Batch 2: Partial; Batch 4: Yes) | and the auditor flags trackers as eyebrows. Batch 2: section tracker on every page, auditor exemption. Batch 4: `agenda` page and divider |
| Ghost-deck page | No | |

## 8. Agent steps from brief to READY

SKILL.md describes 4 steps, which become 6 actions: write DECK.md, write the JSON spec, build, audit, render, walk the checklist. The storyline critic is listed under resources but is not in the workflow. There is no instruction to look at the rendered PNGs, no fix loop and no stop rule. READY was reached on 0 of 6 briefs, because any brief without named owners and dates leaves placeholders that block shipping. The only way to READY is to invent owners and dates, which the skill also forbids.

## 9. Tests

14 tests, all pass (`python -m pytest tests -q`, 2.0 s). CI runs `unittest` on Ubuntu with Python 3.12 only. No Windows or macOS job, no render test, no test of the six briefs.

## Batch 1 (Q1, Q2, B1, Q3)

Batch 1 decks (v1) were written by following the new Deck Loop in SKILL.md and built with the new code. Specs: `review/batch1/specs/`. Full evidence, audit output, the v0 vs v1 title lists and regression results: `review/batch1/BATCH1.md`.

| Deck | Audit (v1) | Critic v0 to v1 | Red-pen v0 to v1 | Title test |
|---|---|---|---|---|
| Brief 1 | 100 DRAFT (8 open items) | 70 to 85 | 16 to 9 | PASS, and slides 3 and 4 no longer repeat |
| Brief 2 | 100 DRAFT (5) | 96 to 100 | 17 to 8 | PASS: the ask says phase 1 needs approval in Q1 with scope and one-off cost confirmed first |
| Brief 3 | 100 DRAFT (7) | 70 to 66 | 12 to 5 | PASS: a slide names the three criteria Thailand-first rests on |
| Brief 4 | 100 DRAFT (7) | 100 to 100 | 10 to 6 | PASS: overall amber is in the first title |
| Brief 5 | 100 DRAFT (4) | 58 to 58 | 13 to 5 | PASS as a hypothesis deck; every claim lists the data that would test it |
| Brief 6 | 100 DRAFT (7) | 77 to 85 | 11 to 6 | PASS |

Notes:
- The critic's remaining HIGH items are all missing owners or dates. Brief 3 drops 4 points because its new evidence slide has no number in its title, and brief 5 keeps three "unquantified title" flags on a no-data deck. Fixing that is item B5.
- Red-pen counts are the reviewer's judgement, applied the same way to v0 and v1. Data gaps still count as comments.
- Render defects: the audit finds no overlap or overflow in v1. The 2x2 quadrant-label accent bug (Q4) is still visible on brief 5 slide 4. It is a colour bug, not an overlap, so it is not counted here.
- Still failing the step 6 visual checklist: several layouts leave the bottom third empty (exec summary, timeline, hero metric, decision). That needs new layouts (D1).
- Old auditor vs new auditor on the same v0 decks: 0, 10, 10, 7, 0, 0 BLOCKED become 97, 100, 100, 97, 70, 100. Brief 5 stays BLOCKED for its two real overlaps. The ChatGPT decks score the same as before.

## Batch 2 (D1, Q4, B2)

Batch 2 decks (v2) are the v1 specs plus the new optional fields (`sections`, `sticker`, `lead`, `callouts`, Gantt `start`/`end`, waterfall `bracket` and `axis_from`). Titles and numbers are unchanged. Specs: `review/batch2/specs/`. Full evidence: `review/batch2/BATCH2.md`.

| Deck | Audit (v2) | Critic | Red-pen v1 to v2 | Title test |
|---|---|---|---|---|
| Brief 1 | 100 DRAFT (8 open items) | 85 | 9 to 8 | PASS |
| Brief 2 | 100 DRAFT (5) | 100 | 8 to 7 | PASS |
| Brief 3 | 100 DRAFT (7) | 66 | 5 to 4 | PASS |
| Brief 4 | 100 DRAFT (7) | 100 | 6 to 6 | PASS |
| Brief 5 | 100 DRAFT (4) | 58 | 5 to 4 | PASS |
| Brief 6 | 100 DRAFT (6) | 85 | 6 to 5 | PASS |

Notes:
- D1 is partial. The tracker, sticker, footnote and fuller exhibit area are built. Exhibit numbering, footnote markers and a 12-column grid are not.
- Hero-metric, undated-timeline, exec-summary and short decision slides still leave empty lower areas. Moving the ask up exposed this on decision slides, so those comments changed form rather than disappearing.
- The Batch 1 auditor scores the v2 decks 0 to 55 REVIEW, every finding being the tracker or sticker read as an eyebrow. The furniture exemption, which overlaps item B4, gives 100.
- Same specs, Batch 1 code vs Batch 2 code: identical audits, except v0 brief 4 goes from 97 to 100 (the due date no longer overflows). The ChatGPT decks score the same as before.
- Red-pen counts are the reviewer's judgement. Batch 1's comments were not saved as a list, so the v2 recount works from the Batch 1 "what is left" column.

## Batch 3 (D1 follow-up, B5, Q5)

Batch 3 decks (v3) are the v2 specs plus the new optional fields (exec `ask`, hero `metric_bar`, timeline `trigger`, decision `facts`). Brief titles are unchanged; the example titles changed (see BATCH3.md). Specs: `review/batch3/specs/`. Full evidence: `review/batch3/BATCH3.md`.

| Deck | Audit (v3) | Critic (new critic) | Red-pen v2 to v3 | Title test |
|---|---|---|---|---|
| Brief 1 | 100 DRAFT (8 open items) | 85 | 8 to 6 | PASS |
| Brief 2 | 100 DRAFT (5) | 100 | 7 to 6 | PASS |
| Brief 3 | 100 DRAFT (7) | 70 | 4 to 4 | PASS |
| Brief 4 | 100 DRAFT (7) | 100 | 6 to 5 | PASS |
| Brief 5 | 100 DRAFT (4) | 70 | 4 to 4 | PASS |
| Brief 6 | 100 DRAFT (6) | 85 | 5 to 4 | PASS |

Notes:
- The remaining critic issues on v3 are missing owners and deadlines only; the briefs do not give them.
- The new critic lowers v0 briefs 1, 3 and 4 (repeated exhibit, unsupported recommendation, overall status) and the old q2_delivery example (100 to 76). It does not catch the repetition in v0 brief 6, which sits on exec and decision slides that the check skips.
- Three scores rise because "Unquantified title" no longer double-counts slides that carry [DATA NEEDED].
- Same specs, Batch 2 code vs Batch 3 code: identical audits; v0, v1 and v2 specs render pixel-identical. The ChatGPT decks score the same under the auditor and the critic.
- Red-pen counts are the reviewer's judgement. Brief 5's empty decision lower half is newly counted in v3.

## Batch 4 (D1 finish, cross-OS CI, agenda and RACI)

Batch 4 decks (v4) are the v3 specs plus brief 5 decision `criteria` and a third block on brief 6 S4. Titles are unchanged. Specs: `review/batch4/specs/` (also the CI fixture). Full evidence: `review/batch4/BATCH4.md`.

| Deck | Audit (v4) | Critic | Red-pen v3 to v4 | Title test |
|---|---|---|---|---|
| Brief 1 | 100 DRAFT (8 open items) | 85 | 6 to 6 | PASS |
| Brief 2 | 100 DRAFT (5) | 100 | 6 to 5 | PASS |
| Brief 3 | 100 DRAFT (7) | 70 | 4 to 4 | PASS |
| Brief 4 | 100 DRAFT (7) | 100 | 5 to 5 | PASS |
| Brief 5 | 100 DRAFT (4) | 70 | 4 to 3 | PASS |
| Brief 6 | 100 DRAFT (6) | 85 | 4 to 4 | PASS |

Notes:
- New layouts `agenda` and `raci`: the synthetic probe deck audits 100 READY in all four themes.
- A forced cp1252 console showed that the audit and critic text output crashed on characters such as an arrow. All scripts now replace characters the console cannot show; a test covers it.
- Same specs, Batch 3 code vs Batch 4 code: identical audits and critic results (the ChatGPT decks included). Pixels change only on waterfall and hero slides.
- Brief 6's "weak hero exhibit" comment stays: the page is balanced, but the brief gives no breakdown to chart.

## Batch 5 (brief 6 hero exhibit)

Batch 5 decks (v5) are the v4 specs with brief 6 S4 rebuilt as a `chart_table`; the other five briefs are unchanged. No builder code changed: the fix is a new `SKILL.md` layout-selector row for a headline total with no breakdown. Spec: `review/batch5/specs/` (also a CI fixture). Evidence: `review/batch5/BATCH5.md`.

| Deck | Audit (v5) | Critic | Red-pen v4 to v5 | Title test |
|---|---|---|---|---|
| Brief 6 | 100 DRAFT (8 open items) | 85 | 4 to 3 | PASS |

Notes:
- The "weak hero exhibit" comment is cleared: the $1.1M now sits on a chart of team size by phase (4, 4, 8, all from the brief) and a cost-by-phase table whose three phase cells are `[DATA NEEDED]`.
- Open items go from 6 to 8, because the unknown split is now three explicit cells instead of one sentence. No number was invented.
- The exhibit is light (three bars, two equal). A partner would still want the cost split filled before the SteerCo.

## Stress test round (merged in PR #7)

A second reviewer ran a stress test on a synthetic labelled corpus. Full method, bars and limits: [`tests/STRESS_TEST_REPORT.md`](../tests/STRESS_TEST_REPORT.md). The six-brief results above are unchanged by that round: every brief deck, the starter and the example decks re-audit to the same score and status.

| Measure | Bar | Result (latest run) |
|---|---|---|
| Clean consulting slides, median score | >= 85 | 100 (85 to 100) |
| Clean slides flagged, default | <= 10% | **14.7% (5 / 34): not met**; 0 / 34 with all five opt-in exceptions (repeat `--allow` for tracker, sticker, appendix, rag and dashboard) |
| AI slop slides, median score / missed | <= 50 / 0 | 0 / 0 of 9 (synthetic slop built by the same reviewer) |
| First build READY, briefs plus hostile data | >= 90% | 91.1% (41 / 45) |
| Title math errors | 0 | 0 |
| Fixer content loss | 0 | 0 across 43 synthetic and 6 private decks |
| Invalid or locked files handled without a traceback | 6 / 6 | 6 / 6 |
| Audit time, 80-slide deck | < 10 s | about 0.5 s |
| Skill vs plain agent, audit score | positive | +12 (88 to 100), judged by the skill's own auditor |
| Human 2-second blind test | AI votes down >= 20 points | pending (participant pack ready, no results yet) |

What the round added to the code: `[XX]` is an open item (DRAFT; blocks with `--final`); opt-in consulting exceptions matched by content and position; a geometric check that flags text crossing a painted shape as FLOOR (pale hairline gridlines excepted); safer edge-strip removal; graceful errors for unreadable files.

