# Anti-Slop-Slides: independent review (Phase 1)

Reviewed: commit `e12b664` on `main`. Date: 20 December 2026. All data synthetic.
Method: I read every file, ran every script, built the two example specs and the CSV path, and built six fixed briefs by following SKILL.md as written (`review/v0/specs/`). Every deck was audited, critiqued and rendered with LibreOffice. I also audited and rendered six ChatGPT-made decks for the same briefs. Those decks live in the gitignored `tests/corpus/private/` and are not quoted in this file.

## 1. The verdict in five lines

1. **The visual floor is good.** Flat, white, one accent, sources on every slide, no shadows, no eyebrows. The v0 decks look cleaner than the ChatGPT decks.
2. **The thinking is thin.** The skill polishes form but never asks the agent to *analyse*. ChatGPT worked out that fixing all four late sites takes the network to 4.9%, and asked what "phase 1" should contain. The skill's workflow has no step that produces that kind of insight.
3. **The auditor's signal is inverted.** Every honest v0 deck is BLOCKED with a score of 0 to 10, because each `[DATA NEEDED]` costs 15 points and blocks shipping. The outside AI decks score READY at 76 to 91. A partner reading the scores would pick the wrong decks.
4. **Exhibits are correct but not yet crafted.** Bars are not sorted by the builder, value labels float away from the bars, context bars are near-black, there is no on-chart annotation, number formats drift, and time is not drawn to scale.
5. **The agent loop stops too early.** No intake questions, no "look at the PNGs" step, no fix loop, no stop rule. The storyline critic exists but the workflow never calls it.

## 2. Ranked opportunities

Ranked by (impact on deck quality, 1-5) x (effort: S = 3, M = 2, L = 1).

| Rank | ID | Opportunity | Impact | Effort | Score |
|---|---|---|---|---|---|
| 1 | Q1 | Separate DRAFT (open data gaps) from BLOCKED (production slips) | 5 | S | 15 |
| 2 | Q2 | Chart defaults: auto-sort, labels at bar end, light-grey context, one number format | 4 | S | 12 |
| 3 | B1 | Rewrite the SKILL.md agent loop: intake, analysis, critic, render review, stop rule | 5 | M | 10 |
| 4 | Q3 | Stable title band (the rule jumps on 9 of 26 slides) | 3 | S | 9 |
| 5 | Q4 | Builder bugs: 2x2 accent label, timeline not to scale, pill ovals, due-date wrap | 3 | S | 9 |
| 6 | Q5 | Make the examples and the CSV path model the bar (no invented chart, weighted averages, target line, no jargon) | 3 | S | 9 |
| 7 | B2 | Lead-in line under the title and on-chart callouts | 4 | M | 8 |
| 8 | B3 | Auditor misses: unsorted bars, chart accent sprawl, split banners, dark slides, colour-word RAG, accent vs title mismatch, "illustrative" data | 4 | M | 8 |
| 9 | B4 | Auditor false alarms: trackers, percent charts, box-only overlaps; normalise score per slide | 3 | M | 6 |
| 10 | B5 | Critic: redundancy check, evidence for the recommendation, no pressure to quantify when there is no data | 3 | M | 6 |
| 11 | Q6 | Fix contradictions between SKILL.md, DECK.md, README, SETUP and the tells file | 2 | S | 6 |
| 12 | Q7 | Spec validation with plain error messages; requirements file | 2 | S | 6 |
| 13 | B6 | One command (`make`) that builds, audits, critiques, renders and prints a summary; CI on Windows and macOS | 3 | M | 6 |
| 14 | B7 | New archetypes: Gantt with workstreams, agenda/tracker, ghost-deck page, scatter, Marimekko, tornado, RACI, quote | 4 | L | 4 |
| 15 | B8 | Render-based geometry checks from the PDF (real text extents, not estimates) | 4 | L | 4 |

