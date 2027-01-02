# Layout library

A set of ready slide layouts the skill picks from, plus the rule for what to do when none fits. Every layout is drawn as native PowerPoint shapes at fixed positions, so the result is editable and looks the same each time.

- `layouts/CATALOG.md` lists every layout: the question it answers, when to use it, when not to, and how much it holds.
- `layouts/library.py`, `layouts/library_more.py`, `layouts/library_extra.py`, `layouts/library_frames.py`, `layouts/library_present.py`, `layouts/library_screen.py`, `layouts/library_pictures.py`, `layouts/library_plans.py`, `layouts/library_status.py` and `layouts/library_compose.py` (with the parts in `layouts/components.py`) draw the 78 visual layouts. `scripts/build_deck.py` draws the 24 chart and table layouts. Both read colours from `themes.json`.
- `layouts/custom/` holds layouts added later. They join the catalog automatically.

Every layout has two versions, a pre-read and a presentation version, built from one spec: see [two-versions.md](two-versions.md). The list of consulting slide types this library covers, and the ones it does not, is in [consulting-layout-coverage.md](consulting-layout-coverage.md).

## 1. Pick a layout

Do this per slide, after the storyline is written and before any slide is built.

**The order is strict.** (a) Say what the message shows (`python3 layouts/build_layouts.py shapes`). (b) Compare at least two picture layouts that draw it. (c) If none carries it, draw a new layout (section 2). (d) Only when (b) and (c) have both failed, use a card or table layout, with a `"no_picture"` record on the slide. Card layouts accept any text and therefore always pass a fit check; that is the reason they come last and need a record, not a reason to pick them.

What counts as a text box: `scr_summary`, `exec_summary`, `one_page_case`, `three_pillars`, `numbered_takeaways`, `text_points`, `option_cards`, `pros_cons`, `before_now`, `before_after`, `four_box`, `strategy_house`, `case_study`, `quote_wall`, `risk_pairs`, `team`, `plain_table`, `comparison_table`, `stage_points`. A panel that holds a diagram, a figure with its working, a chart with a callout, the cover, a divider and the closing ask with its actions are not text boxes.

The record, on the slide in the spec:

```json
"no_picture": {
  "shows": "what the message shows, in a sentence",
  "tried": [{"layout": "from_to", "why_not": "why it cannot carry this slide"},
            {"layout": "big_number", "why_not": "its own reason"}],
  "new_layout": "the drawing you considered for this message and why it fails"
}
```

`check` fails and `build` refuses without it: at least two different picture layouts from the catalog, each with its own reason, and the new drawing that was considered. Two slides cannot share one record. Tell the user at handover which slides are text boxes and why.

1. **Write the question the slide answers.** The action title is the answer. "How does it work?", "Which option wins and why?", "What is the one number?" are questions. "Process" or "Overview" are not.
2. **Describe the content's shape**: how many items, whether they are in order, whether they are numbers, and whether one item matters more than the rest.
3. **Ask the catalog**: `python3 layouts/build_layouts.py suggest "<the question>" --items <n>`. Read the top results' "use when" and "not when" lines in `layouts/CATALOG.md`. Choose the first whose "not when" does not apply.
4. **Check that the content fits**: `python3 layouts/build_layouts.py check spec.json`. If it reports too many items or too many characters, shorten the text or split the slide. Never shrink the font to force a fit.
5. **Rows that compare like with like are a picture.** Several items of one kind on the same measures (companies, projects, use cases, vendors, departments, plants, risks) go in `compare_rows`, `heat_table` or `range_bars`, after writing the question the reader asks of every row. They need no `"no_picture"` record. When one measure carries the message and it is an amount, a chart still comes first, and steps in order are still a flow. A table of unlike facts (`plain_table`) still does.
6. **Picture before cards.** If the content is amounts, a sequence, a structure or positions on a scale, pick the layout that draws that shape. Card and table layouts are the last resort and need the `"no_picture"` record above. `check` reports a deck where more than half of the content slides (and at least three) are words in boxes; set `"words_in_boxes_ok": "<why>"` in the spec only when the content truly is lists.
7. **Rotate.** Do not use the same layout on three slides in a row. If the content repeats in shape, the storyline probably has slides that should merge.

Quick guide by question. Where a row names a card or table layout, it is step (d): reach it only after the picture layouts and a new drawing have failed.

