"""One-page shareable reconciliation for Tina (LLJ): charges, payments and the $700 credit in date order,
with a running balance. Ties to calc_results.json; writes HTML + CSV next to the report."""
import csv, json
from decimal import Decimal as D
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE.parent
C = {k: D(v) for k, v in json.loads((HERE / "calc_results.json").read_text()).items()}

# (date, item, reference, kind 'C' charge / 'P' payment or credit, amount, comment)
ROWS = [
    ("Oct 18", "Kitchen plumbing", "Invoice 9", "C", "484.62", "Diagnostic, line flush, faucet install"),
    ("Oct 19", "Venmo payment", "", "P", "484.62", "Pays Invoice 9 in full (portal still shows it open)"),
    ("Oct 29", "Ventless all-in-one washer/dryer", "Purchased by LLJ", "C", "2000.00", "Machine bought for the unit, per your Dec 5 text"),
    ("Oct 29", "Venmo payment", "", "P", "2000.00", "Pays for the machine"),
    ("Oct 31", "Patio Phase 1", "Invoice 12", "C", "4507.00", "Deck removal and patio install"),
    ("Nov 4", "Zelle payment", "", "P", "2000.00", "Patio Payment 1"),
    ("Nov 13", "Sale credit, previous washer/dryer", "Credit", "P", "700.00", "Sale proceeds credited to me; matches the $700 patio “Payment 2” on the portal"),
    ("Nov 13", "Zelle payment", "", "P", "1000.00", "Patio, toward the final payment"),
    ("Nov 20", "Zelle payment", "", "P", "900.00", "Patio, toward the final; patio now $93 over"),
    ("Nov 24", "Exterior door", "Invoice 13", "C", "2497.50", "Door replacement and frame repair, less 10%"),
    ("Nov 27", "Boiler repair (earlier)", "INV-023", "C", "1850.66", "Repair incl. circulator replacement"),
    ("Nov 27", "Zelle payment", "", "P", "4000.00", "Door $2,497.50 + boiler repair deposit $1,502.50, as LLJ applied it"),
    ("Nov 30", "Boiler replacement", "INV-018", "C", "14755.40", "$15,532 less 5%"),
    ("Nov 30", "Zelle payment", "", "P", "7500.00", "Boiler replacement deposit"),
    ("Dec 4", "Washer install labor", "INV-017", "C", "2399.31", "Circuit change to 120V, PEX, enclosure, paint, trim, floor planks"),
    ("Dec 4", "Zelle payment", "", "P", "7255.60", "Boiler replacement final (portal not yet updated)"),
]

BYPROJ = [  # project, reference, billed, paid or credited
    ("Kitchen plumbing", "Invoice 9", "484.62", "484.62"),
    ("Ventless washer/dryer", "LLJ purchase", "2000.00", "2000.00"),
    ("Patio Phase 1", "Invoice 12", "4507.00", "4600.00"),
    ("Exterior door", "Invoice 13", "2497.50", "2497.50"),
    ("Boiler repair (earlier)", "INV-023", "1850.66", "1502.50"),
    ("Boiler replacement", "INV-018", "14755.40", "14755.60"),
    ("Washer install labor", "INV-017", "2399.31", "0.00"),
]


def m(x):
    s = f"${abs(x):,.2f}"
    return f"({s})" if x < 0 else s


bal = D("0")
charges = D("0")
paid = D("0")
lines = []
for date, item, ref, kind, amt, note in ROWS:
    a = D(amt)
    if kind == "C":
        bal += a; charges += a
    else:
        bal -= a; paid += a
    lines.append((date, item, ref, kind, a, bal, note))

assert charges == C["billed_all"], charges
assert paid == C["cash_total"] + C["credit_total"], paid
assert bal == C["payable_net"], bal
bp_b = sum(D(r[2]) for r in BYPROJ); bp_p = sum(D(r[3]) for r in BYPROJ)
assert bp_b == charges and bp_p == paid and bp_b - bp_p == bal