Quick wins: Q1 to Q7. Bigger bets: B1 to B8. B1 is the highest-value bigger bet and I would pair it with Q1 in the first batch, because the new loop needs a DRAFT state to stop on.

## 3. The opportunities in detail

### Q1. Separate DRAFT from BLOCKED (auditor) — S

**What is wrong.** `[DATA NEEDED]` and `[SOURCE NEEDED]` are FLOOR findings at STRONG severity (-15 each). SKILL.md tells the agent to leave these placeholders whenever data is missing. So the more honest the deck, the lower the score.
**Evidence.** v0 briefs 1 to 6 score 0, 10, 10, 7, 0, 0, all BLOCKED; 44 of the 46 FLOOR findings are placeholders (`review/SCORECARD.md`, section 3). The CSV path scores 40, BLOCKED, out of the box. Meanwhile the ChatGPT decks score 76 to 91 READY. See `review/v0/renders/brief4_steerco_s4.png`: the only "defect" is that nobody told us the meeting date.
**Why a partner cares.** A ghost deck with marked gaps is how real work starts. A tool that calls it slop teaches the agent to invent owners and dates to get a green light.
**Change.** New ship status `DRAFT (N open items)`: placeholders are listed once in an "Open items" block, do not touch the score, and do not set exit code 1. `--final` turns them back into FLOOR. Production slips (overlap, off-slide, "Series 1", "Click to add") stay BLOCKED.
**Files.** `scripts/audit_deck.py`, `references/gates.md`, `SKILL.md`, `tests/test_anti_slop.py`. JSON keys stay; one key (`open_items`) is added.

### Q2. Chart defaults (builder) — S

**What is wrong.** (a) The builder draws bars in spec order; an unsorted spec renders unsorted and the auditor rates it READY 97 (I tested this). (b) In the custom bar renderer, value labels sit in one fixed column far from short bars. (c) Context bars use `bar_ctx` = `#334155`, nearly the same weight as ink, so the accent hardly stands out. (d) Waterfall labels read `48`, `-3`, `-2.2` while the title says `$48.0M`.
**Evidence.** `review/redpen/01_v0_brief1_s3_chart_table.png` (marks 2, 3), `review/redpen/02_v0_brief2_s4_waterfall.png` (mark 1).
**Why a partner cares.** "Sorted, grey for context, one colour for the point, labels on the data" is the first thing a reviewer checks. Each slip costs a red-pen comment on nearly every chart slide.
**Change.** Sort descending by default (`"sort": false` to keep spec order, e.g. for time); labels at the bar end; a lighter context grey in every theme (e.g. `#94A3B8` on slate); waterfall and custom charts honour `unit` / `number_format` (`$48.0M`, `-$3.0M`).
**Files.** `scripts/build_deck.py`, `themes.json`, tests.

### B1. Rewrite the agent loop in SKILL.md — M

**What is wrong.** The "Required 4-step workflow" gathers inputs, writes titles, builds and audits. It never (a) asks the user for the decision, owner and date before building; (b) asks the agent to *compute* the insight (shares, gaps, scenarios, what-ifs); (c) runs `critic_storyline.py`; (d) tells the agent to open the rendered PNGs and check them against a list; (e) says when to stop.
**Evidence.** Brief 1: v0 never computes the network rate after the fixes (4.9% if all four sites reach 5%; 5.6% if only North and South do). That number is the real answer to "which sites first", and the ChatGPT deck has it. Brief 2: v0 never asks what phase 1 contains, so the title-only test fails. Brief 3: v0 recommends Thailand with no supporting slide, so the title-only test fails. All six v0 decks end BLOCKED with no next step.
**Why a partner cares.** The skill's promise is "consulting-grade". Consulting grade is mostly the thinking, and today the thinking is left to chance.
**Change.** A numbered loop: 1 Intake (audience, decision, owner and date, data; ask once, then mark gaps). 2 Analyse (list the 3 to 5 numbers that answer the question, with the arithmetic). 3 Storyline (governing thought, SCQA, titles; run the critic until no HIGH issues). 4 Build. 5 Audit. 6 Render and look at every PNG against an 8-point visual checklist. 7 Fix and repeat, at most 3 rounds. 8 Stop when the audit is READY or DRAFT with only open items, the critic has no HIGH issues and the visual checklist is clean; then report open items to the user. Also: never chart "illustrative" numbers.
**Files.** `SKILL.md`, `templates/DECK.md`, `references/checklist.md`.

