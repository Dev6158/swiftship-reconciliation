# SwiftShip Recon — Dirty Data Feed Simulator Guide

The simulator (`src/simulator.py`) injects deterministic messy batches through the **exact same** ingestion, normalization, validation, and reconciliation pipeline used for real data. It never fabricates exceptions or bypasses business rules.

## Supported Scenarios

| Scenario | What It Injects | Expected Outcome |
|---|---|---|
| `duplicate_erp_records` | Exact duplicate + conflicting same-`order_id` ERP row | Canonical row loaded; exact & conflicting duplicates quarantined |
| `missing_carrier_codes` | ERP order with blank `carrier_code` + referencing invoice | ERP quarantined (`missing_carrier_code`); invoice flagged as `ORPHAN_OR_CONFLICT` with quarantine note |
| `malformed_dates` | Invalid ERP promised date + invalid tracking timestamp | Both quarantined with exact `Unparseable timestamp` reason |
| `duplicate_tracking_webhooks` | Identical webhook repeated twice in batch | One normalized event; duplicate quarantined |
| `unknown_order_ids` | Tracking event & invoice for nonexistent `ORD-SIM-GHOST-99` | Flagged as `ORPHAN_TRACKING_EVENT` and `ORPHAN_INVOICE` |
| `duplicate_invoices` | Two carrier invoices billed for same order & USD amount | Second invoice flagged as `DUPLICATE_INVOICE` |
| `cancelled_shipment_invoices` | Carrier invoice billed against `Cancelled` order | Flagged as `CANCELLED_SHIPMENT_BILLED` |
| `invalid_currency_values` | Unsupported currency (`JPY`) + corrupt amount string | Both quarantined with exact validation errors |
| `conflicting_shipment_statuses` | `Cancelled` ERP order with `Delivered` tracking event | Flagged as `CANCELLED_WITH_TRACKING` |
| `combined_dirty_feed` | All 9 scenarios in one deterministic batch | Exercises quarantine, idempotency, and all 4 exception buckets |

## Safety Guarantees
- **Origin tagging**: Simulated rows carry `data_origin = 'SIMULATED'` and a deterministic `simulation_id`.
- **Safe Reset**: `reset_simulation()` deletes strictly `WHERE data_origin = 'SIMULATED'`. Original `SEED` data and financial totals are verified unchanged by `tests/test_simulator.py::test_combined_simulation_and_reset_isolation`.
- **Idempotency**: Clicking a scenario twice returns `idempotent_replay = True` with `0` new rows and `0` new exceptions.
- **Concurrency protection**: Protected by `PIPELINE_LOCK` and SQLite WAL + `busy_timeout = 5000`.
- **Admin gate**: Requires `SWIFTSHIP_ADMIN_TOKEN` (fail-closed if unset).