# CSV
with open(OUT / "St_Joseph_LLJ_OnePager_Running_Balance_2026-12-05.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["date_2026", "item", "reference", "charge", "payment_or_credit", "running_balance", "comment"])
    for date, item, ref, kind, a, b, note in lines:
        w.writerow([date, item, ref, f"{a:.2f}" if kind == "C" else "", f"{a:.2f}" if kind == "P" else "", f"{b:.2f}", note])
    w.writerow(["", "Totals", "", f"{charges:.2f}", f"{paid:.2f}", f"{bal:.2f}", "Balance as of Dec 5"])

tr = []
for date, item, ref, kind, a, b, note in lines:
    cls = "pay" if kind == "P" else ""
    if "credit" in item.lower():
        cls = "credit"
    refh = f'<span class="ref">{ref}</span>' if ref else ""
    tr.append(f'<tr class="{cls}"><td>{date}</td><td><b>{item}</b>{refh}</td>'
              f'<td class="num">{m(a) if kind=="C" else ""}</td><td class="num">{"−"+m(a) if kind=="P" else ""}</td>'
              f'<td class="num bal">{m(b)}</td><td class="cm">{note}</td></tr>')

pr = []
for proj, ref, b, p in BYPROJ:
    o = D(b) - D(p)
    pr.append(f'<tr><td><b>{proj}</b><span class="ref">{ref}</span></td><td class="num">{m(D(b))}</td>'
              f'<td class="num">{m(D(p))}</td><td class="num bal">{m(o) if o else "—"}</td></tr>')

html = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<title>St. Joseph projects: payments and running balance (Dec 5, 2026)</title>
<style>
@page {{ size: Letter; margin: 0.45in 0.5in; }}
* {{ box-sizing: border-box; }}
body {{ font-family: Inter, "Helvetica Neue", Arial, sans-serif; color: #1d2733; font-size: 9.6px; line-height: 1.35; margin: 0; }}
.wrap {{ max-width: 7.5in; margin: 0 auto; }}
.kick {{ font-size: 8.5px; letter-spacing: .08em; text-transform: uppercase; color: #5a6574; }}
h1 {{ font-size: 18px; margin: 2px 0 4px; color: #14324f; }}
p.lede {{ margin: 0 0 8px; font-size: 10px; }}
table {{ width: 100%; border-collapse: collapse; margin-bottom: 8px; }}
th {{ background: #14324f; color: #fff; text-align: left; font-weight: 600; padding: 4px 5px; font-size: 8.8px; }}
td {{ padding: 3.2px 5px; border-bottom: 1px solid #e1e6ec; vertical-align: top; }}
.num {{ text-align: right; white-space: nowrap; font-variant-numeric: tabular-nums; }}
th.num {{ text-align: right; }}
.bal {{ font-weight: 600; }}
.ref {{ display: block; color: #5a6574; font-size: 8.4px; }}
tr.pay td {{ background: #f3f7f4; }}
tr.credit td {{ background: #fff6e0; }}
.cm {{ color: #36424f; }}
tr.tot td {{ border-top: 2px solid #14324f; border-bottom: none; font-weight: 700; background: #eef2f6; font-size: 10.2px; }}
.grid {{ display: grid; grid-template-columns: 1fr 1fr; gap: 14px; }}
h2 {{ font-size: 11.5px; margin: 4px 0 4px; color: #14324f; }}
ul {{ margin: 0; padding-left: 15px; }}
li {{ margin-bottom: 3px; }}
.foot {{ font-size: 8.2px; color: #5a6574; margin-top: 4px; }}
</style></head><body><div class="wrap">
<div class="kick">St. Joseph projects · LLJ Home Services · as of December 5, 2026</div>
<h1>Projects, payments and the $700 credit, in date order</h1>
<p class="lede">Tina, I lined everything up by date so we are both looking at the same numbers. Charges add to the balance; payments and the credit reduce it. If anything here doesn’t match your records, send me the line and I’ll check it on my side.</p>
<table>
<tr><th style="width:8%">Date</th><th style="width:25%">Item</th><th class="num" style="width:11%">Charge</th><th class="num" style="width:12%">Payment / credit</th><th class="num" style="width:11%">Balance</th><th>Comment</th></tr>
{''.join(tr)}
<tr class="tot"><td></td><td>Totals</td><td class="num">{m(charges)}</td><td class="num">−{m(paid)}</td><td class="num">{m(bal)}</td><td>Balance as of Dec 5</td></tr>
</table>
<div class="grid">
<div>
<h2>Where the balance sits, by project</h2>
<table>
<tr><th>Project</th><th class="num">Billed</th><th class="num">Paid / credited</th><th class="num">Open</th></tr>
{''.join(pr)}
<tr class="tot"><td>Total</td><td class="num">{m(bp_b)}</td><td class="num">{m(bp_p)}</td><td class="num">{m(bal)}</td></tr>
</table>
</div>
<div>
<h2>To finish closing out together</h2>
<ul>
<li><b>$700 credit.</b> I’ve applied it to the patio as the $700 “Payment 2” on Invoice 12. With it the patio is $93 over, and I’ve netted that against what’s open. Can you confirm that’s how you have it?</li>
<li><b>Portal updates.</b> The Oct 19 Venmo (Invoice 9) and the Dec 4 Zelle (INV-018 final) aren’t showing yet. INV-017 shows Paid but hasn’t been paid; it’s included in the balance above.</li>
<li><b>For my records.</b> The receipt and model for the ventless machine (for the warranty), and a short breakdown of INV-017 when you have a minute.</li>
</ul>
<p class="foot">Payments are listed by the date I sent them. The $700 credit has no separate transaction date, so it’s shown on Nov 13, the date of the matching portal entry.</p>
</div>
</div>
</div></body></html>
"""
(OUT / "St_Joseph_LLJ_OnePager_for_Tina_2026-12-05.html").write_text(html)
print("ok", charges, paid, bal)
