"""Deterministic synthetic dataset generator for SwiftShip Logistics.

Uses a fixed random seed (default ``42``) and fixed reference timestamp
(``as_of``) to produce reproducible raw exports containing:
  - 65+ ERP orders (incl. exact duplicates, conflicting duplicate order_id,
    and missing carrier codes)
  - 200+ carrier tracking webhooks (incl. duplicate event IDs, out-of-order
    arrivals, mixed date formats, stalled shipments, SLA breaches, orphans,
    and contradictory statuses)
  - 70+ billing ledger records (incl. mixed currency formats, overcharges >2%,
    within-tolerance charges <=2%, duplicate invoices, cancelled-shipment
    invoices, customer refund claims, orphan invoices, and malformed records)
"""

from __future__ import annotations

import json
import random
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path
from typing import Any

from src.config import ReconciliationConfig
from src.normalization import round_usd


ORIGINS = ("New York, US", "Chicago, US", "Dallas, US", "Atlanta, US", "Los Angeles, US")
DESTINATIONS = ("Seattle, US", "Boston, US", "Miami, US", "Denver, US", "Phoenix, US")
HUBS = ("Memphis Hub", "Louisville Hub", "Indianapolis Hub", "Newark Hub", "Oakland Hub")


def _format_mixed_date(dt: datetime, idx: int) -> str | int:
    """Format a UTC datetime in varied messy formats deterministically."""
    choice = idx % 4
    if choice == 0:
        return dt.strftime("%Y-%m-%dT%H:%M:%SZ")
    if choice == 1:
        return dt.strftime("%d/%m/%Y %H:%M")
    if choice == 2:
        return dt.strftime("%m-%d-%Y %H:%M")
    return int(dt.timestamp())


def _format_mixed_currency(amount_usd: Decimal, idx: int, fx_rates: dict[str, Decimal]) -> tuple[str, str | None]:
    """Convert USD amount into varied messy currency string formats."""
    choice = idx % 5
    if choice == 0:
        return f"${amount_usd:,.2f}", None
    if choice == 1:
        eur = round_usd(amount_usd / fx_rates["EUR"])
        return f"EUR {eur:,.2f}", "EUR"
    if choice == 2:
        gbp = round_usd(amount_usd / fx_rates["GBP"])
        return f"£{gbp:,.2f}", None
    if choice == 3:
        inr = round_usd(amount_usd / fx_rates["INR"])
        return f"₹{inr:,.2f}", "INR"
    cad = round_usd(amount_usd / fx_rates["CAD"])
    return f"CAD {cad:,.2f}", "CAD"


