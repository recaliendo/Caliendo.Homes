"""One-page shareable reconciliation for Tina (LLJ), version 2.

1. Running balance: charges, payments and the $700 credit in date order.
2. Bridge from Tina's Dec 4 summary to the balance.
3. Open items: every gap, contradiction or request found in the closeout review that passes the
   certification gate below. Items that fail or are held stay off the page and are logged.

Outputs (next to the report):
  St_Joseph_LLJ_OnePager_for_Tina_2026-12-05.html / .pdf   (shareable)
  St_Joseph_LLJ_OnePager_Running_Balance_2026-12-05.csv    (shareable)
  St_Joseph_LLJ_OnePager_Gate_Log_2026-12-05.csv           (Ricky only)
  calc/onepager_certificate.txt                            (Ricky only)
"""
import csv, json, re, subprocess
from decimal import Decimal as D
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE.parent
C = {k: D(v) for k, v in json.loads((HERE / "calc_results.json").read_text()).items()}
STM = json.loads((HERE / "statements.json").read_text())
HTML_F = OUT / "St_Joseph_LLJ_OnePager_for_Tina_2026-12-05.html"
PDF_F = OUT / "St_Joseph_LLJ_OnePager_for_Tina_2026-12-05.pdf"

# ---------------------------------------------------------------- 1. running balance
# (date, item, reference, kind C=charge / P=payment or credit, amount, comment)
ROWS = [
    ("Oct 18", "Kitchen plumbing", "Invoice 9", "C", "484.62", "Diagnostic, line flush, faucet install"),
    ("Oct 19", "Venmo payment", "", "P", "484.62", "Pays Invoice 9 in full"),
    ("Oct 29", "Ventless all-in-one washer/dryer", "Bought by LLJ", "C", "2000.00", "Machine for the unit, per your Dec 5 text"),
    ("Oct 29", "Venmo payment", "", "P", "2000.00", "Pays for the machine"),
    ("Oct 31", "Patio Phase 1", "Invoice 12", "C", "4507.00", "Deck removal and patio install"),
    ("Nov 4", "Zelle payment", "", "P", "2000.00", "Patio Payment 1"),
    ("Nov 13", "Credit: sale of previous washer/dryer", "Credit", "P", "700.00", "Shown where your portal lists the $700 patio “Payment 2”"),
    ("Nov 13", "Zelle payment", "", "P", "1000.00", "Patio, toward the final"),
    ("Nov 20", "Zelle payment", "", "P", "900.00", "Patio, toward the final (patio now $93 over)"),
    ("Nov 24", "Exterior door", "Invoice 13", "C", "2497.50", "Door and frame, less 10%"),
    ("Nov 27", "Boiler repair (earlier)", "INV-023", "C", "1850.66", "Repair incl. circulator replacement"),
    ("Nov 27", "Zelle payment", "", "P", "4000.00", "Door $2,497.50 + repair deposit $1,502.50, as you applied it"),
    ("Nov 30", "Boiler replacement", "INV-018", "C", "14755.40", "$15,532 less 5%"),
    ("Nov 30", "Zelle payment", "", "P", "7500.00", "Boiler deposit"),
    ("Dec 4", "Washer install labor", "INV-017", "C", "2399.31", "Circuit change, PEX, enclosure, paint, trim, planks"),
    ("Dec 4", "Zelle payment", "", "P", "7255.60", "Boiler final"),
]

# ---------------------------------------------------------------- 2. bridge from Tina's numbers
BRIDGE = [
    ("Your Dec 4 summary (3:20 p.m.): $348.16 + $7,255.40 + $2,399.31", C["demand_total"]),
    ("Less my Dec 4 Zelle for the boiler final", -C["repl_open_before"]),
    ("= Repair final + washer labor (matches your Dec 5 text)", None),
    ("Less the patio overpayment once the $700 credit is counted", -C["patio_over"]),
    ("Less the extra $0.20 in my Dec 4 Zelle (not worth chasing)", -C["excess"]),
]

# ---------------------------------------------------------------- 3. certification gate
GATE = {
    "G1": "Documented: rests on an LLJ invoice, estimate, portal record or email, a payment record, Tina's own message, or Ricky's own statement about his own transaction",
    "G2": "Checkable: Tina can see the same fact in her own records",
    "G3": "Neutral: states a fact or asks a question; no intent, fault, price judgment or speculation",
    "G4": "Useful for closeout: affects the balance, the records, or the closeout documents (or prevents a misunderstanding)",
    "G5": "Numbers tie: every dollar figure comes from the records or from script arithmetic",
    "CONF": "Confidence High: direct documentary evidence, no inference needed for the statement as worded",
}

