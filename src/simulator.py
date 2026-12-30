"""Controlled Dirty Data Feed Simulator (Phase 2).

Generates deterministic synthetic dirty-data batches with fixed seeds and
routes every record through the REAL ingestion, normalization, validation,
and reconciliation pipeline. Simulated rows are tagged with
``data_origin = 'SIMULATED'`` and ``simulation_id`` so reset operations can
safely remove ONLY simulated records without ever touching seed data.
"""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path
from typing import Any

import pandas as pd

from src.config import ReconciliationConfig
from src.db import get_connection, init_db, record_audit_event
from src.ingestion import ingest_batches
from src.normalization import compute_deterministic_id
from src.reconciliation import run_reconciliation
from src.security import PIPELINE_LOCK


SCENARIO_DESCRIPTIONS: dict[str, str] = {
    "duplicate_erp_records": "Exact duplicate and conflicting same-order_id ERP rows.",
    "missing_carrier_codes": "ERP orders missing authoritative carrier_code (quarantined).",
    "malformed_dates": "ERP orders and tracking events with unparseable timestamps.",
    "duplicate_tracking_webhooks": "Repeated carrier tracking webhooks sharing identical event IDs.",
    "unknown_order_ids": "Orphan tracking and billing records referencing unknown ERP orders.",
    "duplicate_invoices": "Carrier invoices billed twice for the same simulated order.",
    "cancelled_shipment_invoices": "Carrier charge invoices billed against Cancelled orders.",
    "invalid_currency_values": "Invoices with unsupported currencies (e.g. JPY) or invalid amounts.",
    "conflicting_shipment_statuses": "ERP Cancelled orders with Delivered carrier tracking events.",
    "combined_dirty_feed": "All 9 dirty-data scenarios combined into one controlled batch.",
}

INDIVIDUAL_SCENARIOS: tuple[str, ...] = tuple(
    k for k in SCENARIO_DESCRIPTIONS.keys() if k != "combined_dirty_feed"
)


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _base_sim_order(
    code: str,
    as_of: datetime,
    *,
    carrier_code: str = "APEX_FREIGHT",
    status: str = "Delivered",
    charge: str = "650.00",
    promised_offset_days: int = 2,
    promised_override: str | None = None,
    src_suffix: str = "A",
    tier: str = "Enterprise",
) -> dict[str, Any]:
    created_dt = as_of - timedelta(days=5)
    promised_dt = as_of + timedelta(days=promised_offset_days)
    return {
        "source_record_id": f"ERP-SIM-{code}-{src_suffix}",
        "order_id": f"ORD-SIM-{code}",
        "customer_id": f"CUST-SIM-{code}",
        "customer_tier": tier,
        "carrier_code": carrier_code,
        "origin": "Chicago, US",
        "destination": "Seattle, US",
        "order_status": status,
        "promised_delivery_at": promised_override or promised_dt.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "contracted_charge": charge,
        "currency": "USD",
        "created_at": created_dt.strftime("%Y-%m-%dT%H:%M:%SZ"),
    }


