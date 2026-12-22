"""Write spec.json from analysis.py so every slide number traces to data/*.csv."""
import json
from pathlib import Path
import analysis as a

ac, A, B, BC, C, AB = (a.option(p) for p in ("AC", "A", "B", "BC", "C", "AB"))
k = lambda v: f"${v:,.0f}k"
k1 = lambda v: f"${v:,.1f}k"
stp_c = a.stp + 0.8 * a.vm / len(a.inv)
wrong = a.emails * a.auto_rate * a.err_rate
per_err = (AB["npv"] - ac["npv"]) / a.AF * 1000 / wrong
vol_case = 42000 * 0.85 * 12 / 60 * a.HOURLY / 1000
exc_total = len(a.inv) - round(a.stp * len(a.inv))
src = "Source: Q1 business cases; AP pilot, Nov 2026 (1,000 invoices); order agent pilot (600 emails); synthetic data"
fin = "NPV: 3 years at 10%, USD 35 per staff hour (Finance standard)"
exc_sorted = sorted(a.exc.items(), key=lambda kv: (kv[0] == "other", -kv[1]))
label = {"vendor master mismatch": "Vendor master mismatch", "missing purchase order": "Missing purchase order",
         "poor scan quality": "Poor scan quality", "other": "Other"}
fix_rates = [0, 0.2, 0.4, 0.6, 0.8, 1.0]

decision = {
    "recommendation": "Fund the invoice bot and vendor cleanup",
    "metric": {"name": "3-year NPV", "op": "npv", "value": round(ac["npv"], 2),
               "inputs": {"rate": a.RATE, "cash_flows": [-ac["cost"]] + [round(ac["net"], 3)] * 3}},
    "test": {"op": ">", "value": round(A["npv"], 2)},
    "alternative": "invoice bot and email agent",
    "breakpoint": "more than 26% of vendor mismatches",
    "conditions": ["unless its first sample fixes under 26%"],
    "owners": ["Steering committee", "CoE Delivery Lead", "Head of Shared Services", "Head of Sales", "AP Operations Lead"],
    "dates": ["7 January 2027"],
}

