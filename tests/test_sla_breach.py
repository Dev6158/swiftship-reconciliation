"""Tests for SLA breach detection (delivered late & undelivered past deadline)."""

from __future__ import annotations

from decimal import Decimal

from src.config import ReconciliationConfig
from src.ingestion import ingest_batches
from src.models import ExceptionCategory
from src.reconciliation import run_reconciliation


def _order(order_id: str, tier: str, status: str, promised: str, charge: str = "1000.00") -> dict:
    return {
        "source_record_id": f"ERP-{order_id}",
        "order_id": order_id,
        "customer_id": "CUST-1",
        "customer_tier": tier,
        "carrier_code": "APEX_FREIGHT",
        "origin": "Chicago, US",
        "destination": "Boston, US",
        "order_status": status,
        "promised_delivery_at": promised,
        "contracted_charge": charge,
        "currency": "USD",
        "created_at": "2026-12-20T12:00:00Z",
    }


def test_enterprise_vs_standard_late_delivery_penalties(test_config: ReconciliationConfig) -> None:
    erp = [
        _order("ORD-ENT", "Enterprise", "Delivered", "2026-12-25T12:00:00Z", "1000.00"),
        _order("ORD-STD", "Standard", "Delivered", "2026-12-25T12:00:00Z", "1000.00"),
        _order("ORD-ONTIME", "Enterprise", "Delivered", "2026-12-26T12:00:00Z", "1000.00"),
    ]
    # Both late orders delivered 12h late -> ceil(12/24)=1 day late
    # Enterprise: 5% base + 5%*1 = 10% = $100.00
    # Standard: 2% base + 2%*1 = 4% = $40.00
    events = [
        {
            "source_record_id": "TRK-1",
            "event_id": "EVT-1",
            "order_id": "ORD-ENT",
            "event_status": "Delivered",
            "event_timestamp": "2026-12-26T00:00:00Z",
            "location": "Boston, US",
            "ingested_at": "2026-12-26T00:05:00Z",
        },
        {
            "source_record_id": "TRK-2",
            "event_id": "EVT-2",
            "order_id": "ORD-STD",
            "event_status": "Delivered",
            "event_timestamp": "2026-12-26T00:00:00Z",
            "location": "Boston, US",
            "ingested_at": "2026-12-26T00:05:00Z",
        },
        {
            "source_record_id": "TRK-3",
            "event_id": "EVT-3",
            "order_id": "ORD-ONTIME",
            "event_status": "Delivered",
            "event_timestamp": "2026-12-26T10:00:00Z",
            "location": "Boston, US",
            "ingested_at": "2026-12-26T10:05:00Z",
        },
    ]

    ingest_batches(test_config, erp, events, [])
    excs = [e for e in run_reconciliation(test_config) if e.category == ExceptionCategory.SLA_BREACH]
    by_order = {e.order_id: e for e in excs}

    assert set(by_order.keys()) == {"ORD-ENT", "ORD-STD"}
    assert by_order["ORD-ENT"].financial_impact_usd == Decimal("100.00")
    assert by_order["ORD-STD"].financial_impact_usd == Decimal("40.00")


def test_undelivered_past_deadline_and_cancelled_exclusion(test_config: ReconciliationConfig) -> None:
    erp = [
        _order("ORD-OPEN-LATE", "Enterprise", "InTransit", "2026-12-28T12:00:00Z", "1000.00"),
        _order("ORD-CANCELLED", "Enterprise", "Cancelled", "2026-12-20T12:00:00Z", "1000.00"),
    ]
    ingest_batches(test_config, erp, [], [])
    excs = [e for e in run_reconciliation(test_config) if e.category == ExceptionCategory.SLA_BREACH]
    assert len(excs) == 1
    assert excs[0].order_id == "ORD-OPEN-LATE"
    assert excs[0].subcategory == "UNDELIVERED_PAST_DEADLINE_ENTERPRISE"
    # as_of=2026-12-30T12:00Z -> 48h late -> 2 days -> 5% + 10% = 15% = $150.00
    assert excs[0].financial_impact_usd == Decimal("150.00")
