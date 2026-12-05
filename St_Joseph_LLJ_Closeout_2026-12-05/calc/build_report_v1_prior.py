"""Builds the HTML source and findings CSV from calc_results.json (decimal strings)."""
import csv
import json
from decimal import Decimal as D
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE.parent
C = {k: D(v) for k, v in json.loads((HERE / "calc_results.json").read_text()).items()}


def d(x, sign=False):
    x = D(x)
    s = f"${abs(x):,.2f}"
    if x < 0:
        return f"−{s}"
    return ("+" if sign and x > 0 else "") + s


G = "https://mail.google.com/mail/u/0/#all/"
SW = "https://app.simplywise.com/"
SRC = [
    # id, title, detail, url, status
    ("S01", "Codex handoff (input file)", "St_Joseph_LLJ_Codex_Handoff.md · snapshot Dec 5, 2026", "", "Input, read in full"),
    ("S02", "Payment ledger (input file)", "St_Joseph_LLJ_Payment_Ledger.csv · 8 rows, status as of Dec 5", "", "Input, read in full"),
    ("S03", "Prior final register & report (input PDF, 7 pp.)", "Register pp.1–2 control status; Addendum p.3; Market review pp.4–7", "", "Input, starting point only"),
    ("S04", "Tina — “Invoice Balance Summary” email", "Dec 4, 3:20 p.m. ET · $10,002.87 requested by 5 p.m.", G + "1a242b704df8de6c", "Re-read Dec 5"),
    ("S05", "LLJ — INV-018 “Boiler Balance” email", "Dec 4, 2:49 p.m. ET", G + "1a2429a8ebc37bb4", "Re-read Dec 5"),
    ("S06", "LLJ — INV-017 “washer project Balance” email", "Dec 4, 2:51 p.m. ET", G + "1a2429c63f143550", "Re-read Dec 5"),
    ("S07", "LLJ — INV-023 “balance for boiler repair” email", "Dec 4, 3:01 p.m. ET", G + "1a242a5d3f26c486", "Re-read Dec 5"),
    ("S08", "SimplyWise — EST-0078 approved and signed", "Dec 4, 3:25 p.m. ET · $14,755.40", G + "1a242bc23a0524aa", "Re-read Dec 5"),
    ("S09", "Owner text-message summary (secondary)", "Dec 5, 1:29 p.m. ET · not the raw SMS thread", G + "1a247786d698ab68", "Re-read Dec 5"),
    ("S10", "Venmo receipt — Oct 19, $484.62", "Saint Joseph plumbing memo", G + "1a1543173ccbad6e", "Per S01/S03"),
    ("S11", "Venmo receipt — Oct 29, $2,000.00", "Appliance work, Saint Joseph", G + "1a18a0c9eaaa6d7c", "Per S01/S03"),
    ("S12", "Patio EST-78f4 approval (signed Nov 5)", "", G + "1a1a95afaa2fce33", "Per S01/S03"),
    ("S13", "Tina — Nov 4 Phase 2 scope email", "", G + "1a1a71f6bebccc64", "Per S01/S03"),
    ("S14", "Invoice 9 — kitchen plumbing", "$484.62", SW + "invoice-preview/1b7205ad-df7c-4a0c-ab91-f61ae11ea84f", "Portal, not re-opened*"),
    ("S15", "EST-78f4 — patio Phase 1", "$4,507 fixed", "https://simplywise.com/interactive-estimate-preview/d03cd3a2-9acd-4744-84e9-77097f222f43", "Portal, not re-opened*"),
    ("S16", "Invoice 12 — patio Phase 1", "LLJ entries $2,000 + $700 + $1,807", SW + "invoice-preview/207ae338-220c-46f9-9c9e-be2bafc9948e", "Portal, not re-opened*"),
    ("S17", "EST-0075 — exterior door", "", "https://simplywise.com/interactive-estimate-preview/b47e06e8-b65f-4720-9a7e-fc70332ff7dd", "Portal, not re-opened*"),
    ("S18", "Invoice 13 — exterior door", "Credited $2,497.50 Dec 4", SW + "invoice-preview/c371f765-abdd-44ea-be14-c3160fd100b1", "Portal, not re-opened*"),
    ("S19", "EST-0076 — earlier boiler repair", "", "https://simplywise.com/interactive-estimate-preview/6ccda4cc-a910-4f44-b6b4-7ecb97fecb3b", "Portal, not re-opened*"),
    ("S20", "INV-023 — earlier boiler repair", "$1,850.66; $1,502.50 “cash” credit", SW + "invoice-preview/3678696d-39db-4081-90f1-aba435c84ce0", "Portal, not re-opened*"),
    ("S21", "EST-0078 — boiler replacement", "Signed scope, 50/30/20", SW + "estimation-preview-v2/d0625359-d839-49b9-a411-e55826da522d", "Portal, not re-opened*"),
    ("S22", "INV-018 — boiler replacement", "$14,755.40 less $7,500", SW + "invoice-preview/e17db7b2-360f-4327-8158-9d9fac216bbf", "Portal, not re-opened*"),
    ("S23", "INV-017 — washer / enclosure", "$2,399.31; paid 2:52:04 → deleted 2:52:32 p.m.", SW + "invoice-preview/a1dd4104-55ed-4ee5-991f-a7cbb695dfd7", "Portal, not re-opened*"),
    ("S24", "City of Albany public permit search", "Address + parcel 65.82-1-16", "https://albanyny-energovpub.tylerhost.net/Apps/SelfService#/search?m=2&ps=10&pn=1&em=true&st=1%20ST%20JOSEPH", "Re-checked Dec 5"),
    ("S25", "Permit BLDG21-27673", "Building–Alteration, applied 6/16/2021, closed", "https://albanyny-energovpub.tylerhost.net/Apps/SelfService#/permit/7909297b-a8a5-43ca-840f-4947eac12838", "Re-checked Dec 5"),
    ("S26", "Albany Citizen Self-Service portal guide", "", "https://www.albanyny.gov/2156/Citizens-Self-Service-Portal", "Per S03"),
    ("S27", "Albany BRC forms & informationals", "", "https://www.albanyny.gov/687/BRC-Forms-Informationals", "Per S03"),
    ("S28", "Albany fee chart (p.2)", "$50 1–2 family mechanical + $20 boiler/furnace surcharge", "https://www.albanyny.gov/DocumentCenter/View/2387/Fee-Chart#page=2", "Per S03"),
    ("S29", "Albany Class A plumbers roster (2025)", "PLBG21-147, PLBG21-151", "https://www.albanyny.gov/DocumentCenter/View/2375/Class-A-Plumbers", "Per S03"),
    ("S30", "F.W. Webb — PurePro Advantage AG4-HN, SKU 496454", "Specs; structured price $3,311.89; account required", "https://www.fwwebb.com/product/Advantage/PurePro-Advantage-Water-Boiler/AG4-HN/496454", "Re-checked Dec 5"),
    ("S31", "AF Supply — Burnham X-204N-TH", "$2,746.42 (list $3,329)", "https://www.afsupply.com/burnham-x-204n-th-gas-fired-chimney-vent-cast-iron-water-boiler-w-taco-pump-ng.html", "Re-checked Dec 5"),
    ("S32", "SupplyHouse — Burnham X-204N-TH", "$2,954.14, backordered", "https://www.supplyhouse.com/Burnham-X-204N-TH-X-204-77000-BTU-Output-3-Section-Gas-Boiler-NG", "Re-checked Dec 5"),
    ("S33", "Empire State Plumbing — heating replacement cost guide", "11 gas boiler installs Nov 2025–Nov 2026", "https://empirestateplumbing.com/resources/heating-replacement-cost-guide/", "Re-checked Dec 5"),
    ("S34", "Grasshopper — published pricing", "“Current as of August 2026”", "https://gograsshopper.com/pricing/", "Re-checked Dec 5"),
    ("S35", "Sammy’s HVAC — boiler installation cost guide", "Glenville-based; advertised", "https://sammyshvac23.com/services/boiler-installation.html", "Re-checked Dec 5"),
    ("S36", "The Radiant Store — Troy guidance", "$4,000–$10,000+", "https://theradiantstore.com/blog/5-signs-your-old-boiler-is-costing-you-more-than-a-monthly-utility-bill", "Per S03, not re-checked"),
    ("S37", "Empire State Plumbing — Albany", "Example bidder only", "https://empirestateplumbing.com/albany/", "Per S03"),
    ("S38", "James D. Warren & Son", "Example bidder only", "https://jamesdwarren.com/about-us", "Per S03"),
    ("S39", "Pre-work estimate photos (5)", "Embedded in S03 p.7; reproduced in Appendix D", "", "Reviewed"),
    ("S40", "Gmail search, Dec 5 (read-only)", "LLJ/Tina/Zelle/boiler messages after Dec 3: none newer than S09", "", "Checked Dec 5"),
]
SRC_URL = {s[0]: s[3] for s in SRC}


