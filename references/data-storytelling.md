# Data storytelling: six lessons and where the skill applies them

This page restates, in our own words, the six lessons taught in Cole Nussbaumer Knaflic's *Storytelling with Data*, plus four habits for working with AI from the Storytelling with Data team's talk on AI. It does not copy the book. Read the book for the full reasoning and examples.

Each lesson lists what the builder does for you and what you still have to do yourself. "Builder" means `scripts/build_deck.py` and `layouts/build_layouts.py`.

## 1. Understand the context before you draw

- Name who the audience is, what they should do after reading, and which data supports it.
- Write the whole message as **one sentence** that states your point of view and what is at stake. If you cannot, you are not ready to build.
- Decide whether the deck is presented live or read alone. A read-alone page needs more words on it.

In the skill: step 1 (intake questions) and step 3 (the governing thought). The intake questions are asked before anything is drawn. Do not skip them when the brief is thin.

## 2. Choose the display that fits the comparison

- One or two numbers: write the number large, with a few words. Do not chart it.
- Values over time: a line.
- Categories: bars, sorted, starting at zero.
- Two points in time across several groups: a slope or dumbbell.
- Exact lookup: a table, with light borders and a plain header.
- Avoid pies with many slices, 3D, and a second vertical axis.

In the skill: the chart selection matrix in `storyline-and-charts.md`. The builder sorts bars, starts bar scales at zero, and writes "Scale starts at N" under a line chart whose scale does not start at zero.

When you are unsure, sketch two or three versions of the same data at different levels of detail (the total, each group, one group against the average of the rest) and keep the one where the title's claim is easiest to see.

## 3. Remove clutter

Everything on the page costs the reader effort. Remove what does not help them read the point.

- No chart border, no gridlines unless values must be read off them, no markers on every point.
- **Label the data itself.** A legend makes the eye travel between the key and the marks.
- Keep either the value axis or the value labels, not both, unless the reader needs to look up other values.
- Align text to a few common edges and leave white space empty.

In the skill: the builder strips chart borders, gridlines and shadows. Series are named on the marks: line ends, the first pair of grouped columns, the first row of a dumbbell, and beside the last stacked column. A native (Excel-editable) grouped or stacked chart cannot carry shape labels, so it gets a one-line key at the top left with each name in its series colour.

## 4. Focus attention

- Make everything grey first. Then give colour to the one thing the title is about.
- Use one accent colour. A lighter step of the same colour is allowed for a second level of the same thing.
- Size, bold and position also pull the eye. Use them on the same element, not on competing ones.
- **Where-do-the-eyes-go test.** Look at the rendered slide for three seconds and note the first two things you see. They should be the title and the mark the title names. If they are anything else, fix the slide.

In the skill: `highlight` on bars, rows, series and waterfall steps. A waterfall accents one step only: the one named in `highlight`, or its largest step when none is named. In a dumbbell with a highlighted row, the other rows' dots turn grey. A diverging (survey) bar shows one side in greys and the side the title is about (`focus_side`) in steps of the accent, with no second colour. Do the eyes test when you look at the render in step 6 of the Deck Loop.

## 5. Think like a designer

- **Tie the words to the data.** When the title names the highlighted series, that word is written in the accent colour, so the sentence and the mark read as one. The builder does this automatically when the title contains the highlighted name; `title_accent` sets it by hand and `"title_accent": false` switches it off.
- A comparison line that the title names is labelled at its end with its name and last value.
- Headings and commentary stay in the text colour. The accent belongs to the data and the words that name it.
- Text has a clear order of importance: title, chart heading, labels, footnote.
- Make it accessible: do not rely on colour alone (the highlighted row or line is also bold or thicker), keep text large enough to read from the back of the room.

## 6. Tell a story

- A deck has a beginning (the situation and why it matters now), a middle (the tension: what the data shows that the audience did not expect), and an end (what to do).
- Reading only the titles, in order, should give the whole argument.
- Repeat the one-sentence message at the start and at the close.
- Build a chart up in steps when presenting live; give the full annotated version in the read-alone copy.

- How long the beginning and middle run depends on the audience. People who know the background and already feel the problem want the answer first; a regular report or a reference document needs no arc at all.

In the skill: step 3 (the structure choice in [brief-and-structure.md](brief-and-structure.md), the storyline and `critic_storyline.py`), `storyboard.py` for live and read versions, and `reveals` for stepwise charts.

## Four habits when AI does the work

1. **Ask before drawing.** Reply to a thin brief with questions (audience, the one decision, which numbers matter, live or read-alone, how much detail to show) and wait for one round of answers.
2. **Prove every number.** "Broadly correct" is not a check. For each number on a slide, recompute it from the source data and record the working. Assume it is wrong until the recomputation matches. Use `evidence_checks` and `claim_basis`.
3. **Keep the chart editable.** Charts are native PowerPoint charts or shapes, never pictures, so the person can change them.
4. **State the focus, then test it.** Say which element should draw the eye, render the slide, and check that it does.

## What the builder does not do yet

- It does not judge whether the right chart type was chosen. That is the matrix and your judgement.
- The eyes test is a manual look at the render, not an automatic check.
- A waterfall without `highlight` accents its largest step. If the title is about another step, name that step in `highlight`.
