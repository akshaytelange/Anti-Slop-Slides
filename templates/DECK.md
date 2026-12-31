# DECK.md — Project Design & Storyline Lock

Copy this file into any deck folder to lock decisions once so Slide 18 always matches Slide 2.

## 1. Brief & Audience
- **Deck title:** `<Short descriptive cover title>`
- **Audience:** `<e.g., Ops Leadership / Engagement Manager / Client VP>`
- **Surface mode:** `Decide` | `Deep-Dive` | `Read`
  - `Decide` — Recommendation-first, short visual slides, ends on decision/ask with owners + deadlines.
  - `Deep-Dive` — Analytical detail, paired charts + right-aligned tables, appendix-ready math.
  - `Read` — Pre-read memo deck; slightly fuller sentence titles and self-contained annotations.
- **Decision / Ask:** `<What do you need this room to approve or do, and by when?>`
- **Audience's view of the idea:** `supports` | `undecided or against` | `not known`
- **Format:** `<one slide | deck of N>` · `<live | pre-read | both>` · presenter `<name>` · final version picked by `<name>`
- **Must-cover points:** `<the user's points, numbered; mark any you added as "added, not in the brief">`
- **Assumptions taken (defaults used because the brief did not say):** `<list, repeated in the final report>`
- **Pushback expected and the answer offered:** `<point: objection: proposed answer, accepted or rejected by the user>`

## 2. Visual System (Locked)
- **Theme key (`themes.json`):** `white_teal` for a deck built with `build_layouts.py`, `neutral_slate` for a chart-only deck built with `build_deck.py` *(swap to your firm's theme via `extract_theme.py` once available)*
- **Palette:** `#FFFFFF` bg | `#1E293B` ink | `#64748B` muted | `#0F4C81` single accent
- **Font:** `Calibri` (Regular + Bold only)
- **Sizes:** `24pt` title | `15pt` section/exhibit header | `12.5pt` body/table | `10pt` footer
- **Shadows / Cards:** Strictly flat (`effectRef idx="0"`), zero rounded accent-stripe boxes, no pills except those the layout library draws.

## 3. Data & Sources (Verified Only)
- **Primary dataset:** `<filename / report / date>`
- **Target / formula definitions:** `<e.g., 5% late-order target; Excess = max(late - 5% of orders, 0)>`
- **Open items (`[DATA NEEDED]` / `[SOURCE NEEDED]`):** `<list any missing owners, dates, or numbers; the audit reports these as DRAFT until filled>`

## 3b. Numbers That Answer the Question (Deck Loop step 2)
Write the 3 to 5 numbers that answer the question, with the arithmetic, before writing titles.
1. `<e.g., Network late rate 7.4% = 2,530 / 34,000>`
2. `<e.g., If North and South reach 5%: network rate 5.6% = (2,530 - 360 - 260) / 34,000>`
3. `<e.g., If all four late sites reach 5%: network rate 4.9%>`

## 4. Ghost Deck Storyline (Full-Sentence Titles in Order)
- **Structure:** `answer_first` | `story_arc` | `exception_report` | `reference` | `teaching`, because `<one-line reason>` *(see `references/brief-and-structure.md`; if the audience's view is not known, write Version A answer first and Version B story arc)*
1. `<Cover>`
2. `<Action title — one complete takeaway sentence>`
3. `<Action title>`
4. `<Decision / Ask closing title>`

- **Governing thought (answer + ask, one sentence):** `<...>`

- **Point to slide map:** `<must-cover point 1: slide 3>`, `<point 2: slides 4 and 5>`, `<slide 6: added>`
- **Approved by the user as text before building:** `yes, <date>` | `told to go straight through`

*Test: Reading titles 2..N in order must tell the entire argument with zero gaps. Run `critic_storyline.py` on the spec and fix every HIGH issue.*
