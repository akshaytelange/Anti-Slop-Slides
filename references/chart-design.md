# Chart design, evidence checks and storyboards

Run these commands from the skill root. The examples in `examples/charts/` use synthetic data.

## A. Protect the comparison

Identify the operation the audience must perform before choosing a chart. Verify the measure, unit, cohort, eligibility, time window and action. Compute from unrounded inputs. Anchor changes to the correct comparator. An annual target can be valid beside a partial period, but comparing performance requires matching elapsed windows. Distinguish a changed population from a changed outcome. If a category was redefined, qualify the headline. Show both counts and rates when they imply different priorities.

For sums and bridges, check common definitions and reconcile each interval. Do not subtract stage medians to infer idle time. Use the individual records. Distinguish composition from penetration and association from cause. A single endpoint can reverse a cumulative cost comparison. If timing or priority changes a choice, preserve the competing case and ask which horizon matters. Keep the decision block, engagement plan, explicit gaps and existing commitment checks.

The critic accepts optional deck-level evidence_checks in JSON. These assess declarations, not arbitrary prose. Every check uses a stable slide ID. A HIGH finding calls for review before distribution. The visual audit and READY remain independent. Run the critic before building and on both generated story variants. The builder rejects invalid series even when called alone.

```json
{
  "slides": [{
    "id":"orders", "type":"line_chart", "title":"Orders fell 20% in the eligible group",
    "categories":["Jan","Feb"], "period_months":["2025-01","2025-02"],
    "series":[{"name":"Orders","values":[50,40],"label_points":[0,1]}],
    "note":"The eligible group recorded a -20% change."
  }],
  "evidence_checks":[
    {"slide":"orders","kind":"scope","terms":["eligible group","orders"]},
    {"slide":"orders","kind":"period","series":"Orders","points":[0,1],
     "periods":[["2025-01","2025-01"],["2025-02","2025-02"]],
     "relative":true,"display":"-20%","phrase":"a -20% change"}
  ]
}
```

- change uses two observed series indices and returns a difference. Relative change uses a positive base and returns percent units. Mark projected comparisons with projected set to true. Use period or yoy for two inclusive monthly windows. Both require equal duration. The former disallows overlapping windows. The latter requires a twelve-month shift. Optional period_months must be consecutive, including missing months. Its endpoints are checked against the declared comparison.
- rate uses count and eligible to return a percentage. bridge takes opening, signed flows and basis set to additive. These use supplied inputs. threshold takes actual, minimum and a boolean met. It tests the unrounded comparison. scope checks required title terms. None independently reads an Excel file or determines whether a claim is causally justified.
- Numerical checks other than threshold use a signed display string with decimal point, no grouping. Rounding follows the displayed precision. Include phrase when the same number recurs. Without it, another identical number in the title, chart heading, commentary, note or ask can satisfy the presence check. Do not treat presence as proof of interpretation.

## B. Design for the reading task

Use `line_chart` for one focal path. Pick the decisive observations with `label_points` in each series. Set `end_labels` to control automatic latest and last-actual labels. Use `show_scale` and `gridlines` independently. The new options show the scale and omit gridlines by default. With `direct_labels` enabled, every point gets a label and the scale defaults to hidden. Keep a readable scale or add a table if the reader needs other values. Existing complete lines without new fields retain their original styling.

- All indices count from zero. For new charts use `first_forecast`, the first projected observation. Keep an existing `forecast_from` as the last actual index shared by both segments. For Jan–Apr with April projected, use `first_forecast: 3` or keep the legacy `forecast_from: 2`. Supply only one. Legacy indices must be interior points. Use `first_forecast: 1` when the second observation is projected. Omit both for actuals only.
- The preceding actual anchors the forecast segment when adjacent. Adaptive charts use muted solid projections. The other new views mark projected dates with (F) and use dashed forecast lines where applicable. Legacy forecasts retain their shaded region.
- Use JSON null for a missing observation and zero for observed zero. Include a period for every expected interval. A series with no data, mismatched lengths, nonfinite values, a clipped scale or a split with no available actual or projection is rejected. Distinguish pre-launch, unavailable, and not yet observed in the note where applicable.
- events is a slide-level list of objects with series, index and text. Use a short supplied explanation. The native point label and marker anchor the note to a real value. Ensure the annotation does not collide or imply an unsupported cause. A literal label will not recompute on a workbook edit. Regenerate the spec after revisions.
- line_panels draws two to six native charts with one shared scale and up to twelve periods. Use only for the same measure, units, periods and question. This is a narrow exception to the base playbook’s split rule. Use time_matrix for arbitrary exact lookup. This editable PowerPoint table accepts up to ten series and thirteen periods. Use row_label and focus_columns for the key columns. It does not link to a workbook. Split long labels and large matrices.
- Read each view without colour. Check the title, class identity, missing date, last actual, forecast, target and local exception at delivery size. Verify an unexpected middle value and the direction of the trend. Check the exported file after edits. A native chart can still have stale authored labels.

```
python scripts/build_deck.py examples/charts/visuals.json --out out/views.pptx
python scripts/audit_deck.py out/views.pptx
```