slides = [
    {"type": "cover", "title": "Q1 automation funding", "subtitle": "Automation steering committee  |  7 January 2027"},
    {"type": "exec_summary",
     "title": "Fund the invoice bot and vendor cleanup for $250k and defer the email agent",
     "items": [
         {"question": "Why not the business cases?", "headline": "Pilots cut both savings estimates roughly in half",
          "detail": f"Invoice bot {k(a.gross_a(0))} a year, not $357k; email agent {k(a.gross_b)}, not $263k. Pilots automated {a.stp:.0%} and {a.auto_rate:.0%}, not 85% and 100%.",
          "number": f"{a.stp:.0%}", "number_label": "of invoices cleared, not 85%"},
         {"question": "Why add the cleanup?", "headline": f"Bad vendor data causes {a.vm / exc_total:.0%} of invoice exceptions",
          "detail": f"{a.vm} of {exc_total} exceptions. Fixing 80%, the team's estimate, lifts straight-through from {a.stp:.0%} to {stp_c:.0%} and adds {k(ac['npv'] - A['npv'])} of NPV.",
          "number": f"+{k(ac['npv'] - A['npv'])}", "number_label": "3-year NPV the cleanup adds"},
         {"question": "Why not the email agent?", "headline": "It needs a 16th developer-month and loses on errors",
          "detail": f"Bot plus agent scores {k(AB['npv'])} but we have 15 months. It loses once a wrong order costs over ${per_err:.2f}; re-keying one costs $8.75.",
          "number": "16 of 15", "number_label": "developer-months needed"},
         {"question": "What could change the answer?", "headline": "Only a cleanup that fixes under 26% of mismatches",
          "detail": f"Then fund the bot alone ({k(A['npv'])} NPV). The team estimates 80%; check it on the first sample.",
          "number": "26%", "number_label": "fix rate where the answer flips"},
     ],
     "ask_label": "Decision today",
     "ask": f"Approve $250k and 11 of 15 developer-months for the invoice bot and vendor cleanup, 3-year NPV of {k(ac['npv'])}.",
     "ask_detail": "Then name a vendor master owner, confirm whether the bot reads credit notes, and cost a wrong order before any new email agent case."},
    {"type": "waterfall",
     "title": f"Lower volume and a {a.stp:.0%} pilot rate cut the invoice case to {k(a.gross_a(0))}",
     "chart_heading": "Invoice bot annual gross savings, business case to pilot result (USD k)",
     "prefix": "$", "suffix": "k", "decimals": 0,
     "steps": [{"label": "Finance case", "value": 357, "kind": "start"},
               {"label": "ERP volume 42,000", "value": -round(357 - vol_case, 1), "kind": "delta"},
               {"label": f"Pilot rate {a.stp:.0%}", "value": -round(vol_case - a.gross_a(0), 1), "kind": "delta"},
               {"label": "Pilot result", "value": round(a.gross_a(0), 1), "kind": "total"}],
     "note": (f"Finance assumed 60,000 invoices at the brochure's 85%; the pilot reached {a.stp:.0%}. The ERP posts 42,000; AP's extra 18,000 are credit notes and statements the bot may not process. "
              f"The email agent falls the same way, from $263k to {k(a.gross_b)}: it automated {a.auto_rate:.0%} of pilot emails, not 100%."),
     "source": src},
    {"type": "chart_table",
     "title": f"Vendor master mismatches cause {a.vm} of {exc_total} invoice exceptions in the pilot",
     "chart_heading": "Pilot invoices sent back to staff, by reason (of 1,000)",
     "highlight": "Vendor master mismatch", "max_value": 250,
     "bars": [{"label": label[r], "value": n, "value_label": f"{n}"} for r, n in exc_sorted],
     "table_heading": "Share of exceptions",
     "table_columns": [{"label": "Reason", "width": 2.2, "align": "left"},
                       {"label": "Invoices", "width": 1.0, "align": "right"},
                       {"label": "Share", "width": 1.0, "align": "right"}],
     "table_rows": [[label[r], f"{n}", f"{n / exc_total:.0%}"] for r, n in exc_sorted] + [["Total", f"{exc_total}", "100%"]],
     "note": f"{a.stp:.0%} of pilot invoices went straight through. Fixing 80% of vendor mismatches would lift that to {stp_c:.1%}; the 80% is the cleanup team's estimate.",
     "source": src},
    {"type": "chart_table",
     "title": f"Invoice bot plus cleanup returns {k(ac['npv'])} over three years, {k(ac['npv'] - A['npv'])} more than the bot alone",
     "chart_heading": "3-year NPV of options that fit $400k and 15 developer-months, USD k",
     "highlight": "Invoice bot + cleanup", "max_value": 260,
     "bars": [{"label": n, "value": round(o["npv"], 1), "value_label": f"{o['npv']:.0f}",
               "sublabel": f"{k(o['cost'])} build, " + (f"{o['cost'] / o['net']:.1f}-yr payback" if o["net"] > 0 else "no payback")}
              for n, o in (("Invoice bot + cleanup", ac), ("Invoice bot alone", A), ("Email agent alone", B),
                           ("Email agent + cleanup", BC), ("Cleanup alone", C))],
     "bracket": {"from": "Invoice bot + cleanup", "to": "Invoice bot alone",
                 "label": f"+{k(ac['npv'] - A['npv'])}\nfrom cleanup"},
     "takeaways": [
         {"heading": "Cleanup pays for itself through the bot",
          "body": f"Alone it loses {k(-C['npv'])}. With the bot it adds {k(ac['npv'] - A['npv'])} by lifting straight-through from {a.stp:.0%} to {stp_c:.0%}."},
         {"heading": "It fits with room to spare",
          "body": f"{k(ac['cost'])} of $400k and {ac['dev']} of 15 developer-months, paying back in {ac['cost'] / ac['net']:.1f} years."},
         {"heading": "The margin holds on the estimate",
          "body": "Cleanup still beats the bot alone if it fixes more than 26% of vendor mismatches; the team estimates 80%."},
     ],
     "note": f"Bot plus email agent ({k(AB['npv'])}) is excluded: it needs 16 developer-months. Email agent values exclude the cost of wrong orders.",
     "source": src + "; " + fin},
    {"type": "comparison_table",
     "title": f"The email agent option needs a 16th developer-month and loses above ${per_err:.2f} per error",
     "columns": [{"label": "Question", "width": 2.4, "align": "left"},
                 {"label": "Invoice bot and email agent", "width": 3.2, "align": "left"},
                 {"label": "Invoice bot and vendor cleanup", "width": 3.2, "align": "left"}],
     "rows": [
         ["3-year NPV before error costs", k1(AB["npv"]), k1(ac["npv"])],
         ["Capacity", "16 developer-months, over the 15 available", "11 developer-months"],
         ["Errors a year", f"About {wrong:.0f} wrong orders ({a.err_rate:.0%} of automated)", "Not measured: the pilot logged exceptions, not bot errors"],
         ["Where the answer flips", f"Loses once a wrong order costs more than ${per_err:.2f}", "Wins above that, if the bot's own errors stay low (not measured)"],
         ["Re-keying one order", f"${15 / 60 * a.HOURLY:.2f} of staff time, before customer impact", "Not applicable"],
     ],
     "highlight_row": 3,
     "claim_basis": [{"claim": "Not applicable", "basis": "BRIEF.md: the invoice bot handles supplier invoices only; orders belong to the email agent"}],
     "note": f"The {k1(AB['npv'] - ac['npv'])} NPV gap divided by the 2.486852 discount factor and {wrong:.0f} wrong orders a year gives ${per_err:.2f} per order.",
     "source": src + "  |  " + fin},
    {"type": "line_chart",
     "title": "Cleanup earns its place if it fixes more than 26% of vendor mismatches",
     "chart_heading": "3-year NPV by share of vendor mismatches the cleanup fixes (USD k)",
     "categories": [f"{f:.0%}" for f in fix_rates],
     "series": [{"name": "Invoice bot + cleanup", "values": [round(a.option("AC", fix=f)["npv"], 1) for f in fix_rates], "highlight": True},
                {"name": "Invoice bot alone", "values": [round(A["npv"], 1)] * len(fix_rates), "highlight": False}],
     "min_value": 0, "max_value": 300,
     "marks": [{"x": "26.2%", "label": "Break-even at 26%"},
               {"x": "80%", "label": f"Team estimate, 80%: {k(ac['npv'])}"}],
     "note": f"The lines cross at 26.2%. The cleanup team estimates 80%, which gives {k(ac['npv'])}; at 0% the pair falls to {k(a.option('AC', fix=0)['npv'])}.",
     "source": src + "  |  " + fin},
    {"type": "decision_ask",
     "title": "Approve $250k and 11 developer-months for the invoice bot and cleanup",
     "actions": [
         {"tag": "Decision", "action": "Fund the invoice bot and vendor cleanup; defer the email agent", "owner": "Steering committee", "due": "7 January 2027"},
         {"tag": "Next", "action": "Name an owner for the vendor master before the cleanup starts", "owner": "Head of Shared Services", "due": "[DATA NEEDED]"},
         {"tag": "Next", "action": "Confirm whether the bot can process credit notes", "owner": "CoE Delivery Lead", "due": "[DATA NEEDED]"},
         {"tag": "Next", "action": "Cost one wrong order before any new email agent case", "owner": "Head of Sales", "due": "[DATA NEEDED]"},
     ],
     "ask": f"Fund the invoice bot and vendor cleanup at a 3-year NPV of {k(ac['npv'])}, unless its first sample fixes under 26% of mismatches.",
     "facts": [{"value": "$250k", "label": "of the $400k budget"},
               {"value": "11 of 15", "label": "developer-months"},
               {"value": f"{a.stp:.0%} to {stp_c:.0%}", "label": "invoice straight-through with cleanup"}],
     "source": src},
]
spec = {"theme": "neutral_slate", "default_source": src, "decision": decision, "slides": slides}
Path(__file__).with_name("spec.json").write_text(json.dumps(spec, indent=1, ensure_ascii=False), encoding="utf-8")
print("wrote spec.json")
