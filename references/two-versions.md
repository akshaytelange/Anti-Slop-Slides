# Two versions of every deck: the pre-read and the presentation

A deck that is sent as an attachment is read alone, at the reader's own pace. A deck that is shown in a room is looked at for a few seconds while someone talks. One file cannot do both jobs: a slide full enough to read alone is too full to present, and a slide light enough to present does not explain itself.

So every brief gets **both**, from one spec. The presentation keeps each slide's picture and cuts the words inside it: an organisation chart stays an organisation chart, a process stays its arrows, a funnel stays a funnel. What changes is the amount of text and its size. A presentation that swaps its pictures for rows of large text loses what made the pre-read worth showing, and one that keeps every word in small type reads like a pre-read again.

| | Pre-read (`-pre-read.pptx`) | Presentation (`-presentation.pptx`) |
|---|---|---|
| Used when | Sent before a meeting or as an attachment; nobody explains it | Shown on a screen while the presenter talks |
| Layout | The layout chosen for the slide | **The same layout** |
| Words | Full: the lead, every detail and caveat | One short phrase a cell; the lead, the note and the detail lines are spoken |
| Type sizes | 10, 12.5, 15, 24 | 14, 18, 20, 28 |
| Title | Starts 28 px from the top on every slide | The same position; 54 characters or fewer, so it stays on one line |
| Slide count | One slide per point of the story | May be higher: a long list or a dense process continues on a slide of the same picture |
| Speaker notes | None | Everything the pre-read slide says, so nothing is lost |

The sizes and the title length are four constants and one number at the top of `layouts/modes.py` (`P_CAPTION`, `P_BODY`, `P_HEAD`, `P_TITLE`, `SCREEN_TITLE_CHARS`).

The user decides which one to use. Deliver both files and say which is which.

## 1. Build both

```bash
python3 layouts/build_layouts.py both spec.json out/deck.pptx
# writes out/deck-pre-read.pptx and out/deck-presentation.pptx
python3 layouts/build_layouts.py check spec.json        # checks both versions
python3 layouts/build_layouts.py build spec.json deck.pptx --mode present   # one version only
```

`examples/two_versions_spec.json` is a worked seven-slide deck with one chart slide.

## 2. Write the spec once, then the screen wording

Write every slide in full, as for a reader with no presenter. Then run `check`. For each slide it applies the screen rule:

1. The **layout stays**.
2. The **lead and the note** leave the slide and go to the speaker notes.
3. **Lists are cut** to the screen limit, keeping the first items. Rows that stand on their own (table rows, risks, steps of a process, phases of a plan) continue on a second slide of the same layout, titled "(1 of 2)" and "(2 of 2)".
4. **Long text keeps its first sentence.** Text is never cut in the middle of a sentence.
5. Where a cell is still too long, `check` names the slide, the field and the room it has. Write the shorter phrase in the slide's `"present"` block:

```json
{"layout": "chevron_flow",
 "title": "A supplier now moves from form to first order in five steps",
 "steps": [{"name": "Submit form", "details": ["Supplier fills one online form", "Uploads all documents once"]}, "..."],
 "present": {"title": "Five steps from form to first order",
             "steps": [{"name": "Submit form", "details": ["One online form", "Documents uploaded once"]}, "..."]}}
```

- A field in `"present"` **replaces** the same field of the pre-read slide. Give a list whole.
- `check` also prints an `advice:` line for every screen title over 54 characters. Give a shorter `"title"` in the `"present"` block; a longer one still builds and wraps downward.
- `python3 layouts/build_layouts.py limits <layout>` prints what each field holds in the pre-read and on screen.

## 3. Dense slides: steps of the same picture, not another picture

- **A dense process** becomes an overview and then one slide for each step worth talking about, two or three at most. `flow_focus` draws both: the arrows with one phrase a step and one closing band, then the same arrows with one step in the accent, a pointer under it and a panel of up to three points and an optional large figure (`"focus": n` and `"panel"`). Put the focus slides in a list of `"present"` blocks.
- **After a dense picture**, give one figure a slide of its own (`big_number` or `stage_number`) and take that figure off the picture slide, so each slide has one point.
- **No look more than a third of the deck**, and not the same look twice in a row except for steps of one picture. `check` reports a deck that leans on one look, in both versions.
- **No mostly empty cards.** A card sized for a paragraph and holding three words looks unfinished. The screen versions of `scr_summary` (three points a column), `option_cards` (three points, or two pros and two cons, a card), `strategy_house` (two points a pillar) and `big_number` (four rows of working) hold most of what the pre-read holds, as short phrases; a line of the pre-read that is too long for the screen stays in the notes, and the lines that fit are kept. Short lists open up into their card. `check` measures the drawn slide and reports boxes that are about half empty, in either version, and the audit reports a slide whose lower part is empty. Give the box more of the brief's content, or use a layout with fewer, larger parts. Never fill it with a line repeated in every box; `check` reports that too.
- **An owner or date still to be named** is written `[DATA NEEDED: owner]` or `[DATA NEEDED]`. `next_steps` sets it small and grey on one line in both versions, so the action keeps its room.

Three other ways to build the presentation, for a deck or for one slide:

| Ask | What it does |
|---|---|
| `"presentation": "same"` on the deck, or `"present": {"simple": false}` on a slide | Keeps the pre-read slide whole, every word, in the larger type. For a pre-read that is already light. A slide over 150 words is too dense for this and takes the simpler layout, with a message. |
| `"present": {"layout": "..."}` on a slide | The author names another layout for the screen and gives its fields. |
| `"presentation": "simple"` on the deck, or `"present": {"simple": true}` on a slide | The stage layouts of `layouts/library_present.py`: `from_to`, `stage_number`, `stage_steps`, `stage_points`, `stage_statement`, `stage_quote`. `stage_points` is rows of large lines; it is a choice, never a fallback. |

In every case the source line is never shortened, the mark for assumed figures stays on the slide, and the speaker notes hold the full pre-read content. `check` names any wording in a `"present"` block that the chosen layout does not draw.

## 4. Same story, same numbers

- Both decks tell the story in the same order with the same titles. The presentation may have more slides, because a split slide repeats its title.
- A projected slide may say **less** than the pre-read slide, never something else. `check` and `both` report any number that appears on a projected slide and not on its pre-read slide.
- Shorten by removing words, not facts: "Supplier fills one online form" becomes "One online form". Keep every number that proves the title.
- Sources stay on both. Placeholders stay marked on both.

## 5. Writing for the screen

- A phrase, not a sentence: 3 to 8 words a cell. "Supplier fills one online form" becomes "One online form".
- Keep every number that proves the title. Show the number, say the explanation.
- **A figure keeps its unit.** Large figures are set at the largest of 96, 72, 48 or 36 pt at which the whole figure fits on one line. Never shorten a figure or move its unit to the label to make it bigger.
- **Nothing leaves the screen unnoticed.** When a list holds more than the slide can show and cannot be split (a heat table, a chart's categories), the build and `check` name the slide and what is only in the speaker notes.
- **Chart slides** (`"type"` slides from `build_deck.py`) keep the exhibit, lose `lead`, `footnote` and `commentary`, and are scaled to the screen sizes. An executive summary keeps its rows.

## 6. Colour and titles are the same in both

- **The content starts higher when there is no lead.** Under a one-line title with no lead the content starts at 112 px and uses the freed height; under a two-line title at 144 px; with a lead at 160 px. The title never moves. Chart slides from `build_deck.py` already follow the same idea: the exhibit starts 27 px under the title rule (125 px) and only moves down when the slide has a lead. A `plain_table` and a `roadmap` grow into the freed height (table rows up to 128 px, 136 px on screen; roadmap cards reach the foot when their items can be opened up to three times their height). A roadmap with only two short items per phase stays short and `check` reports the empty area.
- **Titles start at the same place on every slide**, 28 px from the top, in both versions. A long title grows downward. Prefer a title that fits on one line (about 75 characters at 24 pt).
- **The accent goes only on the element the title is about.** No layout adds an accent of its own: not the last step, not the last milestone, not a team in an organisation chart. Set `"highlight"` (or `key_effect` / `key_cause` on a `cause_chain`) to choose the element; without it, an element is accented only when the title names exactly one. When the title is about the whole set, nothing is accented.
- `check` names each accented element and warns when the title does not point to it, or when two elements on one slide carry the accent.

## 7. Check both

Run on each file: `scripts/audit_deck.py`, then `scripts/design_review.py --strict`, then look at the rendered pictures ([design-review.md](design-review.md)). The design review's word count note (about 130 words) is advice; a slide above 150 words is simplified on screen unless it says otherwise.

## 8. Limits today

- `check` builds both versions before it answers, so it also reports what only shows when a slide is drawn: a lower part left empty, text that may not fit.
- The rule cuts lists and keeps first sentences; it does not rewrite a phrase. Where a cell is still too long, the author writes the shorter phrase, and `check` says where.
- The focus slides of a dense process are written by the author (`flow_focus`); they are not derived.
- Chart slides from `build_deck.py` are scaled after they are drawn; look at their render for labels that now touch.
- Nothing here has been opened in real PowerPoint yet; renders are from LibreOffice.

## 9. Where this comes from

- Storytelling with Data, "pre-reads and presentations are not the same": sparse slides and one idea at a time when presenting; a detailed, self-explaining document with takeaway headings and full sentences when read alone. https://www.storytellingwithdata.com/blog/pre-reads-and-presentations-are-not-the-same
- Duarte on slides and Slidedocs: projected slides are visual with little text and need a presenter; a document read alone carries the text; build the visual deck and keep the detail in the notes. https://www.duarte.com/?p=41191
- Projected type sizes: body text of 18 pt or more is common guidance for a room. https://www.beautiful.ai/blog/what-font-size-is-best-for-presentations

## The pre-read is never cut to make the presentation fit

A message that names the "presentation version" is about the screen slide only. Answer it in the slide's `"present"` block, or leave the automatic second slide in place. Do not merge two steps of a process, drop a detail or shorten a sentence in the pre-read to make the message go away: `coverage` compares the steps on the slide with the steps in the brief and reports a merged step. When the user wants the pre-read alone, set `"versions": "pre-read"` at the top of the spec; the presentation is then neither built nor checked.

Assumed figures are listed in the speaker notes of the last slide of both versions and in the hand-over message, not on a slide: the list is for the author. `"assumed_appendix": true` adds it as an appendix to the pre-read.
