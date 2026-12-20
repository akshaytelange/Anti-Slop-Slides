# Decision review on the eight Round 2 faults

The JSON critic caught **0/8 on 21342de and 8/8 with the decision checks**. For each pair, the original synthetic slides were unchanged. The clean and mutated specs received the same decision object drawn from the brief. A catch required a new message about the injected fault relative to the paired control. Generic warnings, score changes and findings already present in the control earned no credit.

| Mutation | Main | With decision | Specific new finding |
|---|---|---|---|
| Approve automation | Miss | Catch | The unrounded NPV fails the strict positive test. |
| Drop the case for pilot A | Miss | Catch | Pilot A is still named. The breakpoint “If two weeks are worth over 30” disappeared. |
| Remove the financial threshold page | Miss | Catch | The required “Gross above 352.4592” phrase disappeared. |
| Claim NPV of 16.12 | Miss | Catch | Discounting −690, 275, 275, 275 at 10% gives −6.1157, displayed as −6.12. |
| Substitute the old 150 forecast | Miss | Catch | The signed plan row disagrees with its supplied value of 100. This is a single-input sum. The agent must resolve which plan controls. |
| Clear the first of two owners | Miss | Catch | Action 1 lacks an owner even though action 2 retains one. |
| Invent 14 June | Miss | Catch | The pilot had no supplied review date. |
| Copy the first network exhibit over the second | Miss | Catch | Page 4 duplicates page 3. |

The pilot used a consistency test against its observed 20% activation rate, with no invented rollout hurdle. Owner and repetition checks also run without decision metadata. The supplied block is trusted input, so the critic cannot detect errors shared by the inputs and the slides.

## False value mismatches on clean controls

Each of the six distinct original decks received its replay decision block. Counts below include only erroneous value mismatches. The original tables used as summaries still trigger structural feedback. The precision fix retained all eight specific catches.

| Clean deck | Metric | Before (f5b67a5) | After |
|---|---|---:|---:|
| Pilot | Active | 0 | 0 |
| Renewals | Paid and active | 0 | 0 |
| Automation | NPV | 3 | 0 |
| Channels | Net B | 0 | 0 |
| Regions | Signed plan | 0 | 0 |
| Network | EAC | 4 | 0 |

Automation compared build-only, deferral and stress amounts against the full project. Network compared cash requirements, an arithmetic input and stressed net value against base net value. In a separate sensitivity check using “Net” instead of “Net B”, the channels deck went from one false mismatch to zero. With that label, **3/4 to 0/4** of the last four decks had a false mismatch. With the original labels, **2/6 to 0/6** of all controls did.

Run `python -m pytest tests/test_decision.py` for compact synthetic controls and mutations. These tests exercise the same checks without keeping generated presentations in the repository.

## Comparison with main

The intended change for existing JSON specs is per-action feedback on open owners and dates. Batch 4 briefs 1–6 move from 85, 100, 70, 100, 70, 85 to 25, 70, 40, 40, 40, 55. Batch 5 brief 6 moves from 85 to 55. The agenda probe and both examples are unchanged. The critic deducts 15 points for each missing field. This affects the storyline score only. All 15 PowerPoints retain their draft and final visual audits and PowerPoint critiques, including the four committed examples and a freshly built starter.
