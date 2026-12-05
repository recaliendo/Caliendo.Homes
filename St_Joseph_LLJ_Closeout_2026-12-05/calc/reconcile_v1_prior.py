"""St. Joseph / LLJ Home Services reconciliation — decimal arithmetic only.

Snapshot: December 5, 2026 (Eastern). Reads the original ledger CSV (read-only),
writes reconciled CSVs and calc_results.json next to this script's parent folder.
Usage: python3 -I reconcile.py <path-to-original-ledger.csv>
"""
import csv
import json
import sys
from decimal import Decimal as D, ROUND_HALF_UP
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent
CENT = D("0.01")


def m(x):
    return D(str(x)).quantize(CENT, rounding=ROUND_HALF_UP)


def f(x):
    return f"{m(x):,.2f}"


# ---------------------------------------------------------------- 1. Cash movement (bank/Venmo level)
src = Path(sys.argv[1])
with src.open(newline="") as fh:
    raw = list(csv.DictReader(fh))
assert len(raw) == 8, "expected 8 transactions in original ledger"

# Allocation evidence class per transaction (cash is separate from LLJ's invoice allocation)
TX_META = {
    "2026-10-19": dict(tx="T1", cash_status="VERIFIED-COMPLETED", alloc_basis="Memo + exact amount match", alloc_class="VERIFIED",
                        alloc=[("INV-9", "484.62")], note="Matches Invoice 9 exactly; LLJ portal had not posted this credit as of Dec 4-5."),
    "2026-10-29": dict(tx="T2", cash_status="VERIFIED-COMPLETED", alloc_basis="Memo says appliance work; no invoice tie", alloc_class="NEEDS EVIDENCE",
                        alloc=[("UNALLOCATED", "2000.00")], note="Do not assume washer; do not apply twice."),
    "2026-11-04": dict(tx="T3", cash_status="VERIFIED-POSTED", alloc_basis="Memo names patio/deck Phase 1", alloc_class="VERIFIED",
                        alloc=[("INV-12", "2000.00")], note="LLJ entry $2,000 matches."),
    "2026-11-13": dict(tx="T4", cash_status="VERIFIED-POSTED", alloc_basis="Memo: partial payment of $1,807 patio invoice", alloc_class="VERIFIED",
                        alloc=[("INV-12", "1000.00")], note="Memo references the $1,807 installment."),
    "2026-11-20": dict(tx="T5", cash_status="VERIFIED-POSTED", alloc_basis="Memo: second St. Joseph payment", alloc_class="INFERENCE",
                        alloc=[("INV-12", "900.00")], note="Likely patio; with T4 sums $1,900 vs $1,807 booked ($93 over)."),
    "2026-11-27": dict(tx="T6", cash_status="VERIFIED-POSTED", alloc_basis="Memo: washer/dryer and heat; LLJ split door + repair", alloc_class="REPORTED",
                        alloc=[("INV-13", "2497.50"), ("INV-023", "1502.50")], note="LLJ allocation; memo points partly to washer. One transfer, counted once."),
    "2026-11-30": dict(tx="T7", cash_status="VERIFIED-POSTED", alloc_basis="Memo: first boiler payment; LLJ acknowledges deposit", alloc_class="VERIFIED",
                        alloc=[("INV-018", "7500.00")], note="Fully credited on INV-018."),
    "2026-12-04": dict(tx="T8", cash_status="PENDING", alloc_basis="No memo confirmation; amount ~ INV-018 balance", alloc_class="INFERENCE",
                        alloc=[("INV-018", "7255.40"), ("EXCESS-HELD", "0.20")], note="Pending at Dec 5 check. Do not resend. $0.20 excess held separately."),
}

tx_rows = []
for r in raw:
    meta = TX_META[r["transaction_date"]]
    amt = m(r["amount_usd"])
    assert sum(m(a) for _, a in meta["alloc"]) == amt, r
    tx_rows.append(dict(r, amount=amt, **meta))

venmo_completed = sum(t["amount"] for t in tx_rows if t["channel"] == "Venmo" and t["status_as_of_2026_12_05"] == "completed")
zelle_posted = sum(t["amount"] for t in tx_rows if t["channel"] == "Zelle" and t["status_as_of_2026_12_05"] == "posted")
pending = sum(t["amount"] for t in tx_rows if t["status_as_of_2026_12_05"] == "pending")
verified_cash = venmo_completed + zelle_posted
cash_if_settles = verified_cash + pending
assert verified_cash == D("17884.62") and pending == D("7255.60") and cash_if_settles == D("25140.22")

