"""Dynamic Decimal financial calculations and Pandas reporting views.

Strict anti-double-counting policy:
  - ``recoverable_overcharges_usd``: deduplicated per unique ``invoice_id``
    (if a single carrier invoice triggers both DUPLICATE_INVOICE and
    RATE_OVERCHARGE, only its maximum impact capped at billed_amount_usd is
    counted in recoverable exposure).
  - ``potential_sla_penalties_usd``: distinct SLA breach orders.
  - ``customer_refund_claims_usd``: normalized USD sum of
    ``CUSTOMER_REFUND_CLAIM`` billing records (separate from carrier charges).
  - ``orphan_invoice_exposure_usd``: unmatched invoices pending manual review.
  - ``gross_exposure_usd``: sum of the 4 disjoint buckets above.

No financial totals or KPIs are ever hardcoded.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path
from typing import Any

import pandas as pd

from src.db import get_connection
from src.models import BillingRecordType, ExceptionCategory, ShipmentStatus
from src.normalization import round_usd


ZERO = Decimal("0.00")


@dataclass(frozen=True)
class FinancialSummary:
    total_orders: int
    active_non_cancelled_orders: int
    total_tracking_events: int
    total_invoices: int
    total_quarantined: int
    sla_breach_orders: int
    sla_breach_rate_pct: Decimal
    recoverable_overcharges_usd: Decimal
    potential_sla_penalties_usd: Decimal
    customer_refund_claims_usd: Decimal
    orphan_invoice_exposure_usd: Decimal
    gross_exposure_usd: Decimal
    overcharge_count: int
    stalled_count: int
    orphan_or_conflict_count: int


def compute_financial_summary(db_path: Path) -> FinancialSummary:
    """Compute all dashboard KPIs dynamically from SQLite using Decimal."""
    with get_connection(db_path) as conn:
        total_orders = int(conn.execute("SELECT COUNT(*) FROM orders").fetchone()[0])
        active_orders = int(
            conn.execute(
                "SELECT COUNT(*) FROM orders WHERE order_status != ?",
                (ShipmentStatus.CANCELLED.value,),
            ).fetchone()[0]
        )
        total_events = int(conn.execute("SELECT COUNT(*) FROM tracking_events").fetchone()[0])
        total_invoices = int(conn.execute("SELECT COUNT(*) FROM invoices").fetchone()[0])
        total_quarantined = int(conn.execute("SELECT COUNT(*) FROM quarantine").fetchone()[0])

        exc_rows = conn.execute("SELECT * FROM exceptions").fetchall()
        refund_rows = conn.execute(
            "SELECT billed_amount_usd FROM invoices WHERE record_type = ?",
            (BillingRecordType.CUSTOMER_REFUND_CLAIM.value,),
        ).fetchall()
        inv_amounts = {
            r["invoice_id"]: Decimal(r["billed_amount_usd"])
            for r in conn.execute("SELECT invoice_id, billed_amount_usd FROM invoices").fetchall()
        }

    # Anti-double-count billing overcharges per unique invoice_id
    overcharge_by_invoice: dict[str, Decimal] = {}
    sla_by_order: dict[str, Decimal] = {}
    orphan_by_invoice: dict[str, Decimal] = {}
    overcharge_count = 0
    stalled_count = 0
    orphan_or_conflict_count = 0

    for row in exc_rows:
        cat = row["category"]
        impact = Decimal(row["financial_impact_usd"])
        oid = row["order_id"] or ""
        inv_id = row["invoice_id"] or ""

        if cat == ExceptionCategory.BILLING_OVERCHARGE.value:
            overcharge_count += 1
            if inv_id:
                cap = inv_amounts.get(inv_id, impact)
                effective = min(impact, cap)
                prev = overcharge_by_invoice.get(inv_id, ZERO)
                if effective > prev:
                    overcharge_by_invoice[inv_id] = effective
        elif cat == ExceptionCategory.SLA_BREACH.value:
            prev = sla_by_order.get(oid, ZERO)
            if impact > prev:
                sla_by_order[oid] = impact
        elif cat == ExceptionCategory.STALLED_SHIPMENT.value:
            stalled_count += 1
        elif cat == ExceptionCategory.ORPHAN_OR_CONFLICT.value:
            orphan_or_conflict_count += 1
            if row["subcategory"] == "ORPHAN_INVOICE" and inv_id:
                orphan_by_invoice[inv_id] = max(orphan_by_invoice.get(inv_id, ZERO), impact)

    recoverable_overcharges = round_usd(sum(overcharge_by_invoice.values(), ZERO))
    potential_sla_penalties = round_usd(sum(sla_by_order.values(), ZERO))
    customer_refund_claims = round_usd(
        sum((Decimal(r["billed_amount_usd"]) for r in refund_rows), ZERO)
    )
    orphan_invoice_exposure = round_usd(sum(orphan_by_invoice.values(), ZERO))
    gross_exposure = round_usd(
        recoverable_overcharges
        + potential_sla_penalties
        + customer_refund_claims
        + orphan_invoice_exposure
    )

    sla_breach_orders = len(sla_by_order)
    sla_rate = (
        round_usd((Decimal(sla_breach_orders) / Decimal(active_orders)) * Decimal("100"))
        if active_orders > 0
        else ZERO
    )

    return FinancialSummary(
        total_orders=total_orders,
        active_non_cancelled_orders=active_orders,
        total_tracking_events=total_events,
        total_invoices=total_invoices,
        total_quarantined=total_quarantined,
        sla_breach_orders=sla_breach_orders,
        sla_breach_rate_pct=sla_rate,
        recoverable_overcharges_usd=recoverable_overcharges,
        potential_sla_penalties_usd=potential_sla_penalties,
        customer_refund_claims_usd=customer_refund_claims,
        orphan_invoice_exposure_usd=orphan_invoice_exposure,
        gross_exposure_usd=gross_exposure,
        overcharge_count=overcharge_count,
        stalled_count=stalled_count,
        orphan_or_conflict_count=orphan_or_conflict_count,
    )


def load_exceptions_dataframe(db_path: Path) -> pd.DataFrame:
    """Load exceptions joined with authoritative ERP carrier & customer tier."""
    query = """
    SELECT
        e.exception_id,
        e.category,
        e.subcategory,
        e.severity,
        e.order_id,
        e.invoice_id,
        COALESCE(o.carrier_code, 'UNKNOWN') AS carrier_code,
        COALESCE(o.customer_tier, 'UNKNOWN') AS customer_tier,
        e.financial_impact_usd,
        e.rule_id,
        e.explanation,
        e.source_record_ids,
        e.metadata_json,
        e.detected_at
    FROM exceptions e
    LEFT JOIN orders o ON e.order_id = o.order_id
    ORDER BY CAST(e.financial_impact_usd AS REAL) DESC, e.exception_id ASC
    """
    with get_connection(db_path) as conn:
        rows = conn.execute(query).fetchall()

    records = [
        {
            "exception_id": r["exception_id"],
            "category": r["category"],
            "subcategory": r["subcategory"],
            "severity": r["severity"],
            "order_id": r["order_id"],
            "invoice_id": r["invoice_id"],
            "carrier_code": r["carrier_code"],
            "customer_tier": r["customer_tier"],
            "financial_impact_usd": Decimal(r["financial_impact_usd"]),
            "financial_impact_float": float(Decimal(r["financial_impact_usd"])),
            "rule_id": r["rule_id"],
            "explanation": r["explanation"],
            "source_record_ids": json.loads(r["source_record_ids"]),
            "metadata": json.loads(r["metadata_json"]),
            "detected_at": r["detected_at"],
        }
        for r in rows
    ]
    return pd.DataFrame(records)


def breakdown_by_exception_type(db_path: Path) -> pd.DataFrame:
    """Dollar impact grouped by exception category using exact Decimal sums."""
    df = load_exceptions_dataframe(db_path)
    if df.empty:
        return pd.DataFrame(columns=["category", "count", "impact_usd"])
    rows = []
    for category, group in df.groupby("category", sort=True):
        total = round_usd(sum(group["financial_impact_usd"].tolist(), ZERO))
        rows.append(
            {
                "category": category,
                "count": int(len(group)),
                "impact_usd": f"{total:.2f}",
                "impact_float": float(total),
            }
        )
    return pd.DataFrame(rows).sort_values("impact_float", ascending=False).reset_index(drop=True)


def breakdown_by_carrier(db_path: Path) -> pd.DataFrame:
    """Dollar impact grouped by authoritative ERP carrier code."""
    df = load_exceptions_dataframe(db_path)
    if df.empty:
        return pd.DataFrame(columns=["carrier_code", "count", "impact_usd"])
    rows = []
    for carrier, group in df.groupby("carrier_code", sort=True):
        total = round_usd(sum(group["financial_impact_usd"].tolist(), ZERO))
        rows.append(
            {
                "carrier_code": carrier,
                "count": int(len(group)),
                "impact_usd": f"{total:.2f}",
                "impact_float": float(total),
            }
        )
    return pd.DataFrame(rows).sort_values("impact_float", ascending=False).reset_index(drop=True)


def rank_top_fixes(db_path: Path, top_n: int = 3) -> list[dict[str, Any]]:
    """Rank the highest-value operational fixes using deduplicated Decimal totals."""
    with get_connection(db_path) as conn:
        exc_rows = conn.execute("SELECT * FROM exceptions").fetchall()
        inv_amounts = {
            r["invoice_id"]: Decimal(r["billed_amount_usd"])
            for r in conn.execute("SELECT invoice_id, billed_amount_usd FROM invoices").fetchall()
        }

    # Group deduplicated dollar value by actionable fix bucket
    buckets: dict[str, dict[str, Any]] = {
        "Automated Pre-Payment Invoice Audit": {
            "description": (
                "Enforce pre-payment checks against ERP contracted rates (2% tolerance), "
                "duplicate invoice signatures, and cancelled-order status before paying carriers."
            ),
            "invoices": {},
            "orders": set(),
        },
        "Enterprise & High-Risk SLA Intervention": {
            "description": (
                "Trigger proactive escalation alerts for shipments approaching promised delivery "
                "windows and stalled >48h, prioritizing Enterprise tier orders."
            ),
            "orders": {},
            "order_set": set(),
        },
        "Order-ID Validation & ERP-Billing Reconciliation Gate": {
            "description": (
                "Reject or hold orphan carrier invoices lacking a valid ERP order ID and "
                "reconcile missing carrier codes before billing settlement."
            ),
            "invoices": {},
            "orders": set(),
        },
    }

    for row in exc_rows:
        cat = row["category"]
        sub = row["subcategory"]
        impact = Decimal(row["financial_impact_usd"])
        inv_id = row["invoice_id"] or ""
        oid = row["order_id"] or ""

        if cat == ExceptionCategory.BILLING_OVERCHARGE.value and inv_id:
            cap = inv_amounts.get(inv_id, impact)
            effective = min(impact, cap)
            b = buckets["Automated Pre-Payment Invoice Audit"]
            b["invoices"][inv_id] = max(b["invoices"].get(inv_id, ZERO), effective)
            if oid:
                b["orders"].add(oid)
        elif cat == ExceptionCategory.SLA_BREACH.value and oid:
            b = buckets["Enterprise & High-Risk SLA Intervention"]
            b["orders"][oid] = max(b["orders"].get(oid, ZERO), impact)
            b["order_set"].add(oid)
        elif sub == "ORPHAN_INVOICE" and inv_id:
            b = buckets["Order-ID Validation & ERP-Billing Reconciliation Gate"]
            b["invoices"][inv_id] = max(b["invoices"].get(inv_id, ZERO), impact)
            if oid:
                b["orders"].add(oid)

    ranked = []
    for title, data in buckets.items():
        if "invoices" in data:
            total = round_usd(sum(data["invoices"].values(), ZERO))
            count = len(data["invoices"])
        else:
            total = round_usd(sum(data["orders"].values(), ZERO))
            count = len(data["orders"])
        ranked.append(
            {
                "fix_title": title,
                "estimated_value_usd": total,
                "record_count": count,
                "description": data["description"],
            }
        )

    ranked.sort(key=lambda x: x["estimated_value_usd"], reverse=True)
    return ranked[:top_n]


def get_side_by_side_evidence(db_path: Path, order_id: str | None, invoice_id: str | None = None) -> dict[str, Any]:
    """Fetch ERP order, tracking events, and billing records side by side."""
    with get_connection(db_path) as conn:
        order_row = None
        if order_id:
            r = conn.execute("SELECT * FROM orders WHERE order_id = ?", (order_id,)).fetchone()
            order_row = dict(r) if r else None

        tracking_rows: list[dict[str, Any]] = []
        if order_id:
            tracking_rows = [
                dict(r)
                for r in conn.execute(
                    """
                    SELECT event_id, source_record_id, order_id, event_status,
                           event_timestamp, location, ingested_at, is_out_of_order
                    FROM tracking_events
                    WHERE order_id = ?
                    ORDER BY event_timestamp ASC, event_id ASC
                    """,
                    (order_id,),
                ).fetchall()
            ]

        invoice_rows: list[dict[str, Any]] = []
        if order_id:
            invoice_rows = [
                dict(r)
                for r in conn.execute(
                    "SELECT * FROM invoices WHERE order_id = ? ORDER BY issued_at ASC",
                    (order_id,),
                ).fetchall()
            ]
        elif invoice_id:
            invoice_rows = [
                dict(r)
                for r in conn.execute(
                    "SELECT * FROM invoices WHERE invoice_id = ?",
                    (invoice_id,),
                ).fetchall()
            ]

        quarantine_rows: list[dict[str, Any]] = []
        if order_id:
            all_q = conn.execute("SELECT * FROM quarantine").fetchall()
            for q in all_q:
                if order_id in q["raw_payload"]:
                    quarantine_rows.append(dict(q))

    return {
        "order": order_row,
        "tracking_events": tracking_rows,
        "invoices": invoice_rows,
        "quarantine_matches": quarantine_rows,
    }


def load_quarantine_dataframe(db_path: Path) -> pd.DataFrame:
    """Return all quarantined records for ops visibility."""
    with get_connection(db_path) as conn:
        rows = conn.execute(
            """
            SELECT quarantine_id, source_table, source_record_id,
                   failure_reason, raw_payload, quarantined_at
            FROM quarantine
            ORDER BY source_table, source_record_id
            """
        ).fetchall()
    return pd.DataFrame([dict(r) for r in rows])
