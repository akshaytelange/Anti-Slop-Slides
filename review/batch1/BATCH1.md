# Batch 1: Q1, Q2, B1, Q3 (awaiting approval, not committed)

All images are real renders. In each before/after image, the left side is the old code (commit e12b664) and the right side is the new code in the working tree. Q2 and Q3 use the same spec on both sides. B1 compares the v0 deck (old SKILL.md, old code) with a v1 deck written by following the new Deck Loop and built with the new code.

## What changed

| Item | Change | Files |
|---|---|---|
| Q1 | `[DATA NEEDED]`, `[SOURCE NEEDED]` and `TBD` are open items: listed once, no score cost, ship status `DRAFT (N open items)`, exit 0. `--final` makes them FLOOR again. Template leftovers (`Click to add`, `[Detail]`, `xxx`, `Series 1`, `Lorem ipsum`) still block. New JSON keys `open_items` and `final`; all old keys kept. | scripts/audit_deck.py, references/gates.md, tests |
| Q2 | Bars sorted largest first (`"sort": false` to keep order; "Other" rows stay last). Labels at the bar end, moved past a target line instead of crossing it. Light context grey in all four themes (3:1 contrast on white) plus a new `bar_total` dark fill for totals and white-text boxes. Waterfall labels share one decimal count; optional `prefix` / `suffix` / `decimals`. A chart with a reference line leaves room for its label under the heading. | scripts/build_deck.py, themes.json, scripts/extract_theme.py, tests |
| B1 | SKILL.md "Required 4-Step Workflow" becomes an 8-step Deck Loop: intake questions, analysis with arithmetic, storyline + critic, build, audit, render and look (8-point checklist), fix (max 3 rounds), stop and report. Bans charting illustrative numbers. DECK.md gets a *Numbers that answer the question* section; the checklist gets a rendered-slide section. | SKILL.md, templates/DECK.md, references/checklist.md |
| Q3 | One fixed title band: rule always at 1.16 in, title bottom-anchored above it, 20 pt only for a title that would need three lines. | scripts/build_deck.py, tests |

## Q1: audit output, old vs new (same v0 brief 4 deck)

Old:
```
Score: 7/100 (AI Slop Risk) | Ship Status: BLOCKED (FLOOR)
Gates: 6 FLOOR | 0 REFLEX | 1 FINISH
--- TOP PRIORITY FIXES ---
  - #29 Leftover placeholder (6x)
Slide 1: [FLOOR/STRONG] #29 Leftover placeholder: Placeholder text matched: "[DATA NEEDED"
... (one FLOOR finding per gap, 6 in all)
```
New:
```
Score: 97/100 (Consulting-Grade) | Ship Status: DRAFT (6 open items)
Gates: 0 FLOOR | 0 REFLEX | 1 FINISH
--- OPEN ITEMS (6): fill before a --final audit ---
  Slide 1: [DATA NEEDED: meeting date]
  Slide 2: [DATA NEEDED]
  ...
Slide 4: [FINISH/WEAK] #29 Potential text overflow: "[DATA NEEDED: date of this meeting]" ...
```
`--final` on the same deck: BLOCKED (FLOOR), exit 1.

All six v0 decks, old auditor vs new auditor (same pptx files):

| Deck | Old | New |
|---|---|---|
| Brief 1 | 0 BLOCKED | 97 DRAFT (7 open items) |
| Brief 2 | 10 BLOCKED | 100 DRAFT (6) |
| Brief 3 | 10 BLOCKED | 100 DRAFT (6) |
| Brief 4 | 7 BLOCKED | 97 DRAFT (6) |
| Brief 5 | 0 BLOCKED | 70 BLOCKED: the two real label overlaps on slide 4 still block, correctly |
| Brief 6 | 0 BLOCKED | 100 DRAFT (7) |
| CSV path deck | 40 BLOCKED | 100 DRAFT (4) |
| Six ChatGPT decks | 91, 76, 91, 67, 88, 10 | unchanged (no placeholders in them) |

## B1: what following the new loop produced

v1 specs: `review/batch1/specs/`. Each needed 2 build rounds; round 1 found 1 overlap (the reference-line label, which led to the small Q2 spacing fix), 2 colon titles, 1 weak closing verb, 1 title over 15 words and 1 exec-summary figure with no backing slide.

