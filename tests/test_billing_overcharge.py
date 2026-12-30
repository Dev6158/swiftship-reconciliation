"""Tests for billing overcharges, 2% tolerance, cancelled, duplicate, and refunds."""

from __future__ import annotations

from decimal import Decimal

from src.config import ReconciliationConfig
from src.finance import compute_financial_summary
from src.ingestion import ingest_batches
from src.models import ExceptionCategory
from src.reconciliation import run_reconciliation


def _order(order_id: str, status: str = "Delivered", charge: str = "1000.00") -> dict:
    return {
        "source_record_id": f"ERP-{order_id}",
        "order_id": order_id,
        "customer_id": "CUST-1",
        "customer_tier": "Standard",
        "carrier_code": "NORTHSTAR_LOG",
        "origin": "Dallas, US",
        "destination": "Denver, US",
        "order_status": status,
        "promised_delivery_at": "2026-12-31T12:00:00Z",
        "contracted_charge": charge,
        "currency": "USD",
        "created_at": "2026-12-20T12:00:00Z",
    }


def _inv(
    src_id: str,
    inv_num: str,
    order_id: str,
    amount: str,
    currency: str = "USD",
    record_type: str = "CARRIER_CHARGE",
) -> dict:
    return {
        "source_record_id": src_id,
        "invoice_number": inv_num,
        "order_id": order_id,
        "record_type": record_type,
        "billed_amount": amount,
        "currency": currency,
        "issued_at": "2026-12-25T12:00:00Z",
        "invoice_status": "OPEN",
    }


def test_tolerance_boundary_fx_and_refund_separation(test_config: ReconciliationConfig) -> None:
    erp = [
        _order("ORD-EXACT-2", charge="1000.00"),
        _order("ORD-OVER-EUR", charge="1000.00"),
        _order("ORD-CANCEL", status="Cancelled", charge="400.00"),
        _order("ORD-DUP", charge="500.00"),
        _order("ORD-REFUND", charge="600.00"),
    ]
    invoices = [
        # Exactly 2.00% over -> MUST NOT be flagged
        _inv("BIL-1", "INV-1", "ORD-EXACT-2", "$1,020.00"),
        # EUR 1000 @ 1.0850 = $1,085.00 -> overcharge $85.00 (>2%)
        _inv("BIL-2", "INV-2", "ORD-OVER-EUR", "EUR 1000.00", currency="EUR"),
        # Cancelled order billed $400.00
        _inv("BIL-3", "INV-3", "ORD-CANCEL", "$400.00"),
        # Duplicate invoice for ORD-DUP
        _inv("BIL-4A", "INV-4A", "ORD-DUP", "$500.00"),
        _inv("BIL-4B", "INV-4B", "ORD-DUP", "$500.00"),
        # Customer refund claim must be tracked SEPARATELY from carrier overcharges
        _inv("BIL-5", "CLM-5", "ORD-REFUND", "$90.00", record_type="CUSTOMER_REFUND_CLAIM"),
    ]

    ingest_batches(test_config, erp, [], invoices)
    excs = run_reconciliation(test_config)
    billing_excs = [e for e in excs if e.category == ExceptionCategory.BILLING_OVERCHARGE]
    subcats = {e.subcategory for e in billing_excs}

    assert subcats == {"RATE_OVERCHARGE", "CANCELLED_SHIPMENT_BILLED", "DUPLICATE_INVOICE"}
    assert all(e.order_id != "ORD-EXACT-2" for e in billing_excs)
    assert all(e.order_id != "ORD-REFUND" for e in billing_excs)

    summary = compute_financial_summary(test_config.db_path)
    # 85.00 + 400.00 + 500.00 = 985.00
    assert summary.recoverable_overcharges_usd == Decimal("985.00")
    assert summary.customer_refund_claims_usd == Decimal("90.00")
    assert summary.gross_exposure_usd == Decimal("1075.00")
