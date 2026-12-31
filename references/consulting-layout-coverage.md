# Coverage: the layouts consulting firms use, and what this library has

Checked on 31 December 2026 against published lists of consulting slide and chart types. The lists are used as checklists of structures; no slide, template or image from them is stored here.

Sources:
- Umbrex, PowerPoint slide template library (categories: structure, text, quantitative, workplan and processes, organisation, concepts, frameworks, maps). https://umbrex.com/resources/powerpoint-slides/
- Umbrex, The Busy Consultant's Guide to Quantitative Charts. https://umbrex.com/resources/the-busy-consultants-guide-to-quantitative-charts/
- think-cell manual, quantitative charts (column and bar, waterfall, line, pie, scatter and bubble, area, Mekko). https://www.thinkcell.com/en/resources/manual/quantitative-charts
- Ocor (formerly Deckary), guide to slide types. https://ocor.ai/blog/pillar-slide-types-guide
- StrategyU, slide layouts. https://strategyu.co/slide-layouts

## Covered (65 layouts, six of them presentation layouts)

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
| Swimlane, flowchart, org chart, architecture | `swimlane`, `diagram` |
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

## Still missing

| Type | What it needs | Until then |
|---|---|---|
| Geographic map (choropleth, bubble map) | Map shapes with usage rights | `chart_table` by region, or the user's own map in `image_callouts` |
| Combination chart (columns with a line) | Two chart types in one native chart | `line_chart` beside `grouped_column`, or `time_matrix` |
| Sankey or flow diagram | Curved flows sized by value | `funnel` for one path, `diagram` for several |
| Venn diagram | Overlapping translucent shapes | `three_pillars` with the shared point in the title |
| Histogram and box plot | Binning and quartiles from raw data | `chart_callout` with the bins as categories |
| Football field (valuation ranges) | Range bars with a marker | `tornado` shows ranges around a base |
| Team and biography slide | Photos | `comparison_table` |
| Appendix divider, question slide | Only a title | `section_divider` |

If a brief needs one of these, compose it as a custom layout (see [layout-library.md](layout-library.md), section 2) and tell the user.