def s(*ids):
    out = []
    for i in ids:
        u = SRC_URL.get(i, "")
        out.append(f'<a class="src" href="{u}">{i}</a>' if u else f'<span class="src">{i}</span>')
    return '<span class="srcs">[' + ", ".join(out) + "]</span>"


BADGE = {
    "VERIFIED": ("✔", "b-ver"), "OWNER-CONFIRMED": ("●", "b-own"), "REPORTED": ("◐", "b-rep"),
    "VISUAL": ("◉", "b-vis"), "PENDING": ("◷", "b-pen"), "NEEDS EVIDENCE": ("▲", "b-nee"),
    "INFERENCE": ("≈", "b-inf"), "CONDITIONAL": ("⇢", "b-con"), "HOLD": ("■", "b-hold"),
    "PLANNING": ("○", "b-inf"), "INFO": ("i", "b-inf"),
}


def b(label, text=None):
    g, cls = BADGE[label]
    return f'<span class="badge {cls}"><span class="g">{g}</span>{text or label}</span>'


# ---------------------------------------------------------------- waterfall SVG
def waterfall():
    steps = [
        ("Tina’s Dec 4 demand", C["demand_total"], "total", "REPORTED"),
        ("Pending Zelle applied to INV-018 (cap at invoice)", -C["repl_open_before"], "delta", "PENDING"),
        ("Open lines if Zelle settles", C["repair_open"] + D("2399.31"), "total", "CONDITIONAL"),
        ("Washer line held for corrected statement", -D("2399.31"), "delta", "HOLD"),
        ("Supported open now (repair, per LLJ split)", C["repair_open"], "total", "NEEDS EVIDENCE"),
    ]
    W, H, left, top, bh, gap = 690, 205, 250, 8, 28, 11
    scale = (W - left - 90) / float(C["demand_total"])
    y = top
    run = D(0)
    out = [f'<svg viewBox="0 0 {W} {H}" width="100%" role="img" aria-label="Balance bridge from Tina’s demand to supported balance">']
    fills = {"REPORTED": "#c98a1c", "PENDING": "#2f6db3", "CONDITIONAL": "#5b6b80", "HOLD": "#8a8f98", "NEEDS EVIDENCE": "#b8461e"}
    pats = {"PENDING": 'url(#dots)', "HOLD": 'url(#hatch)'}
    out.append('<defs><pattern id="hatch" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><rect width="6" height="6" fill="#d9dce1"/><line x1="0" y1="0" x2="0" y2="6" stroke="#8a8f98" stroke-width="2.4"/></pattern>'
               '<pattern id="dots" width="5" height="5" patternUnits="userSpaceOnUse"><rect width="5" height="5" fill="#d7e4f5"/><circle cx="2.5" cy="2.5" r="1.3" fill="#2f6db3"/></pattern></defs>')
    for label, val, kind, lab in steps:
        if kind == "total":
            x0, x1 = 0, float(val)
            run = val
        else:
            x0, x1 = float(run + val), float(run)
            run = run + val
        xa = left + x0 * scale
        wd = max((x1 - x0) * scale, 2)
        fill = pats.get(lab, fills[lab])
        out.append(f'<text x="{left-8}" y="{y+bh/2+4}" text-anchor="end" font-size="10.5" fill="#1d2633">{label}</text>')
        out.append(f'<rect x="{xa:.1f}" y="{y}" width="{wd:.1f}" height="{bh}" fill="{fill}" stroke="{fills[lab]}" stroke-width="1.2"/>')
        valtxt = d(val) if kind == "total" else d(val)
        out.append(f'<text x="{xa+wd+6:.1f}" y="{y+bh/2+4}" font-size="10.5" font-weight="600" fill="#1d2633">{valtxt}</text>')
        y += bh + gap
    out.append("</svg>")
    return "".join(out)


