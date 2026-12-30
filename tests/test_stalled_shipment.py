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
