# Real-world test 1: Q1 automation funding (synthetic)

**Question tested:** given a messy brief (`BRIEF.md`) and raw CSVs, does the skill's Deck Loop produce a deck a steering committee could use?
**Limitation:** the same agent wrote the problem and ran the skill, so it knew where the traps were. A cold run by a fresh agent on `BRIEF.md` + `data/` is the stronger test.

## What the problem contained
- Two inflated business cases (vendor brochure rate; 100% automation).
- A volume conflict: ERP 42,000 posted invoices vs AP's 60,000 documents.
- A pilot file at invoice level whose exception reasons point to a different project (vendor master).
- A sponsor's claim ("pays back fastest") that the data does not support.
- An infeasible but higher-NPV alternative, a 1,000-row file to count, and three missing inputs.

## Result
- **Recommendation:** fund the invoice bot and vendor cleanup ($250k, 11 of 15 developer-months, 3-year NPV $241k). Defer the email agent until a wrong order is costed.
- **Every number traces to the CSVs** through `analysis.py`, and `build_spec.py` writes the spec from it. Finance's $357k and Sales' $262.5k reproduce from their stated bases.
- **Challenge step:** named the strongest alternative (bot + email agent, NPV $252k, needs 16 developer-months), its breakpoint ($5.54 per wrong order, below the $8.75 cost of re-keying one), and the cleanup breakpoint (fix more than 26.2% of mismatches).

| Round | Audit | Critic | What changed |
|---|---|---|---|
| 1 | 97, DRAFT (3 open items) | 85 | First build |
| 2 | 100, DRAFT (3 open items) | 85 | Slide 3 dumbbell replaced by a waterfall; slide 7 point labels removed; summary cut below 120 words |
| 3 | 100, DRAFT (3 open items) | 85 | Slide 3 title names the two drivers; slide 6 "None" corrected |

- The critic's 85 comes only from the three open due dates, which SKILL.md allows.
- The decision checks recomputed the NPV and found no mismatch. They also confirmed that the alternative, the breakpoint and the "unless" exception appear on the slides.
- `--final` exits 1, as expected with open items.

Renders: `render_r1/` (round 1), `render_r3/` (final).

## What a reviewer would still change by hand
1. **Slide 7** should mark the 26% crossing and the 80% estimate on the chart. Today they sit in the note.
2. **Slide 3** shows both drops in the accent colour. The title names both, so this is defensible, but the house rule is one accent.
3. **Slide 8** lost its "What the decision rests on" facts because four actions left no room. The builder printed only a warning.
4. **Slide 6** says the cleanup option "wins at any error cost above that". That holds only if the invoice bot's own error rate is low, which the pilot did not measure. The row now says so, but the claim is still a judgement.

## Skill gaps this test exposed
| Gap | Evidence | Caught by tools? |
|---|---|---|
| No check for an invented qualitative claim | Round 2 slide 6 said "None" for invoice bot errors; the data has no such measure | No: audit 100, critic 85. Found only by reading the render |
| Empty lower area not flagged | Round 1 slide 3 (two-row dumbbell) left about 60% of the body empty | No: slide passed with 0 findings |
| Line chart cannot annotate a point or breakpoint | Slide 7 | Builder has no option (only `matrix_2x2` has points) |
| Waterfall accents every delta | Slide 3 | Builder default; no option seen |
| `decision_ask` drops `facts` silently except for a console warning | Slide 8 | Warning only; audit unaffected |
| Title-number check missed a number in a waterfall category label | Round 3 draft: "52" was in "Pilot rate 52%" but flagged as not found | WEAK false alarm; cause not investigated |

