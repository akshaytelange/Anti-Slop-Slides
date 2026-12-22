# DECK.md: Q1 automation funding (synthetic test)

## 1. Brief and audience
- **Deck title:** Q1 automation funding
- **Audience:** Automation steering committee, chaired by the Head of Shared Services. It approves Q1 funding on 7 January 2027.
- **Surface mode:** `Decide`
- **Decision / ask:** Approve USD 250k and 11 developer-months for the invoice bot (A) and the vendor master cleanup (C). Defer the email agent (B).

Intake: the brief answers the five intake questions except go-live dates, a vendor master owner and the cost of a wrong order. These stay as open items.

## Engagement plan
- **Decision:** Which projects to fund within USD 400k and 15 developer-months, with no extra contractors. Success means the highest 3-year NPV the capacity allows.
- **Competing explanations:** The business cases may overstate savings (brochure rate, 100% automation) or understate them (AP's larger volume). The pilot exceptions could come from the bot itself or from bad vendor data. The exception reasons in the pilot file separate the two.
- **Workstreams:** AP pilot file (straight-through rate, exception reasons). Email agent pilot (automation rate, error rate). Volume reconciliation (ERP vs AP). Option economics (NPV, payback, budget and capacity fit).
- **Unresolved inputs:** Whether the bot can process credit notes (decides 42,000 vs 60,000 invoices). Cost of one wrong order. How much the cleanup really fixes (80% is the team's estimate). Owner of the vendor master.
- **Review points:** Before the cleanup starts, name its owner. After the first cleanup sample, check the fix rate against the 26% breakpoint. Before any new email agent case, cost a wrong order.

## 3. Data and sources
- **Data:** `data/business_cases.csv`, `data/volumes_monthly.csv` (Dec 2025 to Nov 2026), `data/ap_pilot_invoices.csv` (1,000 invoices), `data/order_agent_pilot.csv` (10 days, 600 emails).
- **Definitions:** Savings = volume x automated share x handling minutes / 60 x USD 35. Net = savings - run cost. NPV = net x 2.486852 (3 years at 10%) - build cost.
- **Volume:** ERP's 42,000 posted invoices are used. AP's 60,000 adds 18,000 credit notes and statements, and nobody knows if the bot can process them. This is the conservative choice. It does not change the ranking (A only gets bigger).
- **Open items:** go-live dates; vendor master owner; cost of a wrong order; credit-note capability.

## 3b. Numbers that answer the question
All computed by `analysis.py` from the CSVs.
1. **Invoice bot straight-through is 52.0%, not 85%.** 520 of 1,000 pilot invoices. Savings: 42,000 x 52.0% x 12/60 x 35 = USD 152.9k a year, against Finance's 357k (60,000 x 85%).
2. **Vendor master mismatches cause 210 of the 480 exceptions (44%).** If the cleanup fixes 80% of them, straight-through rises to 68.8% and bot savings to USD 202.3k.
3. **The email agent automates 71.0%, not 100%.** 426 of 600 pilot emails, and 17 of those 426 (4.0%) were wrong, about 850 wrong orders a year. Savings: 30,000 x 71.0% x 15/60 x 35 = USD 186.4k, against Sales' 262.5k. Error cost is unknown and not deducted.
4. **Feasible options by 3-year NPV:** A+C 240.6 (250k, 11 months); A 158.0; B 94.3; B+C 54.0; C alone -40.3. A+B (252.3) needs 16 months, over the 15 available. A+B+C needs 470k and 20 months.
5. **Payback:** A+C 1.27 years; B 1.74 years. Sales' "pays back fastest" holds only on its own 100% claim (1.09 years), and even then Finance's A claim pays back faster (0.48 years).

## Recommendation challenge
- **Strongest alternative:** the invoice bot plus the email agent (A+B). NPV 252.3, which is 11.7 more than A+C. It needs 16 developer-months against 15 and no contractors are approved. Even with a 16th month, it loses as soon as a wrong order costs more than USD 5.54 (11.7k / 2.486852 / 850 orders). Re-keying one order alone costs USD 8.75 (15 minutes). So A+C wins.
- **Test:** A+C must beat the invoice bot alone (NPV 158.0).
- **Breakpoint:** A+C beats A alone only if the cleanup fixes more than 26% of vendor mismatches (26.2%). At 0% it falls to 117.8. The 80% estimate gives a wide margin, but it is an estimate, so it is a review point.
- **Definitions:** The volume conflict (42,000 vs 60,000) changes the size of A's case, not the choice.
- **Missing priorities:** none. The brief sets the budget, capacity and Finance's NPV standard.

## 4. Ghost deck
- **Governing thought:** Fund the invoice bot and vendor cleanup for USD 250k and 11 developer-months; defer the email agent until a wrong order is costed.

1. Q1 automation funding (cover)
2. Fund the invoice bot and vendor cleanup for $250k and defer the email agent
3. Lower volume and a 52% pilot rate cut the invoice case to $153k
4. Vendor master mismatches cause 210 of 480 invoice exceptions in the pilot
5. Invoice bot plus cleanup returns $241k over three years, the best feasible option
6. The email agent option needs a 16th developer-month and loses above $5.54 per error
7. Cleanup earns its place if it fixes more than 26% of vendor mismatches
8. Approve $250k and 11 developer-months for the invoice bot and cleanup
