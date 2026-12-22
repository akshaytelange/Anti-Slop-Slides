"""Recompute every number in the deck from data/*.csv. Prints a table for DECK.md."""
import csv, itertools
from pathlib import Path
D = Path(__file__).parent / "data"
rows = lambda f: list(csv.DictReader(open(D / f, encoding="utf-8")))
RATE, HOURLY, YEARS, BUDGET, CAPACITY = 0.10, 35, 3, 400, 15
AF = sum(1 / (1 + RATE) ** t for t in range(1, YEARS + 1))
cases = {r["project"]: r for r in rows("business_cases.csv")}
vol = rows("volumes_monthly.csv")
erp = sum(int(r["erp_posted_invoices"]) for r in vol)
apdocs = sum(int(r["ap_documents_received"]) for r in vol)
emails = sum(int(r["order_emails"]) for r in vol)
inv = rows("ap_pilot_invoices.csv")
stp = sum(r["outcome"] == "straight_through" for r in inv) / len(inv)
exc = {}
for r in inv:
    if r["outcome"] != "straight_through":
        exc[r["exception_reason"]] = exc.get(r["exception_reason"], 0) + 1
vm = exc["vendor master mismatch"]
pil = rows("order_agent_pilot.csv")
e_in = sum(int(r["emails_received"]) for r in pil); e_auto = sum(int(r["auto_processed"]) for r in pil)
e_err = sum(int(r["auto_processed_with_error"]) for r in pil)
auto_rate, err_rate = e_auto / e_in, e_err / e_auto

def gross_a(fix):  # fix = share of vendor mismatches the cleanup removes
    return erp * (stp + fix * vm / len(inv)) * 12 / 60 * HOURLY / 1000
gross_b = emails * auto_rate * 15 / 60 * HOURLY / 1000
gross_c = float(cases["C"]["claimed_annual_savings_usd_k"])
def run(p): return float(cases[p]["run_cost_usd_k_per_year"])
def build(p): return float(cases[p]["build_cost_usd_k"])
def dev(p): return int(cases[p]["dev_months"])

def option(ps, fix=0.8, err_cost=0.0):
    g = 0.0
    for p in ps:
        if p == "A": g += gross_a(fix if "C" in ps else 0.0) - run("A")
        if p == "B": g += gross_b - run("B") - emails * auto_rate * err_rate * err_cost / 1000
        if p == "C": g += gross_c - run("C")
    return dict(net=g, npv=g * AF - sum(build(p) for p in ps), cost=sum(build(p) for p in ps),
                dev=sum(dev(p) for p in ps))

if __name__ == "__main__":
    print(f"annuity factor {AF:.6f}")
    print(f"volumes: ERP {erp}, AP docs {apdocs} (+{apdocs-erp}), emails {emails}")
    print(f"AP pilot: {len(inv)} invoices, STP {stp:.1%}, exceptions {exc}")
    print(f"STP with cleanup at 80%: {stp + 0.8*vm/len(inv):.1%}")
    print(f"email pilot: {e_in} emails, auto {e_auto} ({auto_rate:.1%}), errors {e_err} ({err_rate:.1%} of auto); wrong orders/yr {emails*auto_rate*err_rate:.0f}")
    for p in "ABC":
        print(f"claim {p}: {cases[p]['claimed_annual_savings_usd_k']} | basis: {cases[p]['claim_basis']}")
    print(f"recalc claim A: {60000*0.85*12/60*HOURLY/1000:.1f}; claim B: {30000*1.0*15/60*HOURLY/1000:.1f}")
    print(f"pilot gross A no cleanup {gross_a(0):.2f}, A with cleanup {gross_a(0.8):.2f}, B {gross_b:.3f}, C {gross_c}")
    print("option | cost | dev | feasible | net/yr | NPV | payback")
    for k in range(1, 4):
        for ps in itertools.combinations("ABC", k):
            o = option(ps); ok = o["cost"] <= BUDGET and o["dev"] <= CAPACITY
            print(f"{'+'.join(ps):6} | {o['cost']:.0f} | {o['dev']} | {ok} | {o['net']:.2f} | {o['npv']:.2f} | {o['cost']/o['net'] if o['net']>0 else float('nan'):.2f}")
    # breakpoints
    ac, ab = option("AC")["npv"], option("AB")["npv"]
    per_err = (ab - ac) / AF * 1000 / (emails * auto_rate * err_rate)
    print(f"A+B minus A+C = {ab-ac:.2f}k; A+B loses if a wrong order costs more than USD {per_err:.2f}")
    print(f"re-keying one order (15 min) costs USD {15/60*HOURLY:.2f}")
    a_only = option("A")["npv"]
    lo, hi = 0.0, 1.0
    for _ in range(60):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if option("AC", fix=mid)["npv"] < a_only else (lo, mid)
    print(f"A+C beats A alone if cleanup fixes at least {hi:.1%} of vendor mismatches (A+C at 0%: {option('AC', fix=0)['npv']:.2f})")
    print(f"A with AP volume 60,000 (if credit notes in scope) and cleanup: gross {apdocs*(stp+0.8*vm/len(inv))*12/60*HOURLY/1000:.2f}")
    print(f"sales claim payback B {build('B')/(262.5-run('B')):.2f}y vs finance claim A {build('A')/(357-run('A')):.2f}y; pilot payback A+C {option('AC')['cost']/option('AC')['net']:.2f}y, B {option('B')['cost']/option('B')['net']:.2f}y")
