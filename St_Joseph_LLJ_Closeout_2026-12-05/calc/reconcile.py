"""St. Joseph / LLJ Home Services reconciliation — decimal arithmetic only (version 4).

Snapshot: December 5, 2026 (Eastern). Version 4 (laundry correction):
  * Tina's Dec 5 text: the Oct 29 $2,000 Venmo bought the all-in-one ventless machine; INV-017 covers the labor.
    T2 moves from INV-017 (v3 inference) to a machine-purchase line (MACH, REPORTED, no receipt seen).
  * Ricky's Dec 5 statement: Tina sold the previous washer/dryer; $700 was to be credited (C1, non-cash credit),
    matched to Invoice 12 "Payment 2 $700" (INFERENCE: exact amount, no transfer behind it).
  * Washer labor (WB) and ventless machine (VM) benchmark datasets; laundry history (LH) from Gmail records.
Version 3 added the boiler market benchmark dataset (MKT). Earlier updates:
  * Ricky's confirmation that the Dec 4 $7,255.60 Zelle went through (OWNER-CONFIRMED);
  * Ricky's instruction to apply the most logical washer assumption (Oct 29 $2,000 Venmo -> INV-017, INFERENCE);
  * SimplyWise invoices and estimates read on Dec 5 via a read-only renderer (line items, schedules, LLJ paid marks).
Reads the original ledger CSV (read-only); writes reconciled CSVs, statements JSON and calc_results.json.
Usage: python3 -I reconcile.py <path-to-original-ledger.csv>
"""
import csv
import json
import sys
from decimal import Decimal as D, ROUND_HALF_UP
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent
CENT = D("0.01")
NCHK = 0


def m(x):
    return D(str(x)).quantize(CENT, rounding=ROUND_HALF_UP)


def chk(cond, msg=""):
    global NCHK
    assert cond, msg
    NCHK += 1


# ---------------------------------------------------------------- 1. Cash movement (bank/Venmo level)
src = Path(sys.argv[1])
with src.open(newline="") as fh:
    raw = list(csv.DictReader(fh))
chk(len(raw) == 8, "expected 8 transactions in original ledger")

TX_META = {
    "2026-10-19": dict(tx="T1", cash_status="VERIFIED-COMPLETED", status_basis="Ledger: completed",
                       alloc_basis="Memo + exact amount match to Invoice 9", alloc_class="VERIFIED",
                       alloc=[("INV-9", "484.62")], note="LLJ portal still shows Invoice 9 $484.62 due with no payment recorded (Dec 5)."),
    "2026-10-29": dict(tx="T2", cash_status="VERIFIED-COMPLETED", status_basis="Ledger: completed",
                       alloc_basis="Memo 'Appliance work - saint Joseph'; Tina (Dec 5 text): the $2,000 was for the purchase of the all-in-one ventless machine",
                       alloc_class="REPORTED", alloc=[("MACH", "2000.00")],
                       note="v4 correction: v3 applied this to INV-017 as an inference. No machine receipt or invoice seen; model and price unconfirmed."),
    "2026-11-04": dict(tx="T3", cash_status="VERIFIED-POSTED", status_basis="Ledger: posted",
                       alloc_basis="Memo names patio/deck Phase 1; matches Invoice 12 Payment 1 $2,000", alloc_class="VERIFIED",
                       alloc=[("INV-12", "2000.00")], note="LLJ Payment 1 $2,000 (due Nov 5) Paid."),
    "2026-11-13": dict(tx="T4", cash_status="VERIFIED-POSTED", status_basis="Ledger: posted",
                       alloc_basis="Memo: partial payment of $1,807 patio invoice", alloc_class="VERIFIED",
                       alloc=[("INV-12", "1000.00")], note="Same date as LLJ Payment 2 $700 (due Nov 13); memo cites the $1,807 installment."),
    "2026-11-20": dict(tx="T5", cash_status="VERIFIED-POSTED", status_basis="Ledger: posted",
                       alloc_basis="Memo: second St. Joseph payment", alloc_class="INFERENCE",
                       alloc=[("INV-12", "900.00")], note="Likely patio final; T4 + T5 = $1,900 vs $1,807 final installment."),
    "2026-11-27": dict(tx="T6", cash_status="VERIFIED-POSTED", status_basis="Ledger: posted",
                       alloc_basis="Memo: washer/dryer and heat; LLJ invoices show Invoice 13 paid in full and INV-023 deposit $1,502.50 paid",
                       alloc_class="REPORTED", alloc=[("INV-13", "2497.50"), ("INV-023", "1502.50")],
                       note="LLJ allocation, consistent across Invoice 13 and INV-023 on Dec 5. One transfer, counted once."),
    "2026-11-30": dict(tx="T7", cash_status="VERIFIED-POSTED", status_basis="Ledger: posted",
                       alloc_basis="Memo: first boiler payment; INV-018 deposit $7,500 Paid", alloc_class="VERIFIED",
                       alloc=[("INV-018", "7500.00")], note="Fully credited on INV-018."),
    "2026-12-04": dict(tx="T8", cash_status="OWNER-CONFIRMED", status_basis="Ledger snapshot: pending; Ricky confirmed Dec 5 that it went through",
                       alloc_basis="Amount = INV-018 final $7,255.40 + $0.20", alloc_class="OWNER-CONFIRMED",
                       alloc=[("INV-018", "7255.40"), ("EXCESS", "0.20")],
                       note="LLJ portal still shows INV-018 final $7,255.40 'Upcoming' (Dec 5). $0.20 overpayment held as a credit."),
}

