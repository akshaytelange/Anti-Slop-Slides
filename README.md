# anti-slop-slides

A portable, consulting-grade PowerPoint skill, automated auditor, and JSON-to-PPTX build pipeline that eliminates repetitive AI slide defaults. Built for business/work reports and executive decks.

Give it a brief, even a one-line one. It asks what the brief leaves out, chooses a structure, shows you the titles as text, and then builds two files from one spec: a pre-read to send and a presentation to show.

## How It Works (the Deck Loop)

`SKILL.md` runs these steps in order. Steps 4 to 6 repeat at most three times.

| Step | What happens |
|---|---|
| 1. Intake | Reads the brief and asks at most five short questions, each with a default, so "go with your defaults" is a full answer. Gaps are marked `[DATA NEEDED]`; numbers are never invented. |
| 2. Analysis | Works out the 3 to 5 numbers that answer the question, with the arithmetic, and tests the strongest alternative. |
| 3. Structure and storyline | Chooses a structure (answer first, story arc, report by exception, or lookup order), writes full-sentence titles, runs the storyline critic, then shows the text and waits for approval. |
| 4. Build | Picks each slide's layout from a catalog of 100 and builds the pre-read and the presentation. Flat 16:9, native Excel charts. |
| 5. Audit | Scores each deck 0 to 100 against the `FLOOR` / `REFLEX` / `FINISH` gates and cross-checks title numbers against the data. |
| 6. Design review | Renders every slide and reviews it as a designer would: where the eye goes, alignment, spacing, contrast. |
| 7. Fix and repeat | Fixes the deck, never the checks or the shared layouts. |
| 8. Report | Hands over both files with the title list, the audit status, open items and assumptions. |

