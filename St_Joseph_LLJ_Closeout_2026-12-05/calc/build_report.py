"""Builds the HTML source and findings CSV from calc_results.json and statements.json (version 4: laundry correction)."""
import csv
import json
import re
from decimal import Decimal as D
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE.parent
C = {k: D(v) for k, v in json.loads((HERE / "calc_results.json").read_text()).items()}
STMTS = json.loads((HERE / "statements.json").read_text())


def d(x, sign=False):
    x = D(x)
    s = f"${abs(x):,.2f}"
    if x < 0:
        return f"−{s}"
    return ("+" if sign and x > 0 else "") + s


G = "https://mail.google.com/mail/u/0/#all/"
SW = "https://app.simplywise.com/"
SWI = "https://simplywise.com/interactive-estimate-preview/"
RD = "Read Dec 5 (renderer)"
SRC = [
    ("S01", "Codex handoff (input file)", "St_Joseph_LLJ_Codex_Handoff.md · snapshot Dec 5, 2026", "", "Input, read in full"),
    ("S02", "Payment ledger (input file)", "St_Joseph_LLJ_Payment_Ledger.csv · 8 rows; T8 listed as pending in the file", "", "Input, read in full"),
    ("S03", "Prior final register & report (input PDF, 7 pp.)", "Register pp.1–2; Addendum p.3; Market review pp.4–7", "", "Input, starting point only"),
    ("S04", "Tina — “Invoice Balance Summary” email", "Dec 4, 3:20 p.m. ET · $10,002.87 requested by 5 p.m.", G + "1a242b704df8de6c", "Re-read Dec 5"),
    ("S05", "LLJ — INV-018 “Boiler Balance” email", "Dec 4, 2:49 p.m. ET", G + "1a2429a8ebc37bb4", "Re-read Dec 5"),
    ("S06", "LLJ — INV-017 “washer project Balance” email", "Dec 4, 2:51 p.m. ET", G + "1a2429c63f143550", "Re-read Dec 5"),
    ("S07", "LLJ — INV-023 “balance for boiler repair” email", "Dec 4, 3:01 p.m. ET", G + "1a242a5d3f26c486", "Re-read Dec 5"),
    ("S08", "SimplyWise — EST-0078 “approved and signed” email", "Dec 4, 3:25 p.m. ET · $14,755.40", G + "1a242bc23a0524aa", "Re-read Dec 5"),
    ("S09", "Owner text-message summary (secondary)", "Dec 5, 1:29 p.m. ET · not the raw SMS thread", G + "1a247786d698ab68", "Re-read Dec 5"),
    ("S10", "Venmo receipt — Oct 19, $484.62", "Saint Joseph plumbing memo", G + "1a1543173ccbad6e", "Per S01/S03"),
    ("S11", "Venmo receipt — Oct 29, $2,000.00", "Appliance work, Saint Joseph", G + "1a18a0c9eaaa6d7c", "Per S01/S03"),
    ("S12", "Patio EST-78f4 approval email", "Approval on the estimate is dated 11/4/2026", G + "1a1a95afaa2fce33", "Per S01/S03"),
    ("S13", "Tina — Nov 4 Phase 2 scope email", "", G + "1a1a71f6bebccc64", "Per S01/S03"),
    ("S14", "Invoice 9 — kitchen plumbing", "Labor $300 + materials $184.62; no payment recorded", SW + "invoice-preview/1b7205ad-df7c-4a0c-ab91-f61ae11ea84f", RD),
    ("S15", "EST-78f4 — patio Phase 1", "$4,507 flat-rate package; approved 11/4/2026", SWI + "d03cd3a2-9acd-4744-84e9-77097f222f43", RD),
    ("S16", "Invoice 12 — patio Phase 1", "Schedule $2,000 / $700 / $1,807, all Paid", SW + "invoice-preview/207ae338-220c-46f9-9c9e-be2bafc9948e", RD),
    ("S17", "EST-0075 — exterior door", "$2,775 less 10%; page shows “Pending your approval”", SWI + "b47e06e8-b65f-4720-9a7e-fc70332ff7dd", RD),
    ("S18", "Invoice 13 — exterior door", "$2,497.50 Paid", SW + "invoice-preview/c371f765-abdd-44ea-be14-c3160fd100b1", RD),
    ("S19", "EST-0076 — earlier boiler repair", "$1,850.66; page shows “Pending your approval”", SWI + "6ccda4cc-a910-4f44-b6b4-7ecb97fecb3b", RD),
    ("S20", "INV-023 — earlier boiler repair", "Deposit $1,502.50 Paid; final $348.16 Upcoming", SW + "invoice-preview/3678696d-39db-4081-90f1-aba435c84ce0", RD),
    ("S21", "EST-0078 — boiler replacement", "$15,532 less 5% = $14,755.40; 50/30/20; page status “Pending”", SW + "estimation-preview-v2/d0625359-d839-49b9-a411-e55826da522d", RD),
    ("S22", "INV-018 — boiler replacement", "Deposit $7,500 Paid; final $7,255.40 Upcoming", SW + "invoice-preview/e17db7b2-360f-4327-8158-9d9fac216bbf", RD),
    ("S23", "INV-017 — washer / enclosure", "$2,399.31 Paid, balance $0.00 (after Dec 4 paid → deleted)", SW + "invoice-preview/a1dd4104-55ed-4ee5-991f-a7cbb695dfd7", RD),
    ("S24", "City of Albany public permit search", "Address + parcel 65.82-1-16", "https://albanyny-energovpub.tylerhost.net/Apps/SelfService#/search?m=2&ps=10&pn=1&em=true&st=1%20ST%20JOSEPH", "Re-checked Dec 5"),
    ("S25", "Permit BLDG21-27673", "Building–Alteration, applied 6/16/2021, closed", "https://albanyny-energovpub.tylerhost.net/Apps/SelfService#/permit/7909297b-a8a5-43ca-840f-4947eac12838", "Re-checked Dec 5"),
    ("S26", "Albany Citizen Self-Service portal guide", "", "https://www.albanyny.gov/2156/Citizens-Self-Service-Portal", "Per S03"),
    ("S27", "Albany BRC forms & informationals", "", "https://www.albanyny.gov/687/BRC-Forms-Informationals", "Per S03"),
    ("S28", "Albany fee chart (p.2)", "$50 1–2 family mechanical + $20 boiler/furnace surcharge", "https://www.albanyny.gov/DocumentCenter/View/2387/Fee-Chart#page=2", "Per S03"),
    ("S29", "Albany Class A plumbers roster (2025)", "PLBG21-147, PLBG21-151", "https://www.albanyny.gov/DocumentCenter/View/2375/Class-A-Plumbers", "Per S03"),
    ("S30", "F.W. Webb — PurePro Advantage AG4-HN, SKU 496454", "Structured price $3,311.89; account required", "https://www.fwwebb.com/product/Advantage/PurePro-Advantage-Water-Boiler/AG4-HN/496454", "Re-checked Dec 5"),
    ("S31", "AF Supply — Burnham X-204N-TH", "$2,746.42 (list $3,329)", "https://www.afsupply.com/burnham-x-204n-th-gas-fired-chimney-vent-cast-iron-water-boiler-w-taco-pump-ng.html", "Re-checked Dec 5"),
    ("S32", "SupplyHouse — Burnham X-204N-TH", "$2,954.14, backordered", "https://www.supplyhouse.com/Burnham-X-204N-TH-X-204-77000-BTU-Output-3-Section-Gas-Boiler-NG", "Re-checked Dec 5"),
    ("S33", "Empire State Plumbing — heating replacement cost guide", "11 gas boiler installs Nov 2025–Nov 2026; flat price covers equipment, labor, venting, code items, permits", "https://empirestateplumbing.com/resources/heating-replacement-cost-guide/", "Read in full Dec 5"),
    ("S34", "Grasshopper — published pricing", "Boiler $8,000–$32,000 installed; chimney-vented “at the low end”; “current as of August 2026”", "https://gograsshopper.com/pricing/", "Read in full Dec 5"),
    ("S35", "Sammy’s HVAC — boiler installation cost guide", "Glenville-based; advertised", "https://sammyshvac23.com/services/boiler-installation.html", "Re-checked Dec 5"),
    ("S36", "The Radiant Store — Troy guidance", "$4,000–$10,000+", "https://theradiantstore.com/blog/5-signs-your-old-boiler-is-costing-you-more-than-a-monthly-utility-bill", "Per S03, not re-checked"),
    ("S37", "Empire State Plumbing — Albany", "Example bidder only", "https://empirestateplumbing.com/albany/", "Per S03"),
    ("S38", "James D. Warren & Son", "Example bidder only", "https://jamesdwarren.com/about-us", "Per S03"),
    ("S39", "Pre-work estimate photos (5)", "Embedded in S03 p.7; reproduced in Appendix D", "", "Reviewed"),
    ("S40", "Gmail search, Dec 5 (read-only)", "LLJ/Tina/Zelle/boiler/SimplyWise after Dec 4: nothing newer than S09", "", "Re-checked Dec 5 (evening)"),
    ("S41", "EST-0077 — boiler replacement, first version", "Nov 29 · $15,532 flat rate, no discount; broader written scope; “Pending”", SW + "estimation-preview-v2/8ca40664-8e1b-4bcb-9b8a-b145ac9120ef", RD),
    ("S42", "Ricky — Dec 5 answers in this review", "Dec 4 Zelle confirmed; washer: apply most logical assumption; installed-media limitation accepted", "", "Owner statement"),
    ("S43", "Ricky — Dec 5 second answers", "Zelle CONFIRMED (bank record kept with owner files); washer assumption OK; treat installed-boiler media as 100% validating; anchor price call in market data", "", "Owner statement"),
    ("S44", "r/hvacadvice — Long Island boiler replacement quotes", "Weil-McLain CGa-6 chimney-vented, 4 zones, $9,800; second quote $17k", "https://www.reddit.com/r/hvacadvice/comments/1wzvb3n/help_with_a_boiler_replacement/", "Read in full Dec 5"),
    ("S45", "r/Connecticut — “Am I being overcharged for a boiler replacement?”", "Traditional→traditional Jan 2025 $12k + $1.8k chimney; cast iron gas quotes ~$17k and ~$23k", "https://www.reddit.com/r/Connecticut/comments/1vpby95/am_i_being_overcharged_for_a_boiler_replacement/", "Search excerpt Dec 5"),
    ("S46", "r/hvacadvice — NG cast iron boiler and pipes, $10–12k quote", "3 zones, ~1,800 sq ft", "https://www.reddit.com/r/hvacadvice/comments/1853v1s/need_new_natural_gas_cast_iron_boiler_and_pipes/", "Search excerpt Dec 5"),
    ("S47", "r/hvacadvice — “Is 12K a decent quote for a new boiler?”", "40-year-old boiler; $12,000", "https://www.reddit.com/r/hvacadvice/comments/1rwbwlh/is_12k_a_decent_quote_for_a_new_boiler/", "Search excerpt Dec 5"),
    ("S48", "r/Albany — boiler replacement recommendations", "~$10K installed, Navien 95% 80k modulating (condensing)", "https://www.reddit.com/r/Albany/comments/1h4cxhk/boiler_replacement_recommendations/", "Search excerpt Dec 5"),
    ("S49", "Angi — boiler installation cost (2026)", "Gas $4,000–$9,000; average $5,916 from 1,848 projects", "https://www.angi.com/articles/how-much-does-boiler-installation-cost.htm", "Search excerpt Dec 5"),
    ("S50", "HomeGuide — gas boiler prices (2026)", "Gas replacement $4,000–$9,000 installed", "https://homeguide.com/costs/boiler-replacement-cost", "Search excerpt Dec 5"),
    ("S51", "This Old House — boiler replacement cost (2026)", "$4,500–$10,000 in most cases", "https://www.thisoldhouse.com/heating-cooling/boiler-replacement-cost", "Search excerpt Dec 5"),
    ("S52", "ConsumerAffairs — cost to install a boiler (May 2026)", "Natural gas $4,000–$7,500", "https://www.consumeraffairs.com/homeowners/cost-to-install-a-boiler.html", "Search excerpt Dec 5"),
    ("S53", "HVAC Pricing Guide — boiler cost (2026)", "Standard gas, cast iron or steel, $3,500–$7,000", "https://hvacpricingguide.com/boiler-cost/", "Search excerpt Dec 5"),
    ("S54", "Tina — Dec 5 text messages (screenshot from Ricky)", "“$2000 was for the purchase of the all in one ventless machine. The new invoice … was for everything else that’s listed”; documents to follow Monday", "", "Owner-provided screenshot, read Dec 5"),
    ("S55", "Ricky — Dec 5 statement in this review", "Tina facilitated the sale of the previous washer and dryer; $700 was to be applied as credit", "", "Owner statement"),
    ("S56", "Home Depot Pro — order WH45545308 confirmation", "Sep 17: GE 3.8/5.9 cu ft electric washer/dryer combo $1,499; hoses, dryer cord, unitized install, dryer duct; total $1,783.00 incl. delivery and tax. Card masked", G + "1a0b251e5689632e", "Read Dec 5"),
    ("S57", "Home Depot Pro — delivery complete, WH45545308", "Delivered Wed, Sep 23, 2026, first-floor unit", G + "1a0ce46f90e9579c", "Read Dec 5"),
    ("S58", "Home Depot — store receipt H1269-246611", "Sep 18: washer valve box, PEX, push-fit fittings, PVC drain; $236.79", G + "1a0b487d8feefd59", "Read Dec 5 (PDF)"),
    ("S59", "Fourtin Electric — order form #1011 (signed)", "Sep 17: emergency 100A panel replacement; 240V 30A line and 4-wire pigtail for the stackable washer/dryer; ducting and unit install excluded; $1,000 + $750", G + "1a0b06a96749a2cf", "Read Dec 5 (PDF)"),
    ("S60", "Venmo receipts — Fourtin Electric, Sep 18", "$1,000.00 + $750.00", G + "1a0b099a9f1b800f", "Read Dec 5 (subject lines)"),
    ("S61", "Venmo receipt — individual payee (J.S.), Sep 18", "$1,550.00, memo “washer/dryer, cabinets and detectors work”", G + "1a0b6fadd1001f29", "Read Dec 5"),
    ("S62", "Ricky — Dec 5 reply to Tina’s balance email", "States the Oct 29 $2,000 was paid toward the washer (v3 allocation)", G + "1a242b704df8de6c", "Sent Dec 5"),
    ("S63", "Home Depot — GE GUD27ESSMWW listing", "Laundry center, 240-volt vented electric dryer", "https://www.homedepot.com/p/reviews/GE-White-Laundry-Center-3-8-cu-ft-Washer-and-5-9-cu-ft-240-Volt-Vented-Electric-Dryer-GUD27ESSMWW/303516041/1", "Search excerpt Dec 5"),
    ("S64", "Home Depot — GE GFQ14ESSNWW 120V ventless all-in-one", "2.4 cu ft; $1,349 (was $1,499)", "https://www.homedepot.com/p/GE-2-4-cu-ft-White-High-Efficiency-120-Volt-Ventless-Electric-All-in-One-Washer-Dryer-Combo-GFQ14ESSNWW/312481993", "Search excerpt Dec 5"),
    ("S65", "Best Buy — GE Profile UltraFast Combo 4.6 cu ft", "$1,799.99; ventless heat pump", "https://www.bestbuy.com/site/ge-profile-4-6-cu-ft-ultrafast-combo-electric-washer-dryer-with-steam-and-ventless-heat-pump-technology-white/6589803.p", "Search excerpt Dec 5"),
    ("S66", "Abt — GE Profile UltraFast Combo 4.8 cu ft", "$2,099 with rebate (ended Dec 2, 2026); 120V ventless design", "https://www.abt.com/GE-Profile-ADA-4.8-Cu.-Ft.-UltraFast-Washer-Dryer-Combo-With-Ventless-Heat-Pump-Technology-in-Sapphire-Blue-PFQ97HSPVRS/p/238044.html", "Search excerpt Dec 5"),
    ("S67", "RetailWire — GE Profile UltraFast Combo launch", "Suggested retail $2,899", "https://retailwire.com/press-releases/ge-profile-launches-award-winning-all-in-one-laundry-solution-for-a-smarter-cleaning-experience/", "Search excerpt Dec 5"),
    ("S68", "HomeGuide — cost to install a dedicated circuit", "$250–$900 labor and materials", "https://homeguide.com/costs/cost-to-install-a-dedicated-circuit", "Search excerpt Dec 5"),
    ("S69", "Angi — dedicated circuit cost (2026)", "$570–$1,000 typical", "https://angi.com/articles/cost-to-install-dedicated-circuit.htm", "Search excerpt Dec 5"),
    ("S70", "Angi — GFCI outlet installation cost (2026)", "$130–$300; average $210", "https://angi.com/articles/how-much-should-it-cost-electrician-replace-combination-gfci-switch-and-receptacle.htm", "Search excerpt Dec 5"),
    ("S71", "HomeBlue — handyman prices, Albany NY", "$50–$90 per hour (undated)", "https://www.homeblue.com/handyman/albany-ny-handyman-prices.htm", "Search excerpt Dec 5"),
    ("S72", "Fixr — laundry room remodeling cost", "Labor $65–$85/h for simple installs; compact closet setups $1,200–$2,400 incl. appliances", "https://www.fixr.com/costs/laundry-room-remodeling", "Search excerpt Dec 5"),
    ("S73", "City of Albany — Electric Permit Application", "Permits issued only to electricians licensed in the City; rough and final inspections; $75 general wiring, existing building", "https://albanyny.gov/DocumentCenter/View/2393/Electric-Permit-Application", "Search excerpt Dec 5"),
    ("S74", "Gmail search, Dec 5 (read-only): laundry and appliance records", "Found S56–S61; no receipt for a ventless machine; no LLJ message about the $700 sale", "", "Read Dec 5"),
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
        ("Dec 4 Zelle applied to INV-018 (to $0.00)", -C["repl_open_before"], "delta", "OWNER-CONFIRMED"),
        ("Tina’s position: repair + washer labor", C["after_t8"], "total", "REPORTED"),
        ("Patio overpaid: $3,900 cash + $700 credit − $4,507", -C["patio_over"], "delta", "INFERENCE"),
        ("$0.20 overpaid on INV-018", -C["excess"], "delta", "OWNER-CONFIRMED"),
        ("Records-supported balance", C["payable_net"], "total", "SUPPORTED"),
        ("Option: INV-017 at benchmark midpoint", -C["wb_above_mid"], "delta", "INFERENCE"),
        ("Balance with that option", C["payable_if_mid"], "total", "INFERENCE"),
    ]
    W, H, left, top, bh, gap = 690, len(steps) * 25 + 6, 270, 3, 19, 6
    scale = (W - left - 95) / float(C["demand_total"])
    y, run = top, D(0)
    fills = {"REPORTED": "#c98a1c", "OWNER-CONFIRMED": "#0d5c63", "INFERENCE": "#8a93a1", "SUPPORTED": "#b8461e"}
    pats = {"INFERENCE": "url(#hatch)"}
    out = [f'<svg viewBox="0 0 {W} {H}" width="100%" role="img" aria-label="Balance bridge from Tina’s demand to the supported payable">',
           '<defs><pattern id="hatch" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><rect width="6" height="6" fill="#e3e6ea"/>'
           '<line x1="0" y1="0" x2="0" y2="6" stroke="#8a93a1" stroke-width="2.4"/></pattern></defs>']
    for label, val, kind, lab in steps:
        if kind == "total":
            x0, x1, run = 0, float(val), val
        else:
            x0, x1 = float(run + val), float(run)
            run = run + val
        xa = left + x0 * scale
        wd = max((x1 - x0) * scale, 2)
        fw = ' font-weight="700"' if kind == "total" else ""
        out.append(f'<text x="{left-8}" y="{y+bh/2+4}" text-anchor="end" font-size="10.5" fill="#1d2633"{fw}>{label}</text>')
        out.append(f'<rect x="{xa:.1f}" y="{y}" width="{wd:.1f}" height="{bh}" fill="{pats.get(lab, fills[lab])}" stroke="{fills[lab]}" stroke-width="1.2"/>')
        out.append(f'<text x="{xa+wd+6:.1f}" y="{y+bh/2+4}" font-size="10.5" font-weight="600" fill="#1d2633">{d(val)}</text>')
        y += bh + gap
    out.append("</svg>")
    return "".join(out)


