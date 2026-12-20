# Scorecard

Measured on the six fixed briefs. v0 = decks built by following SKILL.md as written, with the code on `main` at commit `e12b664`. Specs: `review/v0/specs/`. Raw audit and critic output: `review/v0/audit/`. Renders: LibreOffice 7 headless (Calibri is substituted by the metric-compatible Carlito font).

| Metric | Target | v0 | Batch 1 | Final |
|---|---|---|---|---|
| Partner red-pen comments per slide | lower | **2.47** (79 / 32) | | |
| Title-only read test (decks that pass) | 6 / 6 | **4 / 6** | | |
| Skill-built decks at READY | 6 / 6 | **0 / 6** (all BLOCKED) | | |
| Mean audit score of skill-built decks | higher | **4.5 / 100** | | |
| Render defects (overflow, overlap, clipped, unreadable) | 0 | **2** | | |
| Math errors in titles | 0 | **0** | | |
| Invented statistics in brief 5 | 0 | **0** | | |
| Consulting archetypes supported (of 16) | higher | **5 full + 2 partial** | | |
| Agent steps from brief to READY deck | fewer | **READY not reachable** (6 manual steps, no loop) | | |
| Tests in repo | pass | **14 / 14 pass** (2.0 s, Linux only) | | |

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
| Gantt / roadmap with workstreams | No | `timeline` is a single row, not to scale |
| Marimekko | No | (a Marimekko .pptx sits in examples_pptx but the builder cannot make one) |
| RACI | No | |
| Org chart | No | |
| Scatter / bubble | No | `matrix_2x2` plots dots on an unscaled 0-100 grid |
| Tornado | No | |
| Quote | No | |
| Agenda / tracker | No | and the auditor flags trackers as eyebrows |
| Ghost-deck page | No | |

## 8. Agent steps from brief to READY

SKILL.md describes 4 steps, which become 6 actions: write DECK.md, write the JSON spec, build, audit, render, walk the checklist. The storyline critic is listed under resources but is not in the workflow. There is no instruction to look at the rendered PNGs, no fix loop and no stop rule. READY was reached on 0 of 6 briefs, because any brief without named owners and dates leaves placeholders that block shipping. The only way to READY is to invent owners and dates, which the skill also forbids.

## 9. Tests

14 tests, all pass (`python -m pytest tests -q`, 2.0 s). CI runs `unittest` on Ubuntu with Python 3.12 only. No Windows or macOS job, no render test, no test of the six briefs.
