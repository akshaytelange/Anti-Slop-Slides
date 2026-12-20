# Can I send this to the steering committee?

**Use the skill to draft a short decision deck. Keep a human on the release decision.** On three matched briefs the median audit rose from 88 to 100. All three ordinary decks were already READY. The skill made the recommendation, evidence and deadline easier to follow, but the audit also passed four covers with a rule through the title and a chart with no visible observation. The fixes remove those failures. For a dense appendix, branded template, monthly dashboard or crowded exhibit, check the rendered pages and source arithmetic before sending. No human perception result is available yet.

## Pre-PR corrections and latest rerun

| Check | Previous run | Latest run |
|---|---|---|
| launch_dependencies_redesign | 34 BLOCKED | 94 READY |
| Committed neutral_slate_starter | 85 BLOCKED | 100 DRAFT, three open items |
| Six briefs READY | 24/24 | 24/24 |
| Pressure outputs READY | 16/21 | 17/21 |
| Combined first build | 40/45 (88.9%) | 41/45 (91.1%) |
| Observed pressure defects that pass | 3/8 | 4/8 |
| Fast regression suite | 52 passed | 64 passed in 28.64 s |

The higher READY rate reflects a change to the audit. All 95 pressure-run slide PNGs were byte-identical to the prior run. The executive summary still has crowded copy, but its pale row separators no longer trigger FLOOR. The matrix still blocks on overlapping text. The previously observed eight defective pages include four that block (chart table, decision ask, timeline and matrix) and four that pass (executive summary, Harvey headers, swimlane and eight-series chart).

Light rules under 0.03 inches with explicit RGB brightness of at least 210 on a 255 scale are ignored for text-to-shape collisions. Unknown colors and dark rules remain eligible. The launch gridline is 0.00694 inches wide and #E2E8F0. Its four hits disappeared. The starter was regenerated and a LibreOffice render confirmed the 4% label clears the target line. Both shipped files now have dedicated regression coverage.

Both CLIs handle package errors only during the input read. Regression tests inject KeyError and ValueError into processing to ensure they surface. Invalid, encrypted and template inputs still fail cleanly. All nine historical CI specs built and audited without FLOOR. The cold 80-slide run took 0.493 s at 42.25 MiB. See [corpus results](corpus/followup.json) and [pressure results](corpus/followup-build.json).

Default clean false alarms remain 5/34. All five opt-in conventions together give 0/34 slide findings with one separate palette warning. The three-brief +12 is measured by the skill's own auditor. Human votes remain pending.

## Previous geometry and convention rerun

The new geometry check flags #29 as FLOOR when text intersects a painted shape. The existing text-to-text test still runs. READY retains its original meaning. Text reports end with “Render and look at every slide before sending.”

| Measure | Previous branch | Current branch |
|---|---|---|
| Original six cover files flagged | 0/6 | 6/6, including the four visible collisions |
| Rebuilt briefs READY | 24/24 | 24/24 |
| Hostile outputs READY | 17/21 | 16/21 |
| Combined first-build rate | 41/45 (91.1%) | 40/45 (88.9%), below 90% |
| Clean false alarms, default | 5/34 | 5/34 |
| Clean false alarms, all five conventions opted in | unavailable | 0/34 at slide level, one deck-level palette warning |
| Slop pages missed | 0/9 | 0/9, unchanged with exceptions |
| Ghost S6, draft / final | TBD only | [XX] and TBD both listed / both blocked |
| Matched audit lift | +12 | +12 |
| Fixer losses and Office failures | 0 | 0 across 43 synthetic and six private files |
| Cold audit | 0.621 s, 41.78 MiB | 0.524 s, 42.24 MiB |
| pytest | 43 passed | 52 passed in 23.94 s |

The lower READY rate reflects a newly detected collision in the overloaded executive summary. Seven other hostile render defects remained, of which Harvey headers, swimlane headings and indistinguishable series still passed. All 95 generated slide PNGs matched the previous pressure run byte for byte. Human perception remains pending. The previous table below preserves historical measurements.

**Scope and limitations.** The check uses approximate bounds for short runs, tolerances for native chart gutters, and stacking order for background labels. It caught two extra old covers whose boxes intersected despite no visible glyph damage. It can miss rotated objects, diagonal lines, inherited content, small intersections and text extending beyond its box. It also revealed a starter target line crossing a value. The starter now clears it. Hero copy boxes and the broken-axis disclosure have dedicated space. All nine CI fixture specs built, audited and ran through the critic locally, including Batch 5. CI now installs pytest and runs it across the tests directory on stress pushes.

