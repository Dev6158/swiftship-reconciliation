# SwiftShip Recon

Logistics reconciliation and financial intelligence platform for the SwiftShip Logistics scenario. Connects three messy exports (ERP orders, carrier tracking webhooks, and billing ledger) into a traceable SQLite database, raises all 4 mandatory exception categories with exact `Decimal` USD math, and serves a security-hardened Streamlit dashboard.

> **Disclaimer:** FX rates, the 2% billing tolerance, and Enterprise/Standard SLA penalty schedules in `src/config.py` are **synthetic assumptions** — not contractual facts, not realized savings, and not AntBox-provided rates.

## Key Features
- **Core Pipeline (`src/`):** Idempotent raw-to-normalized ingestion, authoritative ERP `carrier_code` attribution, mixed date & currency normalization (`Decimal`), quarantine-never-drop audit trail, 4 mandatory exception categories, disjoint anti-double-count financial buckets, ranked Top 3 fixes, and Part C grounded root causes + 2 emails.
- **Dirty Data Feed Simulator (`src/simulator.py`):** 9 individual scenarios + `combined_dirty_feed` routed through the real pipeline, with `data_origin='SIMULATED'` tagging, idempotent replay, concurrency locking, and safe simulation-only reset.
- **Quarantine Management (`src/quarantine_manager.py`):** Searchable/filterable table, plain-English failure explanations, immutable `raw_payload` preservation, safe correction & reprocessing lifecycle (`Pending` -> `Reprocessed` | `Rejected`), and immutable `audit_log`.
- **Security Hardening (`src/security.py`, `.streamlit/config.toml`):** Fail-closed admin token auth (`hmac.compare_digest`), upload/file validation, path-traversal protection, parameterized SQL with identifier allowlists, safe error masking, and zero `unsafe_allow_html`.

## Quick Start

```bash
source .venv/bin/activate
python -m src.pipeline
pytest -v
export SWIFTSHIP_ADMIN_TOKEN="choose-a-strong-local-token"  # optional; unlocks mutations
streamlit run app.py
```

## Submission Verification

- **Seed counts (deterministic `seed=42`):** `68` raw / `62` normalized ERP orders (`50+`), `236` raw / `229` normalized tracking events (`150+`), `71` raw / `69` normalized billing records (`50+`), and `15` quarantined rows with original payloads preserved.
- **Required data faults present:** `9` duplicate records quarantined, `8` out-of-order tracking events flagged, `5` currencies normalized to USD (`CAD`, `EUR`, `GBP`, `INR`, `USD`), and `7` orphan exceptions (`ORPHAN_TRACKING_EVENT` / `ORPHAN_INVOICE`).
- **Part B mandatory exception categories in DB & dashboard:** `BILLING_OVERCHARGE` (`14` rows; `$5,920.96` raw, `$5,737.03` deduplicated per `invoice_id`), `ORPHAN_OR_CONFLICT` (`10` rows; `$1,355.50`), `SLA_BREACH` (`12` rows; `$1,143.68`), and `STALLED_SHIPMENT` (`4` rows; `$0.00` to avoid double-counting SLA exposure), plus `$304.31` in separate `CUSTOMER_REFUND_CLAIM` records (`$8,540.52` disjoint gross exposure).
- **Part C grounding & zero-token UX:** All 3 root causes (`ORD-1044`, `ORD-1056`, `ORD-1055`) and both generated emails (`carrier_dispute_email`, `customer_update_email`) pass `verify_text_against_db()` with `0` unmatched IDs or amounts. All read-only Must-have views work with **no login and no `SWIFTSHIP_ADMIN_TOKEN`**; optional mutating controls (Simulator, Reset, Quarantine reprocessing/rejection) stay fail-closed behind `SWIFTSHIP_ADMIN_TOKEN`.

## Documentation
- [Architecture & ADRs](docs/ARCHITECTURE.md)
- [Security Posture & Audit Notes](docs/SECURITY.md)
- [Deployment Guide (GitHub + Streamlit Cloud)](docs/DEPLOYMENT.md)
- [Dirty Data Simulator Guide](docs/SIMULATION.md)
