# Five rules for a first draft that does not need a round of corrections

A deck can fit every box, pass the audit and still come back with a list of corrections. The corrections people make to first drafts repeat, and almost none are about looks. They are about figures nobody asked for, periods run together, a measure that lost its pair, a comparison of the wrong thing, and slides the reader did not need. Each rule below is stated for any deck, with the check that enforces it. All examples are made up.

`python3 layouts/build_layouts.py check spec.json` fails on every rule. `build` and `both` refuse a deck with no reader or no brief file. `storyline` prints the text the person approves.

## 1. Every figure has a known origin

| Where the figure comes from | How the spec says so |
|---|---|
| The person said it, in the brief or in a later answer | It is in the file named by `"brief_file"`. Add each answer to that file word for word. |
| It is in a table or an extract the person gave | The file is named in `"data_files"` (a list). It is read for figures only; its lines are not points to cover. |
| The person expects it and it is not yet confirmed | The slide says "to be confirmed" beside it and records `"unconfirmed": [{"fact": ..., "confirm_with": ...}]`. |
| A named outside source | `"researched": true` on the slide, and the source in its `"source"` line |
| The person asked for an assumed figure | `"assumed"` on the slide (see *Assumed figures* in `SKILL.md`) |
| You worked it out | An entry in the deck-level `"derived"` list |

```json
"derived": [
  {"figure": "about 175 lakh", "working": "70 / (32 / 80)", "assumes": "the same share passes both checks next year"},
  {"figure": "18 depots", "working": "28 - 6 - 4", "assumes": "nothing: it is the rest of the total"}
]
```

`check` redoes the arithmetic in `"working"` and fails when it does not give the figure, when it starts from a number the brief does not hold, and when a slide shows a figure that is in none of the four places. Small counts with no unit ("three options") are not traced.

**A rate or an average needs the person's own ask.** "12 depots a month", "an average of 1.1 lakh each", "140 depots at this rate" all assume every item is the same size. The person usually knows that one item can be worth ten others, and the figure then reads as a mistake. Leave it off the slides. If you think it helps, ask: "Would a monthly pace help? It would assume depots are of similar size." It stays only when `"asked"` quotes words of theirs that ask for it.

The correction this comes from: a slide said a team needed "about four ideas a month" and "130 ideas", worked out from an average. The owner had never said that and knew one idea could carry a fifth of the target.

## 2. One period on one picture

This year's result beside next year's target looks like progress towards it, as if what was saved this year counted towards next year's goal. Give each period its own slide: first what was found and where it stands today, then what the next period needs.

`check` fails when one picture carries figures for two periods ("so far" and "next year", FY26 and FY27). Layouts whose axis is time (a line chart, a roadmap, a before and after) and text summaries are left alone. When comparing the periods is the message, record why, and keep the periods visibly apart (`"group"` on `rising_bars_ask` draws a divider):

```json
"compares_periods": "The board asked how this year's saving compares with next year's target"
```

## 3. Measures of the same things travel together, and parts reach their total

When the brief gives both a count and a value for the whole ("28 depots worth 32 lakh"), the reader follows both through the slide. A part shown with only one of them ("4 depots being fitted") breaks the thread, and a total whose parts cannot be added up ("32 lakh, of which 6 is live") invites the question the slide should have answered.

- At intake, a missing second measure or a missing split is a gap the brief raises itself. It takes one of the five questions: "Of the 32 lakh, how much is live, being fitted and waiting?"
- With no answer, write `[DATA NEEDED: saving for the 3 being fitted]` in its place. Do not leave the measure out silently.
- A remainder you work out ("15 lakh = 32 - 12 - 5") is a derived figure under rule 1.

**The main measure sizes the picture.** A reader held to the value reads a band sized by the count wrongly. Draw to scale by the value, write it large, and put the count under it (`whole_and_part`: the whole, the part kept, and where the kept part stands; its states must add up to the kept part or `check` fails).

`check` fails when a flow or bar picture is drawn to the count while an amount is written beside it, and when some items of a list give both measures and others only one. `"one_measure_ok": "why"` on the slide waives it.

## 4. A comparison starts from the reader's question

A table of peers that says how each one is organised does not answer a reader who wants to know how far each has got. Before choosing columns:

1. Write the question the reader asks of every row. "How far has each depot got with machine sorting?"
2. Choose two to four measures that answer it, the same for every row: stage reached, what is running, what it does, who built it.
3. Fill every cell. Unknown is "Not published". Keep what is running, what is on trial and what is only announced apart. Never estimate someone else's figure.
4. Where there is a scale (stages of a rollout), define it in one line and say that the placing is your reading.

Rows of like things on the same measures are a picture of the comparison, not words in boxes. `compare_rows` draws one row an item, with a row of circles for the stage reached when there is one, and needs no `"no_picture"` record. Use it for any set of like things the reader judges side by side (companies, projects, use cases, vendors, departments, plants, risks); the stage column is optional. Do not reach for it when a chart, a flow or another picture shows the message better: one measure that is an amount is a chart, steps in order are a flow, parts of a whole are a share picture. Its `"reader_asks"` field holds the question from step 1 and is shown to the person in the storyline. `check` fails on a missing question, a short row, an empty cell, a stage column with no `"stage_basis"`, and fewer than five rows when the brief names some "and a few more" (`"rows_found"` says what was searched when fewer exist).

## 5. Read it as the reader before the person does

Before building, the spec names the reader and what they will ask:

```json
"reader": {
  "who": "the operations director",
  "asks": [
    {"q": "How much of the saving is real today?", "slide": 3},
    {"q": "What does next year need from me?", "slide": 4},
    {"q": "Who signs the plans that are waiting?", "open": "The brief names no owner"}
  ],
  "knows": ["SLA"]
}
```

A question with no slide is a slide to add or an open item to report. After building, read every slide for five seconds as that reader: what does it say, what would they ask next, which figure would they doubt, which word would they not know, and is anything here that they did not ask for and would not miss? Take that out. Report only what you could not fix.

**The ask names a choice.** "Approve one of three approaches" hands the work back. One option is marked as chosen, the title of the options slide says why it wins, and the ask names it. Where the person gave no pick, propose one and say so. `check` fails on options with none chosen and on an ask that names no choice.

**The ask can be approved today.** "Approve two carriers" beside "fees and firms are not yet set" cannot be answered. Ask for agreement in principle and name the date you return with the cost and the names. `check` fails on an approval whose cost or supplier the same slide calls open.

**No text summary in a short deck.** With eight content slides or fewer and an ask at the end, a summary repeats the ask in rows of text; `check` fails on it (`"summary_ok"` when the person asked for one). The list of assumed figures goes in the notes and the hand-over message, not on a slide.

**Someone else reads it.** After the build, a reader who has only the brief and the slide pictures lists the corrections they would send back ([reader-review.md](reader-review.md)). The builder's own read does not count: it passed a first test deck that an outside reader sent back with five corrections.

`check` fails on a deck with no reader, fewer than three questions, a question that points nowhere, and a short form (two to five capitals) that is never spelled out and is not under `"knows"`.

## The storyline the person approves

`python3 layouts/build_layouts.py storyline spec.json` prints what to send before any slide is built: each title with its layout, and under each slide only what the person did not say and must check.

```
Structure: answer first

1. 28 depots worth 32 lakh passed both checks, and 12 lakh is live  [A stream that narrows and splits]
   Worked out by me: 15 lakh = 32 - 12 - 5. Holds if: nothing: it is the rest of the total
2. Next year's 70 lakh needs about 175 lakh surveyed  [One figure with its working]
   Worked out by me: about 175 lakh = 70 / (32 / 80). Holds if: the same share passes both checks next year
3. Two of five depots already sort by machine  [Like-for-like rows with a stage reached]
   Each row answers: How far has each depot got with machine sorting? Compared on: Lines running, What they sort, Who built it

What the operations director will ask:
- How much of the saving is real today? (slide 1)
- Who signs the plans that are waiting? (not answered: The brief names no owner)
```

The person reads this on a phone in a minute and corrects an assumption before it is on four slides.

## What these rules do not catch

They read wording and arithmetic, not truth. A wrong figure in the brief, a derived figure hidden in a sentence without digits, and a comparison whose question is the wrong one all pass. The reader's questions are only as good as the thought behind them. The person's review is still needed; the aim is that it finds little.
