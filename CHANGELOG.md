# Changelog

All notable changes to this project. Dates are commit dates. All example data is synthetic.

## Unreleased: lessons from a deck finished by hand (2027-01-01)

An author finished a real deck by hand and sent back the result. What they had to correct is now drawn right or refused.

- **The page number and the title stand in one place on every slide.** Two routines drew them: the layout library and `scripts/build_deck.py` (agenda, section and chart slides). The second put the page number about 3 pt higher and a little to the left, in a larger box, and started the title 0.4 px further right, so the number jumped on every agenda and section slide of a mixed deck. Both now use the same boxes, and the audit reports "Page number moves between slides" (REFLEX) for any deck where the number changes place or size.
- **Figures of equal rank take one size.** The audit reports big bold figures that stand side by side at mixed sizes ("Equal figures at different sizes", REFLEX).
- **A deck can carry a logo** (`"logo"` at the top of the spec). It stands at the top right of every titled slide, and the title's box ends before it, so a long title wraps to a second line and never touches the logo. The intake asks for a brand colour and a logo once.
- **`appendix_divider`**, a divider before the backup slides. `check` fails when a slide follows the thank-you slide, or is marked `"backup": true`, with no divider before it. The audit looks for the closing slide before the divider.
- **A numbered scale says what it counts.** `gantt` requires `"unit_name"` when its steps are numbers (it was optional, and held 10 characters; now 24).
- **Source lines are the person's choice.** `"source_lines": false` leaves the "Source: ..." text off every slide; the audit takes `--allow no_sources`. The intake asks for each deck, and the default is to show them.

## Unreleased: status decks (2027-01-01)

- **Three layouts.** `summary_panel`: the summary as one filled panel, two to four points side by side, each led by its key figure (or an icon when no point has a figure), with the ask in a line below. `projects_by_stage`: every item of a portfolio as a bar on one scale, grouped by the stage it has reached. `number_journey`: how one figure (a cost, a lead time, a headcount) moved over dated steps, each with its reason, against an optional line for the target or budget. Catalog: 103 layouts.
- **Process cards lead with the date or key number** (`chevron_flow`), with short lines and no bullets; a step with a `"state"` takes that state's shade.
- **Due dates get a column** (`progress_to_total` `"columns"` and `"cells"`); a date nobody set is drawn as "No date set".
- **Colours follow the theme** on process arrows, pipeline rows, plain Gantt bars, chart context bars and the agenda's band.
- **The agenda's band is saved as a shade of the theme colour**, so PowerPoint's Colors menu recolours it too; it was a fixed colour before.
- **A custom layout's screen limits are explained and can be set.** The presentation version takes a share of the limits a layout declares; `check` and `limits` now say so, and `screen=` on a field states its own.
- **`"speaker_notes"`** on any slide, and `"no_closing_ask"` for a deck the person wants without an ask.
- **Short content starts under the title.** Tables, rows, plans and steps with few items stood in the middle of the slide, which left a gap under the title; the blank space now stays at the bottom, and `design_review.py` fails a centred table as a gap.
- `whole_and_part` no longer draws a small line under the highlighted part; its coloured label marks it.
- Faults from a second real deck: see the pull request.

## Unreleased: a first draft that needs fewer corrections (2026-12-31)

A first draft passed every check and still came back with corrections: this year's result and next year's target on one picture, figures nobody had asked for (a monthly rate and a count worked out from an average), parts of a total given in one measure only, a peer table that compared the wrong thing, and a slide nobody needed. None of it was about looks, and nothing in the skill asked for it. Five rules now do, each enforced by `check` (`layouts/draft_checks.py`, guide in `references/first-draft-rules.md`).