# ---------------------------------------------------------------- findings / tracker rows
FIND = [
    # id, area, finding, label, dollar_impact, decision, why, resolve, owner, priority, sources
    ("F01", "Cash", f"Verified cash paid to LLJ-related payees is {d(C['verified_cash'])} ({d(C['zelle_posted'])} posted Zelle to Tina + {d(C['venmo_completed'])} completed Venmo to Shawn). A further {d(C['pending'])} Zelle (Dec 4) was pending at the Dec 5 check and is not counted as paid.",
     "VERIFIED", d(C['pending']) + " pending", "Do not resend; wait for bank status", "A pending transfer can still settle or fail; counting it early would overstate payments.", "Bank posting record for the Dec 4 Zelle; LLJ posting to INV-018", "Ricky (bank)", 1, "S02, S01, S40"),
    ("F02", "Demand", f"Tina’s {d(C['demand_total'])} demand is arithmetically correct for its inputs, but it was issued before the {d(C['pending'])} Zelle and includes a washer line LLJ’s own portal had marked paid and then deleted that afternoon.",
     "REPORTED", d(C['demand_total']), "Do not pay as billed", "The demand is the issuer’s claim, not a reconciled balance.", "One corrected invoice-by-invoice statement", "LLJ", 1, "S04, S23"),
    ("F03", "Replacement", f"INV-018 open before the pending Zelle: {d(C['repl_open_before'])}. If {d(C['pending'])} settles and is applied, INV-018 is $0.00 with a $0.20 excess, held separately until LLJ says how it is applied.",
     "PENDING", "$0.20 excess", "Confirm application; no further replacement payment", "Prevents a duplicate payment and keeps the excess traceable.", "LLJ receipt applying the Zelle to INV-018", "LLJ", 1, "S05, S22, S02"),
    ("F04", "$4,000 split", f"The Nov 27 $4,000 memo says washer/dryer and heat; LLJ applies it to the door ($2,497.50) and the earlier repair ($1,502.50, labeled “cash”). Across door + repair + washer, the open total is {d(C['door_repair_washer_open'])} under any split; the split decides which invoice stays open, not the total, unless the washer invoice changes.",
     "REPORTED", "$0 net; decides which line is open", "Confirm split once; record the transfer once", "Mislabeling one transfer can make it look like two payments or none.", "LLJ written allocation of the $4,000 Zelle", "LLJ", 2, "S02, S04, S18, S20"),
    ("F05", "Washer", f"INV-017 ({d('2399.31')}) was emailed at 2:51 p.m. as “washer project Balance,” marked paid at 2:52:04 p.m., deleted at 2:52:32 p.m., and billed in full at 3:20 p.m. The portal also shows a Dec 4, 2027 due date. The Oct 29 $2,000 appliance Venmo has no invoice tie.",
     "NEEDS EVIDENCE", "Up to " + d('2399.31') + "; " + d(C['washer_if_venmo']) + " if $2,000 Venmo applies", "Hold this line", "The record conflicts with itself; the email subject “Balance” may or may not mean net of a prior payment.", "Void/reissue explanation; whether the $2,000 Venmo applies; completion evidence", "LLJ", 1, "S06, S04, S23, S11"),
    ("F06", "Patio", f"LLJ shows Invoice 12 paid ({d(C['patio_llj'])} = $2,000 + $700 + $1,807); identifiable bank payments total {d(C['patio_bank'])}. Gap {d(C['patio_gap'])}: the $700 entry has no matching transfer, and $1,000 + $900 = $1,900 vs the $1,807 installment ($93 over).",
     "INFERENCE", d(C['patio_gap']) + " receipt tie-out (not a payable)", "Ask source of the $700 entry only for the cash audit", "Unexplained credits can later be reversed or double-used.", "LLJ receipt detail for the $700 and $1,807 entries", "LLJ", 3, "S16, S02"),
    ("F07", "Plumbing", f"Invoice 9 ({d('484.62')}) is matched to the Oct 19 Venmo, but LLJ’s portal had not posted the credit. It is not in Tina’s demand; left uncorrected, LLJ’s portal open total after the pending Zelle would read {d(C['portal_open_after'])}.",
     "VERIFIED", "$484.62 (records only)", "Ask LLJ to post the credit", "Prevents a future re-bill of a paid invoice.", "LLJ portal credit on Invoice 9", "LLJ", 2, "S10, S14"),
    ("F08", "Earlier repair", f"INV-023 shows {d(C['repair_open'])} open after LLJ’s $1,502.50 credit. Both repair and replacement scopes include a circulator and valves; the AG4-HN ships with a Taco 007e circulator. No overlap or reuse is documented either way.",
     "NEEDS EVIDENCE", "≤ " + d(C['repair_open']), "Pay only after split confirmed; ask about reuse/credit", "Repair parts may have been removed with the old boiler; that is a question, not a duplicate-billing finding.", "LLJ note on repair parts removed/reused and any credit", "LLJ", 2, "S19, S20, S21, S30"),
    ("F09", "Control total", f"Whole-account cash test: billed {d(C['billed_total'])} − all cash incl. pending {d(C['cash_if_settles'])} = {d(C['cash_basis_open'])}. LLJ’s position after the pending Zelle is {d(C['after_pending'])}; the {d(C['after_pending']-C['cash_basis_open'])} difference equals the unallocated $2,000 Venmo less the $607 patio gap.",
     "INFERENCE", d(C['cash_basis_open']) + " control", "Any final settlement should reconcile to this", "One number ties every invoice to every transfer; reconciling items must be explained.", "Corrected statement covering all seven projects", "Analyst/LLJ", 2, "calc"),
    ("F10", "Boiler closeout", "The boiler is operating (owner-confirmed) and substantial installed scope is visible in owner-reviewed media. No installer legal name, license number, permit ID, inspection booking/result, startup record or warranty paperwork has been received. Tina’s plan to schedule an inspection Monday, Dec 7 is not a booking.",
     "NEEDS EVIDENCE", "Compliance, not dollars", "Request closeout packet", "Operating heat is not proof of permit, inspection or license.", "Installer/license, permit ID, inspection result, startup sheet, warranty registration", "LLJ", 1, "S09, S08, S22"),
    ("F11", "Permit search", "Dec 5 re-check of Albany’s public portal (address and parcel) still returns only BLDG21-27673 (2021 building alteration, closed). No boiler permit or inspection appears publicly.",
     "VERIFIED", "Compliance", "Ask LLJ for permit ID first", "A no-match public search is not proof of no permit; records may be pending or indexed differently.", "Permit/application ID from LLJ; then City BRC check with owner approval", "LLJ / City", 1, "S24, S25"),
    ("F12", "Boiler price", f"{d(C['signed'])} is high for a routine chimney-vented swap but sits {C['pos_emp']}% into the only local completed-job range ($11,900–$20,600). Above-market pricing for the installed scope cannot be established without matched same-scope quotes.",
     "INFERENCE", "Informational", "Optional: two itemized Albany bids", "Separates the one price question from the accounting corrections.", "Two dated, itemized same-scope Albany quotes", "Ricky (optional)", 3, "S30–S35"),
    ("F13", "Milestones", f"Signed 50/30/20 = {d(C['ms50'])} / {d(C['ms30'])} / {d(C['ms20'])}. The $7,500 deposit was {d(C['dep_over_50'])} above 50% and is fully credited. If the pending Zelle settles, 100% of the replacement is paid before closeout documents arrive.",
     "VERIFIED", "None (already sent)", "Use remaining open lines and records request to close out", "Closeout documents are the remaining deliverables on the boiler.", "Closeout packet (F10)", "Ricky", 2, "S21, S22, S02"),
    ("F14", "Sequencing", "The EST-0078 signed approval is time-stamped Dec 4, 3:25 p.m. ET, after the Nov 30 deposit and the 2:49 p.m. balance invoice. The installation and startup date is not documented.",
     "INFO", "None", "Ask for installation/startup date", "Dates matter for warranty start and permit timing.", "Startup record with date", "LLJ", 3, "S08, S05"),
    ("F15", "Price history", f"Nov 29 quote $15,532.00; Nov 30 email {d(C['email_nov30'])} (= 10% off); signed {d(C['signed'])} (= 5% off). The signed figure governs; it is {d(C['signed_vs_nov30'])} above the Nov 30 email figure.",
     "INFO", d(C['signed_vs_nov30']) + " (informational)", "Raise only if the 10% figure was the understood price", "Keeps one contract price on record.", "None needed unless Ricky disputes", "Ricky", 3, "S01, S08"),
    ("F16", "Equipment reference", "Webb’s page still carries $3,311.89 in structured data for the AG4-HN (account required to order), but displayed prices for larger sibling models are lower (AG5-HN $2,534.63; AG6-HN $2,905.82). $3,311.89 may be a list rather than net figure.",
     "INFERENCE", "Weakens the equipment reference", "Treat equipment cost as unverified", "The contract-minus-equipment figure is not a labor or margin figure in any case.", "LLJ supplier invoice (optional) or trade quote", "—", 3, "S30"),
]