| The slide answers | First choice | If that does not fit |
|---|---|---|
| What is this deck about? | `cover_hero` (full-colour cover, with the headline figure or a photo) | `cover_split`, `cover` |
| What is the whole story on one page? | `one_page_case` (a change, before and now) | `scr_summary` (three-step logic), `exec_summary` (reasons) |
| What are the two to four things to take away from this review, and what do we ask? | `summary_panel` (one filled panel, each point led by its key figure, the ask in a line below) | `numbered_takeaways` (one point outweighs the rest), `kpi_dashboard` (the figures need detail) |
| What is every project worth, and which stage has each reached? | `projects_by_stage` (ten to 26 items as bars on one scale, grouped by stage, earliest first) | `ranked_bars_long` (no stages), `whole_and_part` (the totals, not the items) |
| How did this number get to where it is, and what is it measured against? | `number_journey` (one figure over three to seven dated steps with the reason for each, options as outlines, an optional line for the target or budget) | `waterfall` (the changes add up), `line_chart` (measured at regular intervals) |
| Where are we, where must we get to, and what do we ask? | `rising_bars_ask` (amounts to scale, the gap, the ask) | `scr_summary` (when there are no amounts) |
| What are the main points? | `numbered_takeaways` (unequal weight) | `three_pillars` (parallel and equal) |
| What is the one number, and how is it worked out? | `big_number` | `hero_metric`, `waterfall` |
| Which item stands out? | `chart_callout` | `chart_table`, `dual_ranked` |
| How are we doing on our measures? | `kpi_dashboard` | `bullet` |
| How has it changed over time? | `line_chart` | `stacked_column`, `line_panels` |
| What changes, aspect by aspect? | `before_after` | `grouped_column` (numbers), `dumbbell` |
| Which option wins and why? | What the options differ on, drawn: `who_serves_whom` (who does the work and what stops when one fails), `range_bars`, `chart_callout`, `harvey_matrix` | `option_cards` (with `pros` and `cons` when both sides matter), `comparison_table`, `matrix_2x2` |
| How much came in, what did each filter take out, where does the rest stand? | `stream_flow` (widths to scale, a branch falls away at each filter, the rest splits) | `funnel` (no split at the end), `flow_bands` |
| Which task runs when, and where are we today? | `gantt` (bars on a time scale you choose: days, weeks, months or quarters; optional periods above, groups of rows, a today line, one milestone a row) | `roadmap`, `timeline` |
| In each area, how many are there and how many have we covered? | `coverage_marks` (one circle an item, filled when covered) | `progress_to_total`, `waffle` |
| How far is each one towards its own total? | `progress_to_total` (one track an item, filled to the share done, amounts beside it) | `coverage_marks`, `chart_callout` |
| Where does each of twenty or more items stand? | `ranked_bars_long` (two columns on one scale, highest first, a line for the average) | `chart_callout`, `tile_map` |
| What passed the filters, what does that rate imply next, and where does the kept part stand? | `funnel_and_forecast` (funnel with reasons, forecast box, joined pipeline row with a dotted piece to come) | `funnel`, `stream_flow`, `whole_and_part` |
| Who does what at each stage? | `roles_along_flow` (process arrows, roles as rows with what each does at each stage in plain words, a band for the regular meeting, optional icons) | `swimlane`, `strategy_house` (roles with no order) |
| How does it work, step by step? | `chevron_flow` | `swimlane` (several teams), `diagram` (branches, loops) |
| Why is this a problem? | `cause_chain` | `driver_tree`, `waterfall` |
| What happens when? | `roadmap` | `timeline` (owners, Gantt) |
| Where do we lose volume? | `funnel` | `chart_table` |
| What do people say? | `quote_evidence` | `diverging_bar` (survey) |
| Has it worked somewhere? | `case_study` | `one_page_case` |
| What does it look like? | `image_callouts` | `diagram` |
| What could go wrong? | `risk_pairs` | `rag_matrix`, `matrix_2x2` |
| What do you need from us? | `next_steps` | `decision_ask`, `raci` |
| How big is each part of the market, and who holds it? | `marimekko` | `share_bars` (equal-sized groups) |
| Which assumption moves the result most? | `tornado` | `waterfall` |
| How do items sit on two measures? | `scatter_bubble` | `matrix_2x2` (scores, not measures) |
| Where are the hot spots? | `heat_table` | `rag_matrix` |
| How does the question break down? | `issue_tree` | `driver_tree` (numbers) |
| What repeats? | `cycle_loop` | `chevron_flow` |
| What level are we at? | `maturity_stairs` | `roadmap` |
| What rests on what? | `pyramid` | `three_pillars` |
| What speaks for and against? | `pros_cons` | `option_cards` |
| What are the messages, in full? | `text_points` | `numbered_takeaways` |
| How did a rate move while the size changed? | `column_line` | `line_chart`, `grouped_column` (one unit) |
| How are the cases spread? | `histogram` | `chart_callout` (named groups) |
| Where do the methods put the value? | `range_bars` | `tornado` (swings around a base) |
| Where does each part go? | `flow_bands` | `funnel` (one path) |
| What do these things share? | `venn` | `three_pillars` |
| Which regions are high or low? | `tile_map` | `image_callouts` (your own map picture) |
| Who is on the team? | `team` | `raci` (who decides what) |