- **Every figure has a known origin.** A figure on a slide is in the brief file, on a slide marked `"researched"`, marked `"assumed"`, or listed under `"derived"` with its working and what it assumes. `check` redoes the working. A rate or an average needs the person's own words in `"asked"`.
- **One period on one picture.** Figures of two periods on one slide fail unless `"compares_periods"` says why.
- **Measures travel together.** A list where some items give a count and a value and others only one fails.
- **Components.** A slide whose title has two or three parts is composed from components instead of a new layout each time: `"layout": "composed"` with an arrangement (`side`, `stack`, `side_over_row`) and two or three of `funnel`, `bars`, `stage_rows`, `process_arrows`, `callout`, `pipeline_row`, `meeting_band` (`layouts/components.py`, `build_layouts.py components`, `references/components.md`). Each component states what part of the title it proves; the first dominates; three at most; both versions. `suggest` offers `funnel_and_forecast` only for its own scenario. Catalog 94 layouts.
- **Variety.** `check` fails a deck where three slides in a row, or more than a third of six or more content slides, have the same look (rows and tables count as one); `"similar_slides_ok"` waives it with a reason.
- **Title gap in mixed decks.** A deck with a chart slide or an old slide type is drawn by `scripts/build_deck.py`, which placed every layout slide as if it had a subheader (about 97 px under a one-line title instead of 49). Both paths now use the same body start, custom layouts included, and both report the layouts' overflow warnings. The designer review fails any one-line title with 72 px or more under it, whatever the rest of the deck looks like.
- **Choosing a layout, step by step.** SKILL.md now has four yes-or-no tests that decide between a single layout, a combination of components and a new layout, so a smaller model can follow them without guessing.
- **States follow the theme colour.** A review of a status deck asked why finished work was grey and work under way was dark, and why the colours did not change with the palette. `gantt` rows take a `"state"` (`done`, `in_progress`, `planned`, `late`) and `"done_until"`; `progress_to_total` and `whole_and_part` use the same shades: finished work is the darkest shade of the theme colour, work under way is lighter, planned work is an outline, late work is red, and a key names them. The full accent stays free for the one element the title names. States in `whole_and_part` are written in the order of the work.
- **An unknown count is not a zero.** `progress_to_total` takes `"done": null` and draws a dashed track with "Not reported".
- **A marked row says why.** `compare_rows`, `plain_table` and `coverage_marks` fail `check` when a row is highlighted without `"highlight_reason"`, a few words drawn on the marked row. `compare_rows` writes what its stage circles stand for.
- **Dashboard notes.** The dot beside the line under a `kpi_dashboard` figure is level with its text, and a plain note with no good or bad meaning takes no dot.
- **Arial titles.** Title lines in Arial and Helvetica are planned from Arial's own character widths instead of one factor against Calibri.
- **Sections and order.** `check` fails a deck of 12 slides or more whose agenda has three or more parts and no section slide before each later part (`"no_section_slides"` waives it), section slides out of the agenda's order, and a slide that lists the deck's parts in another order than the agenda. The agenda slide with `"current"` puts the part that starts on a band.
- **Thank-you slide.** New layout `thank_you` for a closing slide the person asks for. The critic and the audit keep treating the slide before it as the closing slide.
- **SKILL.md** has a section "Colour, order and sections in a status deck" with these rules, a budget drawn as one whole, and stages in the order of the work.
- **Brand colours at the edges.** In a deck whose own colour is a red, the state scale runs in the text colour so that red means late and nothing else. On a pale brand colour (a yellow), text that stands on the colour is dark and accent-coloured text on white takes the colour's dark shade.
- **Signpost slides in the audit and the critic.** Repeated agenda slides, section dividers and a thank-you slide are no longer reported as a pasted body, a missing source or the closing slide; an agenda counts as the map of a long deck; "on plan" and "behind plan" count as a stated status.
- **Order checks.** Table rows that name the deck's parts must follow the agenda, and stages written finished-first (`compare_rows`, `whole_and_part`, `chevron_flow`) are sent back.
- **`whole_and_part`** keeps the finished state the darkest when another part is highlighted (the highlight is a rule and the label), and draws one bar when the whole is kept. The `cover_hero` card is as tall as what it holds.
- **Chart and table slides on screen.** A chart slide with commentary or `chart_layout` takes the deck's own title, source line and page number (it set a larger title of its own, which ran into the chart on screen). Under a two-line title the content starts lower on screen. On a chart or table slide, a text size of which one text would wrap at the projected size stays at its pre-read size, and `check` names the slide, so nothing prints over the line below.
- **One highlight, any form.** `highlight` was a number from 1 in some layouts, a number from 0 in two, a name in others and `"highlight": true` on the item in the rest, and the wrong form was ignored. Every layout now takes any of them, and a highlight that points at no item fails `check` with the list of items.
- **Wrong data is said.** `check` reports an item whose `value` is empty, a funnel stage larger than the one before, shares that do not add to 100 and a range whose low is above its high; each was drawn without a word.
- **`limits` for chart and table layouts.** `build_layouts.py limits chart_table` now answers with what the layout holds and the fields that name it, instead of "Unknown layout".
- **`suggest` reads plain questions.** "How have loans grown" now gives a line chart, "what are the next steps and who owns them" gives next_steps, "how do we split the budget" gives a share layout. Filler words (have, many, two, three, could) no longer count, and covers, dividers and the thank-you slide are offered only when the question is about them.
- **Gantt details.** A milestone on the last step of its bar stands at the bar's end (`milestone_at` moves it), the diamond always has a key ("Milestone" when no words are given), `unit_name` says what 1, 2, 3 are, the word for today stands in the first row where nothing else is, a bar label starts after the today line, and a label with no room is reported instead of dropped.
- **Title words meet labels by the word.** "million" no longer matches "Mill Lane": words are compared without their endings, not by their first four letters.
- **New layout `two_options`.** A choice between exactly two options, the most common decision, had no picture of its own (`compare_rows` needs three rows). One column an option, one row a measure, the better value of each pair in bold, the recommended option on a band with its reason, and an optional line for what decides it. 100 layouts, 76 visual.
- **Chart slides on screen.** A full-width or commentary chart keeps the sizes it was drawn at (its lines were being broken twice, which pushed the note over the source line). A source line that needs two lines at the projected size starts one line higher and the exhibit gives it the room. A line's end label that carries the line's name stands beside the end of the line when it would otherwise lie on it.
- **More wrong input is said.** A highlight that names nothing in `share_bars`, `marimekko`, `scatter_bubble` and `flow_bands`, a highlight that is not a whole number, and an empty figure in a plain list of values all fail `check`. A table row written as a plain list is read as a row instead of stopping the check.
- **`suggest`, again.** Choosing, differing and "who does what" questions now lead to the comparison and role layouts.
- **Chart text on screen grows wherever it has room.** A text kept its reading size whenever it would wrap out of its own box, even into empty space, so whole slides stayed small. It now stays small only when the taller text would reach another shape or the foot of the slide, or a word would be cut in two. Lines are counted from the stored character widths and the font's real line height. The title, the source line and the page number always take the projected size, and a small chart panel takes 14 pt labels so "87%" no longer breaks.
- **A slide whose words cannot fit is refused, with what to change.** The limit of one field cannot say how much fits when every field is at its limit: six steps with three long details, three options with five two-line points. `chevron_flow`, `who_serves_whom`, `roles_along_flow` and the row under `funnel_and_forecast` printed the overflow over other text. They now stop with a message in the layout's own words: how much room there is, how many characters a line holds in this arrangement, and what to shorten or leave out. `check` reports the `who_serves_whom` case before anything is drawn.
- **The design review measures chart slides by rules that can hold for a chart.** A deck with a chart or table layout could not pass `--ready`, because the review applied layout rules to data: five bars of the highlighted series counted as five uses of the accent, and gaps between bars drawn to a scale were measured against the 8 px grid. On a slide drawn as a chart (`chart_table`, `waterfall`, `grouped_column`, `dumbbell`, `matrix_2x2`, `timeline` and the like; the builder names these slides) the marks of the highlighted series and the values written on them are one place, and the grid and near-miss alignment rules are kept for layout boxes. A source line that takes two lines is still a source line. Takeaway headings beside a chart are in ink, not the accent. Text, type, contrast and line-length rules are unchanged on every slide.
- **The design review checks drawn charts instead of excusing them.** Only true charts are named for the review (swimlane, driver tree, timeline and 2x2 are held to the grid like any layout). On a chart, only the length of a bar and the step between bars are left to the data: a bar that starts from no shared edge or an uneven step is reported as `chart:`, every other box is held to the lattice, and a highlighted series is one accent place only while some bars stay neutral.
- **Spacing fixed inside the layouts.** Swimlane steps stand 24 px apart; driver tree leaves and status cells keep whole 8 px gaps even after the content is stretched or squeezed (`build_deck._snap_gaps`); the RACI header takes one line when the role names fit and its key is body size; the 2x2 axis label is flush to the axis; `hero_metric` starts under the title like every other slide instead of centred.
- **Building both versions together no longer drops the highlight on screen.** Each version now works on its own copy of the spec; the pre-read build had rewritten a highlight flag in the shared one, so the screen file of `both` came out unmarked in 18 layouts. A test compares `both` with each version built alone, and checks the author's spec is left unchanged.
- **Composed refusals count as PowerPoint sets the text** (stored widths, breaks at spaces), so ordinary content is no longer turned away. A bar label with a word wider than its slot is set one or two sizes smaller before it is refused, so "Monday" is never split; the callout lead may shrink to the body size.
- **Texts of one kind take one size.** Each text shrinks to fit its own box, so one long row name could leave a column of names at three sizes. After a slide is drawn, texts that asked for the same size, weight and colour and stand in one column or one row are set at the smallest size any of them needed (`Deck.level_text`).
- **One run names every slide that does not fit.** A refused slide no longer hides the others: `check`, `build` and `both` list every refusal, say whether it is in the pre-read or the presentation version (larger type, so a slide can fit one and not the other), and still give the notes for the slides that can be drawn. In `composed`, `process_arrows`, the callout's lead and `meeting_band` refuse text that would leave the arrow, the panel or the band.
- **Small items from the scenario check.** A unit that is a word stands apart from its figure ("9 Nurses", not "9Nurses"); chart labels separate thousands. `render_slides.py` gives each LibreOffice run a profile of its own and stops with an error when LibreOffice is installed but converts nothing, instead of quietly drawing wireframes. `components` says which parts need `"value"`. Wording fixed in SKILL.md and `references/layout-library.md` (layout counts, module list, `flow_bands` for `sankey`, `claim_basis` as a list).
- **Good charts of other data shapes pass the review.** A grouped column with a zero value is no longer read as uneven spacing; `bullet` colours only the row the author marks (every row below target only when none is marked); `diverging_bar` and `dual_ranked` start 8 px higher, inside the 72 px title gap limit; `_snap_gaps` leaves chart bars alone, so eight diverging rows keep one thickness. Tests build a zero value, two rows, eight rows and several misses.
- **`whole_and_part` as one bar fills its height**, and the parts label of `who_serves_whom` is drawn in ink (it measured 4.3:1 in `executive_charcoal`).
- **Composed slides no longer overprint.** Under the `bars` component the name and note take the lines the longest one needs in a slot that wide. Where that leaves no room for the bars (five bars in the side place), and where a step of `pipeline_row` needs two lines for its name or note, the slide is refused with what would fit.
- **Two overprints at the limits.** `option_cards` gives the summary the lines its longest text needs, so a third or fourth line no longer runs into the rule under it. `compare_rows` draws the name and its note as one block and refuses a row whose name and note need more lines than the row holds, saying what to shorten.
- **A short list no longer leaves the lower half empty.** `risk_pairs` and `compare_rows` with two or three rows, `gantt` with few rows, `progress_to_total` with few items and `whole_and_part` drawn as one bar keep their row height and stand in the middle of the space, with as much room above as below.
- **Muted text passes on panels in every theme.** In `neutral_slate` and `executive_charcoal` the muted grey measured 3.9 and 4.4 to 1 on a panel; it is a little darker now (`#58667A`, `#63636C`; `forest_ops` `#5B6769`) and measures at least 4.6 on every panel and tint.
- **Four layouts for status decks.** `gantt` (tasks as bars on a time scale chosen for the slide: days, weeks, months or quarters, with optional periods above, groups of rows, a today line and milestones), `coverage_marks` (one circle for each item in a group, filled when covered), `progress_to_total` (how much of each item's total is done) and `ranked_bars_long` (twelve to forty items on one scale in two columns). Catalog 98 layouts.
- **Data files and unconfirmed facts.** `"data_files"` names extracts the figures are traced to without turning their lines into points to cover. A slide may say "to be confirmed" when it records the fact under `"unconfirmed"` with who confirms it.
- **Smaller faults from a real deck.** `kpi_dashboard` sizes its panels to their points and gives the rest to the figures; the opening agenda uses no accent; the written review follows a slide that only moved to another page number; `catalog` leaves layouts in `layouts/custom/` out of the tracked files.
- **Funnel with forecast.** New layout `funnel_and_forecast`: a funnel to scale with what each filter dropped and why, a coloured box with what that pass rate implies for the next period, and one joined pipeline row below that can end in a dotted piece for what is still to come. Catalog 93 layouts.
- **No band under the title.** A title's lines are now counted from its printed width (about 85 characters a line at 24 pt), not from a count of 66 characters, so the content under a long one-line title starts where it does under a short one. A subheader sits 22 px under a one-line title instead of 43 px and the content starts 24 px higher; under a two-line title it sits a line lower and no longer touches the title. The review measures the title-to-content gap on the picture against the deck's usual one (`gap`) and fails content that runs past the body area (`bottom edge`). The audit measures bold titles the same way. Three example titles that sat within a hair of the edge lose a word.
- **Designer review is written down for every slide.** `design_review.py` writes `review_notes.json` with one entry a slide: what the eye lands on, and each finding with its fix, or "nothing found". An entry belongs to one picture of the slide and is set aside when the slide looks different. `--ready` fails until every slide has a filled entry for its current picture; a deck is not called ready without its `REVIEWED` line for both versions. Two new measured findings: an empty band under the title or above the source line, and a title figure written three times. When fixing a finding changes a slide a lot, the run writes a before and after picture for the person and asks for what changed, why, and the saved block that restores the earlier slide.
- **Icons, rarely.** `layouts/icons.py`: seven icons from plain PowerPoint shapes, allowed only for a recurring role, team, meeting or system beside its label, on every such item or none, at most five a slide. Two layouts take them (`roles_along_flow`, `hub_cadence`); every other layout has a recorded reason for none (`build_layouts.py icons`), and a new layout must record its answer with `icons.decide`.
- **Roles layout redrawn.** `roles_along_flow` now shows process arrows, what each role does at each stage in plain words (no joined dots), and an optional band for the one regular meeting with its agenda.
- **Comparisons.** New layout `compare_rows`: one row an item, the same measures for every row, a row of circles for the stage reached (optional), for any set of like things such as companies, projects, vendors, departments or risks; `suggest` offers it first when the question is asked of every item ("where does each stand", "who owns each") and not when it asks for one amount, a trend, a share or steps, and the reader's question in `"reader_asks"`. It is a picture layout, so the last-resort rule for text boxes does not push it out. `shapes` has a row for like-for-like comparisons.
- **The reader.** A deck names its reader, at least three questions they will ask and the slide that answers each. A short form that is never spelled out fails. `build` refuses a deck with no reader or no brief file (`"layout_sample": true` for a gallery).
- **`storyline`.** `build_layouts.py storyline spec.json` prints what the person approves before anything is built: each title with its layout and, under it, only what they did not say.
- **The ask names a choice.** Options with none marked as chosen, and an ask such as "approve one of three approaches", fail.
- **`whole_and_part`.** A whole, the part kept and where that part stands, drawn to scale by value with the count under each figure; its states must add up.
- A `big_number` whose working repeats a figure, and a summary title that joins a result with a later target, fail.
- **Last round from an outside reader's list.** `check` now also fails on: an approval whose cost or supplier the slide calls open, a picture drawn to the count while an amount exists, a text summary in a deck of eight content slides or fewer, fewer than five comparison rows when the brief asks for "a few more", a stage track with no `stage_basis`. `whole_and_part` draws a state with no known amount as not yet split.
- **Changed: the list of assumed figures is no longer a slide.** It goes in the speaker notes of the last slide of both versions and in the hand-over message; `"assumed_appendix": true` brings the appendix back.
- **Reader review.** `references/reader-review.md`: a reader who did not build the deck gets only the brief and the slide pictures and lists the corrections they would send back.
- `SKILL.md`: the five rules, the storyline step and the independent reader review in step 6; one repeated passage in the layout section cut.

## Unreleased: a text box is the last resort (2026-12-31)

A test deck came out as cards on five of its seven content slides. The cause was structural, not one sentence in the guide: card layouts accept any text, so they pass every fit check, while a picture layout fits only its own shape; `suggest` ranks by shared words and a summary question scored the card layouts highest; the step "create a layout" was reached only when "nothing fits", and a card always fits; and nothing failed.

- **Strict order.** `SKILL.md` and `references/layout-library.md`: say what the message shows, compare at least two picture layouts, draw a new layout if none carries it, and only then use a card or table.
- **The record.** A card or table slide needs `"no_picture"`: what the message shows, at least two picture layouts tried with a reason each, and the new drawing considered. `check` fails and `build` refuses without it (`--loose` still builds).
- **`shapes`.** `build_layouts.py shapes` lists what a message can show and the layouts that draw each.
- **`suggest`** lists picture layouts first and card layouts last, marked LAST RESORT.
- **New layouts.** Section 2 of the layout guide says which drawing to make for which kind of message and how to test a sketch.
- The shipped examples record why their summary slide is a text box.
- **What still looked boxy in the cold test.** `roadmap` no longer draws a card under each arrow: each phase is a bar that starts where the one before ends and sits a step lower, with its work under it. `chart_callout` keeps one callout panel and sets further notes as plain lines. `share_bars` starts under the title. The shaded row of `roles_along_flow` stays inside the margins.
- **No slide around missing content.** `check` fails when a layout's main text (a quote, the one figure, the ask) is only a `[DATA NEEDED]` placeholder: leave the slide out and list the item as open.
- `check` lists what the chart builder refused instead of stopping with a traceback.

## Unreleased: four layouts that draw the message (2026-12-31)

Three card slides of a test deck were redrawn by hand as pictures and preferred to the boxes. The reusable ones are now layouts, drawn for both versions, in `layouts/library_pictures.py`. The catalog has 90.

- `rising_bars_ask`: two to four amounts to scale that rise to a target, the part still missing in the accent, and the ask that closes the gap. For a summary whose point is a gap. `"group"` on the bars names them above and draws a divider, for amounts that must not be read as one run (this year's result against a target that is all new).
- `who_serves_whom`: two or three options drawn as who serves which parts, with the provider that fails drawn hollow, and each option's pros and cons. For options that differ in who does the work.
- `roles_along_flow`: stages as columns, roles as rows, a dot where each role acts, the role that works beside the others marked, and what comes out of each stage. For roles that act at different stages.
- `stream_flow`: one count as a stream to scale that loses a branch at each filter and splits into its present states at the end. For a funnel whose last stage has to show where things stand.
- A custom layout under `layouts/custom/` now starts its body at the same height as the library's (`body_from` skipped modules named `custom_...`).
- `SKILL.md` asks first what picture proves the message (quantity, flow, who serves whom, sequence, share), and says a picture follows its content and is not a template for the deck.

## Unreleased: half-empty presentation slides and decks of text boxes (2026-12-31)

Two more test decks on the current skill showed a presentation that was emptier than its pre-read, and a deck that was mostly cards.

- **Screen cards hold what the pre-read holds.** On screen `scr_summary` keeps three points a column (was one), `option_cards` three points a card (was one), `strategy_house` two points a pillar (was one) and `big_number` four rows of working (was three). Lines too long for the screen stay in the notes and the ones that fit are kept. Short lists open up into their card, and rows line up across cards. `strategy_house` fills the body in both versions.
- **Pros and cons.** An option in `option_cards` takes `pros` and `cons` in place of `points`; each is drawn under its own label (`pros_label`, `cons_label`).
- **Nothing overflows.** The "Recommended" mark takes its own row when it does not fit beside the name. A long result in `big_number` stays on one line. `[DATA NEEDED: owner]` and `[DATA NEEDED]` in `next_steps` are set small on one line. The `big_number` context holds 75 characters, the two centred lines it has room for (was 110).
- **Both limits at once.** A line over the length of a list inside a card is reported with how many such lines the card holds.
- **New checks.** `check` measures the drawn slide and reports boxes about half empty (`scr_summary`, `option_cards`, `strategy_house`, `org_chart`, `four_box`), including an organisation chart of names with nothing under them; a line repeated in every box; and a deck where more than half of the content slides are words in boxes (`"words_in_boxes_ok": "<why>"` in the spec accepts it).
- **Choosing a layout.** `SKILL.md` no longer names card layouts as the first choice for a summary or a set of options: draw amounts, sequence, structure or scale first, and keep cards for plain lists.
- **False alarms gone.** The brief coverage check ignores filler words of a dictated brief and unit words ("crore" against "Cr"). The design review compares where top-anchored titles start, so a two-line title is no longer reported as moved. The audit no longer calls a short list of assumed figures an empty slide. The critic does not ask for a number in the title of a cover, organisation chart, team, roles or table slide.
- **Assumed figures.** The footer mark names the assumed figures when the slide lists them ("Assumed, not measured: 32, 30"), and the list counts every figure of a slide marked whole.
- **Critic.** A rate or multiple in a title ("30%", "twice") that the slide does not show or work out is listed under claims to trace.
- **Colour.** `numbered_takeaways` colours only the figure of the point the title is about (`"highlight"`), and none when the title covers them all.
- Still open: other card layouts (`three_pillars`, `before_now`, `case_study`, `quote_wall`, `pros_cons`, `team`) leave space in their own examples and are not measured yet; `suggest` still ranks by words.

## Unreleased: faults from a rerun on a smaller model (2026-12-31)

A smaller model was run again on one brief after the checks above were added. Its deck was better, and the run showed faults in the skill itself.

- **Assumed figures no longer push the ask off the last slide.** Each figure is listed once with every slide it is on, ten to a page, as an appendix after the last slide of the pre-read. The presentation gets no list slide; its list is in the speaker notes of the last slide. The audit knows the appendix: the closing checks apply to the slide before it, and its pages are not read as copies of each other. A note or source that says "illustrative" again next to the footer mark is dropped, so the footer says it once.
- **Coverage reads the brief.** `"brief_file"` in the spec (or `coverage --brief`) names the brief as a text file. `coverage` and `check` report a sentence or list item of the brief whose words reach no slide, a process with fewer steps on the slide than in the brief, a figure that lost its qualifier, and a brief point whose named slide shares no word with it. `"brief_not_on_slides"` lists the lines that are instructions.
- **New checks on what a slide says** (`layouts/checks.py`): a figure shown without the "over", "at least" or "up to" that the same block gives it; a bar chart whose title states a count of a total ("nine of 14") that the chart does not show; a closing slide whose actions all share one owner and one date; and `decision_ask` in a deck drawn with the layout library, where `next_steps` is the closing layout.
- **The pre-read keeps its steps.** A process split over two screen slides is reported as a note, not a fault, and the split slides fill their height. Messages about the presentation say the pre-read keeps its wording. `"versions": "pre-read"` builds and checks the pre-read alone. `next_steps` holds a full date and `[DATA NEEDED: owner]` on screen.
- **Titles in one place.** The tag and the section tracker are drawn only in a chart-only deck. A deck with layout-library slides is built without them, and `check` says so.
- **Choosing a layout.** `SKILL.md` puts the library first for the summary, a single figure and the closing ask, and states the rule that the picture proves the title's own claim.

## Unreleased: the presentation keeps the picture and cuts the words (2026-12-31)

Two presentations redrawn by hand for a room, and one brief run on three models, gave these rules.

- `plain_table` rows and `roadmap` cards grow into the height freed under a title with no lead; a test pins the chart builder's own start (125 px, 27 px under the title rule).
- **Screen rule.** A presentation slide keeps its pre-read layout and holds fewer words at 14, 18, 20 and 28 pt: the lead, the note and the detail lines go to the speaker notes, lists are cut to the screen limit, and `check` names every cell that still needs a shorter phrase. A process or plan with more steps than fit continues on a second slide of the same arrows. `stage_points` and the other stage layouts are used only when asked for (`"present": {"simple": true}` or `"presentation": "simple"`); `"presentation": "same"` keeps every word.
- **No empty band under a title.** A slide with no lead starts its content higher (112 px under a one-line title, 144 px under two lines) and uses the freed height; the title stays at the same place. The audit now reads the sentence at the top as the title, not a larger figure under it.
- **One-line screen titles.** `check` prints advice for a screen title over 54 characters. The sizes and that length are constants at the top of `layouts/modes.py`.
- **Five layouts** drawn for both sizes, in `layouts/library_screen.py`: `speed_control`, `idea_grid`, `who_pays`, `hub_cadence` and `flow_focus` (a process whole, or with one step brought forward). The catalog has 86.
- **Audit.** Two slides with the same body block the deck (`#32`). A body that shares no word or figure with its title (`#33`) and a slide whose lower half is empty (`#34`) each cost score.
- **Brief points.** `"brief_points"` in the spec lists what the brief asked for and the slide each point is on; `check` fails for a point on no slide, and `build_layouts.py coverage` prints the list.

## Unreleased: layout faults from a four-deck test, a plain table, and assumed figures (2026-12-31)

Four decks built from one brief (two storylines, each as pre-read and presentation) and a cold test of a steering deck showed about thirty faults. All four decks had passed the audit.

- **The presentation follows the pre-read.** By default a presentation slide is the pre-read slide itself in larger type (12, 14, 18 and 24 pt): same layout, structure and content. The simpler screen layouts are used only for a slide of more than 150 words, and the build says so, or when the author asks (`"present": {"simple": true}`, a `"present"` block that names a layout, or `"presentation": "simple"` for the deck).
- **Titles start at the same place** on every slide in both versions: anchored at the top, 28 px down, 24 pt.
- **Accent only where the title points.** No layout accents an element by default (last step, last milestone, a bar the title does not name). `cause_chain` takes `key_cause`. `check` names each accented element and warns when the title does not point to it or when two carry the accent.
- **`funnel` is to scale.** The minimum bar width is gone; a bar too thin for its figure shows the figure beside it.
- **Processes keep their shape in the simpler screen version.** `chevron_flow` and `roadmap` become `stage_steps` with the arrows, and under each step its figure or first line, a second line and its dates. A roadmap no longer shows dates alone. Six steps make two slides titled "(1 of 2)" and "(2 of 2)", each with the whole row of steps above it.
- **`org_chart` on screen** keeps the teams: each report is one card down to the foot of the slide. In the pre-read the team boxes share the height they have.
- **Short content fills the slide.** `chevron_flow` and `roadmap` set a short list one size larger and space it down the slide. `check` reports a slide whose lower 30% or more is empty.
- **Arrows only where there is an order.** `cause_chain` needs `"linked": true` for arrows between causes; the `chevron_flow` branch row needs `"sequence": true`.
- **`chart_callout`** accents the bar the title names and no bar when it names none. On screen it keeps the insight that carries the title's figure.
- **Small fixes:** `funnel` keeps "of previous" on one line on screen; `next_steps` holds "31 Mar 2027" on one line; `cover_split` keeps its step text and its meta line on screen and has no empty boxes; the source line is never shortened on screen; a note and a source that together run past the footer are reported.
- **New layouts:** `plain_table` (a grid of words with one column or row marked) and `separate_or_joined` (a choice drawn as the same parts apart and joined). The catalog has 81.
- **Assumed figures**, only when the user asks: `"assumed_figures": true` on the deck and `"assumed"` on each slide. The slide's footer says "Illustrative figures: assumed, not measured." in both versions, a last slide lists them all, `build_layouts.py assumptions` prints the list, and the audit counts them as open items.
- **`check` builds both versions** and reports `"present"` wording the screen does not draw, a title figure the screen dropped, and a deck where one look carries more than a third of the slides.
- **`limits <layout>`** prints each field's capacity and what the simpler screen version holds; the catalog has a "Simpler screen version" column.
- **Audit:** open items in the speaker notes are counted; text overflow is measured paragraph by paragraph with a narrower glyph width, which removes a false warning on `next_steps` and on a figure above a label.
- **`rag_matrix`** knows more status words ("Late", "Not started", "Behind"), accepts `"status_words"`, reports a status it cannot colour, and has fields and an example in the catalog. Speaker notes no longer carry a table's column widths.
## Unreleased: ask what the brief leaves out, then choose the structure (2026-12-31)

- **Intake asks at most five short questions.** Step 1 checks a brief against nine questions, ordered by how much the answer changes the deck (the ask, must-cover points, facts and numbers, whether the audience already supports the idea, what hurts today, then length, format, track record and presenter). It asks at most five of the open ones, each with a default, and lists the rest as assumptions, so "go with your defaults" is a full answer.
- **Three checks on the user's points**, with no question needed: coverage (why, what, how, how much, who, what next), challenge (what the audience would push back on) and claims of practice (only what the user confirms).
- **The structure is a choice, stated in one line.** Step 3 picks `answer_first` (the default), `story_arc`, `exception_report`, `reference` or `teaching` from the brief and says why, so the user can overrule it. A story arc is for an audience that has to be brought to a view; most work decks lead with the answer. When nobody knows whether the audience agrees, the skill writes both storylines.
- **Titles are shown as text and approved before any slide is built**, with each must-cover point mapped to a slide.
- `critic_storyline.py` reads the new deck-level `"structure"` field: a story arc may hold the summary back but still needs the closing ask, owners and dates; a reference or training deck may end without an ask only if it holds no actions. An unknown value is reported. Decks without the field are read as before.
- **Critic fixes found by a cold test:** a `[DATA NEEDED: red, amber or green]` placeholder is no longer read as a status; a report by exception with no overall status and no open item for it is reported; the report says how many placeholders are open and that the score does not mean ready; the "Claims to trace" section always prints, with "None found" when empty.
- `build_layouts.py suggest` offers summary layouts for a question in several parts or one that asks for the whole story on a page.
- `SKILL.md` now states one default theme per build command and explains the 24 and 25 layout counts. `templates/DECK.md` type sizes match `SKILL.md`.
- New page: `references/brief-and-structure.md`, with sources. `templates/DECK.md` records the answers, the assumptions, the structure and the approval.

## Unreleased: seven structure layouts (2026-12-31)

- **Seven layouts added** after a slide-by-slide review of a public consulting template: `org_chart`, `hub_spoke`, `journey_map`, `waffle`, `nine_box`, `strategy_house` and `value_chain`. They are in `layouts/library_frames.py`, and the catalog now has 79.
- Each is drawn from scratch with the kit, builds in both versions, and passes the audit gates and the exact design rules. No slide, icon or text of the template is stored here.
- `references/consulting-layout-coverage.md` lists what the review covered, added and skipped.
- **Fixed:** a two-line title on a presentation slide climbed to the top edge of the slide. Projected titles now use 0.9 line spacing and sit 12 px lower, on layout and chart slides alike, and `design_review.py` has a new exact rule, `top margin`, that catches a title too close to the edge.

### Fixed: the layout library example builds in both versions again

- `examples/layout_library_spec.json` failed in its presentation version (two labels a few characters over the screen limit). It now carries `"present"` wording for those two slides.
- A deck that mixes chart slides and layouts stopped without a presentation file when a label was too long for the screen. It now writes both files and prints one `check:` line that names the slide, the label, its length and the limit, the same as a layout-only deck.
- A test builds every `examples/*_spec.json` in both versions and fails on any `check:` line.

## Unreleased: seven more layouts (2026-12-31)

- **Seven layouts added**, the ones the coverage check still listed as missing: `column_line` (columns with a line, each on its own hidden scale and labelled directly), `histogram`, `range_bars` (valuation ranges against one figure), `flow_bands` (a two-sided Sankey), `venn`, `tile_map` (regions as equal tiles) and `team` (initials when there is no photo). They are in `layouts/library_extra.py`, and the catalog now has 72.
- Each builds in both versions, follows the four text sizes and the 8 px grid, and takes its colours from the theme.
- No map file with real borders is stored. `references/consulting-layout-coverage.md` says why and what to use instead.

## Unreleased: two versions of every deck, and thirteen more layouts (2026-12-31)

- **Every brief now gets two decks from one spec**: a pre-read (full sentences, read alone) and a presentation (larger type, fewer items, short phrases, shown while someone talks). `build_layouts.py both spec.json out.pptx` writes `out-pre-read.pptx` and `out-presentation.pptx`; `build --mode present` builds one.
- **`"present"` block** in a slide holds the wording for the screen. Without it the presentation slide is derived by rule: the lead and secondary text leave the slide, lists are cut to a projected limit and long text keeps its first sentence.
- **The presentation has its own layouts** (`from_to`, `stage_number`, `stage_steps`, `stage_points`, `stage_statement`, `stage_quote`): twelve dense pre-read layouts turn into one of these, so a projected slide shows one idea that fills the page. `one_page_case` becomes one large from-to figure, `chevron_flow` the steps at full height, `next_steps` only the decision. A list too long for the screen is split over two slides.
- **Nothing is lost**: each presentation slide carries the full pre-read content in its speaker notes. `check` reports any number that the presentation shows and the pre-read does not.
- **Projected type**: 14, 18, 20 and 28 pt in place of 10, 12.5, 15 and 24, on chart slides too.
- **Thirteen layouts added** after comparing the catalog with published lists of consulting slide and chart types: `marimekko`, `share_bars`, `tornado`, `scatter_bubble`, `heat_table`, `text_points`, `before_now`, `pros_cons`, `issue_tree`, `cycle_loop`, `maturity_stairs`, `pyramid`, `quote_wall`. With the six presentation layouts the catalog now has 65.
- Added `references/two-versions.md` and `references/consulting-layout-coverage.md` (what is covered, what is left out on purpose, what is still missing).
- `design_review.py` counts the parts of one drawn chart (grouped shapes) as one use of the accent, like a native chart.

## Unreleased: grid, four text sizes, exact rules and a full-colour cover (2026-12-31)

- **Four text sizes in a deck**: 10, 12.5, 15 and 24 pt, the sizes chart slides already used. Big figures use 36, 48 or 96 pt. The layout kit snaps every size to this scale. The sample deck went from six text sizes to four.
- **Eight-point grid**: gaps between boxes and padding are multiples of 8 px, and the kit snaps every edge to a 4 px lattice.
- **`cover_hero`**: a full-colour cover with a large title and a white card for the deck's headline figure and a short preview. With a photo, the photo fills the right half and the text keeps a solid panel. It is strong with no photo.
- **`design_review.py` now separates exact rules from judgement.** `RULE` lines: text sizes, body size, contrast, line length, accent count, grid, alignment, title position. `LOOK` lines: focus, hollow boxes, density. `--strict` exits with an error while a rule is broken.
- **Every layout reviewed slide by slide.** Rows of boxes are sized to their content (`fit_h`), short lists use the larger reading size, only the missed target is coloured on the KPI tiles, only the high risk has a filled pill, and the roadmap, quote and option layouts keep the accent to three places.
- The audit's font-size finding now counts text sizes (limit four) apart from display figures.
- **Chart slides follow the same rules.** Chart notes are 12.5 pt instead of 10, time-series keys and notes moved from 13 to 12.5 pt, and full-width chart slides went from seven text sizes to four (12.5, 18, 20, 24 pt). The five example chart decks pass `design_review.py --strict`. Where a rule does not fit a chart the check has a written exception: a single unwrapped line may pass 90 characters, the coloured word in the title is not an accent place, touching accent shapes are one place, and the gaps between bars of one chart follow the data, not the 8 px grid.

## Unreleased: designer review (2026-12-31)

- Added `references/design-review.md`: eight questions to ask of every rendered slide, drawn from interface design principles (hierarchy, quietening the secondary, grouping, alignment, spacing, balance, legibility, consistency), with a list of the principles that do not apply to slides.
- Added `scripts/design_review.py`: renders the deck, writes a squint sheet (each slide beside a blurred copy) and lists where to look on each slide. It is not a score.
- Step 6 of the Deck Loop is now this review. It is the one visual review step, for chart slides too.
- Layouts: the accent now marks only what proves the title. Card headings, arrows, bullets, number circles and dates are neutral. `one_page_case` shows the first result large; `big_number` ends in a plain total row; `cause_chain` takes a `key_effect`; `chevron_flow` cards share the arrows' edges and their details line up; `next_steps` keeps the accent for the ask.
- The title ends at the same place on every slide, chart slides included, and chart slides in a mixed deck no longer carry a rule under the title.
- Fixed white text on light grey arrows and funnel bars (contrast below 3 to 1).

## Unreleased: data storytelling pass on charts (2026-12-31)

A check of every chart type against the six lessons of *Storytelling with Data*. Guide: `references/data-storytelling.md`.

- **Title words tied to the data.** The name of the highlighted series, bar, row or step is written in the accent colour in the title and commentary (`title_accent` to set or switch off).
- **Commentary headings are in the text colour**, not the accent. The accent is kept for the data and the words that name it.
- **Legends replaced by labels on the marks** in `dumbbell`, `grouped_column` and `stacked_column`.
- **Line charts name a comparison line** at its end when the title names it, and keep two close end labels apart.
- **Diverging bars use one accent.** One side is gray, the other is steps of the accent (`focus_side`). The fixed red ramp is gone, so the chart follows PowerPoint's Colors menu.
- **Dumbbell:** with a highlighted row, the other rows' dots are gray.
- **Lookup table (`time_matrix`):** plain header over a thin rule instead of a dark header block.
- **Waterfall:** only one step takes the accent. Without `highlight` it is the largest step (it used to be every decrease). `"highlight": []` leaves all steps gray.
- **Every deck follows PowerPoint's Colors menu**, including decks made only of chart slides. The audit now reads theme-linked colours.
- Skill steps: one more intake question (live or read-alone, level of detail), and recompute every number that goes on a slide.

## Unreleased: layout library (2026-12-31)

- Added `layouts/`: 21 visual layouts drawn as editable shapes (cover, divider, one-page case, situation-findings-recommendation, pillars, numbered takeaways, big number with working, KPI dashboard, chart with insight column, before and after, option cards, arrow steps, cause chain, roadmap, funnel, quote with evidence, case study, image with callouts, next steps, risks with responses, four-box grid).
- Added a catalog of all 45 layouts (`layouts/CATALOG.md`, `catalog.json`) with the question each answers, when to use it, when not to, and how much it holds.
- Added `layouts/build_layouts.py` with `build`, `check`, `suggest`, `gallery`, `catalog` and `theme`.
- When no layout fits, the skill now composes a new one in `layouts/custom/` and adds it to the catalog.
- Added the `white_teal` and `warm_teal` themes, and a command that makes a theme from one brand colour.
- Colours and fonts are linked to the PowerPoint theme, so Design > Variants > Colors recolours every slide. The deck stores its palette and font as a named theme.
- One spec can mix visual layouts (`"layout"`) with chart and table layouts (`"type"`).
- Slides still start with the action title; nothing sits above it. Boxes, panels and pills are now allowed where the layout library draws them.

## Unreleased: review improvements (2026-12-20)

A review against six fixed briefs, by a strategy partner's standard and a senior engineer's standard. Evidence, before/after renders and the scorecard are in [`review/`](review/) (start with `review/SCORECARD.md`). Partner red-pen comments per slide went from 2.47 to 0.84 across the six briefs.

### Changed (visible on existing specs)

- **Bars are sorted largest first** in `chart_table` and `dual_ranked`, with "Other" rows kept last. Set `"sort": false` to keep the spec order, e.g. for time periods.
- **Bar labels sit at the bar ends**, context bars are a lighter grey, and each chart uses one number format (`prefix`, `suffix`, `decimals` on `waterfall`).
- **The title rule sits at one fixed height** on every slide, whatever the title length.
- **Fuller exhibits.** The content area runs to 6.98 in, and chart, table and decision rows grow to fill it.
- **Decision slides.** The ask now sits directly under the actions, and the due-date column widens to fit.
- **Hero metric slides.** Without a `metric_bar`, the number is centred in the exhibit area, and the right-hand blocks are centred when they do not fill it.
- **Waterfall headroom** above the tallest bar is now what the labels need (about 4%) instead of a fixed 18%.
- **2x2 matrix.** The quadrant label accent follows `highlight_quadrant` (it used to stay on the top-right).
- **Grouped columns.** % change values are plain bold text, with no pill ovals.
- **Auditor:**
  - `[DATA NEEDED]`, `[SOURCE NEEDED]` and `TBD` are now open items. The status is `DRAFT (N open items)`, with no score cost and exit code 0. Previously they were `FLOOR` findings that blocked the deck.
  - `--final` restores the blocking behaviour for decks about to be presented.
  - The section tracker and status sticker in the top margin are not counted as eyebrows.
- **SKILL.md layout selector:** a headline total with no breakdown (for example a budget with no split) now goes on a `chart_table`. Chart the known facts and put the unknown split in the table as `[DATA NEEDED]`, rather than using a bare `hero_metric` number. Brief 6 slide 4 is rebuilt this way (`review/batch5/`).
- **Starter deck (`scripts/build_starter_deck.py`, `examples_pptx/neutral_slate_starter.pptx`)** now follows the `examples/q2_delivery_spec.json` storyline: 7 slides with an exec-summary ask band, orders vs rate (not a repeat of the excess bars), a 2,530 to 1,670 waterfall in place of the 72% hero, a six-week timeline, and a decision slide with Action / Owner / Due columns. It uses the design system's type scale (24/15/12.5/10 pt), lighter context bars and no bar tracks. Owners stay `[DATA NEEDED]`, so it audits `DRAFT (3 open items)`.
- **CSV converter:**
  - Labels use the label column's plural ("Other (4 sites)", not "Other (4 rows)").
  - Titles carry numbers. The rate note gives the volume-weighted rate.
  - Average lines are gone; use `--target` for a target line.
  - Thousands separators are kept.
- **Examples:**
  - `q2_showcase_v2_spec.json` no longer charts an invented "illustrative" trend; slide 4 is now a dumbbell of the real rates against the 5% target. Its 2x2 points are scaled from the data.
  - `q2_delivery_spec.json` no longer repeats one message on three slides.
- **SKILL.md:** the 4-step workflow is replaced by an 8-step Deck Loop: ask, analyse, write the storyline, build, audit, render and look, fix (at most 3 rounds), stop and report.

### Added

- **Page furniture:** deck `sections` with slide `section` (tracker), `sticker`, `lead` and `footnote`.
- **Chart craft:**
  - `callouts` on `chart_table` and `dual_ranked` bars.
  - Waterfall `bracket` and `axis_from` (a broken axis, disclosed in the note).
  - Timelines drawn to scale as a Gantt chart when steps carry `start`/`end` (`unit_label`, `axis_labels`, `milestones`).
- **Filling empty space with content you have:**
  - `exec_summary.ask`
  - `hero_metric.metric_bar`
  - timeline step `trigger`
  - `decision_ask.facts`
  - `decision_ask.criteria`
- **New layouts:** `agenda` (with a `current` section divider) and `raci` (one accountable person per row, enforced).
- **Storyline critic checks:**
  - repeated exhibit
  - repeated message
  - unsupported recommendation
  - overall status not in a title
  - agenda in a deck under 8 slides
- **Docs:**
  - `references/spec-fields.md` lists every optional field.
  - SKILL.md's Raw Text → Layout Selector covers `agenda` and `raci`.
- **CSV converter:** `--target`.
- **CI:**
  - GitHub Actions runs the tests on Ubuntu, Windows and macOS (Python 3.12, no LibreOffice).
  - It also builds, audits and critiques six reference briefs and both examples.
  - It runs on `main`, on `improve/**` branches and on PRs.

### Fixed

- `audit_deck.py` and `critic_storyline.py` crashed with `UnicodeEncodeError` when printing a title that held characters such as "→" on a console that cannot show them (e.g. Windows cp1252). Every script now replaces such characters in console output; files are unaffected.
- The critic no longer asks for a number on titles of slides that carry `[DATA NEEDED]`, on hypothesis decks, or on agenda and RACI pages, so it never pushes an agent to invent statistics.
- The dumbbell chart no longer prints the same label twice when the before and after values are equal.