# Non-cash credit (not a transfer): proceeds of the previous washer/dryer sold through Tina (Ricky, Dec 5).
CREDITS = [dict(tx="C1", transaction_date="n/d", channel="Sale credit", payee="LLJ (sale of previous washer/dryer)", amount=D("700.00"),
                cash_status="OWNER-CONFIRMED", status_basis="Ricky, Dec 5: Tina facilitated the sale; $700 was to be applied as credit",
                alloc_basis="Exact match to Invoice 12 'Payment 2 $700' (due Nov 13), marked Paid with no transfer behind it",
                alloc_class="INFERENCE", alloc=[("INV-12", "700.00")],
                project_evidence="Owner statement", invoice_reference="Invoice 12 Payment 2",
                note="Not cash. Buyer, sale date and which unit was sold not documented.")]

tx_rows = []
for r in raw:
    meta = TX_META[r["transaction_date"]]
    amt = m(r["amount_usd"])
    chk(sum(m(a) for _, a in meta["alloc"]) == amt, r)
    tx_rows.append(dict(r, amount=amt, **meta))

venmo = sum(t["amount"] for t in tx_rows if t["channel"] == "Venmo" and t["status_as_of_2026_12_05"] == "completed")
zelle_posted = sum(t["amount"] for t in tx_rows if t["channel"] == "Zelle" and t["status_as_of_2026_12_05"] == "posted")
t8 = sum(t["amount"] for t in tx_rows if t["status_as_of_2026_12_05"] == "pending")
record_verified = venmo + zelle_posted
cash_total = record_verified + t8
chk(record_verified == D("17884.62") and t8 == D("7255.60") and cash_total == D("25140.22"))

# ---------------------------------------------------------------- 2. Line-item statements (SimplyWise, read Dec 5)
ST = [
    dict(inv="INV-9", doc="Invoice 9", project="Kitchen plumbing", est="—", issued="2026-10-18", due="2026-10-18",
         lines=[("Labor: diagnostic, hot-line flush, faucet install", "300.00"),
                ("Materials: pull-down faucet, two 20\" braided supply lines, brass coupling, tape", "184.62")],
         sched=[("Full balance", "2026-10-18", "484.62", "Upcoming")], src="S14"),
    dict(inv="INV-12", doc="Invoice 12", project="Patio Phase 1", est="EST-78f4 (approved 11/4/2026)", issued="2026-10-31", due="2026-11-12",
         lines=[("Labor: deck demolition, site clearing and patio installation (flat-rate package, 1 LS)", "4507.00")],
         sched=[("Payment 1", "2026-11-05", "2000.00", "Paid"), ("Payment 2", "2026-11-13", "700.00", "Paid"),
                ("Final payment", "2026-12-03", "1807.00", "Paid")], src="S15, S16"),
    dict(inv="INV-13", doc="Invoice 13", project="Exterior door", est="EST-0075", issued="2026-11-24", due="2026-11-24",
         lines=[("Flat rate: exterior door replacement and frame repair (1 LS)", "2775.00"), ("Discount 10%", "-277.50")],
         sched=[("Full balance", "2026-11-25", "2497.50", "Paid")], src="S17, S18"),
    dict(inv="INV-023", doc="INV-023", project="Earlier boiler repair", est="EST-0076", issued="2026-11-27", due="2026-12-27",
         lines=[("Flat rate: furnace/boiler repair incl. circulator replacement (1 LS)", "1850.66")],
         sched=[("Deposit", "", "1502.50", "Paid"), ("Final payment", "2026-12-04", "348.16", "Upcoming")], src="S19, S20"),
    dict(inv="INV-018", doc="INV-018", project="Boiler replacement", est="EST-0078 (EST-0077 base)", issued="2026-11-30", due="2026-12-04",
         lines=[("Complete boiler replacement, flat rate (1 LS)", "15532.00"), ("Discount 5%", "-776.60")],
         sched=[("Deposit", "", "7500.00", "Paid"), ("Final payment", "", "7255.40", "Upcoming")], src="S21, S22, S41"),
    dict(inv="INV-017", doc="INV-017", project="Washer install / enclosure (labor)", est="none seen", issued="2026-12-04", due="2027-12-04",
         lines=[("Labor: flat-rate project price (1 × $2,399.31); scope in the invoice notes", "2399.31")],
         sched=[("Full balance", "2027-12-04", "2399.31", "Paid")], src="S06, S23, S54"),
    dict(inv="MACH", doc="no invoice", project="Ventless all-in-one machine (LLJ-procured)", est="none", issued="2026-10-29", due="",
         lines=[("All-in-one ventless washer/dryer purchase, per Tina’s Dec 5 text (no receipt or invoice seen)", "2000.00")],
         sched=[], src="S54, S11", portal=False),
]
TXD = {t["tx"]: t for t in tx_rows}
for s in ST:
    s.setdefault("portal", True)
    s["billed"] = sum(m(a) for _, a in s["lines"])
    if s["portal"]:
        chk(sum(m(a) for _, _, a, _ in s["sched"]) == s["billed"], s["inv"])      # schedule ties to billed
    s["llj_credits"] = sum(m(a) for _, _, a, st in s["sched"] if st == "Paid")
    s["llj_open"] = s["billed"] - s["llj_credits"] if s["portal"] else D(0)
    s["applied"] = [(t["tx"], t["transaction_date"], t["channel"], m(a), t["alloc_class"])
                    for t in tx_rows + CREDITS for i, a in t["alloc"] if i == s["inv"]]
    s["cash"] = sum((m(a) for t in tx_rows for i, a in t["alloc"] if i == s["inv"]), D(0))
    s["credit"] = sum((m(a) for t in CREDITS for i, a in t["alloc"] if i == s["inv"]), D(0))
    s["applied_total"] = s["cash"] + s["credit"]
    s["cash_open"] = s["billed"] - s["applied_total"]                          # open after cash and the sale credit
    s["unmatched_llj_credit"] = max(s["llj_credits"] - s["applied_total"], D(0)) if s["portal"] else D(0)
    s["unposted_cash"] = max(s["applied_total"] - s["llj_credits"], D(0)) if s["portal"] else D(0)

