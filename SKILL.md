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
| `engagement` | "plan the engagement" | Write a short plan in `DECK.md` using `templates/ENGAGEMENT.md`. For a plan-only request, stop before drafting slides. |
| `storyline` | "outline / draft titles" | Output `DECK.md` ghost deck (the structure chosen, then full-sentence action titles in order) only — no slides yet. |
| `build` | "build deck from..." | Run the Deck Loop below: intake, analysis, structure and storyline + critic, approval of the titles as text, build (`csv_to_spec.py` if CSV), audit, render and review, then stop and report. |
| `audit` | "audit / review / judge" | Run `audit_deck.py` (or visual rubric for screenshots) and report `FLOOR / REFLEX / FINISH` gates + `0–100` score. |
| `distill` | "simplify / hatchet / cut clutter" | Cut ~50% of words per pass while preserving every number, owner, and date (repeatable); enforce one point per slide. |
| `clarify` | "rewrite copy / titles" | Replace labels, buzzwords, and colon/em-dash titles with plain active sentences and specific nouns. |
| `polish` | "final QA / ship check" | Run `fix_deck.py`, `audit_deck.py`, and `render_slides.py`; fix alignment, zero-value artifacts, and `FINISH` issues. |
| `redesign` | "overhaul AI-slop deck" | Run Unslop staged passes in order: `data check → copy → layout → spacing → color → typography`. |
| `study` | "match this reference deck" | Run `extract_theme.py` on a real `.pptx` sample, update `themes.json` and `DECK.md`. |

## Default Palette: Neutral Corporate Slate

This palette is `neutral_slate`, used when `scripts/build_deck.py` is run by itself on a chart-only spec. A new deck built with `layouts/build_layouts.py` (the usual route) takes `white_teal` unless the spec or `--theme` names another. The rules below on restraint apply to every theme.

Use this flat, restrained palette unless the user supplies brand colors or reference decks:

- **Background:** `#FFFFFF` (pure white)
- **Primary Text / Ink:** `#1E293B` (dark slate charcoal)
- **Muted Gray (captions / rules):** `#58667A` (slate gray), light rule `#CBD5E1`, subtle track `#E2E8F0`
- **Context bars:** `#8A96A6` (light slate, so the one accent bar stands out); totals and filled boxes with white text use `#334155`
- **Single Accent (highlights only):** `#0F4C81` (corporate slate blue) — use *only* on the one bar, number, or element that proves the slide title. If you cannot explain why something uses the accent, make it gray.

