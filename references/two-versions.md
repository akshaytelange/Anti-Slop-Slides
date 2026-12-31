# Two versions of every deck: the pre-read and the presentation

A deck that is sent as an attachment is read alone, at the reader's own pace. A deck that is shown in a room is looked at for a few seconds while someone talks. One file cannot do both jobs: a slide full enough to read alone is too full to present, and a slide light enough to present does not explain itself.

So every brief gets **both**, from one spec:

| | Pre-read (`-pre-read.pptx`) | Presentation (`-presentation.pptx`) |
|---|---|---|
| Used when | Sent before a meeting or as an attachment; nobody explains it | Shown on a screen while the presenter talks |
| Must | Stand alone: every slide is understood without a speaker | Be taken in at a glance: the audience listens, the slide supports |
| Text | Full sentences, the lead under the title, every detail and caveat | Short phrases; the lead and the secondary text are spoken, not shown |
| Smallest text | 12.5 pt body, 10 pt source line | 18 pt body, 14 pt source line |
| Type sizes | 10, 12.5, 15, 24 | 14, 18, 20, 28 |
| Items | Up to the layout's full capacity | About three quarters of the items, fewer sub-points |
| Layout | The reading layout: several zones, the reasoning written out | Its own composition: one idea that fills the slide (section 3) |
| Slide count | One slide per point of the story | May be higher: a long list is split in two |
| Speaker notes | None | Everything the pre-read slide says, so nothing is lost |

The user decides which one to use. Deliver both files and say which is which.

## 1. Build both

```bash
python3 layouts/build_layouts.py both spec.json out/deck.pptx
# writes out/deck-pre-read.pptx and out/deck-presentation.pptx
python3 layouts/build_layouts.py check spec.json        # checks both versions
python3 layouts/build_layouts.py build spec.json deck.pptx --mode present   # one version only
```

`examples/two_versions_spec.json` is a worked seven-slide deck with one chart slide.

## 2. Write the spec once, for the pre-read

Write every slide in full, as for a reader with no presenter. Then give a slide a `"present"` block wherever the projected slide needs different words:

```json
{"layout": "chevron_flow",
 "title": "A supplier now moves from form to first order in five steps",
 "lead": "One owner follows the case from start to finish.",
 "steps": [{"name": "Submit form", "details": ["Supplier fills one online form", "Uploads all documents once"]}, "..."],
 "present": {"steps": [{"name": "Submit form", "details": ["One online form"]}, "..."]}}
```

- A field in `"present"` **replaces** the same field of the pre-read slide. Give a list whole.
- `"present"` may name a `"layout"` to choose the composition for the screen yourself (section 3).
- `"present"` may be a **list of blocks** to split one dense reading slide into several projected slides.
- Without a `"present"` block the projected slide is derived by rule (section 3). `check` says where the rule was not enough.

## 3. The presentation has its own layouts

A projected slide is not the reading slide with bigger type. Where the reading layout has several zones, the presentation uses a different composition that shows one idea and fills the slide. These six are in `layouts/library_present.py` (family "Presentation" in the catalog) and can also be chosen directly.

| Pre-read layout | Presentation layout | What is shown | What is spoken (in the notes) |
|---|---|---|---|
| `one_page_case` | `from_to` | The headline figure, from and to, at 96 pt, with one line on each state | How it was done, what changed, what is open |
| `big_number` | `stage_number` | The figure across the slide, what it measures, up to three inputs | The notes under each line of working |
| `chevron_flow`, `roadmap` | `stage_steps` | The steps at full height, one figure or phrase each | The details of each step, the exception row, the milestones |
| `numbered_takeaways`, `text_points`, `three_pillars`, `scr_summary`, `kpi_dashboard`, `option_cards` | `stage_points` | Two to four large lines, an optional figure each, one marked | The reasoning under each point |
| `next_steps` | `stage_statement` | Only the decision, as one sentence | The action list with owners and dates |
| `quote_evidence` | `stage_quote` | The quote, large, with one figure beside it | The other evidence |

A list longer than the presentation layout holds becomes two slides (five takeaways become three and two; six steps become three and three). The title is kept and says which part it is, "(1 of 2)" and "(2 of 2)". A process split this way also shows the whole row of its steps, small, above the steps on the slide, so the room sees where it is.

A process keeps its shape on screen. `chevron_flow` and `roadmap` become `stage_steps`: the arrows, and under each step its figure or first line large, its second line, and its dates. A funnel stays a funnel and an organisation chart stays a chart, with each report as one card that holds its teams.

**What a screen composition does not draw.** A `"present"` block may only use fields the screen draws. `check` names any wording in it that is not drawn. Run `build_layouts.py limits <layout>` to see the list for one layout:

| Pre-read layout | Drawn on screen | Spoken only (speaker notes) |
|---|---|---|
| `chevron_flow` | name, number and number_label, first and second detail | branch row, third detail |
| `roadmap` | name, dates, first and second item | milestones, third item |
| `numbered_takeaways` | headline, number, number_label | detail |
| `three_pillars` | head, proof, proof_label; text when every one is 64 characters or fewer | items |
| `kpi_dashboard` | tile label, value, delta | both panels |
| `option_cards` | name, verdict, which one is chosen | summary, points |
| `next_steps` | ask_label, ask, ask_detail | the action list |
| `quote_evidence` | quote, attribution, first evidence | other evidence |
| `scr_summary` | label, headline | points |
| `big_number` | number, number_label, result label, three working rows | context, notes |

All other layouts (charts, comparisons, trees, matrices) already are one picture. Their presentation version is the same picture with larger type and less text, by this rule:

1. The **title stays**. Both decks make the same claim. (Titles over 90 characters need a shorter one in the `"present"` block.)
2. The **lead and the note are removed** from the slide and go to the speaker notes.
3. **Lists are cut** to the projected limit, keeping the first items. Put the most important items first. One exception: beside a chart (`chart_callout`) the screen keeps the insight that carries the title's figure, wherever it was written.
4. **Secondary text is removed** where the presenter would say it anyway.
5. **Long text keeps its first sentence.** Text is never cut in the middle of a sentence. If one sentence is still too long, `check` asks for shorter wording.
6. **Chart slides** (`"type"` slides from `build_deck.py`) keep the exhibit, lose `lead`, `footnote` and `commentary`, and get projected text sizes.
7. **Speaker notes** hold the full pre-read content of the slide: lead, every block under its heading, source.
8. **The source line is never shortened**, and the mark for assumed figures stays on the slide in both versions.

To keep the reading layout on screen for one slide, name it: `"present": {"layout": "big_number"}`. To choose another composition, name that one and give its fields.

The mapping is `STAGE` and the projected limits are `PRESENT`, both in `layouts/modes.py`.

## 4. Same story, same numbers

- Both decks tell the story in the same order with the same titles. The presentation may have more slides, because a split slide repeats its title.
- A projected slide may say **less** than the pre-read slide, never something else. `check` and `both` report any number that appears on a projected slide and not on its pre-read slide.
- Shorten by removing words, not facts: "Supplier fills one online form" becomes "One online form". Keep every number that proves the title.
- Sources stay on both. Placeholders stay marked on both.

## 5. Writing for the screen

- One idea a slide, readable in about five seconds. If the audience has to read, they stop listening.
- A phrase, not a sentence: 3 to 8 words per item.
- At most 3 or 4 items in a group. More than that belongs in the pre-read.
- Show the number, say the explanation.
- If a projected slide still looks full after the rule, split it with a list of `"present"` blocks.
- **The executive summary has its own screen version.** A `type: exec_summary` slide is written to be read: question, claim, evidence and figure on every row. On screen it becomes the claims alone, large, each with its figure (`stage_points`); more than four rows make two slides, and the questions, the evidence and the ask go to the speaker notes. Give the slide a `"present"` block to choose the wording yourself, or name a library layout in it (`"present": {"layout": "stage_statement", "statement": "..."}`).
- **A figure keeps its unit.** Large figures are set at the largest of 96, 72, 48 or 36 pt at which the whole figure fits on one line: "£2.57m", "₹29.5 lakh", "₹1,20,000". Never shorten a figure or move its unit to the label to make it bigger.
- **Nothing leaves the screen unnoticed.** When a list holds more than the presentation slide can show, rows that stand on their own (comparison rows, risks, quotes, team members) continue on a second slide with the same title. Where a list cannot be split (a heat table, a chart's categories), the build and `check` print a line naming the slide, the list and how many items are only in the speaker notes; `check` exits 1 until you split the slide or choose what the screen shows in a `"present"` block. Commentary beside an exhibit (extra insights, evidence) is spoken and kept in the notes by rule, without a message.

## 6. Check both

Run on each file: `scripts/audit_deck.py`, then `scripts/design_review.py --strict`, then look at the rendered pictures ([design-review.md](design-review.md)). The design review's word count note (about 130 words) is a limit for the presentation; a pre-read text slide may go above it.

## 7. Limits today

- `check` builds both versions before it answers, so it also reports what only shows when a slide is drawn: a lower part left empty, text that may not fit.
- Twelve pre-read layouts have a presentation composition of their own. The others reuse their geometry with larger type and less content, and a few of those leave open space under the content.
- Chart slides from `build_deck.py` are scaled after they are drawn; look at their render for labels that now touch.
- Nothing here has been opened in real PowerPoint yet; renders are from LibreOffice.

## 8. Where this comes from

- Storytelling with Data, "pre-reads and presentations are not the same": sparse slides and one idea at a time when presenting; a detailed, self-explaining document with takeaway headings and full sentences when read alone. https://www.storytellingwithdata.com/blog/pre-reads-and-presentations-are-not-the-same
- Duarte on slides and Slidedocs: projected slides are visual with little text and need a presenter; a document read alone carries the text; build the visual deck and keep the detail in the notes. https://www.duarte.com/?p=41191
- Projected type sizes: body text of 18 pt or more and chart labels of 16 pt or more are common guidance for a room. https://www.beautiful.ai/blog/what-font-size-is-best-for-presentations