# Each candidate: id, finding refs, topic, tag, seen (what I'm seeing), ask (what would help), effect,
# gate results {G1..G5, CONF: True/False}, decision INCLUDE / HOLD / EXCLUDE, reason.
P = dict(G1=True, G2=True, G3=True, G4=True, G5=True, CONF=True)
CANDIDATES = [
    dict(id="C01", refs="F06, F02", topic="$700 sale credit and the patio", tag="Please confirm",
         seen="The previous washer/dryer was sold and $700 was to be credited to me. Invoice 12 lists a $700 “Payment 2” on Nov 13 that has no transfer from me, so I’ve shown it as the credit. With it, the patio comes to $93 over ($3,900 paid + $700 vs $4,507).",
         ask="Confirm the $700 is the sale credit (sale date for my records), and apply the $93 to the open balance.",
         effect="−$93.00 (included)", gate=P, decision="OWNER-EXCLUDE",
         reason="Removed by Ricky (Dec 5): the running balance already shows the credit and the math reconciles."),
    dict(id="C02", refs="F05", topic="INV-017 portal status", tag="Portal update",
         seen="The portal shows INV-017 ($2,399.31) as Paid, but I haven’t paid it yet, and your Dec 5 text treats it as open. Its due date also reads Dec 4, 2027.",
         ask="Set it back to open (and check the due date). I’ve kept the $2,399.31 in the balance.",
         effect="None (already counted as open)", gate=P, decision="OWNER-EXCLUDE",
         reason="Removed by Ricky (Dec 5): both sides accept that portal posting lagged during back-to-back projects; INV-017 is open in the running balance and Tina treats it as open."),
    dict(id="C03", refs="F07, F03, F01", topic="Payments not yet posted", tag="Portal update",
         seen="Invoice 9 still shows $484.62 due (paid by Venmo Oct 19). INV-018 still shows the $7,255.40 final as upcoming (paid by Zelle Dec 4).",
         ask="Post both. Happy to send the payment confirmations.",
         effect="None (already paid)", gate=P, decision="OWNER-EXCLUDE",
         reason="Removed by Ricky (Dec 5): portal posting lag accepted by both sides; payments are in the running balance."),
    dict(id="C04", refs="F22, F18", topic="The Oct 29 $2,000", tag="Correction from me",
         seen="My Dec 5 email put the $2,000 toward the washer invoice. Your text says it bought the ventless machine, so I’ve shown it that way above.",
         ask="The receipt or model number for the machine, so I can register the warranty.",
         effect="None (machine paid in full)", gate=P, decision="INCLUDE",
         reason="Ricky's email and Tina's text are both in writing. The request is a document, not a price question."),
    dict(id="C05", refs="F05, F21", topic="Washer install labor · INV-017 · $2,399.31", tag="Please send",
         seen="This is most of the remaining balance, and I haven’t been able to see the finished work yet: the 220V-to-120V breaker change with new wire and GFCI, the 2 ft PEX extension, the enclosure with the rear access door to the shutoff and outlet, paint and trim, and the 14 re-secured floor planks.",
         ask="A few photos of the finished area, a short breakdown of hours and materials, and who did the circuit work (and any electrical permit for it).",
         effect="In the balance", gate=P, decision="INCLUDE",
         reason="Invoice text is direct evidence; the request is standard closeout documentation. Market benchmark (F19) deliberately not mentioned."),
    dict(id="C06", refs="F08", topic="Nov 27 repair parts", tag="Question",
         seen="The Nov 27 repair (INV-023) put in a new circulator motor, isolation valves and a thermocouple; the boiler was replaced three days later.",
         ask="Were any of those parts reused or returned? Just want the $348.16 final to reflect whatever happened.",
         effect="May adjust the $348.16 final", gate=P, decision="INCLUDE",
         reason="Both scopes are in LLJ documents; worded as a question with no assumption about the answer."),
    dict(id="C07", refs="F10, F11", topic="Boiler inspection and warranty", tag="Documents",
         seen="Thanks for scheduling the inspection next week and for sending over the warranty info.",
         ask="For my files: the installer’s name and Albany license number, the permit number, and the inspection result once it’s done.",
         effect="None", gate=P, decision="INCLUDE",
         reason="Absence of documents in Ricky's files is a verified gap; the public-portal search result (F11) is NOT stated because a no-match is not proof. Inspection next week and warranty info per Tina's call with Ricky; startup sheet dropped at Ricky's request."),
    dict(id="C08", refs="F12", topic="EST-0077 items", tag="Question",
         seen="EST-0077 (Nov 29) listed a chemical flush, a backflow preventer on the fill line, a gas dirt leg, a chimney-liner check and permit filing. EST-0078 (Nov 30), same base price, doesn’t list them.",
         ask="Which of these were done? Helps with the warranty and inspection.",
         effect="None (scope record)", gate=P, decision="OWNER-EXCLUDE",
         reason="Removed by Ricky (Dec 5): scope record only."),
    dict(id="C09", refs="F15", topic="Signed estimates", tag="Records",
         seen="The EST-0078 “approved and signed” email came Dec 4, but the estimate page still shows Pending; EST-0075 (door) and EST-0076 (repair) also show Pending.",
         ask="Signed PDFs of EST-0078, and EST-0075/0076 if signed.",
         effect="None", gate=P, decision="OWNER-EXCLUDE",
         reason="Removed by Ricky (Dec 5)."),
    dict(id="C10", refs="F04", topic="Nov 27 $4,000 memo", tag="No action needed",
         seen="My memo said washer/dryer and heat; you applied it to the door ($2,497.50) and the repair deposit ($1,502.50).",
         ask="Nothing. Your split works; the open total is the same either way.",
         effect="None", gate=P, decision="OWNER-EXCLUDE",
         reason="Removed by Ricky (Dec 5): no outstanding question."),
    dict(id="C11", refs="F02", topic="Your Dec 4 summary vs the balance", tag="No action needed",
         seen="Bridged in the table at right: your $10,002.87 came before my Dec 4 Zelle; the rest of the difference is the $93 patio credit.",
         ask="Nothing.", effect="Shown in bridge", gate=P, decision="INCLUDE (as bridge table)",
         reason="Arithmetic from Tina's own figures; asserted by script."),
    dict(id="C12", refs="calc", topic="Payment allocation", tag="Footnote",
         seen="The balance does not depend on which invoice each payment is applied to (e.g. the Nov 20 $900 memo says “second St. Joseph payment”).",
         ask="", effect="None", gate=P, decision="INCLUDE (as footnote)",
         reason="Total-basis arithmetic; T5 allocation is an inference but the statement as worded is not."),
    dict(id="C13", refs="F16", topic="Nov 30 email at 10% off vs invoice at 5% off", tag="—",
         seen="Nov 30 email quoted $13,978.80 (10% off); EST-0078/INV-018 are $14,755.40 (5% off), $776.60 apart.", ask="", effect="$776.60",
         gate=dict(G1=True, G2=True, G3=True, G4=False, G5=True, CONF=True), decision="EXCLUDE",
         reason="Documented, but the signed figure governs and the amount is paid. Ricky decided Dec 5: leave it off the one-pager."),
    dict(id="C14", refs="F19", topic="Washer labor vs market build-up", tag="—", seen="INV-017 is $169.31 above the build-up midpoint.", ask="", effect="",
         gate=dict(G1=False, G2=False, G3=False, G4=True, G5=True, CONF=False), decision="EXCLUDE",
         reason="Analyst estimate (low–moderate confidence); a price judgment. The neutral breakdown request (C05) covers the need."),
    dict(id="C15", refs="F13, F17", topic="Boiler price vs market; equipment reference", tag="—", seen="Within market.", ask="", effect="",
         gate=dict(G1=False, G2=False, G3=False, G4=False, G5=True, CONF=False), decision="EXCLUDE",
         reason="Inference from public data; no action for LLJ."),
    dict(id="C16", refs="F11", topic="Public permit search: no boiler permit listed", tag="—", seen="", ask="", effect="",
         gate=dict(G1=True, G2=False, G3=False, G4=False, G5=True, CONF=False), decision="EXCLUDE",
         reason="A no-match public lookup is not proof of no permit and could read as an accusation; covered by the permit-number request in C07."),
    dict(id="C17", refs="F05", topic="INV-017 note ends with an estimate-request sentence", tag="—", seen="", ask="", effect="",
         gate=dict(G1=True, G2=True, G3=False, G4=False, G5=True, CONF=False), decision="EXCLUDE",
         reason="Wording observation only; any reading of it would be speculation."),
    dict(id="C18", refs="F05", topic="INV-017 marked paid and entry deleted on Dec 4 (portal history)", tag="—", seen="", ask="", effect="",
         gate=dict(G1=True, G2=True, G3=False, G4=False, G5=True, CONF=True), decision="EXCLUDE",
         reason="Detail beyond what closeout needs; the current-status point is made neutrally in C02."),
    dict(id="C19", refs="F14", topic="Contract 50/30/20 milestones vs deposit + final", tag="—", seen="", ask="", effect="",
         gate=dict(G1=True, G2=True, G3=True, G4=False, G5=True, CONF=True), decision="EXCLUDE",
         reason="Already paid in full; no action and could read as a complaint."),
    dict(id="C20", refs="F20", topic="September laundry setup (GE stacked unit, 240V circuit) later replaced", tag="—", seen="", ask="", effect="",
         gate=dict(G1=True, G2=False, G3=False, G4=False, G5=True, CONF=True), decision="EXCLUDE",
         reason="Ricky's own cost history; raising it would second-guess a decision. The sale-date request in C01 covers the open fact."),
    dict(id="C21", refs="S13", topic="Patio Phase 2", tag="—", seen="", ask="", effect="",
         gate=dict(G1=True, G2=True, G3=True, G4=False, G5=True, CONF=True), decision="EXCLUDE",
         reason="Planning only; nothing billed or owed, so not part of this reconciliation."),
]
for c in CANDIDATES:
    ok = all(c["gate"].values())
    if c["decision"].startswith("INCLUDE"):
        assert ok, ("included item fails gate", c["id"])
    else:
        assert c["decision"] in ("HOLD", "EXCLUDE", "OWNER-EXCLUDE")
        if c["decision"] == "EXCLUDE":
            assert not ok, c["id"]