# ---------------------------------------------------------------- 2. Invoice allocation (LLJ records vs cash evidence)
INV = [
    # id, project, billed, llj_credits(list), source refs
    ("INV-9", "Kitchen plumbing", "484.62", [], "S14"),
    ("INV-12", "Patio Phase 1", "4507.00", ["2000.00", "700.00", "1807.00"], "S15-S16"),
    ("PH2", "Patio/porch Phase 2", "0.00", [], "S13"),
    ("INV-13", "Exterior door", "2497.50", ["2497.50"], "S17-S18"),
    ("INV-023", "Earlier boiler repair", "1850.66", ["1502.50"], "S19-S20"),
    ("INV-018", "Boiler replacement", "14755.40", ["7500.00"], "S21-S22"),
    ("INV-017", "Washer / enclosure", "2399.31", [], "S23"),  # marked paid 2:52:04 pm, deleted 2:52:32 pm Dec 4
]
alloc_verified = {}
alloc_pending = {}
for t in tx_rows:
    for inv, a in t["alloc"]:
        target = alloc_pending if t["cash_status"] == "PENDING" else alloc_verified
        target[inv] = target.get(inv, D(0)) + m(a)

inv_rows = []
for inv, proj, billed, credits, refs in INV:
    billed = m(billed)
    llj_cr = sum((m(c) for c in credits), D(0))
    cash_matched = alloc_verified.get(inv, D(0))
    pend = alloc_pending.get(inv, D(0))
    llj_open = billed - llj_cr
    open_before_pending = billed - cash_matched  # what the cash evidence alone supports
    open_after_pending = open_before_pending - pend
    inv_rows.append(dict(invoice=inv, project=proj, billed=billed, llj_credits=llj_cr, llj_open=llj_open,
                         cash_matched=cash_matched, pending_applied=pend,
                         evidence_open_before_pending=open_before_pending,
                         evidence_open_after_pending=open_after_pending, refs=refs))

R = {r["invoice"]: r for r in inv_rows}
billed_total = sum(r["billed"] for r in inv_rows)
llj_credit_total = sum(r["llj_credits"] for r in inv_rows)
llj_open_total = sum(r["llj_open"] for r in inv_rows)
cash_matched_total = sum(r["cash_matched"] for r in inv_rows)
unallocated = alloc_verified.get("UNALLOCATED", D(0))
excess = alloc_pending.get("EXCESS-HELD", D(0))

# Control: every verified dollar lands in exactly one bucket (no double count)
assert cash_matched_total + unallocated == verified_cash, (cash_matched_total, unallocated, verified_cash)
assert sum(r["pending_applied"] for r in inv_rows) + excess == pending

# ---------------------------------------------------------------- 3. Specific items
patio_llj = R["INV-12"]["llj_credits"]
patio_bank = R["INV-12"]["cash_matched"]
patio_gap = patio_llj - patio_bank                                  # 607.00
patio_93 = m("1000.00") + m("900.00") - m("1807.00")               # 93.00
patio_700_unmatched = m("700.00")
assert patio_gap == D("607.00") and patio_700_unmatched - patio_93 == patio_gap

t6_split = m("2497.50") + m("1502.50")
assert t6_split == D("4000.00")
door_repair_billed = R["INV-13"]["billed"] + R["INV-023"]["billed"]  # 4,348.16
repair_open = door_repair_billed - t6_split                           # 348.16
door_repair_washer_open = door_repair_billed + R["INV-017"]["billed"] - t6_split  # 2,747.47 regardless of split

repl_open_before = R["INV-018"]["billed"] - m("7500.00")             # 7,255.40
repl_open_after = repl_open_before - m("7255.60")                     # -0.20

# Tina's demand (Dec 4, 3:20 pm ET)
demand_lines = [("Door + earlier repair net of $4,000", repair_open), ("Replacement net of $7,500", repl_open_before), ("Washer", R["INV-017"]["billed"])]
demand_total = sum(a for _, a in demand_lines)
assert demand_total == D("10002.87")

# Bridge
after_pending = demand_total - pending                                # 2,747.27
excl_washer = after_pending - R["INV-017"]["billed"]                  # 347.96 (repair 348.16 less 0.20 excess)
washer_if_venmo = R["INV-017"]["billed"] - unallocated                # 399.31
if_venmo_applied = after_pending - unallocated                        # 747.27
open_excl_washer_excl_pending = repair_open + repl_open_before        # 7,603.56
assert after_pending == D("2747.27") and if_venmo_applied == D("747.27") and open_excl_washer_excl_pending == D("7603.56")

# Whole-account cash control (diagnostic, not a payable)
cash_basis_open = billed_total - cash_if_settles                      # 1,354.27
assert cash_basis_open == after_pending - unallocated + patio_gap

# LLJ portal open (incl. uncredited plumbing) vs demand
portal_open_after = llj_open_total - pending                          # includes plumbing 484.62

