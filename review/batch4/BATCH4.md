# Batch 4: D1 finish, cross-OS CI, agenda and RACI (approved)

All images are real LibreOffice renders. In each before/after image the left side is the Batch 3 code (commit f73ab42) and the right side is the new code in the working tree.

- **Specs.** The waterfall fix uses the same spec on both sides. The decision and hero fixes use the v4 spec: v3 plus brief 5 `criteria` and a third block on brief 6 S4. No title changed.
- **Agenda and RACI have no "before".** The Batch 3 code refuses these slide types (`ValueError: Unsupported slide type 'agenda'`), so their image shows the new renders only. The probe deck is synthetic: `specs/probe_agenda_raci.json`.

## What changed

| Item | Change | Files |
|---|---|---|
| D1 finish | • **Waterfall headroom.** The axis ran 18% above the tallest bar on every waterfall. Now the headroom is what the labels need: about 4%, more when a thin bar carries its label near the top.<br>• **Decision `criteria`.** Up to three short text columns under a heading, for a closing page with no data to restate. When `facts` are also given, `facts` win. If neither fits, the builder warns and draws nothing.<br>• **Hero balance.** Without a `metric_bar`, the number block is centred in the exhibit area. On every hero slide, the right-hand block stack is centred when it does not fill the height. | scripts/build_deck.py, tests |
| CI | • `ci.yml` runs on Ubuntu, Windows and macOS, with Python 3.12, python-pptx, Pillow and unittest only (no LibreOffice).<br>• A second step builds, audits and critiques the six briefs and both examples. A deck that audits as BLOCKED fails the job.<br>• CI runs on pushes to `main` and `improve/**`, on PRs to `main`, and on manual dispatch.<br>• **Windows console fix:** every script now replaces characters the console cannot show instead of crashing. | .github/workflows/ci.yml, scripts/*.py, tests |
| Agenda, RACI | **New `agenda` layout.**<br>• Numbered rows that share the page, with an optional question line and page reference.<br>• Items default to the deck's `sections`.<br>• With `current`, the same page becomes a section divider: the next part stays in ink, the others turn muted.<br>• More than 7 items is refused.<br>**New `raci` layout.**<br>• Activities down the side and 2 to 6 roles across, with plain letters, A in bold and one legend line.<br>• The builder refuses a row with no A, two A's, an unknown code or a missing cell.<br>**Critic changes.**<br>• Agenda and RACI titles are not asked for numbers.<br>• Cover, agenda, then exec summary counts as answer-first.<br>• A new LOW check flags an agenda page in a deck under 8 slides.<br>**SKILL.md.** The Raw Text → Layout Selector gains rows for `agenda` (8+ slides or a workshop; a sentence title, never "Agenda") and `raci` (only roles the notes name, never invented owners). The `decision_ask` row mentions `facts` and `criteria`. | scripts/build_deck.py, scripts/critic_storyline.py, SKILL.md, tests |

## The Windows bug this batch found

Before writing the CI, I forced a cp1252 console on Linux (`PYTHONIOENCODING=cp1252`, the usual Windows code page) and ran every script on a deck whose titles contain "→", "₹", "≥" and "✓".

| Command | Batch 3 code | New code |
|---|---|---|
| `build_deck.py` | exit 0 | exit 0 |
| `audit_deck.py` (text) | **exit 1, UnicodeEncodeError** | exit 0 |
| `audit_deck.py --json` | exit 0 | exit 0 |
| `critic_storyline.py` on .json or .pptx (text) | **exit 1, UnicodeEncodeError** | exit 0 |
| `fix_deck.py`, `extract_theme.py --dry-run`, `csv_to_spec.py` | exit 0 | exit 0 |

The fix: each script's `main()` sets the console streams to `errors="replace"`, so such characters print as "?". The JSON output, the .pptx and every file are unchanged. A new test, `test_batch4_clis_survive_a_cp1252_console`, reproduces this on every OS.

No file read or write in `scripts/` lacks `encoding=`: I checked every `open`, `read_text` and `write_text`.

**Not yet verified: the Windows and macOS jobs themselves.** This container cannot run them. GitHub Actions runs them on the first push to this branch, which happens only after you approve. I will report the result, including any failure.

## Images

| File | What it shows |
|---|---|
| `before_after/d1z_waterfall_gap.png` | Brief 2 S4: chart meets its heading (same spec) |
| `before_after/d1z_decision_criteria.png` | Brief 5 S6: what the pilots must measure |
| `before_after/d1z_hero_balance.png` | Brief 6 S4: number centred, three blocks spread |
| `before_after/new_agenda_raci.png` | New layouts: agenda, agenda as divider, RACI, closing page (probe deck) |

## Regression checks

**Builds and audits.**
- I built every v0, v1, v2, v3 and v4 spec, both examples and the probe specs with the old and the new code. The only build failure is the expected one: the old code on the agenda/RACI probe.
- Audits are identical, old vs new, on every deck that both versions can build.
- All v4 briefs audit 100 DRAFT (open items 8 / 5 / 7 / 7 / 4 / 6). The probe audits 100 READY in all four themes.

**Pixel diff, old code vs new code.** Only waterfall and hero slides changed:

| Change | Slides |
|---|---|
| Waterfall | brief 2 S4 (every version), showcase S3, delivery S5 |
| Hero | brief 4 S3 (every version), brief 6 S4 (v1 to v4), v0 brief 3 S4 |
| v4 spec additions | brief 5 S6 (criteria) |

Every changed slide was checked by eye.

**Critic, old vs new.** Identical on every deck: v0 to v4, the examples and the six ChatGPT decks. The only exception is the new probe: 84 → 92. Its agenda titles are no longer flagged; it gains "Agenda in a short deck", plus the existing "Pyramid opening", since the probe has no exec summary.

**CLI.**

| Command | Result |
|---|---|
| `build_deck.py` with all four themes | builds |
| `audit_deck.py` plain / `--final` / `--json --strict` | exit 0 / 1 (DRAFT, expected) / 0 |
| `critic_storyline.py --json` | keys unchanged |
| `critic_storyline.py` on a .pptx | exit 0 |
| `fix_deck.py` | exit 0 |
| `render_slides.py --wireframe --sheet` | exit 0 |
| `csv_to_spec.py --target 5` | exit 0 |
| `extract_theme.py --dry-run` | exit 0 |
| `build_starter_deck.py --help` | exit 0 |

**CI step run locally.** The CI build-audit-critique step, run locally with bash, exits 0 and writes 24 files.

**Tests.** 24/24 pass. Three tests are new:
- `test_batch4_d1_finish_waterfall_headroom_criteria_and_hero_balance`
- `test_batch4_agenda_and_raci_layouts`
- `test_batch4_clis_survive_a_cp1252_console`

No existing test changed.

## Partner red-pen on v4 (same reviewer, same standard)

| Brief | v3 | v4 | Cleared in v4 | Still open |
|---|---|---|---|---|
| 1 | 6 | 6 | none | owners and dates; North capacity cost; accent on a table cell; and the rest |
| 2 | 6 | 5 | gap between the waterfall heading and the plot | one-off costs; route optimisation unmapped; and the rest |
| 3 | 4 | 4 | none | decision conditional on missing data; owners and dates |
| 4 | 5 | 5 | none | meeting date; Procurement impact unknown; owners |
| 5 | 4 | 3 | empty lower half of the decision slide | High/Low text where Harvey balls fit; owners |
| 6 | 4 | 4 | none (balanced now, but still no exhibit behind the hero number) | weak hero exhibit; owners |
| **Total** | **29 / 32 = 0.91** | **27 / 32 = 0.84** | | |

These counts are my judgement as reviewer.

## Archetypes

| Archetype | Before | Now |
|---|---|---|
| RACI | No | **Yes** (`raci`) |
| Agenda / tracker | Partial | **Yes** (tracker from Batch 2, plus the `agenda` page and divider) |
| **Total** | 6 full + 3 partial | **8 full + 2 partial** (issue tree and appendix table still partial) |

## Honest notes

- **Brief 6's hero comment is not cleared.** Balancing the page is not the same as giving the number an exhibit, and the brief gives no breakdown to chart.
- **The undated timeline and exec summary are unchanged.** Batch 3 handled them, and I found nothing more to do on them without inventing content.
- **The agenda divider shows headings only.** It inherits the deck's section names. Question lines appear only when `items` are given.
- **The hero centring moves every existing hero slide.** The number moves 0.55 in down when there is no bar, and the right-hand blocks are centred. All audits stay identical.
- **The Windows fix may hide characters.** It stops the crash; a cp1252 console still shows "?" for characters it cannot display. The output files are unaffected.