### Before you write: limits, arrows, accents

- `python3 layouts/build_layouts.py limits <layout>` prints what every field holds in the pre-read and in the presentation version. `layouts/CATALOG.md` has a "Simpler screen version" column with the same in short.
- The accent goes only on the element the slide's title is about. No layout adds one by default; set `"highlight"` (or `key_effect` / `key_cause`) to choose it. `check` names each accented element and warns when the title does not point to it.
- A `funnel` is drawn to scale: a stage of 3 after a stage of 6 is half as wide, and a bar too thin for its figure shows the figure beside it.
- **Arrows mean order.** `cause_chain` draws an arrow from one cause to the next only with `"linked": true`; separate causes get none. The branch row of `chevron_flow` draws arrows between its items only with `"sequence": true` inside `branch`; parallel exceptions get none.
- **The accent means "the title is about this".** `chart_callout` accents the bar whose category the title names, or the bar you give in `highlight`. If the title names no bar, every bar stays grey.
- **A grid of words is `plain_table`** (who pays what, and how). Mark the column or row the title is about with `emphasis` or `highlight`.
- **A choice between working apart and working through one centre is `separate_or_joined`**: the same parts drawn twice, once unconnected and once joined to a hub.
- **Short content starts at the top.** Two or three rows, a short table or a few steps start right under the title, and the blank space stays at the bottom, in both versions; nothing is moved to the middle of the slide. Only one big figure (`from_to`) may stand in the middle.
- **Short lists are set larger.** `chevron_flow`, `roadmap` and `org_chart` set a short list one size larger and space it down the slide. When the lower part is still empty, `check` says so and names what to add.
- **Covers.** `cover_hero` is the stronger opening when the deck has one headline figure; `cover_split` suits a deck whose three parts are worth previewing, and each step should carry a line of text.
- **Status tables** (`rag_matrix`, a chart-builder layout) colour a status cell by its word. The known words are listed in `layouts/catalog.json` under `rag_matrix`; add your own with `"status_words": {"bad": ["Escalated"]}`. A status with no known word is drawn plain and the build prints a `check:` line.

## 1b. When the title has two or three parts: compose

A single layout is right when one drawing proves the whole title. When the title has two or three parts and each needs its own drawing (amounts and what they imply; where each item stands and the meeting that moves them; what passed the filters and the steps that follow), use `"layout": "composed"`: an arrangement (`side`, `stack`, `side_over_row`) and two or three components (`funnel`, `bars`, `stage_rows`, `process_arrows`, `callout`, `pipeline_row`, `meeting_band`). Every component says in `"proves"` which part of the title it proves, the first one dominates, and `check` fails a component that proves nothing in the title. Fields and limits: `python3 layouts/build_layouts.py components`. Rules: [components.md](components.md). Write a new layout (section 2) only when a part has no drawing in any layout or component.

## 2. When no layout fits

Signs that nothing fits: `suggest` returns nothing useful (it matches words, so it nearly always lists something; the list is not a verdict), every candidate's "not when" applies, or the content would have to be bent (padding with filler, dropping facts) to fit.

**Which drawing to make.** Start from what the message shows, not from the words it uses:

| The message shows | Draw | The accent goes on |
|---|---|---|
| amounts, or a gap | lengths or areas to one scale, with the figure on each | the amount the title names, or the gap |
| a share | one whole cut into its parts | the part the title names |
| a change | the two states side by side, joined by what changed | the new state |
| a flow that loses or splits | a band whose width is the amount, branches leaving it | what is left, or what was lost |
| an order | marks along one line, left to right | the step the title names |
| who does what, when | roles as rows, stages as columns, a mark where each acts | the role the title is about |
| who serves or owns whom | nodes and the links between them | the link or node that differs |
| a position | a line or a field with a mark for each item | the item the title names |