*Helper utilities:* `csv_to_spec.py` (skip manual drafting from spreadsheets) and `extract_theme.py` (clone any company's font & accent color into `themes.json`).

---

## Core Features

### 1. Tiered Quality Gates & 31 AI Slide Tells
- **`references/rules-31-tells.md`** — Full catalog of 31 AI slide giveaways grounded in Analyst Academy's 100 AI vs. 100 real consulting slides comparison (including the top 5 diagnostic tells: eyebrows above titles, colon/em-dash title habits, production slips, bottom takeaway banners, and full-height edge strips).
- **`references/gates.md`** — Three-tier ship gating:
  - **`FLOOR` (hard block — never ships):** overlapping text boxes, out-of-bounds shapes, leftover placeholders (`xxx`, `Click to add`, `Lorem ipsum`), default chart labels (`Series 1`, `Chart Title`). Honest gap markers (`[DATA NEEDED]`, `[SOURCE NEEDED]`, `[XX]`, `TBD`) are open items in a draft and block only with `--final`.
  - **`REFLEX` (AI tropes):** eyebrows, colon/em-dash titles, bottom banners, edge strips, tinted cards with thick top/left stripes, banned buzzwords, inflated significance, bullet walls.
  - **`FINISH` (craft polish):** drop shadows (including hidden Office theme `effectRef` shadows), font/size/accent sprawl, bare proportional bars, RAG status wording (no redundant color words), waterfall connectors & centered labels, direct-labeled line charts with truncated Y-axis disclosure.

### 2. Explicit Design System (Boardroom Scale)
- **`references/design-system.md`** — Formal `16:9` (`13.333 × 7.5 in`) grid, `0.65 in` margins, `0.35–0.45 in` gutters, 25–35% whitespace target, and a boardroom-readable single-sans-serif scale:
  - Cover title: **`36 pt` Bold**
  - Slide action title: **`24 pt` Bold**
  - Section / exhibit heading: **`15 pt` Bold**
  - Body / table / bar labels: **`12.5–13 pt` Regular**
  - Footers / compact labels: **`10 pt` Regular**
  - Hero display metric: **`48–80 pt` Bold**
- **Pure flat discipline:** Zero drop shadows, zero rounded accent-stripe boxes, zero floating card grids, right-aligned table numbers, left-aligned body copy.

### 3. Per-Project Lock & `"The Brief Wins"`
- **`templates/DECK.md`** — Locks audience, **surface mode** (`Decide`, `Deep-Dive`, `Read`), palette, font, sources, and the ghost-deck storyline (full-sentence action titles in order) once so Slide 18 matches Slide 2.
- **`"The brief wins"`** — Official firm brand guidelines (e.g., approved corporate colors/fonts) always override generic anti-slop warnings.

### Chart sizing and evidence

Choose a full-width exhibit or a 70/30 chart and commentary layout for a line chart, waterfall or bar ranking. The builder accounts for the space taken by headings, notes and labels. [Compare the six examples](examples/charts/adaptive.json) or read the [chart design guide](references/chart-design.md) for optional evidence checks and live and standalone versions of the same story.

```bash
python scripts/build_deck.py examples/charts/adaptive.json --out out/adaptive.pptx
```

Existing charts keep their layout when the new fields are omitted. For existing projections, `forecast_from` is the last actual index. For new specs, use `first_forecast` for the first projected index. Both count from zero.

### 4. Chart and Table Builder (25 Flat Layouts + Firm Templates)
- **`scripts/build_deck.py`** draws the chart and table slides (the visual layouts are in the [layout library](#layout-library-and-the-two-versions)). It generates flat, zero-shadow `.pptx` decks with **optional firm `Slide Master` templates** (`--template firm.pptx --clear-template-slides`), native editable Excel charts where supported, and 25 consulting layouts:
  1. `cover` — Minimal cover (title + short metadata line)
  2. `exec_summary` — Argument ledger (question, claim, evidence, pulled-out number) with a decision zone at the foot; `pillars` for three parallel reasons
  3. `chart_table` — Sorted horizontal bar chart (`native_chart: true` for editable PowerPoint chart, or omit table for a clean single-bar exhibit) + matching-order padded table
  4. `dual_ranked` — Two independently sorted horizontal bar charts + optional target reference line
  5. `hero_metric` — Single dominant metric + asymmetric context column, optional `metric_bar` showing what the number is part of
  6. `comparison_table` — Full-width padded hairline-ruled table
  7. `timeline` — Flat milestone sequence with dates and owners; drawn to scale as a Gantt when steps carry `start`/`end`; `trigger` lines for undated steps
  8. `decision_ask` — Closing slide with concrete actions, owners, right-aligned **Due date** column, the ask under the actions, and optional `facts` or `criteria`
  9. `waterfall` — Native editable waterfall/bridge chart (plus signed negative-crossing fallback with `0` baseline & dashed step connectors), optional total-change `bracket` and disclosed broken axis (`axis_from`)
  10. `line_chart` — Native editable multi-series line chart with gaps, event labels and an optional `first_forecast` index
  11. `matrix_2x2` — Flat 2×2 prioritization matrix with smart non-overlapping labels
  12. `rag_matrix` — Flat status matrix with meaningful status words (`Ready`, `Follow-up`, `Blocked`) inside muted tinted cells
  13. `grouped_column` — Before-vs-After grouped vertical columns with direct labels and magnitude-shaded `% change` row
  14. `stacked_column` — Two-series stacked column chart with totals above bars and optional right-side CAGR callout
  15. `dumbbell` — Connected dot plot (`Before` gray → `After` accent) with outside labels and delta column
  16. `bullet` — Compact actual-vs-target scorecard with muted performance bands and auto-expanding scale
  17. `diverging_bar` — Centered Likert/sentiment stacked bar chart with outer totals and dashed focal-row highlight
  18. `harvey_matrix` — Flat vendor/option comparison matrix using vector Harvey balls (`0/25/50/75/100`)
  19. `swimlane` — Flat horizontal operating-model / process-flow swimlanes (up to 5 lanes and 8 steps, no branches)
  20. `driver_tree` — Flat horizontal value-driver / issue decomposition tree (`Root → L1 → L2`) with orthogonal connectors
  21. `agenda` — Numbered agenda with optional questions and page references; repeat with `current` as a section divider (decks of 8+ slides)
  22. `raci` — Activities × roles with R/A/C/I letters; the builder refuses any row without exactly one accountable person
  23. `line_panels` — Compare two to six trends with the same axes
  24. `time_matrix` — Look up exact values by period, with optional column highlights
  25. `diagram` — A flowchart, architecture or other diagram drawn with [cathrynlavery/diagram-design](https://github.com/cathrynlavery/diagram-design) in the deck's look (`scripts/diagram_profile.py`), placed under the standard header with alt text

- **Page furniture and exhibit craft (all optional):** a section tracker (`sections` + `section`), a status `sticker` such as "Preliminary", a one-line `lead` under the title, a `footnote`, on-chart `callouts`, and largest-first bar sorting by default. Every optional field is listed in **[`references/spec-fields.md`](references/spec-fields.md)**.

### 5. Automated Auditor + Partner Storyline Critic
- **`scripts/critic_storyline.py`** — Partner-level ghost-deck reviewer for JSON specs or `.pptx` files:
  - Scores argument strength `0–100` (`Partner-Ready` / `Tighten Storyline` / `Rewrite Argument First`).
  - Flags hedged verbs, unquantified titles, generic labels, compound two-claim titles, numeric-range-safe dash checks, layout pacing, missing pyramid openings, orphan Exec Summary figures, mixed currencies without FX notes, and missing closing owners/deadlines.
  - Flags redundancy and weak support: the same chart data on two slides, the same message in three titles, a recommendation that no evidence slide leads with, an overall status (on a RAG deck) that no title states, and an agenda page in a deck under 8 slides.
  - Lists the **claims to trace**: absences ("None"), absolutes, rankings and ratings made in words, which no number check can catch. Record where each comes from in the slide's `claim_basis`. It finds wording; it cannot judge whether a claim is true.
  - Never pushes an agent to invent numbers: titles on slides marked `[DATA NEEDED]`, on hypothesis decks, and on agenda/RACI pages are not asked for a number.
- **`scripts/audit_deck.py`** scans any `.pptx` and prints:
  - **`0–100` Anti-Slop Score** (`Consulting-Grade` / `Needs Polish` / `AI Slop Risk`)
  - **`Ship Status: READY | DRAFT (N open items) | REVIEW (N REFLEX) | BLOCKED (FLOOR)`**
    - `BLOCKED`: a production slip (overlap, off-slide shape, leftover `xxx` or `Click to add`). Exits non-zero.
    - `DRAFT`: the deck is clean, but `[DATA NEEDED]` / `[SOURCE NEEDED]` / `[XX]` / `TBD` gaps remain for the user to fill. They are listed as open items and cost no score. Add `--final` before presenting to treat them as blocking.
    - `REVIEW`: strong or some-signal AI tells remain (eyebrow, colon title, edge strip, banner, buzzwords). Add `--strict` to exit non-zero here too.
    - `READY`: only minor polish items, or none. The audit checks text against other text and painted shapes, including title rules. Geometry is approximate. Render and look at every slide before sending.
  - Use `--no-cover` when slide 1 is a content slide (a one-slide deck is always audited as content).
  - **Storyline printout** (all slide titles in order)
  - **Top 3 priority fixes**
  - **Empty lower area** check: flags a page whose bottom 40% or more is empty (closing asks, dividers and hero numbers are exempt)
  - **Title-vs-data math verifier** (flags numbers in slide titles not supported by body text, tables, or native chart series/sums)
  - Native chart hygiene, bullet walls, slide density, dashboard stat-tile rows, saturated accent-color sprawl, font/size sprawl, drop shadows (explicit or theme-inherited), and banned AI wording.
  - Edge strips and bottom banners are caught even when the shape uses the default theme fill (no explicit color).

### 6. Closed-Loop Visual QA, Sanitizer, CI & Automation
- **`scripts/render_slides.py`** — Multi-backend slide-to-PNG renderer (auto-detects PowerPoint COM → LibreOffice + PyMuPDF → Pillow wireframe fallback), plus **`--sheet`** to tile all slides into one labeled `contact_sheet.png` for 5-second visual review.
- **`scripts/fix_deck.py`** — Non-destructively strips direct XML and theme-inherited shadows (`--strip-shadows`), normalizes fonts (`--font Calibri`), and removes full-height edge strips (`--remove-edge-strips`).
- **`scripts/csv_to_spec.py`** — Profiles raw CSVs (`$`, `€`, `£`, `₹`, `%`, ranks, totals, `"Other (4 sites)"` reconciliation, `high-is-good` direction detection, and automatic **`dual_ranked`** slides) into ready-to-build JSON specs. Titles carry numbers, rates are volume-weighted when the CSV holds their numerator and denominator, and `--target` draws a target line instead of averages.
- **`scripts/extract_theme.py`** — Extracts dominant font, dark ink, and primary accent color from any real corporate `.pptx` reference deck directly into `themes.json`.
- **`tests/` + `.github/workflows/ci.yml`** — Regression suite on Ubuntu, Windows and macOS (Python 3.12, no LibreOffice needed) for every push and PR to `main`. It also builds, audits and critiques six reference briefs and both examples.
- **`themes.json`** — Includes 6 flat starter palettes: `white_teal` (default for decks built with the layout library), `warm_teal`, `neutral_slate` (default when `build_deck.py` is run directly), `violet_flat`, `executive_charcoal`, and `forest_ops`.
- **`scripts/check_skill_files.py`** — Tells whether a deck run changed the skill's own checks or shared layouts, which it must never do to make a deck pass.

---

## Brief Intake and Structure Choice

A thin brief is the usual case, so the skill does not guess. `references/brief-and-structure.md` holds nine questions ranked by how much the answer changes the deck; the skill asks at most five and takes stated defaults for the rest. It then checks your points for coverage (why, what, how, how much, who, what next), for what the audience would push back on, and for claims nobody has confirmed.

The structure is chosen from the brief and stated in one line so you can overrule it:

| Structure | Use it for |
|---|---|
| `answer_first` (default) | A decision or funding request, or any informed audience |
| `story_arc` | An audience that is new to the problem or likely to resist |
| `exception_report` | A routine update, steering committee or monthly review |
| `reference` / `teaching` | A document to look things up in, or training |

When there is a decision and the audience's view is unknown, it writes two storylines on the same facts and asks which to build. Nothing is built until you approve the titles as text, unless you say to go straight through.

## Layout Library and the Two Versions

The skill picks each slide's layout from a catalog of 104 (80 visual layouts drawn as editable shapes, 24 chart and table layouts) and creates a new one under `layouts/custom/` when none fits. See `layouts/CATALOG.md`, `layouts/gallery.png` and `references/layout-library.md`. `references/consulting-layout-coverage.md` maps the slide types consulting firms use to these layouts.

Every brief is built in two versions from one spec (`references/two-versions.md`):

- **Pre-read:** written in full, so a reader with no presenter understands every slide.
- **Presentation:** the same slide and the same picture with fewer words in larger type. The lead, the note and the detail lines move to the speaker notes. Same facts, same numbers.

```bash
python3 layouts/build_layouts.py suggest "how does it work step by step" --items 5   # rank layouts for a question
python3 layouts/build_layouts.py limits chevron_flow                # what each field holds, in both versions
python3 layouts/build_layouts.py check examples/two_versions_spec.json   # fit, accents, numbers, both versions
python3 layouts/build_layouts.py both examples/two_versions_spec.json out/deck.pptx   # deck-pre-read.pptx + deck-presentation.pptx
python3 layouts/build_layouts.py coverage spec.json --brief brief.md  # the brief's points, steps and figures against the slides
python3 layouts/build_layouts.py theme my_firm --accent "#1F3A8A"   # recolour every layout
```

Decks built this way use the `white_teal` theme unless the spec or `--theme` names another. Colours and fonts are linked to the PowerPoint theme, so a finished deck can be recoloured in PowerPoint with Design > Variants > Colors.

### Assumed figures, only on request

The skill never invents numbers. The one exception is a user who asks for assumed figures, for a test deck or a draft before the data exists. Set `"assumed_figures": true` on the deck and `"assumed"` on each slide: the footer then reads "Illustrative figures: assumed, not measured." in both versions, an appendix after the last slide of the pre-read lists each assumed figure once (the presentation keeps the list in its speaker notes, so it still ends on the ask), and the audit keeps the deck at `DRAFT` until real figures replace them.

### Design review

`scripts/design_review.py deck.pptx --out review/` renders every slide, writes a squint sheet (each slide beside a blurred copy) and prints `RULE` lines for exact rules that are broken (text sizes, contrast, the 8 px grid, title position) and `LOOK` lines for where to use judgement. It is a list of where to look, not a score; `references/design-review.md` has the eight questions to answer for each slide.

## All Entry Points

| Entry Point | Where to Use It | Files Used |
|---|---|---|
| **1. Antigravity / AI Coding Agents** | Antigravity, Claude Code, Cursor, Codex, Gemini CLI, Windsurf, Copilot | `SKILL.md` (place folder in `~/.agents/skills/anti-slop-slides/`) |
| **2. Web AI Tools (No Python)** | Microsoft 365 Copilot, ChatGPT, Claude web | `references/copilot-prompt.md` (+ `design-system.md` / `gates.md` optional) |
| **3. Standalone Python CLI** | Any terminal with Python + `python-pptx` | `scripts/*.py`, `themes.json`, `examples/*.json` |
| **4. Manual PowerPoint QA** | Locked-down corporate laptops | `references/checklist.md`, `examples_pptx/*.pptx` |

### Agent Command Modes (inside `SKILL.md`)
| Mode | Example Prompt | What Happens |
|---|---|---|
| `engagement` | *"Plan the engagement"* | Writes a short plan in `DECK.md` from `templates/ENGAGEMENT.md` — no slides yet |
| `storyline` | *"Draft the storyline for a Q3 ops deck"* | States the structure chosen, then lists full-sentence action titles in order (`DECK.md`) — no slides yet |
| `build` | *"Build a deck from this CSV / raw notes"* | Runs the whole Deck Loop: intake questions, analysis, structure and storyline, approval of the titles as text, both versions, audit, design review, report |
| `audit` | *"Audit these slides / this `.pptx`"* | Runs `audit_deck.py` (or visual rubric for screenshots) and reports `FLOOR / REFLEX / FINISH` |
| `distill` | *"Simplify this crowded slide"* | Cuts clutter, boxes, and word count; enforces one message per slide |
| `clarify` | *"Rewrite these titles and copy"* | Replaces labels, buzzwords, and colon/em-dash titles with plain active sentences |
| `polish` | *"Run final QA before sending"* | Runs `fix_deck.py`, `audit_deck.py`, and `render_slides.py` |
| `redesign` | *"Overhaul this AI-slop deck"* | Runs staged passes: `data check → copy → layout → spacing → color → typography` |
| `study` | *"Match this sample `.pptx` theme"* | Runs `extract_theme.py` to update `themes.json` |

---

## How to Use It (Step-by-Step)

### Setup
```bash
# Optional: install dependencies for Python scripts
pip install python-pptx pillow numpy pymupdf
```
To enable automatic discovery in Antigravity or other compatible agents, copy this repository folder to:
- **Windows:** `C:\Users\<YOU>\.agents\skills\anti-slop-slides\`
- **Mac / Linux:** `~/.agents/skills/anti-slop-slides/`

### 1. Build a Deck from a JSON Spec
```bash
# Any deck: both versions, visual and chart slides in one spec
python3 layouts/build_layouts.py both examples/two_versions_spec.json out/deck.pptx

# Chart-only spec, one file
python scripts/build_deck.py examples/q2_showcase_v2_spec.json --out my_deck.pptx --theme neutral_slate
```
Switch palettes anytime with `--theme`:
- `white_teal` (default for `build_layouts.py`) and `warm_teal`
- `neutral_slate` (default for `build_deck.py`, `#0F4C81`, Calibri)
- `violet_flat` (flat `#6D28D9`, Arial)
- `executive_charcoal` (`#1E40AF`, Calibri)
- `forest_ops` (`#14532D`, Calibri)

### 2. Turn a Raw CSV into a Consulting Deck
```bash
python scripts/csv_to_spec.py examples/q2_delivery_data.csv --out spec.json --title "Q2 Delivery Review" --audience "Ops Leadership" --period "Q2 2026" --target 5
python scripts/build_deck.py spec.json --out q2_deck.pptx --theme neutral_slate
```

### 3. Audit & Score Any `.pptx`
```bash
python scripts/audit_deck.py my_deck.pptx
python scripts/audit_deck.py my_deck.pptx --json
python scripts/audit_deck.py my_deck.pptx --allow tracker --allow appendix  # optional, see references/gates.md
python scripts/audit_deck.py my_deck.pptx --final   # open items ([DATA NEEDED]) now block
python scripts/critic_storyline.py spec.json         # storyline critic on the spec, before building
```

### 4. Sanitize an Existing Messy / AI-Generated `.pptx`
```bash
python scripts/fix_deck.py messy.pptx --out cleaned.pptx --font Calibri --remove-edge-strips
```

### 5. Render Pixel-Exact PNG Previews for Visual QA
```bash
python scripts/render_slides.py my_deck.pptx --out previews/
python scripts/render_slides.py my_deck.pptx --out previews/ --wireframe  # Force Pillow preview
```

### 6. Match an Official Company Template Later
```bash
python scripts/extract_theme.py company_sample.pptx --name company_official
python scripts/build_deck.py spec.json --out branded.pptx --theme company_official
```

---

## Repository Structure
```text
Anti-Slop-Slides/
├── SKILL.md                          # Main skill instructions & command modes
├── SETUP.md                          # Portable setup guide
├── CONTRIBUTING.md                   # How to report a break or send a fix
├── CHANGELOG.md                      # What changed, release by release
├── LICENSE                           # MIT
├── themes.json                       # Swappable flat palettes
├── skill_files.json                  # Fingerprints of the checks and shared layouts
├── templates/
│   ├── DECK.md                       # Per-project design & storyline lock
│   └── ENGAGEMENT.md                 # Optional engagement plan
├── layouts/
│   ├── CATALOG.md, catalog.json      # Every layout: the question it answers and what it holds
│   ├── build_layouts.py              # both / build / check / suggest / limits / coverage / assumptions / theme
│   ├── checks.py                     # What the slides say against their titles and the brief
│   ├── library*.py, modes.py, kit.py # The visual layouts, their presentation versions, drawing functions
│   ├── custom/                       # Layouts added when none fits
│   └── gallery.png                   # A picture of every layout
├── references/
│   ├── gates.md                      # FLOOR / REFLEX / FINISH quality gates
│   ├── rules-31-tells.md             # 31 AI slide tells & banned words
│   ├── design-system.md              # 16:9 grid, spacing & boardroom font scale
│   ├── storyline-and-charts.md       # SCQA, action titles & chart matrix
│   ├── brief-and-structure.md        # Intake questions, checks on the brief & structure choice
│   ├── layout-library.md             # Picking a layout, adding one, changing colours
│   ├── two-versions.md               # Pre-read and presentation rules
│   ├── consulting-layout-coverage.md # Consulting slide types and the layout that covers each
│   ├── design-review.md              # Eight questions for every rendered slide
│   ├── data-storytelling.md          # Six data-storytelling lessons behind the chart rules
│   ├── chart-design.md               # Adaptive chart sizing, evidence checks, storyboards
│   ├── spec-fields.md                # Optional JSON spec fields & new layouts
│   ├── checklist.md                  # Before-you-present QA checklist
│   └── copilot-prompt.md             # Copy-paste prompt for Copilot / ChatGPT / Claude
├── scripts/
│   ├── build_deck.py                 # Chart & table builder: 25 layouts, native charts
│   ├── audit_deck.py                 # 0-100 scorer, ship gates & math verifier
│   ├── fix_deck.py                   # Shadow, font & edge-strip sanitizer
│   ├── render_slides.py              # PowerPoint COM / LibreOffice / Pillow renderer
│   ├── csv_to_spec.py                # CSV -> JSON spec profiler
│   ├── critic_storyline.py           # Partner storyline critic (JSON or PPTX)
│   ├── design_review.py              # Renders, squint sheet, RULE and LOOK lines
│   ├── decision_review.py            # Spec-only checks on a decision deck
│   ├── storyboard.py                 # Live and standalone decks from one storyboard
│   ├── check_skill_files.py          # Did a deck run change the checks or shared layouts?
│   ├── extract_theme.py              # Reference PPTX -> themes.json extractor
│   └── build_starter_deck.py         # Standalone starter generator
├── examples/                         # Synthetic CSV & JSON specs
├── examples_pptx/                    # Verified synthetic demo decks
├── tests/                            # Regression suite (run in CI on 3 OSes)
└── review/                           # Review evidence: six briefs, before/after renders, scorecard
```

---

## Found a Slide It Gets Wrong?

Break it and tell me. Open an issue with the **It broke** template: attach the `.pptx` (or a screenshot), the command you ran, and what the auditor said versus what you expected. Missed slop and false alarms are both useful. Fixes are welcome as pull requests. See [CONTRIBUTING.md](CONTRIBUTING.md).

## Credits & License

- The 31-tell catalog summarizes Analyst Academy's *Remove the AI slop from your decks* analysis. This project is independent and not affiliated with or endorsed by Analyst Academy.
- All example data is synthetic.
- Code and docs are released under the [MIT License](LICENSE).
