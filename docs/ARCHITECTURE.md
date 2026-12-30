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
