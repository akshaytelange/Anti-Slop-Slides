# Design review

The last look before a deck is handed over. The audit checks rules; it once scored a plain, dry deck 94 out of 100. This review looks at the picture of each slide the way a senior interface designer would, because polish is something you see, not something you count.

It is the same review for every slide. Chart slides add the checks in [data-storytelling.md](data-storytelling.md).

## How to run it

1. Build the deck and render it: `python3 scripts/design_review.py deck.pptx --out review/`. This writes a picture of every slide, `squint_sheet.png` (each slide beside a blurred copy) and a list of things to look at.
2. Open `squint_sheet.png`. For each slide, look at the blurred copy first and say what stands out. Then open the full picture and go through the eight questions below.
3. Write it down in `review/review_notes.json`, which the run creates with one entry a slide: `"eye_goes_to"` (what stood out first in the blurred copy), then `"findings"` as a list of `{"what", "fix"}`, or `"nothing_found": true`. Every slide gets an entry on every build, including slides that did not change.
4. Fix. A problem that comes from the layout is fixed in the layout (`layouts/library.py` or `layouts/kit.py`), so every later deck starts right. A problem that comes from this deck's content is fixed in the spec: shorten, split, or pick another layout.
5. Rebuild, render and look again. An entry belongs to one picture of a slide. When the rebuilt slide looks different, its entry is set aside under `"earlier"` and a blank one takes its place; when it looks the same, the entry stays. A finding that is still on the slide needs `"left_because"`.
6. Run with `--ready`. It prints `REVIEWED` only when every slide has a filled entry for its picture as it is now, no finding is open and no exact rule is broken; otherwise `NOT READY` and the slides. A deck is not handed over as ready without that line for both versions.

A fix that changes a slide a lot is the person's choice. Spacing, wording and colour fixes are simply made. Before a larger change (another layout, another main picture, a different emphasis), save the slide's block from the spec to `review/before/slide-NN.json`. If the new picture differs from the reviewed one by 15% of its blurred area or more, the run writes `before_after_slide_NN.png` with both versions side by side and the entry needs `"change": {"what", "why", "restore"}`. The new version stays in the deck; the person gets the picture and the line, and the saved block puts the earlier version back.

Rounds: Stop when a fresh look finds nothing, or after three rounds. Report what is left.

The script prints two kinds of line. A `RULE` line is an exact rule that was measured and is broken; fix it. `--strict` makes the script exit with an error while any rule is broken. A `LOOK` line says where to look; it needs your judgement, and a flagged item can be right for that slide. A slide with no lines can still look wrong, so look at every picture.

Never review the HTML or a description of a slide. Review the rendered slide. Keep everything as native shapes; do not convert the deck to HTML and back, which loses editable charts, fonts and the theme colours.

## Exact rules and judgements

Each researched principle is turned into a number wherever a number is honest. The rest stay questions, because any threshold would be invented.

| Principle | Exact rule | Checked by |
|---|---|---|
| Type scale | Four text sizes in a deck: 10, 12.5, 15 and 24 pt. Big figures use 36, 48, 72 or 96 pt, one such size on a content slide. | `RULE type`; the kit snaps every size to the scale |
| Legibility | Body text is 12 pt or more. The 10 pt size is for captions of up to 60 characters (labels, units, owners), never a sentence. | `RULE type` |
| Contrast | Text against its background is at least 4.5 to 1, or 3 to 1 from 18 pt. Measured on the rendered picture. | `RULE contrast` |
| Line length | Text that wraps has lines of at most 90 characters. Running text of three lines or more is left-aligned. | `RULE lines` |
| One accent | The accent colour appears in at most 3 places on a slide. Shapes that touch count as one place. | `RULE accent` |
| Spacing | Every gap between boxes is a multiple of 8 px on the 1280 x 720 page (8, 16, 24, 32). Every edge sits on a 4 px lattice. | `RULE grid`; the kit snaps every edge |
| Alignment | No two box edges miss each other by 1 to 3 px. | `RULE alignment` |
| Consistency | The title ends at the same place on every content slide (x = 62, y = 93). | `RULE consistency` |
| Top margin | The first line of the title starts at least 14 px from the top edge. Every title is anchored at the top and starts 28 px from the top edge, in both versions, so a title that wraps grows downward. | `RULE top margin` |
| Title to content | The content starts the same distance under the title on every slide. A slide whose title prints on one line while the content was placed for two is a broken rule; any other gap 24 px or more above the deck's usual one is a pointer. Measured on the picture. | `RULE gap`, `LOOK gap` |
| Bottom edge | Nothing runs past the body area into the source line. | `RULE bottom edge` |
| Capacity | Each layout slot has a maximum number of items and characters. | `build_layouts.py check` |