S = {s["inv"]: s for s in ST}
PORTAL = [s for s in ST if s["portal"]]
billed_total = sum(s["billed"] for s in PORTAL)                 # LLJ invoices (portal)
machine = S["MACH"]["billed"]
billed_all = billed_total + machine                             # invoices + reported machine purchase
credit_total = sum(t["amount"] for t in CREDITS)
llj_credit_total = sum(s["llj_credits"] for s in PORTAL)
llj_open_total = sum(s["llj_open"] for s in PORTAL)
cash_matched_total = sum(s["cash"] for s in ST)
applied_total = sum(s["applied_total"] for s in ST)
excess = sum(m(a) for t in tx_rows for i, a in t["alloc"] if i == "EXCESS")
unmatched_credit = sum(s["unmatched_llj_credit"] for s in ST)
unposted = sum(s["unposted_cash"] for s in ST)
cash_open_gross = sum(s["cash_open"] for s in ST)

chk(billed_total == D("26494.49") and machine == D("2000.00") and billed_all == D("28494.49"))
chk(cash_matched_total + excess == cash_total, "every cash dollar allocated once")
chk(applied_total == cash_matched_total + credit_total and credit_total == D("700.00"), "sale credit applied once")
chk(llj_credit_total == D("18406.31") and llj_open_total == D("8088.18"))
chk(unmatched_credit == D("2399.31") and unposted == D("7833.02"))
portal_applied = sum(s["applied_total"] for s in PORTAL)
chk(llj_credit_total + unposted - unmatched_credit == portal_applied)

repair_open = S["INV-023"]["llj_open"]
chk(repair_open == S["INV-023"]["cash_open"] == D("348.16"), "repair open on both bases")
washer_open = S["INV-017"]["cash_open"]
patio_over = -S["INV-12"]["cash_open"]
patio_93 = m("1000.00") + m("900.00") - m("1807.00")
chk(washer_open == D("2399.31") and patio_over == patio_93 == D("93.00"))
chk(S["MACH"]["cash_open"] == 0 and S["INV-9"]["cash_open"] == 0 and S["INV-018"]["cash_open"] == 0)
cash_basis_open = billed_all - cash_total - credit_total      # everything billed or bought vs cash + sale credit
payable_net = repair_open + washer_open - patio_over - excess
chk(cash_basis_open == cash_open_gross - excess == payable_net == D("2654.27"), "control = payable")
llj_open_after_posting = llj_open_total - unposted             # portal once T1, T8 and the patio $93 are posted
chk(llj_open_after_posting == repair_open - patio_over == D("255.16"))
chk(llj_open_after_posting + unmatched_credit - excess == payable_net, "portal view + INV-017 correction = payable")

t6_split = m("2497.50") + m("1502.50")
chk(t6_split == D("4000.00"))
door_repair_washer_open = S["INV-13"]["billed"] + S["INV-023"]["billed"] + S["INV-017"]["billed"] - t6_split
chk(door_repair_washer_open == D("2747.47"))
patio_gap_v3 = S["INV-12"]["billed"] - S["INV-12"]["cash"]      # v3 gap before the sale credit
chk(patio_gap_v3 == D("607.00") and credit_total - patio_93 == patio_gap_v3)

# Tina's demand (Dec 4, 3:20 pm ET) and the bridge to the supported payable
repl_open_before = S["INV-018"]["billed"] - m("7500.00")
demand_total = repair_open + repl_open_before + S["INV-017"]["billed"]
chk(demand_total == D("10002.87"))
after_t8 = demand_total - repl_open_before                     # T8 applied, capped at the invoice = Tina's position after Dec 4
after_patio = after_t8 - patio_over
chk(after_t8 == D("2747.47") == repair_open + washer_open and after_patio - excess == payable_net)
repl_after = repl_open_before - m("7255.60")
chk(repl_after == D("-0.20") == -excess)

# Boiler contract
signed = S["INV-018"]["billed"]
base = m("15532.00")
ms = [(signed * D(p) / 100).quantize(CENT, rounding=ROUND_HALF_UP) for p in ("50", "30")]
ms.append(signed - ms[0] - ms[1])
dep_over_50 = m("7500.00") - ms[0]
email_nov30 = m("13978.80")
chk((base * D("0.95")).quantize(CENT) == signed and (base * D("0.90")).quantize(CENT) == email_nov30)
chk(ms == [D("7377.70"), D("4426.62"), D("2951.08")] and dep_over_50 == D("122.30"))
chk(ms[1] + ms[2] - dep_over_50 == repl_open_before)
signed_vs_nov30 = signed - email_nov30