def _build_scenario_records(
    scenario_name: str,
    config: ReconciliationConfig,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]]]:
    """Build deterministic dirty payloads for a single scenario."""
    as_of = config.as_of.astimezone(timezone.utc)
    ts_str = (as_of - timedelta(hours=12)).strftime("%Y-%m-%dT%H:%M:%SZ")
    ing_str = (as_of - timedelta(hours=11)).strftime("%Y-%m-%dT%H:%M:%SZ")

    erp: list[dict[str, Any]] = []
    events: list[dict[str, Any]] = []
    invoices: list[dict[str, Any]] = []

    if scenario_name == "duplicate_erp_records":
        base = _base_sim_order("DUPERP1", as_of, charge="720.00")
        erp.append(base)
        erp.append(dict(base))  # exact duplicate
        conflict = _base_sim_order("DUPERP1", as_of, charge="1450.00", src_suffix="B")
        erp.append(conflict)  # conflicting duplicate order_id

    elif scenario_name == "missing_carrier_codes":
        erp.append(_base_sim_order("NOCARR1", as_of, carrier_code=""))
        invoices.append(
            {
                "source_record_id": "BIL-SIM-NOCARR1",
                "invoice_id": "INVR-SIM-NOCARR1",
                "invoice_number": "INV-SIM-NOCARR1",
                "order_id": "ORD-SIM-NOCARR1",
                "record_type": "CARRIER_CHARGE",
                "billed_amount": "$650.00",
                "currency": "USD",
                "issued_at": ts_str,
                "invoice_status": "OPEN",
            }
        )

    elif scenario_name == "malformed_dates":
        erp.append(_base_sim_order("BADDATE1", as_of, promised_override="32/19/2026 BAD"))
        events.append(
            {
                "source_record_id": "TRK-SIM-BADDATE1",
                "event_id": "EVT-SIM-BADDATE1",
                "order_id": "ORD-SIM-BADDATE1",
                "event_status": "InTransit",
                "event_timestamp": "NOT-A-VALID-TIMESTAMP",
                "location": "Memphis Hub",
                "ingested_at": ing_str,
            }
        )

    elif scenario_name == "duplicate_tracking_webhooks":
        erp.append(_base_sim_order("DUPTRK1", as_of, carrier_code="NORTHSTAR_LOG"))
        ev = {
            "source_record_id": "TRK-SIM-DUPTRK1",
            "event_id": "EVT-SIM-DUPTRK1",
            "order_id": "ORD-SIM-DUPTRK1",
            "event_status": "InTransit",
            "event_timestamp": ts_str,
            "location": "Louisville Hub",
            "ingested_at": ing_str,
        }
        events.append(ev)
        events.append(dict(ev))  # exact duplicate webhook

    elif scenario_name == "unknown_order_ids":
        events.append(
            {
                "source_record_id": "TRK-SIM-ORPH1",
                "event_id": "EVT-SIM-ORPH1",
                "order_id": "ORD-SIM-GHOST-99",
                "event_status": "InTransit",
                "event_timestamp": ts_str,
                "location": "Oakland Hub",
                "ingested_at": ing_str,
            }
        )
        invoices.append(
            {
                "source_record_id": "BIL-SIM-ORPH1",
                "invoice_id": "INVR-SIM-ORPH1",
                "invoice_number": "INV-SIM-ORPH1",
                "order_id": "ORD-SIM-GHOST-99",
                "record_type": "CARRIER_CHARGE",
                "billed_amount": "$425.00",
                "currency": "USD",
                "issued_at": ts_str,
                "invoice_status": "OPEN",
            }
        )

    elif scenario_name == "duplicate_invoices":
        erp.append(_base_sim_order("DUPINV1", as_of, carrier_code="BLUEWAY_EXPRESS", charge="540.00"))
        invoices.append(
            {
                "source_record_id": "BIL-SIM-DUPINV1A",
                "invoice_id": "INVR-SIM-DUPINV1A",
                "invoice_number": "INV-SIM-DUPINV1A",
                "order_id": "ORD-SIM-DUPINV1",
                "record_type": "CARRIER_CHARGE",
                "billed_amount": "$540.00",
                "currency": "USD",
                "issued_at": ts_str,
                "invoice_status": "OPEN",
            }
        )
        invoices.append(
            {
                "source_record_id": "BIL-SIM-DUPINV1B",
                "invoice_id": "INVR-SIM-DUPINV1B",
                "invoice_number": "INV-SIM-DUPINV1B",
                "order_id": "ORD-SIM-DUPINV1",
                "record_type": "CARRIER_CHARGE",
                "billed_amount": "$540.00",
                "currency": "USD",
                "issued_at": ing_str,
                "invoice_status": "OPEN",
            }
        )

    elif scenario_name == "cancelled_shipment_invoices":
        erp.append(
            _base_sim_order(
                "CANCINV1",
                as_of,
                carrier_code="CARGOLINK_GLOBAL",
                status="Cancelled",
                charge="380.00",
            )
        )
        invoices.append(
            {
                "source_record_id": "BIL-SIM-CANCINV1",
                "invoice_id": "INVR-SIM-CANCINV1",
                "invoice_number": "INV-SIM-CANCINV1",
                "order_id": "ORD-SIM-CANCINV1",
                "record_type": "CARRIER_CHARGE",
                "billed_amount": "$380.00",
                "currency": "USD",
                "issued_at": ts_str,
                "invoice_status": "OPEN",
            }
        )

    elif scenario_name == "invalid_currency_values":
        erp.append(_base_sim_order("BADCURR1", as_of, carrier_code="APEX_FREIGHT", charge="500.00"))
        invoices.append(
            {
                "source_record_id": "BIL-SIM-BADCURR1",
                "invoice_id": "INVR-SIM-BADCURR1",
                "invoice_number": "INV-SIM-BADCURR1",
                "order_id": "ORD-SIM-BADCURR1",
                "record_type": "CARRIER_CHARGE",
                "billed_amount": "JPY 65000",
                "currency": "JPY",
                "issued_at": ts_str,
                "invoice_status": "OPEN",
            }
        )
        invoices.append(
            {
                "source_record_id": "BIL-SIM-BADAMT1",
                "invoice_id": "INVR-SIM-BADAMT1",
                "invoice_number": "INV-SIM-BADAMT1",
                "order_id": "ORD-SIM-BADCURR1",
                "record_type": "CARRIER_CHARGE",
                "billed_amount": "CORRUPT_AMT",
                "currency": "USD",
                "issued_at": ts_str,
                "invoice_status": "OPEN",
            }
        )

    elif scenario_name == "conflicting_shipment_statuses":
        erp.append(
            _base_sim_order(
                "CONFST1",
                as_of,
                carrier_code="NORTHSTAR_LOG",
                status="Cancelled",
                charge="610.00",
            )
        )
        events.append(
            {
                "source_record_id": "TRK-SIM-CONFST1",
                "event_id": "EVT-SIM-CONFST1",
                "order_id": "ORD-SIM-CONFST1",
                "event_status": "Delivered",
                "event_timestamp": ts_str,
                "location": "Seattle, US",
                "ingested_at": ing_str,
            }
        )

    elif scenario_name == "combined_dirty_feed":
        for sub in INDIVIDUAL_SCENARIOS:
            e_sub, t_sub, i_sub = _build_scenario_records(sub, config)
            erp.extend(e_sub)
            events.extend(t_sub)
            invoices.extend(i_sub)
    else:
        raise ValueError(f"Unknown simulation scenario: '{scenario_name}'")

    return erp, events, invoices