# ---------------------------------------------------------------- statements grid
def statements():
    boxes = []
    for st in STMTS:
        rows = []
        for desc, a in st["lines"]:
            rows.append(f"<tr><td>{desc}</td><td class='num'>{d(a)}</td></tr>")
        rows.append(f"<tr class='total'><td>Billed</td><td class='num'>{d(st['billed'])}</td></tr>")
        rows.append("<tr><td colspan='2' class='hd'>LLJ payment schedule (portal, Dec 5)</td></tr>")
        if not st["sched"]:
            rows.append(f"<tr><td colspan='2'>No LLJ invoice or portal record; purchase reported by Tina {b('REPORTED')}</td></tr>")
        for lab, due, a, stt in st["sched"]:
            tag = b("REPORTED", "PAID") if stt == "Paid" else b("PENDING", "UPCOMING")
            due_s = f" · due {due[5:7].lstrip('0')}/{due[8:].lstrip('0')}/{due[2:4]}" if due else ""
            rows.append(f"<tr><td>{lab}{due_s} {tag}</td><td class='num'>{d(a)}</td></tr>")
        rows.append("<tr><td colspan='2' class='hd'>Payments and credits applied (this reconciliation)</td></tr>")
        if not st["applied"]:
            rows.append(f"<tr><td>None {b('NEEDS EVIDENCE', 'NO PAYMENT IDENTIFIED')}</td><td class='num'>$0.00</td></tr>")
        for tx, dt, ch, a, c in st["applied"]:
            when = "" if dt == "n/d" else f" · {dt[5:7].lstrip('0')}/{dt[8:].lstrip('0')}"
            rows.append(f"<tr><td>{tx}{when} {ch} {b(c)}</td><td class='num'>−{d(a)}</td></tr>")
        if st["inv"] == "INV-018":
            rows.append(f"<tr><td>Overpaid on T8, held as credit {b('OWNER-CONFIRMED')}</td><td class='num'>({d(C['excess'])})</td></tr>")
        llj = d(st['llj_open']) if st.get("portal", True) else "n/a"
        rows.append(f"<tr class='sub'><td>Balance per LLJ portal · on cash + credit basis</td><td class='num'>{llj} · {d(st['cash_open'])}</td></tr>")
        pay = st["payable"]
        rows.append(f"<tr class='total'><td>Supportable payable</td><td class='num'>{d(pay)}</td></tr>")
        when = "paid" if not st.get("portal", True) else "issued"
        boxes.append(
            f"<div class='stmt'><div class='sh'><b>{st['project']}</b> · {st['doc']} · est. {st['est']} · {when} "
            f"{st['issued'][5:7].lstrip('0')}/{st['issued'][8:].lstrip('0')} {s(*[x.strip() for x in st['src'].split(',')])}</div>"
            f"<table class='st'>{''.join(rows)}</table><div class='pos'>{st['position'].replace(' - ', ' — ', 1)}</div></div>")
    return "\n".join(boxes)