### Q3. Stable title band — S

**What is wrong.** `add_chrome` guesses line count from character width (0.54 em). The guess is too pessimistic, so 9 of 26 v0 content slides get the two-line layout for a one-line title and the title rule drops by 0.18 in. Flip through a deck and the rule jumps.
**Evidence.** `review/v0/renders/brief4_steerco_s2.png` and `_s4.png` (one-line titles, two-line rule position) versus `brief1_late_orders_sheet.png` slide 3.
**Why a partner cares.** Consistent title position is the cheapest marker of a professional deck.
**Change.** One fixed title band for every slide, text anchored to the bottom of the band, rule always at the same height; shrink to 22 pt only when a title truly needs three lines.
**Files.** `scripts/build_deck.py`, tests.

### Q4. Builder bugs — S

**What is wrong.** (a) `matrix_2x2` always colours the top-right quadrant label with the accent, whatever `highlight_quadrant` says. (b) `timeline` spaces steps evenly, so 3-, 5- and 4-month phases look equal. (c) `grouped_column` draws its % change badges as ovals: pills, which SKILL.md's hard bans forbid. (d) `decision_ask` due-date column wraps to two lines when the text is long.
**Evidence.** `review/redpen/03_v0_brief5_s4_matrix.png` (mark 2), `review/redpen/04_v0_brief6_s3_timeline.png` (mark 1), `scripts/build_deck.py` lines 974 and 1251, `review/v0/renders/brief4_steerco_s4.png`.
**Change.** Accent follows `highlight_quadrant`; optional `start`/`end` on timeline steps to place them to scale; badges become plain bold text with a thin rule; due-date column widens or shrinks text.
**Files.** `scripts/build_deck.py`, tests.

### Q5. Make the examples and the CSV path model the bar — S

**What is wrong.** (a) `q2_showcase_v2_spec.json` slide 4 charts a made-up "illustrative" weekly trend, and the title says the trend "shows" a result. (b) The CSV path draws "Avg 8.3%", the unweighted mean of site rates; the order-weighted network rate is 7.4%. It also draws "Avg 143.3" on excess counts, a number with no meaning. (c) Table numbers lose their thousands separators ("12000"). (d) Slide text says "rows", "top 6" of 6 and "Rank flip detected". (e) The hero slide title is hard-coded to "Top two sites" whatever the data is. (f) `q2_delivery_spec.json` makes the North/South point on slides 3, 4 and 5.
**Evidence.** `review/redpen/05_example_showcase_s4_line.png`, `review/redpen/06_example_csv_s4_dual_ranked.png`, `review/v0/renders/ex_csv_sheet.png`, `ex_q2_delivery_sheet.png`.
**Why a partner cares.** Agents copy examples. An example that charts invented data teaches the exact behaviour the skill bans.
**Change.** Replace the illustrative chart with a real exhibit (e.g. the scenario table: network rate if 2, 3 or 4 sites are fixed); `--target` option for the CSV path with a target line instead of an average; weighted rates; keep source formatting; plain wording; merge the repeated slides.
**Files.** `examples/*.json`, `scripts/csv_to_spec.py`, tests.

### B2. Lead-in line and on-chart callouts — M

