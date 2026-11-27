import csv
import math
import random
import sqlite3
from datetime import datetime, timedelta

random.seed(42)

# ---------------------------------------------------------
# 1. GENERATE SYNTHETIC RETAIL SMA PORTFOLIO DATA (5,000 TXNS)
# ---------------------------------------------------------
n_records = 5000
base_date = datetime(2026, 11, 20)

asset_choices = ["US Equities", "Investment Grade Fixed Income", "Municipal Bonds", "Cash Sweep"]
asset_weights = [0.45, 0.30, 0.15, 0.10]

event_choices = ["Trade Settlement", "Client Cash Inflow", "Client Cash Outflow", "Account Transfer", "Dividend/Coupon"]
event_weights = [0.40, 0.20, 0.15, 0.10, 0.15]

internal_rows = []
custodian_rows = []

break_indices = set(random.sample(range(n_records), 210))
break_list = list(break_indices)
random.shuffle(break_list)

fail_set = set(break_list[:55])
cash_break_set = set(break_list[55:105])
unit_break_set = set(break_list[105:145])
tax_break_set = set(break_list[145:180])
missing_set = set(break_list[180:])

for i in range(n_records):
    txn_id = f"TXN-{2026110000 + i}"
    account_id = f"SMA-{10000 + random.randint(1, 850)}"
    asset_class = random.choices(asset_choices, weights=asset_weights, k=1)[0]
    event_type = random.choices(event_choices, weights=event_weights, k=1)[0]
    age = random.randint(0, 9)
    trade_date = (base_date - timedelta(days=age)).strftime("%Y-%m-%d")

    internal_cash = round(math.exp(random.gauss(9.8, 1.0)), 2)
    price = random.uniform(25.0, 450.0)
    internal_units = round(internal_cash / price, 4)
    tax_basis = round(internal_cash * random.uniform(0.85, 1.05), 2)

    internal_rows.append({
        "txn_id": txn_id,
        "account_id": account_id,
        "asset_class": asset_class,
        "event_type": event_type,
        "trade_date": trade_date,
        "aging_days": age,
        "internal_cash_usd": internal_cash,
        "internal_units": internal_units,
        "tax_lot_cost_basis": tax_basis,
        "settlement_status": "Pending"
    })

    cust_cash = internal_cash
    cust_units = internal_units
    cust_tax = tax_basis
    cust_status = "Settled"

    if i in fail_set:
        cust_status = "Unsettled - Fail"
    elif i in cash_break_set:
        cust_cash = round(max(10.0, internal_cash - random.uniform(150.0, 4500.0)), 2)
    elif i in unit_break_set:
        cust_units = round(internal_units * 0.96, 4)
    elif i in tax_break_set:
        cust_tax = round(tax_basis + random.uniform(200.0, 3000.0), 2)
    elif i in missing_set:
        cust_cash = 0.0
        cust_status = "Missing at Custodian"

    custodian_rows.append({
        "txn_id": txn_id,
        "account_id": account_id,
        "asset_class": asset_class,
        "event_type": event_type,
        "trade_date": trade_date,
        "custodian_cash_usd": cust_cash,
        "custodian_units": cust_units,
        "custodian_tax_basis": cust_tax,
        "custodian_status": cust_status
    })

