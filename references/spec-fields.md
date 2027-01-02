# JSON spec fields: optional additions

`scripts/build_deck.py` reads a JSON spec: deck-level keys plus a `slides` list, where each slide has a `type`. This page lists the **optional** fields that page furniture, exhibit craft and the new layouts use. Every field can be left out, and a spec without them builds as before. Worked examples: `examples/*.json` and `review/batch4/specs/*.json`.

## Adaptive chart layouts

For `line_chart`, `waterfall` and bar-only `chart_table`, set slide-level `chart_layout` to `full_width` or `commentary`. The latter requires a `commentary` list of one to three objects with nonempty `heading` and `body` strings. The list also selects the split automatically. Both modes accept `chart_heading` and `chart_subheading`. Omit layout and commentary for legacy behavior. See [sizing and limits](chart-design.md#adaptive-chart-sizing) and [matched examples](../examples/charts/adaptive.json).

### Time series and evidence

Use [the chart guide](chart-design.md) for `line_chart`, `line_panels`, `time_matrix`, optional deck-level `evidence_checks` and the `storyboard` workflow. Keep `forecast_from` as the last actual index in existing specs. For new specs, supply `first_forecast` as the first projected index. Use zero-based indices and only one cutoff. Use `null` for missing observations and zero for measured zero.

## Structure of the argument (deck level)

Set `"structure"` at the top of the spec once the structure is chosen in Deck Loop step 3 ([brief-and-structure.md](brief-and-structure.md)). `critic_storyline.py` prints it and adjusts two checks. Leave it out and the deck is read as answer first.

| Value | What the critic does |
|---|---|
| `answer_first` | Expects the summary straight after the cover (the default) |
| `story_arc` | Does not ask for the summary on slide 2; still requires the closing ask, owners and dates |
| `exception_report` | Same checks as answer first, and reports `No overall status` unless a title states the status (on track, at risk, delayed, red, amber, green) or a `[DATA NEEDED: overall status]` placeholder marks it |
| `reference`, `teaching` | Does not ask for an opening summary; allows a close without an ask, but only when the deck holds no decision block, ask or action list (the same guard as `"purpose": "monitor"`) |

Any other value is reported as `Unknown structure`.

## Optional decision review

Add this object under the deck key `decision`. The agent reads the supplied files and enters the inputs. The JSON critic recomputes the metric from these values. It cannot verify transcription or decide which definition is correct. No fields here draw slides or change the visual audit.

```json
{
  "recommendation": "Defer automation",
  "metric": {
    "name": "Base NPV", "op": "npv", "value": -6.12,
    "inputs": {"rate": 0.10, "cash_flows": [-690, 275, 275, 275]}
  },
  "test": {"op": ">", "value": 0},
  "alternative": "Approve now",
  "breakpoint": "Gross savings above 352.46",
  "conditions": ["unless migration costs fall"],
  "owners": ["Finance"],
  "dates": ["3 May"]
}
```

- Use signed cash flows beginning at time zero and a per-period decimal discount rate. For `sum`, use `{"values":[350,-75]}`. For `ratio`, use `{"numerator":80,"denominator":100}` with value `0.8`. Use the same units throughout. The test compares the unrounded result with a numeric value using `>`, `>=`, `<`, `<=` or `==`. Test failure precludes an unconditional “approve”.
- Use the exact name followed by the amount, e.g. “Base NPV of -6.12” or “Active 80%”. The critic compares direct claims in titles, summary items and the ask. For a fact or table row, use the exact label and a single amount in the value field or second cell. Values round to displayed precision.
- Clearly qualify other scenarios, e.g. “Build only” or “Under stress”. Use separate clauses or rows for each case. The critic recognizes common English qualifiers and skips scenario comparisons, general body text, bars and hero values. Keep the alternative and breakpoint as short phrases used verbatim on slides. List applicable exceptions in `conditions`.
- Record confirmed owners and timing in `owners` and `dates` here or in deck-level `inputs`. The critic checks structured owner, date and due fields, owner columns, explicit “Owner:” labels and common calendar dates in text. It cannot infer arbitrary names or relative dates from prose. Use `[DATA NEEDED]` for missing inputs and resolve them before relying on a test.
- Even without a decision block, the JSON critic checks each action for an owner and due date and compares slide content for repetition. Every gap is listed. Missing owners cost 15 points per affected slide and missing deadlines cost another 15, with a combined maximum of 30 points across the deck. Raw PowerPoints retain the existing title and closing checks.

## Long decks (12 or more slides)

Use the existing `exec_summary.items` fields. Match each item's `section` to a contiguous group of evidence slides using the same `section`. The headline and detail are visible. For example, this entry maps the question to pages 3 through 6.

```json
{
  "section": "Capacity",
  "headline": "Can the team staff the launch?",
  "detail": "Six crews cover region A (pp. 3–6)"
}
```

Use one entry per evidence section between the summary and the closing slide. Count from the cover as page 1. Use `p. 7` for a single page. State the answer in a title within the range, using the same short phrase. Confirm manually that the evidence answers the question. The critic checks the words and positions.

Repeat `decision.recommendation` and each phrase in `decision.conditions` in the final title or ask. Without that block, put the decision in the summary's `ask` (otherwise the summary title is used). Carry through any “unless” clause in that ask. Keep the metric and supporting figures separate from the decision phrase when using the block.

## Deck-wide look

| Field | Where | Effect |
|---|---|---|
| `logo` | deck | `"logo.png"`, or `{"file": "logo.png", "height": 40}` (24 to 56 px). A PNG or JPEG named by a path from the spec's folder. Drawn at the top right of every slide that has a title (not the cover, a section divider, the thank-you slide or the appendix divider), in one box; the title's box ends 24 px before it. Keep the file in the user's own folder, not in the skill's. |
| `source_lines` | deck | `false` leaves the "Source: ..." text off every slide. Notes and the mark for assumed figures still print. Ask the user for each deck; the default is to show them. Audit such a deck with `--allow no_sources`. |
| `backup` | slide | `true` marks a backup slide. The first backup slide needs an `appendix_divider` before it. Slides after a `thank_you` slide count as backup without the mark. |

## Page furniture (any slide type except `cover`)

| Field | Where | What it does |
|---|---|---|
| `sections` | deck | List of section names. With a slide `section`, draws a right-aligned tracker in the top margin with the current section in bold. |
| `section` | slide | Which entry of `sections` this slide belongs to. |
| `sticker` | deck or slide | Short status label such as `"Preliminary"` or `"Hypothesis"`, outlined, never filled, next to the tracker. A slide value overrides the deck value. A `"Hypothesis"` sticker tells the critic the deck is a hypothesis deck. |
| `hypothesis` | deck | `true` marks a hypothesis deck: the critic does not ask its titles for numbers. |
| `claim_basis` | slide | `[{"claim": "None", "basis": "ap_pilot.csv, error column"}]`: where a claim made in words comes from. The critic lists absences, absolutes, rankings and ratings that have no basis. The list costs no points until a slide uses `claim_basis`; then each slide with an open claim does. A basis that is a judgement or an estimate must also be labelled as one on the slide. |
| `lead` | slide | One sentence (15 pt) under the title rule. The exhibit moves down to make room. |
| `footnote` | slide | One 10 pt line above the source line. |

The tracker and sticker sit in the top margin, outside the title band. The auditor does not count them as eyebrows.

## Charts

| Field | Layout | What it does |
|---|---|---|
| `sort` | `chart_table`, `dual_ranked` sides | Bars are sorted largest first by default ("Other" rows stay last). `false` keeps the spec order (use it for time or another natural order). |
| `callouts` | `chart_table`, `dual_ranked` (`left` / `right`) | `[{"target": "North", "text": "..."}]`: a thin leader and one line of accent text after that bar's value. |
| `ref_line` | `chart_table`, `dual_ranked` sides | `{"value": 5, "label": "5% target"}`: a vertical reference line. |
| bar `sublabel` | `chart_table` | A muted second line under the bar label, e.g. `"$250k build, 1.3-yr payback"`. Use it for the one or two facts a reader needs to compare the options, instead of a table that repeats the bars. |
| `bracket` | `chart_table` | `{"from": "A + cleanup", "to": "A alone", "label": "+$83k\nfrom cleanup"}`: draws the gap between two bars with an accent bracket. Use it when the title quotes that gap. The first label line is bold. |
| `takeaways` | `chart_table` (no table) | One to three `{"heading", "body"}` blocks in a right-hand column beside the chart (about one third of the width). Use them for the "so what" of the exhibit. Not with `table_*` fields. Distinct from `commentary`, which switches the slide to the adaptive layout. |
| `prefix`, `suffix`, `decimals` | `waterfall` | One number format for every label, matching the title (e.g. `"$"`, `"M"`, `1`). |
| `bracket` | `waterfall` | `true`, or `{"label": "..."}`: a bracket from the start level to the end bar, labelled with the change and its share. |
| `highlight` | `waterfall` | The step the title names (one label, or a list). Only that step takes the accent. Without it, the largest step does. |
| `marks` | `line_chart` | Up to 3 `{"x", "label"}` points the reader must find, such as a breakpoint: `{"x": "26.2%", "label": "Break-even at 26%"}`. `x` is a category, or a number between two numeric categories. The dot sits on the highlighted line (or on `series`), at the value read off that line, with a drop line to the axis. Between categories the value assumes a straight line, so mark a computed breakpoint only where the relation is linear. |
| `axis_from` | `waterfall` | Starts the value axis above zero. Adds break marks and the note "Value axis starts at X, not zero." The builder raises an error if a lever bar would be cut. |
| `highlight_quadrant` | `matrix_2x2` | `top_left`, `top_right`, `bottom_left` or `bottom_right` (default `top_right`): the only quadrant label in the accent. |

## Timelines

| Field | What it does |
|---|---|
| step `start`, `end` | When every step has numeric `start` and `end` (inclusive units, e.g. months 1 to 3), the timeline is drawn to scale as a Gantt chart. |
| `unit_label` | Axis prefix for the Gantt chart, default `"M"`. |
| `axis_labels` | One label per unit, e.g. `["Jul", "Aug", "Sep"]`. |
| `milestones` | `[{"at": 3, "label": "Go-live"}]`: dashed markers at the end of unit `at`. |
| step `trigger` | For undated steps: a "Starts when" line under each step (label set by `trigger_label`). Say what has to happen before the step starts. |

## Summary, hero and closing slides

| Field | Layout | What it does |
|---|---|---|
| `ask` | `exec_summary` | The ask, in its own decision zone at the foot under an ink rule and a "Decision needed" label (`ask_label` changes the label). `ask_detail` adds one muted line under it, e.g. the next steps. |
| item `question` | `exec_summary` | The reader's question the row answers, shown in a left column ("Why not the business cases?"). Give every row one, or none; end each with "?". Without questions the rows are numbered. |
| item `number`, `number_label` | `exec_summary` | The one figure that proves the row, pulled out on the right with a short label. The critic checks that the row's `headline` or `detail` states it. `highlight` (row index) puts one number in the accent. |
| `layout: "pillars"` | `exec_summary` | Three columns instead of rows, each with a `question` label, a `headline` claim and up to 2 `points`. Exactly three items. Use it when the reasons are parallel and short; the ledger holds more evidence. |
| `metric_bar` | `hero_metric` | `{"heading": "Budget, $M", "parts": [{"label": "Spent", "value": 2.9, "value_label": "$2.9M"}, ...], "highlight": "Left"}`: a 100% bar under the number. Only the highlighted part (a label, or a list of labels) takes the accent. Use it only when the parts are known. |
| `facts` | `decision_ask` | Up to 4 `{"value", "label"}` pairs under "What the decision rests on" (`facts_heading`). With four or more actions the owners move to their own column to make room. If the facts still do not fit, the build stops and says so. |
| `criteria` | `decision_ask` | Up to 3 `{"heading", "text"}` columns under "What the next step must show" (`criteria_heading`). Use them when there is no data to restate, e.g. what a pilot must measure. `facts` win if both are given. |

Without a `metric_bar`, the hero number is centred in the exhibit area.

## New layouts

### `agenda`

```json
{"type": "agenda", "title": "This review answers three questions, ending with one decision",
 "items": [{"heading": "Status", "text": "Against plan and budget", "pages": "Page 3"},
           {"heading": "Ownership"}, {"heading": "Decision"}]}
```

- `items` default to the deck's `sections`. More than 7 is refused.
- `current` (1-based) turns the page into a section divider: that row stays in ink and the others are muted.
- Use it only in decks of 8 or more slides, or in a workshop. The critic flags an agenda in a shorter deck.
- The title is a sentence, never "Agenda".

### `raci`

```json
{"type": "raci", "title": "One person is accountable for each go-live task",
 "roles": ["Programme lead", "IT lead", "Vendor"],
 "rows": [["Fix the failing interfaces", "A", "R", "R"],
          ["Confirm the go-live date", "A/R", "C", "I"]],
 "highlight_row": 0, "note": "..."}
```

- Use 2 to 6 roles and up to 8 activities. Codes are `R`, `A`, `C`, `I`, `A/R` or `""`.
- Every row needs exactly one `A`. The builder refuses a row with no `A`, two `A`s, an unknown code or a missing cell.
- A legend line explains the letters.
- Use only roles the source names. Never invent owners.

### `diagram`

```json
{"type": "diagram", "title": "Vendor record mismatches send 210 of 1,000 pilot invoices to staff",
 "image": "invoice-exceptions.png", "svg": "invoice-exceptions.svg",
 "note": "The check order is illustrative.", "source": "Source: AP pilot file"}
```

- `image` is diagram-design's 2x PNG export; `svg` is the SVG export of the same file. Paths are relative to the spec.
- Draw at the viewBox `build_deck.diagram_viewbox(spec)` gives: 1152×544 full width, 1152×500 with a `note`, 760×544 beside `takeaways`. The builder refuses another shape and names the size to use.
- The builder reads the SVG: `<title>` and `<desc>` become the alt text (or set `alt`), and it refuses labels that would print under 12 pt or a PNG under 150 dpi.
- `takeaways` (1–3 `{heading, body}`) sit in a right-hand column, as in `chart_table`.
- Without `svg` the builder still checks the PNG's shape and resolution, but cannot check label size; give `alt` or the audit flags a picture without alt text.

## Focus fields on chart slides

- `title_accent`: a phrase or list of phrases in the title to write in the accent colour. Without it, the builder colours the name of the highlighted series, bar, row or step when the title contains it as a whole word. `"title_accent": false` keeps the title plain.
- `highlight` on `waterfall`: the step (or list of steps) that takes the accent. Without it the largest step does; `[]` leaves every step gray.
- `focus_side` on `diverging_bar`: `"neg"` (default) or `"pos"`. That side takes steps of the accent; the other side is gray. No second colour is used.
- `line_chart`: a gray series whose `name` appears in the title is labelled at its end with its name and last value.
- `dumbbell`, `grouped_column`, `stacked_column`: the two series names are written on the marks (first row, first pair, last column). There is no legend. With `native_chart: true` a one-line key sits at the top left.

## CSV converter (`scripts/csv_to_spec.py`)

- `--target 5` draws a 5% target line on the rate chart instead of average lines.
- When the CSV holds the numerator and denominator of the rate column (e.g. late orders and orders), the rate note gives the volume-weighted overall rate. The dual slide then shows volume beside the rate, so it does not repeat the count chart.
- Thousands separators and the source's decimals are kept. Labels are plural nouns from the label column ("Other (4 sites)").

## First-draft rules (deck level and slide level)

See [first-draft-rules.md](first-draft-rules.md). `check` fails without them; `build` refuses a deck with no `reader` or no `brief_file`.

| Field | Where | What it holds |
|---|---|---|
| `brief_file` | deck | The brief and every later answer of the person, word for word, as a text file beside the spec. Figures on slides are checked against it. |
| `data_files` | deck | A list of text or CSV files the figures come from (an export, a tracker extract). Figures on the slides are traced to them as to the brief, but their lines are not points the deck has to cover. Keep the brief for what the person asked; put tables here. |
| `unconfirmed` | slide | `[{"fact": "<the slide's own words>", "confirm_with": "<who>"}]`, two at most. A fact the person expects and has not had confirmed: the slide then writes "to be confirmed" beside it (rejected on any slide without this record), and `storyline` lists it for the person. |
| `highlight` | every layout that has one | Any form is accepted: the item's number (from 1; `chart_callout` and `funnel` count from 0), the item's name, or `"highlight": true` on the item. One that points at nothing fails `check`. |
| `unit_name`, row `milestone_at` | `gantt` | `unit_name`: what one step is ("Week"), written beside a numbered scale. `milestone_at`: "start", "middle" or "end" of the step; left out, a milestone on the bar's last step stands at its end. |
| `no_section_slides` | deck | A sentence saying why a long deck with an agenda has no section slides; waives that check. |
| `highlight_reason` | `compare_rows`, `plain_table`, `coverage_marks` | Required with a highlight: a few words drawn on the marked row that say why it is marked. |
| row `state`, `done_until` | `gantt` | `done`, `in_progress`, `planned` or `late` on every row colours the bars by state in shades of the theme colour, with a key. `done_until` is the last finished step of a bar under way. |
| item `done: null`, `late` | `progress_to_total` | A count nobody reported, drawn as "Not reported" (never as zero); `late: true` draws the bar in red. |
| `speaker_notes` | slide | The presenter's own notes, a text or a list of lines. Written into the notes of both versions; never drawn. |
| `no_closing_ask` | deck | The person's words for why the deck ends without an ask (a review that informs). The storyline critic then does not demand a decision, an owner and a date on the last slide. |
| `columns`, item `cells` | `progress_to_total` | Up to two more columns, such as `["Due", "Owner"]`, with each item's `cells` in that order. A due date left out is drawn as "No date set". |
| item `total: null` | `progress_to_total` | An item with no total yet: drawn as "No total set" with no bar. |
| step `state` | `chevron_flow` | `done`, `in_progress`, `planned` or `late`: the arrow takes the shade of that state and the slide gets a key. |
| row `more_bars`, `milestone` list | `gantt` | `more_bars`: `[{"start", "end"}]` for a task that stops and starts again. `milestone` may be a list of step numbers. Up to fourteen rows. |
| `dates_in_notes_ok` | slide | A sentence saying why dates written in the notes of a status slide are not due dates; waives that check. |
| `similar_slides_ok` | deck | A sentence saying why the deck is a run of like-for-like slides; waives the variety check. |
| `reader` | deck | `{"who": "...", "asks": [{"q": "...", "slide": n}, {"q": "...", "open": "why not answered"}], "knows": ["short forms"]}`. At least three questions. |
| `derived` | deck | Figures you worked out: `{"figure": "about 165", "working": "50 / (15 / 50)", "assumes": "...", "asked": "the person's words, for a rate or an average"}`. |
| `governing_thought` | deck | The answer and the ask in one sentence; printed by `storyline`. |
| `layout_sample` | deck | `true` only for a gallery or a sample of layouts with no brief and no reader. |
| `researched` | slide | `true` when the slide's figures come from the outside source in its `source` line. |
| `compares_periods` | slide | Why figures of two periods share one picture (a sentence). |
| `one_measure_ok` | slide | Why some items give a count and a value and others only one. |
| `icon` | each item of `lanes` in `roles_along_flow`, of `reports` in `hub_cadence` | Optional. `person`, `people`, `gear`, `calendar`, `document`, `screen` or `building`; on every item or on none. |
| `meeting`, `agenda` | `roles_along_flow` slide | Optional band at the foot: the one regular meeting (`name`, `sub`) and up to three standing items (`head`, `text`). |
| `reader_asks` | `compare_rows` slide | The question the reader asks of every row. |