**Brand-swap rule:** To switch to a firm palette later (for example, your firm's brand color), replace only `ACCENT` in `scripts/build_starter_deck.py`. Keep the flat, restrained discipline: no glow gradients, no frosted glass, and no accent color splashed on every heading or icon.

**Typography:** One typeface (`Calibri` or `Arial`, or brand font), Regular and Bold only. Four boardroom-readable sizes across the deck:
- Title: 24 pt Bold
- Section / Exhibit header and lead text: 15 pt
- Body / Table: 12.5 pt Regular (Bold sparingly for lead row or key figure)
- Caption / Source footer: 10 pt Regular, muted gray
- Big figures only: 36, 48, 72 or 96 pt, the largest at which the figure fits on one line with its unit ("£2.57m", "₹29.5 lakh", "₹1,20,000"). Never drop or abbreviate a unit to make a figure fit. No other sizes; the layout kit snaps to this scale and `design_review.py` reports a fifth text size.

**Spacing:** an eight-point grid. Gaps between boxes and padding are multiples of 8 px on the 1280 x 720 page.

## Required Workflow: the Deck Loop

Run these steps in order. Do not skip to building. Steps 4 to 6 repeat at most 3 times.

1. **Intake: read the brief, ask at most five short questions, then go.** Briefs are often one line. Check the brief against the nine questions in [references/brief-and-structure.md](references/brief-and-structure.md), listed here by how much the answer changes the deck. Ask, in one message, at most five of those it leaves open, in this order, each as one line with a one-line default, so that "go with your defaults" is a full answer. Take the defaults for the rest and list them in one closing line ("I will also assume: ..."):
   1. Does the audience decide something or are they being informed, and what is the one ask? When the brief lists options, the default is that you recommend one and say it is your proposal; "they choose" is not an ask.
   2. Which points must be covered? If a message refers to points that are not in it, say so and ask; do not guess them.
   3. Which numbers do we have, and where do they come from?
   4. Do they already support the idea (yes, no, not known)? This chooses the structure in step 3. Skip it when there is no decision.
   5. What hurts today?
   6. One slide or a deck, and how long is the slot?
   7. Presented live, read alone, or both? How much detail should each chart show?
   8. Is this new, or an extension of something with a track record?
   9. Who presents, who picks the final version, and is there a brand template or reference deck?

   **Two questions about the look, asked with the others and outside the count of five.** (a) "Do you have a brand colour and a logo for this deck?" Ask once per person: when the answer is already in the project's notes, use it and do not ask again. Make the theme with `python3 layouts/build_layouts.py theme <name> --accent "#RRGGBB"`, and name the logo in the spec: `"logo": "logo.png"` (a PNG or JPEG in the person's own folder, by a path from the spec's folder; `{"file": ..., "height": 24 to 56}` for another height). The logo stands at the top right of every titled slide, and the title's box ends before it, so a long title wraps and never runs into the logo. The logo file and the brand's name stay in the person's folder, never in this skill's folder. (b) "Should the slides show source lines? (default: yes)" Ask for every deck. A deck for an outside reader keeps them. If the person says no, set `"source_lines": false` at the top of the spec: the "Source: ..." text is left off every slide, while each slide's `"source"` stays in the spec (the figure checks read it), and notes and the mark for assumed figures still print. Then audit with `--allow no_sources`.

   Open the message with one or two lines on what you took from the brief. A gap that this brief raises by itself and that would change the answer takes one of the five places: a figure with no currency, a request inside or on top of the budget, a total given as a count and a value whose parts are given as counts only, parts that do not reach their total. Never ask what the brief already answers. If the brief does not say what the thing is, say that the first draft will be a frame with marked gaps; a frame is shown as text only and is never built into slides until the user supplies the points or asks for the frame as slides. Owners and dates are not asked up front; they stay open items in the text you show in step 3.

   If the user does not answer, or says to go ahead, take the defaults, list them as assumptions, and continue with what you have. If a message looks dictated or cut off, state the reading you took and carry on. Mark every gap as an open item (`[DATA NEEDED: ...]`, `[SOURCE NEEDED: ...]`). **Never invent statistics, quotes, sources, owners, dates or examples, and never chart "illustrative" numbers.**

   Then run three checks on the user's points yourself (same reference, section 2): **coverage** (why, what, how, how much, who, what next; add what is missing and mark it "added"), **challenge** (what this audience would push back on; offer an answer to accept or reject), and **claims of practice** (list only what the user confirms; show recommended practices as a done, planned, not planned tick list).

   **Optional engagement plan.** When multiple teams must coordinate or conflicting inputs could change the answer, use `templates/ENGAGEMENT.md` after intake. Fill its five prompts in `DECK.md` and update the plan as gaps close. Skip it for simple deck requests. Keep the plan off the slides unless requested.

2. **Analyse before you write.** Work out the 3 to 5 numbers that answer the question and write them, with the arithmetic, in `DECK.md` under *Numbers that answer the question*. Typical moves:
   - Share of the total that each item drives, and the gap to the target.
   - Ranking by impact on the goal, not only by size.
   - What-if: the result if the top 1, 2 or 3 items are fixed (for example, the network rate after fixing the worst sites).
   - Cost, saving, payback, or share of budget for any ask.
   - Every figure you work out goes in the spec's `"derived"` list with its working and what it assumes (rule 1 below); the person sees it in step 3, before any slide.
   - Check that every total, share and difference adds up. Recompute each number that will appear on a slide from the source and keep the working; "looks about right" is not a check. Verify the population, denominator and elapsed period before comparing results. Show counts alongside rates when the two rankings disagree. Test the competing explanation. Use optional [evidence checks](references/chart-design.md) for declared claims in JSON. These are separate from the visual audit.

   If the brief gives no data, say in the title or lead slide that the deck is a hypothesis, put no precise numbers on slides, and list the data that would test each claim.

   **Challenge the recommendation before building a decision deck.** Name the strongest feasible alternative and explain why it loses. Recompute the decisive number from the supplied Excel files, including required costs and the correct denominator. Reconcile conflicting definitions at the same cutoff (signed, paid and still active can give different counts). If the conflict cannot be settled, show both outcomes and leave the decision conditional.

   State the test and the breakpoint where the answer changes. If priorities are missing, give the choice under each priority and ask which governs. Never invent thresholds, dates or owners. Mark gaps with `[DATA NEEDED]`. Record the result in the optional `decision` block described in `references/spec-fields.md`. Repeat the named metric and value in the executive summary and the ask. Show the alternative and breakpoint in the body. Compare the actual wording with the calculation before sign-off. This review is separate from the visual audit and does not change READY.

   If there is an engagement plan, test its competing explanations against the workstream findings. Carry unresolved inputs that could reverse the decision into the breakpoint or conditions. Recheck the decision at the planned review points.

3. **Choose the structure, then write the storyline before the slides.** First pick one structure from the brief and say it in one line with the reason, so the user can overrule it ("Structure: answer first, because this is a funding request to a sponsor who knows the background. Say if you want a story arc instead."). Set it in the spec as `"structure"`. The choice, in full in [references/brief-and-structure.md](references/brief-and-structure.md):
   - `answer_first` (the default): a decision or funding request, a strategy proposal to its sponsor, an incident report, any informed audience. Answer and ask, reasons, evidence, ask.
   - `story_arc`: a case study, or an audience that is new to the problem, does not yet agree there is one, or will resist. Setting, what changed, rising evidence, turning point, proposal, ask.
   - `exception_report`: a routine update, steering committee or monthly review. Status, what is off track, decisions needed, what is next, in the same order every time.
   - `reference` or `teaching`: a document to look things up in, or training. No argument shape.
   - If there is a decision and you do not know whether the audience supports the idea, write **two storylines** (answer first and story arc) on the same facts and ask, with a three-line guide on which to pick when. On a single slide the structure is the order of its parts.

   Then write the governing thought (one sentence: the answer and the ask), then every slide title in order. Rules:
   - If there is an engagement plan, start with its decision. Group workstream findings by the questions the audience needs answered. Bring outstanding review points and conditions into the closing ask.
   - Reading only the titles gives the whole argument.
   - One new idea per slide. For a live presentation, a repeated chart must reveal new evidence and advance the explanation. Use [storyboards](references/chart-design.md#c-plan-a-sequence-and-test-the-handoff) when live and standalone versions need different pacing. Check the standalone version without speaker notes.
   - A monitoring report can end on a named exception or lookup. Set `purpose` to `monitor` only for a report with no decision, ask or action list.
   - Titles are full-sentence takeaways of at most 15 words. No labels (`"Overview"`), colon titles or em-dash pivots.
   - Every recommendation has a slide with the evidence on the criteria that decide it (for example, "Thailand first" needs a slide that compares the countries on those criteria). If the data is missing, that slide shows the criteria and marks the gaps.
   - The ask says exactly what is approved: scope, cost, owner and date.
   - For **12 or more slides**, map the evidence sections to their actual page ranges in the executive summary. Give each section a question and a short answer supported by a title in that section. Check the ranges after reordering slides. Close with the same decision and every exception, for example “Reserve A unless a crew is lost”. See the long-deck example in `references/spec-fields.md`.
   - Write a draft spec now (the `structure`, and each slide's type or layout, title and main fields; step 4 completes it), choosing each layout as described under *Pick each slide's layout* below. Run `scripts/critic_storyline.py spec.json` on it and fix every `HIGH` issue, except missing owners or dates that are already open items.
   - Go through its **Claims to trace** list: absences ("None"), absolutes, rankings and ratings. Find each one in the data or the brief and record it in the slide's `claim_basis`, a list with one entry a claim: `[{"claim": "No site missed a week", "basis": "Order log, weeks 1 to 26"}]`. If nobody measured it, write "Not measured" or remove it. The critic finds wording, not truth, so also read for invented claims it cannot spot.
   - **Name the reader.** Write in the spec who the deck is for and at least three questions they will ask on seeing it, each with the slide that answers it or why it stays open: `"reader": {"who": "...", "asks": [{"q": "...", "slide": 3}, {"q": "...", "open": "..."}], "knows": ["short forms they use"]}`. A question with no slide is a slide to add or an open item to report.
   - **Show the text and wait.** Save the brief and every answer the person gave, word for word, in the file named by `"brief_file"`. Run `python3 layouts/build_layouts.py storyline spec.json` and send what it prints, under the structure line and the governing thought: every title with its layout, and under each slide what the person did not say and must check (figures you worked out with their working and assumption, assumed figures, why two periods share a picture, what a comparison compares, what you need from them), then the reader's questions and the figures of the brief that are on no slide. Add the must-cover point that has no slide, if any. Keep it to what fits a phone screen; no prose around it. When you offer two storylines, print the slides once and give the second order as a line of slide numbers. Build only after they approve, unless they said at the start to go straight through.

4. **Build.** Complete the draft spec from step 3 and build both versions with `python3 layouts/build_layouts.py both spec.json out/deck.pptx` (it draws `layout` slides and hands `type` slides to `scripts/build_deck.py`; run `build_deck.py` directly only for a chart-only spec). When two storylines were shown, build only the one the user picked. Chart rules:
   - Choose [adaptive sizing](references/chart-design.md#adaptive-chart-sizing) for a new line chart, waterfall or bar-only ranking. Use `"chart_layout": "full_width"` when the chart carries the message. Use `"chart_layout": "commentary"` with one to three short heading/body pairs to explain a mechanism, constraint or action alongside it. Keep existing layouts during cleanup.
   - Keep a readable scale when labeling selected points. Omit unnecessary gridlines and duplicate rows of values below the axis. Use `null` for missing observations and 0 for measured zero. Distinguish pending periods from missing records. Use `first_forecast` for the first projected index in new specs. Preserve existing `forecast_from` boundaries.
   - Bars are sorted largest first by default. Set `"sort": false` only for a natural order such as time.
   - Accent only the bar, point or row that the title talks about. Everything else stays gray. On a `waterfall`, set `highlight` to the step the title names (without it, only the largest step takes the accent). On a `diverging_bar`, set `focus_side` (`"pos"` or `"neg"`) to the side the title is about; the other side stays gray.
   - Name the highlighted item in the title. The builder writes that word in the accent colour, so the sentence and the mark read as one (`title_accent` sets it by hand). A comparison line named in the title gets its name and last value at its end.
   - Label the data itself, never a separate legend. The builder names series on the marks. See [data storytelling](references/data-storytelling.md) for the six lessons the chart rules follow.
   - When the title states a breakpoint or threshold on a `line_chart`, put it on the line with `marks`.
   - One number format per chart: use the same unit and decimals as the title (`prefix`, `suffix`, `decimals` on `waterfall`).
   - Page furniture, in a chart-only deck: deck `sections` + slide `section` for the tracker, and `sticker: "Preliminary"` (or `"Hypothesis"`) until the numbers are final. A deck with layout-library slides is built without them, because only its chart slides could show them and their titles would sit lower than the rest; say "Draft" on the cover instead.
   - Pages with few rows open up to fill the page. If the audit still reports an empty lower area, fill it with content you have, never with invented content: exec summary `ask`, hero `metric_bar` (only when the parts are known), decision `facts` or `criteria`, timeline `trigger`. All optional fields: `references/spec-fields.md`.

5. **Audit.** Run `scripts/audit_deck.py deck.pptx`. Fix every `FLOOR` and `REFLEX` finding. `DRAFT (N open items)` means the deck is clean but has gaps that only the user can fill; run with `--final` before the deck is presented. Use `[XX]` for an unfilled value only in a draft. For conventions required by the brief, record the reason in `DECK.md` and repeat the corresponding `--allow` flags from `references/gates.md` on every audit. Check every geometric overlap against the render.

6. **Render and review every slide like a designer.** This is the one visual review; the audit cannot tell whether a slide looks good. Run `python3 scripts/design_review.py deck.pptx --out review/`. It renders every slide, writes `squint_sheet.png` (each slide beside a blurred copy) and prints `RULE` lines (exact rules that are broken: text sizes, contrast, line length, accent count, the 8 px grid, alignment, title position, the gap under the title, the bottom edge; fix all of them, `--strict` fails while any remain) and `LOOK` lines (where to use judgement). It is not a score. Open the blurred copy first, then the full picture, and answer the eight questions in [references/design-review.md](references/design-review.md):
   - Where does the eye go first, and is that what the title names? Is everything else quieter (accent on the proof only)?
   - Are related things grouped, edges aligned, and spacing even? Is any box half empty or the page lopsided?
   - Is it readable (12 pt or more, enough contrast, short lines), and does the title sit in the same place as on every other slide?

   **Write the review down, for every slide, every time.** The run writes `review/review_notes.json` with one entry a slide. For each slide fill `"eye_goes_to"` (what stands out first in the blurred copy) and either `"findings"`: a list of `{"what": ..., "fix": ...}`, or `"nothing_found": true`. No slide is skipped because it did not change or looked fine last time. Fix the findings in the spec, rebuild and run the review again: an entry belongs to one picture of the slide, so a slide that now looks different gets a blank entry (the earlier one is kept under `"earlier"`) and has to be looked at again, while an unchanged slide keeps its entry. A finding that stays on the slide needs `"left_because"`, and is reported to the person. Do this for both versions, each in its own folder. The deck is not ready until `python3 scripts/design_review.py deck.pptx --out review/ --ready` prints `REVIEWED` for each file; it prints `NOT READY` and names the slides while any entry is blank, out of date or has an open finding, or an exact rule is broken.

   **When the review changes a slide a lot, the person chooses.** Small fixes (spacing, wording, one colour) are applied without asking. A substantial change (another layout, another main picture, a different thing given the emphasis) is also applied, and the new slide is the one in the deck, but before you make it, save that slide's block from the spec to `review/before/slide-NN.json`. When the rebuilt picture differs a lot from the reviewed one, the run writes `review/before_after_slide_NN.png` and asks for `"change": {"what": ..., "why": ..., "restore": "before/slide-NN.json"}` in the entry; `--ready` fails without it. Hand the person each before and after picture with the one line on what changed and why, and put the earlier block back if they prefer it.

   **Then have the deck read by someone who did not build it.** You read your own intent into your slides, so your own review passes them. Follow [references/reader-review.md](references/reader-review.md): a fresh reader gets only the brief and the slide pictures (when you can start a separate agent you must use one; your own read is the fallback, and you say so in the report), reads as the audience named in the spec, and lists every correction they would send back. Fix what you can from the brief, run it once more, and report to the person only what is left, with the reader's count.

   Fix content problems in the spec (shorten, split or change layout). A fault in a shared layout is reported, not patched during a deck run (see step 7). For chart slides also use [references/data-storytelling.md](references/data-storytelling.md). Then check:
   1. The title is the takeaway, and the accented element is the one the title names.
   2. Keep titles aligned. Adaptive charts omit decorative title and footer rules.
   3. No text overlaps, is clipped, or crosses a line.
   4. Bars are sorted, labels sit at the bar ends, and only one element uses the accent.
   5. Every number in the title appears on the exhibit in the same unit and format.
   6. Check the proportions, text wrapping and data labels at presentation size. Check one supporting value, gaps and forecast boundaries. Shorten or split crowded pages.
   7. No slide repeats another slide's message.
   8. Every content slide has a source line.

7. **Fix and repeat.** Fix what steps 5 and 6 found, then rebuild, re-audit and re-render. Stop after 3 rounds even if issues remain.

   **A deck run never changes the checks or the shared layouts.** Do not edit anything in `scripts/` or any `layouts/*.py` to make a deck pass: not the audit, not the design review, not the critic, not a layout another deck uses. Fix the slide (shorten, split, choose another layout, or add a new one under `layouts/custom/`). If you believe a check is wrong or a shared layout has a fault, leave it as it is, keep the finding, and report it to the user with the slide and the exact message. Before you report, run `python3 scripts/check_skill_files.py`; if it names a file, undo that change.

8. **Stop and report.** Stop when the audit is `READY` (or `DRAFT` with only open items), the critic has no `HIGH` issue except open items, and the designer review prints `REVIEWED` with `--ready` for both versions (step 6). Never call a deck ready, final or reviewed without that line; if you could not complete it, say which slides were not reviewed. Then give the user: the deck path, the title list, the audit status, the `REVIEWED` line of each version (slides looked at, findings fixed, findings left and why), the open items you need from them, and any assumptions you made. If you stopped after 3 rounds with issues left, list them. Include the result of `scripts/check_skill_files.py` and any check you think is wrong.

### Five rules that save the person a round of corrections

A first draft is judged by how much the person has to correct. Each rule below comes from corrections people made to first drafts. `check` fails on every one, and `build` refuses a deck with no reader or no brief file. Examples: [references/first-draft-rules.md](references/first-draft-rules.md).

1. **Every figure has a known origin.** It is in the brief file (the person said it), from a named outside source (`"researched": true` on the slide), assumed because the person asked (`"assumed"`), or worked out by you. A figure you worked out goes in the deck-level `"derived"` list: `{"figure": "about 165", "working": "50 / (15 / 50)", "assumes": "the same share passes next year"}`. `check` redoes the arithmetic. **A rate or an average is the dangerous kind** (so many a month, the average size, how many are needed "at this rate"): it treats every item as the same size, and the person usually knows they are not. Leave it off the slides unless their own words ask for it (`"asked"` quotes them); offer it as a question instead. A figure the person gave as a guess ("maybe around 150 or so") is shown once, as their estimate, and `storyline` asks them to confirm it.
2. **One period on one picture.** This year's result beside next year's target reads as one run, as if the result counted towards the target. Give each period its own slide: what was found and where it stands now, then what the next period needs. When comparing the periods is the message, say why in `"compares_periods"` and keep them visibly apart.
3. **Measures of the same things travel together, and parts reach their total.** When the brief gives a count and a value for the whole, show both at every stage and for every part. If the person gave only one for the parts, or parts that do not add up to the total, that is a question for step 1, or `[DATA NEEDED: ...]` on the slide. Never show a total whose parts the reader cannot add up. When an amount and a count both exist, draw the amount and write the count under it (`whole_and_part`; a state whose amount is not known is drawn as not yet split, never guessed).
4. **A comparison starts from the reader's question.** Before choosing columns, write what the reader wants to know about every row ("how far has each one got?", not "how is each one organised?"). Every column is a measure that answers it, the same for every row, and an unknown cell says "Not published": never estimate someone else's figure. Rows of like things on the same measures are a picture, not a text box: use `compare_rows` (one row an item, with a row of circles for the stage reached when there is one), `heat_table` or `range_bars`, and no `"no_picture"` record is needed. This holds for any set of like things, not only companies: projects, use cases, vendors, departments, plants or risks judged on the same measures. It is not the default for everything with rows: when one measure carries the message and it is an amount, draw the amounts; when the items are steps, parts of a whole or dates, draw the flow, the share or the timeline. When the person names two and says "and a few more", find at least three more, the closest to the reader's own business first, and add the reader's own organisation as the marked row when it has figures. A stage column needs `"stage_basis"`: the published evidence that puts a row at each stage. A choice between exactly two options (lease or buy, supplier A or B) goes in `two_options`: one column an option, one row a measure, the better value of each pair in bold, the recommended option on a band that says so.
5. **Read it as the reader before the person does.** The `"reader"` record in step 3 and the independent reader review in step 6. The reader's first question about any set of options is "which one do you recommend?": one option is marked as chosen and the ask names it (`"no_recommendation"` only when the person wants the options left open). A summary's title leads with the answer or the ask, not with a result joined to a later target. Notes to the person who asked for the deck ("as given in the brief", "our draft, to be confirmed") go in your message, never on a slide. The ask must be something the reader can say yes to today: if the fee, the firm or the date is still open, ask for agreement in principle and say when you return with the rest. The reason you give for the recommended option is shown in the deck (the options compared on it) or named as an open point. A deck of eight content slides or fewer has no text summary: the first content slide's title gives the answer and the ask closes. A cover or agenda that lists sections lists all of them or none. A short form the reader would have to decode is spelled out once, or listed under `"knows"`.

Only a gallery or a sample of layouts, with no brief and no reader, sets `"layout_sample": true`.

### Colour, order and sections in a status deck

These come from a reader's corrections to a status deck. `check` fails on the ones it can test.

1. **A state has one colour scale, and it follows the theme.** Finished work is the darkest shade of the theme colour, work under way is lighter, planned work is an outline, late work is red. Never grey for finished and dark for under way. In `gantt` give every row a `"state"` (`done`, `in_progress`, `planned`, `late`) and `"done_until"` for the finished part of a bar; `progress_to_total` and `whole_and_part` use the same shades. The layout draws the key. Do not set `"highlight"` on a slide coloured by state.
2. **A highlight has a reason the reader can see.** If the title does not say why one row is marked, the row says it: `"highlight_reason"` ("Decision needed today", "Furthest behind") is required with a highlight in `compare_rows`, `plain_table` and `coverage_marks`. With no reason, take the highlight off.
3. **Unknown is not zero.** A count nobody has reported is `"done": null` in `progress_to_total`, drawn as "Not reported". An empty bar means zero and nothing else.
4. **Every mark is explained on the slide.** Circles, diamonds, dashed bars and shades each have a key or a label. `compare_rows` writes what its stage circles stand for; write `"stage_basis"` for how a row earns a stage.
5. **Stages run in the order of the work.** Left to right, or top to bottom, from the first stage to the finished one (requirement, design, build, test, live). Never put the finished state first because it is the good news. This holds in `whole_and_part`, `chevron_flow`, `compare_rows` stages and `gantt` rows.
6. **One order through the deck.** The agenda sets the order of the parts. Every later slide that lists the same parts (a summary, a status table, column heads) lists them in that order.
7. **A section slide before each part.** In a deck of 12 slides or more with an agenda of three or more parts, repeat the agenda before each part from the second on, with `"current"` set to that part's number: `{"type": "agenda", "title": "...", "items": [...], "current": 2}`. The part that starts stands on a band. `"no_section_slides"` with a reason waives it.
8. **A budget is one whole.** Allocated, spent and left are parts of one amount: draw them as one bar (`hero_metric` with `"metric_bar"`, or `whole_and_part`), or `progress_to_total` for several budgets. Three separate figures make the reader do the subtraction.
9. **A thank-you slide only when the person asks.** Use `thank_you` as the last slide, after the ask or the next steps. The ask stays the closing slide for every check.
10. **A process card leads with its date or key number.** In `chevron_flow` each step has a card under its arrow: the date or the key number stands large at the top (`"number"`, with `"number_label"` under it), then up to three short lines, written without bullets. Give every step a number or none; `check` reports a mix, because a card without one starts with an empty band. When the steps have a state, give each a `"state"` and the arrows take the state shades with a key.
11. **Due dates stand in a column of their own.** When the items of a status slide have due dates, the reader asks "by when?" of every row: in `progress_to_total` add `"columns": ["Due", "Owner"]` and give each item `"cells"`. A date nobody has set is drawn as "No date set", never left blank and never hidden in a note. `check` reports dates written inside notes.
12. **The presenter's own words go in `"speaker_notes"`.** A text or a list of lines on any slide; it is written into the notes of both versions and never drawn on the slide.
13. **A deck the person wants without an ask says so.** `"no_closing_ask": "<the person's words>"` at the top of the spec; the closing slide is then not held to a decision, an owner and a date. Never set it on your own.
14. **Figures of equal rank take one size.** Big figures that stand side by side (tiles, parts of one bar, the cards of a process) are set in one size: the largest at which every one of them fits. Do not let each figure shrink to its own box. If a word such as "About" is what makes one too wide, put it on its own smaller line above the figure. The audit reports a row of figures at mixed sizes ("Equal figures at different sizes"); in a custom layout, work the size out once for the row (`d.one_line_size` for each, then the smallest) and pass it to every figure.
15. **Numbers on a scale say what they count.** A row of bare 1, 2, 3 above a plan is a puzzle. In `gantt`, `"unit_name"` ("Week", "Sprint", "Week of month") is required whenever the steps are numbers, and is written beside the scale. In a custom layout, label every numbered scale the same way.
16. **Backup slides stand behind an appendix divider.** Slides after the thank-you slide, and slides marked `"backup": true`, are backup: put `{"layout": "appendix_divider", "title": "Appendix"}` before the first of them (optionally with `"contents"`, one line per backup slide). `check` fails without it. The order at the end of a deck is: the ask or next steps, the thank-you slide if the person asked for one, the divider, the backup slides.
17. **The page number, the title and the logo never move.** Every slide type draws them in the same boxes, and the audit reports a page number that stands in another place or size on some slides ("Page number moves between slides"). A custom layout gets all three from `d.header(s, c)`; never draw a page number or a title of your own.

### Pick each slide's layout from the library

After the storyline and before building, choose a layout for every slide from `layouts/CATALOG.md` (103 layouts: 79 visual layouts drawn by `layouts/build_layouts.py`, 24 chart and table layouts drawn by `scripts/build_deck.py`, which also draws the plain `cover`). [references/consulting-layout-coverage.md](references/consulting-layout-coverage.md) maps the slide and chart types consulting firms use to these layouts and lists what is left out or still missing. Full steps are in [references/layout-library.md](references/layout-library.md).

**The order is fixed, and a text box comes last.** Card layouts accept any text, so they always "fit"; that is why they must never be the first thing tried. For every content slide go through these steps in order and stop at the first that works:

**Decide with these tests, in this order. Each has a yes or no answer; do not skip one because a later answer looks obvious.**

| Test | How to answer it | If yes |
|---|---|---|
| 1. Does the title make one claim? | Split the title at "and", "while", "but" and at a semicolon. One claim means one clause with a figure or a named thing. "Two of five clinics miss the target" is one. "Two of five clinics miss the target, and the fix costs 40 thousand" is two. | Go to test 2. If no, go to test 3. |
| 2. Does one picture layout draw that claim? | Find the claim's row in `shapes`, run `suggest`, and read "use when" and "not when" in `layouts/CATALOG.md` for at least two of the layouts. A layout draws the claim when none of its "not when" lines is true, every required field can be filled from the brief, and `limits <layout>` holds the content without dropping an item. | **Single layout.** Use it and stop. If no, go to test 4. |
| 3. Does one layout already draw all the claims together? | Same reading as test 2, for layouts whose description names every claim (for example `funnel_and_forecast` only for a funnel, a forecast and a pipeline together; `chart_callout` for a chart and one reading of it). | **Single layout.** If no: can each claim be drawn by one component from `build_layouts.py components` (funnel, bars, stage_rows, process_arrows, callout, pipeline_row, meeting_band), with two or three components in all? Then **compose** (`"layout": "composed"`). If a claim has no component, go to test 4. More than three claims is two slides: split the title. |
| 4. Can the claim be drawn at all? | Name the drawing in one phrase from this list: lengths to scale, a whole cut in parts, a band whose width is the amount, marks along a line, nodes and links, marks on a scale, a tree. If one applies and no layout draws it, that is a missing layout. | **New layout** in `layouts/custom/` ([references/layout-library.md](references/layout-library.md) section 2): copy the nearest layout's function, keep its slot names, and run `check`, the audit and the design review on it in both versions. If none applies, the content is a plain list: go to (e). |

Three things settle the common doubts. A combination is never chosen to fit more content on a slide: each component proves a part of the title, and content the title does not mention goes to another slide or the notes. A new layout is never chosen because an existing one "looks plain": it is for a claim no layout or component draws. And when tests 2 and 3 leave two layouts equally good, take the one with fewer boxes of text.

The steps below say the same in full.

   - **(a) Say what the message shows.** Write the slide's question and its answer (the title), then name what the answer shows: amounts or a gap, a share, a change, a flow that loses or splits amounts, steps in order, who does what when, who serves or reports to whom, causes or a breakdown, positions on a scale, the same measures for several like items, or evidence in someone's words. `python3 layouts/build_layouts.py shapes` lists these with the layouts that draw each.
   - **(b) Compare at least two picture layouts** from that row and from `suggest`. Read their "use when" and "not when" in `layouts/CATALOG.md` and run `limits <layout>`. Take the one that draws the title's claim.
   - **(c) If the title has two or three parts and no single layout draws them together, compose the slide** from components: `"layout": "composed"` with an arrangement and a component for each part (`python3 layouts/build_layouts.py components`, [references/components.md](references/components.md)). Each component states in `"proves"` which part of the title it proves; the first is the main one and takes about two thirds of the slide; three at most. A layout such as `funnel_and_forecast` was drawn for one scenario: use it for that scenario, and compose for any other combination instead of bending the content into it.
   - **(d) If a part has no drawing at all, draw a new layout for this message** (step 4 below). A new drawing beats a card.
   - **Never choose a layout for content you do not have.** A quote slide with no quote, or a figure slide whose figure is `[DATA NEEDED]`, is an open item for the handover, not a slide; `check` fails on it.
   - **(e) Only when (b), (c) and (d) have all failed, use a card or table layout**, and record on the slide what you tried: `"no_picture": {"shows": "...", "tried": [{"layout": "...", "why_not": "..."}, {"layout": "...", "why_not": "..."}], "new_layout": "the drawing you considered and why it fails"}`. `check` fails, and `build` refuses, for any card or table slide without this record (the layouts counted are listed as LAST RESORT by `suggest`). The record is read by the user at handover: list every such slide and its reason. A record written to get past the check, with no real comparison behind it, is a fault.

1. Write the question the slide answers. Run `python3 layouts/build_layouts.py shapes`, then `python3 layouts/build_layouts.py suggest "<question>" --items <n>`, and read the "use when" and "not when" of the top results. `suggest` lists picture layouts first and card layouts under LAST RESORT.
2. **The picture follows the content.** Two slides get the same layout only when their content has the same shape, and no layout is a template for the deck. `check` fails a deck where three slides in a row, or more than a third of a deck of six or more content slides, have the same look (rows and tables count as one look); `"similar_slides_ok": "<why>"` at the top of the spec waives it when the deck really is a set of like tables. Card and table layouts are for content that is a list of points and nothing else; `check` reports a deck where most slides are words in boxes. Options that differ on a figure (cost, time, risk) are a comparison on that figure first and cards second; when cards are right, give each option `pros` and `cons` instead of `points`. Use a chart layout (`"type"`) for a data series or a scored table; a deck drawn with the library keeps one look when its summary, number and closing slides come from the library too (`big_number` for a cost or benefit, `next_steps` for the closing ask).
   **A box is as large as its content.** `check` reports boxes that are about half empty in either version and a line repeated in every box. The fix is more of the brief's content or a layout that suits this much of it, never filler such as "Status: to be confirmed" in every card.
   **The picture must prove the title's own claim.** Ask what the reader should see first, and make that the title's figure or the element the title names. A title that states one figure ("nine of 14 desks have no owner") is proved by that figure shown large with its working (`big_number`), not by a chart of a different split with the figure in a side note. A closing ask states the decision once and lists what follows it, each action with its own owner and date; three "actions" with one owner and one date are one decision cut in parts. `check` names both faults. On `chevron_flow` and `roadmap` the last step takes the accent; when the title names another step, set `"highlight"` to its number (1 for the first) and keep every step. Never drop a step, or switch to another layout, only to move the accent.
3. Check the fit with `python3 layouts/build_layouts.py check spec.json`. Over the limit means shorten or split, never shrink the type.
4. **If no picture layout fits, create one; do not fall back to cards.** `suggest` ranks by wording and always lists its nearest layouts, so judge the fit yourself: when every picture candidate's "not when" applies, or the content would have to be bent or cut to fit, nothing fits. Decide the drawing from what the message shows: amounts become lengths or areas to scale, a flow becomes a band whose width is the amount, an order becomes marks along a line, a relation becomes nodes and links, a position becomes a mark on a scale. Put the title's claim where the eye lands first and give it the one accent; words label the drawing and do not replace it. `references/layout-library.md` section 2 has the method. Copy `layouts/custom/_template.py`, draw it with the kit, decide about icons by the test under Hard Bans and record the answer with `icons.decide`, give it a catalog entry and placeholder example, run `build_layouts.py catalog`, and tell the user a new layout was added. It is then available to every later deck.
5. Build with `python3 layouts/build_layouts.py build spec.json deck.pptx --theme <theme>`. One spec can mix visual slides (`"layout": ...`) and chart or table slides (`"type": ...`). The default theme is `white_teal` for any deck built with `build_layouts.py` (use this command for every new deck; say "the teal default" to the user). `neutral_slate`, described under Default Palette above, is the default only when `scripts/build_deck.py` is run directly on a chart-only spec; any theme in `themes.json` works, and `build_layouts.py theme <name> --accent "#RRGGBB"` makes one from a brand colour.
6. Colours and fonts are linked to the PowerPoint theme in every deck the skill builds without a firm template (visual, chart-only or mixed), so the user can recolour the finished deck in PowerPoint with Design > Variants > Colors. Tell them this when you hand over the deck. In a custom layout, name colours (`accent`, `ink`, `muted`, `panel`, `tint`, `line`, `card`); never write a colour code.

### Always deliver two versions: the pre-read and the presentation

A deck that is read alone and a deck that is shown while someone talks need different slides. Unless the user says they want only one, every brief gets both files, and the user chooses. Full rules are in [references/two-versions.md](references/two-versions.md).

1. Write the spec once, in full, for the **pre-read**: a reader with no presenter must understand every slide.
2. The presentation keeps each slide's layout and cuts the words inside it: one short phrase a cell at 14, 18, 20 and 28 pt, with the lead, the note and the detail lines in the speaker notes. An organisation chart stays a chart and a process stays its arrows; never replace a picture with rows of large text. Give a slide a `"present"` block with the shorter wording, and a `"title"` of 54 characters or fewer so it stays on one line. Same facts, same numbers.
3. Before writing a slide, run `python3 layouts/build_layouts.py limits <layout>`: it prints what each field holds in the pre-read and on screen. A dense process becomes an overview and then one slide for each step worth talking about (`flow_focus`, two or three at most); a long list continues on a second slide of the same layout. After a dense picture, give one figure a slide of its own. No look on more than a third of the slides.
   Then run `python3 layouts/build_layouts.py check spec.json`. It builds both versions and reports: content over a limit, a number the presentation shows and the pre-read does not, a title figure that the screen dropped, `"present"` wording the screen does not draw, a slide whose lower part is left empty, and a deck in which one look carries more than a third of the slides. Fix every line before building. It also names every accented element and warns when the slide's title does not point to it. The accent goes only on what the title is about; set `"highlight"` to choose it, and leave it out when the title is about the whole set. Titles start at the same place on every slide, so prefer a title that fits on one line.
4. Build with `python3 layouts/build_layouts.py both spec.json out/deck.pptx`. It writes `deck-pre-read.pptx` and `deck-presentation.pptx`. Render both and **look at every slide, not a sample**: compare each presentation slide with its pre-read slide, and check that each body belongs under its title.
   **Keep data apart from the brief.** A long export or tracker extract goes in its own file named in `"data_files"`: its figures are traced like the brief's, and its sentences are not points the deck must cover. A fact the person expects and has not had confirmed is written with "to be confirmed" beside it and recorded on the slide as `"unconfirmed": [{"fact": "...", "confirm_with": "..."}]`; it is listed for the person in `storyline`.
   **Check coverage against the brief itself.** Save the brief word for word as a text file beside the spec and name it in the spec (`"brief_file": "brief.md"`). List its points in `"brief_points": [{"point": "...", "slides": [n]}]`: every sentence and list item that has content, not only the headings, and always any option the brief says was considered or rejected. Then run `python3 layouts/build_layouts.py coverage spec.json` before handover. It reads the brief and reports a point whose words reach no slide, a process that has fewer steps on the slide than in the brief, a figure that lost its qualifier ("over 40%" shown as "40%"), and a point whose named slide says nothing about it. A line of the brief that is an instruction and not content goes in `"brief_not_on_slides"`. Fix every `MISSING` line; `check` runs the same comparison when `brief_file` is set.
   **The pre-read keeps every step and every qualifier.** A message about the presentation version is solved in the slide's `"present"` block or by the automatic second slide, never by merging steps or shortening the pre-read. When the user wants the pre-read alone, set `"versions": "pre-read"` in the spec: the presentation is then neither built nor checked.
5. Run steps 5 and 6 of the Deck Loop on **both** files.
6. Hand over both and say which is which: the pre-read to send as an attachment, the presentation to show in the room.

### Assumed figures, only when the user asks for them

The rule stands: never invent numbers, and never chart "illustrative" ones on your own. The one exception is a user who asks, in their own words, for assumed or made-up figures (a test deck, a draft before the data exists). Then:

1. Set `"assumed_figures": true` at the top of the spec. Without it the build stops.
2. On every slide that shows an assumed figure, add `"assumed": [{"figure": "1,900", "what": "Open returns across the depots"}]` (or `"assumed": true` when every figure on the slide is assumed). Measured and assumed figures may share a slide; list only the assumed ones.
3. The builder marks those slides in the footer in both versions: **"Assumed, not measured: 1,900."** names the figures when the slide lists up to four, and **"Illustrative figures: assumed, not measured."** stands for a slide marked whole. Name the figures wherever some on the slide are measured, so the mark does not call all of them illustrative; a slide marked `true` counts every figure on it in the list. Do not write "illustrative" again in a `note` or `source` (the builder drops such an echo). The list of assumed figures is for the person who asked for the deck, not for its reader: it goes in the speaker notes of the last slide of both versions and in your hand-over message, and no slide is added (`"assumed_appendix": true` adds it as an appendix to the pre-read when the person wants one). `python3 layouts/build_layouts.py assumptions spec.json` prints the same list as text for your reply. Mark a figure on the slide that introduces it and where it is the point of the slide; a deck does not need every repeat marked.
4. The audit reports these slides as open items (`DRAFT`), and a `--final` audit fails until real figures replace them. Say so when you hand over.

If the user did not ask, keep `[DATA NEEDED: ...]`.

### Chart and table layouts

Rotate layouts to fit the content instead of repeating one template:
- **Minimal cover:** Title + short metadata line (audience, date) or nothing. Never a full-sentence subtitle.
- **Executive summary (argument ledger):** Each row answers one reader question (`question`, e.g. "Why not the alternative?"), states one claim (`headline`) and its evidence (`detail`), and may pull out the one `number` that proves it. Order the rows why → why not the alternative → what could change the answer, keep 3–5, and never restate the title in row 1. The `ask` closes the page in its own decision zone. Use `layout: "pillars"` only for exactly three short parallel reasons. Without questions the rows are numbered (no cards, no eyebrows).
- **Chart with commentary** uses 70% of the usable width for the exhibit and 30% for the explanation after the gutter. Use a table instead when the reader needs exact supporting values.
- **Chart + Data Table:** Sorted exhibit on the left (only #1/key series accented; context in light gray) + right-aligned table on the right matching the **exact same sort order**, plus a plain-text note below.
- **Dual ranked comparison:** Two sorted bar charts with a target reference line when comparing rank flips (e.g., count vs. rate).
- **Other asymmetric layouts:** One dominant element (60–65% width) + concise context column (35–40%).
- **Plain horizontal-rule table:** Thin gray horizontal lines only, zero row shadows, right-aligned numbers.
- **Decision / Ask closing:** Clear action, owner, and deadline.

### Chart and table selector (after the library, for data)

Use this table for slides whose content is a data series or a scored table, and for a chart-only deck. For a summary, a single figure, a process or the closing ask in a deck built with the layout library, pick from the library first (see *Pick each slide's layout* above). Match the **shape of the data in the raw notes** to one layout (rotate layouts—avoid 3+ identical exhibits in a row):

| What the raw text contains | Best `build_deck.py` `type` |
|---|---|
| Deck title, audience, date | `cover` |
| A long deck (8+ slides) or a workshop with 3–7 named parts; repeat with `current` as a section divider | `agenda` (items come from deck `sections` if omitted; a sentence title, never "Agenda") |
| 3–5 top-level takeaways / the answer and why | `exec_summary` (ledger: `question`, `headline`, `detail`, optional `number`; `pillars` for exactly three reasons) |
| Ranked single metric (`%` or count); omit table if it only repeats share | `chart_table` (table-free or paired) |
| Options compared on one value (NPV, cost), with a gap the title quotes | `chart_table` with bar `sublabel` (cost, payback), a `bracket` on the gap and 2–3 `takeaways` |
| Count + rate where top rank flips | `dual_ranked` |
| One headline stat + 2 short implications, with known parts or evidence behind it | `big_number` from the library (the figure with its working); `hero_metric` in a chart-only deck |
| A headline total whose breakdown is not given (e.g. a budget with no split) | `chart_table`: chart the facts you have (headcount, scope or phases), and put the unknown split in the table as `[DATA NEEDED]` cells beside the known total. A bare number on its own is not an exhibit. |
| Options, risks, or vendors across 3–5 columns | `comparison_table` |
| Launch/program status by workstream (`Ready` / `Follow-up` / `Blocked`) | `rag_matrix` |
| Phased milestones with dates and owners (3–5 steps) | `timeline` |
| Starting value → +/- drivers → ending total | `waterfall` |
| Time trend with optional projections, selected labels or events | `line_chart` |
| Multiple paths cross too often to follow one series | `line_panels` on a shared scale |
| Exact lookup by series and period | `time_matrix` |
| 5–8 categories compared Before vs After with `% change` row | `grouped_column` |
| 1 group's 2-part composition over time + CAGR split | `stacked_column` |
| 5–12 categories comparing Before → After delta cleanly | `dumbbell` |
| Actuals vs targets (executive scorecard) | `bullet` |
| Survey / Likert sentiment (positive vs negative scale) | `diverging_bar` |
| Initiatives scored on 2 axes (Impact vs Ease) | `matrix_2x2` |
| Vendors/options scored qualitatively (`Full`/`High`/`Partial`/`Low`) | `harvey_matrix` |
| Operating model / cross-team workflow across stages | `swimlane` (up to 5 lanes and 8 steps, no branches or loops) |
| Process with decisions, branches or loops; architecture; sequence; state; data model; org chart; journey | `diagram`: draw it with [diagram-design](https://github.com/cathrynlavery/diagram-design), then place its export (see Diagrams below) |
| Metric decomposition (Root KPI → drivers → root causes) | `driver_tree` |
| Who does, signs off, is consulted on or informed about each task (governance, hand-offs, "who owns this?") | `raci` (2–6 roles, up to 8 tasks, exactly one `A` per row; use only roles the notes name, never invent owners) |
| Final ask, owners, and due dates | `next_steps` from the library (the decision in a panel, the actions with owner and date beside it). `decision_ask` in a chart-only deck, or when the ask rests on `criteria` that a no-data next step must show |

## Diagrams (flowcharts, architecture and other box-and-arrow pictures)

Use the builder's own layouts when they fit: `swimlane`, `driver_tree`, `timeline`, `matrix_2x2`, `raci`. They stay editable in PowerPoint and the audit can read them. Hand off to [diagram-design](https://github.com/cathrynlavery/diagram-design) when the picture needs any of these: decision diamonds, branches or loops, more than about 8 steps, or a type the builder lacks (architecture, sequence, state, data model, org chart, journey, fishbone, flywheel).

1. Once per project, make the diagram use the deck's look: `python3 scripts/diagram_profile.py --theme <theme> --skill-dir <diagram-design skill folder> --marker-dir .`. This writes a profile with the deck's colours and font, a white background and offline fonts, and a `.diagram-design` marker so the skill skips its first-run style question.
2. Draw at the exhibit size, which is the viewBox `build_deck.diagram_viewbox(spec)` returns: 1152×544 full width, 1152×500 with a `note`, 760×544 beside `takeaways`. Use diagram-design's presentation type ramp (16 px node names, 12 px sublabels). Leave out its eyebrow, H1 and dotted paper; the slide's action title says what the picture shows.
3. Write the SVG `<title>` and `<desc>`; the builder turns them into the picture's alt text.
4. Run its `self_check.py`, then export with its own scripts: `export_png.py file.html file.png 2` and `export_svg.py file.html file.svg --system-fonts`. They need Python Playwright (`pip install playwright` at the same version as any Node Playwright already installed, so both use the same browser).
5. Place it: `{"type": "diagram", "title": "...", "image": "file.png", "svg": "file.svg", "note": "...", "source": "..."}`. The builder refuses a frame that does not match, a 1x export, and labels that would print under 12 pt.

The diagram follows the same rules as any exhibit: one accent on the one thing the title is about, every number from the data, and a `note` for anything the picture simplifies (for example, a check order the data does not record).

## Top 5 Diagnostic AI Tells (Fix First)

These 5 separated **80% of AI slides** from **21% of real consulting slides**:
1. **Anything above the title** (46% vs 8%) — No ALL-CAPS eyebrows, kickers, breadcrumbs, or pills. Start every slide with its title.
2. **Same-shape sentences** (40% vs 19%) — No colon-title stacks or em-dash pivots. Write short sentences you would say out loud.
3. **Production slips** (30% vs 7%) — Zero overlap, overflow, clipped labels, leftover placeholders (`xxx`, `[Detail]`, `Series 1`), or title/chart mismatches.
4. **Takeaway box or bottom banner** (18% vs 3%) — Put the takeaway in the title. No filled `"Key takeaway"` / `"So what"` strip at the bottom.
5. **Full-height colored edge strip** (17% vs 1%) — Leave slide edges clean; margins already frame the content.

## Hard Bans

- **No drop shadows** anywhere (bars, lines, cards, table dividers).
- **Boxes, panels, pills and number circles only as the layout library draws them**, where each one carries meaning: a box groups related content, an arrow means "leads to", a pill names a state (`Before`, `Now`, `Chosen`, `High`). No boxes added for decoration, no colored left/top accent lines on boxes, no status dots without a word beside them.
- **No rows of equal stat tiles** outside the `kpi_dashboard` layout — show the one proving number large (`big_number`) or in a chart; put the rest in a table.
- **No decorative icons, emojis, icons in circles, or stock 3D blobs.** The one permitted use of an icon: it stands for a recurring actor or thing the reader has to find again (a role, a team, a regular meeting, a system, a document, a site), it sits beside its label, every item of that kind on the slide has one or none has, all are one size and one colour, and a slide carries at most five. Never on bullets, numbers, charts, covers or card headings. Icons are off unless the spec sets `"icon"`, only `roles_along_flow` and `hub_cadence` take the field, and the kinds are `person`, `people`, `gear`, `calendar`, `document`, `screen`, `building`, drawn from plain PowerPoint shapes (`layouts/icons.py`). `check` fails on an icon anywhere else, an unknown kind, some items with and some without, or more than five. `build_layouts.py icons` lists the decision for every layout. A new layout records its own answer with `icons.decide(...)`; `check` fails for a layout with none.
- **No accent color on every bar/heading** — highlight only the key point.
- **No banned AI words:** `unlock`, `elevate`, `delve`, `dive in`, `leverage`, `empower`, `harness`, `seamless`, `robust`, `game-changer`, `cutting-edge`, `transformative`, `synergy`, `journey` (unless literal travel), `"in today's fast-paced world"`, `"let's explore"`, `"pivotal"`, `"a testament to"`, `"plays a crucial role"`, `"broader trend"`, `"experts say"`, `"studies show"`, `"many believe"`, `"it's not just X, it's Y"`.

## Included Pack Resources

- `layouts/` — The layout library: `CATALOG.md` and `catalog.json` (every layout, the question it answers, when to use it, how much it holds), `library.py` (with `plain_table`, a plain table of words), `library_more.py`, `library_extra.py`, `library_frames.py`, `library_present.py`, `library_screen.py` and `library_pictures.py` (68 visual layouts as editable shapes), `modes.py` (the presentation version of every layout), `kit.py` (the drawing functions), `checks.py` (what the slides say against their titles and the brief: dropped qualifiers, a chart that does not show its title's figure, a closing ask cut in parts, points and steps of the brief that reached no slide), `draft_checks.py` (the five first-draft rules: where each figure comes from, one period a picture, measures that travel together, like-for-like comparisons, the named reader), `build_layouts.py` (`both`, `build`, `check`, `storyline`, `suggest`, `limits`, `coverage`, `assumptions`, `gallery`, `catalog`, `theme`), `custom/` (layouts added when none fits), `gallery.png` (a picture of every layout).
- `references/first-draft-rules.md` — The five rules that keep a first draft from needing a round of corrections, each with the correction it comes from, a made-up example and the spec field.
- `references/reader-review.md` — The review by a reader who did not build the deck: what they are given, the prompt, and how the count is reported.
- `references/two-versions.md` — The pre-read and the presentation version: what differs, the `"present"` block, the rule that derives the presentation slide, and the checks that keep both decks on the same story and numbers.
- `references/consulting-layout-coverage.md` — The slide and chart types consulting firms use, which layout covers each, what is left out on purpose and what is still missing.
- `references/layout-library.md` — How to pick a layout, what to do when none fits, how to copy a reference slide, how to change colours, and the research behind the set.

- `themes.json` — Swappable flat palettes (`white_teal` for the layout library, `warm_teal`, `neutral_slate` default for charts, `violet_flat`, `executive_charcoal`, `forest_ops`).
- `templates/DECK.md` — Per-project design & storyline lock (keeps Slide 18 consistent with Slide 2).
- `templates/ENGAGEMENT.md` — Optional engagement plan for work that several teams must coordinate.
- `scripts/check_skill_files.py` and `skill_files.json` — Tell whether a deck run changed the checks or the shared layouts.
- `references/data-storytelling.md` — The six data-storytelling lessons in our own words, what the builder does for each, and what is still manual.
- `references/gates.md` — Tiered `FLOOR / REFLEX / FINISH` quality gates (`FLOOR` blocks shipping).
- `references/rules-31-tells.md` — Full catalog of all 31 tells, signal ratings, fixes, and brand-swap notes.
- `references/brief-and-structure.md` — What to ask when a brief is thin (nine questions with defaults), the checks to run on the user's points, which structure fits which deck (answer first, story arc, report by exception, lookup or teaching order), writing two storylines when the audience's view is unknown, and showing the text before building.
- `references/storyline-and-charts.md` — SCQA, horizontal/vertical logic, action-title formulas, chart-selection matrix, and layout catalog.
- `references/spec-fields.md` — Every optional JSON spec field (tracker, sticker, lead, callouts, Gantt timelines, waterfall bracket and broken axis, hero bar, decision facts and criteria) and the `agenda` / `raci` layouts.
- `references/checklist.md` — Before-you-present QA checklist ordered by signal strength.
- `references/copilot-prompt.md` — Copy-paste prompt for Microsoft 365 Copilot, ChatGPT, and Claude.
- `scripts/csv_to_spec.py` — One-step CSV → JSON deck spec profiler (auto-computes ranks, totals, top-2 share, volume-weighted rates, picks layouts, `--target` for a target line, marks `[DATA NEEDED]` for missing owners).
- `scripts/extract_theme.py` — Extracts real font, ink, and primary accent color from any reference `.pptx` (e.g., your firm's sample deck) straight into `themes.json`.
- `scripts/critic_storyline.py` — Partner-level storyline critic for JSON specs or `.pptx` files (scores argument strength `0–100`, flags hedged/unquantified/label/compound titles, layout pacing, repeated exhibits or messages, unsupported recommendations, a missing overall status, and missing closing owners/deadlines; never asks for numbers on `[DATA NEEDED]` slides or hypothesis decks).
- `scripts/build_deck.py` — General-purpose JSON-to-PPTX builder (**25 flat consulting layouts**: `cover`, `agenda`, `exec_summary`, `chart_table`, `dual_ranked`, `hero_metric`, `comparison_table`, `timeline`, `decision_ask`, `waterfall`, `line_chart`, `matrix_2x2`, `rag_matrix`, `grouped_column`, `stacked_column`, `dumbbell`, `bullet`, `diverging_bar`, `harvey_matrix`, `swimlane`, `driver_tree`, `raci`, `line_panels`, `time_matrix` and `diagram`) + `--theme` switcher + **`--template firm.pptx`** Slide Master support. Optional fields are listed in `references/spec-fields.md`.
- `scripts/diagram_profile.py` — Writes a diagram-design profile from a deck theme, so flowcharts and other diagrams match the deck.
- `scripts/design_review.py` — Renders the deck, writes a squint sheet and lists what a designer would look at on each slide: competing focal points, accent overuse, faint text, near-miss alignment, half-empty boxes, empty bands, a figure written three times, long lines, a title that moves. A list of where to look, not a score.
- `references/design-review.md` — The designer review: eight questions to ask of every rendered slide, the interface design principles behind them, and which principles do not apply to slides.
- `scripts/render_slides.py` — Multi-backend slide-to-PNG renderer (PowerPoint COM → LibreOffice → Pillow wireframe QA fallback) with `--sheet` contact sheet export for fast visual inspection.
- `scripts/audit_deck.py` — Automated `.pptx` auditor returning a **0–100 Anti-Slop Score**, top 3 priority fixes, storyline printout, **title-vs-data math cross-check**, and chart/density/color/shadow checks.
- `scripts/fix_deck.py` — Safe non-destructive `.pptx` sanitizer (strips drop shadows, normalizes fonts, removes full-height edge strips).
- `examples/q2_delivery_spec.json` — Worked 7-slide JSON spec.
- `examples/q2_showcase_v2_spec.json` — Worked 6-slide showcase with native editable bar, waterfall, dumbbell against a target, and a data-scaled 2×2 matrix.
- `scripts/build_starter_deck.py` — Legacy standalone starter generator.