This fixture is a set of independent exhibits. Its last two pages intentionally answer the same regional question with alternative views. It is not a narrative submitted for approval.

### Adaptive chart sizing

Use these slide fields for a new `line_chart`, `waterfall` or `chart_table` with bars only. The [six examples](../examples/charts/adaptive.json) pair each exhibit with its full-width version. Build them from the repository root with `python scripts/build_deck.py examples/charts/adaptive.json --out out/adaptive.pptx`.

- Choose `"chart_layout": "full_width"` for an exhibit that stands on its own, a dense history or a comparison that needs label space. A short `note` can sit below it.
- Choose `"chart_layout": "commentary"` for an explanation the reader cannot get from the marks alone. Put the evidence on the left. Give each idea a short heading and one or two sentences on the right. Lead with what explains the result, then the constraint or action. Avoid repeating the chart as a list of values. A `commentary` list by itself selects this layout.
- Omit both fields to keep the previous layout. Use that path for a waterfall with a bracket or axis break, bars with a table, reference, tracks or callouts, and other slide types. The adaptive builder rejects incompatible combinations.

Example fields to add to a line chart with the corresponding data

```json
{
  "chart_layout": "commentary",
  "chart_heading": "Share of requests resolved within one day",
  "chart_subheading": "Pine in blue, four other teams in gray",
  "commentary": [
    {"heading": "July drove the gain", "body": "Pine gained 18 points in July and five in August."},
    {"heading": "Cedar still led", "body": "Cedar ended August at 93%, two points ahead of Pine."}
  ]
}
```

On a 960 by 540 pt slide, each side margin is 44 pt. The full exhibit gets 872 pt. After a 32 pt gutter, the split gives 588 pt to the chart and 252 pt to the text. The split applies to the chart frame, including axis labels. The vertical space depends on the title, lead, exhibit captions, notes and source. The builder caps height by available width and data density and centers the plot in the remaining space. Keep scales and observations fixed across layouts. Live reveals reserve the tallest headline and note together. Use an exact widescreen template for these layouts.

Use one to three heading/body pairs. Commentary is set at 20 pt and steps down to 18 pt when it would overflow; headings are bold at the same size. These slides use four text sizes: 12.5, 18, 20 and 24 pt. Shorten or separate overflowing material. Keep the chart readable at presentation size, including label clearance above peaks and below troughs. Show assigned values on the marks, leave gaps for missing observations and identify projected periods with (F). Omit decorative footer rules and dotted connectors. A zero baseline can carry meaning on a signed bridge. Signed bridges use editable shapes so the crossing remains visible. Use native bars only with standard number formatting. Render and inspect at the intended viewing size, especially when fonts are substituted or labels are long.

## C. Plan a sequence and test the handoff

For a complex recommendation, write the decision, alternative, governing condition and likely objection. Draft a decision-first order and a second order that explains the change before the recommendation. Choose the shorter order that preserves the mechanism. Remove one step and ask what inference disappears. Compare the planned request against the actual closing verb. For a changed forecast, preserve the old baseline, revised envelope and conditional scenario. Do not label a scenario range as a confidence interval without evidence.

For a recurring lookup report, purpose set to monitor allows a neutral ending in the JSON critic only if there is no decision block, ask, decision_ask or action list. Preserve escalation details. The PPTX auditor remains unchanged. Simple requests can skip the storyboard.

```
python scripts/storyboard.py examples/charts/rollout.json --out out/story
python scripts/audit_deck.py out/story/Live.pptx
python scripts/audit_deck.py out/story/Read.pptx
```

Follow examples/charts/rollout.json for the complete schema. Give every slide a stable ID. Provide the audience, question, decision, alternative, objection, mechanism, conditions and questions with expected answers. Provide one step per ID with its purpose and transition. The mechanism must appear in body copy and the decision and conditions must reach the close. These are phrase checks. Review their meaning.

An optional reveals sequence works on one native line series. Declare the full label_points set, supply a standalone handout note and add at least two frames. Each frame adds new point indices, a title, a visible note and a presenter inference. Keep original values, category positions, axes and definitions. The full line is visible throughout. The reveal adds evidence labels, not partial data or PowerPoint animations. Use separate explicit slides when the model itself changes. The last frame inherits the original ID. Earlier IDs add --1, --2 and so on. Check claims separately on the final frame and handout. Existing section reference text on mapped summary items is renumbered separately for live and read versions. Check the long-deck critic after expansion.

The compiler writes editable PowerPoints, JSON variants, critic reports, presenter rehearsal notes, a standalone reader form and a separate answer key. The visual auditor can still flag intentional pacing. Never disable repeated-slide checks globally.

Show a reviewer only the assigned version and Reader.html. Keep Scoring-key.json private until they respond. The form downloads answers locally and does not transmit them. Verify the downloaded file. Score the decision, condition, reasoning and unexpected lookup independently of aesthetics. Record interruptions, unfamiliar vocabulary and misunderstood evidence. For actual speed comparisons use a separately randomized study. A successful form test is not human evidence.
