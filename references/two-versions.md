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
| Dense layouts | `one_page_case` with five zones | Replaced by a lighter layout (`before_now`) |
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
- `"present"` may name another `"layout"` when a different shape suits the screen better.
- `"present"` may be a **list of blocks** to split one dense reading slide into several projected slides.
- Without a `"present"` block the projected slide is derived by rule (section 3). `check` says where the rule was not enough.

## 3. What the rule does when there is no "present" block

1. The **title stays**. Both decks make the same claim on the same slide. (Titles over 90 characters need a shorter one in the `"present"` block.)
2. The **lead and the note are removed** from the slide and go to the speaker notes.
3. **Lists are cut** to the projected limit, keeping the first items. Put the most important items first.
4. **Secondary text is removed** where the presenter would say it anyway: the detail under a numbered takeaway, the note under a line of working, the text under a callout.
5. **Long text keeps its first sentence.** Text is never cut in the middle of a sentence. If one sentence is still too long, `check` asks for shorter wording.
6. **Dense layouts change shape**: `one_page_case` becomes `before_now`.
7. **Chart slides** (`"type"` slides from `build_deck.py`) keep the exhibit, lose `lead`, `footnote` and `commentary`, and get projected text sizes.
8. **Speaker notes** hold the full pre-read content of the slide: lead, every block under its heading, source.

The projected limits for each layout are in `layouts/modes.py` (`PRESENT`); `present_slots()` returns them for one layout.

## 4. Same story, same numbers

- Both decks have the same slides in the same order with the same titles (a split slide repeats its title).
- A projected slide may say **less** than the pre-read slide, never something else. `check` and `both` report any number that appears on a projected slide and not on its pre-read slide.
- Shorten by removing words, not facts: "Supplier fills one online form" becomes "One online form". Keep every number that proves the title.
- Sources stay on both. Placeholders stay marked on both.

## 5. Writing for the screen

- One idea a slide, readable in about five seconds. If the audience has to read, they stop listening.
- A phrase, not a sentence: 3 to 8 words per item.
- At most 3 or 4 items in a group. More than that belongs in the pre-read.
- Show the number, say the explanation.
- If a projected slide still looks full after the rule, split it with a list of `"present"` blocks.

## 6. Check both

Run on each file: `scripts/audit_deck.py`, then `scripts/design_review.py --strict`, then look at the rendered pictures ([design-review.md](design-review.md)). The design review's word count note (about 130 words) is a limit for the presentation; a pre-read text slide may go above it.

## 7. Limits today

- The projected version reuses each layout's geometry with larger type and less content. Some slides then have open space under the content (for example `chevron_flow` without its exception row).
- Chart slides from `build_deck.py` are scaled after they are drawn; look at their render for labels that now touch.
- Nothing here has been opened in real PowerPoint yet; renders are from LibreOffice.

## 8. Where this comes from

- Storytelling with Data, "pre-reads and presentations are not the same": sparse slides and one idea at a time when presenting; a detailed, self-explaining document with takeaway headings and full sentences when read alone. https://www.storytellingwithdata.com/blog/pre-reads-and-presentations-are-not-the-same
- Duarte on slides and Slidedocs: projected slides are visual with little text and need a presenter; a document read alone carries the text; build the visual deck and keep the detail in the notes. https://www.duarte.com/?p=41191
- Projected type sizes: body text of 18 pt or more and chart labels of 16 pt or more are common guidance for a room. https://www.beautiful.ai/blog/what-font-size-is-best-for-presentations
