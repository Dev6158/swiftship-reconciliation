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


ALLOWED_RAW_TABLES: frozenset[str] = frozenset(
    {"raw_orders", "raw_tracking_events", "raw_invoices"}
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
    data_origin: str = "SEED",
    simulation_id: str | None = None,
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
            raw_payload, failure_reason, quarantined_at,
            status, data_origin, simulation_id
        ) VALUES (?, ?, ?, ?, ?, ?, ?, 'Pending', ?, ?)
        """,
        (
            q_id,
            run_id,
            source_table,
            source_record_id,
            payload_str,
            failure_reason,
            quarantined_at,
            data_origin,
            simulation_id,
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
    data_origin: str = "SEED",
    simulation_id: str | None = None,
) -> bool:
    """Insert immutable raw record; increments duplicate_count if already seen."""
    if table not in ALLOWED_RAW_TABLES:
        raise ValueError(f"Disallowed raw table identifier: {table}")
    idem_key = compute_idempotency_key(table, raw_payload)
    raw_id = compute_deterministic_id("RAW", table, idem_key)
    payload_str = canonical_json(raw_payload)
    if table == "raw_orders":
        cursor = conn.execute(
            """
            INSERT OR IGNORE INTO raw_orders (
                raw_id, run_id, source_record_id, idempotency_key,
                raw_payload, source_timestamp, ingested_at, duplicate_count,
                data_origin, simulation_id
            ) VALUES (?, ?, ?, ?, ?, ?, ?, 0, ?, ?)
            """,
            (raw_id, run_id, source_record_id, idem_key, payload_str, source_timestamp, ingested_at, data_origin, simulation_id),
        )
        if cursor.rowcount == 0:
            conn.execute(
                "UPDATE raw_orders SET duplicate_count = duplicate_count + 1 WHERE idempotency_key = ?",
                (idem_key,),
            )
            return False
        return True
    if table == "raw_tracking_events":
        cursor = conn.execute(
            """
            INSERT OR IGNORE INTO raw_tracking_events (
                raw_id, run_id, source_record_id, idempotency_key,
                raw_payload, source_timestamp, ingested_at, duplicate_count,
                data_origin, simulation_id
            ) VALUES (?, ?, ?, ?, ?, ?, ?, 0, ?, ?)
            """,
            (raw_id, run_id, source_record_id, idem_key, payload_str, source_timestamp, ingested_at, data_origin, simulation_id),
        )
        if cursor.rowcount == 0:
            conn.execute(
                "UPDATE raw_tracking_events SET duplicate_count = duplicate_count + 1 WHERE idempotency_key = ?",
                (idem_key,),
            )
            return False
        return True
    cursor = conn.execute(
        """
        INSERT OR IGNORE INTO raw_invoices (
            raw_id, run_id, source_record_id, idempotency_key,
            raw_payload, source_timestamp, ingested_at, duplicate_count,
            data_origin, simulation_id
        ) VALUES (?, ?, ?, ?, ?, ?, ?, 0, ?, ?)
        """,
        (raw_id, run_id, source_record_id, idem_key, payload_str, source_timestamp, ingested_at, data_origin, simulation_id),
    )
    if cursor.rowcount == 0:
        conn.execute(
            "UPDATE raw_invoices SET duplicate_count = duplicate_count + 1 WHERE idempotency_key = ?",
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
    *,
    data_origin: str = "SEED",
    simulation_id: str | None = None,
) -> dict[str, Any]:
    """Run idempotent ingestion for all three source systems."""
    if data_origin not in {"SEED", "SIMULATED", "REPROCESSED"}:
        raise ValueError(f"Invalid data_origin: {data_origin}")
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
            INSERT INTO ingestion_runs (run_id, started_at, seed, status, data_origin, simulation_id)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (run_id, started_at, config.seed, "RUNNING", data_origin, simulation_id),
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
                data_origin=data_origin,
                simulation_id=simulation_id,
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
                    data_origin=data_origin,
                    simulation_id=simulation_id,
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
                    data_origin=data_origin,
                    simulation_id=simulation_id,
                ):
                    stats["quarantined_new"] += 1
                continue

            existing = conn.execute(
                "SELECT source_record_id FROM orders WHERE order_id = ?",
                (order.order_id,),
            ).fetchone()
            if existing is not None:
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
                    data_origin=data_origin,
                    simulation_id=simulation_id,
                ):
                    stats["quarantined_new"] += 1
                continue

            conn.execute(
                """
                INSERT INTO orders (
                    order_id, source_record_id, customer_id, customer_tier,
                    carrier_code, origin, destination, order_status,
                    promised_delivery_at, contracted_charge_usd, created_at,
                    data_origin, simulation_id
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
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
                    data_origin,
                    simulation_id,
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
                data_origin=data_origin,
                simulation_id=simulation_id,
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
                    data_origin=data_origin,
                    simulation_id=simulation_id,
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
                    data_origin=data_origin,
                    simulation_id=simulation_id,
                ):
                    stats["quarantined_new"] += 1
                continue

            cursor = conn.execute(
                """
                INSERT OR IGNORE INTO tracking_events (
                    event_id, source_record_id, order_id, event_status,
                    event_timestamp, location, ingested_at, is_out_of_order,
                    data_origin, simulation_id
                ) VALUES (?, ?, ?, ?, ?, ?, ?, 0, ?, ?)
                """,
                (
                    event.event_id,
                    event.source_record_id,
                    event.order_id,
                    event.event_status.value,
                    event.event_timestamp,
                    event.location,
                    event.ingested_at,
                    data_origin,
                    simulation_id,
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
                    data_origin=data_origin,
                    simulation_id=simulation_id,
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
                data_origin=data_origin,
                simulation_id=simulation_id,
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
                    data_origin=data_origin,
                    simulation_id=simulation_id,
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
                    data_origin=data_origin,
                    simulation_id=simulation_id,
                ):
                    stats["quarantined_new"] += 1
                continue

            cursor = conn.execute(
                """
                INSERT OR IGNORE INTO invoices (
                    invoice_id, source_record_id, order_id, invoice_number,
                    record_type, billed_amount_raw, currency, fx_rate_to_usd,
                    billed_amount_usd, issued_at, invoice_status,
                    data_origin, simulation_id
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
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
                    data_origin,
                    simulation_id,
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
                    data_origin=data_origin,
                    simulation_id=simulation_id,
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
