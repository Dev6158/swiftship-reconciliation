"""Quarantine Management lifecycle, safe correction, and audit history (Phase 3).

Guarantees:
  - Original ``raw_payload`` is NEVER overwritten or deleted.
  - Status lifecycle: ``Pending`` -> ``Reprocessed`` | ``Rejected``.
  - Corrected payloads are validated against existing domain validators before
    writing to normalized tables.
  - Internal fields (``data_origin``, ``simulation_id``, ``quarantine_id``...)
    cannot be edited.
  - Reprocessing is transactional, serialized by ``PIPELINE_LOCK``, and
    idempotent (already-Reprocessed records cannot be double-processed).
  - Every user action appends an immutable entry to ``audit_log``.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd

from src.config import ReconciliationConfig
from src.db import get_connection, init_db, record_audit_event
from src.reconciliation import run_reconciliation
from src.security import PIPELINE_LOCK, validate_quarantine_correction_payload
from src.validation import (
    validate_erp_order,
    validate_invoice,
    validate_tracking_event,
)


QUARANTINE_STATUSES: tuple[str, ...] = ("Pending", "Corrected", "Reprocessed", "Rejected")

FAILURE_EXPLANATIONS: tuple[tuple[str, str], ...] = (
    (
        "missing_carrier_code",
        "The ERP order has no carrier_code. Because ERP is the single source of truth for carrier attribution, the record was quarantined rather than guessed.",
    ),
    (
        "duplicate_erp_exact",
        "An exact identical ERP payload appeared twice in the same batch. The first copy was retained; this duplicate was quarantined for audit traceability.",
    ),
    (
        "duplicate_erp_order_id_conflict",
        "Another ERP record already exists for this order_id with different values. The original canonical row was preserved to prevent silent overwrites.",
    ),
    (
        "duplicate_tracking_webhook_exact",
        "The carrier webhook payload was repeated identically within the same batch and was blocked from double-loading.",
    ),
    (
        "duplicate_tracking_event_id",
        "A tracking event with the same event_id is already normalized in the database.",
    ),
    (
        "duplicate_invoice_payload_exact",
        "An identical billing ledger payload appeared twice in the same batch.",
    ),
    (
        "Unsupported currency",
        "The billing record uses a currency code not present in the configured FX conversion table (ReconciliationConfig.fx_rates_to_usd).",
    ),
    (
        "Unparseable monetary amount",
        "The billed_amount string could not be parsed as a valid Decimal currency amount.",
    ),
    (
        "Unparseable timestamp",
        "The timestamp did not match any supported UTC/local date format or Unix epoch format.",
    ),
    (
        "missing_event_id",
        "The tracking webhook lacked a required event_id needed for idempotency.",
    ),
)

_NON_REPROCESSABLE_PREFIXES: tuple[str, ...] = (
    "duplicate_erp_exact",
    "duplicate_tracking_webhook_exact",
    "duplicate_invoice_payload_exact",
)


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def explain_failure_reason(failure_reason: str) -> str:
    """Return a plain-English ops explanation for a quarantine failure reason."""
    for marker, explanation in FAILURE_EXPLANATIONS:
        if marker.lower() in failure_reason.lower():
            return explanation
    return "The record failed schema or business-rule validation and was isolated to protect data integrity."


def is_eligible_for_reprocess(failure_reason: str, status: str) -> bool:
    """Return True if a quarantined record can safely be corrected and reprocessed."""
    if status in {"Reprocessed", "Rejected"}:
        return False
    return not failure_reason.startswith(_NON_REPROCESSABLE_PREFIXES)


def list_quarantine_records(
    db_path: Path,
    *,
    source_table: str | None = None,
    status: str | None = None,
    search: str | None = None,
) -> pd.DataFrame:
    """Query quarantined records using strictly parameterized SQL filters."""
    clauses: list[str] = []
    params: list[str] = []

    if source_table and source_table != "ALL":
        clauses.append("source_table = ?")
        params.append(source_table)
    if status and status != "ALL":
        clauses.append("status = ?")
        params.append(status)
    if search and search.strip():
        like_term = f"%{search.strip()}%"
        clauses.append(
            "(source_record_id LIKE ? OR failure_reason LIKE ? OR raw_payload LIKE ? OR quarantine_id LIKE ?)"
        )
        params.extend([like_term, like_term, like_term, like_term])

    where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    query = f"""
    SELECT quarantine_id, run_id, source_table, source_record_id,
           failure_reason, status, data_origin, simulation_id,
           quarantined_at, updated_at, raw_payload, corrected_payload, resolution_note
    FROM quarantine
    {where_sql}
    ORDER BY quarantined_at DESC, quarantine_id ASC
    """
    with get_connection(db_path) as conn:
        rows = conn.execute(query, params).fetchall()
    return pd.DataFrame([dict(r) for r in rows])


def reprocess_quarantine_record(
    config: ReconciliationConfig,
    quarantine_id: str,
    corrected_payload: dict[str, Any],
    *,
    actor: str = "admin",
    note: str = "",
) -> dict[str, Any]:
    """Safely validate, persist, and reprocess a corrected quarantine record."""
    with PIPELINE_LOCK:
        init_db(config.db_path)
        now_iso = _utc_now_iso()

        with get_connection(config.db_path) as conn:
            q_row = conn.execute(
                "SELECT * FROM quarantine WHERE quarantine_id = ?",
                (quarantine_id,),
            ).fetchone()
            if q_row is None:
                raise ValueError(f"Quarantine record '{quarantine_id}' not found.")

            source_table = str(q_row["source_table"])
            current_status = str(q_row["status"])
            failure_reason = str(q_row["failure_reason"])
            data_origin = str(q_row["data_origin"])
            simulation_id = q_row["simulation_id"]

            if not is_eligible_for_reprocess(failure_reason, current_status):
                raise ValueError(
                    f"Quarantine record '{quarantine_id}' (status={current_status}, "
                    f"reason={failure_reason}) is not eligible for reprocessing."
                )

            safe_payload = validate_quarantine_correction_payload(source_table, corrected_payload)
            corrected_json = json.dumps(safe_payload, sort_keys=True, default=str)

            # Re-validate using exact same domain validators as ingestion.
            if source_table == "erp_orders":
                order, err = validate_erp_order(safe_payload, config)
                if err or order is None:
                    raise ValueError(f"Corrected ERP record still invalid: {err}")
                existing = conn.execute(
                    "SELECT order_id FROM orders WHERE order_id = ?",
                    (order.order_id,),
                ).fetchone()
                if existing is not None:
                    raise ValueError(
                        f"Cannot reprocess: order_id '{order.order_id}' already exists in orders."
                    )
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
                target_normalized_id = order.order_id

            elif source_table == "tracking_events":
                event, err = validate_tracking_event(safe_payload)
                if err or event is None:
                    raise ValueError(f"Corrected tracking event still invalid: {err}")
                existing = conn.execute(
                    "SELECT event_id FROM tracking_events WHERE event_id = ?",
                    (event.event_id,),
                ).fetchone()
                if existing is not None:
                    raise ValueError(
                        f"Cannot reprocess: event_id '{event.event_id}' already exists."
                    )
                conn.execute(
                    """
                    INSERT INTO tracking_events (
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
                target_normalized_id = event.event_id

            elif source_table == "invoices":
                invoice, err = validate_invoice(safe_payload, config)
                if err or invoice is None:
                    raise ValueError(f"Corrected invoice still invalid: {err}")
                existing = conn.execute(
                    "SELECT invoice_id FROM invoices WHERE invoice_id = ?",
                    (invoice.invoice_id,),
                ).fetchone()
                if existing is not None:
                    raise ValueError(
                        f"Cannot reprocess: invoice_id '{invoice.invoice_id}' already exists."
                    )
                conn.execute(
                    """
                    INSERT INTO invoices (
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
                target_normalized_id = invoice.invoice_id
            else:
                raise ValueError(f"Unsupported source_table: {source_table}")

            # Original raw_payload is NEVER overwritten.
            conn.execute(
                """
                UPDATE quarantine
                SET status = 'Reprocessed',
                    corrected_payload = ?,
                    resolution_note = ?,
                    updated_at = ?
                WHERE quarantine_id = ?
                """,
                (corrected_json, note.strip() or "Validated and reprocessed", now_iso, quarantine_id),
            )
            record_audit_event(
                conn,
                timestamp=now_iso,
                actor=actor,
                action="QUARANTINE_REPROCESSED",
                target_type="quarantine",
                target_id=quarantine_id,
                details_json=json.dumps(
                    {
                        "source_table": source_table,
                        "normalized_id": target_normalized_id,
                        "note": note.strip(),
                    }
                ),
            )

        # Re-run reconciliation so new exceptions/financials update accurately.
        run_reconciliation(config)
        return {
            "quarantine_id": quarantine_id,
            "status": "Reprocessed",
            "source_table": source_table,
            "normalized_id": target_normalized_id,
        }


def reject_quarantine_record(
    config: ReconciliationConfig,
    quarantine_id: str,
    note: str,
    *,
    actor: str = "admin",
) -> dict[str, str]:
    """Mark a quarantined record as Rejected while preserving the original payload."""
    with PIPELINE_LOCK:
        init_db(config.db_path)
        now_iso = _utc_now_iso()
        with get_connection(config.db_path) as conn:
            q_row = conn.execute(
                "SELECT status FROM quarantine WHERE quarantine_id = ?",
                (quarantine_id,),
            ).fetchone()
            if q_row is None:
                raise ValueError(f"Quarantine record '{quarantine_id}' not found.")
            if q_row["status"] == "Reprocessed":
                raise ValueError("Cannot reject a record that has already been reprocessed.")

            conn.execute(
                """
                UPDATE quarantine
                SET status = 'Rejected',
                    resolution_note = ?,
                    updated_at = ?
                WHERE quarantine_id = ?
                """,
                (note.strip() or "Rejected by operator", now_iso, quarantine_id),
            )
            record_audit_event(
                conn,
                timestamp=now_iso,
                actor=actor,
                action="QUARANTINE_REJECTED",
                target_type="quarantine",
                target_id=quarantine_id,
                details_json=json.dumps({"note": note.strip()}),
            )
        return {"quarantine_id": quarantine_id, "status": "Rejected"}


def get_audit_log(db_path: Path, limit: int = 200) -> pd.DataFrame:
    """Return immutable audit log entries ordered newest first."""
    safe_limit = max(1, min(int(limit), 1000))
    with get_connection(db_path) as conn:
        rows = conn.execute(
            """
            SELECT audit_id, timestamp, actor, action, target_type, target_id, details_json
            FROM audit_log
            ORDER BY audit_id DESC
            LIMIT ?
            """,
            (safe_limit,),
        ).fetchall()
    return pd.DataFrame([dict(r) for r in rows])