def generate_synthetic_dataset(config: ReconciliationConfig) -> dict[str, Path]:
    """Generate and persist deterministic JSON source files."""
    rng = random.Random(config.seed)
    as_of = config.as_of.astimezone(timezone.utc)
    fx_rates = dict(config.fx_rates_to_usd)

    config.synthetic_dir.mkdir(parents=True, exist_ok=True)

    erp_orders: list[dict[str, Any]] = []
    tracking_events: list[dict[str, Any]] = []
    invoices: list[dict[str, Any]] = []

    num_orders = 64
    event_seq = 1
    invoice_seq = 1

    # Scenario buckets by 1-based order index (64 unique orders):
    # 1..30: clean delivered on time
    # 31..38: SLA breach (delivered late) — mix Enterprise & Standard
    # 39..42: SLA breach (undelivered past deadline, still in transit)
    # 43..48: Billing overcharge (>2% above contracted rate)
    # 49..50: Within-tolerance billing (+1.5%, MUST NOT be flagged as overcharge)
    # 51..54: Stalled shipments (>48h without tracking update while in transit)
    # 55..57: Cancelled shipments WITH carrier invoices billed
    # 58..60: Contradictory status (ERP Cancelled/Created vs Delivered tracking)
    # 61..62: Clean delivered with CUSTOMER_REFUND_CLAIM records
    # 63..64: Missing carrier_code in ERP (quarantined)

    for idx in range(1, num_orders + 1):
        order_id = f"ORD-{1000 + idx}"
        carrier = config.allowed_carriers[(idx - 1) % len(config.allowed_carriers)]
        tier = "Enterprise" if idx % 3 == 1 else "Standard"
        customer_id = f"CUST-{200 + (idx % 12)}"
        origin = rng.choice(ORIGINS)
        destination = rng.choice(DESTINATIONS)
        contracted = Decimal(str(rng.randint(320, 1450))) + Decimal(str(rng.choice(["0.00", "0.25", "0.50", "0.75"])))

        created_dt = as_of - timedelta(days=10 + (idx % 5), hours=rng.randint(0, 6))
        promised_dt = created_dt + timedelta(days=4)

        order_status = "Delivered"
        if 39 <= idx <= 42:
            order_status = "InTransit"
            promised_dt = as_of - timedelta(hours=18 + (idx - 38) * 14)
            created_dt = promised_dt - timedelta(days=3)
        elif 51 <= idx <= 54:
            order_status = "InTransit"
            promised_dt = as_of + timedelta(days=2)  # NOT an SLA breach yet, purely stalled
            created_dt = as_of - timedelta(days=5)
        elif 55 <= idx <= 57:
            order_status = "Cancelled"
        elif idx == 58:
            order_status = "Cancelled"
        elif idx in (59, 60):
            order_status = "Created"

        erp_row: dict[str, Any] = {
            "source_record_id": f"ERP-{idx:04d}",
            "order_id": order_id,
            "customer_id": customer_id,
            "customer_tier": tier,
            "carrier_code": "" if idx in (63, 64) else carrier,
            "origin": origin,
            "destination": destination,
            "order_status": order_status,
            "promised_delivery_at": _format_mixed_date(promised_dt, idx),
            "contracted_charge": f"{contracted:.2f}",
            "currency": "USD",
            "created_at": _format_mixed_date(created_dt, idx + 1),
        }
        erp_orders.append(erp_row)

        # Skip normal tracking/invoice generation for missing-carrier orders except 1 tracking ref
        if idx in (63, 64):
            tracking_events.append(
                {
                    "source_record_id": f"TRK-{event_seq:05d}",
                    "event_id": f"EVT-{event_seq:05d}",
                    "order_id": order_id,
                    "event_status": "PickedUp",
                    "event_timestamp": _format_mixed_date(created_dt + timedelta(hours=4), event_seq),
                    "location": origin,
                    "ingested_at": (created_dt + timedelta(hours=5)).strftime("%Y-%m-%dT%H:%M:%SZ"),
                }
            )
            event_seq += 1
            continue

        # Helper to append a tracking event
        def add_event(status: str, ts: datetime, loc: str, ingest_offset_min: int = 5) -> dict[str, Any]:
            nonlocal event_seq
            ev = {
                "source_record_id": f"TRK-{event_seq:05d}",
                "event_id": f"EVT-{event_seq:05d}",
                "order_id": order_id,
                "event_status": status,
                "event_timestamp": _format_mixed_date(ts, event_seq),
                "location": loc,
                "ingested_at": (ts + timedelta(minutes=ingest_offset_min)).strftime("%Y-%m-%dT%H:%M:%SZ"),
            }
            tracking_events.append(ev)
            event_seq += 1
            return ev

        picked_ts = created_dt + timedelta(hours=6)
        in_transit_ts = picked_ts + timedelta(hours=18)

        if 55 <= idx <= 57:
            # Cancelled orders: no delivery events
            pass
        elif 51 <= idx <= 54:
            # Stalled >48h in transit
            add_event("PickedUp", picked_ts, origin)
            stalled_ts = as_of - timedelta(hours=54 + (idx - 51) * 16)
            add_event("InTransit", stalled_ts, rng.choice(HUBS))
            add_event("Delayed", stalled_ts + timedelta(minutes=10), rng.choice(HUBS))
        elif 39 <= idx <= 42:
            # Undelivered past deadline (also active transit)
            add_event("PickedUp", picked_ts, origin)
            add_event("InTransit", as_of - timedelta(hours=10), rng.choice(HUBS))
            add_event("Delayed", as_of - timedelta(hours=4), rng.choice(HUBS))
        elif 31 <= idx <= 38:
            # Delivered late (SLA breach)
            late_hours = 8 + (idx - 30) * 11
            delivered_ts = promised_dt + timedelta(hours=late_hours)
            add_event("PickedUp", picked_ts, origin)
            # Deliberately out-of-order ingestion for half of these
            if idx % 2 == 0:
                add_event("InTransit", in_transit_ts, rng.choice(HUBS), ingest_offset_min=180)
                add_event("OutForDelivery", delivered_ts - timedelta(hours=3), destination, ingest_offset_min=15)
            else:
                add_event("InTransit", in_transit_ts, rng.choice(HUBS))
                add_event("OutForDelivery", delivered_ts - timedelta(hours=3), destination)
            add_event("Delivered", delivered_ts, destination)
        elif idx == 58:
            # ERP says Cancelled, tracking shows Delivered
            add_event("PickedUp", picked_ts, origin)
            add_event("Delivered", promised_dt - timedelta(hours=4), destination)
        elif idx in (59, 60):
            # ERP says Created, tracking shows Delivered (contradictory status)
            add_event("PickedUp", picked_ts, origin)
            add_event("InTransit", in_transit_ts, rng.choice(HUBS))
            add_event("Delivered", promised_dt - timedelta(hours=6), destination)
        else:
            # Clean on-time delivered shipment
            delivered_ts = promised_dt - timedelta(hours=6 + (idx % 12))
            add_event("PickedUp", picked_ts, origin)
            ev_t = add_event("InTransit", in_transit_ts, rng.choice(HUBS))
            # Out-of-order arrival on every 5th clean shipment
            if idx % 5 == 0:
                ev_t["ingested_at"] = (delivered_ts + timedelta(hours=2)).strftime("%Y-%m-%dT%H:%M:%SZ")
            add_event("OutForDelivery", delivered_ts - timedelta(hours=3), destination)
            ev_del = add_event("Delivered", delivered_ts, destination)
            # Duplicate webhook payload on every 6th clean shipment
            if idx % 6 == 0:
                tracking_events.append(dict(ev_del))

        # --- Billing ledger records ---
        billed_usd = contracted
        if 43 <= idx <= 48:
            # Billing overcharge well above 2% tolerance (8% to 28%)
            markup = Decimal("1.08") + Decimal("0.04") * Decimal(idx - 43)
            billed_usd = round_usd(contracted * markup)
        elif idx in (49, 50):
            # Within 2% tolerance (+1.5%) — should NOT trigger overcharge
            billed_usd = round_usd(contracted * Decimal("1.015"))

        raw_amt, curr_hint = _format_mixed_currency(billed_usd, idx, fx_rates)
        issued_dt = created_dt + timedelta(days=5)
        inv_num = f"INV-{5000 + invoice_seq}"
        inv_record: dict[str, Any] = {
            "source_record_id": f"BIL-{invoice_seq:05d}",
            "invoice_id": f"INVR-{invoice_seq:05d}",
            "invoice_number": inv_num,
            "order_id": order_id,
            "record_type": "CARRIER_CHARGE",
            "billed_amount": raw_amt,
            "currency": curr_hint,
            "issued_at": _format_mixed_date(issued_dt, invoice_seq),
            "invoice_status": "OPEN",
        }
        invoices.append(inv_record)
        invoice_seq += 1

        # Duplicate invoice for orders 43 and 44 (same order_id, amount, type; new source_record_id)
        if idx in (43, 44):
            invoices.append(
                {
                    "source_record_id": f"BIL-{invoice_seq:05d}",
                    "invoice_id": f"INVR-{invoice_seq:05d}",
                    "invoice_number": f"INV-{5000 + invoice_seq}",
                    "order_id": order_id,
                    "record_type": "CARRIER_CHARGE",
                    "billed_amount": f"${billed_usd:,.2f}",
                    "currency": "USD",
                    "issued_at": (issued_dt + timedelta(hours=6)).strftime("%Y-%m-%dT%H:%M:%SZ"),
                    "invoice_status": "OPEN",
                }
            )
            invoice_seq += 1

        # Customer refund claims on orders 61 and 62 (and also 31 for Enterprise late claim)
        if idx in (31, 61, 62):
            refund_usd = round_usd(contracted * Decimal("0.15"))
            invoices.append(
                {
                    "source_record_id": f"BIL-{invoice_seq:05d}",
                    "invoice_id": f"INVR-{invoice_seq:05d}",
                    "invoice_number": f"CLM-{6000 + invoice_seq}",
                    "order_id": order_id,
                    "record_type": "CUSTOMER_REFUND_CLAIM",
                    "billed_amount": f"${refund_usd:,.2f}",
                    "currency": "USD",
                    "issued_at": (issued_dt + timedelta(days=1)).strftime("%Y-%m-%dT%H:%M:%SZ"),
                    "invoice_status": "PENDING_REVIEW",
                }
            )
            invoice_seq += 1

    # --- Duplicate ERP rows (exact + conflicting order_id) ---
    erp_orders.append(dict(erp_orders[0]))  # exact duplicate of ORD-1001
    erp_orders.append(dict(erp_orders[4]))  # exact duplicate of ORD-1005
    conflicting_erp = dict(erp_orders[1])
    conflicting_erp["source_record_id"] = "ERP-9001"
    conflicting_erp["contracted_charge"] = "9999.00"
    erp_orders.append(conflicting_erp)

    # --- Malformed ERP row for quarantine ---
    erp_orders.append(
        {
            "source_record_id": "ERP-9002",
            "order_id": "ORD-9902",
            "customer_id": "CUST-299",
            "customer_tier": "Enterprise",
            "carrier_code": "APEX_FREIGHT",
            "origin": "New York, US",
            "destination": "Miami, US",
            "order_status": "Created",
            "promised_delivery_at": "NOT-A-DATE",
            "contracted_charge": "450.00",
            "currency": "USD",
            "created_at": as_of.strftime("%Y-%m-%dT%H:%M:%SZ"),
        }
    )

    # --- Orphan tracking events (no matching ERP order) ---
    for orphan_idx in range(1, 4):
        ts = as_of - timedelta(hours=12 * orphan_idx)
        tracking_events.append(
            {
                "source_record_id": f"TRK-{event_seq:05d}",
                "event_id": f"EVT-{event_seq:05d}",
                "order_id": f"ORD-ORPHAN-{orphan_idx}",
                "event_status": "InTransit",
                "event_timestamp": ts.strftime("%Y-%m-%dT%H:%M:%SZ"),
                "location": rng.choice(HUBS),
                "ingested_at": (ts + timedelta(minutes=10)).strftime("%Y-%m-%dT%H:%M:%SZ"),
            }
        )
        event_seq += 1

    # --- Malformed tracking event (missing event_id) for quarantine ---
    tracking_events.append(
        {
            "source_record_id": "TRK-BAD-01",
            "event_id": "",
            "order_id": "ORD-1002",
            "event_status": "InTransit",
            "event_timestamp": as_of.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "location": "Memphis Hub",
            "ingested_at": as_of.strftime("%Y-%m-%dT%H:%M:%SZ"),
        }
    )

    # --- Orphan invoices (no matching ERP order) ---
    for orphan_idx in range(1, 3):
        amt = Decimal("540.00") if orphan_idx == 1 else Decimal("815.50")
        invoices.append(
            {
                "source_record_id": f"BIL-{invoice_seq:05d}",
                "invoice_id": f"INVR-{invoice_seq:05d}",
                "invoice_number": f"INV-ORPHAN-{orphan_idx}",
                "order_id": f"ORD-MISSING-{orphan_idx}",
                "record_type": "CARRIER_CHARGE",
                "billed_amount": f"${amt:,.2f}",
                "currency": "USD",
                "issued_at": (as_of - timedelta(days=2)).strftime("%Y-%m-%dT%H:%M:%SZ"),
                "invoice_status": "OPEN",
            }
        )
        invoice_seq += 1

    # --- Malformed invoices (unsupported currency, unparseable amount) for quarantine ---
    invoices.append(
        {
            "source_record_id": "BIL-BAD-01",
            "invoice_id": "INVR-BAD-01",
            "invoice_number": "INV-BAD-01",
            "order_id": "ORD-1003",
            "record_type": "CARRIER_CHARGE",
            "billed_amount": "JPY 85000",
            "currency": "JPY",
            "issued_at": as_of.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "invoice_status": "OPEN",
        }
    )
    invoices.append(
        {
            "source_record_id": "BIL-BAD-02",
            "invoice_id": "INVR-BAD-02",
            "invoice_number": "INV-BAD-02",
            "order_id": "ORD-1004",
            "record_type": "CARRIER_CHARGE",
            "billed_amount": "N/A",
            "currency": "USD",
            "issued_at": as_of.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "invoice_status": "OPEN",
        }
    )

    erp_path = config.synthetic_dir / "erp_orders.json"
    tracking_path = config.synthetic_dir / "tracking_events.json"
    invoices_path = config.synthetic_dir / "invoices.json"

    erp_path.write_text(json.dumps(erp_orders, indent=2), encoding="utf-8")
    tracking_path.write_text(json.dumps(tracking_events, indent=2), encoding="utf-8")
    invoices_path.write_text(json.dumps(invoices, indent=2), encoding="utf-8")

    return {
        "erp_orders": erp_path,
        "tracking_events": tracking_path,
        "invoices": invoices_path,
    }
