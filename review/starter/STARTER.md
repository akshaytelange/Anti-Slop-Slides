# Starter deck update: new storyline

`scripts/build_starter_deck.py` (and `examples_pptx/neutral_slate_starter.pptx`) now tell the same story as `examples/q2_delivery_spec.json`. All images are real LibreOffice renders: old script on the left, new script on the right. All data is synthetic.

| Slide | Before | After |
|---|---|---|
| 2 Exec summary | Ask buried as a 4th numbered point | Three findings, then a "Decision needed" band |
| 3 Chart + table | Title without a number; bar tracks, dark context bars | Title with 360 and 18%; no tracks, light context bars, labels at bar ends |
| 4 Dual ranked | Left chart repeated slide 3's excess bars | Orders (North 12,000 of 34,000) vs rate with 5% target |
| 5 | 72% hero, third North/South repeat | Waterfall 2,530 to 1,670 (-360, -260, -160, -80), axis from zero |
| 6 Timeline | (none) | Six-week plan, same four steps as the spec |
| 7 Decision | Owner/due in grey meta lines; ask floated at the foot | Action / Owner / Due columns; ask directly under them |

![Storyline](before_after/s0_storyline.png)
![Exec summary](before_after/s2_exec_ask.png)
![Chart and table](before_after/s3_chart_table.png)
![Dual ranked](before_after/s4_dual.png)
![Waterfall](before_after/s5_waterfall.png)
![Decision](before_after/s7_decision.png)

## Checks run

- Unit tests: 25/25 pass (new: `test_starter_deck_follows_the_delivery_spec_storyline`).
- Audit: old 100/100 DRAFT (3 open items); new 100/100 DRAFT (3 open items, the owner placeholders). `--final` exits 1 as intended.
- Critic partner score: old 50, new 54. Remaining findings: missing confirmed owners/deadline on the closing slide (placeholders, intended), the name-based "repeated message" check (known limit), "while" two-claim title on slide 4 (same title as the spec), and the timeline title has no digit (from a .pptx the critic cannot tell a timeline slide).
- CLI: `--help`, default `--out`, and `PYTHONIOENCODING=cp1252` all work.

## Not changed

- Timeline steps carry no owners: the spec names roles there, which would conflict with the `[DATA NEEDED]` owners on the decision slide.
