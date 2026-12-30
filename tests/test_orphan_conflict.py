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
