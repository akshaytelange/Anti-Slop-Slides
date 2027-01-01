# Components: combining two or three drawings on one slide

A layout is one fixed arrangement, made for one kind of message. `funnel_and_forecast`, for example, was drawn for one scenario: a funnel whose pass rate gives next period's figure, with the pipeline under it. It is right for that scenario and wrong as a habit. When a message has the same parts in another combination, do not bend the content into that layout and do not write a new layout: combine components on a `composed` slide.

## Which one to use

| The slide's title | Use |
|---|---|
| makes one claim that one drawing proves | a single layout (`shapes`, `suggest`). It has more room and its own checks. |
| has two or three parts, and each part needs a drawing of its own | `composed`, with one component for each part |
| has a part that no layout and no component can draw | a new layout (`layouts/custom/_template.py`) |
| is a list of points | a text layout, last, with its `"no_picture"` record |

A title with two or three parts is still one sentence and one message: "Reminder texts cut missed visits from 310 to 140 a month; a second text should reach 90". If the parts are two messages, they are two slides.

## The components

Run `python3 layouts/build_layouts.py components` for the fields and limits.

| Component | Shows | May stand as |
|---|---|---|
| `funnel` | what passed each filter, to scale, and what was dropped | main |
| `bars` | two to five amounts to scale, one of them marked | main, side |
| `stage_rows` | how far each of three to five items has got, as a row of circles | main |
| `process_arrows` | steps in order, with a line under each | main, row |
| `callout` | one consequence on colour: the words, one large figure, the working | side |
| `pipeline_row` | where an amount stands today, state by state, with a dotted piece still to come | row |
| `meeting_band` | the regular meeting that reviews the work, and its agenda | row |

## The arrangements

| `"arrangement"` | Components | Drawn as |
|---|---|---|
| `side` | main, side | the main one on about two thirds of the width, the second beside it |
| `stack` | main, row | the main one across the slide, the second in a row under it |
| `side_over_row` | main, side, row | the main one and the second side by side, the third in a row under both |

```json
{"layout": "composed", "arrangement": "stack",
 "title": "Three of five clinics send reminder texts; a monthly review moves the other two",
 "components": [
   {"component": "stage_rows", "proves": "Three of five clinics already send reminder texts and two do not",
    "stages": ["Planned", "On trial", "Every visit"], "highlight": 4,
    "rows": [{"name": "Riverside", "stage": 3, "note": "Live since April"}, "..."]},
   {"component": "meeting_band", "proves": "A monthly review moves the two clinics that are not live",
    "name": "Monthly clinic review", "sub": "First Tuesday, 45 minutes",
    "agenda": [{"head": "Missed visits by clinic"}, {"head": "Clinics not yet live"}]}]}
```

## Rules, and what `check` does about each

1. **Each component proves a part of the title.** Every component carries `"proves"`: a sentence naming the part of the title it proves. `check` fails when it is missing, when it names nothing that is in the title, or when two components prove the same thing. A component added to fill space has nothing to write there; take it off.
2. **One component dominates.** The first is the main one. It takes about two thirds of the slide and is always a drawing (a funnel, bars, rows of circles, arrows), so a composed slide is never a set of text boxes. The callout and the meeting band hold words and can only stand beside or under the main one.
3. **Three at most.** A fourth part is a second slide. The same component twice is a comparison: use one component with more items, or a layout.
4. **The same type and spacing as every layout.** Components draw at the deck's sizes, 24 px apart side by side and 32 px above a row. They are drawn in both versions; on screen the secondary lines are spoken (limits in `components`).
5. **Everything else still applies.** Figures are traced to the brief, periods are kept apart (`"compares_periods"`), the accent rule and the designer review run on the slide as on any other.
6. **Not a new habit.** A funnel, a callout and a pipeline row together are `funnel_and_forecast`; `check` says so. `check` also fails a deck where three slides in a row, or more than a third of a deck of six or more content slides, have the same look (`"similar_slides_ok"` with a reason waives it).

## Adding a component

A component is a function `draw(d, s, p, x, y, w, h)` in `layouts/components.py` that draws its content inside that area and nowhere else, plus an entry in `COMPONENTS` with where it may stand and its limits in both versions. Add one only for a drawing that has proved useful on real slides in more than one combination.
