# Coverage: the layouts consulting firms use, and what this library has

Checked on 31 December 2026 against published lists of consulting slide and chart types. The lists are used as checklists of structures; no slide, template or image from them is stored here.

Sources:
- Umbrex, PowerPoint slide template library (categories: structure, text, quantitative, workplan and processes, organisation, concepts, frameworks, maps). https://umbrex.com/resources/powerpoint-slides/
- Umbrex, The Busy Consultant's Guide to Quantitative Charts. https://umbrex.com/resources/the-busy-consultants-guide-to-quantitative-charts/
- think-cell manual, quantitative charts (column and bar, waterfall, line, pie, scatter and bubble, area, Mekko). https://www.thinkcell.com/en/resources/manual/quantitative-charts
- Ocor (formerly Deckary), guide to slide types. https://ocor.ai/blog/pillar-slide-types-guide
- StrategyU, slide layouts. https://strategyu.co/slide-layouts

## Covered (90 layouts, six of them presentation layouts)

| What consulting decks use | Layout here |
|---|---|
| Cover, agenda, section divider | `cover_split`, `cover_hero`, `agenda`, `section_divider` |
| Executive summary | `exec_summary`, `scr_summary`, `one_page_case`, `before_now` |
| Text slide with key messages | `text_points` (added), `numbered_takeaways`, `three_pillars` |
| Bar and column: simple, clustered, stacked | `chart_callout`, `chart_table`, `dual_ranked`, `grouped_column`, `stacked_column` |
| 100% stacked bars | `share_bars` (added) |
| Waterfall | `waterfall` |
| Line, multiple lines, small multiples | `line_chart`, `line_panels`, `time_matrix` |
| Scatter and bubble | `scatter_bubble` (added) |
| Marimekko | `marimekko` (added) |
| Tornado (sensitivity) | `tornado` (added) |
| Heat map | `heat_table` (added) |
| Dot, dumbbell, bullet, survey bars | `dumbbell`, `bullet`, `diverging_bar` |
| Big number, KPI dashboard | `big_number`, `hero_metric`, `kpi_dashboard` |
| Comparison table, Harvey balls, 2x2, status matrix | `comparison_table`, `harvey_matrix`, `matrix_2x2`, `rag_matrix` |
| Options, before and after, from-to | `option_cards`, `before_after` |
| For and against | `pros_cons` (added) |
| SWOT and other four-box frameworks | `four_box` |
| Linear process, phases, steps | `chevron_flow` |
| Circular process, flywheel | `cycle_loop` (added) |
| Timeline, roadmap, Gantt, workplan | `roadmap`, `timeline` |
| Swimlane, flowchart, architecture | `swimlane`, `diagram` |
| Organisation chart | `org_chart` |
| Issue tree, hypothesis tree, decision tree | `issue_tree` (added) |
| Driver tree, profitability tree | `driver_tree` |
| Funnel | `funnel` |
| Pyramid | `pyramid` (added) |
| Maturity model, levels, staircase | `maturity_stairs` (added) |
| Cause and effect | `cause_chain` |
| Quote, testimonial, several quotes | `quote_evidence`, `quote_wall` (added) |
| Case study | `case_study` |
| Image with callouts | `image_callouts` |
| Risks and mitigations | `risk_pairs` |
| Next steps, decision, RACI | `next_steps`, `decision_ask`, `raci` |

## Left out on purpose

| Type | Why | Use instead |
|---|---|---|
| Pie and doughnut | Angles are hard to compare; the data-storytelling guide advises against them | `chart_table` or `share_bars` |
| Area and stacked area | Middle layers cannot be read | `stacked_column`, `line_chart` |
| Radar | Shape depends on axis order | `harvey_matrix`, `bullet` |
| Word cloud, gears, honeycomb, puzzle pieces | Decoration without structure; these read as template filler | A layout that states the relation |
| Named frameworks (Five Forces, 7-S, PESTEL, 3C, 4P, Ansoff, BCG matrix) | Each is a shape already here with fixed labels | `four_box`, `matrix_2x2`, `three_pillars`, `comparison_table`, or a custom layout |

## Added in the second pass

| Type | Layout here | How it is drawn |
|---|---|---|
| Combination chart (columns with a line) | `column_line` | One native chart. Each series has its own hidden scale and is labelled directly, so there is no second axis to misread |
| Histogram | `histogram` | Native column chart with touching bands, from raw values or from counts; the marked share is shown as a figure |
| Football field (valuation ranges) | `range_bars` | Range bars per method with one marker line for the figure they are compared with |
| Sankey or flow diagram | `flow_bands` | Two sides, bands sized by value, the flows of one side marked |
| Venn diagram | `venn` | Two or three see-through circles with the overlap marked |
| Team and biography slide | `team` | Cards with a round photo, or the person's initials when there is no photo |
| Geographic map | `tile_map` | A schematic map: one equal tile per region, placed where it roughly lies |

## Added after a review of a consulting template

A 230-slide public template for consultants was reviewed slide by slide on 31 December 2026. Most of its slides were already covered, and the decorative ones (gears, honeycombs, 3-D shapes) were skipped. Seven structures were missing here. Each was drawn from scratch with the kit; no slide, icon or text of the template is stored in this repository.

| Type | Layout here | How it is drawn |
|---|---|---|
| Organisation chart | `org_chart` | One head, up to five direct reports, up to four teams under each |
| Team with its review rhythm | `hub_cadence` | A small team chart with two or three regular reviews under it |
| Share of a hundred beside a change | `speed_control` | Two bars on one scale and a hundred dots |
| One mark per item | `idea_grid` | Up to 64 squares shaded by the stage each item reached |
| Who pays for what | `who_pays` | Costs down the side, payers across, one mark a row |
| Process with one step in focus | `flow_focus` | The same arrows whole, then with one step brought forward |
| Forces or parts around a centre (Five Forces, 7-S, Star Model, mind map) | `hub_spoke` | Four to six large panels with one ring laid over the place where they meet |
| Customer or employee journey | `journey_map` | Stages across, three bands from easy to hard, a smooth line through scored touchpoints, the lowest one marked |
| Share shown as units (dot matrix, pictogram) | `waffle` | One to three grids of a hundred squares under the figure |
| 3x3 matrix (GE-McKinsey, talent grid) | `nine_box` | Named items in nine cells, the strong corner tinted |
| Strategy house | `strategy_house` | Goal as the roof, three to five pillars, one foundation |
| Value chain | `value_chain` | Support activities as bars over the primary steps as arrows, one figure per step |

## Still missing

| Type | Why | Until then |
|---|---|---|
| Geographic map with true borders (choropleth, bubble map) | No border file is stored here. The public-domain sets draw disputed borders in ways that are not accepted in every country, so the choice of map belongs to the user | `tile_map`, or the user's own map picture in `image_callouts` |
| Box plot | Quartiles from raw data | `histogram`, `dumbbell` |
| Sankey with more than two levels | Needs automatic routing of flows | `flow_bands` for two levels, `diagram` for more |
| Appendix divider, question slide | Only a title | `section_divider` |

If a brief needs one of these, compose it as a custom layout (see [layout-library.md](layout-library.md), section 2) and tell the user.