# Benchmarks
webb = m("3311.89")
rest_after_webb = signed - webb
af, sh = m("2746.42"), m("2954.14")
emp_lo, emp_hi = m("11900"), m("20600")
gh_lo, gh_hi = m("8000"), m("32000")
sam_max_with_adders = m("4800") + m("2000") + m("1400")
pos_emp = ((signed - emp_lo) / (emp_hi - emp_lo) * 100).quantize(D("0.1"))
pos_gh = ((signed - gh_lo) / (gh_hi - gh_lo) * 100).quantize(D("0.1"))
chk(rest_after_webb == D("11443.51") and pos_emp == D("32.8"))

# ---- Market benchmark dataset (version 3; gathered Dec 5 per Ricky's instruction to anchor the price call in market data)
# (id, group, source, description, location, date, low, high, point_for_stats, comparability, in_like_for_like_set, basis)
MKT = [
    ("M01", "Capital Region - completed installs", "S33", "Empire State Plumbing: its 11 gas boiler replacements (incl. combi); price covers equipment, labor, venting, code items and permits",
     "Capital Region NY", "Nov 2025-Nov 2026", "11900", "20600", "", "HIGH", False, "Seller-published, own completed jobs; read in full Dec 5"),
    ("M02", "Capital Region - published range", "S34", "Grasshopper: boiler installed incl. removal, permits/inspections, startup; straight chimney-vented replacement 'sits at the low end'",
     "Capital Region NY", "Aug 2026", "8000", "32000", "", "MED", False, "Seller-published range; read in full Dec 5"),
    ("M03", "Capital Region - published routine swap", "S35", "Sammy's HVAC (Glenville): same-location swap; liner adder $800-$2,000; gas adder $400-$1,400",
     "Capital Region NY", "2026", "3200", "4800", "", "LOW", False, "Seller-advertised; narrower scope"),
    ("M04", "Capital Region - published guide", "S36", "The Radiant Store (Troy): replacement guide range",
     "Troy NY", "per prior report", "4000", "10000", "", "LOW", False, "Per prior report; not re-checked"),
    ("M05", "Capital Region - homeowner report", "S48", "Albany homeowner: Navien 95% 80k modulating (condensing) boiler installed, old unit removed, ~$10K",
     "Albany NY", "c. Dec 2024", "", "", "10000", "LOW (condensing, smaller)", False, "Search excerpt; context only"),
    ("Q1", "Northeast like-for-like quote", "S44", "Weil-McLain CGa-6 cast iron gas, existing chimney; 4 zones; new circulator, zone valves, feed valve, backflow preventer, expansion tank, piping/wiring, removal; 2 yr service",
     "Long Island NY", "c. Oct 2026", "", "", "9800", "HIGH (broader: 4 zones)", True, "Homeowner post with quote; read in full Dec 5"),
    ("Q2", "Northeast like-for-like quote", "S44", "Second contractor quote for the same Long Island replacement (equipment not stated)",
     "Long Island NY", "c. Oct 2026", "", "", "17000", "MED", True, "Homeowner comment; read in full Dec 5"),
    ("Q3", "Northeast like-for-like quote", "S45", "Traditional (non-condensing) boiler replaced with traditional; chimney work $1,800 shown separately and excluded here",
     "Connecticut", "Jan 2025", "", "", "12000", "MED", True, "Homeowner comment; search excerpt"),
    ("Q4", "Northeast like-for-like quote", "S45", "Replace old cast iron gas boiler: quote 1 of 2 (~$17,000)",
     "Connecticut", "c. 2026", "", "", "17000", "MED (scope not stated)", True, "Homeowner comment; search excerpt"),
    ("Q5", "Northeast like-for-like quote", "S45", "Replace old cast iron gas boiler: quote 2 of 2 (~$23,000)",
     "Connecticut", "c. 2026", "", "", "23000", "MED (scope not stated)", True, "Homeowner comment; search excerpt"),
    ("Q6", "Northeast like-for-like quote", "S46", "New natural gas cast iron boiler and pipes, 3 zones, ~1,800 sq ft: quote $10,000-$12,000 (midpoint used)",
     "Not stated", "c. 2023", "10000", "12000", "11000", "MED (location not stated)", True, "Homeowner post; search excerpt"),
    ("Q7", "Northeast like-for-like quote", "S47", "Replace 40-year-old boiler: $12,000 quote",
     "Not stated", "c. 2026", "", "", "12000", "LOW-MED (location, fuel not stated)", True, "Homeowner post; search excerpt"),
    ("N1", "National guide", "S49", "Angi 2026: gas boiler replacement (all boilers avg $5,916 from 1,848 projects)", "US", "2026", "4000", "9000", "", "LOW (national)", False, "Published guide; search excerpt"),
    ("N2", "National guide", "S50", "HomeGuide 2026: gas boiler replacement installed", "US", "2026", "4000", "9000", "", "LOW (national)", False, "Published guide; search excerpt"),
    ("N3", "National guide", "S51", "This Old House 2026: boiler replacement, most cases", "US", "2026", "4500", "10000", "", "LOW (national)", False, "Published guide; search excerpt"),
    ("N4", "National guide", "S52", "ConsumerAffairs 2026: natural gas boiler installation", "US", "May 2026", "4000", "7500", "", "LOW (national)", False, "Published guide; search excerpt"),
    ("N5", "National guide", "S53", "HVAC Pricing Guide 2026: standard gas (cast iron or steel) 80-85% AFUE installed", "US", "2026", "3500", "7000", "", "LOW (national)", False, "Published guide; search excerpt"),
]
ne = sorted(m(r[8]) for r in MKT if r[10])
ne_n = len(ne)
ne_median = ne[ne_n // 2] if ne_n % 2 else (ne[ne_n // 2 - 1] + ne[ne_n // 2]) / 2
ne_below = sum(1 for x in ne if x < signed)
ne_pct = (D(ne_below) / D(ne_n) * 100).quantize(D("0.1"))
ne_ratio = (signed / ne_median).quantize(D("0.01"))
ne_min, ne_max = ne[0], ne[-1]
ne_q3 = ne[(3 * (ne_n + 1)) // 4 - 1]          # 75th percentile, nearest-rank on n+1 basis (n=7 -> 6th value)
nat_hi = max(m(r[7]) for r in MKT if r[0].startswith("N"))
nat_ratio = (signed / nat_hi).quantize(D("0.01"))
swap_ratio = (signed / m("4800")).quantize(D("0.01"))
swap_adders_ratio = (signed / sam_max_with_adders).quantize(D("0.01"))
emp_mid = (emp_lo + emp_hi) / 2
below_emp_mid = emp_mid - signed
chk(ne_n == 7 and ne_median == D("12000.00") and ne_below == 4 and ne_min == D("9800.00") and ne_max == D("23000.00"))
chk(ne_q3 == D("17000.00") and signed < ne_q3 and signed < emp_hi and signed > emp_lo, "market band test")
above_market_test = signed > emp_hi or signed > ne_q3   # rule: above local completed-job top, or above like-for-like 75th pct
chk(not above_market_test)

# Evidence buckets of cash (page 1)
bucket_verified = sum(m(a) for t in tx_rows if t["alloc_class"] == "VERIFIED" for _, a in t["alloc"])
bucket_llj_memo = sum(m(a) for t in tx_rows if t["tx"] in ("T5", "T6") for _, a in t["alloc"])
bucket_t2 = TXD["T2"]["amount"]          # now: ventless machine purchase (REPORTED)
bucket_t8 = TXD["T8"]["amount"]
chk(bucket_verified + bucket_llj_memo + bucket_t2 + bucket_t8 == cash_total)

# ---- Version 4: washer labor benchmark (component build-up), ventless machine market, laundry history
# (id, component, INV-017 note text, hours_lo, hours_hi, rate basis, low, high, sources)
WB = [
    ("W1", "Electrical: 220V breaker to 120V, re-run wire, GFCI receptacle", "So I switched the 220 breaker to 120 re run wire and gfi for washer",
     "", "", "Published installed cost of a new dedicated circuit ($250–$900; $570–$1,000); GFCI outlet alone $130–$300", "250", "1000", "S68, S69, S70"),
    ("W2", "Connect washer", "Connect washer", "1", "2", "Albany handyman $50–$90/h", "50", "180", "S71"),
    ("W3", "Extend hot and cold lines 2 ft (PEX)", "Extend hot and cold water line by 2 ft using pix pipings", "1", "2", "$50–$90/h + $30–$60 fittings", "80", "240", "S71"),
    ("W4", "Enclosure: case top and sides, rear access door to shutoff and power, paint, finish trim",
     "Case in washer top, side and add a fully functional door at the back ... Painted ... Added finish trim", "8", "16", "$50–$90/h + $150–$350 materials", "550", "1790", "S71, S72"),
    ("W5", "Secure 14 loose floor planks", "Secured 14 wood plank on hardwood floor that was loose", "1", "3", "$50–$90/h", "50", "270", "S71"),
]
for r in WB:
    if r[3]:
        hl, hh = m(r[3]), m(r[4])
        mat_lo = {"W3": m("30"), "W4": m("150")}.get(r[0], D(0))
        mat_hi = {"W3": m("60"), "W4": m("350")}.get(r[0], D(0))
        chk(hl * 50 + mat_lo == m(r[6]) and hh * 90 + mat_hi == m(r[7]), r[0])
wb_lo = sum(m(r[6]) for r in WB)
wb_hi = sum(m(r[7]) for r in WB)
wb_mid = (wb_lo + wb_hi) / 2
washer_billed = S["INV-017"]["billed"]
wb_pos = ((washer_billed - wb_lo) / (wb_hi - wb_lo) * 100).quantize(D("0.1"))
wb_above_mid = washer_billed - wb_mid
wb_below_hi = wb_hi - washer_billed
chk(wb_lo == D("980.00") and wb_hi == D("3480.00") and wb_mid == D("2230.00") and wb_above_mid == D("169.31"))
washer_above_market = washer_billed > wb_hi
chk(not washer_above_market)
payable_if_mid = payable_net - wb_above_mid

# Ventless machine market (120V all-in-one) and the unit bought in September
VM = [
    ("V1", "GE GFQ14ESSNWW 2.4 cu ft 120V ventless all-in-one (compact)", "Home Depot", "1349.00", "1499.00", "S64", "Sale / regular; listing snapshot"),
    ("V2", "GE Profile UltraFast Combo 4.6 cu ft (PFQ83HSSWWW), ventless heat pump", "Best Buy", "1799.99", "", "S65", "Listing"),
    ("V3", "GE Profile UltraFast Combo 4.8 cu ft, ventless heat pump, 120V", "Abt", "2099.00", "", "S66", "Rebate price; offer ended Dec 2, 2026"),
    ("V4", "GE Profile UltraFast Combo, suggested retail at launch", "GE (press release)", "2899.00", "", "S67", "MSRP"),
    ("G1", "GE GUD27ESSMWW 3.8/5.9 cu ft stacked laundry center, 240V vented electric dryer (the unit bought Sep 17)", "Home Depot Pro", "1499.00", "1749.00", "S56, S63", "Price paid / list"),
]
tax_rate = (m("132.07") / (m("1611.93") + m("39.00"))).quantize(D("0.001"))
chk(tax_rate == D("0.080"))
v2_taxed = (m("1799.99") * (1 + tax_rate)).quantize(CENT, rounding=ROUND_HALF_UP)
chk(v2_taxed == D("1943.99") and v2_taxed < machine)

# Laundry history (cash out for laundry, Sep-Dec 2026); shares of mixed-scope payments are not split
ge_order = m("1611.93") + m("39.00") + m("132.07")
chk(ge_order == D("1783.00"))
hd_plumb = m("221.30") + m("15.49")
chk(hd_plumb == D("236.79"))
fourtin = m("1000.00") + m("750.00")
laundry_known = ge_order - credit_total + hd_plumb + machine + washer_billed
chk(laundry_known == D("5719.10"))
ge_net = ge_order - credit_total

res = dict(
    n_checks=NCHK, record_verified=record_verified, venmo_completed=venmo, zelle_posted=zelle_posted, t8=t8,
    cash_total=cash_total, billed_total=billed_total, billed_all=billed_all, machine=machine, credit_total=credit_total,
    applied_total=applied_total, washer_open=washer_open, patio_over=patio_over, after_patio=after_patio,
    wb_lo=wb_lo, wb_hi=wb_hi, wb_mid=wb_mid, wb_pos=wb_pos, wb_above_mid=wb_above_mid, wb_below_hi=wb_below_hi,
    washer_billed=washer_billed, payable_if_mid=payable_if_mid, v2_taxed=v2_taxed, ge_order=ge_order, ge_net=ge_net,
    hd_plumb=hd_plumb, fourtin=fourtin, laundry_known=laundry_known, patio_gap_v3=patio_gap_v3,
    total_in=cash_total + credit_total, wb_hi_minus=wb_below_hi, below_machine_v2=machine - v2_taxed, llj_credit_total=llj_credit_total, llj_open_total=llj_open_total,
    cash_matched_total=cash_matched_total, excess=excess, unmatched_credit=unmatched_credit, unposted=unposted,
    cash_open_gross=cash_open_gross, repair_open=repair_open, payable_net=payable_net, cash_basis_open=cash_basis_open,
    llj_open_after_posting=llj_open_after_posting, patio_93=patio_93,
    door_repair_washer_open=door_repair_washer_open, repl_open_before=repl_open_before, repl_after=repl_after,
    demand_total=demand_total, after_t8=after_t8,
    ms50=ms[0], ms30=ms[1], ms20=ms[2], dep_over_50=dep_over_50, signed=signed, base=base, discount=base - signed,
    email_nov30=email_nov30, signed_vs_nov30=signed_vs_nov30, webb=webb, rest_after_webb=rest_after_webb, af=af, sh=sh,
    above_emp_lo=signed - emp_lo, below_emp_hi=emp_hi - signed, above_gh_lo=signed - gh_lo,
    sam_max_with_adders=sam_max_with_adders, pos_emp=pos_emp, pos_gh=pos_gh,
    bucket_verified=bucket_verified, bucket_llj_memo=bucket_llj_memo, bucket_t2=bucket_t2, bucket_t8=bucket_t8,
    inv9=S["INV-9"]["billed"],
    ne_n=D(ne_n), ne_median=ne_median, ne_below=D(ne_below), ne_pct=ne_pct, ne_ratio=ne_ratio, ne_min=ne_min, ne_max=ne_max, ne_q3=ne_q3,
    nat_hi=nat_hi, nat_ratio=nat_ratio, swap_ratio=swap_ratio, swap_adders_ratio=swap_adders_ratio, emp_mid=emp_mid,
    below_emp_mid=below_emp_mid, above_ne_median=signed - ne_median, below_ne_q3=ne_q3 - signed,
)


# ---------------------------------------------------------------- 3. Write outputs
def w(path, rows, fields):
    with open(path, "w", newline="") as fh:
        wr = csv.DictWriter(fh, fieldnames=fields)
        wr.writeheader()
        for r in rows:
            wr.writerow({k: r.get(k, "") for k in fields})


def f2(x):
    return f"{D(x):.2f}"


ledger_out = [dict(
    tx_id=t["tx"], transaction_date=t["transaction_date"], channel=t["channel"], payee=t["payee"], amount_usd=f2(t["amount"]),
    ledger_file_status=t["status_as_of_2026_12_05"], cash_status_used=t["cash_status"], cash_status_basis=t["status_basis"],
    allocation=" + ".join(f"{i} {D(a):.2f}" for i, a in t["alloc"]), allocation_evidence_class=t["alloc_class"],
    allocation_basis=t["alloc_basis"], original_project_evidence=t["project_evidence"],
    original_invoice_reference=t["invoice_reference"], note=t["note"],
    source="S02 ledger; S01 handoff; S14-S23 SimplyWise (read Dec 5); T8 status: Ricky, Dec 5; T2: Tina Dec 5 text (S54)") for t in tx_rows]
ledger_out += [dict(
    tx_id=c["tx"], transaction_date=c["transaction_date"], channel=c["channel"], payee=c["payee"], amount_usd=f2(c["amount"]),
    ledger_file_status="not in ledger file (non-cash credit)", cash_status_used=c["cash_status"], cash_status_basis=c["status_basis"],
    allocation=" + ".join(f"{i} {D(a):.2f}" for i, a in c["alloc"]), allocation_evidence_class=c["alloc_class"],
    allocation_basis=c["alloc_basis"], original_project_evidence=c["project_evidence"], original_invoice_reference=c["invoice_reference"],
    note=c["note"], source="S55 (Ricky, Dec 5); S16 (Invoice 12 schedule)") for c in CREDITS]
w(OUT / "St_Joseph_LLJ_Ledger_Reconciled_2026-12-05.csv", ledger_out, list(ledger_out[0].keys()))

POS = {
    "INV-9": ("0.00", "PAID - Oct 19 Venmo matches exactly; LLJ to post the credit"),
    "INV-12": (f2(-patio_over), "OVERPAID $93.00 - $3,900 cash + $700 sale credit vs $4,507; LLJ to confirm the $700 entry and the $93"),
    "INV-13": ("0.00", "PAID - LLJ allocation of Nov 27 $4,000"),
    "INV-023": (f2(repair_open), "OPEN - final $348.16; ask about reuse of Nov 27 parts before paying"),
    "INV-018": ("0.00", "PAID IN FULL (T7 + owner-confirmed T8); LLJ to post T8; $0.20 overpaid"),
    "INV-017": (f2(washer_open), "OPEN - no payment applied (portal Paid mark is contradicted by Tina); breakdown requested; benchmark $980-$3,480, midpoint $2,230"),
    "MACH": ("0.00", "PAID by Oct 29 $2,000 Venmo per Tina (REPORTED); receipt, model and price needed"),
}
inv_out = [dict(invoice=s["inv"], document=s["doc"], project=s["project"], estimate=s["est"], billed=f2(s["billed"]),
                llj_credits_dec5=f2(s["llj_credits"]) if s["portal"] else "not on portal",
                llj_open_dec5=f2(s["llj_open"]) if s["portal"] else "not on portal", cash_applied=f2(s["cash"]),
                credit_applied=f2(s["credit"]), cash_applied_detail=" + ".join(f"{tx} {a:.2f} ({c})" for tx, _, _, a, c in s["applied"]),
                open_on_cash_basis=f2(s["cash_open"]), llj_credit_without_identified_transfer=f2(s["unmatched_llj_credit"]),
                cash_not_yet_posted_by_llj=f2(s["unposted_cash"]), supportable_payable=POS[s["inv"]][0],
                position=POS[s["inv"]][1], sources=s["src"]) for s in ST]
inv_out.insert(2, dict(invoice="PH2", document="none", project="Patio/porch Phase 2", estimate="none", billed="0.00",
                       llj_credits_dec5="0.00", llj_open_dec5="0.00", cash_applied="0.00", open_on_cash_basis="0.00",
                       llj_credit_without_identified_transfer="0.00", cash_not_yet_posted_by_llj="0.00",
                       supportable_payable="0.00", position="PLANNING ONLY - no approved price", sources="S13"))
inv_out.append(dict(invoice="EXCESS", project="Dec 4 Zelle over INV-018 final", billed="0.00", cash_applied=f2(excess),
                    open_on_cash_basis=f2(-excess), supportable_payable=f2(-excess), position="Credit to Ricky; apply as LLJ confirms", sources="S02"))
inv_out.append(dict(invoice="TOTAL", project="All projects incl. reported machine purchase", billed=f2(billed_all), llj_credits_dec5=f2(llj_credit_total),
                    llj_open_dec5=f2(llj_open_total), cash_applied=f2(cash_matched_total + excess), credit_applied=f2(credit_total),
                    open_on_cash_basis=f2(cash_basis_open), llj_credit_without_identified_transfer=f2(unmatched_credit),
                    cash_not_yet_posted_by_llj=f2(unposted), supportable_payable=f2(payable_net),
                    position="Records-supported balance (INV-023 + INV-017 - patio $93 - $0.20); conditional on tracker items", sources="calc"))
w(OUT / "St_Joseph_LLJ_Invoice_Reconciliation_2026-12-05.csv", inv_out, list(inv_out[0].keys()))

li = []
for s in ST:
    base_row = dict(invoice=s["inv"], document=s["doc"], project=s["project"], estimate=s["est"], issued=s["issued"], due=s["due"], source=s["src"])
    for n, (desc, a) in enumerate(s["lines"], 1):
        li.append(dict(base_row, record_type="DISCOUNT" if m(a) < 0 else "LINE", seq=n, description=desc, amount=f2(a)))
    li.append(dict(base_row, record_type="BILLED", description="Invoice total", amount=f2(s["billed"])))
    for n, (lab, due, a, st) in enumerate(s["sched"], 1):
        li.append(dict(base_row, record_type="LLJ SCHEDULE", seq=n, description=lab, schedule_due=due, amount=f2(a), llj_status_dec5=st))
    for tx, dt, ch, a, c in s["applied"]:
        li.append(dict(base_row, record_type="CREDIT APPLIED" if tx.startswith("C") else "PAYMENT APPLIED",
                       description=f"{tx} {dt} {ch}", amount=f2(-a), evidence_class=c))
    li.append(dict(base_row, record_type="BALANCE PER LLJ (DEC 5)", amount=f2(s["llj_open"]) if s["portal"] else "",
                   description="" if s["portal"] else "Not on LLJ portal", evidence_class="REPORTED"))
    li.append(dict(base_row, record_type="BALANCE ON CASH + CREDIT BASIS", amount=f2(s["cash_open"]), evidence_class="CALC"))
    li.append(dict(base_row, record_type="SUPPORTABLE PAYABLE", amount=POS[s["inv"]][0], description=POS[s["inv"]][1]))
li.append(dict(invoice="PH2", project="Patio/porch Phase 2", record_type="SUPPORTABLE PAYABLE", amount="0.00",
               description="Planning only; no estimate, invoice or approved price", source="S13"))
li.append(dict(invoice="EXCESS", project="Dec 4 Zelle over INV-018", record_type="CREDIT", amount=f2(-excess),
               description="$7,255.60 paid vs $7,255.40 final; credit to Ricky", evidence_class="OWNER-CONFIRMED", source="S02"))
w(OUT / "St_Joseph_LLJ_LineItem_Statements_2026-12-05.csv", li,
  ["invoice", "document", "project", "estimate", "issued", "due", "record_type", "seq", "description", "schedule_due",
   "amount", "llj_status_dec5", "evidence_class", "source"])

stj = [dict(s, billed=str(s["billed"]), llj_credits=str(s["llj_credits"]), llj_open=str(s["llj_open"]), cash=str(s["cash"]),
            credit=str(s["credit"]), applied_total=str(s["applied_total"]),
            cash_open=str(s["cash_open"]), unmatched_llj_credit=str(s["unmatched_llj_credit"]), unposted_cash=str(s["unposted_cash"]),
            applied=[(tx, dt, ch, str(a), c) for tx, dt, ch, a, c in s["applied"]], payable=POS[s["inv"]][0], position=POS[s["inv"]][1])
       for s in ST]
def pos_txt(r):
    if r[8]:
        return f"{(signed / m(r[8])).quantize(D('0.01'))}× this price"
    lo, hi = m(r[6]), m(r[7])
    if signed > hi:
        return f"${signed - hi:,.2f} above the top of the range"
    if signed < lo:
        return f"${lo - signed:,.2f} below the bottom of the range"
    return f"{((signed - lo) / (hi - lo) * 100).quantize(D('0.1'))}% into the range"


mk = [dict(id=r[0], group=r[1], source=r[2], description=r[3], location=r[4], date=r[5], price_low=r[6] and f2(r[6]),
           price_high=r[7] and f2(r[7]), point_used=r[8] and f2(r[8]), comparability=r[9], in_like_for_like_set="YES" if r[10] else "NO",
           evidence_basis=r[11], llj_signed=f2(signed),
           llj_position=pos_txt(r)) for r in MKT]
mk.append(dict(id="STAT", group="Like-for-like set (Q1-Q7)", description=f"n={ne_n}; median {f2(ne_median)}; 75th pct {f2(ne_q3)}; LLJ above {ne_below} of {ne_n} ({ne_pct}%); LLJ = {ne_ratio}x median",
               location="Northeast US", llj_signed=f2(signed), evidence_basis="calc"))
w(OUT / "St_Joseph_LLJ_Boiler_Market_Benchmark_2026-12-05.csv", mk, list(mk[0].keys()))
(OUT / "calc" / "statements.json").write_text(json.dumps(stj, indent=1))

wbo = [dict(id=r[0], component=r[1], inv017_note_text=r[2], hours_low=r[3], hours_high=r[4], rate_basis=r[5],
            est_low=f2(r[6]), est_high=f2(r[7]), est_mid=f2((m(r[6]) + m(r[7])) / 2), sources=r[8],
            evidence="INFERENCE (hours are analyst estimates; rates and circuit costs from published sources)") for r in WB]
wbo.append(dict(id="TOTAL", component="Component build-up for the INV-017 scope", est_low=f2(wb_lo), est_high=f2(wb_hi), est_mid=f2(wb_mid),
                rate_basis=f"INV-017 billed {f2(washer_billed)}: {wb_pos}% into range; {f2(wb_above_mid)} above midpoint; {f2(wb_below_hi)} below top",
                evidence="calc"))
for r in VM:
    wbo.append(dict(id=r[0], component=r[1], rate_basis=f"{r[2]}: {r[6]}", est_low=f2(r[3]), est_high=r[4] and f2(r[4]), sources=r[5],
                    evidence="Listing price (retail); not the machine LLJ bought" if r[0].startswith("V") else "VERIFIED order (owner's Home Depot Pro order)"))
wbo.append(dict(id="VTAX", component="V2 with 8.0% sales tax (rate from the Sep 17 Home Depot order)", est_low=f2(v2_taxed),
                rate_basis=f"vs. $2,000 reported machine price", evidence="calc"))
w(OUT / "St_Joseph_LLJ_Washer_Laundry_Benchmark_2026-12-05.csv", wbo,
  ["id", "component", "inv017_note_text", "hours_low", "hours_high", "rate_basis", "est_low", "est_high", "est_mid", "sources", "evidence"])
res["n_checks"] = NCHK
(OUT / "calc" / "calc_results.json").write_text(json.dumps({k: str(v) for k, v in res.items()}, indent=2))
print(json.dumps({k: str(v) for k, v in res.items()}, indent=1))
for s in ST:
    print(s["inv"], s["billed"], s["llj_credits"], s["llj_open"], s["cash"], s["cash_open"], s["unmatched_llj_credit"], s["unposted_cash"])