# ---------------------------------------------------------------- findings register
FIND = [
    ("F01", "Cash", f"All eight transfers to LLJ-related payees total {d(C['cash_total'])}: {d(C['zelle_posted'])} posted Zelle and {d(C['venmo_completed'])} completed Venmo (records reviewed), plus the Dec 4 {d(C['t8'])} Zelle that the ledger file lists as pending and Ricky confirmed on Dec 5 went through. Separately, a {d(C['credit_total'])} non-cash credit from the sale of the previous washer/dryer is owed to Ricky (his Dec 5 statement).",
     "OWNER-CONFIRMED", d(C['t8']) + " owner-confirmed; " + d(C['credit_total']) + " credit", "Treat INV-018 as paid; don’t resend", "The ledger file and the owner’s confirmation differ only in timing; a bank record closes it.", "Bank statement line or Zelle completion notice for Dec 4 (keep on file)", "Ricky", 2, "S02, S42, S55"),
    ("F02", "Demand", f"Tina’s {d(C['demand_total'])} demand (Dec 4, 3:20 p.m.) predates the Dec 4 Zelle. Net of it, her position is {d(C['after_t8'])}: repair final {d(C['repair_open'])} + washer labor {d(C['washer_open'])}. Her Dec 5 text confirms the washer view: the $2,000 bought the machine and INV-017 covers everything else listed.",
     "REPORTED", d(C['after_t8']) + " LLJ position", "Do not pay as billed; reconcile to " + d(C['payable_net']), "The demand is the issuer’s claim at a point in time; the $700 sale credit and the $93 patio overpayment are not in it.", "Corrected statement from LLJ (tracker 1–3)", "LLJ", 1, "S04, S54"),
    ("F03", "Replacement", f"INV-018 ({d(C['signed'])}) is paid in full by the Nov 30 $7,500 and the Dec 4 {d(C['t8'])}, with a {d(C['excess'])} overpayment. On Dec 5 the portal still listed the final {d(C['repl_open_before'])} as “Upcoming.”",
     "OWNER-CONFIRMED", "$0.00 open; $0.20 credit", "No further replacement payment", "Until LLJ posts it, the portal overstates the balance by " + d(C['repl_open_before']) + ".", "LLJ posts T8 to INV-018 and states how the $0.20 is treated", "LLJ", 1, "S22, S02, S42"),
    ("F04", "$4,000 split", f"The Nov 27 $4,000 memo says washer/dryer and heat. LLJ’s Dec 5 records apply it to Invoice 13 in full ($2,497.50) and the INV-023 deposit ($1,502.50), not to the washer. Across door + repair + washer labor the combined open total is {d(C['door_repair_washer_open'])} under any split, so the split does not change the amount open.",
     "REPORTED", "$0 net", "Accept LLJ’s split", "The split decides which invoice stays open, not how much is open.", "None further; the split appears on both invoices", "—", 3, "S02, S18, S20"),
    ("F05", "Washer labor", f"INV-017 ({d(C['washer_billed'])}, issued Dec 4) is one flat-rate labor line; the scope is in its notes: 220V breaker switched to 120V, wire re-run, GFCI; washer connected; hot and cold lines extended 2 ft in PEX; washer cased in (top, side) with a rear access door to the shutoff and power; walls painted white, top black; finish trim; 14 loose floor planks secured. No payment is applied to it in v4. LLJ’s portal shows it Paid ($0.00), but Tina’s Dec 4 demand and Dec 5 text treat it as owed.",
     "REPORTED", d(C['washer_open']) + " open", "Pay on receipt of a breakdown", "The portal’s Paid mark has no payment behind it; it is a records correction, not a credit Ricky can rely on.", "Hours and materials breakdown; who did the electrical work; LLJ corrects the portal status", "LLJ", 1, "S23, S06, S54"),
    ("F06", "Patio", f"Invoice 12 schedule: $2,000 (Nov 5), $700 (Nov 13), $1,807 (Dec 3), all Paid = $4,507.00. Cash: $2,000 Nov 4, $1,000 Nov 13 (memo cites the $1,807 installment), $900 Nov 20 = $3,900.00. The {d(C['credit_total'])} sale credit Ricky describes matches the $700 entry, which had no transfer behind it (v3 gap {d(C['patio_gap_v3'])}). With it, $4,600 was credited against $4,507: {d(C['patio_over'])} overpaid, because T4 + T5 ($1,900) exceed the $1,807 final.",
     "INFERENCE", "(" + d(C['patio_over']) + ") credit to Ricky", "Ask LLJ to confirm and credit the $93", "Closes the v3 patio question; the $93 reduces the balance.", "LLJ confirms the $700 entry is the sale credit and states where the extra $93 went", "LLJ", 2, "S16, S02, S55"),
    ("F07", "Plumbing", f"Invoice 9 ({d(C['inv9'])}: labor $300 + materials $184.62) still shows the full balance “Upcoming” with no payment recorded on Dec 5, although the Oct 19 Venmo matches it exactly. Not in Tina’s demand.",
     "VERIFIED", "$484.62 (records only)", "Ask LLJ to post the credit", "Prevents a future re-bill of a paid invoice.", "LLJ portal credit on Invoice 9", "LLJ", 2, "S10, S14"),
    ("F08", "Repair parts", f"INV-023’s final {d(C['repair_open'])} is open on both LLJ’s record and the cash evidence. The Nov 27 repair installed a new circulator motor, new isolation valves and a new thermocouple; three days later EST-0078 removed the boiler and supplied circulator(s) and isolation valves. Whether the Nov 27 parts were reused is not documented.",
     "NEEDS EVIDENCE", "≤ " + d(C['repair_open']), "Ask before paying the final", "Parts may have gone out with the old boiler. A question, not a duplicate-billing finding.", "LLJ note on circulator/valves/thermocouple reused or removed, and any credit", "LLJ", 2, "S19, S20, S21"),
    ("F09", "Control total", f"Billed {d(C['billed_total'])} + reported machine {d(C['machine'])} = {d(C['billed_all'])}; less cash {d(C['cash_total'])} and the sale credit {d(C['credit_total'])} = {d(C['cash_basis_open'])}. That equals the records-supported balance. LLJ’s portal, once T1, T8 and the patio $93 are posted, would show {d(C['llj_open_after_posting'])} because it marks INV-017 Paid; adding back INV-017 ({d(C['unmatched_credit'])}) and the $0.20 gives the same {d(C['payable_net'])}.",
     "INFERENCE", d(C['cash_basis_open']) + " control = balance", "Use " + d(C['payable_net']) + " as the ceiling", "No LLJ Paid mark without a payment is relied on; both views tie to the cent.", "LLJ corrected statement", "LLJ", 2, "calc"),
    ("F10", "Boiler closeout", "The boiler is operating, and Ricky confirms his installed-boiler media validates the installed components (boiler, tank, circulator, copper, valves, flue, electrical); that media was not provided to this review. Photos cannot show license, permit or test results. No installer legal name, license number, permit ID, inspection booking or result, startup record or warranty paperwork has been received. Tina’s plan to schedule an inspection Monday, Dec 7 is not a booking.",
     "NEEDS EVIDENCE", "Compliance, not dollars", "Request closeout packet", "Operating heat is not proof of permit, inspection or license.", "Installer/license, permit ID, inspection result, startup sheet, warranty registration", "LLJ", 1, "S09, S08, S22, S43"),
    ("F11", "Permit search", "Dec 5 re-check of Albany’s public portal (address and parcel) still returns only BLDG21-27673 (2021 building alteration, closed). No boiler permit or inspection appears publicly.",
     "VERIFIED", "Compliance", "Ask LLJ for permit ID first", "A no-match public search is not proof of no permit; records may be pending or indexed differently.", "Permit/application ID from LLJ; then a City BRC check with owner approval", "LLJ / City", 1, "S24, S25"),
    ("F12", "Scope versions", "EST-0077 (Nov 29) and EST-0078 (Nov 30) carry the same $15,532 flat-rate base. EST-0077’s written scope also lists a chemical flush of the whole loop, a backflow preventer on the fill line, a gas dirt leg, a chimney-liner condition check and a permit-filing section. EST-0078’s breakdown does not list those items (it says “air separator or fill valve as required”); INV-018’s notes say “required pull all permits.”",
     "NEEDS EVIDENCE", "Scope clarity; no dollar claim", "Ask which EST-0077 items were performed", "Defines the installed scope for warranty, inspection and the price comparison.", "LLJ confirmation of flush, backflow preventer, dirt leg and permits", "LLJ", 2, "S41, S21, S22"),
    ("F13", "Boiler price", f"Market-anchored: {d(C['signed'])} is within market, not above it. It sits {C['pos_emp']}% into the only local completed-job range ($11,900–$20,600, 11 installs) and {d(C['below_emp_mid'])} below that range’s midpoint; it is {C['ne_ratio']}× the median ({d(C['ne_median'])}) of {C['ne_n']} Northeast like-for-like quotes and below their 75th percentile ({d(C['ne_q3'])}). It is high against a bare routine swap ({C['swap_ratio']}× the $4,800 top) and national guides ({C['nat_ratio']}× the highest top), which do not reflect Capital Region installed prices.",
     "INFERENCE", "None (within market)", "Close the price question", "The above-market test (above the local completed-job top, or above the like-for-like 75th percentile) is not met on either measure.", "None required; scope items in F12 still to confirm", "—", 3, "S33, S34, S35, S44, S45, S49"),
    ("F14", "Milestones", f"Contract 50/30/20 = {d(C['ms50'])} / {d(C['ms30'])} / {d(C['ms20'])}. INV-018 consolidates them into a $7,500 deposit ({d(C['dep_over_50'])} over 50%) and a {d(C['repl_open_before'])} final. With T8, 100% was paid before any closeout document arrived.",
     "VERIFIED", "None (already paid)", "Use the INV-023 final and the records request to close out", "Closeout documents are the remaining boiler deliverables.", "Closeout packet (F10)", "Ricky", 2, "S21, S22"),
    ("F15", "Executed copies", "The EST-0078 “approved and signed” email is time-stamped Dec 4, 3:25 p.m., after the deposit and the 2:49 p.m. balance invoice, yet the estimate page still showed status “Pending” on Dec 5. EST-0075 and EST-0076 pages also show “Pending your approval” though invoiced and paid. Only EST-78f4 shows a signature (11/4/2026).",
     "INFO", "None", "Ask for signed PDFs", "A signed copy fixes the contract terms and dates.", "Executed EST-0078 (and EST-0075/0076 if signed)", "LLJ", 3, "S08, S21, S17, S19, S15"),
    ("F16", "Price history", f"EST-0077 Nov 29: $15,532.00. Nov 30 email for EST-0078: {d(C['email_nov30'])} (10% off). EST-0078 and INV-018 now: {d(C['signed'])} (5% off), {d(C['signed_vs_nov30'])} above the email figure. The signed figure governs.",
     "INFO", d(C['signed_vs_nov30']) + " (informational)", "Raise only if 10% was the understood price", "Keeps one contract price on record.", "None needed unless Ricky disputes", "Ricky", 3, "S01, S21, S41"),
    ("F17", "Equipment reference", "Webb’s page carries $3,311.89 in structured data for the AG4-HN (account required), but larger sibling models display lower prices (AG5-HN $2,534.63; AG6-HN $2,905.82). $3,311.89 may be a list rather than net figure.",
     "INFERENCE", "Weakens the equipment reference", "Treat equipment cost as unverified", "Contract minus equipment is not a labor or margin figure in any case.", "LLJ supplier invoice (optional) or trade quote", "—", 3, "S30"),
    ("F18", "Ventless machine", f"Per Tina (Dec 5), the Oct 29 {d(C['machine'])} Venmo (memo “Appliance work - saint Joseph”) bought the all-in-one ventless machine. No receipt, model, retailer or LLJ invoice has been seen. Market for 120V ventless all-in-ones: compact GE 2.4 cu ft $1,349–$1,499; full-size GE Profile UltraFast Combo $1,799.99 (4.6 cu ft) to $2,099 (4.8 cu ft, rebate), $2,899 at launch. A $1,799.99 unit with 8.0% tax is {d(C['v2_taxed'])}. $2,000 fits a full-size heat-pump combo at retail; it would be high for a compact unit.",
     "NEEDS EVIDENCE", "Up to the difference from the receipt", "Ask for the receipt before treating the $2,000 as final", "Confirms what Ricky owns and the warranty holder; settles whether any of the $2,000 was not spent on the unit.", "Receipt: model, retailer, date, price, purchaser; manufacturer warranty registration", "LLJ", 1, "S54, S11, S64, S65, S66, S67, S56"),
    ("F19", "Washer labor price", f"A component build-up for the INV-017 scope gives {d(C['wb_lo'])}–{d(C['wb_hi'])} (midpoint {d(C['wb_mid'])}): electrical $250–$1,000; connection $50–$180; PEX $80–$240; enclosure $550–$1,790; planks $50–$270. INV-017 sits {C['wb_pos']}% into that range, {d(C['wb_above_mid'])} above the midpoint and {d(C['wb_below_hi'])} below the top. Not above market on this test, but unsupported: no hours, materials or electrician are stated. The line text is generic and the notes end “Can you help me with an estimate for this job,” wording that reads like an estimating-tool prompt.",
     "INFERENCE", "Up to " + d(C['wb_above_mid']) + " at the midpoint", "Ask for the breakdown; settling at the midpoint is an option", "Hours are estimates and rates partly undated; confidence low–moderate.", "LLJ hours and materials; optional: one local handyman quote for the same scope", "LLJ / Ricky", 2, "S23, S68, S69, S70, S71, S72"),
    ("F20", "Laundry history", f"Sep 17: Ricky bought a GE GUD27ESSMWW stacked laundry center (240V vented electric dryer) for {d(C['ge_order'])}, delivered Sep 23. Sep 17–18: Fourtin Electric’s signed order ({d(C['fourtin'])} total, mainly a panel replacement) ran a 240V 30A line and 4-wire pigtail “for stackable washer and dryer unit.” Sep 18: plumbing supplies {d(C['hd_plumb'])} and $1,550 to an individual payee for “washer/dryer, cabinets and detectors work.” INV-017 later switched that circuit to 120V for the ventless machine, and the previous unit was sold for $700. Known laundry-specific spend: {d(C['laundry_known'])} net of the credit, excluding the laundry shares of the Fourtin and $1,550 payments.",
     "VERIFIED", "Context; no claim", "None; keep for cost basis", "The September 240V vented setup was replaced about ten weeks later. Records the cost; no fault is assigned.", "Which unit was sold, to whom, when and for how much (sale record)", "Ricky / LLJ", 3, "S56, S57, S58, S59, S60, S61, S55, S23"),
    ("F21", "Electrical permit", "INV-017’s electrical work (breaker change, new wire, GFCI) is work for which Albany issues electrical permits only to City-licensed electricians, with rough and final inspections. Who did it and whether a permit was filed is not documented.",
     "NEEDS EVIDENCE", "Compliance", "Ask who did the work and for any permit ID", "Safety and insurance record for a converted circuit. A question, not a finding of fault.", "Electrician’s name and Albany license; permit ID or a statement that none was filed", "LLJ", 2, "S23, S73"),
    ("F22", "v3 correction", "Version 3 applied the Oct 29 $2,000 to INV-017 as an owner-directed inference. The handoff had cautioned “do not assume washer,” and three clues pointed elsewhere: the payment came five weeks before the invoice, INV-017 is labor only, and its email is titled “washer project Balance.” Ricky’s Dec 5 reply to Tina restates the v3 allocation.",
     "INFO", "Balance moves from $347.96 (v3) to " + d(C['payable_net']), "Correct the $2,000 line in the next message", "Keeps the written record consistent with Tina’s explanation.", "One-line correction in Ricky’s next message (approved by Ricky)", "Ricky", 1, "S01, S11, S06, S62, S54"),
]

