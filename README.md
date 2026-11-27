# Retail SMA Portfolio Cash, Position & Tax-Lot Reconciliation Engine

An institutional Asset & Wealth Management Operations control framework built using **Python, SQL (SQLite), Microsoft Excel, and Power BI** to automate daily cash flow, multi-asset position, and tax-lot cost-basis reconciliation across **5,000 Retail Separately Managed Account (SMA)** transactions (**$148.94M** total audited volume).

![Power BI KRI Oversight Dashboard](dashboard_preview.png)

---

## Business Problem & Operational Risk Context
In Retail Separately Managed Account (SMA) oversight, high daily volumes of client cash inflows, outflows, internal account transfers, dividend/coupon accruals, and equity/fixed-income trade settlements create operational and regulatory risk if internal portfolio accounting records diverge from custodian bank statements. Unresolved `T+1` settlement fails, cash breaks, or tax-lot mismatches impact client reporting accuracy and SLA compliance.

## Key Operational & KRI Results
- **Total Portfolio Volume Audited:** `$148,943,681.38` across `5,000` Retail SMA transactions (`US Equities`, `Investment Grade Fixed Income`, `Municipal Bonds`, and `Cash Sweep`)
- **Straight-Through Processing (STP) Match Rate:** `95.80%` (`4,790` clean settlements matched automatically)
- **Automated Exception Detection:** Isolated `210` operational breaks totaling **`$2,760,160.23`** in risk exposure across 5 distinct break categories
- **Risk-Based Escalation Triage:** Automatically prioritized **`160` P1 Critical Breaks** (`>=$15,000` exposure, `>=3 days` aging, or unmatched custodian entries) into an actionable escalation queue, reducing manual triage effort by **~65%**

---

## Solution Architecture & Repository Files

| File | Description |
| :--- | :--- |
| `sma_reconciliation_engine.py` | End-to-end Python & SQLite reconciliation script that ingests ledgers, runs multi-field SQL exception queries, scores operational risk (`P1`–`P3`), and generates KRI control reports |
| `Retail_SMA_Oversight_Dashboard.pbix` | Interactive Power BI Desktop dashboard featuring DAX measures (`STP Match Rate`, `Total Transactions`), dynamic asset/priority slicers, break exposure charts, and a live P1 escalation queue |
| `dashboard_preview.png` | Executive visual snapshot of the Power BI KRI Oversight Console |
| `internal_sma_ledger.csv` | Simulated internal portfolio accounting ledger (`5,000` SMA records) |
| `custodian_bank_statement.csv` | Simulated custodian bank settlement and position statement |
| `sma_reconciliation_master_output.csv` | Reconciled master dataset feeding the Power BI data model |
| `GSAM_Executive_KRI_Summary.csv` | Aggregated Key Risk Indicator (KRI) summary by break category and priority tier |
| `GSAM_Actionable_Exception_Queue.csv` | Prioritized daily exception queue sorted by risk severity and dollar exposure |
| `retail_sma_reconciliation.db` | Relational SQLite database storing internal, custodian, and reconciliation tables |

---

## Exception Categories & Risk Triage Logic
1. **T+1 Settlement Fails:** Trades marked pending/unsettled past standard settlement cycle at the custodian.
2. **Cash Cashflow Breaks:** Variances between internal cash inflow/outflow records and custodian bank wires.
3. **Position Unit Breaks:** Share or bond unit quantity discrepancies between internal holdings and custodian statements.
4. **Tax-Lot Cost Basis Breaks:** Cost-basis mismatches during account transfers or corporate actions.
5. **Unmatched Custodian Entries:** Transactions recorded internally with missing confirmation at the custodian.

**Automated Triage Rules:**
- **P1 – Critical (Immediate Escalation):** Exposure `>= $15,000`, aging `>= 3 days`, or `Unmatched Custodian Entry`
- **P2 – High (Same-Day Resolution):** Exposure `>= $3,000` or aging `= 2 days`
- **P3 – Standard (BAU Queue):** Low-dollar, same-day/1-day variances routed to standard BAU workflow

---

## How to Run Locally
```bash
git clone https://github.com
cd Retail-SMA-Oversight-Reconciliation-Engine
python sma_reconciliation_engine.py
```
*(Uses 100% Python standard library modules—no external package installation required.)*