## Open items for the brief's owner
- Go-live dates for the bot and the cleanup.
- An owner for the vendor master.
- The cost of one wrong order.
- Whether the bot can process credit notes (decides 42,000 vs 60,000 invoices; it would raise the bot's savings, not change the choice).

## Follow-up: argument ledger for the executive summary
Slide 2 now uses the ledger, which became the builder's default `exec_summary`. Each row carries the reader's question, a claim with its evidence, and the one number that proves it. The decision has its own zone at the foot. Before/after renders are in `ledger/`: the same spec on main and on the ledger, an older numbered spec (brief 2) whose look is unchanged, and the `pillars` option (`ledger/pillars_spec.json`).

- On the first build, the new critic rule "Unsupported summary number" flagged row 2, which showed +$83k without stating it. The evidence line now says it.
- Audit for this deck went from 100 to 97: one WEAK dense-slide warning (about 200 words on slide 2). Critic is unchanged at 85 (only the three open due dates).
- `deck.pptx` is rebuilt with the ledger; `render_r1/` and `render_r3/` are the earlier rounds.

## Follow-up: tight header and options exhibit
Slide 5 now uses the options exhibit: build and payback under each bar, a bracket on the $83k gap the title quotes, and three takeaways in place of the table. Every standard layout now starts its content 0.28 in under a title rule that sits 0.14 in higher. Before/after renders are in `header/`.

- Regression: 18 decks built on main and on this branch, covering all 24 layouts (six through `header/probe_six_layouts.json`, taken from the test fixtures). Audit scores are identical.
- This deck's audit is 94 (main 97 with the table version of slide 5): the exhibit slide carries about 144 words, a WEAK dense-slide warning. Critic is unchanged at 85.
- Pages with little content (timeline, short decision pages) now show their spare space at the bottom. That is the open "empty lower area" gap above, not new.

## Follow-up: diagrams through diagram-design

The skill pointed to [diagram-design](https://github.com/cathrynlavery/diagram-design) for complex flows but gave no way to use its output. Placing two of its shipped examples on our page showed the gaps: a grey dotted box on the white slide, a frame that did not match the exhibit area, a different accent and fonts, labels near 8 pt, and no alt text.

What changed:
- `scripts/diagram_profile.py` writes a diagram-design profile from a deck theme (white background, deck ink, muted and accent, deck font, offline fonts) and the `.diagram-design` marker that skips the skill's first-run style question. All four themes pass diagram-design's 4.5:1 text contrast rule.
- A `diagram` layout places the 2x PNG export under the standard header, full width or beside `takeaways`. It reads the SVG for alt text, refuses a viewBox that does not match the frame (and names the right size), a 1x export, and labels under 12 pt on the slide.
- The audit flags a picture with no alt text (python-pptx's default file name counts as none) or under 150 dpi.
- `SKILL.md` says when to stay with the builder's own layouts and when to hand off, with the steps.

Evidence (`diagram/`): the invoice exception flow from `data/ap_pilot_invoices.csv`, drawn by `make_flowchart.py`, checked with diagram-design's `self_check.py` (OK) and exported with its own `export_png.py` and `export_svg.py`. `ba_diagram.png` compares it with the best the `swimlane` layout can do. Both slides audit 100 READY. The note on the slide says what the picture leaves out: 60 "other" exceptions, and the check order, which the pilot file does not record.

Regression: 40 existing specs built on this branch and on the header branch give identical audit scores and ship status. 193 tests pass.

Environment: diagram-design's exporters need Python Playwright. Pin it to the version of any Node Playwright already installed (here 1.63.0) so both use the same browser; the newest release asked for a browser build this container does not have.

## Follow-up: the six skill gaps

All six gaps in the table above are addressed. Before/after renders are in `gaps/`, built from `gaps/evidence_spec.json` on main and on this branch.

| Gap | What changed | Limit |
|---|---|---|
| Invented qualitative claim | The critic lists claims made in words (absences, absolutes, rankings, ratings) for the author to trace. `claim_basis` records the source; once a deck uses it, open claims cost points | Finds wording, not truth. It caught round 2's "None" and "Wins at any error cost", but a false claim in plain words passes |
| Empty lower area | Rows, bars and tables grow to use the page (up to 1.4 times). The audit flags a page whose bottom 40% or more is empty | Milestone timelines are flagged, not stretched (Gantt charts do grow). Closing asks, dividers and hero numbers are exempt |
| Line chart breakpoint | `marks` puts a dot, a drop line and a label on the line, at a category or between numeric categories | Between categories it assumes a straight line |
| Waterfall accent | `highlight` names the step that takes the accent | Without it, every decrease still does. Slide 3 keeps both because its title names both |
| Dropped decision facts | With four or more actions the owners move to a column, so the facts fit. If they cannot fit, the build stops | A spec that used to build with a warning can now fail |
| Title-number false alarm | Cause: the audit never read chart category names. It now does | |

**Bug found and fixed on the way.** The tight header (PR 12) moved drawn bars without rescaling them, so in a waterfall that crosses zero the bars stopped about 0.1 in short of the zero line. No repository spec used that layout, so the regression check missed it. A test now covers it. Adaptive waterfalls and native charts were not affected.

**This deck.** Slide 6's claim now carries its condition, slide 7 shows the break-even and the estimate, and slide 8 has its facts back. Audit 94 (two dense-slide warnings) and critic 85 (three open due dates) are unchanged.

**Regression.** 50 specs were built on main and on this branch. Critic scores are identical. Four audit scores drop by 3: a near-empty timeline in three versions of the generative AI brief (55% to 59% empty) and a two-row Gantt chart in one test brief (44%). One test fixture gained a row because it was sparse enough to be flagged.