Exceptions are off by default. Repeat `--allow tracker --allow sticker --allow appendix --allow rag --allow dashboard` as appropriate. Matching uses content and placement, independent of page numbers. Each has a positive and negative regression. The original clean_RAG page has three unheaded colored bullets, so it retains #25. The separate workstream/status column regression qualifies. Exceptions cannot override FLOOR. See [matching criteria](../references/gates.md), [opt-in results](corpus/conventions.json), [current corpus](corpus/approved.json) and [current builds](corpus/approved-build.json). The draft corpus still counts #29 as absent on the ghost page because open items have no score cost. The separate final audit verifies both blocks.

## Original scorecard

Measured on Windows with Python 3.13, starting at edef33e. The [plan](STRESS_TEST_PLAN.md) preceded generation. Each defect count below counts affected slides once within its set. The six briefs and 24 pressure inputs are separate from the labelled corpus.

| Measure | Bar | Main | Patched |
|---|---|---|---|
| Clean median and range, 34 single pages | ≥85 | 100 (85–100) | 100 (85–100) |
| Clean slides with findings | ≤10% | 5/34 (14.7%) | 5/34 (14.7%) |
| Slop median and range, three decks | ≤50 | 0 (0–0) | 0 (0–0) |
| Slop slides missed entirely | 0 | 0/9 | 0/9 |
| Recall on slop for 19, 12, 29, 30, 31 | ≥80% each | 3/3, 6/6, 6/6, 3/3, 3/3 | same |
| First build, six briefs | ≥90% READY | 24/24 | 24/24 |
| First build, pressure outputs | ≥90% READY | 17/21 | 17/21 |
| Visible defects, briefs and pressure separately | 0 | 4 and 11 | 0 and 8 |
| Title math errors and rank reversals | 0 | 0 and 0 | 0 and 0 |
| Unexpected build exceptions / explicit rejections | 0 unexpected | 1 / 2 | 0 / 3 |
| Fixer content loss | 0 | 2 shapes on 1 of 43 synthetic decks | 0/43 |
| Office open, chart preservation, second pass identical | 100% each | 43/43 each | 43/43 each |
| Matched median audit lift | positive | +12 | +12 |
| Human AI vote reduction | ≥20 pp, within 10 pp of recreations | pending | pending |
| Cold audit, 80 slides | <10 s, <512 MiB | 0.481 s, 41.53 MiB | 0.621 s, 41.78 MiB |
| CLI errors without tracebacks, audit and fix | 6/6 | 0/6 | 6/6 |
| Extracted font and accent | 5/5 | 5/5 | 5/5 |
| Fast pytest suite | <120 s | prior review used different tests | 43 passed in 16.69 s |

The 41/45 combined first-pass rate is 91.1%. Counting rejected inputs as unsuccessful would give 41/48. READY means no FLOOR, REFLEX or open item on that page. A FINISH warning is allowed. One cold run per version under different concurrent load cannot establish a performance regression. The timing deck has short, repeated text.

## What the skill bought

| Same input, four slides | Ordinary python-pptx | Skill | Change | Critic with skill |
|---|---|---|---|---|
| Monthly steering | 88 READY | 100 READY | +12 | 92 |
| Cost diagnostic | 88 READY | 100 READY | +12 | 92 |
| Market entry | 88 READY | 97 READY | +9 | 92 |

The ordinary version used title and content placeholders, a native chart, concentration and next steps. The skill used a recommendation, ranked bars, cumulative totals and a dated ask. The ordinary version lost points on generic headings and the closing keyword check despite naming a responsible function and date. The market page lost three points because the shape-based bars sum to 1,000 across four rows. The evidence heuristic tries pairs and triples. It cannot certify arithmetic. Briefs 4–6 also scored 100 READY with critic scores 92, 92 and 100. No HIGH critic issues on the six specs.

This is a **same-operator template comparison**. The operator had already read the skill and authored both render paths. The prompts share a four-slide structure, the first three analyses use similar data, and the skill's own auditor rewards its conventions. No independent unprimed model was available. The +12 measures this workflow on these inputs. It cannot quantify time saved, perceived authorship or general consulting quality. [Mode requests and responses](AGENT_EXERCISES.md) include two per mode. The manual cases are simulations, with no observed live intake or independent second agent. The written responses were held constant for the rerun.

The [prior scorecard](../review/SCORECARD.md) ended with six 100 DRAFT decks, 4–8 gaps each, critic 70–100 and passing title reads. These new briefs supply owners and dates and use narrower decisions. Five perfect scores and one 97 with no gaps are consistent with the earlier warning about interpreting a 100. The six ignored private decks had median 82, four READY and six successful fix, reopen and repeat checks in both runs. Their contents, paths and individual scores are excluded. They have no independent tell labels.

## Findings by shipping impact before the approved follow-up

