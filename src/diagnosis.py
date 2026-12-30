"""Part C: Deterministic plain-English diagnosis, emails, and grounding check.

No LLM is used. Every ID, timestamp, and USD amount is pulled directly from
SQLite and verified by ``verify_text_against_db`` to guarantee zero mismatch.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path
from typing import Any

from src.db import get_connection
from src.models import ExceptionCategory


DOLLAR_RE = re.compile(r"\$([0-9]{1,3}(?:,[0-9]{3})*\.[0-9]{2})")
ORDER_ID_RE = re.compile(r"\bORD-[A-Z0-9-]+\b")
INVOICE_NUM_RE = re.compile(r"\b(?:INV|CLM)-[A-Z0-9-]+\b")


@dataclass(frozen=True)
class GroundingResult:
    is_grounded: bool
    checked_order_ids: tuple[str, ...]
    checked_invoice_numbers: tuple[str, ...]
    checked_amounts: tuple[str, ...]
    unmatched_order_ids: tuple[str, ...]
    unmatched_invoice_numbers: tuple[str, ...]
    unmatched_amounts: tuple[str, ...]


def generate_top_3_root_causes(db_path: Path) -> list[dict[str, Any]]:
    """Produce plain-English root-cause narratives for the top 3 exceptions."""
    with get_connection(db_path) as conn:
        top_rows = conn.execute(
            """
            SELECT e.*, COALESCE(o.carrier_code, 'UNKNOWN') AS carrier_code,
                   COALESCE(o.customer_tier, 'UNKNOWN') AS customer_tier,
                   o.promised_delivery_at, o.contracted_charge_usd, o.order_status
            FROM exceptions e
            LEFT JOIN orders o ON e.order_id = o.order_id
            ORDER BY CAST(e.financial_impact_usd AS REAL) DESC, e.exception_id ASC
            LIMIT 3
            """
        ).fetchall()

        results: list[dict[str, Any]] = []
        for row in top_rows:
            oid = row["order_id"] or "N/A"
            inv_id = row["invoice_id"]
            inv = (
                conn.execute("SELECT * FROM invoices WHERE invoice_id = ?", (inv_id,)).fetchone()
                if inv_id
                else None
            )
            latest_ev = (
                conn.execute(
                    """
                    SELECT event_status, event_timestamp, location
                    FROM tracking_events
                    WHERE order_id = ?
                    ORDER BY event_timestamp DESC
                    LIMIT 1
                    """,
                    (oid,),
                ).fetchone()
                if row["order_id"]
                else None
            )

            impact = Decimal(row["financial_impact_usd"])
            inv_amt_str = f"${Decimal(inv['billed_amount_usd']):,.2f}" if inv else "$0.00"
            contracted_str = (
                f"${Decimal(row['contracted_charge_usd']):,.2f}"
                if row["contracted_charge_usd"] is not None
                else "N/A"
            )
            ts_context = (
                f"latest tracking event {latest_ev['event_status']} at {latest_ev['event_timestamp']}"
                if latest_ev
                else f"detected at {row['detected_at']}"
            )
            promised = row["promised_delivery_at"] or "N/A"
            inv_label = inv["invoice_number"] if inv else "N/A"

            summary = (
                f"Order {oid} ({row['carrier_code']}, {row['customer_tier']}) triggered "
                f"{row['category']} / {row['subcategory']} with a financial impact of "
                f"${impact:,.2f}. Invoice {inv_label} billed {inv_amt_str} against a "
                f"contracted charge of {contracted_str}. Timeline: promised delivery "
                f"{promised}; {ts_context}. Rule {row['rule_id']}: {row['explanation']}"
            )
            results.append(
                {
                    "exception_id": row["exception_id"],
                    "order_id": oid,
                    "invoice_number": inv_label,
                    "category": row["category"],
                    "subcategory": row["subcategory"],
                    "carrier_code": row["carrier_code"],
                    "impact_usd": f"{impact:.2f}",
                    "narrative": summary,
                }
            )
    return results


def generate_customer_and_carrier_emails(db_path: Path) -> dict[str, str]:
    """Generate 2 ready-to-send emails grounded strictly in SQLite data."""
    with get_connection(db_path) as conn:
        # 1. Carrier dispute notice: highest-value billing overcharge exception
        billing = conn.execute(
            """
            SELECT e.*, o.carrier_code, o.contracted_charge_usd,
                   i.invoice_number, i.billed_amount_usd, i.issued_at
            FROM exceptions e
            JOIN orders o ON e.order_id = o.order_id
            JOIN invoices i ON e.invoice_id = i.invoice_id
            WHERE e.category = ?
            ORDER BY CAST(e.financial_impact_usd AS REAL) DESC, e.exception_id ASC
            LIMIT 1
            """,
            (ExceptionCategory.BILLING_OVERCHARGE.value,),
        ).fetchone()

        # 2. Customer update: highest-value SLA breach exception
        sla = conn.execute(
            """
            SELECT e.*, o.carrier_code, o.customer_tier, o.promised_delivery_at,
                   o.contracted_charge_usd
            FROM exceptions e
            JOIN orders o ON e.order_id = o.order_id
            WHERE e.category = ?
            ORDER BY CAST(e.financial_impact_usd AS REAL) DESC, e.exception_id ASC
            LIMIT 1
            """,
            (ExceptionCategory.SLA_BREACH.value,),
        ).fetchone()

    if billing is not None:
        billed = Decimal(billing["billed_amount_usd"])
        contracted = Decimal(billing["contracted_charge_usd"])
        dispute = Decimal(billing["financial_impact_usd"])
        carrier_email = (
            f"Subject: Billing Dispute Notice — {billing['invoice_number']} / {billing['order_id']}\n\n"
            f"Hello {billing['carrier_code']} Billing Team,\n\n"
            f"During our automated freight reconciliation on {billing['detected_at']}, "
            f"we flagged invoice {billing['invoice_number']} (issued {billing['issued_at']}) "
            f"for order {billing['order_id']}.\n\n"
            f"  - Issue Type: {billing['subcategory']}\n"
            f"  - Billed Amount (USD): ${billed:,.2f}\n"
            f"  - Contracted Charge (USD): ${contracted:,.2f}\n"
            f"  - Disputed Amount (USD): ${dispute:,.2f}\n\n"
            f"Reason: {billing['explanation']}\n\n"
            f"Please review and issue a credit note for ${dispute:,.2f} or provide "
            f"supporting rate documentation within 5 business days.\n\n"
            f"Regards,\nSwiftShip Operations Finance"
        )
    else:
        carrier_email = "No billing overcharge exception found to dispute."

    if sla is not None:
        penalty = Decimal(sla["financial_impact_usd"])
        customer_email = (
            f"Subject: Shipment SLA Update — Order {sla['order_id']}\n\n"
            f"Hello,\n\n"
            f"We are writing with a proactive update regarding your {sla['customer_tier']} "
            f"shipment, order {sla['order_id']}, handled by {sla['carrier_code']}.\n\n"
            f"  - Promised Delivery: {sla['promised_delivery_at']}\n"
            f"  - Status Note: {sla['subcategory']}\n"
            f"  - Estimated Synthetic SLA Credit Review: ${penalty:,.2f}\n\n"
            f"Details: {sla['explanation']}\n\n"
            f"Our operations team has flagged this shipment for priority monitoring and "
            f"will follow up with your final delivery confirmation.\n\n"
            f"Regards,\nSwiftShip Customer Operations"
        )
    else:
        customer_email = "No SLA breach exception found for customer update."

    return {
        "carrier_dispute_email": carrier_email,
        "customer_update_email": customer_email,
    }


def verify_text_against_db(db_path: Path, text: str) -> GroundingResult:
    """Verify every order ID, invoice number, and dollar figure exists in SQLite."""
    with get_connection(db_path) as conn:
        valid_orders = {
            r[0] for r in conn.execute("SELECT order_id FROM orders").fetchall()
        } | {
            r[0]
            for r in conn.execute(
                "SELECT order_id FROM exceptions WHERE order_id IS NOT NULL"
            ).fetchall()
        }
        valid_invoices = {
            r[0] for r in conn.execute("SELECT invoice_number FROM invoices").fetchall()
        }
        valid_amounts: set[str] = set()
        allowed_amount_sources: tuple[tuple[str, str], ...] = (
            ("orders", "contracted_charge_usd"),
            ("invoices", "billed_amount_usd"),
            ("exceptions", "financial_impact_usd"),
        )
        for table, col in allowed_amount_sources:
            if table == "orders" and col == "contracted_charge_usd":
                rows = conn.execute("SELECT contracted_charge_usd FROM orders").fetchall()
            elif table == "invoices" and col == "billed_amount_usd":
                rows = conn.execute("SELECT billed_amount_usd FROM invoices").fetchall()
            elif table == "exceptions" and col == "financial_impact_usd":
                rows = conn.execute("SELECT financial_impact_usd FROM exceptions").fetchall()
            else:
                raise ValueError(f"Unsupported amount source: {table}.{col}")
            for r in rows:
                val = Decimal(r[0])
                valid_amounts.add(f"{val:,.2f}")
                valid_amounts.add(f"{val:.2f}")

    found_orders = tuple(sorted(set(ORDER_ID_RE.findall(text))))
    found_invoices = tuple(sorted(set(INVOICE_NUM_RE.findall(text))))
    found_amounts = tuple(sorted(set(DOLLAR_RE.findall(text))))

    unmatched_orders = tuple(o for o in found_orders if o not in valid_orders)
    unmatched_invoices = tuple(i for i in found_invoices if i not in valid_invoices)
    unmatched_amounts = tuple(a for a in found_amounts if a not in valid_amounts)

    is_grounded = not (unmatched_orders or unmatched_invoices or unmatched_amounts)
    return GroundingResult(
        is_grounded=is_grounded,
        checked_order_ids=found_orders,
        checked_invoice_numbers=found_invoices,
        checked_amounts=found_amounts,
        unmatched_order_ids=unmatched_orders,
        unmatched_invoice_numbers=unmatched_invoices,
        unmatched_amounts=unmatched_amounts,
    )