def write_csv(filename, rows):
    with open(filename, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

write_csv("internal_sma_ledger.csv", internal_rows)
write_csv("custodian_bank_statement.csv", custodian_rows)

# ---------------------------------------------------------
# 2. SQL RECONCILIATION ENGINE (Built-in SQLite3)
# ---------------------------------------------------------
conn = sqlite3.connect("retail_sma_reconciliation.db")
cur = conn.cursor()

cur.execute("DROP TABLE IF EXISTS internal_ledger")
cur.execute("DROP TABLE IF EXISTS custodian_statement")

cur.execute("""
CREATE TABLE internal_ledger (
    txn_id TEXT PRIMARY KEY,
    account_id TEXT,
    asset_class TEXT,
    event_type TEXT,
    trade_date TEXT,
    aging_days INTEGER,
    internal_cash_usd REAL,
    internal_units REAL,
    tax_lot_cost_basis REAL,
    settlement_status TEXT
)
""")

cur.execute("""
CREATE TABLE custodian_statement (
    txn_id TEXT PRIMARY KEY,
    account_id TEXT,
    asset_class TEXT,
    event_type TEXT,
    trade_date TEXT,
    custodian_cash_usd REAL,
    custodian_units REAL,
    custodian_tax_basis REAL,
    custodian_status TEXT
)
""")

cur.executemany(
    "INSERT INTO internal_ledger VALUES (:txn_id,:account_id,:asset_class,:event_type,:trade_date,:aging_days,:internal_cash_usd,:internal_units,:tax_lot_cost_basis,:settlement_status)",
    internal_rows
)
cur.executemany(
    "INSERT INTO custodian_statement VALUES (:txn_id,:account_id,:asset_class,:event_type,:trade_date,:custodian_cash_usd,:custodian_units,:custodian_tax_basis,:custodian_status)",
    custodian_rows
)
conn.commit()

recon_query = """
SELECT
    i.txn_id,
    i.account_id,
    i.asset_class,
    i.event_type,
    i.trade_date,
    i.aging_days,
    i.internal_cash_usd,
    c.custodian_cash_usd,
    ROUND(i.internal_cash_usd - c.custodian_cash_usd, 2) AS cash_variance_usd,
    ROUND(i.internal_units - c.custodian_units, 4) AS unit_variance,
    ROUND(i.tax_lot_cost_basis - c.custodian_tax_basis, 2) AS tax_basis_variance_usd,
    c.custodian_status,
    CASE
        WHEN c.custodian_status = 'Missing at Custodian' THEN 'Unmatched Custodian Entry'
        WHEN c.custodian_status = 'Unsettled - Fail' THEN 'T+1 Settlement Fail'
        WHEN ABS(i.internal_cash_usd - c.custodian_cash_usd) > 0.01 THEN 'Cash Cashflow Break'
        WHEN ABS(i.internal_units - c.custodian_units) > 0.0001 THEN 'Position Unit Break'
        WHEN ABS(i.tax_lot_cost_basis - c.custodian_tax_basis) > 0.01 THEN 'Tax-Lot Cost Basis Break'
        ELSE 'Matched - Clean'
    END AS exception_category
FROM internal_ledger i
JOIN custodian_statement c ON i.txn_id = c.txn_id
"""

cur.execute(recon_query)
cols = [desc[0] for desc in cur.description]
master_rows = []
exception_rows = []
kri_buckets = {}

total_vol = 0.0
total_exposure = 0.0
p1_count = 0

for row in cur.fetchall():
    rec = dict(zip(cols, row))
    total_vol += rec["internal_cash_usd"]
    cat = rec["exception_category"]

    if cat == "Matched - Clean":
        exposure = 0.0
        priority = "No Action"
    else:
        exposure = round(max(
            abs(rec["cash_variance_usd"]),
            abs(rec["tax_basis_variance_usd"]),
            rec["internal_cash_usd"] if cat == "T+1 Settlement Fail" else 0.0
        ), 2)
        if exposure >= 15000 or rec["aging_days"] >= 3 or cat == "Unmatched Custodian Entry":
            priority = "P1 - Critical (Immediate Escalation)"
            p1_count += 1
        elif exposure >= 3000 or rec["aging_days"] == 2:
            priority = "P2 - High (Same-Day Resolution)"
        else:
            priority = "P3 - Standard (BAU Queue)"

    rec["dollar_exposure_usd"] = exposure
    rec["risk_priority"] = priority
    master_rows.append(rec)

    if cat != "Matched - Clean":
        total_exposure += exposure
        exception_rows.append(rec)
        key = (cat, priority)
        if key not in kri_buckets:
            kri_buckets[key] = {"exception_category": cat, "risk_priority": priority, "exception_count": 0, "total_exposure_usd": 0.0, "sum_aging": 0}
        kri_buckets[key]["exception_count"] += 1
        kri_buckets[key]["total_exposure_usd"] = round(kri_buckets[key]["total_exposure_usd"] + exposure, 2)
        kri_buckets[key]["sum_aging"] += rec["aging_days"]

write_csv("sma_reconciliation_master_output.csv", master_rows)
write_csv("GSAM_Actionable_Exception_Queue.csv", sorted(exception_rows, key=lambda x: (x["risk_priority"], -x["dollar_exposure_usd"])))

kri_rows = []
for k, v in sorted(kri_buckets.items()):
    kri_rows.append({
        "exception_category": v["exception_category"],
        "risk_priority": v["risk_priority"],
        "exception_count": v["exception_count"],
        "total_exposure_usd": v["total_exposure_usd"],
        "avg_aging_days": round(v["sum_aging"] / v["exception_count"], 1)
    })
write_csv("GSAM_Executive_KRI_Summary.csv", kri_rows)

conn.close()

match_rate = (n_records - len(exception_rows)) / n_records * 100
print("=========================================================")
print(f"Total SMA Transactions Reconciled: {n_records:,}")
print(f"Total Portfolio Volume Audited:   ${total_vol:,.2f}")
print(f"Straight-Through Match Rate:      {match_rate:.2f}%")
print(f"Total Exceptions Flagged:         {len(exception_rows)} (${total_exposure:,.2f} Exposure)")
print(f"P1 Critical Breaks Escalated:     {p1_count}")
print("=========================================================")
