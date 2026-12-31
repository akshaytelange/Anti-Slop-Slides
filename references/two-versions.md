# Two versions of every deck: the pre-read and the presentation

A deck that is sent as an attachment is read alone, at the reader's own pace. A deck that is shown in a room is looked at for a few seconds while someone talks. One file cannot do both jobs: a slide full enough to read alone is too full to present, and a slide light enough to present does not explain itself.

So every brief gets **both**, from one spec. The presentation is the pre-read slide itself, the same picture with the same content, set in larger type. A pre-read that is good to look at stays good on a screen; replacing its pictures with rows of large text loses the organisation chart, the process and the table that made it worth showing.

| | Pre-read (`-pre-read.pptx`) | Presentation (`-presentation.pptx`) |
|---|---|---|
| Used when | Sent before a meeting or as an attachment; nobody explains it | Shown on a screen while the presenter talks |
| Layout | The layout chosen for the slide | **The same layout**, with the same structure and content |
| Type sizes | 10, 12.5, 15, 24 | 12, 14, 18, 24 |
| Smallest text | 12.5 pt body, 10 pt source and small labels | 14 pt body, 12 pt source and small labels |
| Title | Starts 28 px from the top on every slide, 24 pt | The same position and size |
| Words | Full | The same, unless a `"present"` block gives shorter ones |
| Slide count | One slide per point of the story | The same, unless a slide is split or simplified |
| Speaker notes | None | Everything the pre-read slide says |

14 pt is the smallest body size that still reads on a projected slide and keeps a full pre-read slide whole. Text that does not fit at the larger size steps down toward its pre-read size, never below it, and the build reports any text that still does not fit.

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

Write every slide in full, as for a reader with no presenter. That is enough: the presentation is built from the same slides.

Where one slide reads slowly in a room, trim words before dropping an item. Give the slide a `"present"` block with shorter wording for the fields that need it:

```json
{"layout": "chevron_flow",
 "title": "A supplier now moves from form to first order in five steps",
 "steps": [{"name": "Submit form", "details": ["Supplier fills one online form", "Uploads all documents once"]}, "..."],
 "present": {"steps": [{"name": "Submit form", "details": ["One online form", "Documents uploaded once"]}, "..."]}}
```

- A field in `"present"` **replaces** the same field of the pre-read slide. Give a list whole. The layout stays the same and holds as much as in the pre-read.
- The words replaced go to the speaker notes.

## 3. The simpler screen version, only when a slide is too dense

Some slides are too dense to follow in a room even in larger type. For those there is a simpler screen version. It is used only when:

- the slide's body has more than 150 words (`DENSE_WORDS` in `layouts/modes.py`); the build and `check` then print a line that names the slide and says it was simplified;
- the slide asks for it: `"present": {"simple": true}`;
- the slide's `"present"` block names a `"layout"`, or is a list of blocks (one dense slide split into several);
- the whole deck asks for it: `"presentation": "simple"` at the top of the spec.

To keep a dense slide as it is, set `"present": {"simple": false}`.

The simpler version of these layouts is a composition of its own, from `layouts/library_present.py` (family "Presentation" in the catalog). Each can also be chosen directly.

| Pre-read layout | Simpler screen layout | What is shown | What is spoken (in the notes) |
|---|---|---|---|
| `one_page_case` | `from_to` | The headline figure, from and to, with one line on each state | How it was done, what changed, what is open |
| `big_number` | `stage_number` | The figure across the slide, what it measures, up to three inputs | The notes under each line of working |
| `chevron_flow`, `roadmap` | `stage_steps` | The steps with their arrows, one figure or phrase each, a second line and dates | The third detail, the exception row, the milestones |
| `numbered_takeaways`, `text_points`, `three_pillars`, `scr_summary`, `kpi_dashboard`, `option_cards` | `stage_points` | Two to four large lines, an optional figure each | The reasoning under each point |
| `next_steps` | `stage_statement` | Only the decision, as one sentence | The action list with owners and dates |
| `quote_evidence` | `stage_quote` | The quote, large, with one figure beside it | The other evidence |

A list longer than the simpler layout holds becomes two slides titled "(1 of 2)" and "(2 of 2)". A process split this way shows the whole row of its steps, small, above the steps on the slide.