| Deck | v0 audit (new auditor) | v1 audit | v0 critic | v1 critic |
|---|---|---|---|---|
| Brief 1 | 97 DRAFT | 100 DRAFT (8 open items) | 70 | 85 |
| Brief 2 | 100 DRAFT | 100 DRAFT (5) | 96 | 100 |
| Brief 3 | 100 DRAFT | 100 DRAFT (7) | 70 | 66 |
| Brief 4 | 97 DRAFT | 100 DRAFT (7) | 100 | 100 |
| Brief 5 | 70 BLOCKED | 100 DRAFT (4) | 58 | 58 |
| Brief 6 | 100 DRAFT | 100 DRAFT (7) | 77 | 85 |

Critic notes: every remaining HIGH item is a missing owner or date (open items). Brief 3 drops 4 points because its new evidence slide has no number in the title (LOW); brief 5 keeps 3 LOW "unquantified title" flags on a no-data deck. That is finding B5, not yet fixed.

What the loop did **not** fix: checklist item 6 (no empty bottom third) still fails on exec summaries, timelines, hero metrics and decision slides. The builder's layouts leave that space; the agent cannot fill it without new layouts. That is the page-anatomy item (D1) proposed separately.

### Title lists, before and after

**brief1_late_orders**

| # | v0 title (old SKILL.md) | v1 title (Deck Loop) |
|---|---|---|
| 1 | Q2 Late Orders by Site | Q2 Late Orders by Site |
| 2 | Fixing North, South and Central first removes 780 of 860 excess late orders | Fixing the four late sites takes the network from 7.4% to 4.9%, starting with North |
| 3 | North holds 360 excess late orders, the most of any site | North drives 360 excess late orders, the most of any site |
| 4 | South has the worst late rate at 18% but less volume than North | Reaching the 5% target needs all four late sites, not only North and South |
| 5 | A Q3 plan fixes North capacity first, then South root causes | A Q3 plan fixes North in July, South in August, then Central and East |
| 6 | Approve North capacity and a South review to reach 5% by Q3 end | Approve North capacity and a South review now to reach 5% by Q3 end |

**brief2_cost_reduction**

| # | v0 title (old SKILL.md) | v1 title (Deck Loop) |
|---|---|---|
| 1 | Logistics Cost Reduction | Logistics Cost Reduction |
| 2 | Three initiatives cut logistics cost by $6.5M a year, 13.5% of the $48M base | Three levers cut logistics cost by $6.5M a year; phase 1 needs approval in Q1 |
| 3 | Freight is $22M, nearly half of the $48M logistics cost base | Freight and warehousing are 75% of the $48M base and carry $5.2M of savings |
| 4 | The three levers take annual cost from $48.0M to $41.5M | The three levers take annual cost from $48.0M to $41.5M, a 13.5% cut |
| 5 | Freight renegotiation delivers the most savings of the three initiatives | Freight renegotiation is the largest lever; one-off costs will decide phase 1 scope |
| 6 | Approve phase 1 in Q1 to start capturing the $6.5M annual savings | Approve a Q1 start for phase 1, with scope and one-off cost confirmed first |

**brief3_market_entry**

| # | v0 title (old SKILL.md) | v1 title (Deck Loop) |
|---|---|---|
| 1 | Premium Pet Food in Southeast Asia | Premium Pet Food in Southeast Asia |
| 2 | A $2.4B market growing 9% a year justifies entry, starting in Thailand | Enter the $2.4B market through Thailand, once three entry criteria are confirmed |
| 3 | Indonesia is the largest market at $0.9B, Thailand second at $0.6B | Thailand is the second-largest market at $0.6B, a quarter of the region |
| 4 | Three competitors control 55% of the market | The Thailand-first case rests on three criteria that are not yet sized |
| 5 | Approve a Thailand-first entry plan for the $0.6B market | Approve Thailand as the first market in principle, subject to three criteria checks |

**brief4_steerco**