# Boiler milestones and price history
signed = R["INV-018"]["billed"]
ms = [(signed * D(p) / 100).quantize(CENT, rounding=ROUND_HALF_UP) for p in ("50", "30", "20")]
ms[-1] = signed - ms[0] - ms[1]
dep_over_50 = m("7500.00") - ms[0]
quote_nov29 = m("15532.00")
email_nov30 = m("13978.80")
assert (quote_nov29 * D("0.95")).quantize(CENT) == signed
assert (quote_nov29 * D("0.90")).quantize(CENT) == email_nov30
signed_vs_nov30 = signed - email_nov30

# Benchmarks
webb = m("3311.89")
rest_after_webb = signed - webb
af, sh = m("2746.42"), m("2954.14")
emp_lo, emp_hi = m("11900"), m("20600")
gh_lo, gh_hi = m("8000"), m("32000")
sam_lo, sam_hi, sam_liner_hi, sam_gas_hi = m("3200"), m("4800"), m("2000"), m("1400")
sam_max_with_adders = sam_hi + sam_liner_hi + sam_gas_hi
pos_emp = ((signed - emp_lo) / (emp_hi - emp_lo) * 100).quantize(D("0.1"))
pos_gh = ((signed - gh_lo) / (gh_hi - gh_lo) * 100).quantize(D("0.1"))

# Additional identities shown in the report (Appendix C)
CHECKS = {
    "billed_total": (billed_total, "26494.49"), "cash_matched_total": (cash_matched_total, "15884.62"),
    "llj_credit_total": (llj_credit_total, "16007.00"), "llj_open_total": (llj_open_total, "10487.49"),
    "repair_open": (repair_open, "348.16"), "repl_open_before": (repl_open_before, "7255.40"),
    "repl_open_after": (repl_open_after, "-0.20"), "excl_washer": (excl_washer, "347.96"),
    "washer_if_venmo": (washer_if_venmo, "399.31"), "door_repair_washer_open": (door_repair_washer_open, "2747.47"),
    "portal_open_after": (portal_open_after, "3231.89"), "milestones_sum": (sum(ms), "14755.40"),
    "dep_over_50": (dep_over_50, "122.30"), "rest_after_webb": (rest_after_webb, "11443.51"),
    "llj_minus_cash_matched": (llj_credit_total - cash_matched_total, "122.38"),
    "patio_overcredit_less_inv9": (patio_gap - R["INV-9"]["billed"], "122.38"),
    "cash_basis_open": (cash_basis_open, "1354.27"),
}
for k, (got, want) in CHECKS.items():
    assert got == D(want), (k, got, want)
N_CHECKS = 8 + 3 + 1 + 1 + 2 + 1 + 1 + 3 + 1 + 2 + 1 + len(CHECKS)  # per-tx + inline asserts above + CHECKS

res = dict(n_checks=N_CHECKS, 
    verified_cash=verified_cash, venmo_completed=venmo_completed, zelle_posted=zelle_posted, pending=pending,
    cash_if_settles=cash_if_settles, billed_total=billed_total, llj_credit_total=llj_credit_total,
    llj_open_total=llj_open_total, cash_matched_total=cash_matched_total, unallocated=unallocated, excess=excess,
    patio_llj=patio_llj, patio_bank=patio_bank, patio_gap=patio_gap, patio_93=patio_93,
    door_repair_billed=door_repair_billed, repair_open=repair_open, door_repair_washer_open=door_repair_washer_open,
    repl_open_before=repl_open_before, repl_open_after=repl_open_after, demand_total=demand_total,
    after_pending=after_pending, excl_washer=excl_washer, washer_if_venmo=washer_if_venmo,
    if_venmo_applied=if_venmo_applied, open_excl_washer_excl_pending=open_excl_washer_excl_pending,
    cash_basis_open=cash_basis_open, portal_open_after=portal_open_after,
    ms50=ms[0], ms30=ms[1], ms20=ms[2], dep_over_50=dep_over_50, signed=signed,
    quote_nov29=quote_nov29, email_nov30=email_nov30, signed_vs_nov30=signed_vs_nov30,
    webb=webb, rest_after_webb=rest_after_webb, af=af, sh=sh,
    above_emp_lo=signed - emp_lo, below_emp_hi=emp_hi - signed, above_gh_lo=signed - gh_lo,
    sam_max_with_adders=sam_max_with_adders, above_sam_adders=signed - sam_max_with_adders,
    pos_emp=pos_emp, pos_gh=pos_gh,
)

# ---------------------------------------------------------------- 4. Write outputs
def w(path, rows, fields):
    with open(path, "w", newline="") as fh:
        wr = csv.DictWriter(fh, fieldnames=fields)
        wr.writeheader()
        for r in rows:
            wr.writerow({k: r.get(k, "") for k in fields})