Then test the sketch with three questions. Could a reader state the title from the drawing with the words covered? Does each mark carry a fact (a size, a place, a link), or is it decoration around text? Is there one thing the eye lands on first, and is it the title's claim? If the answer to any is no, change the drawing before writing code. A grid of rounded rectangles with a heading and bullets in each is a card layout under a new name: it does not count as a drawing.

Then compose the new layout rather than forcing one:

1. Copy `layouts/custom/_template.py` to `layouts/custom/<id>.py`.
2. Fill in the catalog entry: the question it answers, when to use it, when not to, the slots and their limits, and placeholder example content. The limits are the pre-read's; the presentation version takes a share of them because its type is larger. Where the drawing holds something else on screen, write it on the field with `screen="same"` or `screen={"max_chars": ..., "max_items": ..., "fields": {...}}`.
3. Draw it with the kit functions only, following the rules in section 4.
4. Build it and look at the render: `python3 layouts/build_layouts.py gallery out.pptx`, then `python3 scripts/render_slides.py out.pptx --sheet`.
5. Run `python3 layouts/build_layouts.py catalog` so the catalog lists it. The next deck can pick it like any other layout.

Tell the user that a new layout was created and why none of the existing ones fitted. Keep real or confidential content out of the `example`; use placeholders.

**Copying a reference the user likes.** If the user supplies a slide picture and says "like this", write it down as positions first: each block's x, y, width and height on the 1280 x 720 page, its fill, and its text size. Then draw those blocks with the kit as a custom layout. Take the structure, not the colours, unless the user asks for the colours too. Only copy slides the user has the right to reuse; describe third-party slides in your own shapes and words.

## 3. Build

```bash
python3 layouts/build_layouts.py build spec.json deck.pptx            # white theme by default
python3 layouts/build_layouts.py build spec.json deck.pptx --theme warm_teal
```

```json
{"theme": "white_teal",
 "slides": [
  {"layout": "chevron_flow", "title": "A supplier moves from form to first order in five steps",
   "steps": [{"name": "Submit form", "details": ["Supplier fills one online form"]}, "..."],
   "source": "Process map, March 2027"}
 ]}
```

Each layout's fields and limits are in `layouts/catalog.json` under `slots`, with a full `example`.

**Charts and visual layouts in one deck.** A slide with `"layout"` is drawn by the library; a slide with `"type"` is drawn by `scripts/build_deck.py`. Put both kinds in one spec and build it with either command. `examples/layout_library_spec.json` is a worked seven-slide deck with one chart slide.

After building, run the usual checks: `scripts/audit_deck.py`, then `scripts/design_review.py` and the review in [design-review.md](design-review.md).

## 4. Design rules every layout follows

These come from the research below and from what the user has approved.

- **The slide starts with its action title.** Nothing above it: no label in capitals, no breadcrumb, no pill.
- **One idea per slide, one element with the weight.** The chosen option, the last step, the proving number or the named bar carries the accent. Everything else is neutral: card headings, arrows, bullets, number circles and dates are dark grey or grey, never the accent.
- **Shared edges and a fixed title.** Boxes in a row share a top and a bottom, lists line up across cards, and the title ends at the same place on every slide. Check a new layout with `scripts/design_review.py` and [design-review.md](design-review.md).
- **Structure carries meaning.** A box groups things that belong together; an arrow means "leads to"; a pill names a state (Before, Now, Chosen, High). If a shape means nothing, remove it.
- **Flat.** No shadows, gradients, 3D or decorative icons. Number circles are allowed because they show order.
- **One typeface, four text sizes**: 10 pt captions, 12.5 pt body, 15 pt headings and lead text, 24 pt titles. Big figures use 36, 48, 72 or 96 pt: the kit picks the largest at which the figure and its unit fit on one line. The kit snaps any other size to this scale, so a layout cannot drift. Secondary text is set apart by grey, not by a size of its own.
- **An eight-point grid.** Gaps between boxes and padding inside them are multiples of 8 px (8, 16, 24, 32); the kit snaps every edge to a 4 px lattice. Use `fit_h` so a row of boxes is as tall as its content needs, and `bullets(size="auto")` so a short list is not set small in a large box.
- **Capacity is part of the layout.** Each slot has a maximum. Over the limit means split the slide or choose another layout.
- **Every content slide has a source line.** Numbers come from the user's data. A missing image or quote is drawn as a marked space, never invented.

