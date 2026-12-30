# SwiftShip Recon — Complete Project Export (Interview Prep)

> **Generated directly from the repository & live SQLite database.**
> Synthetic rates (FX, 2% billing tolerance, Enterprise/Standard SLA penalties) are explicit assumptions, **not** contractual facts or AntBox-provided rates.


## 1. Live Pipeline Snapshot (from SQLite)

| Metric | Value |
|---|---|
| Orders normalized | 62 |
| Active (non-cancelled) orders | 58 |
| Tracking events normalized | 229 |
| Billing ledger records | 69 |
| Quarantined rows (preserved payloads) | 15 |
| SLA breach orders / rate | 12 (20.69%) |
| Recoverable overcharges (USD) | $5,737.03 |
| Potential SLA penalties (USD, synthetic) | $1,143.68 |
| Customer refund claims (USD) | $304.31 |
| Orphan invoice exposure (USD) | $1,355.50 |
| **Gross exposure (disjoint sum, USD)** | **$8,540.52** |

### Breakdown by Exception Type

| Category | Count | Impact (USD) |
|---|---:|---:|
| `BILLING_OVERCHARGE` | 14 | $5,920.96 |
| `ORPHAN_OR_CONFLICT` | 10 | $1,355.50 |
| `SLA_BREACH` | 12 | $1,143.68 |
| `STALLED_SHIPMENT` | 4 | $0.00 |

### Breakdown by Carrier (Derived Exclusively from ERP `orders`)

| Carrier Code | Count | Impact (USD) |
|---|---:|---:|
| `CARGOLINK_GLOBAL` | 10 | $3,121.75 |
| `BLUEWAY_EXPRESS` | 10 | $1,541.94 |
| `UNKNOWN` | 7 | $1,355.50 |
| `APEX_FREIGHT` | 6 | $1,311.22 |
| `NORTHSTAR_LOG` | 7 | $1,089.73 |

### Top 3 Ranked Fixes

1. **Automated Pre-Payment Invoice Audit** — **$5,737.03** (12 records): Enforce pre-payment checks against ERP contracted rates (2% tolerance), duplicate invoice signatures, and cancelled-order status before paying carriers.
2. **Order-ID Validation & ERP-Billing Reconciliation Gate** — **$1,355.50** (2 records): Reject or hold orphan carrier invoices lacking a valid ERP order ID and reconcile missing carrier codes before billing settlement.
3. **Enterprise & High-Risk SLA Intervention** — **$1,143.68** (12 records): Trigger proactive escalation alerts for shipments approaching promised delivery windows and stalled >48h, prioritizing Enterprise tier orders.

### Part C: Top 3 Root Causes (Grounded)

1. **ORD-1044** (`BILLING_OVERCHARGE` / `$1474.20`): Order ORD-1044 (CARGOLINK_GLOBAL, Standard) triggered BILLING_OVERCHARGE / DUPLICATE_INVOICE with a financial impact of $1,474.20. Invoice INV-5047 billed $1,474.20 against a contracted charge of $1,316.25. Timeline: promised delivery 2026-12-20T11:00:00Z; latest tracking event Delivered at 2026-12-19T21:00:00Z. Rule RULE_BILL_003: Duplicate carrier invoice INV-5047 (BIL-00047) for $1474.20 on order ORD-1044 (CARGOLINK_GLOBAL); matches earlier invoice INV-5046 (BIL-00046).
2. **ORD-1056** (`BILLING_OVERCHARGE` / `$877.50`): Order ORD-1056 (CARGOLINK_GLOBAL, Standard) triggered BILLING_OVERCHARGE / CANCELLED_SHIPMENT_BILLED with a financial impact of $877.50. Invoice INV-5059 billed $877.50 against a contracted charge of $877.50. Timeline: promised delivery 2026-12-23T08:00:00Z; detected at 2026-12-30T12:00:00Z. Rule RULE_BILL_002: Invoice INV-5059 (BIL-00059) billed $877.50 (EUR 808.76 @ 1.0850 FX) against CANCELLED order ORD-1056 (CARGOLINK_GLOBAL, Standard).
3. **ORD-1055** (`BILLING_OVERCHARGE` / `$861.00`): Order ORD-1055 (BLUEWAY_EXPRESS, Enterprise) triggered BILLING_OVERCHARGE / CANCELLED_SHIPMENT_BILLED with a financial impact of $861.00. Invoice INV-5058 billed $861.00 against a contracted charge of $861.00. Timeline: promised delivery 2026-12-24T12:00:00Z; detected at 2026-12-30T12:00:00Z. Rule RULE_BILL_002: Invoice INV-5058 (BIL-00058) billed $861.00 ($861.00 @ 1.0000 FX) against CANCELLED order ORD-1055 (BLUEWAY_EXPRESS, Enterprise).

### Part C: Generated Emails (No LLM)

#### Carrier Dispute Notice
```text
Subject: Billing Dispute Notice — INV-5047 / ORD-1044

Hello CARGOLINK_GLOBAL Billing Team,

During our automated freight reconciliation on 2026-12-30T12:00:00Z, we flagged invoice INV-5047 (issued 2026-12-21T17:00:00Z) for order ORD-1044.

  - Issue Type: DUPLICATE_INVOICE
  - Billed Amount (USD): $1,474.20
  - Contracted Charge (USD): $1,316.25
  - Disputed Amount (USD): $1,474.20

Reason: Duplicate carrier invoice INV-5047 (BIL-00047) for $1474.20 on order ORD-1044 (CARGOLINK_GLOBAL); matches earlier invoice INV-5046 (BIL-00046).

Please review and issue a credit note for $1,474.20 or provide supporting rate documentation within 5 business days.

Regards,
SwiftShip Operations Finance
```

#### Customer Update
```text
Subject: Shipment SLA Update — Order ORD-1037

Hello,

We are writing with a proactive update regarding your Enterprise shipment, order ORD-1037, handled by APEX_FREIGHT.

  - Promised Delivery: 2026-12-22T06:00:00Z
  - Status Note: DELIVERED_LATE_ENTERPRISE
  - Estimated Synthetic SLA Credit Review: $290.44

Details: Order ORD-1037 (Enterprise, APEX_FREIGHT) was delivered at 2026-12-25T19:00:00Z, 85.0h after promised 2026-12-22T06:00:00Z. Synthetic Enterprise SLA penalty (25% of $1161.75) = $290.44.

Our operations team has flagged this shipment for priority monitoring and will follow up with your final delivery confirmation.

Regards,
SwiftShip Customer Operations
```

## 2. Synthetic Data Sample (from `data/synthetic/*.json`)

### `data/synthetic/erp_orders.json` (68 raw records — first record shown)
```json
{
  "source_record_id": "ERP-0001",
  "order_id": "ORD-1001",
  "customer_id": "CUST-201",
  "customer_tier": "Enterprise",
  "carrier_code": "APEX_FREIGHT",
  "origin": "New York, US",
  "destination": "Seattle, US",
  "order_status": "Delivered",
  "promised_delivery_at": "23/12/2026 11:00",
  "contracted_charge": "883.25",
  "currency": "USD",
  "created_at": "12-19-2026 11:00"
}
```

### `data/synthetic/tracking_events.json` (236 raw records — first record shown)
```json
{
  "source_record_id": "TRK-00001",
  "event_id": "EVT-00001",
  "order_id": "ORD-1001",
  "event_status": "PickedUp",
  "event_timestamp": "19/12/2026 17:00",
  "location": "New York, US",
  "ingested_at": "2026-12-19T17:05:00Z"
}
```

### `data/synthetic/invoices.json` (71 raw records — first record shown)
```json
{
  "source_record_id": "BIL-00001",
  "invoice_id": "INVR-00001",
  "invoice_number": "INV-5001",
  "order_id": "ORD-1001",
  "record_type": "CARRIER_CHARGE",
  "billed_amount": "EUR 814.06",
  "currency": "EUR",
  "issued_at": "24/12/2026 11:00",
  "invoice_status": "OPEN"
}
```

## 3. Complete Source Code