**What is wrong.** The only places for the "so what" are the title and a grey note under the exhibit. There is no one-line lead-in under the title (a common consulting convention, and one the ChatGPT decks use well) and no way to point at the bar that matters.
**Evidence.** `review/redpen/01_v0_brief1_s3_chart_table.png` mark 5; `02_v0_brief2_s4_waterfall.png` mark 3.
**Why a partner cares.** "Annotation that tells the reader what to notice" is on the bar for every exhibit.
**Change.** Optional `lead` (one sentence, 15 pt muted, under the title, never above it). `callouts: [{"target": "North", "text": "42% of excess"}]` on bar, waterfall and line charts, drawn as a thin leader line plus text. Waterfall gets an optional total bracket.
**Files.** `scripts/build_deck.py`, `scripts/audit_deck.py` (so the lead-in is not read as an eyebrow), docs.

### B3. Auditor misses — M

Each of these went through as READY in my runs:
- Unsorted bars (READY 97 on a test slide).
- Accent sprawl in native charts: series and point colours are not counted, only shape fills. One ChatGPT deck has three chart colours and no sprawl finding.
- A bottom banner made of two shapes (a filled box and a separate text box) whose fill starts just above 78% of slide height (`tests/corpus/private/redpen/08_chatgpt_brief3_s5.png`, private).
- Dark full-bleed slide backgrounds.
- RAG cells that say "Red / Amber / Green" (gates.md bans colour words; nothing checks it).
- Accent on a bar the title does not mention: v0 brief 3 slide 3 accents Thailand while the title is about Indonesia (`review/v0/renders/brief3_market_entry_s3.png`).
- Charts labelled "illustrative" or "hypothetical": the showcase example scores 100.
**Files.** `scripts/audit_deck.py`, tests with small synthetic fixtures (no corpus content).

### B4. Auditor false alarms and scoring — M

- A fixed-position tracker ("Phase 1 / Months 1-3") on several slides is flagged as an eyebrow (REFLEX). Trackers are a standard convention; the tell is a *different* kicker on each slide. Proposal: a short text repeated in the same spot on 3+ slides is a tracker, not an eyebrow.
- Title "18%" is reported as unsupported when the chart stores 0.18 with a percent format.
- Overlap is computed from text-box rectangles, not text. One ChatGPT deck is BLOCKED because two boxes overlap by 0.06 in although the text never touches (I checked the render).
- The score is 100 minus a fixed cost per finding, so a 20-slide deck scores lower than a 5-slide deck of the same quality. Score per slide instead.
**Files.** `scripts/audit_deck.py`, tests.

### B5. Storyline critic — M

- "Unquantified title" fires on every title of the no-data brief 5 and pushes the agent toward inventing numbers. It should stay quiet when the slide carries `[DATA NEEDED]` or the deck is marked as a hypothesis deck.
- No redundancy check: v0 briefs 1 and 6 and the q2_delivery example repeat one message on three slides.
- No "is the recommendation supported" check: brief 3 recommends Thailand with no slide comparing countries on entry criteria.
- Brief 4 scores 100 although the overall programme status never reaches a title.
**Files.** `scripts/critic_storyline.py`, tests.

### Q6. Contradictions in the docs — S

- `templates/DECK.md` locks 22/13/11/8.5 pt; SKILL.md, design-system.md and the builder use 24/15/12.5/10.
- README's tree calls build_deck.py an "11-layout" builder; it has 20.
- SETUP.md installs only `python-pptx`; rendering needs `pymupdf` and Pillow.
- `rules-31-tells.md` says to change the palette in the legacy `build_starter_deck.py`; the builder reads `themes.json`.
- SKILL.md bans pills, and `grouped_column` draws them (Q4c).
(The Analyst Academy percentages stay as they are.)

### Q7. Spec validation and errors — S

A chart_table without `chart_heading` dies with a raw `KeyError: 'chart_heading'` traceback. There is no schema, no `requirements.txt` and no `pyproject.toml`. Proposal: a small validator that names the slide number, type and missing key, with a hint; a requirements file.