ORDER = ["C05", "C04", "C06", "C07"]
TABLE = [next(c for c in CANDIDATES if c["id"] == k) for k in ORDER]
assert {c["id"] for c in TABLE} == {c["id"] for c in CANDIDATES if c["decision"] == "INCLUDE"}


# ---------------------------------------------------------------- arithmetic
def m(x):
    s = f"${abs(x):,.2f}"
    return f"({s})" if x < 0 else s


bal = charges = paid = D("0")
lines = []
for date, item, ref, kind, amt, note in ROWS:
    a = D(amt)
    if kind == "C":
        bal += a; charges += a
    else:
        bal -= a; paid += a
    lines.append((date, item, ref, kind, a, bal, note))
assert charges == C["billed_all"] and paid == C["cash_total"] + C["credit_total"] and bal == C["payable_net"]
b = D("0")
for _, v in BRIDGE:
    if v is None:
        assert b == C["after_t8"], b
    else:
        b += v
assert b == bal == C["payable_net"], b
assert C["after_t8"] == C["demand_total"] - C["repl_open_before"]
assert D("3900") + D("700") - D("4507") == C["patio_over"]

# ---------------------------------------------------------------- HTML
tr = []
for date, item, ref, kind, a, bb, note in lines:
    cls = "credit" if item.startswith("Credit") else ("pay" if kind == "P" else "chg")
    refh = f' <span class="ref">· {ref}</span>' if ref and ref != "Credit" else ""
    tr.append(f'<tr class="{cls}"><td>{date}</td><td><b>{item}</b>{refh}</td>'
              f'<td class="num">{m(a) if kind=="C" else ""}</td><td class="num">{"−"+m(a) if kind=="P" else ""}</td>'
              f'<td class="num bal">{m(bb)}</td><td class="cm">{note}</td></tr>')