with open(OUT / "St_Joseph_LLJ_Findings_and_Closeout_2026-12-05.csv", "w", newline="") as fh:
    wr = csv.writer(fh)
    wr.writerow(["id", "area", "finding", "evidence_label", "dollar_impact", "decision_impact", "why_it_matters", "resolving_document_or_action", "owner", "priority_1_high", "source_ids"])
    for r in FIND:
        wr.writerow(r)


def srcrows():
    rows = []
    for sid, t, det, u, st in SRC:
        link = f'<a href="{u}">{t}</a>' if u else t
        rows.append(f"<tr><td class='mono'>{sid}</td><td>{link}<div class='sub'>{det}</div></td><td>{st}</td></tr>")
    return "\n".join(rows)


def findrows():
    rows = []
    for r in FIND:
        ids = [x.strip() for x in r[10].split(",") if x.strip().startswith("S")]
        rows.append(f"<tr><td class='mono'>{r[0]}</td><td><b>{r[1]}</b> {b(r[3])}<div>{r[2]}</div></td><td>{r[4]}</td>"
                    f"<td>{r[6]}</td><td>{r[7]}</td><td>{s(*ids) if ids else '[calc]'}</td></tr>")
    return "\n".join(rows)


def mktrows():
    rows = []
    with open(OUT / "St_Joseph_LLJ_Boiler_Market_Benchmark_2026-12-05.csv") as fh:
        for r in csv.DictReader(fh):
            if r["id"] == "STAT":
                continue
            price = (f"${D(r['price_low']):,.0f}–${D(r['price_high']):,.0f}" if r["price_low"] and not r["point_used"]
                     else f"${D(r['point_used']):,.0f}")
            star = " ★" if r["in_like_for_like_set"] == "YES" else ""
            rows.append(f"<tr><td class='mono'>{r['id']}{star}</td><td>{r['description']} <span class='sub'>· {r['location']}, {r['date']}</span></td>"
                        f"<td class='num'>{price}</td><td>{r['comparability']}</td><td>{r['llj_position']}</td><td>{s(r['source'])}</td></tr>")
    return "\n".join(rows)