| Severity and evidence | Cause | Action and effort |
|---|---|---|
| Blocks shipping · edge_Δ review S8 | is_edge_strip treated any tall narrow fill as decoration. Lost “Q” and a direction arrow. | Fixed in d280bc5. Preserve text, links and nonrectangles. Small. Empty rectangular content can still resemble decoration. |
| Blocks shipping · dual_ranked S1, line_chart S1 | add_bars skipped negative fills and native axes began at zero. One observation has no segment. | Fixed signed scale and marker in 74e71bc and ad2c4cf. Medium. |
| Blocks shipping · skill1/3/4/6 S1, hero_metric S1 | Fixed rule and subtitle coordinates, fixed 80 pt number. | d2e5721 and a5be6a2 reserve wrapped title space and fit the number. Small. Width estimates depend on font metrics. |
| Blocks shipping · chart_table, decision_ask, exec_summary, harvey_matrix, matrix_2x2, swimlane, timeline and eight, each S1 | Fixed row pitches, small headers or coincident points. The 25 bar labels merge, action rows collide, summary rules cross copy, criteria and lane headers touch rules, 15 matrix labels coincide, steps overlap and eight series share an indistinguishable endpoint. | Open. Preflight text widths and capacities, split crowded rows, require an explicit tie treatment. Medium to large. Exec summary, Harvey, swimlane and eight still pass READY. |
| Blocks automation · missing.json, broken.pptx, locked.pptx, sample.potx | float(None) or package loader exceptions escaped. | 25444df and 2037257 return actionable CLI errors. Small. Template conversion and password entry remain unsupported. |
| Misleads · edge_master, edge_layout, edge_diagram S1 and edge_Δ review S1–3 | Slide traversal misses inherited artwork, diagram parts, raster copy and cells as tiles. | bc099c9 handles grouped siblings. Add inherited visibility checks and diagram text traversal, then flag uninspectable image content for human review. Medium to large. |
| Misleads · skill3 S2 and edge_Δ review S6 | Limited sum search, skipped closing-page title math and no bracketed XX match. | Tie claims to source fields and distinguish draft gaps from leftovers. Medium. |
| Cosmetic or unnecessary rework · clean_tracker, clean_sticker, clean_illustrative, clean_dashboard, clean_appendix, clean_RAG S1 | Location, shape count, word count and deck palette thresholds lack brief context. | Seek approval for explicit exceptions. Small to medium. |

Render counts use visual review of LibreOffice contact sheets and selected full-size images, including changed pages. They are conservative observations, not exhaustive pixel checks. The eight surviving pressure failures above plus the signed bar, isolated point and currency split give 11 before. The remaining probes covered the 30-word cover, table wrapping, tied and zero values, percentages above 100, negative bridge (3 − 8 = −5), columns, bullet, dumbbell, diverging bars, RAG and tree. The invalid agenda and RACI were correctly refused. Rank and title tests read saved shapes against CSV and dates against the supplied briefs. Most pressure titles deliberately have no numbers. The numeric title result is limited to those specific checks. See [before](corpus/pre-build.json) and [after](corpus/final-build.json).

## Original auditor evidence and all disagreements

The [manifest](corpus/manifest.json) describes 138 slides including one unsupported template. The 137 readable pages span 43 decks. Two additional files test invalid and encrypted packages. Clean and slop distributions are deck scores. Comparing short decks to three-page decks favors the short ones because deductions accumulate. Nine clean pages use the builder's own renderers. The three slop decks repeat a small number of defects deliberately, two with essentially the same structure. The perfect top-five result has small, correlated denominators.

[Main measurements](corpus/pre.json) and [patched measurements](corpus/final.json) give each cohort's counts in the order true positive, false positive, false negative, precision, recall. Null means undefined. Each slide contributes at most once per tell ID. The differences list preserves every mismatched slide and its findings. Pooling all readable slides gives the following final values. Only #28 changed.

| Tell | TP / FP / FN | Precision | Recall |
|---|---|---|---|
| 1 | 0 / 3 / 0 | 0% | — |
| 2 | 0 / 0 / 7 | — | 0% |
| 3 | 0 / 0 / 3 | — | 0% |
| 4 | 4 / 0 / 1 | 100% | 80% |
| 5, 17 each | 0 / 0 / 1 | — | 0% |
| 7 | 3 / 1 / 0 | 75% | 100% |
| 8 | 8 / 0 / 0 | 100% | 100% |
| 9 | 0 / 0 / 4 | — | 0% |
| 11 | 3 / 0 / 0 | 100% | 100% |
| 12 | 7 / 0 / 0 | 100% | 100% |
| 13 | 2 / 0 / 0 | 100% | 100% |
| 15 | 3 / 1 / 0 | 75% | 100% |
| 19 | 3 / 3 / 1 | 50% | 75% |
| 24 | 4 / 0 / 0 | 100% | 100% |
| 28 | 3 / 2 / 1 | 60% | 75% (50% before) |
| 29 | 7 / 0 / 1 | 100% | 87.5% |
| 30 | 3 / 0 / 1 | 100% | 75% |
| 31 | 3 / 1 / 1 | 75% | 75% |