### B6. One command and CI — M

Today an agent runs five scripts and reads five outputs. Proposal: `python scripts/antislop.py make spec.json --out deck.pptx` builds, audits, critiques, renders a contact sheet and prints one summary (JSON with `--json`). Existing scripts and flags stay. CI: pytest on Ubuntu, Windows and macOS; a render smoke test where LibreOffice is available; build the six briefs on every push.

### B7. New archetypes — L

The builder covers 5 of the 16 archetypes fully and 2 partly (`review/SCORECARD.md`, section 7). By value to the six briefs and to typical SteerCo and strategy decks, I would add, in order: Gantt with workstreams and a to-scale time axis (brief 6, brief 4); agenda/tracker page (and teach the auditor it is legitimate); ghost-deck page for storyline reviews; scatter/bubble with real axes; Marimekko (brief 3 country x competitor share); tornado; RACI; quote. Each new type ships with a test and a render in the gallery.

### B8. Render-based geometry checks — L

Overflow and overlap are estimated from character counts (0.54 em per character). PyMuPDF can read the real glyph boxes from the LibreOffice PDF, which would catch true overflow, clipped labels and text collisions and drop the false alarms. Optional: only runs when a renderer is present.

## 4. Partner red-pen: comments on every v0 slide

The counts feed `review/SCORECARD.md`. Covers get a comment only for a real problem.

**Brief 1 (16 comments)**
- S1: none.
- S2: (1) Governing thought gives an outcome but not the ask or its cost. (2) "860 excess" is a sum of site gaps; the network gap to 5% is 830. Say which one and why. (3) Bottom 40% empty; detail lines are 12.5 pt grey and hard to read.
- S3: see red-pen 1 (4 marks counted: title, context bars, floating labels, duplicate table; the buried note is folded into the title comment).
- S4: (1) Left chart repeats slide 3 exactly. (2) Third time the deck makes the North vs South point. (3) "5% target" label is tiny and crowds the heading.
- S5: (1) No milestone says when the network reaches 5%. (2) Three owner placeholders. (3) Lower half empty.
- S6: (1) Owners and dates missing. (2) "Approve capacity" with no headcount or cost: the room cannot approve an unpriced ask. (3) The ask sentence floats at the bottom, cut off from the actions.

**Brief 2 (17 comments)**
- S2: (1) Phase 1 undefined, so the summary cannot say what is being approved. (2) No one-off cost or payback, the CFO's first question. (3) The three levers are split over two bullets.
- S3: (1) Table repeats the chart. (2) Labels float away from bars. (3) Context bars too dark.
- S4: see red-pen 2 (4 marks).
- S5: (1) Third view of the same three numbers. (2) Timing column is all placeholders. (3) Title has no number. (4) Table fills only the top half.
- S6: (1) "Approve phase 1" is unbounded. (2) Second action has no owner. (3) Floating ask line.

**Brief 3 (12 comments)**
- S2: (1) Thailand is recommended with no evidence in the deck; Indonesia is larger. (2) "Justifies entry" with no economics (share goal, margin, investment). (3) Bottom half empty.
- S3: (1) Accent on Thailand, title about Indonesia. (2) Table repeats the chart. (3) Without growth by country, the chart cannot support "Thailand first"; say so on the slide.
- S4: (1) A single hero number (55%) without the split by competitor. (2) Placeholder inside body copy. (3) Lower half empty.
- S5: (1) Owners and dates missing. (2) No entry mode, budget or decision gate. (3) Floating ask line.

**Brief 4 (10 comments)**
- S1: (1) Placeholder date on the cover.
- S2: (1) Overall status (amber) is a 10 pt grey note at the bottom; it should lead. (2) Rows not sorted by severity; the one red item is last. (3) Does the 2-week migration slip threaten 1 March? The page cannot say.
- S3: (1) 91% spent means nothing without % complete. (2) Developer cost unknown, so we cannot tell if $0.3M covers the ask. (3) Lower half empty.
- S4: (1) Due-date placeholder wraps in a column built for one line. (2) No budget impact of the ask. (3) Floating ask line.