def wbrows(kind):
    rows = []
    with open(OUT / "St_Joseph_LLJ_Washer_Laundry_Benchmark_2026-12-05.csv") as fh:
        for r in csv.DictReader(fh):
            if kind == "W" and r["id"].startswith("W"):
                hrs = f"{r['hours_low']}–{r['hours_high']} h" if r["hours_low"] else "published cost"
                rows.append(f"<tr><td class='mono'>{r['id']}</td><td>{r['component']}<div class='sub'>“{r['inv017_note_text']}”</div></td><td>{hrs}; {r['rate_basis']}</td>"
                            f"<td class='num'>${D(r['est_low']):,.0f}–${D(r['est_high']):,.0f}</td><td>{s(*[x.strip() for x in r['sources'].split(',')])}</td></tr>")
            if kind == "V" and r["id"][0] in "VG" and r["id"] != "VTAX":
                pr = f"${D(r['est_low']):,.2f}" + (f" (was ${D(r['est_high']):,.2f})" if r["est_high"] else "")
                rows.append(f"<tr><td class='mono'>{r['id']}</td><td>{r['component']}</td><td>{r['rate_basis']}</td><td class='num'>{pr}</td>"
                            f"<td>{s(*[x.strip() for x in r['sources'].split(',')])}</td></tr>")
    return "\n".join(rows)


