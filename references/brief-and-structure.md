# The brief and the structure: what to ask, what to check, and which shape the deck takes

A brief is often one line: "Build a slide for the director on the new returns process." That line gives the audience and the length. It does not say what the director decides, whether they already agree, what must be on the slide, or even what the new process is. A deck built from guesses on those points gets rewritten. This page lists what to settle before any title is written, and how to choose the shape of the argument.

It covers Deck Loop steps 1 and 3 in `SKILL.md`. It adds a choice to the storyline step. It does not replace it: the governing thought, the title rules and `critic_storyline.py` apply to every structure.

## 1. Read the brief first, then ask at most five short questions

Go through the nine questions below against the brief and anything else the user has said. Write down the ones the brief already answers. The user may be answering on a phone, so:

- **Ask at most five, in one message**, taking the open ones in the order of the table. That order is by how much the answer changes the deck.
- **Keep each to two lines**: the question, then "Default: ...".
- **Do not ask the rest.** Take their defaults and list them in one closing line ("I will also assume: ...") so the user can correct any of them.
- Open with one or two lines on what you took from the brief, so a wrong reading is caught. End with "Reply 'go with your defaults' and I will carry on."
- Never ask a question the brief answers ("a slide" answers the length and means one slide with no deck behind it; "I present it live" answers the format: the presentation is the main version, and the pre-read is still built from the same spec unless the user says they want only one), and never ask one whose answer would not change the deck.

| # | Question | What it changes | Default when there is no answer |
|---|---|---|---|
| 1 | Does the audience decide something or are they being informed, and what is the one ask? | The last slide and the structure | Propose the most likely ask and mark it as an assumption on the summary slide |
| 2 | Which points must be covered? | The spine of the storyline | Cover why, what, how, how much, who and what next, each marked "added, not in the brief". If a message refers to points that are not in it, say so; do not guess them |
| 3 | Which facts and numbers exist now, and where do they come from? | Real figures or placeholders | Never wait. Use `[DATA NEEDED: ...]` and list every one in the report |
| 4 | Does the audience already support the idea? (yes, no, not known) | Answer first or story arc (section 3) | Not known: write both storylines as text (section 4) |
| 5 | What hurts today? One or two current problems. | The problem slide, and the reason to act now | Leave it open and say on the summary that the reason to act now is still to be supplied |
| 6 | One slide or a deck, and how long is the slot? | Length and layouts | One summary slide that stands alone, with a short deck behind it |
| 7 | Presented live, sent as a pre-read, or both? | Which version is built first | Both versions (`references/two-versions.md`) |
| 8 | Is this new, or does it extend something with a track record? | The size of the ask and the proof on offer | Treat it as new and claim no results |
| 9 | Who presents, and who picks the final version? Is there a template or a deck to match? | Speaker notes, and whether the text needs a guide for a reader who saw none of the discussion | The requester presents; default theme |

For a one-line brief this usually means asking 1 to 5 and assuming 6 to 9. Question 4 is skipped when there is no decision (a routine update, a reference document, training).

Owners and dates for the actions are not asked up front. They stay open items in the text you show (section 5), where the user can fill them; never invent them.

**Ask about the brief's own gaps too.** The nine are the questions every brief raises. A brief with content raises its own: a figure with no currency, a request that may sit inside or on top of the budget, a delay with no new date. The one or two that would change the answer take a place among the five, ahead of any general question that matters less for this brief. Their default is "shown as written, marked open". The others go in the closing assumptions line.

**Say so when the brief is too thin to draft from.** If the brief does not say what the thing is (questions 2 and 3 both empty), defaults cannot fill it. Tell the user in the first message that without those two answers the first draft will be a frame with marked gaps, and say it again at the top of the text you show in section 5. **A frame stops at the text.** Do not build slides from it: lead the section 5 text with the two questions again, and build only when the user has supplied the points or asks for the frame as slides. Pressing once more for the real points costs a line; building a deck of placeholders and then rewriting it when the points arrive costs the whole run.

If the user's message looks dictated or cut off, state the reading you took in one line and carry on. Do not stop for it.

**If the user does not answer or says to go ahead**, take every default, list them under "Assumptions" in `DECK.md`, and repeat them in the final report.

## 2. Checks to run yourself, with no question needed

Run these on the user's points before writing titles. Record the result in `DECK.md`.

- **Coverage.** Test the points against six things an audience needs: why (the problem and why now), what (the proposal), how (the way it works), how much (cost, saving, people), who (owners, structure), what next (the ask, first steps). Briefs are often all "how". Add what is missing and mark each addition "added, not in the brief" so the user can strike it.
- **Challenge.** For each point, ask what this audience would push back on, and what the point leaves without an answer (for example, "each team pays for its own work" leaves shared costs without a payer). Offer an answer the user can accept or reject. Do not settle it for them.
- **Claims of practice.** "The practices we follow" may list only what the user confirms they do. Show recommended practices as a tick list with three states (done, planned, not planned) for the user to fill. Never state a practice as fact because it is common elsewhere.
- **Research each section.** A source for the opening is not a source for the funding slide. Each section that makes a claim about the outside world needs its own source, or `[SOURCE NEEDED]`.

## 3. Choose the structure

A story arc (setting, rising tension, peak, resolution) is one structure among four. It earns its place when the audience has to be brought to a view they do not hold yet. Most work decks are for people who already know the background, and those people want the answer first.

Three things decide it:

1. **Is there a decision or a change of mind at all?** If the deck only monitors, teaches or is looked things up in, it needs no argument shape.
2. **Does the audience already know the background and feel the problem?** If yes, the setup is already done. Go to the answer.
3. **Will they resist, or is the news bad?** If yes, the reasons come before the ask.

| Structure | `structure` value | Use it for | Order |
|---|---|---|---|
| Answer first | `answer_first` | A decision or funding request; a strategy proposal to the sponsor who asked for it; a crisis or incident report; anything for an informed audience. **The default.** | Answer and ask, then the reasons, then the evidence for each reason, then the ask again with owners and dates. Open with situation, complication, question, answer (`storyline-and-charts.md`) in two or three lines. |
| Story arc | `story_arc` | A case study; a proposal to an audience that is new to the problem, does not yet agree there is one, or is likely to resist; bad news that needs persuading. | Setting they accept, what changed, evidence that raises the stakes, the turning point (the finding or the option that resolves it), the proposal, the ask. |
| Report by exception | `exception_report` | A routine project update; a steering committee; a monthly review. | Overall status in one line, what is off track and why, decisions needed from this meeting, what is next. The same order every time, so readers can compare one period with the last. |
| Lookup or teaching order | `reference`, `teaching` | A reference document; training. | Reference: by topic, in the order people look things up, with a contents page. Training: why it matters, the idea, a worked example, practice, recap. |

Notes on the edges:

- **Answer first still tells a story.** The situation, complication, question, answer opening is an arc in three lines. The choice here is how long the build-up runs before the answer, from three lines to half the deck.
- **A project update can hold one small story.** Keep the report-by-exception order, and give the one item that needs a decision its own slide or two: what happened, what it puts at risk, what you ask for.
- **An incident report leads with the answer.** What happened, the impact, the state now, the cause, the actions. The timeline is evidence on a later slide. Holding the cause back for effect reads as hiding it.
- **Adjust the arc to the audience.** The three parts of an arc are about equal by default. Shorten the setting for people who know it; lengthen it for people who do not. If someone before you has already given the background, do not repeat it.
- **On a single slide the structure is the order of its parts.** Answer first puts the ask in the title and the first zone; a story arc runs today, what changes, the ask, left to right.
- **A summary slide goes with every structure.** Even an arc deck sent as a pre-read needs a first page that says what is asked. In a live arc, that page can come after the turning point.

**Say the choice in one line before the titles**, with the reason, so the user can overrule it:

> Structure: answer first, because this is a funding request to a sponsor who knows the background. Say if you want a story arc instead.

Record it in the spec as `"structure": "answer_first"` (see `spec-fields.md`). The critic reads it.

## 4. When you do not know whether the audience agrees: write both

This applies only when the choice lies between answer first and story arc, that is, when there is a decision or a change of mind. A steering committee update, a reference document and training keep their own order whatever the audience thinks; do not ask question 4 for them. Otherwise, if question 4 is "not known", do not pick. Write two storylines as text and let the presenter choose:

- **Version A, answer first.** For an audience that supports the idea or asked for it.
- **Version B, story arc.** For an audience that is undecided or doubtful.

Both use the same facts, the same numbers and the same ask; only the order and the amount of build-up differ. Put a three-line guide at the top for the person who will choose, written for someone who saw none of the discussion: what this is, how the versions differ, and which to pick when.

## 5. Show the text and wait

Send what `python3 layouts/build_layouts.py storyline spec.json` prints: each title with its layout and, under it, only what the person did not say and must check (figures you worked out, assumptions, what a comparison compares, what you need from them), then the questions the reader will ask. See [first-draft-rules.md](first-draft-rules.md).

Before building any slide, give the user, as text:

1. The structure line (section 3), or the two versions (section 4).
2. The governing thought.
3. Every slide title in order, each with its layout in a few words ("ranked bars with the top two accented") and the user's point it covers. For a story arc, also say where each slide sits: setting, tension, turning point or resolution.
4. A table that maps each of the user's must-cover points to a slide. A point with no slide is a gap; a slide with no point is marked "added".
5. Assumptions taken, and open items.

To run the critic and name the layouts at this point you need a draft spec: the `structure`, and each slide's type, title and main fields. Write it now (one per version when there are two); step 4 completes it. Do not show the critic's score to the user while open items remain. Describe its findings in words. A deck of placeholders can score 100 because gaps are exempt, and a deck with missing owners can score low for the same gaps.

Keep the message in proportion: for a single slide, the guide, the slide text and the open items are enough.

When two storylines are shown, the user picks one and only that one is built (in both versions).

Then stop and wait for approval. Build only after the user approves, or if they said at the start to go straight through. Changing a title in text takes a minute; changing a built deck takes a rebuild in both versions.

## Sources

Restated in our own words. Read them for the reasoning.

- Storytelling with Data blog: "do you need a data story?" (regular reports and dashboards do not need one), "when tension is high, get to the point" (an informed audience is already part-way up the arc), "shape your story" (lengthen or shorten the setup to fit the audience).
- Barbara Minto, *The Pyramid Principle*: the summarising idea comes before the ideas it summarises.
- Andrew Abela, *Advanced Presentations by Design*: a small room deciding something needs a different deck from a large audience; state the situation once, then cycle through complication and resolution.
- Business communication teaching on the direct and indirect approach: main point first for routine and welcome messages, reasons first when the reader will resist or the news is bad.
- Google, *The Site Reliability Workbook*, "Postmortem Culture": summary and impact first, then root cause, timeline, lessons and owned actions.
- The teaching order for training is common practice in instructional design; no single source is claimed.
