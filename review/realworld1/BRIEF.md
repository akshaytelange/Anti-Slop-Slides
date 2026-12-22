# Brief: Q1 automation funding (synthetic)

All companies, people and numbers in this brief are synthetic.

**From:** Head of Shared Services
**To:** Automation CoE Delivery Lead
**Subject:** Steering committee on 7 January 2027: what do we fund in Q1?

The steering committee on 7 January 2027 has to approve Q1 automation funding. We have USD 400k of one-time budget and 15 developer-months of CoE capacity for the quarter. No extra contractors are approved.

Three candidates are on the table. The business cases are in `data/business_cases.csv`.

- **A. Invoice processing bot** (Accounts Payable). Finance wrote the case.
- **B. Order-entry email agent** (Sales operations, GenAI). The Head of Sales is pushing hard for this one and says it "pays back fastest".
- **C. Vendor master cleanup** (Procurement data). Small saving on its own. Nobody owns the vendor master today.

Things I don't trust:

- AP says they handle 60,000 invoices a year. The ERP shows 42,000 posted. Both monthly series are in `data/volumes_monthly.csv`. AP counts every document they receive, including credit notes and supplier statements. I don't know whether the bot can process credit notes.
- We ran a 1,000-invoice pilot of the bot in November (`data/ap_pilot_invoices.csv`). The vendor's brochure says 85% straight-through. I haven't looked at the results properly.
- Sales ran a two-week pilot of the email agent (`data/order_agent_pilot.csv`). Some orders it created were wrong and had to be fixed. Nobody has costed a wrong order.
- The cleanup team estimates their work would fix about 80% of vendor mismatches. That is their estimate, not a measurement.

Finance standards for any case: USD 35 per loaded staff hour, 10% discount rate, 3-year horizon, savings counted from year 1. Handling time is 12 minutes per invoice and 15 minutes per order email (from the time study in the business cases).

Owners we have: I chair the steering committee; the CoE Delivery Lead builds; the AP Operations Lead runs invoices; the Head of Sales owns order entry. Nobody has go-live dates yet.

I need a short deck I can take into the room: what to fund, why, and what we are not funding.