ledger_out = []
for t in tx_rows:
    ledger_out.append(dict(
        tx_id=t["tx"], transaction_date=t["transaction_date"], channel=t["channel"], payee=t["payee"],
        amount_usd=f"{t['amount']:.2f}", cash_status_2026_12_05=t["cash_status"],
        counts_in_verified_cash="Y" if t["cash_status"] != "PENDING" else "N (pending)",
        allocation=" + ".join(f"{i} {D(a):.2f}" for i, a in t["alloc"]),
        allocation_evidence_class=t["alloc_class"], allocation_basis=t["alloc_basis"],
        original_project_evidence=t["project_evidence"], original_invoice_reference=t["invoice_reference"],
        note=t["note"], source="S02 ledger; S01 handoff; S03 prior report (Register 2, p.3)"))
w(OUT / "St_Joseph_LLJ_Ledger_Reconciled_2026-12-05.csv", ledger_out, list(ledger_out[0].keys()))

SUPPORT = {
    "INV-9": ("0.00", "VERIFIED PAID - Oct 19 Venmo matches; LLJ to post credit"),
    "INV-12": ("0.00", "PAID PER LLJ - $607 receipt tie-out is a records question, not a payable"),
    "PH2": ("0.00", "PLANNING ONLY - no approved price"),
    "INV-13": ("0.00", "PAID PER LLJ ALLOCATION of Nov 27 $4,000"),
    "INV-023": (f"{repair_open:.2f}", "OPEN PER LLJ - confirm $4,000 split and any reuse/credit"),
    "INV-018": ("0.00", "PENDING - $0 if $7,255.60 settles and is applied; $0.20 excess held"),
    "INV-017": ("HOLD", "NEEDS EVIDENCE - marked paid then deleted; corrected statement required"),
}
inv_out = [dict(invoice=r["invoice"], project=r["project"], billed=f"{r['billed']:.2f}", llj_credits_recorded=f"{r['llj_credits']:.2f}",
                llj_open_per_portal=f"{r['llj_open']:.2f}", verified_cash_matched=f"{r['cash_matched']:.2f}",
                pending_cash_applied_if_settles=f"{r['pending_applied']:.2f}",
                evidence_open_before_pending=f"{r['evidence_open_before_pending']:.2f}",
                evidence_open_after_pending=f"{r['evidence_open_after_pending']:.2f}",
                supportable_open_after_pending=SUPPORT[r["invoice"]][0], position_label=SUPPORT[r["invoice"]][1],
                sources=r["refs"]) for r in inv_rows]
inv_out.append(dict(invoice="UNALLOCATED", project="Oct 29 Venmo (appliance memo)", billed="0.00", llj_credits_recorded="0.00",
                    llj_open_per_portal="0.00", verified_cash_matched=f"{unallocated:.2f}", pending_cash_applied_if_settles="0.00",
                    evidence_open_before_pending=f"{-unallocated:.2f}", evidence_open_after_pending=f"{-unallocated:.2f}", sources="S11"))
inv_out.append(dict(invoice="EXCESS-HELD", project="Pending Zelle excess over INV-018", billed="0.00", llj_credits_recorded="0.00",
                    llj_open_per_portal="0.00", verified_cash_matched="0.00", pending_cash_applied_if_settles=f"{excess:.2f}",
                    evidence_open_before_pending="0.00", evidence_open_after_pending=f"{-excess:.2f}", sources="S02"))
inv_out.append(dict(invoice="TOTAL", project="All projects", billed=f"{billed_total:.2f}", llj_credits_recorded=f"{llj_credit_total:.2f}",
                    llj_open_per_portal=f"{llj_open_total:.2f}", verified_cash_matched=f"{cash_matched_total + unallocated:.2f}",
                    pending_cash_applied_if_settles=f"{pending:.2f}",
                    evidence_open_before_pending=f"{billed_total - verified_cash:.2f}",
                    evidence_open_after_pending=f"{cash_basis_open:.2f}", sources="calc"))
w(OUT / "St_Joseph_LLJ_Invoice_Reconciliation_2026-12-05.csv", inv_out, list(inv_out[0].keys()))

(OUT / "calc" / "calc_results.json").write_text(json.dumps({k: str(v) for k, v in res.items()}, indent=2))
print(json.dumps({k: str(v) for k, v in res.items()}, indent=2))
for r in inv_rows:
    print(r["invoice"], *(str(r[k]) for k in ("billed", "llj_credits", "llj_open", "cash_matched", "pending_applied", "evidence_open_before_pending", "evidence_open_after_pending")))