with open(OUT / "St_Joseph_LLJ_Findings_and_Closeout_2026-12-05.csv", "w", newline="") as fh:
    wr = csv.writer(fh)
    wr.writerow(["id", "area", "finding", "evidence_label", "dollar_impact", "decision_impact", "why_it_matters", "resolving_document_or_action", "owner", "priority_1_high", "source_ids"])
    for r in FIND:
        wr.writerow(r)

# ---------------------------------------------------------------- HTML
css = (HERE / "report.css").read_text()
html = (HERE / "report_template.html").read_text()


def srcrows():
    rows = []
    for sid, t, det, u, st in SRC:
        link = f'<a href="{u}">{t}</a>' if u else t
        rows.append(f"<tr><td class='mono'>{sid}</td><td>{link}<div class='sub'>{det}</div></td><td>{st}</td></tr>")
    return "\n".join(rows)


def findrows(ids):
    rows = []
    for r in FIND:
        if r[0] in ids:
            rows.append(f"<tr><td class='mono'>{r[0]}</td><td><b>{r[1]}</b> {b(r[3])}<div>{r[2]}</div></td><td style='text-align:right'>{r[4]}</td><td>{r[6]}</td><td>{r[7]}</td><td class='srccell'>{s(*[x.strip() for x in r[10].replace('–', ',').split(',') if x.strip().startswith('S')]) if 'S' in r[10] else '[calc]'}</td></tr>")
    return "\n".join(rows)


repl = {k: d(v) for k, v in C.items() if k not in ("pos_emp", "pos_gh", "n_checks")}
repl.update(pos_emp=str(C["pos_emp"]), pos_gh=str(C["pos_gh"]), n_checks=str(C["n_checks"]))
for k, v in repl.items():
    html = html.replace("{{" + k + "}}", v)
html = html.replace("{{CSS}}", css).replace("{{WATERFALL}}", waterfall()).replace("{{SOURCES}}", srcrows())
html = html.replace("{{FIND_ALL}}", findrows([f[0] for f in FIND]))

import re
html = re.sub(r"\{\{B:([A-Z\- ]+)(?:\|([^}]*))?\}\}", lambda mm: b(mm.group(1), mm.group(2)), html)
html = re.sub(r"\{\{S:([^}]*)\}\}", lambda mm: s(*[x.strip() for x in mm.group(1).split(",")]), html)
left = re.findall(r"\{\{[^}]*\}\}", html)
assert not left, left
(OUT / "St_Joseph_LLJ_Closeout_Report_2026-12-05.html").write_text(html)
print("ok", len(html))