For every other layout the simpler version is the same picture with the lead and the note removed, lists cut to a shorter limit (first items kept) and long text cut to its first sentence. `python3 layouts/build_layouts.py limits <layout>` prints, for each field, what the slide holds and what the simpler version holds; `layouts/CATALOG.md` has the same in its "Simpler screen version" column. `check` names any wording in a `"present"` block that the simpler version does not draw.

In both cases the source line is never shortened, the mark for assumed figures stays on the slide, and the speaker notes hold the full pre-read content.

## 4. Same story, same numbers

- Both decks tell the story in the same order with the same titles. The presentation may have more slides, because a split slide repeats its title.
- A projected slide may say **less** than the pre-read slide, never something else. `check` and `both` report any number that appears on a projected slide and not on its pre-read slide.
- Shorten by removing words, not facts: "Supplier fills one online form" becomes "One online form". Keep every number that proves the title.
- Sources stay on both. Placeholders stay marked on both.

## 5. Writing for the screen

- Keep the picture. An organisation chart, a process with its details, a chart with its insights and an action table all stay on screen.
- Trim words before dropping an item: "Supplier fills one online form" becomes "One online form". Keep every number that proves the title.
- Split a slide (a list of `"present"` blocks) before simplifying it.
- **A figure keeps its unit.** Large figures are set at the largest of 96, 72, 48 or 36 pt at which the whole figure fits on one line. Never shorten a figure or move its unit to the label to make it bigger.
- **Nothing leaves the screen unnoticed.** When a slide is simplified, or a list holds more than the simpler slide can show, the build and `check` print a line naming the slide and what is only in the speaker notes.
- **Chart slides** (`"type"` slides from `build_deck.py`) are kept whole and scaled to the projected sizes. In a deck with `"presentation": "simple"` they lose `lead`, `footnote` and `commentary`, and an executive summary becomes its claims alone (`stage_points`).

## 6. Colour and titles are the same in both

- **Titles start at the same place on every slide**, 28 px from the top, in both versions. A long title grows downward. Prefer a title that fits on one line (about 75 characters at 24 pt).
- **The accent goes only on the element the title is about.** No layout adds an accent of its own: not the last step, not the last milestone, not a team in an organisation chart. Set `"highlight"` (or `key_effect` / `key_cause` on a `cause_chain`) to choose the element; without it, an element is accented only when the title names exactly one. When the title is about the whole set, nothing is accented.
- `check` names each accented element and warns when the title does not point to it, or when two elements on one slide carry the accent.

## 7. Check both

Run on each file: `scripts/audit_deck.py`, then `scripts/design_review.py --strict`, then look at the rendered pictures ([design-review.md](design-review.md)). The design review's word count note (about 130 words) is advice; a slide above 150 words is simplified on screen unless it says otherwise.

## 8. Limits today

- `check` builds both versions before it answers, so it also reports what only shows when a slide is drawn: a lower part left empty, text that may not fit.
- The presentation shows every word of the pre-read slide. Cutting words by rule while keeping the picture, and splitting a dense picture into steps of the same picture, are not built yet; today the author trims with a `"present"` block.
- A slide over 150 words still falls back to the simpler layout, which for text layouts is rows of large lines (`stage_points`).
- Chart slides from `build_deck.py` are scaled after they are drawn; look at their render for labels that now touch.
- Nothing here has been opened in real PowerPoint yet; renders are from LibreOffice.

## 9. Where this comes from

- Storytelling with Data, "pre-reads and presentations are not the same": sparse slides and one idea at a time when presenting; a detailed, self-explaining document with takeaway headings and full sentences when read alone. https://www.storytellingwithdata.com/blog/pre-reads-and-presentations-are-not-the-same
- Duarte on slides and Slidedocs: projected slides are visual with little text and need a presenter; a document read alone carries the text; build the visual deck and keep the detail in the notes. https://www.duarte.com/?p=41191
- Projected type sizes: common guidance for a room is body text of 18 pt or more. This skill uses 14 pt so that a full pre-read slide stays whole on screen; trim the words where the room is large. https://www.beautiful.ai/blog/what-font-size-is-best-for-presentations