**Brief 5 (13 comments)**
- S2: (1) Four claims, no evidence: the deck should say up front that it is a hypothesis deck. (2) 17-word title wraps to two lines.
- S3: (1) "High / Low" text where Harvey balls would scan faster. (2) A qualitative judgement presented as a table of facts. (3) Title does not say what the reader should do.
- S4: see red-pen 3 (4 counted: collisions, accent bug, midline label, invented positions; the axis-ends mark is folded into collisions).
- S5: (1) Waves have no triggers or milestones. (2) Lower half empty.
- S6: (1) Who decides is unclear. (2) Owners and dates missing.

**Brief 6 (11 comments)**
- S2: (1) 17-word title. (2) $1.1M with no split between people and platform. (3) Bullets restate slide 3.
- S3: see red-pen 4 (3 counted: not to scale, no workstreams, owner placeholders).
- S4: (1) Third restatement of the phases. (2) Title has no number.
- S5: (1) Owners missing. (2) No benefit case for $1.1M. (3) Floating ask line.

## 5. Partner red-pen: annotated slides

Six annotated renders from v0 and the repo examples are in `review/redpen/` and on `review/index.html`. Two more from the ChatGPT decks are in `tests/corpus/private/redpen/`; they are gitignored and show only on the local index page when that folder exists.

| # | Slide | Marks |
|---|---|---|
| 1 | v0 brief 1, slide 3 (chart_table) | `review/redpen/01_v0_brief1_s3_chart_table.png` |
| 2 | v0 brief 2, slide 4 (waterfall) | `review/redpen/02_v0_brief2_s4_waterfall.png` |
| 3 | v0 brief 5, slide 4 (matrix_2x2) | `review/redpen/03_v0_brief5_s4_matrix.png` |
| 4 | v0 brief 6, slide 3 (timeline) | `review/redpen/04_v0_brief6_s3_timeline.png` |
| 5 | Example q2_showcase_v2, slide 4 (line_chart) | `review/redpen/05_example_showcase_s4_line.png` |
| 6 | CSV path, slide 4 (dual_ranked) | `review/redpen/06_example_csv_s4_dual_ranked.png` |
| 7 | ChatGPT baseline, brief 1, slide 3 (private) | `tests/corpus/private/redpen/07_chatgpt_brief1_s3.png` |
| 8 | ChatGPT baseline, brief 3, slide 5 (private) | `tests/corpus/private/redpen/08_chatgpt_brief3_s5.png` |

Comment lists are printed under each image.

## 6. What the ChatGPT baseline does better, and worse (no content quoted)

Better: scenario arithmetic on the late-orders brief; a lead-in line under each title that carries the "so what"; thinking about what a "phase 1" or "pilot" should contain; decision slides that say what is being decided.
Worse: dark covers and closing slides, three or more accent colours, legends instead of direct labels, a target drawn as repeated bars, a bottom banner, a thick bar above a title, a symmetric three-column grid, 8 to 14 font sizes per deck, missing sources on one deck, and statistics from outside the brief on the no-data brief.
Takeaway: copy the analysis habits into the agent loop (B1, B2); the visual floor is already better.

## 7. What I did not do

- No skill code was changed. The only repo edit is the `.gitignore` line for `tests/corpus/private/`, plus this `review/` folder and its small annotation helper (`review/tools/annotate.py`, review tooling only).
- The attached decks are labelled ChatGPT, not Copilot. I treated them as the outside-AI baseline.
- Renders use LibreOffice; PowerPoint may wrap text slightly differently.
- I could not check the external citations in the ChatGPT brief 5 deck from this environment.