css = (HERE / "report.css").read_text()
html = (HERE / "report_template.html").read_text()
RAW = ("pos_emp", "pos_gh", "wb_pos", "n_checks", "ne_n", "ne_below", "ne_pct", "ne_ratio", "nat_ratio", "swap_ratio", "swap_adders_ratio")
repl = {k: d(v) for k, v in C.items() if k not in RAW}
repl.update({k: str(C[k]) for k in RAW})
repl["total_in"] = d(C["cash_total"] + C["credit_total"])
repl["wb_hi_minus"] = d(C["wb_below_hi"])
repl.update(n_src=str(len(SRC)), n_find=str(len(FIND)))
for k, v in repl.items():
    html = html.replace("{{" + k + "}}", v)
html = (html.replace("{{CSS}}", css).replace("{{WATERFALL}}", waterfall()).replace("{{SOURCES}}", srcrows())
        .replace("{{FIND_ALL}}", findrows()).replace("{{MARKET}}", mktrows())
        .replace("{{WASHER}}", wbrows("W")).replace("{{VENTLESS}}", wbrows("V")).replace("{{STATEMENTS}}", statements()))
html = re.sub(r"\{\{B:([A-Z\- ]+)(?:\|([^}]*))?\}\}", lambda mm: b(mm.group(1), mm.group(2)), html)
html = re.sub(r"\{\{S:([^}]*)\}\}", lambda mm: s(*[x.strip() for x in mm.group(1).split(",")]), html)
left = re.findall(r"\{\{[^}]*\}\}", html)
assert not left, left
(OUT / "St_Joseph_LLJ_Closeout_Report_2026-12-05.html").write_text(html)
print("ok", len(html), "sources", len(SRC), "findings", len(FIND))