br = []
run = D("0")
for i, (label, v) in enumerate(BRIDGE):
    if v is None:
        br.append(f'<tr class="sub"><td>{label}</td><td class="num"><b>{m(run)}</b></td></tr>')
        continue
    run += v
    br.append(f'<tr><td>{label}</td><td class="num">{m(v) if i == 0 else "−" + m(-v)}</td></tr>')
br.append(f'<tr class="tot"><td>Balance, same as the running total</td><td class="num">{m(run)}</td></tr>')

TAGC = {"Please confirm": "t-conf", "Portal update": "t-port", "Correction from me": "t-corr", "Documents": "t-doc", "Please send": "t-conf",
        "Question": "t-q", "Records": "t-doc", "No action needed": "t-ok"}
GROUPS = [("Laundry: washer install and machine", "g-ldy", ["C05", "C04"]),
          ("Boiler: repair and replacement closeout", "g-blr", ["C06", "C07"])]
assert [k for _, _, ks in GROUPS for k in ks] == ORDER
it = []
n = 0
for gname, gcls, ids in GROUPS:
    it.append(f'<tr class="ghead {gcls}"><td colspan="5">{gname}</td></tr>')
    for c in (next(x for x in TABLE if x["id"] == k) for k in ids):
        n += 1
        it.append(f'<tr class="{gcls}"><td class="n">{n}</td><td><b>{c["topic"]}</b><span class="tag {TAGC[c["tag"]]}">{c["tag"]}</span></td>'
                  f'<td>{c["seen"]}</td><td>{c["ask"]}</td><td class="eff">{c["effect"]}</td></tr>')