def run_simulation(
    config: ReconciliationConfig,
    scenario_name: str,
    *,
    actor: str = "admin",
) -> dict[str, Any]:
    """Execute a deterministic dirty-feed scenario through the real pipeline."""
    if scenario_name not in SCENARIO_DESCRIPTIONS:
        raise ValueError(f"Unknown simulation scenario: '{scenario_name}'")

    with PIPELINE_LOCK:
        init_db(config.db_path)
        started_at = _utc_now_iso()
        sim_id = compute_deterministic_id("SIM", scenario_name, str(config.seed))

        erp, events, invoices = _build_scenario_records(scenario_name, config)
        total_submitted = len(erp) + len(events) + len(invoices)

        with get_connection(config.db_path) as conn:
            exc_before = int(conn.execute("SELECT COUNT(*) FROM exceptions").fetchone()[0])

        ingest_stats = ingest_batches(
            config,
            erp,
            events,
            invoices,
            data_origin="SIMULATED",
            simulation_id=sim_id,
        )
        run_reconciliation(config, run_id=str(ingest_stats["run_id"]))

        with get_connection(config.db_path) as conn:
            exc_after = int(conn.execute("SELECT COUNT(*) FROM exceptions").fetchone()[0])
            new_exceptions = max(0, exc_after - exc_before)
            completed_at = _utc_now_iso()

            conn.execute(
                """
                INSERT INTO simulation_runs (
                    simulation_id, scenario_name, seed, started_at, completed_at,
                    records_processed, records_quarantined, exceptions_generated,
                    status, actor
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(simulation_id) DO UPDATE SET
                    completed_at = excluded.completed_at,
                    status = 'REPLAYED_IDEMPOTENT'
                """,
                (
                    sim_id,
                    scenario_name,
                    config.seed,
                    started_at,
                    completed_at,
                    total_submitted,
                    int(ingest_stats["quarantined_new"]),
                    new_exceptions,
                    "COMPLETED",
                    actor,
                ),
            )
            record_audit_event(
                conn,
                timestamp=completed_at,
                actor=actor,
                action="SIMULATION_RUN",
                target_type="simulation",
                target_id=sim_id,
                details_json=json.dumps(
                    {
                        "scenario_name": scenario_name,
                        "records_submitted": total_submitted,
                        "orders_new": ingest_stats["orders_normalized_new"],
                        "events_new": ingest_stats["events_normalized_new"],
                        "invoices_new": ingest_stats["invoices_normalized_new"],
                        "quarantined_new": ingest_stats["quarantined_new"],
                        "exceptions_new": new_exceptions,
                    }
                ),
            )

        return {
            "simulation_id": sim_id,
            "scenario_name": scenario_name,
            "records_submitted": total_submitted,
            "orders_normalized_new": ingest_stats["orders_normalized_new"],
            "events_normalized_new": ingest_stats["events_normalized_new"],
            "invoices_normalized_new": ingest_stats["invoices_normalized_new"],
            "quarantined_new": ingest_stats["quarantined_new"],
            "exceptions_new": new_exceptions,
            "idempotent_replay": (
                ingest_stats["orders_normalized_new"] == 0
                and ingest_stats["events_normalized_new"] == 0
                and ingest_stats["invoices_normalized_new"] == 0
                and ingest_stats["quarantined_new"] == 0
                and new_exceptions == 0
            ),
        }