No slide-level denominator for 6, 10, 14, 16, 18, 20–23 or 25–27. Deck findings are separate. Only clean_RAG triggered deck-level #25 for its three status colors. It did not trigger #27. Counting that deck warning against its only slide raises the clean rate to 6/34 (17.6%).

| Slides | Extra or missing signal and code explanation |
|---|---|
| clean_tracker, clean_sticker, clean_illustrative S1 | Extra #19. is_margin_furniture exempts the top right only. |
| clean_appendix and clean_dashboard S1 | Extra #7 from body_word_count over 140 including cells. Extra #28 from the row of four filled numeric shapes. |
| slop_0, slop_1 and slop_2 S1 | Miss #2, #3 and #9. No icon, glow or centered-layout classifier. slop_0 also misses #5 and #17 for the same grid and gets extra #28 because find_stat_tile_rows starts at three. |
| All three slop decks S2 | Miss #2. Paragraph counting finds the wall but ignores emoji. |
| All three slop decks S3 | Extra #1. GENERIC_TITLES explicitly includes the ending. This is a reasonable secondary finding omitted from the label. |
| edge_Δ review S1 | Miss #2 and #9 as above. Former #28 miss fixed by inspecting each group's children. |
| Same deck S2, S3 | Miss #30 in image pixels and #28 in table cells. shape_text lacks OCR and the tile detector requires separate filled text shapes. |
| Same deck S6 | Miss #29 for [XX]. PLACEHOLDER_PATTERNS begins at three Xs. TBD is an open item and becomes FLOOR under --final. |
| Same deck S8, S10 | Extra #31 from geometric detection of meaningful edge shapes. Extra #15 because the final stress slide lacks a closing keyword. |
| edge_master, edge_layout, edge_diagram S1 | Miss #31, #19 and #4 respectively. The shape loop and title detector do not inspect inherited trees or diagram data parts. The layout contains a placeholder whose visibility depends on inheritance. |

The empty page drew no finding. Notes did not leak into copy checks. The hidden page was still included. The slop #29 hit on a chart can cover multiple distinct errors. A tell ID hit does not prove every subtype was found.

## Reproduce and interpret

Run from the repository root with LibreOffice available. Pick a fresh run name each time. For the recorded pre run the script directory and themes were extracted from edef33e and used as the working directory with the same harness. The exploratory run with a duplicate synthetic footer was discarded before scoring. The final input list uses manifest filenames and two invalid fixtures. A stray Python browser test caught by an earlier wildcard was excluded from the recorded deck results.

```powershell
python -m pip install python-pptx pymupdf pillow pytest msoffcrypto-tool psutil
python -X utf8 tests/corpus/build_corpus.py
python -X utf8 tests/corpus/measure.py repeat
python -X utf8 tests/corpus/conventions.py
python -X utf8 tests/corpus/pressure.py repeat
python -m pytest -q
```

The fixer comparison covers slide shape IDs, XML text and numeric nodes, chart parts, embedded workbooks, media and byte equality of unzipped parts after pass two. It does not establish pixel equivalence or compare every nested shape identity. All cleaned files converted to PDF. Private copies were confined to a temporary directory inside the ignored private folder. The six private results are aggregates only. No synthetic pptx binaries are required in Git.

The four presets and a fifth custom reference returned their expected font and accent. This does not test full master fidelity. A Unicode filename with spaces, 4:3 dark slide, RTL paragraph, native charts, forced Pillow wireframe and LibreOffice ran. Python 3.9–3.13 grammar parsed on 3.13. No other runtime, native PowerPoint or actual removal of LibreOffice was tested. The SmartArt case exercises a minimal DrawingML data part and relationships. Native editing and rendering fidelity remain unverified.

The [blind page](blind_test/index.html) reads generated local images. Distribute the unzipped participant bundle without the key. Each reviewer starts a new participant after the prior export. A headless Edge smoke run persisted across reload and exported 30 unique IDs. A separate visibility measurement was 2,013 ms. Automated clicks do not count as votes. Run `python tests/blind_test/score.py answers-1.json answers-2.json answers-3.json` with the matching local key. Report AI votes by arm and participant count. All slides are synthetic, so the result measures perceived authorship only. Repeated style and topic cues can influence votes.
