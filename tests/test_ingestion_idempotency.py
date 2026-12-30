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