## 5. Colours

**In PowerPoint.** Every shape, line, text run and chart bar is linked to the PowerPoint theme, not to a fixed colour code. Open the deck, go to Design, open the Variants menu, choose Colors and pick any palette: every slide recolours at once. Design > Variants > Fonts changes the typeface the same way. Only the red and amber risk levels keep a fixed colour, because their meaning must not change.

How the link works: text uses Text 1 and Text 2, the accent is Accent 1, light panels are a pale, less saturated Accent 1, and borders and grey panels are shades of Background 1. The deck stores its own palette and font under the theme's name, so "white_teal" appears as the current palette. In a mixed deck, chart slides from `build_deck.py` are linked as well (accent, ink and muted text).

**At build time.** Palettes live in `themes.json`, apart from the layouts.

- `white_teal` (default): white page, white cards with a grey border, grey and pale teal panels, deep teal accent.
- `warm_teal`: the same with a warm off-white page.
- **From a brand colour:** `python3 layouts/build_layouts.py theme my_firm --accent "#1F3A8A" --font Arial`.
- **From a company sample deck:** `python3 scripts/extract_theme.py sample.pptx --name my_firm` reads the font, ink and accent.
- **On a company template:** `python3 scripts/build_deck.py spec.json --out deck.pptx --template firm.pptx` draws the layouts with the template's own palette and fonts.

Official brand rules override anything here. One accent only.

## 6. Where the layouts come from

The set was chosen by comparing published guides on consulting slides and keeping the structures that recur, then drawing each one from scratch in this kit. No third-party slide, template or image is stored in this repository.

- StrategyU, "slide layouts": big number, chart with callout, two-column comparison, three things, process flow, waterfall, funnel, 2x2, Harvey balls, quote with evidence, timeline, dashboard, executive summary. https://strategyu.co/slide-layouts
- Ocor (formerly Deckary), guide to slide types: cover, agenda, divider, two and three columns, chart, comparison table, timeline, framework, case study, testimonial, closing. https://ocor.ai/blog/pillar-slide-types-guide
- think-cell, "Find the right visualization": pick by message (ranking, change over time, trend, part of a whole, process or structure) before picking a chart. https://www.thinkcell.com/en/blog/find-the-right-visualization-for-your-presentation
- Umbrex, "Building strong consulting slides": start from the question the slide answers, title as the answer, exhibit that directly supports it, restrained colour. https://umbrex.com/resources/the-consulting-career-guide/building-strong-consulting-slides/
- Analyst Academy's comparison of 100 AI slides with 100 consulting slides (the basis of `rules-31-tells.md`): no text above the title, no takeaway banners, no edge strips, no rows of equal stat tiles.

Two of the layouts follow choices the user made on a real deck: `chevron_flow` (arrow steps with details below) for process slides, and `big_number` (one large figure on the left, the working on the right in large type) for cost and benefit slides.


## Icons

Icons are rare. One test for every layout, existing or new: does the slide name a few recurring actors or things (roles, teams, a regular meeting, systems, sites) that the reader has to find again? If yes, an icon beside each label helps the eye return to it. If no, an icon is decoration and stays out.

- Seven kinds, drawn from plain PowerPoint shapes so they recolour with the theme: `person`, `people`, `gear`, `calendar`, `document`, `screen`, `building`.
- Always beside a label. Every item of that kind has one, or none has. One size and one colour on a slide. At most five a slide.
- Never on bullets, numbers, charts, covers, card headings or table rows of one kind.
- Off unless the spec sets `"icon"`. Two layouts take it: `roles_along_flow` (each role; the meeting band has its calendar) and `hub_cadence` (each part of the team).
- `python3 layouts/build_layouts.py icons` prints the decision and reason for every layout in the catalog. Most have none: the data is the picture, the diagram's shape carries the meaning, an icon on a text point is a decorated bullet, rows of one kind would repeat one icon, or the parties are already drawn.
- A new layout records its answer in its module with `icons.decide("id", "none: reason")` or `"yes: what the icon stands for"`, and draws with `icons.draw`. `check` fails for a layout with no recorded answer.
