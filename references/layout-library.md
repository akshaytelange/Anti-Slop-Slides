# Layout library

A set of ready slide layouts the skill picks from, plus the rule for what to do when none fits. Every layout is drawn as native PowerPoint shapes at fixed positions, so the result is editable and looks the same each time.

- `layouts/CATALOG.md` lists every layout: the question it answers, when to use it, when not to, and how much it holds.
- `layouts/library.py`, `layouts/library_more.py`, `layouts/library_extra.py`, `layouts/library_frames.py`, `layouts/library_present.py`, `layouts/library_screen.py` and `layouts/library_pictures.py` draw the 65 visual layouts. `scripts/build_deck.py` draws the 24 chart and table layouts. Both read colours from `themes.json`.
- `layouts/custom/` holds layouts added later. They join the catalog automatically.

Every layout has two versions, a pre-read and a presentation version, built from one spec: see [two-versions.md](two-versions.md). The list of consulting slide types this library covers, and the ones it does not, is in [consulting-layout-coverage.md](consulting-layout-coverage.md).

## 1. Pick a layout

Do this per slide, after the storyline is written and before any slide is built.

1. **Write the question the slide answers.** The action title is the answer. "How does it work?", "Which option wins and why?", "What is the one number?" are questions. "Process" or "Overview" are not.
2. **Describe the content's shape**: how many items, whether they are in order, whether they are numbers, and whether one item matters more than the rest.
3. **Ask the catalog**: `python3 layouts/build_layouts.py suggest "<the question>" --items <n>`. Read the top results' "use when" and "not when" lines in `layouts/CATALOG.md`. Choose the first whose "not when" does not apply.
4. **Check that the content fits**: `python3 layouts/build_layouts.py check spec.json`. If it reports too many items or too many characters, shorten the text or split the slide. Never shrink the font to force a fit.
5. **Picture before cards.** If the content is amounts, a sequence, a structure or positions on a scale, pick the layout that draws that shape. Card and table layouts are the fallback for a plain list of points. `check` reports a deck where more than half of the content slides (and at least three) are words in boxes; set `"words_in_boxes_ok": "<why>"` in the spec only when the content truly is lists.
6. **Rotate.** Do not use the same layout on three slides in a row. If the content repeats in shape, the storyline probably has slides that should merge.

Quick guide by question:

| The slide answers | First choice | If that does not fit |
|---|---|---|
| What is this deck about? | `cover_hero` (full-colour cover, with the headline figure or a photo) | `cover_split`, `cover` |
| What is the whole story on one page? | `one_page_case` (a change, before and now) | `scr_summary` (three-step logic), `exec_summary` (reasons) |
| Where are we, where must we get to, and what do we ask? | `rising_bars_ask` (amounts to scale, the gap, the ask) | `scr_summary` (when there are no amounts) |
| What are the main points? | `numbered_takeaways` (unequal weight) | `three_pillars` (parallel and equal) |
| What is the one number, and how is it worked out? | `big_number` | `hero_metric`, `waterfall` |
| Which item stands out? | `chart_callout` | `chart_table`, `dual_ranked` |
| How are we doing on our measures? | `kpi_dashboard` | `bullet` |
| How has it changed over time? | `line_chart` | `stacked_column`, `line_panels` |
| What changes, aspect by aspect? | `before_after` | `grouped_column` (numbers), `dumbbell` |
| Which option wins and why? | What the options differ on, drawn: `who_serves_whom` (who does the work and what stops when one fails), `range_bars`, `chart_callout`, `harvey_matrix` | `option_cards` (with `pros` and `cons` when both sides matter), `comparison_table`, `matrix_2x2` |
| How much came in, what did each filter take out, where does the rest stand? | `stream_flow` (widths to scale, a branch falls away at each filter, the rest splits) | `funnel` (no split at the end), `sankey` |
| Who does what at each stage? | `roles_along_flow` (roles as rows, stages as columns, what comes out) | `swimlane`, `strategy_house` (roles with no order) |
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

- `python3 layouts/build_layouts.py limits <layout>` prints what every field holds, and what the simpler screen version holds. `layouts/CATALOG.md` has a "Simpler screen version" column with the same in short.
- The accent goes only on the element the slide's title is about. No layout adds one by default; set `"highlight"` (or `key_effect` / `key_cause`) to choose it. `check` names each accented element and warns when the title does not point to it.
- A `funnel` is drawn to scale: a stage of 3 after a stage of 6 is half as wide, and a bar too thin for its figure shows the figure beside it.
- **Arrows mean order.** `cause_chain` draws an arrow from one cause to the next only with `"linked": true`; separate causes get none. The branch row of `chevron_flow` draws arrows between its items only with `"sequence": true` inside `branch`; parallel exceptions get none.
- **The accent means "the title is about this".** `chart_callout` accents the bar whose category the title names, or the bar you give in `highlight`. If the title names no bar, every bar stays grey.
- **A grid of words is `plain_table`** (who pays what, and how). Mark the column or row the title is about with `emphasis` or `highlight`.
- **A choice between working apart and working through one centre is `separate_or_joined`**: the same parts drawn twice, once unconnected and once joined to a hub.
- **Short content is opened up, not left at the top.** `chevron_flow`, `roadmap` and `org_chart` set a short list one size larger and space it down the slide. When the lower part is still empty, `check` says so and names what to add.
- **Covers.** `cover_hero` is the stronger opening when the deck has one headline figure; `cover_split` suits a deck whose three parts are worth previewing, and each step should carry a line of text.
- **Status tables** (`rag_matrix`, a chart-builder layout) colour a status cell by its word. The known words are listed in `layouts/catalog.json` under `rag_matrix`; add your own with `"status_words": {"bad": ["Escalated"]}`. A status with no known word is drawn plain and the build prints a `check:` line.

## 2. When no layout fits

Signs that nothing fits: `suggest` returns nothing useful (it matches words, so it nearly always lists something; the list is not a verdict), every candidate's "not when" applies, or the content would have to be bent (padding with filler, dropping facts) to fit.

Then compose a new layout rather than forcing one:

1. Copy `layouts/custom/_template.py` to `layouts/custom/<id>.py`.
2. Fill in the catalog entry: the question it answers, when to use it, when not to, the slots and their limits, and placeholder example content.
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