def reset_simulation(
    config: ReconciliationConfig,
    *,
    actor: str = "admin",
) -> dict[str, int]:
    """Delete ONLY ``data_origin = 'SIMULATED'`` records. Never modifies SEED data."""
    with PIPELINE_LOCK:
        init_db(config.db_path)
        now_iso = _utc_now_iso()
        deleted: dict[str, int] = {}

        with get_connection(config.db_path) as conn:
            # Child tables first to respect foreign keys cleanly.
            for table_name in (
                "exceptions",
                "quarantine",
                "invoices",
                "tracking_events",
                "orders",
                "raw_invoices",
                "raw_tracking_events",
                "raw_orders",
                "ingestion_runs",
            ):
                if table_name == "exceptions":
                    cur = conn.execute("DELETE FROM exceptions WHERE data_origin = 'SIMULATED'")
                elif table_name == "quarantine":
                    cur = conn.execute("DELETE FROM quarantine WHERE data_origin = 'SIMULATED'")
                elif table_name == "invoices":
                    cur = conn.execute("DELETE FROM invoices WHERE data_origin = 'SIMULATED'")
                elif table_name == "tracking_events":
                    cur = conn.execute("DELETE FROM tracking_events WHERE data_origin = 'SIMULATED'")
                elif table_name == "orders":
                    cur = conn.execute("DELETE FROM orders WHERE data_origin = 'SIMULATED'")
                elif table_name == "raw_invoices":
                    cur = conn.execute("DELETE FROM raw_invoices WHERE data_origin = 'SIMULATED'")
                elif table_name == "raw_tracking_events":
                    cur = conn.execute("DELETE FROM raw_tracking_events WHERE data_origin = 'SIMULATED'")
                elif table_name == "raw_orders":
                    cur = conn.execute("DELETE FROM raw_orders WHERE data_origin = 'SIMULATED'")
                else:
                    cur = conn.execute("DELETE FROM ingestion_runs WHERE data_origin = 'SIMULATED'")
                deleted[table_name] = int(cur.rowcount)

            conn.execute("DELETE FROM simulation_runs")
            record_audit_event(
                conn,
                timestamp=now_iso,
                actor=actor,
                action="SIMULATION_RESET",
                target_type="simulation",
                target_id="ALL_SIMULATED",
                details_json=json.dumps(deleted),
            )

        return deleted


def has_active_simulation(db_path: Path) -> bool:
    """Return True if any simulated records currently exist in SQLite."""
    with get_connection(db_path) as conn:
        for query in (
            "SELECT COUNT(*) FROM orders WHERE data_origin = 'SIMULATED'",
            "SELECT COUNT(*) FROM tracking_events WHERE data_origin = 'SIMULATED'",
            "SELECT COUNT(*) FROM invoices WHERE data_origin = 'SIMULATED'",
            "SELECT COUNT(*) FROM quarantine WHERE data_origin = 'SIMULATED'",
        ):
            if int(conn.execute(query).fetchone()[0]) > 0:
                return True
    return False


def get_simulation_log(db_path: Path) -> pd.DataFrame:
    """Return simulation activity log ordered newest first."""
    with get_connection(db_path) as conn:
        rows = conn.execute(
            """
            SELECT simulation_id, scenario_name, seed, started_at, completed_at,
                   records_processed, records_quarantined, exceptions_generated,
                   status, actor
            FROM simulation_runs
            ORDER BY started_at DESC
            """
        ).fetchall()
    return pd.DataFrame([dict(r) for r in rows])