| Principle | Why it stays a judgement | Pointer |
|---|---|---|
| One thing wins the eye, and it is the proof | Which thing should win depends on what the title says. | `LOOK focus`, the squint sheet |
| Balance, no hollow boxes | A sparse box can be right when its neighbours carry the weight. | `LOOK empty` |
| Grouping | Whether things belong together is a matter of meaning. | none; question 3 |
| No leftover bands | Sparse content can be right for a slide with one big figure. | `LOOK band` (150 px or more empty under the title, 300 px or more above the source line, measured on the picture). Short rows, tables and steps start under the title and leave the blank space at the bottom; only one big figure may stand in the middle (`RULE gap`) |
| Say a figure once | A figure in the title should appear once on the picture as its proof. | `LOOK repeat` (a figure with a unit from the title written at least twice more) |
| Density | A one-page summary rightly holds more words than a big-number slide. | `LOOK words` (above 130) |
| Nothing that would not be missed | Needs a reader. | none; the last test |

### Chart slides and the stated exceptions

Chart and table slides drawn by `scripts/build_deck.py` are held to the same rules: the four text sizes, body text of 12 pt or more (chart notes are 12.5 pt), contrast, wrapped line length, three accent places, alignment and title position. The five example chart decks pass `--strict` with no rule broken. Where a rule does not fit a chart, the check has a written exception instead of a standing failure:

| Exception | Why |
|---|---|
| A single unwrapped line may be longer than 90 characters. | The limit protects the jump back to the next line. A chart key or a one-line note has no next line. A note that wraps at full width still breaks the rule: shorten it. |
| A word in the title coloured to name the highlighted mark is not counted as an accent place. | It is the key to the colour, and it replaces a legend. |
| A line and its end dot, or other accent shapes that touch, count as one place. | They are one mark. |
| Gaps between the bars of one chart are not held to the 8 px grid. | Bars are data marks. Their pitch is the plot height divided by the number of rows, as in a native chart. Bars are recognised as thin (48 px or less), equally thick and starting from one edge. |
| Full-width chart slides (`chart_layout`) use a larger scale: 12.5, 18, 20 and 24 pt. | They are sized to be read from the back of a room. It is still four sizes, so a deck made of them passes; mixing them with standard slides in one deck breaks the four-size rule. |

Marks inside a native PowerPoint chart (bar gaps, axis ticks) are drawn by PowerPoint and are not measured.

## The eight questions

Ask them in this order. The first three decide most of how a slide feels.

**1. Where does the eye go first, and is that the thing the title is about?**
Blur the slide. One region should still stand out, and it should be the number, box or bar the title names. If nothing stands out, the slide is flat: give the proof size, weight or the accent. If two or more stand out equally, they compete: quieten all but one.

**2. Is everything else quieter?**
Emphasis works only against calm. Secondary things are made quieter on purpose: grey instead of the accent, regular instead of bold, smaller. The accent colour appears on what the title names and almost nowhere else. Headings inside cards, arrows, bullets, number circles and dates are structure, so they are dark grey or grey, not the accent. A good slide is mostly neutral, with a little accent.

**3. Do things that belong together sit together?**
The space inside a group is smaller than the space between groups. A label sits close to its value. A box is drawn only when it groups something; things of the same kind look the same, and a different look means a different kind of thing.

**4. Do the edges line up?**
Boxes in a row share a top and a bottom. Columns share a left edge. Nothing misses by a few pixels. Numbers in a column are right-aligned. Running text is left-aligned; centre only one or two short lines.

**5. Is the spacing even and generous?**
Gaps come from a short set of steps (8, 12, 16, 24, 32) and equal things have equal gaps. Padding inside a box is at least as large as its text's line height. When in doubt, add space and cut words.

