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

## Documentation
- [Architecture & ADRs](docs/ARCHITECTURE.md)
- [Security Posture & Audit Notes](docs/SECURITY.md)
- [Deployment Guide (GitHub + Streamlit Cloud)](docs/DEPLOYMENT.md)
- [Dirty Data Simulator Guide](docs/SIMULATION.md)
