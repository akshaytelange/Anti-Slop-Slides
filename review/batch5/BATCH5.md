# Batch 5: brief 6 hero exhibit

**Problem.** Brief 6 slide 4 was a `hero_metric`: a bare "$1.1M" with three text blocks. Nothing on the page backed the number. The ghost-deck read in the critic showed the slide as just "$1.1M". Batches 3 and 4 left it that way because the brief gives no cost breakdown, and inventing one is not allowed.

**Fix.** Chart what the brief does give, and lay out the gap rather than hide it:
- Chart: team size at the end of each phase. Phase 1 = 4 (hire 4), phase 2 = 4 (the deck's stated assumption of no hiring in months 4 to 8), phase 3 = 8 (grow to 8). Phase 3 is highlighted, with a callout saying the team doubles in months 9 to 12.
- Table: phase, months, team at end and cost. The three phase costs are `[DATA NEEDED]`; the year-one total is $1.1M.
- Title: "$1.1M funds a team that doubles from 4 to 8; cost by phase is still open".
- `SKILL.md` layout selector: a new row tells agents to use `chart_table` for a headline total with no breakdown. They chart the known facts and put the unknown split in the table as `[DATA NEEDED]`. The `hero_metric` row now asks for known parts or evidence behind the number.

No builder code changed. `review/tools/before_after.py` gained an optional `labels` key, because this before/after compares two specs on the same code.

![Brief 6 slide 4](before_after/b6_hero_exhibit.png)

## Checks

| Check | v4 spec | v5 spec |
|---|---|---|
| Audit | 100 DRAFT (6 open items) | 100 DRAFT (8 open items) |
| Critic (spec) | 85, missing owner | 85, missing owner |
| Critic (built deck) ghost-deck line for S4 | "$1.1M" | the full title |
| Red-pen comments | 4 | 3 (weak hero exhibit cleared; owners remain) |
| Title test | PASS | PASS |

- Unit tests: 25/25.
- CI step run locally with the v5 spec added: 9 specs, 27 outputs, exit 0. CI now names its outputs by path, so the two `brief6_analytics_roadmap.json` files no longer overwrite each other.
- The other five briefs and the examples are unchanged: same specs and same builder code.

## Not solved

- The cost split is still unknown. The slide now shows it as three explicit gaps, which raises the open items from 6 to 8.
- The chart is light, with three bars of which two are equal. It is honest, but a partner would still ask for the cost split before the SteerCo.