### Table of Contents
- [`.gitignore`](#gitignore)
- [`requirements.txt`](#requirementstxt)
- [`README.md`](#readmemd)
- [`docs/ARCHITECTURE.md`](#docsarchitecturemd)
- [`app.py`](#apppy)
- [`ui/__init__.py`](#ui--init--py)
- [`ui/views.py`](#uiviewspy)
- [`src/__init__.py`](#src--init--py)
- [`src/config.py`](#srcconfigpy)
- [`src/models.py`](#srcmodelspy)
- [`src/db.py`](#srcdbpy)
- [`src/normalization.py`](#srcnormalizationpy)
- [`src/validation.py`](#srcvalidationpy)
- [`src/data_generator.py`](#srcdata-generatorpy)
- [`src/ingestion.py`](#srcingestionpy)
- [`src/reconciliation.py`](#srcreconciliationpy)
- [`src/finance.py`](#srcfinancepy)
- [`src/diagnosis.py`](#srcdiagnosispy)
- [`src/pipeline.py`](#srcpipelinepy)
- [`tests/conftest.py`](#testsconftestpy)
- [`tests/test_normalization.py`](#teststest-normalizationpy)
- [`tests/test_ingestion_idempotency.py`](#teststest-ingestion-idempotencypy)
- [`tests/test_sla_breach.py`](#teststest-sla-breachpy)
- [`tests/test_billing_overcharge.py`](#teststest-billing-overchargepy)
- [`tests/test_stalled_shipment.py`](#teststest-stalled-shipmentpy)
- [`tests/test_orphan_conflict.py`](#teststest-orphan-conflictpy)
- [`tests/test_finance_summary.py`](#teststest-finance-summarypy)
- [`tests/test_diagnosis_grounding.py`](#teststest-diagnosis-groundingpy)

### `.gitignore`

```gitignore
# Python
__pycache__/
*.py[cod]
*$py.class
*.egg-info/
.pytest_cache/
.mypy_cache/

# Virtual environments
.venv/
venv/

# Local databases & generated runtime artifacts
*.db
*.db-journal
*.db-wal
*.db-shm
*.sqlite
*.sqlite3

# Secrets & environment
.env
.env.*
*.pem
*.key

# OS / editor
.DS_Store
.vscode/
.idea/
```

### `requirements.txt`

```text
pandas>=2.2.0
streamlit>=1.38.0
plotly>=5.22.0
pytest>=8.0.0
```

### `README.md`

````markdown
# SwiftShip Recon

Logistics reconciliation and financial intelligence platform for the SwiftShip Logistics scenario. Connects three messy exports (ERP orders, carrier tracking webhooks, and billing ledger) into a traceable SQLite database, raises the 4 mandatory exception types with exact `Decimal` USD math, and serves a Streamlit dashboard.

> **Disclaimer:** Exchange rates, the 2% billing tolerance, and Enterprise/Standard SLA penalty schedules in `src/config.py` are **explicitly synthetic assumptions** — not contractual facts and not AntBox-provided rates.
>
> **Note:** `CUSTOMER_HANDOVER.md` is intentionally not generated by AI and must be authored by the developer for SwiftShip's VP of Operations.

## Project Structure

```text
swiftship-reconciliation/
├── app.py                  # Thin Streamlit entrypoint
├── ui/views.py             # Dashboard KPIs, charts, filters, side-by-side inspector
├── src/
│   ├── config.py           # Configurable synthetic assumptions (ReconciliationConfig)
│   ├── models.py           # Domain dataclasses & enums
│   ├── db.py               # SQLite schema (Decimal stored as TEXT)
│   ├── data_generator.py   # Deterministic seed data generator (seed=42)
│   ├── normalization.py    # UTC dates, Decimal currency -> USD, status normalization
│   ├── validation.py       # Validation & quarantine rules
│   ├── ingestion.py        # Idempotent ingestion + duplicate & conflict handling
│   ├── reconciliation.py   # 4 mandatory exception detectors
│   ├── finance.py          # Anti-double-count Decimal aggregations + Top 3 fixes
│   ├── diagnosis.py        # Top 3 root causes, 2 emails, DB grounding check
│   └── pipeline.py         # End-to-end CLI runner
├── docs/ARCHITECTURE.md    # ADRs, synthetic assumptions, debugging guide
└── tests/                  # Automated Pytest suite
```

## Setup & Run

```bash
source .venv/bin/activate
python -m src.pipeline
pytest -v
streamlit run app.py
```

## What Is Included (Mandatory Scope Only)
- Idempotent ingestion with raw audit log and quarantine table (never silently drops bad records)
- Authoritative ERP carrier attribution (no duplicated `carrier_code` on tracking/billing tables)
- Mixed dates, mixed currencies, duplicate ERP rows (exact + conflicting), duplicate webhooks, out-of-order events, missing carrier codes, orphans, cancelled-shipment invoices, duplicate invoices, and customer refund claims
- All 4 mandatory exception categories: `SLA_BREACH`, `BILLING_OVERCHARGE`, `STALLED_SHIPMENT`, `ORPHAN_OR_CONFLICT`
- Disjoint `Decimal` financial buckets, carrier & category breakdowns, and ranked Top 3 fixes
- Grounded plain-English root causes for the Top 3 exceptions and 2 ready-to-send emails verified against SQLite
````

### `docs/ARCHITECTURE.md`

```markdown
# SwiftShip Recon — Architecture Decisions & Synthetic Assumptions

## 1. Architecture Overview

SwiftShip Recon separates data processing from presentation across pure Python modules:

1. **Ingestion (`src/ingestion.py`)**: Stores every raw payload immutably in `raw_orders`, `raw_tracking_events`, and `raw_invoices` using deterministic SHA-256 `idempotency_key` constraints before validation.
2. **Normalization (`src/normalization.py`)**: Converts mixed date formats (ISO-8601, `DD/MM/YYYY`, `MM-DD-YYYY`, Unix epochs) to UTC ISO-8601 strings, mixed currencies/symbols to `Decimal` USD amounts using `ROUND_HALF_UP`, and status/tier/billing enums to canonical values.
3. **Validation & Quarantine (`src/validation.py`)**: Never silently discards or crashes on bad data. Invalid records, missing carrier codes, exact duplicate ERP rows, conflicting duplicate `order_id` rows, and duplicate webhooks are persisted in `quarantine` with their exact original JSON payload and failure reason.
4. **Reconciliation (`src/reconciliation.py`)**: Raises the 4 mandatory exception categories (`SLA_BREACH`, `BILLING_OVERCHARGE`, `STALLED_SHIPMENT`, `ORPHAN_OR_CONFLICT`) with deterministic IDs, source record IDs, and plain-English explanations.
5. **Financial Intelligence (`src/finance.py`)**: Aggregates all KPIs dynamically from SQLite using `Decimal` with strict anti-double-counting rules, derives carrier attribution exclusively from ERP `orders`, and ranks the top 3 fixes.
6. **Diagnosis & Grounding (`src/diagnosis.py`)**: Builds deterministic plain-English root causes for the top 3 exceptions plus 2 ready-to-send emails (carrier dispute notice and customer update). `verify_text_against_db()` confirms every order ID, invoice number, and dollar figure matches SQLite.
7. **Presentation (`app.py`, `ui/views.py`)**: Thin Streamlit UI with Plotly charts, filters, side-by-side source inspection, and read-only quarantine logs.

## 2. Key Architectural Decisions (ADRs)

### ADR-001: ERP Order as Single Source of Truth for Carrier Attribution
- **Decision**: Only `orders` stores `carrier_code`. `tracking_events` and `invoices` reference `order_id` and derive carrier attribution via SQL `LEFT JOIN orders` during reconciliation and reporting.
- **Why**: Prevents contradictory carrier codes across three disconnected systems and accurately represents orphan records as `UNKNOWN`.
- **Trade-off**: ERP rows with missing `carrier_code` are quarantined; downstream tracking/invoice rows pointing to them are flagged as `ORPHAN_OR_CONFLICT` with a traceable note citing the quarantine record.

### ADR-002: `Decimal` Stored as `TEXT` in SQLite
- **Decision**: All monetary columns (`contracted_charge_usd`, `fx_rate_to_usd`, `billed_amount_usd`, `financial_impact_usd`) are stored as SQLite `TEXT` strings and hydrated into `decimal.Decimal` in Python.
- **Why**: SQLite `REAL` uses binary IEEE-754 floating point, which can drift on currency sums and tolerance boundary checks (e.g., exactly 2.00%).

### ADR-003: Anti-Double-Counting Financial Buckets
- **Decision**: Financial reporting separates four disjoint buckets:
  - `recoverable_overcharges_usd`: deduplicated per unique `invoice_id` (capped at `billed_amount_usd`).
  - `potential_sla_penalties_usd`: deduplicated per unique `order_id`.
  - `customer_refund_claims_usd`: separate ledger total for `CUSTOMER_REFUND_CLAIM` records.
  - `orphan_invoice_exposure_usd`: unmatched carrier invoices pending manual review.
  - `gross_exposure_usd` = exact sum of those four disjoint buckets.
- **Why**: A stalled shipment that is also an SLA breach, or a single invoice that is both duplicate and overcharged, must never inflate total exposure.

### ADR-004: Content-Addressed Idempotency & Duplicate ERP Policy
- **Decision**:
  - Exact duplicate payload (`idempotency_key` collision): increments `duplicate_count` on the raw audit table and logs a `quarantine` row (`duplicate_erp_exact` / `duplicate_tracking_webhook_exact` / `duplicate_invoice_payload_exact`).
  - Conflicting duplicate ERP row (same `order_id`, different payload hash): preserves the first valid row as canonical in `orders` and quarantines the conflicting row with `duplicate_erp_order_id_conflict` and its original JSON payload.

### ADR-005: Event-Time Ordering for Stalled & SLA Logic
- **Decision**: Tracking events are ordered by `event_timestamp` (UTC), not `ingested_at`. Out-of-order arrivals are flagged via `is_out_of_order = 1`.

### ADR-006: Deterministic Evaluation Timestamp (`as_of`)
- **Decision**: `ReconciliationConfig.as_of` defaults to `2026-12-30T12:00:00Z` instead of `datetime.now()`.
- **Why**: Guarantees 100% reproducible stalled-shipment and undelivered-SLA results across runs and automated tests.

## 3. Synthetic Assumptions (NOT Contractual / NOT AntBox-Provided)

Every parameter below lives in `src/config.py` (`ReconciliationConfig`) and is configurable without modifying business logic:

| Parameter | Synthetic Default | Disclaimer |
|---|---|---|
| FX rates to USD | `USD=1.0000`, `EUR=1.0850`, `GBP=1.2650`, `INR=0.0120`, `CAD=0.7350` | Fixed synthetic assumption; not live market or contracted FX. |
| Billing overcharge tolerance | `2%` (`Decimal("0.02")`) | Synthetic assumption; invoices above `contracted * 1.02` trigger `RATE_OVERCHARGE`. |
| Enterprise SLA penalty | `5%` base + `5%` per 24h late (cap `30%`) | Synthetic assumption; not an actual AntBox or SwiftShip contract rate. |
| Standard SLA penalty | `2%` base + `2%` per 24h late (cap `15%`) | Synthetic assumption; not an actual AntBox or SwiftShip contract rate. |
| Stalled threshold | `48 hours` | Based on the assignment rule for stalled in-transit shipments. |

## 4. Interview Debugging Guide

To trace a broken record live:
1. Check `quarantine` by `source_record_id` or `order_id` to see the exact `failure_reason` and immutable `raw_payload`.
2. Check `raw_orders` / `raw_tracking_events` / `raw_invoices` for `duplicate_count` and original `source_timestamp`.
3. Inspect normalized `orders`, `tracking_events` (ordered by `event_timestamp`), and `invoices` (`billed_amount_raw`, `fx_rate_to_usd`, `billed_amount_usd`).
4. Read `exceptions.rule_id`, `source_record_ids`, and `explanation`.
```

### `app.py`

```python
"""Thin Streamlit entrypoint for the SwiftShip Recon dashboard.

All business logic, ingestion, reconciliation, and financial calculations live
in ``src/``. This entrypoint only ensures the local SQLite database is built
and delegates rendering to ``ui/views.py``.
"""

from __future__ import annotations

import streamlit as st

from src.config import ReconciliationConfig
from src.pipeline import run_full_pipeline
from ui.views import (
    render_charts_and_top_fixes,
    render_diagnosis_and_emails,
    render_exception_explorer,
    render_kpi_header,
    render_quarantine_view,
)


def main() -> None:
    st.set_page_config(
        page_title="SwiftShip Recon",
        page_icon="📦",
        layout="wide",
    )
    st.title("SwiftShip Recon — Logistics Reconciliation & Financial Intelligence")

    config = ReconciliationConfig()
    if not config.db_path.exists():
        with st.spinner("Initializing deterministic dataset and SQLite database..."):
            run_full_pipeline(config, regenerate_data=True)

    render_kpi_header(config.db_path)
    st.divider()

    tab_overview, tab_explorer, tab_diagnosis, tab_quarantine = st.tabs(
        ["Overview & Top 3 Fixes", "Exception Explorer", "Diagnosis & Emails", "Quarantine"]
    )
    with tab_overview:
        render_charts_and_top_fixes(config.db_path)
    with tab_explorer:
        render_exception_explorer(config.db_path)
    with tab_diagnosis:
        render_diagnosis_and_emails(config.db_path)
    with tab_quarantine:
        render_quarantine_view(config.db_path)


if __name__ == "__main__":
    main()
```

### `ui/__init__.py`

```python
"""UI package for the SwiftShip Recon Streamlit dashboard."""
```

### `ui/views.py`

```python
"""Modular Streamlit views for SwiftShip Recon.

All numbers, charts, and tables are derived dynamically from SQLite via
``src.finance`` and ``src.diagnosis``. No KPIs are hardcoded.
"""

from __future__ import annotations

from decimal import Decimal
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

from src.diagnosis import (
    generate_customer_and_carrier_emails,
    generate_top_3_root_causes,
    verify_text_against_db,
)
from src.finance import (
    breakdown_by_carrier,
    breakdown_by_exception_type,
    compute_financial_summary,
    get_side_by_side_evidence,
    load_exceptions_dataframe,
    load_quarantine_dataframe,
    rank_top_fixes,
)


def render_kpi_header(db_path: Path) -> None:
    """Render dynamic top-level KPIs and separated exposure buckets."""
    summary = compute_financial_summary(db_path)

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Gross Exposure (Disjoint USD)", f"${summary.gross_exposure_usd:,.2f}")
    c2.metric(
        "SLA Breach Rate",
        f"{summary.sla_breach_rate_pct:.2f}%",
        help=f"{summary.sla_breach_orders} of {summary.active_non_cancelled_orders} non-cancelled orders",
    )
    c3.metric(
        "Overcharges Found",
        f"${summary.recoverable_overcharges_usd:,.2f}",
        help=f"{summary.overcharge_count} billing exception records (deduplicated per invoice)",
    )
    c4.metric("Quarantined Records", str(summary.total_quarantined))

    st.caption(
        "Exposure buckets are disjoint (no double-counting) and use **synthetic assumptions** "
        "for FX rates, 2% billing tolerance, and SLA penalties (not contractual rates)."
    )
    b1, b2, b3, b4 = st.columns(4)
    b1.metric("Recoverable Overcharges", f"${summary.recoverable_overcharges_usd:,.2f}")
    b2.metric("Potential SLA Penalties", f"${summary.potential_sla_penalties_usd:,.2f}")
    b3.metric("Customer Refund Claims", f"${summary.customer_refund_claims_usd:,.2f}")
    b4.metric("Orphan Invoice Exposure", f"${summary.orphan_invoice_exposure_usd:,.2f}")


def render_charts_and_top_fixes(db_path: Path) -> None:
    """Render Plotly breakdowns by exception type and carrier + Top 3 ranked fixes."""
    left, right = st.columns(2)

    by_type = breakdown_by_exception_type(db_path)
    with left:
        st.subheader("Dollar Impact by Exception Type")
        if by_type.empty:
            st.info("No exceptions found.")
        else:
            fig_type = px.bar(
                by_type,
                x="category",
                y="impact_float",
                text="impact_usd",
                color="category",
                labels={"category": "Exception Type", "impact_float": "USD Impact"},
            )
            fig_type.update_layout(showlegend=False, margin=dict(t=20, b=20))
            st.plotly_chart(fig_type, use_container_width=True)

    by_carrier = breakdown_by_carrier(db_path)
    with right:
        st.subheader("Dollar Impact by Carrier (from ERP)")
        if by_carrier.empty:
            st.info("No exceptions found.")
        else:
            fig_carrier = px.bar(
                by_carrier,
                x="carrier_code",
                y="impact_float",
                text="impact_usd",
                color="carrier_code",
                labels={"carrier_code": "Carrier (ERP)", "impact_float": "USD Impact"},
            )
            fig_carrier.update_layout(showlegend=False, margin=dict(t=20, b=20))
            st.plotly_chart(fig_carrier, use_container_width=True)

    st.subheader("Top 3 Fixes Ranked by Dollar Value")
    top_fixes = rank_top_fixes(db_path, top_n=3)
    fix_cols = st.columns(3)
    for idx, (col, fix) in enumerate(zip(fix_cols, top_fixes), start=1):
        with col:
            st.markdown(f"**#{idx} — {fix['fix_title']}**")
            st.metric("Estimated Value (USD)", f"${fix['estimated_value_usd']:,.2f}")
            st.caption(f"Affected records: {fix['record_count']} — {fix['description']}")


def render_exception_explorer(db_path: Path) -> None:
    """Filterable exceptions table with side-by-side ERP/tracking/invoice view."""
    st.subheader("Exception Explorer")
    df = load_exceptions_dataframe(db_path)
    if df.empty:
        st.info("No exceptions to display.")
        return

    f1, f2, f3 = st.columns(3)
    carriers = sorted(df["carrier_code"].unique().tolist())
    tiers = sorted(df["customer_tier"].unique().tolist())
    categories = sorted(df["category"].unique().tolist())

    sel_carriers = f1.multiselect("Carrier (ERP)", carriers, default=carriers)
    sel_tiers = f2.multiselect("Customer Tier", tiers, default=tiers)
    sel_cats = f3.multiselect("Exception Type", categories, default=categories)

    filtered = df[
        df["carrier_code"].isin(sel_carriers)
        & df["customer_tier"].isin(sel_tiers)
        & df["category"].isin(sel_cats)
    ].copy()

    st.write(f"Showing **{len(filtered)}** of **{len(df)}** exceptions.")
    if filtered.empty:
        st.warning("No exceptions match the selected filters.")
        return

    display_df = filtered[
        [
            "exception_id",
            "category",
            "subcategory",
            "severity",
            "order_id",
            "carrier_code",
            "customer_tier",
            "financial_impact_usd",
            "rule_id",
        ]
    ].copy()
    display_df["financial_impact_usd"] = display_df["financial_impact_usd"].apply(
        lambda v: f"${Decimal(str(v)):,.2f}"
    )
    st.dataframe(display_df, use_container_width=True, hide_index=True)

    st.markdown("#### Side-by-Side Source Record Inspection")
    labels = {
        row["exception_id"]: (
            f"{row['exception_id']} | {row['category']} | {row['order_id'] or 'NO_ORDER'} "
            f"| ${row['financial_impact_usd']:,.2f}"
        )
        for _, row in filtered.iterrows()
    }
    selected_id = st.selectbox(
        "Select an exception to inspect ERP, tracking, and billing records side by side",
        options=list(labels.keys()),
        format_func=lambda k: labels[k],
    )
    selected_row = filtered[filtered["exception_id"] == selected_id].iloc[0]
    st.info(
        f"**Rule `{selected_row['rule_id']}`:** {selected_row['explanation']}\n\n"
        f"**Source Record IDs:** `{', '.join(selected_row['source_record_ids'])}`"
    )

    evidence = get_side_by_side_evidence(
        db_path,
        order_id=selected_row["order_id"],
        invoice_id=selected_row["invoice_id"],
    )

    col_erp, col_trk, col_inv = st.columns(3)
    with col_erp:
        st.markdown("**ERP Order (Authoritative)**")
        if evidence["order"]:
            st.json(evidence["order"])
        else:
            st.warning("No matching normalized ERP order.")
        if evidence["quarantine_matches"]:
            st.error("Quarantined ERP/Source Matches:")
            st.json(evidence["quarantine_matches"])

    with col_trk:
        st.markdown("**Tracking Events (Ordered by Event Time)**")
        if evidence["tracking_events"]:
            st.dataframe(
                pd.DataFrame(evidence["tracking_events"])[
                    ["event_id", "event_status", "event_timestamp", "location", "is_out_of_order"]
                ],
                use_container_width=True,
                hide_index=True,
            )
        else:
            st.caption("No tracking events linked to this order.")

    with col_inv:
        st.markdown("**Billing Ledger Records**")
        if evidence["invoices"]:
            st.dataframe(
                pd.DataFrame(evidence["invoices"])[
                    [
                        "invoice_number",
                        "record_type",
                        "billed_amount_raw",
                        "currency",
                        "billed_amount_usd",
                        "invoice_status",
                    ]
                ],
                use_container_width=True,
                hide_index=True,
            )
        else:
            st.caption("No billing records linked to this order.")


def render_diagnosis_and_emails(db_path: Path) -> None:
    """Render Part C root causes, 2 ready-to-send emails, and grounding check."""
    st.subheader("Top 3 Root-Cause Diagnoses (Grounded in SQLite)")
    causes = generate_top_3_root_causes(db_path)
    for idx, cause in enumerate(causes, start=1):
        check = verify_text_against_db(db_path, cause["narrative"])
        badge = "VERIFIED" if check.is_grounded else "MISMATCH"
        with st.expander(
            f"#{idx} — {cause['order_id']} ({cause['category']} / ${Decimal(cause['impact_usd']):,.2f}) — [{badge}]",
            expanded=(idx == 1),
        ):
            st.write(cause["narrative"])
            st.caption(
                f"Grounding check: orders={len(check.checked_order_ids)}, "
                f"invoices={len(check.checked_invoice_numbers)}, "
                f"amounts={len(check.checked_amounts)}, grounded={check.is_grounded}"
            )

    st.subheader("Ready-to-Send Emails (No LLM — Code Grounded)")
    emails = generate_customer_and_carrier_emails(db_path)
    c1, c2 = st.columns(2)
    with c1:
        st.markdown("**Carrier Dispute Notice**")
        chk1 = verify_text_against_db(db_path, emails["carrier_dispute_email"])
        st.caption(f"Database grounding verified: `{chk1.is_grounded}`")
        st.text_area("Carrier email", emails["carrier_dispute_email"], height=300, key="carrier_email")
    with c2:
        st.markdown("**Customer Update**")
        chk2 = verify_text_against_db(db_path, emails["customer_update_email"])
        st.caption(f"Database grounding verified: `{chk2.is_grounded}`")
        st.text_area("Customer email", emails["customer_update_email"], height=300, key="customer_email")


def render_quarantine_view(db_path: Path) -> None:
    """Read-only view of quarantined payloads and exact failure reasons."""
    st.subheader("Quarantine Audit Log (Read-Only)")
    qdf = load_quarantine_dataframe(db_path)
    if qdf.empty:
        st.success("No quarantined records.")
        return
    st.write(f"Total quarantined records preserved with original payloads: **{len(qdf)}**")
    st.dataframe(qdf, use_container_width=True, hide_index=True)
```

### `src/__init__.py`

```python
"""SwiftShip Recon — logistics reconciliation and financial intelligence."""
```

### `src/config.py`

```python
"""Configuration and explicitly documented synthetic assumptions.

All exchange rates, billing tolerance thresholds, and SLA penalty schedules
defined here are SYNTHETIC ASSUMPTIONS created for the SwiftShip Logistics
assignment scenario. They are NOT contractual rates and NOT AntBox-provided
figures. Every assumption is configurable via ``ReconciliationConfig``.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from typing import Mapping


PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DATA_DIR = PROJECT_ROOT / "data"
DEFAULT_SYNTHETIC_DIR = DEFAULT_DATA_DIR / "synthetic"
DEFAULT_DB_PATH = DEFAULT_DATA_DIR / "swiftship_recon.db"

DEFAULT_SEED = 42
DEFAULT_AS_OF = datetime(2026, 12, 30, 12, 0, 0, tzinfo=timezone.utc)


@dataclass(frozen=True)
class SlaPenaltyRule:
    """Synthetic SLA penalty parameters for a single customer tier.

    Formula (synthetic assumption):
        penalty_pct = min(base_pct + ceil(hours_late / 24) * per_24h_pct, cap_pct)
        penalty_usd = round_half_up(contracted_charge_usd * penalty_pct, 2)
    """

    base_pct: Decimal
    per_24h_pct: Decimal
    cap_pct: Decimal


DEFAULT_FX_RATES_TO_USD: Mapping[str, Decimal] = {
    "USD": Decimal("1.0000"),
    "EUR": Decimal("1.0850"),
    "GBP": Decimal("1.2650"),
    "INR": Decimal("0.0120"),
    "CAD": Decimal("0.7350"),
}

DEFAULT_SLA_PENALTY_SCHEDULE: Mapping[str, SlaPenaltyRule] = {
    "Enterprise": SlaPenaltyRule(
        base_pct=Decimal("0.05"),
        per_24h_pct=Decimal("0.05"),
        cap_pct=Decimal("0.30"),
    ),
    "Standard": SlaPenaltyRule(
        base_pct=Decimal("0.02"),
        per_24h_pct=Decimal("0.02"),
        cap_pct=Decimal("0.15"),
    ),
}

DEFAULT_CARRIERS: tuple[str, ...] = (
    "APEX_FREIGHT",
    "NORTHSTAR_LOG",
    "BLUEWAY_EXPRESS",
    "CARGOLINK_GLOBAL",
)


@dataclass(frozen=True)
class ReconciliationConfig:
    """Immutable configuration controlling ingestion and reconciliation."""

    db_path: Path = DEFAULT_DB_PATH
    synthetic_dir: Path = DEFAULT_SYNTHETIC_DIR
    seed: int = DEFAULT_SEED
    as_of: datetime = DEFAULT_AS_OF
    overcharge_tolerance_pct: Decimal = Decimal("0.02")
    stalled_threshold_hours: int = 48
    fx_rates_to_usd: Mapping[str, Decimal] = field(
        default_factory=lambda: dict(DEFAULT_FX_RATES_TO_USD)
    )
    sla_penalty_schedule: Mapping[str, SlaPenaltyRule] = field(
        default_factory=lambda: dict(DEFAULT_SLA_PENALTY_SCHEDULE)
    )
    allowed_carriers: tuple[str, ...] = DEFAULT_CARRIERS

    def __post_init__(self) -> None:
        if self.overcharge_tolerance_pct < Decimal("0"):
            raise ValueError("overcharge_tolerance_pct must be non-negative.")
        if self.stalled_threshold_hours <= 0:
            raise ValueError("stalled_threshold_hours must be positive.")
        if self.as_of.tzinfo is None:
            raise ValueError("as_of must be timezone-aware (UTC).")
```

### `src/models.py`

```python
"""Domain models and enums for SwiftShip Recon.

Carrier attribution is intentionally stored ONLY on ``NormalizedOrder``
(ERP is the authoritative source of truth). Tracking events and billing
records link via ``order_id`` and derive carrier info through joins.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from enum import Enum


class CustomerTier(str, Enum):
    ENTERPRISE = "Enterprise"
    STANDARD = "Standard"


class ShipmentStatus(str, Enum):
    CREATED = "Created"
    PICKED_UP = "PickedUp"
    IN_TRANSIT = "InTransit"
    DELAYED = "Delayed"
    OUT_FOR_DELIVERY = "OutForDelivery"
    DELIVERED = "Delivered"
    CANCELLED = "Cancelled"


class BillingRecordType(str, Enum):
    CARRIER_CHARGE = "CARRIER_CHARGE"
    CUSTOMER_REFUND_CLAIM = "CUSTOMER_REFUND_CLAIM"


class ExceptionCategory(str, Enum):
    SLA_BREACH = "SLA_BREACH"
    BILLING_OVERCHARGE = "BILLING_OVERCHARGE"
    STALLED_SHIPMENT = "STALLED_SHIPMENT"
    ORPHAN_OR_CONFLICT = "ORPHAN_OR_CONFLICT"


class Severity(str, Enum):
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"


ACTIVE_TRANSIT_STATUSES: frozenset[str] = frozenset(
    {
        ShipmentStatus.PICKED_UP.value,
        ShipmentStatus.IN_TRANSIT.value,
        ShipmentStatus.DELAYED.value,
        ShipmentStatus.OUT_FOR_DELIVERY.value,
    }
)


@dataclass(frozen=True)
class NormalizedOrder:
    order_id: str
    source_record_id: str
    customer_id: str
    customer_tier: CustomerTier
    carrier_code: str
    origin: str
    destination: str
    order_status: ShipmentStatus
    promised_delivery_at: str  # UTC ISO-8601
    contracted_charge_usd: Decimal
    created_at: str  # UTC ISO-8601


@dataclass(frozen=True)
class NormalizedTrackingEvent:
    event_id: str
    source_record_id: str
    order_id: str | None
    event_status: ShipmentStatus
    event_timestamp: str  # UTC ISO-8601
    location: str
    ingested_at: str  # UTC ISO-8601
    is_out_of_order: bool = False


@dataclass(frozen=True)
class NormalizedInvoice:
    invoice_id: str
    source_record_id: str
    order_id: str | None
    invoice_number: str
    record_type: BillingRecordType
    billed_amount_raw: str
    currency: str
    fx_rate_to_usd: Decimal
    billed_amount_usd: Decimal
    issued_at: str  # UTC ISO-8601
    invoice_status: str


@dataclass(frozen=True)
class QuarantineRecord:
    quarantine_id: str
    run_id: str
    source_table: str
    source_record_id: str | None
    raw_payload: str  # exact JSON payload
    failure_reason: str
    quarantined_at: str  # UTC ISO-8601


@dataclass(frozen=True)
class ReconciliationException:
    exception_id: str
    run_id: str
    category: ExceptionCategory
    subcategory: str
    severity: Severity
    order_id: str | None
    invoice_id: str | None
    source_record_ids: tuple[str, ...]
    financial_impact_usd: Decimal
    rule_id: str
    explanation: str
    detected_at: str  # UTC ISO-8601
    metadata: dict[str, str] = field(default_factory=dict)
```

### `src/db.py`

```python
"""SQLite schema management and connection helpers.

All monetary values are persisted as ``TEXT`` decimal strings rather than
SQLite ``REAL`` (IEEE-754 floating point) to preserve exact Decimal arithmetic.
``orders.carrier_code`` is the single authoritative carrier column; tracking
events and billing records do not duplicate carrier data.
"""

from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator


SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS ingestion_runs (
    run_id TEXT PRIMARY KEY,
    started_at TEXT NOT NULL,
    completed_at TEXT,
    seed INTEGER NOT NULL,
    status TEXT NOT NULL,
    orders_raw INTEGER NOT NULL DEFAULT 0,
    orders_normalized INTEGER NOT NULL DEFAULT 0,
    events_raw INTEGER NOT NULL DEFAULT 0,
    events_normalized INTEGER NOT NULL DEFAULT 0,
    invoices_raw INTEGER NOT NULL DEFAULT 0,
    invoices_normalized INTEGER NOT NULL DEFAULT 0,
    quarantined_count INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS raw_orders (
    raw_id TEXT PRIMARY KEY,
    run_id TEXT NOT NULL,
    source_record_id TEXT,
    idempotency_key TEXT NOT NULL UNIQUE,
    raw_payload TEXT NOT NULL,
    source_timestamp TEXT,
    ingested_at TEXT NOT NULL,
    duplicate_count INTEGER NOT NULL DEFAULT 0,
    FOREIGN KEY (run_id) REFERENCES ingestion_runs (run_id)
);

CREATE TABLE IF NOT EXISTS raw_tracking_events (
    raw_id TEXT PRIMARY KEY,
    run_id TEXT NOT NULL,
    source_record_id TEXT,
    idempotency_key TEXT NOT NULL UNIQUE,
    raw_payload TEXT NOT NULL,
    source_timestamp TEXT,
    ingested_at TEXT NOT NULL,
    duplicate_count INTEGER NOT NULL DEFAULT 0,
    FOREIGN KEY (run_id) REFERENCES ingestion_runs (run_id)
);

CREATE TABLE IF NOT EXISTS raw_invoices (
    raw_id TEXT PRIMARY KEY,
    run_id TEXT NOT NULL,
    source_record_id TEXT,
    idempotency_key TEXT NOT NULL UNIQUE,
    raw_payload TEXT NOT NULL,
    source_timestamp TEXT,
    ingested_at TEXT NOT NULL,
    duplicate_count INTEGER NOT NULL DEFAULT 0,
    FOREIGN KEY (run_id) REFERENCES ingestion_runs (run_id)
);

CREATE TABLE IF NOT EXISTS quarantine (
    quarantine_id TEXT PRIMARY KEY,
    run_id TEXT NOT NULL,
    source_table TEXT NOT NULL,
    source_record_id TEXT,
    raw_payload TEXT NOT NULL,
    failure_reason TEXT NOT NULL,
    quarantined_at TEXT NOT NULL,
    FOREIGN KEY (run_id) REFERENCES ingestion_runs (run_id)
);

CREATE TABLE IF NOT EXISTS orders (
    order_id TEXT PRIMARY KEY,
    source_record_id TEXT NOT NULL,
    customer_id TEXT NOT NULL,
    customer_tier TEXT NOT NULL,
    carrier_code TEXT NOT NULL,
    origin TEXT NOT NULL,
    destination TEXT NOT NULL,
    order_status TEXT NOT NULL,
    promised_delivery_at TEXT NOT NULL,
    contracted_charge_usd TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS tracking_events (
    event_id TEXT PRIMARY KEY,
    source_record_id TEXT NOT NULL,
    order_id TEXT,
    event_status TEXT NOT NULL,
    event_timestamp TEXT NOT NULL,
    location TEXT NOT NULL,
    ingested_at TEXT NOT NULL,
    is_out_of_order INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS invoices (
    invoice_id TEXT PRIMARY KEY,
    source_record_id TEXT NOT NULL,
    order_id TEXT,
    invoice_number TEXT NOT NULL,
    record_type TEXT NOT NULL,
    billed_amount_raw TEXT NOT NULL,
    currency TEXT NOT NULL,
    fx_rate_to_usd TEXT NOT NULL,
    billed_amount_usd TEXT NOT NULL,
    issued_at TEXT NOT NULL,
    invoice_status TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS exceptions (
    exception_id TEXT PRIMARY KEY,
    run_id TEXT NOT NULL,
    category TEXT NOT NULL,
    subcategory TEXT NOT NULL,
    severity TEXT NOT NULL,
    order_id TEXT,
    invoice_id TEXT,
    source_record_ids TEXT NOT NULL,
    financial_impact_usd TEXT NOT NULL,
    rule_id TEXT NOT NULL,
    explanation TEXT NOT NULL,
    metadata_json TEXT NOT NULL,
    detected_at TEXT NOT NULL,
    UNIQUE (category, subcategory, order_id, invoice_id, source_record_ids),
    FOREIGN KEY (run_id) REFERENCES ingestion_runs (run_id)
);

CREATE INDEX IF NOT EXISTS idx_tracking_order_id ON tracking_events (order_id);
CREATE INDEX IF NOT EXISTS idx_invoices_order_id ON invoices (order_id);
CREATE INDEX IF NOT EXISTS idx_exceptions_category ON exceptions (category);
CREATE INDEX IF NOT EXISTS idx_exceptions_order_id ON exceptions (order_id);
CREATE INDEX IF NOT EXISTS idx_quarantine_source ON quarantine (source_table);
"""


@contextmanager
def get_connection(db_path: Path) -> Iterator[sqlite3.Connection]:
    """Yield a SQLite connection configured with Row factory and foreign keys."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db(db_path: Path) -> None:
    """Create all tables and indexes if they do not already exist."""
    with get_connection(db_path) as conn:
        conn.executescript(SCHEMA_SQL)
```

### `src/normalization.py`

```python
"""Normalization utilities for dates, currencies, statuses, and IDs.

Every monetary calculation uses ``decimal.Decimal`` with explicit
``ROUND_HALF_UP`` quantization to 2 decimal places for USD amounts.
"""

from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from typing import Any, Mapping

from src.models import BillingRecordType, CustomerTier, ShipmentStatus


TWO_PLACES = Decimal("0.01")

CURRENCY_SYMBOL_MAP: dict[str, str] = {
    "$": "USD",
    "US$": "USD",
    "USD": "USD",
    "€": "EUR",
    "EUR": "EUR",
    "£": "GBP",
    "GBP": "GBP",
    "₹": "INR",
    "RS": "INR",
    "INR": "INR",
    "CA$": "CAD",
    "CAD": "CAD",
}

DATE_FORMATS: tuple[str, ...] = (
    "%Y-%m-%dT%H:%M:%SZ",
    "%Y-%m-%dT%H:%M:%S%z",
    "%Y-%m-%d %H:%M:%S",
    "%Y-%m-%d %H:%M",
    "%Y-%m-%d",
    "%d/%m/%Y %H:%M:%S",
    "%d/%m/%Y %H:%M",
    "%d/%m/%Y",
    "%m-%d-%Y %H:%M",
    "%m-%d-%Y",
    "%d-%b-%Y %H:%M",
)

STATUS_MAP: dict[str, ShipmentStatus] = {
    "created": ShipmentStatus.CREATED,
    "order_created": ShipmentStatus.CREATED,
    "pickedup": ShipmentStatus.PICKED_UP,
    "picked_up": ShipmentStatus.PICKED_UP,
    "picked up": ShipmentStatus.PICKED_UP,
    "intransit": ShipmentStatus.IN_TRANSIT,
    "in_transit": ShipmentStatus.IN_TRANSIT,
    "in transit": ShipmentStatus.IN_TRANSIT,
    "delayed": ShipmentStatus.DELAYED,
    "outfordelivery": ShipmentStatus.OUT_FOR_DELIVERY,
    "out_for_delivery": ShipmentStatus.OUT_FOR_DELIVERY,
    "out for delivery": ShipmentStatus.OUT_FOR_DELIVERY,
    "delivered": ShipmentStatus.DELIVERED,
    "cancelled": ShipmentStatus.CANCELLED,
    "canceled": ShipmentStatus.CANCELLED,
}

TIER_MAP: dict[str, CustomerTier] = {
    "enterprise": CustomerTier.ENTERPRISE,
    "ent": CustomerTier.ENTERPRISE,
    "standard": CustomerTier.STANDARD,
    "std": CustomerTier.STANDARD,
}

BILLING_TYPE_MAP: dict[str, BillingRecordType] = {
    "carrier_charge": BillingRecordType.CARRIER_CHARGE,
    "charge": BillingRecordType.CARRIER_CHARGE,
    "invoice": BillingRecordType.CARRIER_CHARGE,
    "customer_refund_claim": BillingRecordType.CUSTOMER_REFUND_CLAIM,
    "refund_claim": BillingRecordType.CUSTOMER_REFUND_CLAIM,
    "refund": BillingRecordType.CUSTOMER_REFUND_CLAIM,
}

AMOUNT_PATTERN = re.compile(
    r"^\s*(?P<prefix>US\$|CA\$|RS\.?|[A-Z]{3}|[$€£₹])?\s*"
    r"(?P<number>-?\d{1,3}(?:,\d{3})*(?:\.\d+)?|-?\d+(?:\.\d+)?)\s*"
    r"(?P<suffix>[A-Z]{3})?\s*$",
    re.IGNORECASE,
)


def round_usd(value: Decimal) -> Decimal:
    """Quantize a Decimal amount to exact USD cents using ROUND_HALF_UP."""
    return value.quantize(TWO_PLACES, rounding=ROUND_HALF_UP)


def canonical_json(payload: Mapping[str, Any]) -> str:
    """Serialize a dict deterministically for hashing and audit logs."""
    return json.dumps(payload, sort_keys=True, separators=(",", ":"), default=str)


def compute_idempotency_key(source_table: str, payload: Mapping[str, Any]) -> str:
    """Compute a deterministic SHA-256 idempotency key for a raw record."""
    digest = hashlib.sha256(
        f"{source_table}|{canonical_json(payload)}".encode("utf-8")
    ).hexdigest()
    return digest


def compute_deterministic_id(prefix: str, *parts: str | None) -> str:
    """Compute a stable short hash ID from logical identity fields."""
    joined = "|".join("" if p is None else str(p) for p in parts)
    digest = hashlib.sha256(joined.encode("utf-8")).hexdigest()[:16]
    return f"{prefix}_{digest}"


def parse_timestamp_utc(value: Any) -> str:
    """Parse mixed date/timestamp formats into canonical UTC ISO-8601 string."""
    if value is None:
        raise ValueError("Missing timestamp value.")

    if isinstance(value, (int, float)) and not isinstance(value, bool):
        dt = datetime.fromtimestamp(float(value), tz=timezone.utc)
        return dt.strftime("%Y-%m-%dT%H:%M:%SZ")

    raw = str(value).strip()
    if not raw:
        raise ValueError("Blank timestamp value.")

    # Handle stringified Unix epoch timestamps
    if re.fullmatch(r"\d{10}(?:\.\d+)?", raw):
        dt = datetime.fromtimestamp(float(raw), tz=timezone.utc)
        return dt.strftime("%Y-%m-%dT%H:%M:%SZ")

    # Try Python ISO parser first (supports fractional seconds & offsets)
    iso_candidate = raw[:-1] + "+00:00" if raw.endswith("Z") else raw
    try:
        dt = datetime.fromisoformat(iso_candidate)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        else:
            dt = dt.astimezone(timezone.utc)
        return dt.strftime("%Y-%m-%dT%H:%M:%SZ")
    except ValueError:
        pass

    for fmt in DATE_FORMATS:
        try:
            dt = datetime.strptime(raw, fmt)
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
            else:
                dt = dt.astimezone(timezone.utc)
            return dt.strftime("%Y-%m-%dT%H:%M:%SZ")
        except ValueError:
            continue

    raise ValueError(f"Unparseable timestamp format: '{raw}'")


def iso_to_datetime(iso_str: str) -> datetime:
    """Convert canonical UTC ISO-8601 string to timezone-aware datetime."""
    candidate = iso_str[:-1] + "+00:00" if iso_str.endswith("Z") else iso_str
    dt = datetime.fromisoformat(candidate)
    return dt.replace(tzinfo=timezone.utc) if dt.tzinfo is None else dt.astimezone(timezone.utc)


def parse_currency_amount(
    raw_amount: Any,
    explicit_currency: Any | None,
    fx_rates_to_usd: Mapping[str, Decimal],
) -> tuple[str, str, Decimal, Decimal]:
    """Parse mixed currency amount strings and convert to USD via Decimal.

    Returns ``(billed_amount_raw, currency_code, fx_rate_to_usd, amount_usd)``.
    """
    if raw_amount is None or str(raw_amount).strip() == "":
        raise ValueError("Missing monetary amount.")

    raw_text = str(raw_amount).strip()
    match = AMOUNT_PATTERN.match(raw_text)
    if not match:
        raise ValueError(f"Unparseable monetary amount: '{raw_text}'")

    number_str = match.group("number").replace(",", "")
    try:
        amount_decimal = Decimal(number_str)
    except InvalidOperation as exc:
        raise ValueError(f"Invalid decimal number: '{number_str}'") from exc

    token_prefix = match.group("prefix")
    token_suffix = match.group("suffix")

    currency_token: str | None = None
    if explicit_currency is not None and str(explicit_currency).strip():
        currency_token = str(explicit_currency).strip().upper().rstrip(".")
    elif token_prefix:
        currency_token = token_prefix.strip().upper().rstrip(".")
    elif token_suffix:
        currency_token = token_suffix.strip().upper().rstrip(".")
    else:
        raise ValueError(f"Missing currency for amount: '{raw_text}'")

    normalized_currency = CURRENCY_SYMBOL_MAP.get(currency_token, currency_token)
    if normalized_currency not in fx_rates_to_usd:
        raise ValueError(f"Unsupported currency code: '{normalized_currency}'")

    fx_rate = fx_rates_to_usd[normalized_currency]
    amount_usd = round_usd(amount_decimal * fx_rate)
    return raw_text, normalized_currency, fx_rate, amount_usd


def normalize_status(raw_status: Any) -> ShipmentStatus:
    """Normalize raw shipment status string to ``ShipmentStatus``."""
    if raw_status is None or str(raw_status).strip() == "":
        raise ValueError("Missing shipment status.")
    key = str(raw_status).strip().lower()
    if key not in STATUS_MAP:
        raise ValueError(f"Unknown shipment status: '{raw_status}'")
    return STATUS_MAP[key]


def normalize_tier(raw_tier: Any) -> CustomerTier:
    """Normalize raw customer tier string to ``CustomerTier``."""
    if raw_tier is None or str(raw_tier).strip() == "":
        raise ValueError("Missing customer tier.")
    key = str(raw_tier).strip().lower()
    if key not in TIER_MAP:
        raise ValueError(f"Unknown customer tier: '{raw_tier}'")
    return TIER_MAP[key]


def normalize_billing_record_type(raw_type: Any) -> BillingRecordType:
    """Normalize billing record type (carrier charge vs customer refund claim)."""
    if raw_type is None or str(raw_type).strip() == "":
        return BillingRecordType.CARRIER_CHARGE
    key = str(raw_type).strip().lower()
    if key not in BILLING_TYPE_MAP:
        raise ValueError(f"Unknown billing record_type: '{raw_type}'")
    return BILLING_TYPE_MAP[key]


def normalize_optional_id(value: Any) -> str | None:
    """Normalize an ID string, returning None if blank."""
    if value is None:
        return None
    cleaned = str(value).strip().upper()
    return cleaned if cleaned else None


def normalize_carrier_code(value: Any) -> str:
    """Normalize ERP carrier code; raises ValueError if missing or blank."""
    if value is None or str(value).strip() == "":
        raise ValueError("missing_carrier_code")
    return str(value).strip().upper()
```

### `src/validation.py`

```python
"""Validation rules converting raw payloads to normalized domain models.

Invalid records NEVER crash the pipeline and are NEVER silently discarded:
each validator returns either a normalized object or a descriptive failure
reason used to write a quarantine record with the original JSON payload.
"""

from __future__ import annotations

from decimal import Decimal
from typing import Any, Mapping

from src.config import ReconciliationConfig
from src.models import (
    NormalizedInvoice,
    NormalizedOrder,
    NormalizedTrackingEvent,
)
from src.normalization import (
    compute_deterministic_id,
    normalize_billing_record_type,
    normalize_carrier_code,
    normalize_optional_id,
    normalize_status,
    normalize_tier,
    parse_currency_amount,
    parse_timestamp_utc,
)


def validate_erp_order(
    raw: Mapping[str, Any],
    config: ReconciliationConfig,
) -> tuple[NormalizedOrder | None, str | None]:
    """Validate and normalize a single raw ERP order row."""
    source_record_id = normalize_optional_id(raw.get("source_record_id"))
    order_id = normalize_optional_id(raw.get("order_id"))
    if not order_id:
        return None, "missing_order_id"
    if not source_record_id:
        return None, "missing_source_record_id"

    try:
        carrier_code = normalize_carrier_code(raw.get("carrier_code"))
    except ValueError:
        return None, "missing_carrier_code"

    customer_id = normalize_optional_id(raw.get("customer_id"))
    if not customer_id:
        return None, "missing_customer_id"

    try:
        customer_tier = normalize_tier(raw.get("customer_tier"))
    except ValueError as exc:
        return None, f"invalid_customer_tier: {exc}"

    try:
        order_status = normalize_status(raw.get("order_status"))
    except ValueError as exc:
        return None, f"invalid_order_status: {exc}"

    try:
        promised_delivery_at = parse_timestamp_utc(raw.get("promised_delivery_at"))
    except ValueError as exc:
        return None, f"invalid_promised_delivery_at: {exc}"

    try:
        created_at = parse_timestamp_utc(raw.get("created_at"))
    except ValueError as exc:
        return None, f"invalid_created_at: {exc}"

    try:
        _, _, _, contracted_charge_usd = parse_currency_amount(
            raw.get("contracted_charge"),
            raw.get("currency", "USD"),
            config.fx_rates_to_usd,
        )
    except ValueError as exc:
        return None, f"invalid_contracted_charge: {exc}"

    if contracted_charge_usd < Decimal("0"):
        return None, f"negative_contracted_charge: {contracted_charge_usd}"

    origin = str(raw.get("origin") or "").strip()
    destination = str(raw.get("destination") or "").strip()
    if not origin or not destination:
        return None, "missing_origin_or_destination"

    return (
        NormalizedOrder(
            order_id=order_id,
            source_record_id=source_record_id,
            customer_id=customer_id,
            customer_tier=customer_tier,
            carrier_code=carrier_code,
            origin=origin,
            destination=destination,
            order_status=order_status,
            promised_delivery_at=promised_delivery_at,
            contracted_charge_usd=contracted_charge_usd,
            created_at=created_at,
        ),
        None,
    )


def validate_tracking_event(
    raw: Mapping[str, Any],
) -> tuple[NormalizedTrackingEvent | None, str | None]:
    """Validate and normalize a single raw carrier tracking webhook.

    Carrier code is NOT validated or stored here; ERP is the single source of
    truth for carrier attribution.
    """
    event_id = normalize_optional_id(raw.get("event_id"))
    if not event_id:
        return None, "missing_event_id"

    source_record_id = normalize_optional_id(raw.get("source_record_id")) or event_id
    order_id = normalize_optional_id(raw.get("order_id"))

    try:
        event_status = normalize_status(raw.get("event_status"))
    except ValueError as exc:
        return None, f"invalid_event_status: {exc}"

    try:
        event_timestamp = parse_timestamp_utc(raw.get("event_timestamp"))
    except ValueError as exc:
        return None, f"invalid_event_timestamp: {exc}"

    try:
        ingested_at = parse_timestamp_utc(raw.get("ingested_at"))
    except ValueError as exc:
        return None, f"invalid_ingested_at: {exc}"

    location = str(raw.get("location") or "").strip() or "UNKNOWN"

    return (
        NormalizedTrackingEvent(
            event_id=event_id,
            source_record_id=source_record_id,
            order_id=order_id,
            event_status=event_status,
            event_timestamp=event_timestamp,
            location=location,
            ingested_at=ingested_at,
            is_out_of_order=False,
        ),
        None,
    )


def validate_invoice(
    raw: Mapping[str, Any],
    config: ReconciliationConfig,
) -> tuple[NormalizedInvoice | None, str | None]:
    """Validate and normalize a single raw billing ledger record.

    Supports both ``CARRIER_CHARGE`` and ``CUSTOMER_REFUND_CLAIM``.
    """
    source_record_id = normalize_optional_id(raw.get("source_record_id"))
    if not source_record_id:
        return None, "missing_source_record_id"

    invoice_number = normalize_optional_id(raw.get("invoice_number"))
    if not invoice_number:
        return None, "missing_invoice_number"

    order_id = normalize_optional_id(raw.get("order_id"))

    try:
        record_type = normalize_billing_record_type(raw.get("record_type"))
    except ValueError as exc:
        return None, f"invalid_record_type: {exc}"

    try:
        raw_text, currency, fx_rate, amount_usd = parse_currency_amount(
            raw.get("billed_amount"),
            raw.get("currency"),
            config.fx_rates_to_usd,
        )
    except ValueError as exc:
        return None, f"invalid_billed_amount: {exc}"

    if amount_usd <= Decimal("0"):
        return None, f"non_positive_billed_amount: {amount_usd}"

    try:
        issued_at = parse_timestamp_utc(raw.get("issued_at"))
    except ValueError as exc:
        return None, f"invalid_issued_at: {exc}"

    invoice_status = str(raw.get("invoice_status") or "OPEN").strip().upper()
    invoice_id = normalize_optional_id(raw.get("invoice_id")) or compute_deterministic_id(
        "INV", source_record_id, invoice_number, record_type.value
    )

    return (
        NormalizedInvoice(
            invoice_id=invoice_id,
            source_record_id=source_record_id,
            order_id=order_id,
            invoice_number=invoice_number,
            record_type=record_type,
            billed_amount_raw=raw_text,
            currency=currency,
            fx_rate_to_usd=fx_rate,
            billed_amount_usd=amount_usd,
            issued_at=issued_at,
            invoice_status=invoice_status,
        ),
        None,
    )
```

### `src/data_generator.py`

```python
"""Deterministic synthetic dataset generator for SwiftShip Logistics.

Uses a fixed random seed (default ``42``) and fixed reference timestamp
(``as_of``) to produce reproducible raw exports containing:
  - 65+ ERP orders (incl. exact duplicates, conflicting duplicate order_id,
    and missing carrier codes)
  - 200+ carrier tracking webhooks (incl. duplicate event IDs, out-of-order
    arrivals, mixed date formats, stalled shipments, SLA breaches, orphans,
    and contradictory statuses)
  - 70+ billing ledger records (incl. mixed currency formats, overcharges >2%,
    within-tolerance charges <=2%, duplicate invoices, cancelled-shipment
    invoices, customer refund claims, orphan invoices, and malformed records)
"""

from __future__ import annotations

import json
import random
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path
from typing import Any

from src.config import ReconciliationConfig
from src.normalization import round_usd


ORIGINS = ("New York, US", "Chicago, US", "Dallas, US", "Atlanta, US", "Los Angeles, US")
DESTINATIONS = ("Seattle, US", "Boston, US", "Miami, US", "Denver, US", "Phoenix, US")
HUBS = ("Memphis Hub", "Louisville Hub", "Indianapolis Hub", "Newark Hub", "Oakland Hub")


def _format_mixed_date(dt: datetime, idx: int) -> str | int:
    """Format a UTC datetime in varied messy formats deterministically."""
    choice = idx % 4
    if choice == 0:
        return dt.strftime("%Y-%m-%dT%H:%M:%SZ")
    if choice == 1:
        return dt.strftime("%d/%m/%Y %H:%M")
    if choice == 2:
        return dt.strftime("%m-%d-%Y %H:%M")
    return int(dt.timestamp())


def _format_mixed_currency(amount_usd: Decimal, idx: int, fx_rates: dict[str, Decimal]) -> tuple[str, str | None]:
    """Convert USD amount into varied messy currency string formats."""
    choice = idx % 5
    if choice == 0:
        return f"${amount_usd:,.2f}", None
    if choice == 1:
        eur = round_usd(amount_usd / fx_rates["EUR"])
        return f"EUR {eur:,.2f}", "EUR"
    if choice == 2:
        gbp = round_usd(amount_usd / fx_rates["GBP"])
        return f"£{gbp:,.2f}", None
    if choice == 3:
        inr = round_usd(amount_usd / fx_rates["INR"])
        return f"₹{inr:,.2f}", "INR"
    cad = round_usd(amount_usd / fx_rates["CAD"])
    return f"CAD {cad:,.2f}", "CAD"


def generate_synthetic_dataset(config: ReconciliationConfig) -> dict[str, Path]:
    """Generate and persist deterministic JSON source files."""
    rng = random.Random(config.seed)
    as_of = config.as_of.astimezone(timezone.utc)
    fx_rates = dict(config.fx_rates_to_usd)

    config.synthetic_dir.mkdir(parents=True, exist_ok=True)

    erp_orders: list[dict[str, Any]] = []
    tracking_events: list[dict[str, Any]] = []
    invoices: list[dict[str, Any]] = []

    num_orders = 64
    event_seq = 1
    invoice_seq = 1

    # Scenario buckets by 1-based order index (64 unique orders):
    # 1..30: clean delivered on time
    # 31..38: SLA breach (delivered late) — mix Enterprise & Standard
    # 39..42: SLA breach (undelivered past deadline, still in transit)
    # 43..48: Billing overcharge (>2% above contracted rate)
    # 49..50: Within-tolerance billing (+1.5%, MUST NOT be flagged as overcharge)
    # 51..54: Stalled shipments (>48h without tracking update while in transit)
    # 55..57: Cancelled shipments WITH carrier invoices billed
    # 58..60: Contradictory status (ERP Cancelled/Created vs Delivered tracking)
    # 61..62: Clean delivered with CUSTOMER_REFUND_CLAIM records
    # 63..64: Missing carrier_code in ERP (quarantined)

    for idx in range(1, num_orders + 1):
        order_id = f"ORD-{1000 + idx}"
        carrier = config.allowed_carriers[(idx - 1) % len(config.allowed_carriers)]
        tier = "Enterprise" if idx % 3 == 1 else "Standard"
        customer_id = f"CUST-{200 + (idx % 12)}"
        origin = rng.choice(ORIGINS)
        destination = rng.choice(DESTINATIONS)
        contracted = Decimal(str(rng.randint(320, 1450))) + Decimal(str(rng.choice(["0.00", "0.25", "0.50", "0.75"])))

        created_dt = as_of - timedelta(days=10 + (idx % 5), hours=rng.randint(0, 6))
        promised_dt = created_dt + timedelta(days=4)

        order_status = "Delivered"
        if 39 <= idx <= 42:
            order_status = "InTransit"
            promised_dt = as_of - timedelta(hours=18 + (idx - 38) * 14)
            created_dt = promised_dt - timedelta(days=3)
        elif 51 <= idx <= 54:
            order_status = "InTransit"
            promised_dt = as_of + timedelta(days=2)  # NOT an SLA breach yet, purely stalled
            created_dt = as_of - timedelta(days=5)
        elif 55 <= idx <= 57:
            order_status = "Cancelled"
        elif idx == 58:
            order_status = "Cancelled"
        elif idx in (59, 60):
            order_status = "Created"

        erp_row: dict[str, Any] = {
            "source_record_id": f"ERP-{idx:04d}",
            "order_id": order_id,
            "customer_id": customer_id,
            "customer_tier": tier,
            "carrier_code": "" if idx in (63, 64) else carrier,
            "origin": origin,
            "destination": destination,
            "order_status": order_status,
            "promised_delivery_at": _format_mixed_date(promised_dt, idx),
            "contracted_charge": f"{contracted:.2f}",
            "currency": "USD",
            "created_at": _format_mixed_date(created_dt, idx + 1),
        }
        erp_orders.append(erp_row)

        # Skip normal tracking/invoice generation for missing-carrier orders except 1 tracking ref
        if idx in (63, 64):
            tracking_events.append(
                {
                    "source_record_id": f"TRK-{event_seq:05d}",
                    "event_id": f"EVT-{event_seq:05d}",
                    "order_id": order_id,
                    "event_status": "PickedUp",
                    "event_timestamp": _format_mixed_date(created_dt + timedelta(hours=4), event_seq),
                    "location": origin,
                    "ingested_at": (created_dt + timedelta(hours=5)).strftime("%Y-%m-%dT%H:%M:%SZ"),
                }
            )
            event_seq += 1
            continue

        # Helper to append a tracking event
        def add_event(status: str, ts: datetime, loc: str, ingest_offset_min: int = 5) -> dict[str, Any]:
            nonlocal event_seq
            ev = {
                "source_record_id": f"TRK-{event_seq:05d}",
                "event_id": f"EVT-{event_seq:05d}",
                "order_id": order_id,
                "event_status": status,
                "event_timestamp": _format_mixed_date(ts, event_seq),
                "location": loc,
                "ingested_at": (ts + timedelta(minutes=ingest_offset_min)).strftime("%Y-%m-%dT%H:%M:%SZ"),
            }
            tracking_events.append(ev)
            event_seq += 1
            return ev

        picked_ts = created_dt + timedelta(hours=6)
        in_transit_ts = picked_ts + timedelta(hours=18)

        if 55 <= idx <= 57:
            # Cancelled orders: no delivery events
            pass
        elif 51 <= idx <= 54:
            # Stalled >48h in transit
            add_event("PickedUp", picked_ts, origin)
            stalled_ts = as_of - timedelta(hours=54 + (idx - 51) * 16)
            add_event("InTransit", stalled_ts, rng.choice(HUBS))
            add_event("Delayed", stalled_ts + timedelta(minutes=10), rng.choice(HUBS))
        elif 39 <= idx <= 42:
            # Undelivered past deadline (also active transit)
            add_event("PickedUp", picked_ts, origin)
            add_event("InTransit", as_of - timedelta(hours=10), rng.choice(HUBS))
            add_event("Delayed", as_of - timedelta(hours=4), rng.choice(HUBS))
        elif 31 <= idx <= 38:
            # Delivered late (SLA breach)
            late_hours = 8 + (idx - 30) * 11
            delivered_ts = promised_dt + timedelta(hours=late_hours)
            add_event("PickedUp", picked_ts, origin)
            # Deliberately out-of-order ingestion for half of these
            if idx % 2 == 0:
                add_event("InTransit", in_transit_ts, rng.choice(HUBS), ingest_offset_min=180)
                add_event("OutForDelivery", delivered_ts - timedelta(hours=3), destination, ingest_offset_min=15)
            else:
                add_event("InTransit", in_transit_ts, rng.choice(HUBS))
                add_event("OutForDelivery", delivered_ts - timedelta(hours=3), destination)
            add_event("Delivered", delivered_ts, destination)
        elif idx == 58:
            # ERP says Cancelled, tracking shows Delivered
            add_event("PickedUp", picked_ts, origin)
            add_event("Delivered", promised_dt - timedelta(hours=4), destination)
        elif idx in (59, 60):
            # ERP says Created, tracking shows Delivered (contradictory status)
            add_event("PickedUp", picked_ts, origin)
            add_event("InTransit", in_transit_ts, rng.choice(HUBS))
            add_event("Delivered", promised_dt - timedelta(hours=6), destination)
        else:
            # Clean on-time delivered shipment
            delivered_ts = promised_dt - timedelta(hours=6 + (idx % 12))
            add_event("PickedUp", picked_ts, origin)
            ev_t = add_event("InTransit", in_transit_ts, rng.choice(HUBS))
            # Out-of-order arrival on every 5th clean shipment
            if idx % 5 == 0:
                ev_t["ingested_at"] = (delivered_ts + timedelta(hours=2)).strftime("%Y-%m-%dT%H:%M:%SZ")
            add_event("OutForDelivery", delivered_ts - timedelta(hours=3), destination)
            ev_del = add_event("Delivered", delivered_ts, destination)
            # Duplicate webhook payload on every 6th clean shipment
            if idx % 6 == 0:
                tracking_events.append(dict(ev_del))

        # --- Billing ledger records ---
        billed_usd = contracted
        if 43 <= idx <= 48:
            # Billing overcharge well above 2% tolerance (8% to 28%)
            markup = Decimal("1.08") + Decimal("0.04") * Decimal(idx - 43)
            billed_usd = round_usd(contracted * markup)
        elif idx in (49, 50):
            # Within 2% tolerance (+1.5%) — should NOT trigger overcharge
            billed_usd = round_usd(contracted * Decimal("1.015"))

        raw_amt, curr_hint = _format_mixed_currency(billed_usd, idx, fx_rates)
        issued_dt = created_dt + timedelta(days=5)
        inv_num = f"INV-{5000 + invoice_seq}"
        inv_record: dict[str, Any] = {
            "source_record_id": f"BIL-{invoice_seq:05d}",
            "invoice_id": f"INVR-{invoice_seq:05d}",
            "invoice_number": inv_num,
            "order_id": order_id,
            "record_type": "CARRIER_CHARGE",
            "billed_amount": raw_amt,
            "currency": curr_hint,
            "issued_at": _format_mixed_date(issued_dt, invoice_seq),
            "invoice_status": "OPEN",
        }
        invoices.append(inv_record)
        invoice_seq += 1

        # Duplicate invoice for orders 43 and 44 (same order_id, amount, type; new source_record_id)
        if idx in (43, 44):
            invoices.append(
                {
                    "source_record_id": f"BIL-{invoice_seq:05d}",
                    "invoice_id": f"INVR-{invoice_seq:05d}",
                    "invoice_number": f"INV-{5000 + invoice_seq}",
                    "order_id": order_id,
                    "record_type": "CARRIER_CHARGE",
                    "billed_amount": f"${billed_usd:,.2f}",
                    "currency": "USD",
                    "issued_at": (issued_dt + timedelta(hours=6)).strftime("%Y-%m-%dT%H:%M:%SZ"),
                    "invoice_status": "OPEN",
                }
            )
            invoice_seq += 1

        # Customer refund claims on orders 61 and 62 (and also 31 for Enterprise late claim)
        if idx in (31, 61, 62):
            refund_usd = round_usd(contracted * Decimal("0.15"))
            invoices.append(
                {
                    "source_record_id": f"BIL-{invoice_seq:05d}",
                    "invoice_id": f"INVR-{invoice_seq:05d}",
                    "invoice_number": f"CLM-{6000 + invoice_seq}",
                    "order_id": order_id,
                    "record_type": "CUSTOMER_REFUND_CLAIM",
                    "billed_amount": f"${refund_usd:,.2f}",
                    "currency": "USD",
                    "issued_at": (issued_dt + timedelta(days=1)).strftime("%Y-%m-%dT%H:%M:%SZ"),
                    "invoice_status": "PENDING_REVIEW",
                }
            )
            invoice_seq += 1

    # --- Duplicate ERP rows (exact + conflicting order_id) ---
    erp_orders.append(dict(erp_orders[0]))  # exact duplicate of ORD-1001
    erp_orders.append(dict(erp_orders[4]))  # exact duplicate of ORD-1005
    conflicting_erp = dict(erp_orders[1])
    conflicting_erp["source_record_id"] = "ERP-9001"
    conflicting_erp["contracted_charge"] = "9999.00"
    erp_orders.append(conflicting_erp)

    # --- Malformed ERP row for quarantine ---
    erp_orders.append(
        {
            "source_record_id": "ERP-9002",
            "order_id": "ORD-9902",
            "customer_id": "CUST-299",
            "customer_tier": "Enterprise",
            "carrier_code": "APEX_FREIGHT",
            "origin": "New York, US",
            "destination": "Miami, US",
            "order_status": "Created",
            "promised_delivery_at": "NOT-A-DATE",
            "contracted_charge": "450.00",
            "currency": "USD",
            "created_at": as_of.strftime("%Y-%m-%dT%H:%M:%SZ"),
        }
    )

    # --- Orphan tracking events (no matching ERP order) ---
    for orphan_idx in range(1, 4):
        ts = as_of - timedelta(hours=12 * orphan_idx)
        tracking_events.append(
            {
                "source_record_id": f"TRK-{event_seq:05d}",
                "event_id": f"EVT-{event_seq:05d}",
                "order_id": f"ORD-ORPHAN-{orphan_idx}",
                "event_status": "InTransit",
                "event_timestamp": ts.strftime("%Y-%m-%dT%H:%M:%SZ"),
                "location": rng.choice(HUBS),
                "ingested_at": (ts + timedelta(minutes=10)).strftime("%Y-%m-%dT%H:%M:%SZ"),
            }
        )
        event_seq += 1

    # --- Malformed tracking event (missing event_id) for quarantine ---
    tracking_events.append(
        {
            "source_record_id": "TRK-BAD-01",
            "event_id": "",
            "order_id": "ORD-1002",
            "event_status": "InTransit",
            "event_timestamp": as_of.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "location": "Memphis Hub",
            "ingested_at": as_of.strftime("%Y-%m-%dT%H:%M:%SZ"),
        }
    )

    # --- Orphan invoices (no matching ERP order) ---
    for orphan_idx in range(1, 3):
        amt = Decimal("540.00") if orphan_idx == 1 else Decimal("815.50")
        invoices.append(
            {
                "source_record_id": f"BIL-{invoice_seq:05d}",
                "invoice_id": f"INVR-{invoice_seq:05d}",
                "invoice_number": f"INV-ORPHAN-{orphan_idx}",
                "order_id": f"ORD-MISSING-{orphan_idx}",
                "record_type": "CARRIER_CHARGE",
                "billed_amount": f"${amt:,.2f}",
                "currency": "USD",
                "issued_at": (as_of - timedelta(days=2)).strftime("%Y-%m-%dT%H:%M:%SZ"),
                "invoice_status": "OPEN",
            }
        )
        invoice_seq += 1

    # --- Malformed invoices (unsupported currency, unparseable amount) for quarantine ---
    invoices.append(
        {
            "source_record_id": "BIL-BAD-01",
            "invoice_id": "INVR-BAD-01",
            "invoice_number": "INV-BAD-01",
            "order_id": "ORD-1003",
            "record_type": "CARRIER_CHARGE",
            "billed_amount": "JPY 85000",
            "currency": "JPY",
            "issued_at": as_of.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "invoice_status": "OPEN",
        }
    )
    invoices.append(
        {
            "source_record_id": "BIL-BAD-02",
            "invoice_id": "INVR-BAD-02",
            "invoice_number": "INV-BAD-02",
            "order_id": "ORD-1004",
            "record_type": "CARRIER_CHARGE",
            "billed_amount": "N/A",
            "currency": "USD",
            "issued_at": as_of.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "invoice_status": "OPEN",
        }
    )

    erp_path = config.synthetic_dir / "erp_orders.json"
    tracking_path = config.synthetic_dir / "tracking_events.json"
    invoices_path = config.synthetic_dir / "invoices.json"

    erp_path.write_text(json.dumps(erp_orders, indent=2), encoding="utf-8")
    tracking_path.write_text(json.dumps(tracking_events, indent=2), encoding="utf-8")
    invoices_path.write_text(json.dumps(invoices, indent=2), encoding="utf-8")

    return {
        "erp_orders": erp_path,
        "tracking_events": tracking_path,
        "invoices": invoices_path,
    }
```

### `src/ingestion.py`

```python
"""Idempotent ingestion pipeline with full raw audit log and quarantine.

Guarantees:
1. Every raw payload is stored immutably before validation.
2. Re-ingesting the same batch never duplicates normalized records.
3. Exact duplicate ERP rows, conflicting duplicate order_ids, duplicate
   webhooks, missing carrier codes, and malformed records are quarantined
   with their exact original JSON payload and failure reason.
4. Out-of-order tracking events are flagged by comparing event_timestamp
   against prior ingested events for the same order.
"""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Mapping
from uuid import uuid4

from src.config import ReconciliationConfig
from src.db import get_connection, init_db
from src.normalization import (
    canonical_json,
    compute_deterministic_id,
    compute_idempotency_key,
    iso_to_datetime,
)
from src.validation import (
    validate_erp_order,
    validate_invoice,
    validate_tracking_event,
)


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _quarantine(
    conn: sqlite3.Connection,
    *,
    run_id: str,
    source_table: str,
    source_record_id: str | None,
    raw_payload: Mapping[str, Any],
    failure_reason: str,
    quarantined_at: str,
) -> bool:
    """Insert a quarantine record idempotently; returns True if newly inserted."""
    payload_str = canonical_json(raw_payload)
    q_id = compute_deterministic_id(
        "QRN", source_table, source_record_id, failure_reason, payload_str
    )
    cursor = conn.execute(
        """
        INSERT OR IGNORE INTO quarantine (
            quarantine_id, run_id, source_table, source_record_id,
            raw_payload, failure_reason, quarantined_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (
            q_id,
            run_id,
            source_table,
            source_record_id,
            payload_str,
            failure_reason,
            quarantined_at,
        ),
    )
    return cursor.rowcount > 0


def _record_raw(
    conn: sqlite3.Connection,
    *,
    table: str,
    run_id: str,
    source_record_id: str | None,
    source_timestamp: str | None,
    raw_payload: Mapping[str, Any],
    ingested_at: str,
) -> bool:
    """Insert immutable raw record; increments duplicate_count if already seen."""
    idem_key = compute_idempotency_key(table, raw_payload)
    raw_id = compute_deterministic_id("RAW", table, idem_key)
    payload_str = canonical_json(raw_payload)
    cursor = conn.execute(
        f"""
        INSERT OR IGNORE INTO {table} (
            raw_id, run_id, source_record_id, idempotency_key,
            raw_payload, source_timestamp, ingested_at, duplicate_count
        ) VALUES (?, ?, ?, ?, ?, ?, ?, 0)
        """,
        (
            raw_id,
            run_id,
            source_record_id,
            idem_key,
            payload_str,
            source_timestamp,
            ingested_at,
        ),
    )
    if cursor.rowcount == 0:
        conn.execute(
            f"UPDATE {table} SET duplicate_count = duplicate_count + 1 WHERE idempotency_key = ?",
            (idem_key,),
        )
        return False
    return True


def _recompute_out_of_order_flags(conn: sqlite3.Connection) -> None:
    """Flag tracking events whose event_timestamp precedes an earlier-ingested event."""
    rows = conn.execute(
        """
        SELECT event_id, order_id, event_timestamp, ingested_at
        FROM tracking_events
        WHERE order_id IS NOT NULL
        ORDER BY order_id, ingested_at ASC, event_id ASC
        """
    ).fetchall()

    max_event_ts_by_order: dict[str, datetime] = {}
    updates: list[tuple[int, str]] = []
    for row in rows:
        order_id = row["order_id"]
        ev_ts = iso_to_datetime(row["event_timestamp"])
        prev_max = max_event_ts_by_order.get(order_id)
        if prev_max is not None and ev_ts < prev_max:
            updates.append((1, row["event_id"]))
        else:
            updates.append((0, row["event_id"]))
            max_event_ts_by_order[order_id] = ev_ts

    conn.executemany(
        "UPDATE tracking_events SET is_out_of_order = ? WHERE event_id = ?",
        updates,
    )


def ingest_batches(
    config: ReconciliationConfig,
    erp_records: list[dict[str, Any]],
    tracking_records: list[dict[str, Any]],
    invoice_records: list[dict[str, Any]],
) -> dict[str, Any]:
    """Run idempotent ingestion for all three source systems."""
    init_db(config.db_path)
    run_id = f"RUN-{uuid4().hex[:12].upper()}"
    started_at = config.as_of.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    stats = {
        "run_id": run_id,
        "orders_raw_new": 0,
        "orders_normalized_new": 0,
        "events_raw_new": 0,
        "events_normalized_new": 0,
        "invoices_raw_new": 0,
        "invoices_normalized_new": 0,
        "quarantined_new": 0,
    }

    with get_connection(config.db_path) as conn:
        conn.execute(
            """
            INSERT INTO ingestion_runs (run_id, started_at, seed, status)
            VALUES (?, ?, ?, ?)
            """,
            (run_id, started_at, config.seed, "RUNNING"),
        )

        # 1. ERP orders
        seen_erp_keys: set[str] = set()
        for raw in erp_records:
            src_id = str(raw.get("source_record_id")).strip() if raw.get("source_record_id") else None
            src_ts = str(raw.get("created_at")).strip() if raw.get("created_at") else None
            idem_key = compute_idempotency_key("raw_orders", raw)
            is_intra_batch_dup = idem_key in seen_erp_keys
            seen_erp_keys.add(idem_key)

            is_new_raw = _record_raw(
                conn,
                table="raw_orders",
                run_id=run_id,
                source_record_id=src_id,
                source_timestamp=src_ts,
                raw_payload=raw,
                ingested_at=started_at,
            )
            if not is_new_raw:
                if is_intra_batch_dup and _quarantine(
                    conn,
                    run_id=run_id,
                    source_table="erp_orders",
                    source_record_id=src_id,
                    raw_payload=raw,
                    failure_reason="duplicate_erp_exact",
                    quarantined_at=started_at,
                ):
                    stats["quarantined_new"] += 1
                continue

            stats["orders_raw_new"] += 1
            order, error = validate_erp_order(raw, config)
            if error or order is None:
                if _quarantine(
                    conn,
                    run_id=run_id,
                    source_table="erp_orders",
                    source_record_id=src_id,
                    raw_payload=raw,
                    failure_reason=error or "invalid_erp_order",
                    quarantined_at=started_at,
                ):
                    stats["quarantined_new"] += 1
                continue

            existing = conn.execute(
                "SELECT source_record_id FROM orders WHERE order_id = ?",
                (order.order_id,),
            ).fetchone()
            if existing is not None:
                # Same order_id with different payload hash -> conflicting duplicate
                if _quarantine(
                    conn,
                    run_id=run_id,
                    source_table="erp_orders",
                    source_record_id=order.source_record_id,
                    raw_payload=raw,
                    failure_reason=(
                        f"duplicate_erp_order_id_conflict: order_id={order.order_id} "
                        f"already loaded from {existing['source_record_id']}"
                    ),
                    quarantined_at=started_at,
                ):
                    stats["quarantined_new"] += 1
                continue

            conn.execute(
                """
                INSERT INTO orders (
                    order_id, source_record_id, customer_id, customer_tier,
                    carrier_code, origin, destination, order_status,
                    promised_delivery_at, contracted_charge_usd, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    order.order_id,
                    order.source_record_id,
                    order.customer_id,
                    order.customer_tier.value,
                    order.carrier_code,
                    order.origin,
                    order.destination,
                    order.order_status.value,
                    order.promised_delivery_at,
                    f"{order.contracted_charge_usd:.2f}",
                    order.created_at,
                ),
            )
            stats["orders_normalized_new"] += 1

        # 2. Carrier tracking webhooks
        seen_event_keys: set[str] = set()
        for raw in tracking_records:
            src_id = str(raw.get("source_record_id")).strip() if raw.get("source_record_id") else None
            src_ts = str(raw.get("event_timestamp")).strip() if raw.get("event_timestamp") else None
            idem_key = compute_idempotency_key("raw_tracking_events", raw)
            is_intra_batch_dup = idem_key in seen_event_keys
            seen_event_keys.add(idem_key)

            is_new_raw = _record_raw(
                conn,
                table="raw_tracking_events",
                run_id=run_id,
                source_record_id=src_id,
                source_timestamp=src_ts,
                raw_payload=raw,
                ingested_at=started_at,
            )
            if not is_new_raw:
                if is_intra_batch_dup and _quarantine(
                    conn,
                    run_id=run_id,
                    source_table="tracking_events",
                    source_record_id=src_id,
                    raw_payload=raw,
                    failure_reason="duplicate_tracking_webhook_exact",
                    quarantined_at=started_at,
                ):
                    stats["quarantined_new"] += 1
                continue

            stats["events_raw_new"] += 1
            event, error = validate_tracking_event(raw)
            if error or event is None:
                if _quarantine(
                    conn,
                    run_id=run_id,
                    source_table="tracking_events",
                    source_record_id=src_id,
                    raw_payload=raw,
                    failure_reason=error or "invalid_tracking_event",
                    quarantined_at=started_at,
                ):
                    stats["quarantined_new"] += 1
                continue

            cursor = conn.execute(
                """
                INSERT OR IGNORE INTO tracking_events (
                    event_id, source_record_id, order_id, event_status,
                    event_timestamp, location, ingested_at, is_out_of_order
                ) VALUES (?, ?, ?, ?, ?, ?, ?, 0)
                """,
                (
                    event.event_id,
                    event.source_record_id,
                    event.order_id,
                    event.event_status.value,
                    event.event_timestamp,
                    event.location,
                    event.ingested_at,
                ),
            )
            if cursor.rowcount == 0:
                if _quarantine(
                    conn,
                    run_id=run_id,
                    source_table="tracking_events",
                    source_record_id=event.source_record_id,
                    raw_payload=raw,
                    failure_reason=f"duplicate_tracking_event_id: {event.event_id}",
                    quarantined_at=started_at,
                ):
                    stats["quarantined_new"] += 1
            else:
                stats["events_normalized_new"] += 1

        _recompute_out_of_order_flags(conn)

        # 3. Billing ledger records (carrier charges + customer refund claims)
        seen_invoice_keys: set[str] = set()
        for raw in invoice_records:
            src_id = str(raw.get("source_record_id")).strip() if raw.get("source_record_id") else None
            src_ts = str(raw.get("issued_at")).strip() if raw.get("issued_at") else None
            idem_key = compute_idempotency_key("raw_invoices", raw)
            is_intra_batch_dup = idem_key in seen_invoice_keys
            seen_invoice_keys.add(idem_key)

            is_new_raw = _record_raw(
                conn,
                table="raw_invoices",
                run_id=run_id,
                source_record_id=src_id,
                source_timestamp=src_ts,
                raw_payload=raw,
                ingested_at=started_at,
            )
            if not is_new_raw:
                if is_intra_batch_dup and _quarantine(
                    conn,
                    run_id=run_id,
                    source_table="invoices",
                    source_record_id=src_id,
                    raw_payload=raw,
                    failure_reason="duplicate_invoice_payload_exact",
                    quarantined_at=started_at,
                ):
                    stats["quarantined_new"] += 1
                continue

            stats["invoices_raw_new"] += 1
            invoice, error = validate_invoice(raw, config)
            if error or invoice is None:
                if _quarantine(
                    conn,
                    run_id=run_id,
                    source_table="invoices",
                    source_record_id=src_id,
                    raw_payload=raw,
                    failure_reason=error or "invalid_invoice",
                    quarantined_at=started_at,
                ):
                    stats["quarantined_new"] += 1
                continue

            cursor = conn.execute(
                """
                INSERT OR IGNORE INTO invoices (
                    invoice_id, source_record_id, order_id, invoice_number,
                    record_type, billed_amount_raw, currency, fx_rate_to_usd,
                    billed_amount_usd, issued_at, invoice_status
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    invoice.invoice_id,
                    invoice.source_record_id,
                    invoice.order_id,
                    invoice.invoice_number,
                    invoice.record_type.value,
                    invoice.billed_amount_raw,
                    invoice.currency,
                    str(invoice.fx_rate_to_usd),
                    f"{invoice.billed_amount_usd:.2f}",
                    invoice.issued_at,
                    invoice.invoice_status,
                ),
            )
            if cursor.rowcount == 0:
                if _quarantine(
                    conn,
                    run_id=run_id,
                    source_table="invoices",
                    source_record_id=invoice.source_record_id,
                    raw_payload=raw,
                    failure_reason=f"duplicate_invoice_id: {invoice.invoice_id}",
                    quarantined_at=started_at,
                ):
                    stats["quarantined_new"] += 1
            else:
                stats["invoices_normalized_new"] += 1

        completed_at = _utc_now_iso()
        conn.execute(
            """
            UPDATE ingestion_runs
            SET completed_at = ?,
                status = 'COMPLETED',
                orders_raw = ?,
                orders_normalized = ?,
                events_raw = ?,
                events_normalized = ?,
                invoices_raw = ?,
                invoices_normalized = ?,
                quarantined_count = ?
            WHERE run_id = ?
            """,
            (
                completed_at,
                stats["orders_raw_new"],
                stats["orders_normalized_new"],
                stats["events_raw_new"],
                stats["events_normalized_new"],
                stats["invoices_raw_new"],
                stats["invoices_normalized_new"],
                stats["quarantined_new"],
                run_id,
            ),
        )

    return stats


def ingest_from_directory(config: ReconciliationConfig) -> dict[str, Any]:
    """Load JSON files from ``config.synthetic_dir`` and run ingestion."""
    erp = json.loads((config.synthetic_dir / "erp_orders.json").read_text(encoding="utf-8"))
    tracking = json.loads(
        (config.synthetic_dir / "tracking_events.json").read_text(encoding="utf-8")
    )
    invoices = json.loads((config.synthetic_dir / "invoices.json").read_text(encoding="utf-8"))
    return ingest_batches(config, erp, tracking, invoices)
```

### `src/reconciliation.py`

```python
"""Reconciliation engine raising all 4 mandatory exception categories.

Every exception is deterministic, idempotent, explainable, and traceable to
its source record IDs. Carrier attribution is NEVER stored on tracking or
billing rows — it is derived exclusively from ``orders.carrier_code``.
"""

from __future__ import annotations

import json
import math
import sqlite3
from collections import defaultdict
from datetime import timedelta, timezone
from decimal import Decimal
from typing import Any

from src.config import ReconciliationConfig
from src.db import get_connection
from src.models import (
    ACTIVE_TRANSIT_STATUSES,
    BillingRecordType,
    ExceptionCategory,
    ReconciliationException,
    Severity,
    ShipmentStatus,
)
from src.normalization import (
    canonical_json,
    compute_deterministic_id,
    iso_to_datetime,
    round_usd,
)


def _compute_sla_penalty(
    contracted_charge_usd: Decimal,
    hours_late: Decimal,
    tier: str,
    config: ReconciliationConfig,
) -> tuple[Decimal, Decimal]:
    """Return ``(penalty_pct, penalty_usd)`` using synthetic tier schedule."""
    rule = config.sla_penalty_schedule[tier]
    days_late = max(1, math.ceil(float(hours_late) / 24.0))
    raw_pct = rule.base_pct + (rule.per_24h_pct * Decimal(days_late))
    penalty_pct = min(raw_pct, rule.cap_pct)
    penalty_usd = round_usd(contracted_charge_usd * penalty_pct)
    return penalty_pct, penalty_usd


def _load_quarantined_order_reasons(conn: sqlite3.Connection) -> dict[str, str]:
    """Map quarantined ERP order_ids to their failure reasons for traceability."""
    reasons: dict[str, str] = {}
    rows = conn.execute(
        "SELECT source_record_id, raw_payload, failure_reason FROM quarantine WHERE source_table = 'erp_orders'"
    ).fetchall()
    for row in rows:
        try:
            payload = json.loads(row["raw_payload"])
        except json.JSONDecodeError:
            continue
        oid = str(payload.get("order_id") or "").strip().upper()
        if oid and oid not in reasons:
            reasons[oid] = f"{row['failure_reason']} (source={row['source_record_id']})"
    return reasons


def _make_exception(
    *,
    run_id: str,
    category: ExceptionCategory,
    subcategory: str,
    severity: Severity,
    order_id: str | None,
    invoice_id: str | None,
    source_record_ids: list[str],
    financial_impact_usd: Decimal,
    rule_id: str,
    explanation: str,
    detected_at: str,
    metadata: dict[str, str] | None = None,
) -> ReconciliationException:
    sorted_srcs = tuple(sorted(set(source_record_ids)))
    exc_id = compute_deterministic_id(
        "EXC",
        category.value,
        subcategory,
        order_id or "",
        invoice_id or "",
        ",".join(sorted_srcs),
    )
    return ReconciliationException(
        exception_id=exc_id,
        run_id=run_id,
        category=category,
        subcategory=subcategory,
        severity=severity,
        order_id=order_id,
        invoice_id=invoice_id,
        source_record_ids=sorted_srcs,
        financial_impact_usd=round_usd(financial_impact_usd),
        rule_id=rule_id,
        explanation=explanation,
        detected_at=detected_at,
        metadata=metadata or {},
    )


def run_reconciliation(
    config: ReconciliationConfig,
    run_id: str | None = None,
) -> list[ReconciliationException]:
    """Evaluate all 4 mandatory rules against normalized SQLite tables."""
    as_of = config.as_of.astimezone(timezone.utc)
    detected_at = as_of.strftime("%Y-%m-%dT%H:%M:%SZ")
    exceptions: list[ReconciliationException] = []

    with get_connection(config.db_path) as conn:
        if run_id is None:
            latest_run = conn.execute(
                "SELECT run_id FROM ingestion_runs ORDER BY rowid DESC LIMIT 1"
            ).fetchone()
            if latest_run is None:
                raise RuntimeError("No ingestion run found. Run ingestion first.")
            run_id = latest_run["run_id"]

        orders_rows = conn.execute("SELECT * FROM orders ORDER BY order_id").fetchall()
        orders_by_id: dict[str, sqlite3.Row] = {r["order_id"]: r for r in orders_rows}

        events_rows = conn.execute(
            "SELECT * FROM tracking_events ORDER BY event_timestamp ASC, event_id ASC"
        ).fetchall()
        events_by_order: dict[str, list[sqlite3.Row]] = defaultdict(list)
        for ev in events_rows:
            events_by_order[ev["order_id"] or ""].append(ev)

        invoices_rows = conn.execute(
            "SELECT * FROM invoices ORDER BY issued_at ASC, invoice_id ASC"
        ).fetchall()

        quarantined_orders = _load_quarantined_order_reasons(conn)

        # ------------------------------------------------------------------
        # 1. SLA BREACH & STALLED SHIPMENT & STATUS CONFLICTS (per order)
        # ------------------------------------------------------------------
        for order_id, order in orders_by_id.items():
            order_events = events_by_order.get(order_id, [])
            order_status = order["order_status"]
            tier = order["customer_tier"]
            carrier = order["carrier_code"]
            promised_dt = iso_to_datetime(order["promised_delivery_at"])
            contracted_usd = Decimal(order["contracted_charge_usd"])

            delivered_events = [
                e for e in order_events if e["event_status"] == ShipmentStatus.DELIVERED.value
            ]
            picked_events = [
                e for e in order_events if e["event_status"] == ShipmentStatus.PICKED_UP.value
            ]

            # Contradictory status: ERP Cancelled, tracking shows movement/delivery
            if order_status == ShipmentStatus.CANCELLED.value and order_events:
                src_ids = [order["source_record_id"]] + [e["source_record_id"] for e in order_events]
                statuses = sorted({e["event_status"] for e in order_events})
                exceptions.append(
                    _make_exception(
                        run_id=run_id,
                        category=ExceptionCategory.ORPHAN_OR_CONFLICT,
                        subcategory="CANCELLED_WITH_TRACKING",
                        severity=Severity.HIGH,
                        order_id=order_id,
                        invoice_id=None,
                        source_record_ids=src_ids,
                        financial_impact_usd=Decimal("0.00"),
                        rule_id="RULE_CONFLICT_001",
                        explanation=(
                            f"Order {order_id} ({carrier}, {tier}) is marked Cancelled in ERP "
                            f"({order['source_record_id']}) but tracking shows {statuses}."
                        ),
                        detected_at=detected_at,
                        metadata={"carrier_code": carrier, "customer_tier": tier},
                    )
                )

            # Contradictory status: ERP Created, tracking shows Delivered
            if order_status == ShipmentStatus.CREATED.value and delivered_events:
                del_ev = delivered_events[-1]
                exceptions.append(
                    _make_exception(
                        run_id=run_id,
                        category=ExceptionCategory.ORPHAN_OR_CONFLICT,
                        subcategory="ERP_CREATED_BUT_DELIVERED",
                        severity=Severity.MEDIUM,
                        order_id=order_id,
                        invoice_id=None,
                        source_record_ids=[order["source_record_id"], del_ev["source_record_id"]],
                        financial_impact_usd=Decimal("0.00"),
                        rule_id="RULE_CONFLICT_002",
                        explanation=(
                            f"Order {order_id} ({carrier}, {tier}) is still Created in ERP "
                            f"({order['source_record_id']}) but tracking reports Delivered at "
                            f"{del_ev['event_timestamp']} ({del_ev['source_record_id']})."
                        ),
                        detected_at=detected_at,
                        metadata={"carrier_code": carrier, "customer_tier": tier},
                    )
                )

            # Contradictory timestamps: Delivered precedes PickedUp
            if delivered_events and picked_events:
                first_pick = iso_to_datetime(picked_events[0]["event_timestamp"])
                first_del = iso_to_datetime(delivered_events[0]["event_timestamp"])
                if first_del < first_pick:
                    exceptions.append(
                        _make_exception(
                            run_id=run_id,
                            category=ExceptionCategory.ORPHAN_OR_CONFLICT,
                            subcategory="DELIVERED_BEFORE_PICKUP",
                            severity=Severity.HIGH,
                            order_id=order_id,
                            invoice_id=None,
                            source_record_ids=[
                                order["source_record_id"],
                                picked_events[0]["source_record_id"],
                                delivered_events[0]["source_record_id"],
                            ],
                            financial_impact_usd=Decimal("0.00"),
                            rule_id="RULE_CONFLICT_003",
                            explanation=(
                                f"Order {order_id} ({carrier}) shows Delivered at "
                                f"{delivered_events[0]['event_timestamp']} before PickedUp at "
                                f"{picked_events[0]['event_timestamp']}."
                            ),
                            detected_at=detected_at,
                            metadata={"carrier_code": carrier, "customer_tier": tier},
                        )
                    )

            # SLA Breach (skip Cancelled orders)
            if order_status != ShipmentStatus.CANCELLED.value:
                if delivered_events:
                    # Earliest authoritative delivery event
                    del_ev = delivered_events[0]
                    actual_dt = iso_to_datetime(del_ev["event_timestamp"])
                    if actual_dt > promised_dt:
                        hours_late = Decimal(str(round((actual_dt - promised_dt).total_seconds() / 3600, 2)))
                        pct, penalty_usd = _compute_sla_penalty(contracted_usd, hours_late, tier, config)
                        severity = Severity.HIGH if tier == "Enterprise" else Severity.MEDIUM
                        exceptions.append(
                            _make_exception(
                                run_id=run_id,
                                category=ExceptionCategory.SLA_BREACH,
                                subcategory=f"DELIVERED_LATE_{tier.upper()}",
                                severity=severity,
                                order_id=order_id,
                                invoice_id=None,
                                source_record_ids=[order["source_record_id"], del_ev["source_record_id"]],
                                financial_impact_usd=penalty_usd,
                                rule_id="RULE_SLA_001",
                                explanation=(
                                    f"Order {order_id} ({tier}, {carrier}) was delivered at "
                                    f"{del_ev['event_timestamp']}, {hours_late}h after promised "
                                    f"{order['promised_delivery_at']}. Synthetic {tier} SLA penalty "
                                    f"({pct * 100:.0f}% of ${contracted_usd:.2f}) = ${penalty_usd:.2f}."
                                ),
                                detected_at=detected_at,
                                metadata={
                                    "carrier_code": carrier,
                                    "customer_tier": tier,
                                    "promised_delivery_at": order["promised_delivery_at"],
                                    "actual_delivery_at": del_ev["event_timestamp"],
                                    "hours_late": str(hours_late),
                                    "penalty_pct": str(pct),
                                    "contracted_charge_usd": f"{contracted_usd:.2f}",
                                },
                            )
                        )
                elif as_of > promised_dt:
                    hours_late = Decimal(str(round((as_of - promised_dt).total_seconds() / 3600, 2)))
                    pct, penalty_usd = _compute_sla_penalty(contracted_usd, hours_late, tier, config)
                    latest_src = [order["source_record_id"]]
                    if order_events:
                        latest_src.append(order_events[-1]["source_record_id"])
                    exceptions.append(
                        _make_exception(
                            run_id=run_id,
                            category=ExceptionCategory.SLA_BREACH,
                            subcategory=f"UNDELIVERED_PAST_DEADLINE_{tier.upper()}",
                            severity=Severity.HIGH,
                            order_id=order_id,
                            invoice_id=None,
                            source_record_ids=latest_src,
                            financial_impact_usd=penalty_usd,
                            rule_id="RULE_SLA_002",
                            explanation=(
                                f"Order {order_id} ({tier}, {carrier}) is undelivered as of "
                                f"{detected_at}, {hours_late}h past promised {order['promised_delivery_at']}. "
                                f"Synthetic {tier} SLA penalty ({pct * 100:.0f}% of ${contracted_usd:.2f}) "
                                f"= ${penalty_usd:.2f}."
                            ),
                            detected_at=detected_at,
                            metadata={
                                "carrier_code": carrier,
                                "customer_tier": tier,
                                "promised_delivery_at": order["promised_delivery_at"],
                                "hours_late": str(hours_late),
                                "penalty_pct": str(pct),
                                "contracted_charge_usd": f"{contracted_usd:.2f}",
                            },
                        )
                    )

            # Stalled Shipment (> stalled_threshold_hours since latest event while in transit)
            if order_events and order_status != ShipmentStatus.CANCELLED.value:
                latest_ev = order_events[-1]  # ordered by event_timestamp ASC
                if latest_ev["event_status"] in ACTIVE_TRANSIT_STATUSES:
                    latest_dt = iso_to_datetime(latest_ev["event_timestamp"])
                    stale_delta = as_of - latest_dt
                    if stale_delta > timedelta(hours=config.stalled_threshold_hours):
                        stale_hours = Decimal(str(round(stale_delta.total_seconds() / 3600, 1)))
                        exceptions.append(
                            _make_exception(
                                run_id=run_id,
                                category=ExceptionCategory.STALLED_SHIPMENT,
                                subcategory="NO_UPDATE_OVER_48H",
                                severity=Severity.MEDIUM if tier == "Standard" else Severity.HIGH,
                                order_id=order_id,
                                invoice_id=None,
                                source_record_ids=[order["source_record_id"], latest_ev["source_record_id"]],
                                financial_impact_usd=Decimal("0.00"),
                                rule_id="RULE_STALL_001",
                                explanation=(
                                    f"Order {order_id} ({carrier}, {tier}) has had no tracking update "
                                    f"for {stale_hours}h (threshold: {config.stalled_threshold_hours}h). "
                                    f"Last event: {latest_ev['event_status']} at {latest_ev['location']} "
                                    f"on {latest_ev['event_timestamp']} ({latest_ev['source_record_id']})."
                                ),
                                detected_at=detected_at,
                                metadata={
                                    "carrier_code": carrier,
                                    "customer_tier": tier,
                                    "stale_hours": str(stale_hours),
                                    "last_event_timestamp": latest_ev["event_timestamp"],
                                },
                            )
                        )

        # ------------------------------------------------------------------
        # 2. ORPHAN TRACKING EVENTS
        # ------------------------------------------------------------------
        for ev in events_rows:
            ev_oid = ev["order_id"]
            if ev_oid and ev_oid in orders_by_id:
                continue
            q_note = ""
            if ev_oid and ev_oid in quarantined_orders:
                q_note = f" ERP order {ev_oid} is quarantined: {quarantined_orders[ev_oid]}."
            exceptions.append(
                _make_exception(
                    run_id=run_id,
                    category=ExceptionCategory.ORPHAN_OR_CONFLICT,
                    subcategory="ORPHAN_TRACKING_EVENT",
                    severity=Severity.LOW,
                    order_id=ev_oid,
                    invoice_id=None,
                    source_record_ids=[ev["source_record_id"]],
                    financial_impact_usd=Decimal("0.00"),
                    rule_id="RULE_ORPHAN_001",
                    explanation=(
                        f"Tracking event {ev['event_id']} ({ev['source_record_id']}) references "
                        f"order_id={ev_oid or 'NULL'}, which is not in normalized ERP orders.{q_note}"
                    ),
                    detected_at=detected_at,
                    metadata={"carrier_code": "UNKNOWN", "customer_tier": "UNKNOWN"},
                )
            )

        # ------------------------------------------------------------------
        # 3. BILLING OVERCHARGES, DUPLICATES, CANCELLED, ORPHANS
        # ------------------------------------------------------------------
        seen_charge_signatures: dict[tuple[str, str, str], sqlite3.Row] = {}
        seen_invoice_numbers: dict[str, sqlite3.Row] = {}

        for inv in invoices_rows:
            inv_id = inv["invoice_id"]
            inv_num = inv["invoice_number"]
            inv_oid = inv["order_id"]
            rec_type = inv["record_type"]
            billed_usd = Decimal(inv["billed_amount_usd"])

            # Orphan invoice (no valid ERP order)
            if not inv_oid or inv_oid not in orders_by_id:
                q_note = ""
                if inv_oid and inv_oid in quarantined_orders:
                    q_note = f" ERP order {inv_oid} is quarantined: {quarantined_orders[inv_oid]}."
                exceptions.append(
                    _make_exception(
                        run_id=run_id,
                        category=ExceptionCategory.ORPHAN_OR_CONFLICT,
                        subcategory="ORPHAN_INVOICE",
                        severity=Severity.HIGH,
                        order_id=inv_oid,
                        invoice_id=inv_id,
                        source_record_ids=[inv["source_record_id"]],
                        financial_impact_usd=billed_usd,
                        rule_id="RULE_ORPHAN_002",
                        explanation=(
                            f"Billing record {inv_num} ({inv['source_record_id']}, {rec_type}) "
                            f"for ${billed_usd:.2f} references order_id={inv_oid or 'NULL'}, "
                            f"which is not in normalized ERP orders.{q_note}"
                        ),
                        detected_at=detected_at,
                        metadata={
                            "carrier_code": "UNKNOWN",
                            "customer_tier": "UNKNOWN",
                            "record_type": rec_type,
                            "billed_amount_usd": f"{billed_usd:.2f}",
                        },
                    )
                )
                continue

            order = orders_by_id[inv_oid]
            carrier = order["carrier_code"]
            tier = order["customer_tier"]
            contracted_usd = Decimal(order["contracted_charge_usd"])

            # Customer refund claims are tracked as separate financial bucket, NOT carrier overcharges
            if rec_type == BillingRecordType.CUSTOMER_REFUND_CLAIM.value:
                continue

            # Cancelled shipment billed by carrier
            if order["order_status"] == ShipmentStatus.CANCELLED.value:
                exceptions.append(
                    _make_exception(
                        run_id=run_id,
                        category=ExceptionCategory.BILLING_OVERCHARGE,
                        subcategory="CANCELLED_SHIPMENT_BILLED",
                        severity=Severity.HIGH,
                        order_id=inv_oid,
                        invoice_id=inv_id,
                        source_record_ids=[order["source_record_id"], inv["source_record_id"]],
                        financial_impact_usd=billed_usd,
                        rule_id="RULE_BILL_002",
                        explanation=(
                            f"Invoice {inv_num} ({inv['source_record_id']}) billed ${billed_usd:.2f} "
                            f"({inv['billed_amount_raw']} @ {inv['fx_rate_to_usd']} FX) against "
                            f"CANCELLED order {inv_oid} ({carrier}, {tier})."
                        ),
                        detected_at=detected_at,
                        metadata={
                            "carrier_code": carrier,
                            "customer_tier": tier,
                            "billed_amount_usd": f"{billed_usd:.2f}",
                            "contracted_charge_usd": f"{contracted_usd:.2f}",
                        },
                    )
                )

            # Duplicate invoice detection (by invoice_number OR same order+type+USD amount)
            dup_key = (inv_oid, rec_type, f"{billed_usd:.2f}")
            prior_dup = seen_invoice_numbers.get(inv_num) or seen_charge_signatures.get(dup_key)
            if prior_dup is not None:
                exceptions.append(
                    _make_exception(
                        run_id=run_id,
                        category=ExceptionCategory.BILLING_OVERCHARGE,
                        subcategory="DUPLICATE_INVOICE",
                        severity=Severity.HIGH,
                        order_id=inv_oid,
                        invoice_id=inv_id,
                        source_record_ids=[
                            order["source_record_id"],
                            prior_dup["source_record_id"],
                            inv["source_record_id"],
                        ],
                        financial_impact_usd=billed_usd,
                        rule_id="RULE_BILL_003",
                        explanation=(
                            f"Duplicate carrier invoice {inv_num} ({inv['source_record_id']}) for "
                            f"${billed_usd:.2f} on order {inv_oid} ({carrier}); matches earlier "
                            f"invoice {prior_dup['invoice_number']} ({prior_dup['source_record_id']})."
                        ),
                        detected_at=detected_at,
                        metadata={
                            "carrier_code": carrier,
                            "customer_tier": tier,
                            "billed_amount_usd": f"{billed_usd:.2f}",
                            "contracted_charge_usd": f"{contracted_usd:.2f}",
                        },
                    )
                )
            else:
                seen_invoice_numbers[inv_num] = inv
                seen_charge_signatures[dup_key] = inv

            # Rate overcharge above configurable tolerance (skip cancelled, handled above)
            if order["order_status"] != ShipmentStatus.CANCELLED.value:
                threshold_usd = round_usd(
                    contracted_usd * (Decimal("1") + config.overcharge_tolerance_pct)
                )
                if billed_usd > threshold_usd:
                    overcharge_usd = round_usd(billed_usd - contracted_usd)
                    exceptions.append(
                        _make_exception(
                            run_id=run_id,
                            category=ExceptionCategory.BILLING_OVERCHARGE,
                            subcategory="RATE_OVERCHARGE",
                            severity=Severity.HIGH if overcharge_usd >= Decimal("150.00") else Severity.MEDIUM,
                            order_id=inv_oid,
                            invoice_id=inv_id,
                            source_record_ids=[order["source_record_id"], inv["source_record_id"]],
                            financial_impact_usd=overcharge_usd,
                            rule_id="RULE_BILL_001",
                            explanation=(
                                f"Invoice {inv_num} ({inv['source_record_id']}) billed ${billed_usd:.2f} "
                                f"({inv['billed_amount_raw']} -> USD @ {inv['fx_rate_to_usd']}) for "
                                f"order {inv_oid} ({carrier}, {tier}), exceeding contracted "
                                f"${contracted_usd:.2f} by ${overcharge_usd:.2f} "
                                f"(above {config.overcharge_tolerance_pct * 100:.0f}% tolerance of "
                                f"${threshold_usd:.2f})."
                            ),
                            detected_at=detected_at,
                            metadata={
                                "carrier_code": carrier,
                                "customer_tier": tier,
                                "billed_amount_usd": f"{billed_usd:.2f}",
                                "contracted_charge_usd": f"{contracted_usd:.2f}",
                                "overcharge_usd": f"{overcharge_usd:.2f}",
                            },
                        )
                    )

        # Persist idempotently
        for exc in exceptions:
            conn.execute(
                """
                INSERT OR IGNORE INTO exceptions (
                    exception_id, run_id, category, subcategory, severity,
                    order_id, invoice_id, source_record_ids, financial_impact_usd,
                    rule_id, explanation, metadata_json, detected_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    exc.exception_id,
                    exc.run_id,
                    exc.category.value,
                    exc.subcategory,
                    exc.severity.value,
                    exc.order_id,
                    exc.invoice_id,
                    json.dumps(list(exc.source_record_ids)),
                    f"{exc.financial_impact_usd:.2f}",
                    exc.rule_id,
                    exc.explanation,
                    canonical_json(exc.metadata),
                    exc.detected_at,
                ),
            )

    return exceptions
```

### `src/finance.py`

```python
"""Dynamic Decimal financial calculations and Pandas reporting views.

Strict anti-double-counting policy:
  - ``recoverable_overcharges_usd``: deduplicated per unique ``invoice_id``
    (if a single carrier invoice triggers both DUPLICATE_INVOICE and
    RATE_OVERCHARGE, only its maximum impact capped at billed_amount_usd is
    counted in recoverable exposure).
  - ``potential_sla_penalties_usd``: distinct SLA breach orders.
  - ``customer_refund_claims_usd``: normalized USD sum of
    ``CUSTOMER_REFUND_CLAIM`` billing records (separate from carrier charges).
  - ``orphan_invoice_exposure_usd``: unmatched invoices pending manual review.
  - ``gross_exposure_usd``: sum of the 4 disjoint buckets above.

No financial totals or KPIs are ever hardcoded.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path
from typing import Any

import pandas as pd

from src.db import get_connection
from src.models import BillingRecordType, ExceptionCategory, ShipmentStatus
from src.normalization import round_usd


ZERO = Decimal("0.00")


@dataclass(frozen=True)
class FinancialSummary:
    total_orders: int
    active_non_cancelled_orders: int
    total_tracking_events: int
    total_invoices: int
    total_quarantined: int
    sla_breach_orders: int
    sla_breach_rate_pct: Decimal
    recoverable_overcharges_usd: Decimal
    potential_sla_penalties_usd: Decimal
    customer_refund_claims_usd: Decimal
    orphan_invoice_exposure_usd: Decimal
    gross_exposure_usd: Decimal
    overcharge_count: int
    stalled_count: int
    orphan_or_conflict_count: int


def compute_financial_summary(db_path: Path) -> FinancialSummary:
    """Compute all dashboard KPIs dynamically from SQLite using Decimal."""
    with get_connection(db_path) as conn:
        total_orders = int(conn.execute("SELECT COUNT(*) FROM orders").fetchone()[0])
        active_orders = int(
            conn.execute(
                "SELECT COUNT(*) FROM orders WHERE order_status != ?",
                (ShipmentStatus.CANCELLED.value,),
            ).fetchone()[0]
        )
        total_events = int(conn.execute("SELECT COUNT(*) FROM tracking_events").fetchone()[0])
        total_invoices = int(conn.execute("SELECT COUNT(*) FROM invoices").fetchone()[0])
        total_quarantined = int(conn.execute("SELECT COUNT(*) FROM quarantine").fetchone()[0])

        exc_rows = conn.execute("SELECT * FROM exceptions").fetchall()
        refund_rows = conn.execute(
            "SELECT billed_amount_usd FROM invoices WHERE record_type = ?",
            (BillingRecordType.CUSTOMER_REFUND_CLAIM.value,),
        ).fetchall()
        inv_amounts = {
            r["invoice_id"]: Decimal(r["billed_amount_usd"])
            for r in conn.execute("SELECT invoice_id, billed_amount_usd FROM invoices").fetchall()
        }

    # Anti-double-count billing overcharges per unique invoice_id
    overcharge_by_invoice: dict[str, Decimal] = {}
    sla_by_order: dict[str, Decimal] = {}
    orphan_by_invoice: dict[str, Decimal] = {}
    overcharge_count = 0
    stalled_count = 0
    orphan_or_conflict_count = 0

    for row in exc_rows:
        cat = row["category"]
        impact = Decimal(row["financial_impact_usd"])
        oid = row["order_id"] or ""
        inv_id = row["invoice_id"] or ""

        if cat == ExceptionCategory.BILLING_OVERCHARGE.value:
            overcharge_count += 1
            if inv_id:
                cap = inv_amounts.get(inv_id, impact)
                effective = min(impact, cap)
                prev = overcharge_by_invoice.get(inv_id, ZERO)
                if effective > prev:
                    overcharge_by_invoice[inv_id] = effective
        elif cat == ExceptionCategory.SLA_BREACH.value:
            prev = sla_by_order.get(oid, ZERO)
            if impact > prev:
                sla_by_order[oid] = impact
        elif cat == ExceptionCategory.STALLED_SHIPMENT.value:
            stalled_count += 1
        elif cat == ExceptionCategory.ORPHAN_OR_CONFLICT.value:
            orphan_or_conflict_count += 1
            if row["subcategory"] == "ORPHAN_INVOICE" and inv_id:
                orphan_by_invoice[inv_id] = max(orphan_by_invoice.get(inv_id, ZERO), impact)

    recoverable_overcharges = round_usd(sum(overcharge_by_invoice.values(), ZERO))
    potential_sla_penalties = round_usd(sum(sla_by_order.values(), ZERO))
    customer_refund_claims = round_usd(
        sum((Decimal(r["billed_amount_usd"]) for r in refund_rows), ZERO)
    )
    orphan_invoice_exposure = round_usd(sum(orphan_by_invoice.values(), ZERO))
    gross_exposure = round_usd(
        recoverable_overcharges
        + potential_sla_penalties
        + customer_refund_claims
        + orphan_invoice_exposure
    )

    sla_breach_orders = len(sla_by_order)
    sla_rate = (
        round_usd((Decimal(sla_breach_orders) / Decimal(active_orders)) * Decimal("100"))
        if active_orders > 0
        else ZERO
    )

    return FinancialSummary(
        total_orders=total_orders,
        active_non_cancelled_orders=active_orders,
        total_tracking_events=total_events,
        total_invoices=total_invoices,
        total_quarantined=total_quarantined,
        sla_breach_orders=sla_breach_orders,
        sla_breach_rate_pct=sla_rate,
        recoverable_overcharges_usd=recoverable_overcharges,
        potential_sla_penalties_usd=potential_sla_penalties,
        customer_refund_claims_usd=customer_refund_claims,
        orphan_invoice_exposure_usd=orphan_invoice_exposure,
        gross_exposure_usd=gross_exposure,
        overcharge_count=overcharge_count,
        stalled_count=stalled_count,
        orphan_or_conflict_count=orphan_or_conflict_count,
    )


def load_exceptions_dataframe(db_path: Path) -> pd.DataFrame:
    """Load exceptions joined with authoritative ERP carrier & customer tier."""
    query = """
    SELECT
        e.exception_id,
        e.category,
        e.subcategory,
        e.severity,
        e.order_id,
        e.invoice_id,
        COALESCE(o.carrier_code, 'UNKNOWN') AS carrier_code,
        COALESCE(o.customer_tier, 'UNKNOWN') AS customer_tier,
        e.financial_impact_usd,
        e.rule_id,
        e.explanation,
        e.source_record_ids,
        e.metadata_json,
        e.detected_at
    FROM exceptions e
    LEFT JOIN orders o ON e.order_id = o.order_id
    ORDER BY CAST(e.financial_impact_usd AS REAL) DESC, e.exception_id ASC
    """
    with get_connection(db_path) as conn:
        rows = conn.execute(query).fetchall()

    records = [
        {
            "exception_id": r["exception_id"],
            "category": r["category"],
            "subcategory": r["subcategory"],
            "severity": r["severity"],
            "order_id": r["order_id"],
            "invoice_id": r["invoice_id"],
            "carrier_code": r["carrier_code"],
            "customer_tier": r["customer_tier"],
            "financial_impact_usd": Decimal(r["financial_impact_usd"]),
            "financial_impact_float": float(Decimal(r["financial_impact_usd"])),
            "rule_id": r["rule_id"],
            "explanation": r["explanation"],
            "source_record_ids": json.loads(r["source_record_ids"]),
            "metadata": json.loads(r["metadata_json"]),
            "detected_at": r["detected_at"],
        }
        for r in rows
    ]
    return pd.DataFrame(records)


def breakdown_by_exception_type(db_path: Path) -> pd.DataFrame:
    """Dollar impact grouped by exception category using exact Decimal sums."""
    df = load_exceptions_dataframe(db_path)
    if df.empty:
        return pd.DataFrame(columns=["category", "count", "impact_usd"])
    rows = []
    for category, group in df.groupby("category", sort=True):
        total = round_usd(sum(group["financial_impact_usd"].tolist(), ZERO))
        rows.append(
            {
                "category": category,
                "count": int(len(group)),
                "impact_usd": f"{total:.2f}",
                "impact_float": float(total),
            }
        )
    return pd.DataFrame(rows).sort_values("impact_float", ascending=False).reset_index(drop=True)


def breakdown_by_carrier(db_path: Path) -> pd.DataFrame:
    """Dollar impact grouped by authoritative ERP carrier code."""
    df = load_exceptions_dataframe(db_path)
    if df.empty:
        return pd.DataFrame(columns=["carrier_code", "count", "impact_usd"])
    rows = []
    for carrier, group in df.groupby("carrier_code", sort=True):
        total = round_usd(sum(group["financial_impact_usd"].tolist(), ZERO))
        rows.append(
            {
                "carrier_code": carrier,
                "count": int(len(group)),
                "impact_usd": f"{total:.2f}",
                "impact_float": float(total),
            }
        )
    return pd.DataFrame(rows).sort_values("impact_float", ascending=False).reset_index(drop=True)


def rank_top_fixes(db_path: Path, top_n: int = 3) -> list[dict[str, Any]]:
    """Rank the highest-value operational fixes using deduplicated Decimal totals."""
    with get_connection(db_path) as conn:
        exc_rows = conn.execute("SELECT * FROM exceptions").fetchall()
        inv_amounts = {
            r["invoice_id"]: Decimal(r["billed_amount_usd"])
            for r in conn.execute("SELECT invoice_id, billed_amount_usd FROM invoices").fetchall()
        }

    # Group deduplicated dollar value by actionable fix bucket
    buckets: dict[str, dict[str, Any]] = {
        "Automated Pre-Payment Invoice Audit": {
            "description": (
                "Enforce pre-payment checks against ERP contracted rates (2% tolerance), "
                "duplicate invoice signatures, and cancelled-order status before paying carriers."
            ),
            "invoices": {},
            "orders": set(),
        },
        "Enterprise & High-Risk SLA Intervention": {
            "description": (
                "Trigger proactive escalation alerts for shipments approaching promised delivery "
                "windows and stalled >48h, prioritizing Enterprise tier orders."
            ),
            "orders": {},
            "order_set": set(),
        },
        "Order-ID Validation & ERP-Billing Reconciliation Gate": {
            "description": (
                "Reject or hold orphan carrier invoices lacking a valid ERP order ID and "
                "reconcile missing carrier codes before billing settlement."
            ),
            "invoices": {},
            "orders": set(),
        },
    }

    for row in exc_rows:
        cat = row["category"]
        sub = row["subcategory"]
        impact = Decimal(row["financial_impact_usd"])
        inv_id = row["invoice_id"] or ""
        oid = row["order_id"] or ""

        if cat == ExceptionCategory.BILLING_OVERCHARGE.value and inv_id:
            cap = inv_amounts.get(inv_id, impact)
            effective = min(impact, cap)
            b = buckets["Automated Pre-Payment Invoice Audit"]
            b["invoices"][inv_id] = max(b["invoices"].get(inv_id, ZERO), effective)
            if oid:
                b["orders"].add(oid)
        elif cat == ExceptionCategory.SLA_BREACH.value and oid:
            b = buckets["Enterprise & High-Risk SLA Intervention"]
            b["orders"][oid] = max(b["orders"].get(oid, ZERO), impact)
            b["order_set"].add(oid)
        elif sub == "ORPHAN_INVOICE" and inv_id:
            b = buckets["Order-ID Validation & ERP-Billing Reconciliation Gate"]
            b["invoices"][inv_id] = max(b["invoices"].get(inv_id, ZERO), impact)
            if oid:
                b["orders"].add(oid)

    ranked = []
    for title, data in buckets.items():
        if "invoices" in data:
            total = round_usd(sum(data["invoices"].values(), ZERO))
            count = len(data["invoices"])
        else:
            total = round_usd(sum(data["orders"].values(), ZERO))
            count = len(data["orders"])
        ranked.append(
            {
                "fix_title": title,
                "estimated_value_usd": total,
                "record_count": count,
                "description": data["description"],
            }
        )

    ranked.sort(key=lambda x: x["estimated_value_usd"], reverse=True)
    return ranked[:top_n]


def get_side_by_side_evidence(db_path: Path, order_id: str | None, invoice_id: str | None = None) -> dict[str, Any]:
    """Fetch ERP order, tracking events, and billing records side by side."""
    with get_connection(db_path) as conn:
        order_row = None
        if order_id:
            r = conn.execute("SELECT * FROM orders WHERE order_id = ?", (order_id,)).fetchone()
            order_row = dict(r) if r else None

        tracking_rows: list[dict[str, Any]] = []
        if order_id:
            tracking_rows = [
                dict(r)
                for r in conn.execute(
                    """
                    SELECT event_id, source_record_id, order_id, event_status,
                           event_timestamp, location, ingested_at, is_out_of_order
                    FROM tracking_events
                    WHERE order_id = ?
                    ORDER BY event_timestamp ASC, event_id ASC
                    """,
                    (order_id,),
                ).fetchall()
            ]

        invoice_rows: list[dict[str, Any]] = []
        if order_id:
            invoice_rows = [
                dict(r)
                for r in conn.execute(
                    "SELECT * FROM invoices WHERE order_id = ? ORDER BY issued_at ASC",
                    (order_id,),
                ).fetchall()
            ]
        elif invoice_id:
            invoice_rows = [
                dict(r)
                for r in conn.execute(
                    "SELECT * FROM invoices WHERE invoice_id = ?",
                    (invoice_id,),
                ).fetchall()
            ]

        quarantine_rows: list[dict[str, Any]] = []
        if order_id:
            all_q = conn.execute("SELECT * FROM quarantine").fetchall()
            for q in all_q:
                if order_id in q["raw_payload"]:
                    quarantine_rows.append(dict(q))

    return {
        "order": order_row,
        "tracking_events": tracking_rows,
        "invoices": invoice_rows,
        "quarantine_matches": quarantine_rows,
    }


def load_quarantine_dataframe(db_path: Path) -> pd.DataFrame:
    """Return all quarantined records for ops visibility."""
    with get_connection(db_path) as conn:
        rows = conn.execute(
            """
            SELECT quarantine_id, source_table, source_record_id,
                   failure_reason, raw_payload, quarantined_at
            FROM quarantine
            ORDER BY source_table, source_record_id
            """
        ).fetchall()
    return pd.DataFrame([dict(r) for r in rows])
```

### `src/diagnosis.py`

```python
"""Part C: Deterministic plain-English diagnosis, emails, and grounding check.

No LLM is used. Every ID, timestamp, and USD amount is pulled directly from
SQLite and verified by ``verify_text_against_db`` to guarantee zero mismatch.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path
from typing import Any

from src.db import get_connection
from src.models import ExceptionCategory


DOLLAR_RE = re.compile(r"\$([0-9]{1,3}(?:,[0-9]{3})*\.[0-9]{2})")
ORDER_ID_RE = re.compile(r"\bORD-[A-Z0-9-]+\b")
INVOICE_NUM_RE = re.compile(r"\b(?:INV|CLM)-[A-Z0-9-]+\b")


@dataclass(frozen=True)
class GroundingResult:
    is_grounded: bool
    checked_order_ids: tuple[str, ...]
    checked_invoice_numbers: tuple[str, ...]
    checked_amounts: tuple[str, ...]
    unmatched_order_ids: tuple[str, ...]
    unmatched_invoice_numbers: tuple[str, ...]
    unmatched_amounts: tuple[str, ...]


def generate_top_3_root_causes(db_path: Path) -> list[dict[str, Any]]:
    """Produce plain-English root-cause narratives for the top 3 exceptions."""
    with get_connection(db_path) as conn:
        top_rows = conn.execute(
            """
            SELECT e.*, COALESCE(o.carrier_code, 'UNKNOWN') AS carrier_code,
                   COALESCE(o.customer_tier, 'UNKNOWN') AS customer_tier,
                   o.promised_delivery_at, o.contracted_charge_usd, o.order_status
            FROM exceptions e
            LEFT JOIN orders o ON e.order_id = o.order_id
            ORDER BY CAST(e.financial_impact_usd AS REAL) DESC, e.exception_id ASC
            LIMIT 3
            """
        ).fetchall()

        results: list[dict[str, Any]] = []
        for row in top_rows:
            oid = row["order_id"] or "N/A"
            inv_id = row["invoice_id"]
            inv = (
                conn.execute("SELECT * FROM invoices WHERE invoice_id = ?", (inv_id,)).fetchone()
                if inv_id
                else None
            )
            latest_ev = (
                conn.execute(
                    """
                    SELECT event_status, event_timestamp, location
                    FROM tracking_events
                    WHERE order_id = ?
                    ORDER BY event_timestamp DESC
                    LIMIT 1
                    """,
                    (oid,),
                ).fetchone()
                if row["order_id"]
                else None
            )

            impact = Decimal(row["financial_impact_usd"])
            inv_amt_str = f"${Decimal(inv['billed_amount_usd']):,.2f}" if inv else "$0.00"
            contracted_str = (
                f"${Decimal(row['contracted_charge_usd']):,.2f}"
                if row["contracted_charge_usd"] is not None
                else "N/A"
            )
            ts_context = (
                f"latest tracking event {latest_ev['event_status']} at {latest_ev['event_timestamp']}"
                if latest_ev
                else f"detected at {row['detected_at']}"
            )
            promised = row["promised_delivery_at"] or "N/A"
            inv_label = inv["invoice_number"] if inv else "N/A"

            summary = (
                f"Order {oid} ({row['carrier_code']}, {row['customer_tier']}) triggered "
                f"{row['category']} / {row['subcategory']} with a financial impact of "
                f"${impact:,.2f}. Invoice {inv_label} billed {inv_amt_str} against a "
                f"contracted charge of {contracted_str}. Timeline: promised delivery "
                f"{promised}; {ts_context}. Rule {row['rule_id']}: {row['explanation']}"
            )
            results.append(
                {
                    "exception_id": row["exception_id"],
                    "order_id": oid,
                    "invoice_number": inv_label,
                    "category": row["category"],
                    "subcategory": row["subcategory"],
                    "carrier_code": row["carrier_code"],
                    "impact_usd": f"{impact:.2f}",
                    "narrative": summary,
                }
            )
    return results


def generate_customer_and_carrier_emails(db_path: Path) -> dict[str, str]:
    """Generate 2 ready-to-send emails grounded strictly in SQLite data."""
    with get_connection(db_path) as conn:
        # 1. Carrier dispute notice: highest-value billing overcharge exception
        billing = conn.execute(
            """
            SELECT e.*, o.carrier_code, o.contracted_charge_usd,
                   i.invoice_number, i.billed_amount_usd, i.issued_at
            FROM exceptions e
            JOIN orders o ON e.order_id = o.order_id
            JOIN invoices i ON e.invoice_id = i.invoice_id
            WHERE e.category = ?
            ORDER BY CAST(e.financial_impact_usd AS REAL) DESC, e.exception_id ASC
            LIMIT 1
            """,
            (ExceptionCategory.BILLING_OVERCHARGE.value,),
        ).fetchone()

        # 2. Customer update: highest-value SLA breach exception
        sla = conn.execute(
            """
            SELECT e.*, o.carrier_code, o.customer_tier, o.promised_delivery_at,
                   o.contracted_charge_usd
            FROM exceptions e
            JOIN orders o ON e.order_id = o.order_id
            WHERE e.category = ?
            ORDER BY CAST(e.financial_impact_usd AS REAL) DESC, e.exception_id ASC
            LIMIT 1
            """,
            (ExceptionCategory.SLA_BREACH.value,),
        ).fetchone()

    if billing is not None:
        billed = Decimal(billing["billed_amount_usd"])
        contracted = Decimal(billing["contracted_charge_usd"])
        dispute = Decimal(billing["financial_impact_usd"])
        carrier_email = (
            f"Subject: Billing Dispute Notice — {billing['invoice_number']} / {billing['order_id']}\n\n"
            f"Hello {billing['carrier_code']} Billing Team,\n\n"
            f"During our automated freight reconciliation on {billing['detected_at']}, "
            f"we flagged invoice {billing['invoice_number']} (issued {billing['issued_at']}) "
            f"for order {billing['order_id']}.\n\n"
            f"  - Issue Type: {billing['subcategory']}\n"
            f"  - Billed Amount (USD): ${billed:,.2f}\n"
            f"  - Contracted Charge (USD): ${contracted:,.2f}\n"
            f"  - Disputed Amount (USD): ${dispute:,.2f}\n\n"
            f"Reason: {billing['explanation']}\n\n"
            f"Please review and issue a credit note for ${dispute:,.2f} or provide "
            f"supporting rate documentation within 5 business days.\n\n"
            f"Regards,\nSwiftShip Operations Finance"
        )
    else:
        carrier_email = "No billing overcharge exception found to dispute."

    if sla is not None:
        penalty = Decimal(sla["financial_impact_usd"])
        customer_email = (
            f"Subject: Shipment SLA Update — Order {sla['order_id']}\n\n"
            f"Hello,\n\n"
            f"We are writing with a proactive update regarding your {sla['customer_tier']} "
            f"shipment, order {sla['order_id']}, handled by {sla['carrier_code']}.\n\n"
            f"  - Promised Delivery: {sla['promised_delivery_at']}\n"
            f"  - Status Note: {sla['subcategory']}\n"
            f"  - Estimated Synthetic SLA Credit Review: ${penalty:,.2f}\n\n"
            f"Details: {sla['explanation']}\n\n"
            f"Our operations team has flagged this shipment for priority monitoring and "
            f"will follow up with your final delivery confirmation.\n\n"
            f"Regards,\nSwiftShip Customer Operations"
        )
    else:
        customer_email = "No SLA breach exception found for customer update."

    return {
        "carrier_dispute_email": carrier_email,
        "customer_update_email": customer_email,
    }


def verify_text_against_db(db_path: Path, text: str) -> GroundingResult:
    """Verify every order ID, invoice number, and dollar figure exists in SQLite."""
    with get_connection(db_path) as conn:
        valid_orders = {
            r[0] for r in conn.execute("SELECT order_id FROM orders").fetchall()
        } | {
            r[0]
            for r in conn.execute(
                "SELECT order_id FROM exceptions WHERE order_id IS NOT NULL"
            ).fetchall()
        }
        valid_invoices = {
            r[0] for r in conn.execute("SELECT invoice_number FROM invoices").fetchall()
        }
        valid_amounts: set[str] = set()
        for table, col in (
            ("orders", "contracted_charge_usd"),
            ("invoices", "billed_amount_usd"),
            ("exceptions", "financial_impact_usd"),
        ):
            for r in conn.execute(f"SELECT {col} FROM {table}").fetchall():
                val = Decimal(r[0])
                valid_amounts.add(f"{val:,.2f}")
                valid_amounts.add(f"{val:.2f}")

    found_orders = tuple(sorted(set(ORDER_ID_RE.findall(text))))
    found_invoices = tuple(sorted(set(INVOICE_NUM_RE.findall(text))))
    found_amounts = tuple(sorted(set(DOLLAR_RE.findall(text))))

    unmatched_orders = tuple(o for o in found_orders if o not in valid_orders)
    unmatched_invoices = tuple(i for i in found_invoices if i not in valid_invoices)
    unmatched_amounts = tuple(a for a in found_amounts if a not in valid_amounts)

    is_grounded = not (unmatched_orders or unmatched_invoices or unmatched_amounts)
    return GroundingResult(
        is_grounded=is_grounded,
        checked_order_ids=found_orders,
        checked_invoice_numbers=found_invoices,
        checked_amounts=found_amounts,
        unmatched_order_ids=unmatched_orders,
        unmatched_invoice_numbers=unmatched_invoices,
        unmatched_amounts=unmatched_amounts,
    )
```

### `src/pipeline.py`

```python
"""End-to-end CLI pipeline orchestrator for SwiftShip Recon."""

from __future__ import annotations

from src.config import ReconciliationConfig
from src.data_generator import generate_synthetic_dataset
from src.finance import compute_financial_summary, rank_top_fixes
from src.ingestion import ingest_from_directory
from src.reconciliation import run_reconciliation


def run_full_pipeline(
    config: ReconciliationConfig | None = None,
    *,
    regenerate_data: bool = True,
) -> dict[str, object]:
    """Generate deterministic data, ingest idempotently, reconcile, and summarize."""
    cfg = config or ReconciliationConfig()
    if regenerate_data or not (cfg.synthetic_dir / "erp_orders.json").exists():
        generate_synthetic_dataset(cfg)

    ingest_stats = ingest_from_directory(cfg)
    exceptions = run_reconciliation(cfg, run_id=str(ingest_stats["run_id"]))
    summary = compute_financial_summary(cfg.db_path)
    top_fixes = rank_top_fixes(cfg.db_path, top_n=3)

    return {
        "ingest_stats": ingest_stats,
        "exception_count": len(exceptions),
        "summary": summary,
        "top_fixes": top_fixes,
    }


if __name__ == "__main__":
    result = run_full_pipeline(regenerate_data=True)
    summary = result["summary"]
    print("SwiftShip Recon pipeline completed.")
    print(f"  Orders normalized : {summary.total_orders}")
    print(f"  Tracking events   : {summary.total_tracking_events}")
    print(f"  Billing records   : {summary.total_invoices}")
    print(f"  Quarantined rows  : {summary.total_quarantined}")
    print(f"  Exceptions raised : {result['exception_count']}")
    print(f"  Recoverable overcharges : ${summary.recoverable_overcharges_usd:,.2f}")
    print(f"  Potential SLA penalties : ${summary.potential_sla_penalties_usd:,.2f}")
    print(f"  Customer refund claims  : ${summary.customer_refund_claims_usd:,.2f}")
    print(f"  Orphan invoice exposure : ${summary.orphan_invoice_exposure_usd:,.2f}")
    print(f"  Gross exposure (disjoint): ${summary.gross_exposure_usd:,.2f}")
```

### `tests/conftest.py`

```python
"""Shared Pytest fixtures using isolated temporary SQLite databases."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

import pytest

from src.config import ReconciliationConfig
from src.db import init_db


FIXED_AS_OF = datetime(2026, 12, 30, 12, 0, 0, tzinfo=timezone.utc)


@pytest.fixture
def test_config(tmp_path: Path) -> ReconciliationConfig:
    """Return an isolated ReconciliationConfig backed by a temp directory."""
    cfg = ReconciliationConfig(
        db_path=tmp_path / "test_recon.db",
        synthetic_dir=tmp_path / "synthetic",
        seed=42,
        as_of=FIXED_AS_OF,
    )
    init_db(cfg.db_path)
    return cfg
```

### `tests/test_normalization.py`

```python
"""Tests for date, currency, status, and Decimal normalization."""

from __future__ import annotations

from decimal import Decimal

import pytest

from src.config import DEFAULT_FX_RATES_TO_USD
from src.models import BillingRecordType, ShipmentStatus
from src.normalization import (
    normalize_billing_record_type,
    normalize_status,
    parse_currency_amount,
    parse_timestamp_utc,
)


@pytest.mark.parametrize(
    "raw_value,expected",
    [
        ("2026-12-20T10:30:00Z", "2026-12-20T10:30:00Z"),
        ("20/12/2026 10:30", "2026-12-20T10:30:00Z"),
        ("12-20-2026 10:30", "2026-12-20T10:30:00Z"),
        (1797762600, "2026-12-20T10:30:00Z"),
    ],
)
def test_parse_mixed_timestamps_to_utc(raw_value: object, expected: str) -> None:
    assert parse_timestamp_utc(raw_value) == expected


def test_parse_invalid_timestamp_raises() -> None:
    with pytest.raises(ValueError, match="Unparseable timestamp"):
        parse_timestamp_utc("NOT-A-DATE")


def test_currency_normalization_uses_exact_decimal() -> None:
    raw, curr, rate, usd = parse_currency_amount("EUR 100.00", "EUR", DEFAULT_FX_RATES_TO_USD)
    assert raw == "EUR 100.00"
    assert curr == "EUR"
    assert rate == Decimal("1.0850")
    assert usd == Decimal("108.50")

    _, curr_gbp, _, usd_gbp = parse_currency_amount("£200.00", None, DEFAULT_FX_RATES_TO_USD)
    assert curr_gbp == "GBP"
    assert usd_gbp == Decimal("253.00")

    _, curr_inr, _, usd_inr = parse_currency_amount("₹10,000.00", "INR", DEFAULT_FX_RATES_TO_USD)
    assert curr_inr == "INR"
    assert usd_inr == Decimal("120.00")


def test_unsupported_currency_raises() -> None:
    with pytest.raises(ValueError, match="Unsupported currency"):
        parse_currency_amount("JPY 50000", "JPY", DEFAULT_FX_RATES_TO_USD)


def test_status_and_billing_type_normalization() -> None:
    assert normalize_status("OutForDelivery") == ShipmentStatus.OUT_FOR_DELIVERY
    assert normalize_status("delayed") == ShipmentStatus.DELAYED
    assert normalize_billing_record_type("CUSTOMER_REFUND_CLAIM") == BillingRecordType.CUSTOMER_REFUND_CLAIM
    assert normalize_billing_record_type("") == BillingRecordType.CARRIER_CHARGE
```

### `tests/test_ingestion_idempotency.py`

```python
"""Tests for idempotent ingestion, duplicate ERP rows, webhooks, and missing carriers."""

from __future__ import annotations

import json

from src.config import ReconciliationConfig
from src.db import get_connection
from src.ingestion import ingest_batches


def _sample_erp(order_id: str = "ORD-1", src_id: str = "ERP-1", carrier: str = "APEX_FREIGHT", charge: str = "500.00") -> dict:
    return {
        "source_record_id": src_id,
        "order_id": order_id,
        "customer_id": "CUST-1",
        "customer_tier": "Enterprise",
        "carrier_code": carrier,
        "origin": "New York, US",
        "destination": "Miami, US",
        "order_status": "InTransit",
        "promised_delivery_at": "2026-12-28T12:00:00Z",
        "contracted_charge": charge,
        "currency": "USD",
        "created_at": "2026-12-24T12:00:00Z",
    }


def _sample_event(event_id: str = "EVT-1", order_id: str = "ORD-1") -> dict:
    return {
        "source_record_id": f"TRK-{event_id}",
        "event_id": event_id,
        "order_id": order_id,
        "event_status": "PickedUp",
        "event_timestamp": "2026-12-24T16:00:00Z",
        "location": "New York, US",
        "ingested_at": "2026-12-24T16:05:00Z",
    }


def test_ingestion_is_idempotent_on_replay(test_config: ReconciliationConfig) -> None:
    erp = [_sample_erp()]
    events = [_sample_event()]
    invoices = [
        {
            "source_record_id": "BIL-1",
            "invoice_number": "INV-1",
            "order_id": "ORD-1",
            "record_type": "CARRIER_CHARGE",
            "billed_amount": "$500.00",
            "currency": "USD",
            "issued_at": "2026-12-25T12:00:00Z",
            "invoice_status": "OPEN",
        }
    ]

    first = ingest_batches(test_config, erp, events, invoices)
    second = ingest_batches(test_config, erp, events, invoices)

    assert first["orders_normalized_new"] == 1
    assert second["orders_normalized_new"] == 0
    assert second["events_normalized_new"] == 0
    assert second["invoices_normalized_new"] == 0

    with get_connection(test_config.db_path) as conn:
        assert conn.execute("SELECT COUNT(*) FROM orders").fetchone()[0] == 1
        assert conn.execute("SELECT COUNT(*) FROM tracking_events").fetchone()[0] == 1
        assert conn.execute("SELECT COUNT(*) FROM invoices").fetchone()[0] == 1
        dup_count = conn.execute("SELECT duplicate_count FROM raw_orders").fetchone()[0]
        assert dup_count == 1


def test_duplicate_erp_exact_and_conflicting_are_quarantined(test_config: ReconciliationConfig) -> None:
    canonical = _sample_erp(order_id="ORD-10", src_id="ERP-10", charge="500.00")
    exact_dup = dict(canonical)
    conflict_dup = _sample_erp(order_id="ORD-10", src_id="ERP-10-DUP", charge="999.00")

    ingest_batches(test_config, [canonical, exact_dup, conflict_dup], [], [])

    with get_connection(test_config.db_path) as conn:
        orders = conn.execute("SELECT * FROM orders").fetchall()
        assert len(orders) == 1
        assert orders[0]["contracted_charge_usd"] == "500.00"

        reasons = [r["failure_reason"] for r in conn.execute("SELECT failure_reason FROM quarantine").fetchall()]
        assert any("duplicate_erp_exact" in r for r in reasons)
        assert any("duplicate_erp_order_id_conflict" in r for r in reasons)

        # Original payload preserved in quarantine
        q_row = conn.execute(
            "SELECT raw_payload FROM quarantine WHERE failure_reason LIKE 'duplicate_erp_order_id_conflict%'"
        ).fetchone()
        assert json.loads(q_row["raw_payload"])["contracted_charge"] == "999.00"


def test_duplicate_webhook_and_missing_carrier_code_quarantined(test_config: ReconciliationConfig) -> None:
    erp = [_sample_erp(order_id="ORD-NO-CARRIER", src_id="ERP-NC", carrier="")]
    ev = _sample_event(event_id="EVT-DUP", order_id="ORD-NO-CARRIER")

    ingest_batches(test_config, erp, [ev, dict(ev)], [])

    with get_connection(test_config.db_path) as conn:
        assert conn.execute("SELECT COUNT(*) FROM orders").fetchone()[0] == 0
        assert conn.execute("SELECT COUNT(*) FROM tracking_events").fetchone()[0] == 1

        q_reasons = [r["failure_reason"] for r in conn.execute("SELECT failure_reason FROM quarantine").fetchall()]
        assert "missing_carrier_code" in q_reasons
        assert "duplicate_tracking_webhook_exact" in q_reasons
```

### `tests/test_sla_breach.py`

```python
"""Tests for SLA breach detection (delivered late & undelivered past deadline)."""

from __future__ import annotations

from decimal import Decimal

from src.config import ReconciliationConfig
from src.ingestion import ingest_batches
from src.models import ExceptionCategory
from src.reconciliation import run_reconciliation


def _order(order_id: str, tier: str, status: str, promised: str, charge: str = "1000.00") -> dict:
    return {
        "source_record_id": f"ERP-{order_id}",
        "order_id": order_id,
        "customer_id": "CUST-1",
        "customer_tier": tier,
        "carrier_code": "APEX_FREIGHT",
        "origin": "Chicago, US",
        "destination": "Boston, US",
        "order_status": status,
        "promised_delivery_at": promised,
        "contracted_charge": charge,
        "currency": "USD",
        "created_at": "2026-12-20T12:00:00Z",
    }


def test_enterprise_vs_standard_late_delivery_penalties(test_config: ReconciliationConfig) -> None:
    erp = [
        _order("ORD-ENT", "Enterprise", "Delivered", "2026-12-25T12:00:00Z", "1000.00"),
        _order("ORD-STD", "Standard", "Delivered", "2026-12-25T12:00:00Z", "1000.00"),
        _order("ORD-ONTIME", "Enterprise", "Delivered", "2026-12-26T12:00:00Z", "1000.00"),
    ]
    # Both late orders delivered 12h late -> ceil(12/24)=1 day late
    # Enterprise: 5% base + 5%*1 = 10% = $100.00
    # Standard: 2% base + 2%*1 = 4% = $40.00
    events = [
        {
            "source_record_id": "TRK-1",
            "event_id": "EVT-1",
            "order_id": "ORD-ENT",
            "event_status": "Delivered",
            "event_timestamp": "2026-12-26T00:00:00Z",
            "location": "Boston, US",
            "ingested_at": "2026-12-26T00:05:00Z",
        },
        {
            "source_record_id": "TRK-2",
            "event_id": "EVT-2",
            "order_id": "ORD-STD",
            "event_status": "Delivered",
            "event_timestamp": "2026-12-26T00:00:00Z",
            "location": "Boston, US",
            "ingested_at": "2026-12-26T00:05:00Z",
        },
        {
            "source_record_id": "TRK-3",
            "event_id": "EVT-3",
            "order_id": "ORD-ONTIME",
            "event_status": "Delivered",
            "event_timestamp": "2026-12-26T10:00:00Z",
            "location": "Boston, US",
            "ingested_at": "2026-12-26T10:05:00Z",
        },
    ]

    ingest_batches(test_config, erp, events, [])
    excs = [e for e in run_reconciliation(test_config) if e.category == ExceptionCategory.SLA_BREACH]
    by_order = {e.order_id: e for e in excs}

    assert set(by_order.keys()) == {"ORD-ENT", "ORD-STD"}
    assert by_order["ORD-ENT"].financial_impact_usd == Decimal("100.00")
    assert by_order["ORD-STD"].financial_impact_usd == Decimal("40.00")


def test_undelivered_past_deadline_and_cancelled_exclusion(test_config: ReconciliationConfig) -> None:
    erp = [
        _order("ORD-OPEN-LATE", "Enterprise", "InTransit", "2026-12-28T12:00:00Z", "1000.00"),
        _order("ORD-CANCELLED", "Enterprise", "Cancelled", "2026-12-20T12:00:00Z", "1000.00"),
    ]
    ingest_batches(test_config, erp, [], [])
    excs = [e for e in run_reconciliation(test_config) if e.category == ExceptionCategory.SLA_BREACH]
    assert len(excs) == 1
    assert excs[0].order_id == "ORD-OPEN-LATE"
    assert excs[0].subcategory == "UNDELIVERED_PAST_DEADLINE_ENTERPRISE"
    # as_of=2026-12-30T12:00Z -> 48h late -> 2 days -> 5% + 10% = 15% = $150.00
    assert excs[0].financial_impact_usd == Decimal("150.00")
```

### `tests/test_billing_overcharge.py`

```python
"""Tests for billing overcharges, 2% tolerance, cancelled, duplicate, and refunds."""

from __future__ import annotations

from decimal import Decimal

from src.config import ReconciliationConfig
from src.finance import compute_financial_summary
from src.ingestion import ingest_batches
from src.models import ExceptionCategory
from src.reconciliation import run_reconciliation


def _order(order_id: str, status: str = "Delivered", charge: str = "1000.00") -> dict:
    return {
        "source_record_id": f"ERP-{order_id}",
        "order_id": order_id,
        "customer_id": "CUST-1",
        "customer_tier": "Standard",
        "carrier_code": "NORTHSTAR_LOG",
        "origin": "Dallas, US",
        "destination": "Denver, US",
        "order_status": status,
        "promised_delivery_at": "2026-12-31T12:00:00Z",
        "contracted_charge": charge,
        "currency": "USD",
        "created_at": "2026-12-20T12:00:00Z",
    }


def _inv(
    src_id: str,
    inv_num: str,
    order_id: str,
    amount: str,
    currency: str = "USD",
    record_type: str = "CARRIER_CHARGE",
) -> dict:
    return {
        "source_record_id": src_id,
        "invoice_number": inv_num,
        "order_id": order_id,
        "record_type": record_type,
        "billed_amount": amount,
        "currency": currency,
        "issued_at": "2026-12-25T12:00:00Z",
        "invoice_status": "OPEN",
    }


def test_tolerance_boundary_fx_and_refund_separation(test_config: ReconciliationConfig) -> None:
    erp = [
        _order("ORD-EXACT-2", charge="1000.00"),
        _order("ORD-OVER-EUR", charge="1000.00"),
        _order("ORD-CANCEL", status="Cancelled", charge="400.00"),
        _order("ORD-DUP", charge="500.00"),
        _order("ORD-REFUND", charge="600.00"),
    ]
    invoices = [
        # Exactly 2.00% over -> MUST NOT be flagged
        _inv("BIL-1", "INV-1", "ORD-EXACT-2", "$1,020.00"),
        # EUR 1000 @ 1.0850 = $1,085.00 -> overcharge $85.00 (>2%)
        _inv("BIL-2", "INV-2", "ORD-OVER-EUR", "EUR 1000.00", currency="EUR"),
        # Cancelled order billed $400.00
        _inv("BIL-3", "INV-3", "ORD-CANCEL", "$400.00"),
        # Duplicate invoice for ORD-DUP
        _inv("BIL-4A", "INV-4A", "ORD-DUP", "$500.00"),
        _inv("BIL-4B", "INV-4B", "ORD-DUP", "$500.00"),
        # Customer refund claim must be tracked SEPARATELY from carrier overcharges
        _inv("BIL-5", "CLM-5", "ORD-REFUND", "$90.00", record_type="CUSTOMER_REFUND_CLAIM"),
    ]

    ingest_batches(test_config, erp, [], invoices)
    excs = run_reconciliation(test_config)
    billing_excs = [e for e in excs if e.category == ExceptionCategory.BILLING_OVERCHARGE]
    subcats = {e.subcategory for e in billing_excs}

    assert subcats == {"RATE_OVERCHARGE", "CANCELLED_SHIPMENT_BILLED", "DUPLICATE_INVOICE"}
    assert all(e.order_id != "ORD-EXACT-2" for e in billing_excs)
    assert all(e.order_id != "ORD-REFUND" for e in billing_excs)

    summary = compute_financial_summary(test_config.db_path)
    # 85.00 + 400.00 + 500.00 = 985.00
    assert summary.recoverable_overcharges_usd == Decimal("985.00")
    assert summary.customer_refund_claims_usd == Decimal("90.00")
    assert summary.gross_exposure_usd == Decimal("1075.00")
```

### `tests/test_stalled_shipment.py`

```python
"""Tests for stalled shipment (>48h) and out-of-order tracking events."""

from __future__ import annotations

from src.config import ReconciliationConfig
from src.db import get_connection
from src.ingestion import ingest_batches
from src.models import ExceptionCategory
from src.reconciliation import run_reconciliation


def _order(order_id: str) -> dict:
    return {
        "source_record_id": f"ERP-{order_id}",
        "order_id": order_id,
        "customer_id": "CUST-1",
        "customer_tier": "Standard",
        "carrier_code": "BLUEWAY_EXPRESS",
        "origin": "Atlanta, US",
        "destination": "Seattle, US",
        "order_status": "InTransit",
        "promised_delivery_at": "2027-01-05T12:00:00Z",
        "contracted_charge": "500.00",
        "currency": "USD",
        "created_at": "2026-12-25T12:00:00Z",
    }


def test_stalled_threshold_and_out_of_order_resolution(test_config: ReconciliationConfig) -> None:
    erp = [_order("ORD-EXACT-48"), _order("ORD-STALLED"), _order("ORD-OOO")]
    events = [
        # Exactly 48h old relative to as_of (2026-12-30T12:00Z) -> NOT stalled
        {
            "source_record_id": "TRK-1",
            "event_id": "EVT-1",
            "order_id": "ORD-EXACT-48",
            "event_status": "InTransit",
            "event_timestamp": "2026-12-28T12:00:00Z",
            "location": "Memphis Hub",
            "ingested_at": "2026-12-28T12:05:00Z",
        },
        # 48h 1m old -> STALLED
        {
            "source_record_id": "TRK-2",
            "event_id": "EVT-2",
            "order_id": "ORD-STALLED",
            "event_status": "InTransit",
            "event_timestamp": "2026-12-28T11:59:00Z",
            "location": "Louisville Hub",
            "ingested_at": "2026-12-28T12:05:00Z",
        },
        # Out-of-order: recent event ingested FIRST, older event ingested LATER -> NOT stalled
        {
            "source_record_id": "TRK-3A",
            "event_id": "EVT-3A",
            "order_id": "ORD-OOO",
            "event_status": "InTransit",
            "event_timestamp": "2026-12-30T08:00:00Z",
            "location": "Oakland Hub",
            "ingested_at": "2026-12-30T08:05:00Z",
        },
        {
            "source_record_id": "TRK-3B",
            "event_id": "EVT-3B",
            "order_id": "ORD-OOO",
            "event_status": "PickedUp",
            "event_timestamp": "2026-12-26T08:00:00Z",
            "location": "Atlanta, US",
            "ingested_at": "2026-12-30T09:00:00Z",
        },
    ]

    ingest_batches(test_config, erp, events, [])
    stalled = [e for e in run_reconciliation(test_config) if e.category == ExceptionCategory.STALLED_SHIPMENT]

    assert [e.order_id for e in stalled] == ["ORD-STALLED"]
    with get_connection(test_config.db_path) as conn:
        ooo_flag = conn.execute(
            "SELECT is_out_of_order FROM tracking_events WHERE event_id = 'EVT-3B'"
        ).fetchone()[0]
        assert ooo_flag == 1
```

### `tests/test_orphan_conflict.py`

```python
"""Tests for orphan records, quarantined ERP traceability, and status conflicts."""

from __future__ import annotations

from decimal import Decimal

from src.config import ReconciliationConfig
from src.ingestion import ingest_batches
from src.models import ExceptionCategory
from src.reconciliation import run_reconciliation


def test_orphans_and_contradictory_statuses(test_config: ReconciliationConfig) -> None:
    erp = [
        # Cancelled ERP order with Delivered tracking event
        {
            "source_record_id": "ERP-CANCEL",
            "order_id": "ORD-C1",
            "customer_id": "CUST-1",
            "customer_tier": "Enterprise",
            "carrier_code": "CARGOLINK_GLOBAL",
            "origin": "New York, US",
            "destination": "Phoenix, US",
            "order_status": "Cancelled",
            "promised_delivery_at": "2026-12-28T12:00:00Z",
            "contracted_charge": "400.00",
            "currency": "USD",
            "created_at": "2026-12-22T12:00:00Z",
        },
        # Quarantined ERP order (missing carrier_code) referenced by invoice
        {
            "source_record_id": "ERP-BAD",
            "order_id": "ORD-Q1",
            "customer_id": "CUST-2",
            "customer_tier": "Standard",
            "carrier_code": "",
            "origin": "Chicago, US",
            "destination": "Miami, US",
            "order_status": "InTransit",
            "promised_delivery_at": "2026-12-28T12:00:00Z",
            "contracted_charge": "350.00",
            "currency": "USD",
            "created_at": "2026-12-22T12:00:00Z",
        },
    ]
    events = [
        {
            "source_record_id": "TRK-C1",
            "event_id": "EVT-C1",
            "order_id": "ORD-C1",
            "event_status": "Delivered",
            "event_timestamp": "2026-12-26T12:00:00Z",
            "location": "Phoenix, US",
            "ingested_at": "2026-12-26T12:05:00Z",
        },
        {
            "source_record_id": "TRK-ORPH",
            "event_id": "EVT-ORPH",
            "order_id": "ORD-UNKNOWN",
            "event_status": "InTransit",
            "event_timestamp": "2026-12-27T12:00:00Z",
            "location": "Memphis Hub",
            "ingested_at": "2026-12-27T12:05:00Z",
        },
    ]
    invoices = [
        {
            "source_record_id": "BIL-Q1",
            "invoice_number": "INV-Q1",
            "order_id": "ORD-Q1",
            "record_type": "CARRIER_CHARGE",
            "billed_amount": "$350.00",
            "currency": "USD",
            "issued_at": "2026-12-25T12:00:00Z",
            "invoice_status": "OPEN",
        }
    ]

    ingest_batches(test_config, erp, events, invoices)
    conflicts = [
        e for e in run_reconciliation(test_config) if e.category == ExceptionCategory.ORPHAN_OR_CONFLICT
    ]
    subcats = {e.subcategory for e in conflicts}
    assert subcats == {"CANCELLED_WITH_TRACKING", "ORPHAN_TRACKING_EVENT", "ORPHAN_INVOICE"}

    orphan_inv = next(e for e in conflicts if e.subcategory == "ORPHAN_INVOICE")
    assert orphan_inv.financial_impact_usd == Decimal("350.00")
    assert "missing_carrier_code" in orphan_inv.explanation
```

### `tests/test_finance_summary.py`

```python
"""Tests for financial aggregation accuracy, anti-double-counting, and Top 3 fixes."""

from __future__ import annotations

from decimal import Decimal

from src.config import ReconciliationConfig
from src.finance import breakdown_by_carrier, compute_financial_summary, rank_top_fixes
from src.pipeline import run_full_pipeline


def test_disjoint_buckets_and_carrier_rollup(test_config: ReconciliationConfig) -> None:
    run_full_pipeline(test_config, regenerate_data=True)
    summary = compute_financial_summary(test_config.db_path)

    # Gross exposure must equal the EXACT sum of the 4 disjoint buckets
    expected_gross = (
        summary.recoverable_overcharges_usd
        + summary.potential_sla_penalties_usd
        + summary.customer_refund_claims_usd
        + summary.orphan_invoice_exposure_usd
    )
    assert summary.gross_exposure_usd == expected_gross
    assert summary.total_orders >= 60
    assert summary.total_tracking_events >= 180
    assert summary.total_invoices >= 60
    assert summary.total_quarantined > 0
    assert summary.recoverable_overcharges_usd > Decimal("0.00")
    assert summary.potential_sla_penalties_usd > Decimal("0.00")
    assert summary.customer_refund_claims_usd > Decimal("0.00")
    assert summary.orphan_invoice_exposure_usd > Decimal("0.00")

    by_carrier = breakdown_by_carrier(test_config.db_path)
    assert not by_carrier.empty
    assert "UNKNOWN" in set(by_carrier["carrier_code"])

    top_fixes = rank_top_fixes(test_config.db_path, top_n=3)
    assert len(top_fixes) == 3
    assert top_fixes[0]["estimated_value_usd"] >= top_fixes[1]["estimated_value_usd"]
    assert top_fixes[1]["estimated_value_usd"] >= top_fixes[2]["estimated_value_usd"]
```

### `tests/test_diagnosis_grounding.py`

```python
"""Tests for Part C root causes, 2 emails, and SQLite grounding verification."""

from __future__ import annotations

from src.config import ReconciliationConfig
from src.diagnosis import (
    generate_customer_and_carrier_emails,
    generate_top_3_root_causes,
    verify_text_against_db,
)
from src.pipeline import run_full_pipeline


def test_diagnosis_and_emails_are_grounded(test_config: ReconciliationConfig) -> None:
    run_full_pipeline(test_config, regenerate_data=True)

    causes = generate_top_3_root_causes(test_config.db_path)
    assert len(causes) == 3
    for cause in causes:
        res = verify_text_against_db(test_config.db_path, cause["narrative"])
        assert res.is_grounded, f"Ungrounded narrative: {res}"

    emails = generate_customer_and_carrier_emails(test_config.db_path)
    for name, body in emails.items():
        res = verify_text_against_db(test_config.db_path, body)
        assert res.is_grounded, f"Ungrounded {name}: {res}"


def test_grounding_checker_catches_tampered_values(test_config: ReconciliationConfig) -> None:
    run_full_pipeline(test_config, regenerate_data=True)

    tampered = (
        "Order ORD-FAKE-999 with invoice INV-FAKE-123 owes $99,888.77 in disputes."
    )
    res = verify_text_against_db(test_config.db_path, tampered)
    assert not res.is_grounded
    assert "ORD-FAKE-999" in res.unmatched_order_ids
    assert "INV-FAKE-123" in res.unmatched_invoice_numbers
    assert "99,888.77" in res.unmatched_amounts
```