| # | v0 title (old SKILL.md) | v1 title (Deck Loop) |
|---|---|---|
| 1 | ERP Programme Steering Committee | ERP Programme Steering Committee |
| 2 | Integration is blocked with 3 of 11 interfaces failing, putting 1 March at risk | The programme is amber because Integration has 3 of 11 interfaces failing |
| 3 | The programme has spent $2.9M of its $3.2M budget, leaving $0.3M | Only $0.3M of budget is left, and the cost of 3 developers is unknown |
| 4 | Approve 3 extra integration developers for 6 weeks to protect go-live | Approve 3 integration developers for 6 weeks to protect the 1 March go-live |

**brief5_genai_consulting**

| # | v0 title (old SKILL.md) | v1 title (Deck Loop) |
|---|---|---|
| 1 | Generative AI and the Consulting Industry | Generative AI and the Consulting Industry |
| 2 | Generative AI will shift consulting work from analysis toward judgement within three years | We expect generative AI to shift consulting work from analysis to judgement |
| 3 | Research and drafting change most, client relationships change least | We expect research and drafting to change most and client work least |
| 4 | Firms should first automate high-volume, low-judgement work | We would automate high-volume, low-judgement work first |
| 5 | Change arrives in three waves over the next three years | We expect change in three waves, starting with drafting tools in year 1 |
| 6 | Decide where to pilot AI-first delivery before competitors reset prices | Approve two AI-first delivery pilots to test these hypotheses with real data |

**brief6_analytics_roadmap**

| # | v0 title (old SKILL.md) | v1 title (Deck Loop) |
|---|---|---|
| 1 | Central Analytics Team Roadmap | Central Analytics Team Roadmap |
| 2 | A $1.1M first year builds the platform, ships three use cases and grows the team to 8 | $1.1M in year one builds the platform, three use cases and a team of 8 |
| 3 | Three phases take the team from 4 hires to 8 people in 12 months | The platform comes first; three use cases follow in months 4 to 8 |
| 4 | Each phase has a clear output that the next phase depends on | $1.1M funds 8 people and the platform; the split by phase is still open |
| 5 | Approve the $1.1M year-one budget and the first 4 hires | Approve the $1.1M year-one budget and open the first 4 roles in month 1 |


## Regression checks

- Both example specs build with the new code; audit 100 READY for both, same as before.
- All 6 v0 briefs and the CSV deck build with the new code without a crash. The new auditor gives old-code and new-code builds identical findings: no new overflow, overlap or clipped label. (Brief 5's two overlaps and brief 4's due-date overflow are pre-existing builder issues, item Q4.)
- CLI: `build_deck.py` with all 4 themes; `audit_deck.py` plain, `--json`, `--no-cover --strict`, `--final`; `critic_storyline.py` on JSON and pptx; `fix_deck.py`; `render_slides.py --sheet --cols` and `--wireframe`; `csv_to_spec.py`; `extract_theme.py --dry-run`: 14/14 ran. Exit codes: DRAFT 0, BLOCKED 1, `--final` with open items 1.
- JSON keys: every old `audit_deck.py --json` key is still present; `open_items` and `final` added.
- Tests: 15/15 pass (14 old, one updated for DRAFT/--final; 1 new covering sort, sort false, "Other" last, label position, waterfall units, fixed rule height, DRAFT vs --final, theme colours).

## Partner red-pen on v1 (same reviewer, same standard as v0)

| Brief | v0 comments | v1 comments | What is left |
|---|---|---|---|
| 1 | 16 / 6 slides | 9 / 6 | empty lower areas (S2, S5), owners and dates, North capacity cost, floating ask line, accent on a table cell |
| 2 | 17 / 6 | 8 / 6 | zero-based waterfall slivers and no total bracket, one-off costs, route optimisation unmapped, floating ask |
| 3 | 12 / 5 | 5 / 5 | decision still conditional on missing data, lower third empty on S3, owners and dates |
| 4 | 10 / 4 | 6 / 4 | meeting date, Procurement impact unknown, empty lower halves, owners |
| 5 | 13 / 6 | 5 / 6 | High/Low text where Harvey balls fit, 2x2 accent label bug (Q4), waves without triggers, owners |
| 6 | 11 / 5 | 6 / 5 | timeline not to scale and no Gantt (Q4, B7), weak hero exhibit, owners, floating ask |
| **Total** | **79 / 32 = 2.47** | **39 / 32 = 1.22** | |

These counts are my judgement as reviewer, applied the same way to v0 and v1. Open data gaps are still counted, so v1 is not credited for gaps it only labels.