**6. Is the page balanced, with no hollow boxes?**
A box that is half empty beside a full one looks unfinished. Size boxes to their content, or even out the content. Empty space belongs around groups, not inside them. Left and right should feel about equally heavy.

**7. Can it be read from the back of the room?**
Body text is 12 pt or more. A slide uses at most five text sizes, and the biggest is the most important thing. Text has enough contrast with what is behind it: 4.5 to 1 for small text, 3 to 1 for large. Never make text faint to make it quiet; make it grey that still passes, or smaller. Lines run under about 75 to 90 characters. Above about 130 words, cut or split the slide.

**8. Is it the same on every slide?**
The title ends at the same place on every slide. Margins, card style, corner radius and the meaning of each colour do not change from slide to slide. The deck reads as one set.

Then one last test: remove anything that would not be missed. A line, border, label or box that carries no meaning goes.

## Where these come from

The questions are established interface design principles, kept where they apply to a slide.

| Principle | In interface design | On a slide |
|---|---|---|
| Visual hierarchy and scale | The most important thing is the largest; two or three sizes show rank | Question 1 and 7 |
| De-emphasise the secondary | Hierarchy is made by quietening the rest as much as by stressing one thing | Question 2 |
| Isolation effect (von Restorff) | The one item that differs is noticed and remembered | One accent, on the proof (question 2) |
| Mostly neutral colour | Neutrals carry the page, a primary supports, an accent is rare | Question 2 |
| Proximity, common region, similarity (Gestalt) | Near things are a group; a boundary makes a group; like things look alike | Question 3 |
| Alignment and continuity | Shared edges make order | Question 4 |
| Spacing scale and white space | Fixed spacing steps; start with more space than seems needed | Question 5 |
| Balance | Visual weight is spread across the page | Question 6 |
| Contrast and legibility | Text meets a contrast ratio; never dim text to de-emphasise | Question 7 |
| Line length | 45 to 75 characters reads best | Question 7 |
| Chunking and working memory | People hold a few groups at once | Three to five groups a slide; the layouts' capacity limits |
| Cognitive load, simplest form | Remove what does not help | The last test; one idea per slide |
| Consistency | People expect things to work and look the same throughout | Question 8 |
| First and last are remembered | Position in a series affects recall | Strongest reasons first and last; a clear closing ask (storyline) |
| Aesthetic-usability effect | A design that looks good is trusted more and forgiven more | Why this review exists |
| Colour is not the only signal | State is shown with a word or shape as well | A status pill always carries a word |

Left out because a slide is not clicked or scrolled: target size and distance (Fitts), response time, hover and focus states, navigation patterns, responsive layout, forms, and shadows that show something can be pressed. Decorative icons and depth stay out too; the skill is flat by rule.

Sources, read 31 December 2026 and written here in our own words:
- Nielsen Norman Group, "5 Principles of Visual Design in UX": scale, visual hierarchy, balance, contrast, Gestalt. https://www.nngroup.com/articles/principles-visual-design/
- Laws of UX (Jon Yablonski): von Restorff, proximity, common region, similarity, chunking, Miller's law, cognitive load, serial position, aesthetic-usability, Jakob's law. https://lawsofux.com
- Refactoring UI (Adam Wathan and Steve Schoger), as summarised in public notes: de-emphasise to emphasise, spacing scale, start with too much white space, line length, alignment, mostly neutral palettes.
- WCAG 2 contrast minimums: 4.5 to 1 for normal text, 3 to 1 for large text.

## What the first trial found

Run on the sample deck in `examples/layout_library_spec.json`, the review found these, and each was fixed in the layouts:

- The accent was used in 9 to 16 places on a slide (card headings, arrows, bullets, number circles, dates, several numbers). Now it marks the proof only.
- On the one-page summary the proving result was the same size as everything else. It is now the one large figure.
- On the big-number slide a dark result bar competed with the big number. It is now a plain total row.
- The cause-and-effect slide had no focal point. It now takes a `key_effect`, the one effect the title is about.
- Process cards did not share the arrows' edges, had empty number slots, and their details did not line up across steps.
- The title sat 15 pixels lower on chart slides than on other slides, with a rule under it. Every slide now uses the same position and no rule.
- Light grey arrows carried white text at 1.5 to 1 and 3.5 to 1 contrast.