foot = next(c for c in CANDIDATES if c["id"] == "C12")["seen"]

html = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<title>St. Joseph projects: payments, running balance and open items (Dec 5, 2026)</title>
<style>
@page {{ size: Letter; margin: 0.36in 0.42in; }}
* {{ box-sizing: border-box; }}
body {{ font-family: Inter, "Helvetica Neue", Arial, sans-serif; color: #1d2733; font-size: 9.2px; line-height: 1.3; margin: 0; }}
.kick {{ font-size: 7.6px; letter-spacing: .08em; text-transform: uppercase; color: #5a6574; }}
h1 {{ font-size: 17px; margin: 1px 0 3px; color: #14324f; }}
h2 {{ font-size: 11.5px; margin: 6px 0 3px; color: #14324f; }}
p.lede {{ margin: 0 0 6px; font-size: 10px; }}
table {{ width: 100%; border-collapse: collapse; }}
th {{ background: #14324f; color: #fff; text-align: left; font-weight: 600; padding: 3.2px 5px; font-size: 8.8px; }}
td {{ padding: 2.5px 5px; border-bottom: 1px solid #e1e6ec; vertical-align: top; }}
.num {{ text-align: right; white-space: nowrap; font-variant-numeric: tabular-nums; }}
th.num {{ text-align: right; }}
.bal {{ font-weight: 600; }}
.ref {{ color: #5a6574; }}
tr.chg td {{ background: #dfeafa; }}
tr.pay td {{ background: #e4f4e6; }}
tr.credit td {{ background: #c6e8b4; }}
tr.ghead td {{ font-weight: 700; font-size: 8.4px; letter-spacing: .05em; text-transform: uppercase; padding-top: 3.5px; padding-bottom: 3.5px; }}
tr.g-ldy td {{ background: #fdf6ea; }} tr.ghead.g-ldy td {{ background: #f3e1bd; color: #5e410c; }}
tr.g-blr td {{ background: #f3f0fa; }} tr.ghead.g-blr td {{ background: #ddd5f0; color: #3a2b66; }}
.legend {{ font-size: 8.2px; color: #5a6574; margin: 3px 0 0; }}
.sw {{ display: inline-block; width: 9px; height: 9px; border-radius: 2px; vertical-align: -1px; margin: 0 3px 0 10px; border: 1px solid #c3ccd6; }}
.cm {{ color: #36424f; }}
tr.tot td {{ border-top: 2px solid #14324f; border-bottom: none; font-weight: 700; background: #eef2f6; font-size: 10px; }}
.grid {{ display: grid; grid-template-columns: 1.35fr 1fr; gap: 12px; align-items: start; margin-top: 2px; }}
.box {{ border: 1px solid #d5dce4; border-radius: 4px; padding: 5px 7px; background: #fafbfc; }}
.box p {{ margin: 0 0 3px; }}
td.n {{ width: 14px; color: #5a6574; font-weight: 700; }}
td.eff {{ white-space: nowrap; color: #36424f; }}
.tag {{ display: inline-block; margin-top: 2px; font-size: 7.6px; font-weight: 700; letter-spacing: .04em; text-transform: uppercase; padding: 0.5px 4px; border-radius: 6px; }}
.t-conf {{ background: #fff0c2; color: #6b4e00; }} .t-port {{ background: #e3eefb; color: #1b4a80; }}
.t-corr {{ background: #f1e6fb; color: #5a2d82; }} .t-doc {{ background: #e8f1ea; color: #22593a; }}
.t-q {{ background: #fdeadf; color: #7a3a12; }} .t-ok {{ background: #eceff2; color: #44505c; }}
td b + .tag {{ display: block; width: max-content; }}
.foot {{ font-size: 8.2px; color: #5a6574; margin-top: 4px; }}
</style></head><body>
<div class="kick">St. Joseph projects · LLJ Home Services · as of December 5, 2026</div>
<h1>Projects, payments and the $700 credit, with what’s left to square up</h1>
<p class="lede">Tina, thanks for all the work at St. Joseph. I lined everything up by date so we’re working from the same numbers, and listed the few things I still need to close out my files. If anything doesn’t match your records, send me the line and I’ll check it on my side.</p>
<table>
<tr><th style="width:7%">Date</th><th style="width:31%">Item</th><th class="num" style="width:10%">Charge</th><th class="num" style="width:11%">Payment / credit</th><th class="num" style="width:10%">Balance</th><th>Comment</th></tr>
{''.join(tr)}
<tr class="tot"><td></td><td>Totals</td><td class="num">{m(charges)}</td><td class="num">−{m(paid)}</td><td class="num">{m(bal)}</td><td>Balance as of Dec 5</td></tr>
</table>
<p class="legend">Row colors:<span class="sw" style="background:#dfeafa"></span>project charge<span class="sw" style="background:#e4f4e6"></span>payment<span class="sw" style="background:#c6e8b4"></span>credit</p>
<div class="grid">
<div class="box">
<p><b>What makes up the {m(bal)}:</b> the boiler repair final ({m(C["repair_open"])}) and the washer install labor ({m(C["washer_open"])}), less the patio overpayment ({m(C["patio_over"])}) and the extra $0.20 on the Dec 4 Zelle. Everything else is paid in full.</p>
<p class="foot" style="margin:0">{foot}</p>
</div>
<div>
<table>
<tr><th>Lining up with your Dec 4 numbers</th><th class="num">Amount</th></tr>
{''.join(br)}
</table>
</div>
</div>
<h2>Open items to square up together</h2>
<table>
<tr><th></th><th style="width:17%">Topic</th><th style="width:40%">What I’m seeing</th><th style="width:29%">What would help</th><th>Balance effect</th></tr>
{''.join(it)}
</table>
<p class="foot">Amounts are from your invoices and portal as of Dec 5 and my payment records. Nothing here questions the work itself; it’s just so I have a complete record. Thank you!</p>
</body></html>
"""
HTML_F.write_text(html)

# ---------------------------------------------------------------- certification checks on the rendered text
text = re.sub(r"<style.*?</style>", " ", html, flags=re.S)
text = re.sub(r"<[^>]+>", " ", text)
cert = []

# (a) every dollar figure traces to the records or script arithmetic
allowed = set(C.values())
for s in STM:
    for k in ("billed", "llj_credits", "llj_open"):
        try:
            allowed.add(D(s[k]))
        except Exception:
            pass
    for ln in s.get("lines", []):
        for v in (ln if isinstance(ln, (list, tuple)) else ln.values()):
            try:
                allowed.add(D(str(v).replace("$", "").replace(",", "")))
            except Exception:
                pass
    for sc in s.get("sched", []):
        allowed.add(D(sc[2]))
for _, _, _, _, a, bb, _ in lines:
    allowed.update({a, abs(bb)})
allowed.update({abs(v) for _, v in BRIDGE if v is not None})
allowed.update({D("3900"), D("13978.80"), D("776.60"), charges, paid})
found = [D(x.replace(",", "")) for x in re.findall(r"\$([\d,]+(?:\.\d\d)?)", text)]
bad = [x for x in found if x not in allowed and x.quantize(D("0.01")) not in allowed]
assert not bad, ("untraced dollar figures", bad)
cert.append(f"PASS  {len(found)} dollar figures on the page; all trace to records or script arithmetic")

# (b) tone: no fault, intent or price-judgment words
BANNED = ["overcharg", "overbill", "inflat", "above market", "markup", "mark-up", "profit", "unlicensed", "illegal",
          "fraud", "mistake", "wrong", "dispute", "demand", "refuse", "fault", "should have", "suspicious", "padded",
          "benchmark", "market", "too high", "excessive", "deleted", "estimate for this job"]
low = text.lower()
hits = [w for w in BANNED if w in low]
assert not hits, ("tone words", hits)
cert.append(f"PASS  tone screen: none of {len(BANNED)} fault/intent/price-judgment terms present")

# (c) no internal evidence labels or source tags
LABELS = ["VERIFIED", "REPORTED", "INFERENCE", "OWNER-CONFIRMED", "NEEDS EVIDENCE", "PENDING", "[S", "F0", "F1", "F2"]
lh = [w for w in LABELS if w in text]
assert not lh, ("internal labels", lh)
cert.append("PASS  no internal evidence labels, finding IDs or source tags")

# (d) privacy: no phone, email, card/account, transaction numbers or personal addresses
PRIV = [r"\b\d{3}[-. )]\s?\d{3}[-. ]\d{4}\b", r"@\w+\.\w+", r"\b\d{9,}\b", r"\b\d{4}[ -]\d{4}[ -]\d{4}\b", r"\bFL\s?\d{5}\b", r"\+1\s?\d{6,}"]
ph = [p for p in PRIV if re.search(p, text)]
assert not ph, ("private identifiers", ph)
cert.append("PASS  privacy screen: no phone, email, account, card or transaction numbers")

# (e) arithmetic
cert.append(f"PASS  running balance: charges {m(charges)} − payments/credit {m(paid)} = {m(bal)} = calc_results payable_net")
cert.append(f"PASS  bridge from Tina's $10,002.87 ties to {m(b)}; patio $3,900 + $700 − $4,507 = ($93.00)")

# (f) gate
inc = [c for c in CANDIDATES if c["decision"].startswith("INCLUDE")]
cert.append(f"PASS  gate: {len(inc)} included (all pass G1–G5 + high confidence); "
            f"{sum(c['decision']=='OWNER-EXCLUDE' for c in CANDIDATES)} removed by Ricky; {sum(c['decision']=='EXCLUDE' for c in CANDIDATES)} excluded by the gate")

# (g) one page
subprocess.run(["node", str(HERE / "render_onepager.js")], check=True)
pages = int(re.search(r"Pages:\s+(\d+)", subprocess.run(["pdfinfo", str(PDF_F)], capture_output=True, text=True).stdout).group(1))
assert pages == 1, ("pages", pages)
cert.append("PASS  rendered PDF is exactly 1 page (Letter)")

# ---------------------------------------------------------------- write CSVs and certificate
with open(OUT / "St_Joseph_LLJ_OnePager_Running_Balance_2026-12-05.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["date_2026", "item", "reference", "charge", "payment_or_credit", "running_balance", "comment"])
    for date, item, ref, kind, a, bb, note in lines:
        w.writerow([date, item, ref, f"{a:.2f}" if kind == "C" else "", f"{a:.2f}" if kind == "P" else "", f"{bb:.2f}", note])
    w.writerow(["", "Totals", "", f"{charges:.2f}", f"{paid:.2f}", f"{bal:.2f}", "Balance as of Dec 5"])
with open(OUT / "St_Joseph_LLJ_OnePager_Gate_Log_2026-12-05.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["id", "finding_refs", "topic", "tag_on_page", "decision", *GATE.keys(), "reason", "text_on_page"])
    for c in CANDIDATES:
        w.writerow([c["id"], c["refs"], c["topic"], c["tag"], c["decision"],
                    *["pass" if c["gate"][k] else "FAIL" for k in GATE], c["reason"],
                    (c["seen"] + " | " + c["ask"]) if c["decision"].startswith("INCLUDE") else ""])
    w.writerow([])
    for k, v in GATE.items():
        w.writerow([k, v])
(HERE / "onepager_certificate.txt").write_text(
    "One-pager certification (automated checks in calc/one_pager.py; all must pass or the build stops)\n"
    + "\n".join(cert) + "\n\nGate criteria:\n" + "\n".join(f"  {k}: {v}" for k, v in GATE.items()) + "\n")
print("\n".join(cert))
