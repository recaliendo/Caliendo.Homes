"""St. Joseph / LLJ Home Services reconciliation — decimal arithmetic only (version 2).

Snapshot: December 5, 2026 (Eastern). Version 3 adds the boiler market benchmark dataset (MKT). Updated after:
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
                       alloc_basis="Memo 'appliance work, Saint Joseph'; only appliance-labelled transfer; applied per Ricky's Dec 5 instruction",
                       alloc_class="INFERENCE", alloc=[("INV-017", "2000.00")],
                       note="Owner-directed most-logical assumption. LLJ shows INV-017 paid $2,399.31 without naming the payment."),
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
    dict(inv="INV-017", doc="INV-017", project="Washer / enclosure", est="none seen", issued="2026-12-04", due="2027-12-04",
         lines=[("Labor: flat-rate project price (1 × $2,399.31)", "2399.31")],
         sched=[("Full balance", "2027-12-04", "2399.31", "Paid")], src="S06, S23"),
]
TXD = {t["tx"]: t for t in tx_rows}
for s in ST:
    s["billed"] = sum(m(a) for _, a in s["lines"])
    chk(sum(m(a) for _, _, a, _ in s["sched"]) == s["billed"], s["inv"])          # schedule ties to billed
    s["llj_credits"] = sum(m(a) for _, _, a, st in s["sched"] if st == "Paid")
    s["llj_open"] = s["billed"] - s["llj_credits"]
    s["applied"] = [(t["tx"], t["transaction_date"], t["channel"], m(a), t["alloc_class"])
                    for t in tx_rows for i, a in t["alloc"] if i == s["inv"]]
    s["cash"] = sum((a for _, _, _, a, _ in s["applied"]), D(0))
    s["cash_open"] = s["billed"] - s["cash"]
    s["unmatched_llj_credit"] = max(s["llj_credits"] - s["cash"], D(0))   # LLJ paid marks without an identified transfer
    s["unposted_cash"] = max(s["cash"] - s["llj_credits"], D(0))          # transfers LLJ has not yet credited

S = {s["inv"]: s for s in ST}
billed_total = sum(s["billed"] for s in ST)
llj_credit_total = sum(s["llj_credits"] for s in ST)
llj_open_total = sum(s["llj_open"] for s in ST)
cash_matched_total = sum(s["cash"] for s in ST)
excess = sum(m(a) for t in tx_rows for i, a in t["alloc"] if i == "EXCESS")
unmatched_credit = sum(s["unmatched_llj_credit"] for s in ST)
unposted = sum(s["unposted_cash"] for s in ST)
cash_open_gross = sum(s["cash_open"] for s in ST)

chk(billed_total == D("26494.49"))
chk(cash_matched_total + excess == cash_total, "every dollar allocated once")
chk(llj_credit_total == D("18406.31") and llj_open_total == D("8088.18"))
chk(unmatched_credit == D("1006.31") and unposted == D("7740.02"))
chk(llj_credit_total + unposted - unmatched_credit == cash_matched_total)

repair_open = S["INV-023"]["llj_open"]
chk(repair_open == S["INV-023"]["cash_open"] == D("348.16"), "repair open on both bases")
llj_open_after_posting = llj_open_total - unposted          # LLJ portal once T1 and T8 are posted
chk(llj_open_after_posting == repair_open)
payable_net = repair_open - excess
chk(payable_net == D("347.96"))
cash_basis_open = billed_total - cash_total                 # strict cash view
chk(cash_basis_open == cash_open_gross - excess == D("1354.27"))
chk(cash_basis_open == payable_net + unmatched_credit)

patio_gap = S["INV-12"]["cash_open"]
washer_gap = S["INV-017"]["cash_open"]
patio_93 = m("1000.00") + m("900.00") - m("1807.00")
chk(patio_gap == D("607.00") and washer_gap == D("399.31") and m("700.00") - patio_93 == patio_gap)

t6_split = m("2497.50") + m("1502.50")
chk(t6_split == D("4000.00"))
door_repair_washer_open = S["INV-13"]["billed"] + S["INV-023"]["billed"] + S["INV-017"]["billed"] - t6_split
chk(door_repair_washer_open == D("2747.47"))

# Tina's demand (Dec 4, 3:20 pm ET) and the bridge to the supported payable
repl_open_before = S["INV-018"]["billed"] - m("7500.00")
demand_total = repair_open + repl_open_before + S["INV-017"]["billed"]
chk(demand_total == D("10002.87"))
after_t8 = demand_total - repl_open_before                     # T8 applied, capped at the invoice
after_t2 = after_t8 - m("2000.00")
chk(after_t8 == D("2747.47") and after_t2 == D("747.47") and after_t2 - washer_gap == repair_open)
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
bucket_t2 = TXD["T2"]["amount"]
bucket_t8 = TXD["T8"]["amount"]
chk(bucket_verified + bucket_llj_memo + bucket_t2 + bucket_t8 == cash_total)

res = dict(
    n_checks=NCHK, record_verified=record_verified, venmo_completed=venmo, zelle_posted=zelle_posted, t8=t8,
    cash_total=cash_total, billed_total=billed_total, llj_credit_total=llj_credit_total, llj_open_total=llj_open_total,
    cash_matched_total=cash_matched_total, excess=excess, unmatched_credit=unmatched_credit, unposted=unposted,
    cash_open_gross=cash_open_gross, repair_open=repair_open, payable_net=payable_net, cash_basis_open=cash_basis_open,
    llj_open_after_posting=llj_open_after_posting, patio_gap=patio_gap, washer_gap=washer_gap, patio_93=patio_93,
    door_repair_washer_open=door_repair_washer_open, repl_open_before=repl_open_before, repl_after=repl_after,
    demand_total=demand_total, after_t8=after_t8, after_t2=after_t2,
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
    source="S02 ledger; S01 handoff; S14-S23 SimplyWise (read Dec 5); T8 status: Ricky, Dec 5") for t in tx_rows]
w(OUT / "St_Joseph_LLJ_Ledger_Reconciled_2026-12-05.csv", ledger_out, list(ledger_out[0].keys()))

POS = {
    "INV-9": ("0.00", "PAID - Oct 19 Venmo matches exactly; LLJ to post the credit"),
    "INV-12": ("0.00", "PAID PER LLJ - $607 of LLJ credit has no identified transfer (records question, not a payable)"),
    "INV-13": ("0.00", "PAID - LLJ allocation of Nov 27 $4,000"),
    "INV-023": (f2(repair_open), "OPEN - final $348.16; ask about reuse of Nov 27 parts before paying"),
    "INV-018": ("0.00", "PAID IN FULL (T7 + owner-confirmed T8); LLJ to post T8; $0.20 overpaid"),
    "INV-017": ("0.00", "PAID PER LLJ - $2,000 Venmo applied (inference); $399.31 LLJ credit with no identified transfer"),
}
inv_out = [dict(invoice=s["inv"], document=s["doc"], project=s["project"], estimate=s["est"], billed=f2(s["billed"]),
                llj_credits_dec5=f2(s["llj_credits"]), llj_open_dec5=f2(s["llj_open"]), cash_applied=f2(s["cash"]),
                cash_applied_detail=" + ".join(f"{tx} {a:.2f} ({c})" for tx, _, _, a, c in s["applied"]),
                open_on_cash_basis=f2(s["cash_open"]), llj_credit_without_identified_transfer=f2(s["unmatched_llj_credit"]),
                cash_not_yet_posted_by_llj=f2(s["unposted_cash"]), supportable_payable=POS[s["inv"]][0],
                position=POS[s["inv"]][1], sources=s["src"]) for s in ST]
inv_out.insert(2, dict(invoice="PH2", document="none", project="Patio/porch Phase 2", estimate="none", billed="0.00",
                       llj_credits_dec5="0.00", llj_open_dec5="0.00", cash_applied="0.00", open_on_cash_basis="0.00",
                       llj_credit_without_identified_transfer="0.00", cash_not_yet_posted_by_llj="0.00",
                       supportable_payable="0.00", position="PLANNING ONLY - no approved price", sources="S13"))
inv_out.append(dict(invoice="EXCESS", project="Dec 4 Zelle over INV-018 final", billed="0.00", cash_applied=f2(excess),
                    open_on_cash_basis=f2(-excess), supportable_payable=f2(-excess), position="Credit to Ricky; apply as LLJ confirms", sources="S02"))
inv_out.append(dict(invoice="TOTAL", project="All seven projects", billed=f2(billed_total), llj_credits_dec5=f2(llj_credit_total),
                    llj_open_dec5=f2(llj_open_total), cash_applied=f2(cash_matched_total + excess),
                    open_on_cash_basis=f2(cash_basis_open), llj_credit_without_identified_transfer=f2(unmatched_credit),
                    cash_not_yet_posted_by_llj=f2(unposted), supportable_payable=f2(payable_net),
                    position="Net payable after $0.20 credit", sources="calc"))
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
        li.append(dict(base_row, record_type="PAYMENT APPLIED", description=f"{tx} {dt} {ch}", amount=f2(-a), evidence_class=c))
    li.append(dict(base_row, record_type="BALANCE PER LLJ (DEC 5)", amount=f2(s["llj_open"]), evidence_class="REPORTED"))
    li.append(dict(base_row, record_type="BALANCE ON CASH BASIS", amount=f2(s["cash_open"]), evidence_class="CALC"))
    li.append(dict(base_row, record_type="SUPPORTABLE PAYABLE", amount=POS[s["inv"]][0], description=POS[s["inv"]][1]))
li.append(dict(invoice="PH2", project="Patio/porch Phase 2", record_type="SUPPORTABLE PAYABLE", amount="0.00",
               description="Planning only; no estimate, invoice or approved price", source="S13"))
li.append(dict(invoice="EXCESS", project="Dec 4 Zelle over INV-018", record_type="CREDIT", amount=f2(-excess),
               description="$7,255.60 paid vs $7,255.40 final; credit to Ricky", evidence_class="OWNER-CONFIRMED", source="S02"))
w(OUT / "St_Joseph_LLJ_LineItem_Statements_2026-12-05.csv", li,
  ["invoice", "document", "project", "estimate", "issued", "due", "record_type", "seq", "description", "schedule_due",
   "amount", "llj_status_dec5", "evidence_class", "source"])

stj = [dict(s, billed=str(s["billed"]), llj_credits=str(s["llj_credits"]), llj_open=str(s["llj_open"]), cash=str(s["cash"]),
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
res["n_checks"] = NCHK
(OUT / "calc" / "calc_results.json").write_text(json.dumps({k: str(v) for k, v in res.items()}, indent=2))
print(json.dumps({k: str(v) for k, v in res.items()}, indent=1))
for s in ST:
    print(s["inv"], s["billed"], s["llj_credits"], s["llj_open"], s["cash"], s["cash_open"], s["unmatched_llj_credit"], s["unposted_cash"])
