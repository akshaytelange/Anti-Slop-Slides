# The reader review: someone who did not build the deck reads it as its audience

The person who built a deck reads their own intent into it. They know why the summary joins two periods and what "one of three approaches" was meant to ask, so their own review passes it. The review that counts is done by a reader who has only what the audience will have: the brief and the slides.

## How to run it

1. Finish the build, the audit and the design review first. Render the pre-read to pictures.
2. Give a fresh reader only two things: the brief file and the slide pictures. Not the spec, not your notes, not the storyline, not this conversation. Where you can start a separate agent, do. Where you cannot, close the spec, open only the pictures, and answer the questions below in writing before looking at anything else.
3. Give the reader the prompt below, with the audience filled in from `"reader": {"who": ...}`.
4. Fix every finding you can from the brief. A finding that needs the person (a figure, a choice only they can make) becomes one line in the handover.
5. Run the review once more on the changed slides. Stop after two rounds.
6. Report to the person only what is left, as a short list.

## The prompt

> You are [the audience, by role]. You asked for this deck with the brief in `brief.md`. The slides are the pictures in this folder, in order. You have ten minutes and no presenter.
>
> Go through the slides once, five seconds each, then once more slowly. List every correction you would send back, most important first. For each: the slide, what is wrong in one sentence, and what you want instead. Look for:
>
> - A slide whose point you cannot say after five seconds, or whose picture does not show what its title says.
> - Something you asked for in the brief that is missing, thinner than you asked ("a few more" answered with fewer), or answered with a different question than yours.
> - Something you did not ask for and would not miss: a slide, a row, a figure.
> - A figure you would doubt, cannot trace, or know to be a guess shown as a fact. Parts that do not add up to their total.
> - Two things run together that you keep apart (periods, plan and actual, your figures and someone else's).
> - The ask: can you say yes or no to it as written? Does it name what is recommended? Is the reason given for the recommendation shown somewhere in the deck?
> - A list of sections that leaves some out. A comparison of others with no row for your own organisation.
> - A word or short form you would not use, a slide that is mostly words in boxes, a half-empty slide, text that overlaps or is cut.
>
> Do not praise. Do not suggest polish you would not bother to send back. End with one line: "Corrections I would send back: N."

## What the count means

The aim is a first draft the person sends back with few corrections, so the count is the measure. Keep it with the deck (`DECK.md`), both rounds. Do not report a lower number than the reader gave.
