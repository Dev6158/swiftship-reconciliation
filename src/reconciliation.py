"""Reconciliation engine raising all 4 mandatory exception categories.

Every exception is deterministic, idempotent, explainable, and traceable to
its source record IDs. Carrier attribution is NEVER stored on tracking or
billing rows — it is derived exclusively from ``orders.carrier_code``.
"""

from __future__ import annotations

import json
import math
import sqlite3
from collections import defaultdict
from datetime import timedelta, timezone
from decimal import Decimal
from typing import Any

from src.config import ReconciliationConfig
from src.db import get_connection
from src.models import (
    ACTIVE_TRANSIT_STATUSES,
    BillingRecordType,
    ExceptionCategory,
    ReconciliationException,
    Severity,
    ShipmentStatus,
)
from src.normalization import (
    canonical_json,
    compute_deterministic_id,
    iso_to_datetime,
    round_usd,
)


def _compute_sla_penalty(
    contracted_charge_usd: Decimal,
    hours_late: Decimal,
    tier: str,
    config: ReconciliationConfig,
) -> tuple[Decimal, Decimal]:
    """Return ``(penalty_pct, penalty_usd)`` using synthetic tier schedule."""
    rule = config.sla_penalty_schedule[tier]
    days_late = max(1, math.ceil(float(hours_late) / 24.0))
    raw_pct = rule.base_pct + (rule.per_24h_pct * Decimal(days_late))
    penalty_pct = min(raw_pct, rule.cap_pct)
    penalty_usd = round_usd(contracted_charge_usd * penalty_pct)
    return penalty_pct, penalty_usd


def _load_quarantined_order_reasons(conn: sqlite3.Connection) -> dict[str, str]:
    """Map quarantined ERP order_ids to their failure reasons for traceability."""
    reasons: dict[str, str] = {}
    rows = conn.execute(
        "SELECT source_record_id, raw_payload, failure_reason FROM quarantine WHERE source_table = 'erp_orders'"
    ).fetchall()
    for row in rows:
        try:
            payload = json.loads(row["raw_payload"])
        except json.JSONDecodeError:
            continue
        oid = str(payload.get("order_id") or "").strip().upper()
        if oid and oid not in reasons:
            reasons[oid] = f"{row['failure_reason']} (source={row['source_record_id']})"
    return reasons


def _make_exception(
    *,
    run_id: str,
    category: ExceptionCategory,
    subcategory: str,
    severity: Severity,
    order_id: str | None,
    invoice_id: str | None,
    source_record_ids: list[str],
    financial_impact_usd: Decimal,
    rule_id: str,
    explanation: str,
    detected_at: str,
    metadata: dict[str, str] | None = None,
) -> ReconciliationException:
    sorted_srcs = tuple(sorted(set(source_record_ids)))
    exc_id = compute_deterministic_id(
        "EXC",
        category.value,
        subcategory,
        order_id or "",
        invoice_id or "",
        ",".join(sorted_srcs),
    )
    return ReconciliationException(
        exception_id=exc_id,
        run_id=run_id,
        category=category,
        subcategory=subcategory,
        severity=severity,
        order_id=order_id,
        invoice_id=invoice_id,
        source_record_ids=sorted_srcs,
        financial_impact_usd=round_usd(financial_impact_usd),
        rule_id=rule_id,
        explanation=explanation,
        detected_at=detected_at,
        metadata=metadata or {},
    )


def run_reconciliation(
    config: ReconciliationConfig,
    run_id: str | None = None,
) -> list[ReconciliationException]:
    """Evaluate all 4 mandatory rules against normalized SQLite tables."""
    as_of = config.as_of.astimezone(timezone.utc)
    detected_at = as_of.strftime("%Y-%m-%dT%H:%M:%SZ")
    exceptions: list[ReconciliationException] = []

    with get_connection(config.db_path) as conn:
        if run_id is None:
            latest_run = conn.execute(
                "SELECT run_id FROM ingestion_runs ORDER BY rowid DESC LIMIT 1"
            ).fetchone()
            if latest_run is None:
                raise RuntimeError("No ingestion run found. Run ingestion first.")
            run_id = latest_run["run_id"]

        orders_rows = conn.execute("SELECT * FROM orders ORDER BY order_id").fetchall()
        orders_by_id: dict[str, sqlite3.Row] = {r["order_id"]: r for r in orders_rows}

        events_rows = conn.execute(
            "SELECT * FROM tracking_events ORDER BY event_timestamp ASC, event_id ASC"
        ).fetchall()
        events_by_order: dict[str, list[sqlite3.Row]] = defaultdict(list)
        for ev in events_rows:
            events_by_order[ev["order_id"] or ""].append(ev)

        invoices_rows = conn.execute(
            "SELECT * FROM invoices ORDER BY issued_at ASC, invoice_id ASC"
        ).fetchall()

        quarantined_orders = _load_quarantined_order_reasons(conn)

        # ------------------------------------------------------------------
        # 1. SLA BREACH & STALLED SHIPMENT & STATUS CONFLICTS (per order)
        # ------------------------------------------------------------------
        for order_id, order in orders_by_id.items():
            order_events = events_by_order.get(order_id, [])
            order_status = order["order_status"]
            tier = order["customer_tier"]
            carrier = order["carrier_code"]
            promised_dt = iso_to_datetime(order["promised_delivery_at"])
            contracted_usd = Decimal(order["contracted_charge_usd"])

            delivered_events = [
                e for e in order_events if e["event_status"] == ShipmentStatus.DELIVERED.value
            ]
            picked_events = [
                e for e in order_events if e["event_status"] == ShipmentStatus.PICKED_UP.value
            ]

            # Contradictory status: ERP Cancelled, tracking shows movement/delivery
            if order_status == ShipmentStatus.CANCELLED.value and order_events:
                src_ids = [order["source_record_id"]] + [e["source_record_id"] for e in order_events]
                statuses = sorted({e["event_status"] for e in order_events})
                exceptions.append(
                    _make_exception(
                        run_id=run_id,
                        category=ExceptionCategory.ORPHAN_OR_CONFLICT,
                        subcategory="CANCELLED_WITH_TRACKING",
                        severity=Severity.HIGH,
                        order_id=order_id,
                        invoice_id=None,
                        source_record_ids=src_ids,
                        financial_impact_usd=Decimal("0.00"),
                        rule_id="RULE_CONFLICT_001",
                        explanation=(
                            f"Order {order_id} ({carrier}, {tier}) is marked Cancelled in ERP "
                            f"({order['source_record_id']}) but tracking shows {statuses}."
                        ),
                        detected_at=detected_at,
                        metadata={"carrier_code": carrier, "customer_tier": tier},
                    )
                )

            # Contradictory status: ERP Created, tracking shows Delivered
            if order_status == ShipmentStatus.CREATED.value and delivered_events:
                del_ev = delivered_events[-1]
                exceptions.append(
                    _make_exception(
                        run_id=run_id,
                        category=ExceptionCategory.ORPHAN_OR_CONFLICT,
                        subcategory="ERP_CREATED_BUT_DELIVERED",
                        severity=Severity.MEDIUM,
                        order_id=order_id,
                        invoice_id=None,
                        source_record_ids=[order["source_record_id"], del_ev["source_record_id"]],
                        financial_impact_usd=Decimal("0.00"),
                        rule_id="RULE_CONFLICT_002",
                        explanation=(
                            f"Order {order_id} ({carrier}, {tier}) is still Created in ERP "
                            f"({order['source_record_id']}) but tracking reports Delivered at "
                            f"{del_ev['event_timestamp']} ({del_ev['source_record_id']})."
                        ),
                        detected_at=detected_at,
                        metadata={"carrier_code": carrier, "customer_tier": tier},
                    )
                )

            # Contradictory timestamps: Delivered precedes PickedUp
            if delivered_events and picked_events:
                first_pick = iso_to_datetime(picked_events[0]["event_timestamp"])
                first_del = iso_to_datetime(delivered_events[0]["event_timestamp"])
                if first_del < first_pick:
                    exceptions.append(
                        _make_exception(
                            run_id=run_id,
                            category=ExceptionCategory.ORPHAN_OR_CONFLICT,
                            subcategory="DELIVERED_BEFORE_PICKUP",
                            severity=Severity.HIGH,
                            order_id=order_id,
                            invoice_id=None,
                            source_record_ids=[
                                order["source_record_id"],
                                picked_events[0]["source_record_id"],
                                delivered_events[0]["source_record_id"],
                            ],
                            financial_impact_usd=Decimal("0.00"),
                            rule_id="RULE_CONFLICT_003",
                            explanation=(
                                f"Order {order_id} ({carrier}) shows Delivered at "
                                f"{delivered_events[0]['event_timestamp']} before PickedUp at "
                                f"{picked_events[0]['event_timestamp']}."
                            ),
                            detected_at=detected_at,
                            metadata={"carrier_code": carrier, "customer_tier": tier},
                        )
                    )

            # SLA Breach (skip Cancelled orders)
            if order_status != ShipmentStatus.CANCELLED.value:
                if delivered_events:
                    # Earliest authoritative delivery event
                    del_ev = delivered_events[0]
                    actual_dt = iso_to_datetime(del_ev["event_timestamp"])
                    if actual_dt > promised_dt:
                        hours_late = Decimal(str(round((actual_dt - promised_dt).total_seconds() / 3600, 2)))
                        pct, penalty_usd = _compute_sla_penalty(contracted_usd, hours_late, tier, config)
                        severity = Severity.HIGH if tier == "Enterprise" else Severity.MEDIUM
                        exceptions.append(
                            _make_exception(
                                run_id=run_id,
                                category=ExceptionCategory.SLA_BREACH,
                                subcategory=f"DELIVERED_LATE_{tier.upper()}",
                                severity=severity,
                                order_id=order_id,
                                invoice_id=None,
                                source_record_ids=[order["source_record_id"], del_ev["source_record_id"]],
                                financial_impact_usd=penalty_usd,
                                rule_id="RULE_SLA_001",
                                explanation=(
                                    f"Order {order_id} ({tier}, {carrier}) was delivered at "
                                    f"{del_ev['event_timestamp']}, {hours_late}h after promised "
                                    f"{order['promised_delivery_at']}. Synthetic {tier} SLA penalty "
                                    f"({pct * 100:.0f}% of ${contracted_usd:.2f}) = ${penalty_usd:.2f}."
                                ),
                                detected_at=detected_at,
                                metadata={
                                    "carrier_code": carrier,
                                    "customer_tier": tier,
                                    "promised_delivery_at": order["promised_delivery_at"],
                                    "actual_delivery_at": del_ev["event_timestamp"],
                                    "hours_late": str(hours_late),
                                    "penalty_pct": str(pct),
                                    "contracted_charge_usd": f"{contracted_usd:.2f}",
                                },
                            )
                        )
                elif as_of > promised_dt:
                    hours_late = Decimal(str(round((as_of - promised_dt).total_seconds() / 3600, 2)))
                    pct, penalty_usd = _compute_sla_penalty(contracted_usd, hours_late, tier, config)
                    latest_src = [order["source_record_id"]]
                    if order_events:
                        latest_src.append(order_events[-1]["source_record_id"])
                    exceptions.append(
                        _make_exception(
                            run_id=run_id,
                            category=ExceptionCategory.SLA_BREACH,
                            subcategory=f"UNDELIVERED_PAST_DEADLINE_{tier.upper()}",
                            severity=Severity.HIGH,
                            order_id=order_id,
                            invoice_id=None,
                            source_record_ids=latest_src,
                            financial_impact_usd=penalty_usd,
                            rule_id="RULE_SLA_002",
                            explanation=(
                                f"Order {order_id} ({tier}, {carrier}) is undelivered as of "
                                f"{detected_at}, {hours_late}h past promised {order['promised_delivery_at']}. "
                                f"Synthetic {tier} SLA penalty ({pct * 100:.0f}% of ${contracted_usd:.2f}) "
                                f"= ${penalty_usd:.2f}."
                            ),
                            detected_at=detected_at,
                            metadata={
                                "carrier_code": carrier,
                                "customer_tier": tier,
                                "promised_delivery_at": order["promised_delivery_at"],
                                "hours_late": str(hours_late),
                                "penalty_pct": str(pct),
                                "contracted_charge_usd": f"{contracted_usd:.2f}",
                            },
                        )
                    )

            # Stalled Shipment (> stalled_threshold_hours since latest event while in transit)
            if order_events and order_status != ShipmentStatus.CANCELLED.value:
                latest_ev = order_events[-1]  # ordered by event_timestamp ASC
                if latest_ev["event_status"] in ACTIVE_TRANSIT_STATUSES:
                    latest_dt = iso_to_datetime(latest_ev["event_timestamp"])
                    stale_delta = as_of - latest_dt
                    if stale_delta > timedelta(hours=config.stalled_threshold_hours):
                        stale_hours = Decimal(str(round(stale_delta.total_seconds() / 3600, 1)))
                        exceptions.append(
                            _make_exception(
                                run_id=run_id,
                                category=ExceptionCategory.STALLED_SHIPMENT,
                                subcategory="NO_UPDATE_OVER_48H",
                                severity=Severity.MEDIUM if tier == "Standard" else Severity.HIGH,
                                order_id=order_id,
                                invoice_id=None,
                                source_record_ids=[order["source_record_id"], latest_ev["source_record_id"]],
                                financial_impact_usd=Decimal("0.00"),
                                rule_id="RULE_STALL_001",
                                explanation=(
                                    f"Order {order_id} ({carrier}, {tier}) has had no tracking update "
                                    f"for {stale_hours}h (threshold: {config.stalled_threshold_hours}h). "
                                    f"Last event: {latest_ev['event_status']} at {latest_ev['location']} "
                                    f"on {latest_ev['event_timestamp']} ({latest_ev['source_record_id']})."
                                ),
                                detected_at=detected_at,
                                metadata={
                                    "carrier_code": carrier,
                                    "customer_tier": tier,
                                    "stale_hours": str(stale_hours),
                                    "last_event_timestamp": latest_ev["event_timestamp"],
                                },
                            )
                        )

        # ------------------------------------------------------------------
        # 2. ORPHAN TRACKING EVENTS
        # ------------------------------------------------------------------
        for ev in events_rows:
            ev_oid = ev["order_id"]
            if ev_oid and ev_oid in orders_by_id:
                continue
            q_note = ""
            if ev_oid and ev_oid in quarantined_orders:
                q_note = f" ERP order {ev_oid} is quarantined: {quarantined_orders[ev_oid]}."
            exceptions.append(
                _make_exception(
                    run_id=run_id,
                    category=ExceptionCategory.ORPHAN_OR_CONFLICT,
                    subcategory="ORPHAN_TRACKING_EVENT",
                    severity=Severity.LOW,
                    order_id=ev_oid,
                    invoice_id=None,
                    source_record_ids=[ev["source_record_id"]],
                    financial_impact_usd=Decimal("0.00"),
                    rule_id="RULE_ORPHAN_001",
                    explanation=(
                        f"Tracking event {ev['event_id']} ({ev['source_record_id']}) references "
                        f"order_id={ev_oid or 'NULL'}, which is not in normalized ERP orders.{q_note}"
                    ),
                    detected_at=detected_at,
                    metadata={"carrier_code": "UNKNOWN", "customer_tier": "UNKNOWN"},
                )
            )

        # ------------------------------------------------------------------
        # 3. BILLING OVERCHARGES, DUPLICATES, CANCELLED, ORPHANS
        # ------------------------------------------------------------------
        seen_charge_signatures: dict[tuple[str, str, str], sqlite3.Row] = {}
        seen_invoice_numbers: dict[str, sqlite3.Row] = {}

        for inv in invoices_rows:
            inv_id = inv["invoice_id"]
            inv_num = inv["invoice_number"]
            inv_oid = inv["order_id"]
            rec_type = inv["record_type"]
            billed_usd = Decimal(inv["billed_amount_usd"])

            # Orphan invoice (no valid ERP order)
            if not inv_oid or inv_oid not in orders_by_id:
                q_note = ""
                if inv_oid and inv_oid in quarantined_orders:
                    q_note = f" ERP order {inv_oid} is quarantined: {quarantined_orders[inv_oid]}."
                exceptions.append(
                    _make_exception(
                        run_id=run_id,
                        category=ExceptionCategory.ORPHAN_OR_CONFLICT,
                        subcategory="ORPHAN_INVOICE",
                        severity=Severity.HIGH,
                        order_id=inv_oid,
                        invoice_id=inv_id,
                        source_record_ids=[inv["source_record_id"]],
                        financial_impact_usd=billed_usd,
                        rule_id="RULE_ORPHAN_002",
                        explanation=(
                            f"Billing record {inv_num} ({inv['source_record_id']}, {rec_type}) "
                            f"for ${billed_usd:.2f} references order_id={inv_oid or 'NULL'}, "
                            f"which is not in normalized ERP orders.{q_note}"
                        ),
                        detected_at=detected_at,
                        metadata={
                            "carrier_code": "UNKNOWN",
                            "customer_tier": "UNKNOWN",
                            "record_type": rec_type,
                            "billed_amount_usd": f"{billed_usd:.2f}",
                        },
                    )
                )
                continue

            order = orders_by_id[inv_oid]
            carrier = order["carrier_code"]
            tier = order["customer_tier"]
            contracted_usd = Decimal(order["contracted_charge_usd"])

            # Customer refund claims are tracked as separate financial bucket, NOT carrier overcharges
            if rec_type == BillingRecordType.CUSTOMER_REFUND_CLAIM.value:
                continue

            # Cancelled shipment billed by carrier
            if order["order_status"] == ShipmentStatus.CANCELLED.value:
                exceptions.append(
                    _make_exception(
                        run_id=run_id,
                        category=ExceptionCategory.BILLING_OVERCHARGE,
                        subcategory="CANCELLED_SHIPMENT_BILLED",
                        severity=Severity.HIGH,
                        order_id=inv_oid,
                        invoice_id=inv_id,
                        source_record_ids=[order["source_record_id"], inv["source_record_id"]],
                        financial_impact_usd=billed_usd,
                        rule_id="RULE_BILL_002",
                        explanation=(
                            f"Invoice {inv_num} ({inv['source_record_id']}) billed ${billed_usd:.2f} "
                            f"({inv['billed_amount_raw']} @ {inv['fx_rate_to_usd']} FX) against "
                            f"CANCELLED order {inv_oid} ({carrier}, {tier})."
                        ),
                        detected_at=detected_at,
                        metadata={
                            "carrier_code": carrier,
                            "customer_tier": tier,
                            "billed_amount_usd": f"{billed_usd:.2f}",
                            "contracted_charge_usd": f"{contracted_usd:.2f}",
                        },
                    )
                )

            # Duplicate invoice detection (by invoice_number OR same order+type+USD amount)
            dup_key = (inv_oid, rec_type, f"{billed_usd:.2f}")
            prior_dup = seen_invoice_numbers.get(inv_num) or seen_charge_signatures.get(dup_key)
            if prior_dup is not None:
                exceptions.append(
                    _make_exception(
                        run_id=run_id,
                        category=ExceptionCategory.BILLING_OVERCHARGE,
                        subcategory="DUPLICATE_INVOICE",
                        severity=Severity.HIGH,
                        order_id=inv_oid,
                        invoice_id=inv_id,
                        source_record_ids=[
                            order["source_record_id"],
                            prior_dup["source_record_id"],
                            inv["source_record_id"],
                        ],
                        financial_impact_usd=billed_usd,
                        rule_id="RULE_BILL_003",
                        explanation=(
                            f"Duplicate carrier invoice {inv_num} ({inv['source_record_id']}) for "
                            f"${billed_usd:.2f} on order {inv_oid} ({carrier}); matches earlier "
                            f"invoice {prior_dup['invoice_number']} ({prior_dup['source_record_id']})."
                        ),
                        detected_at=detected_at,
                        metadata={
                            "carrier_code": carrier,
                            "customer_tier": tier,
                            "billed_amount_usd": f"{billed_usd:.2f}",
                            "contracted_charge_usd": f"{contracted_usd:.2f}",
                        },
                    )
                )
            else:
                seen_invoice_numbers[inv_num] = inv
                seen_charge_signatures[dup_key] = inv

            # Rate overcharge above configurable tolerance (skip cancelled, handled above)
            if order["order_status"] != ShipmentStatus.CANCELLED.value:
                threshold_usd = round_usd(
                    contracted_usd * (Decimal("1") + config.overcharge_tolerance_pct)
                )
                if billed_usd > threshold_usd:
                    overcharge_usd = round_usd(billed_usd - contracted_usd)
                    exceptions.append(
                        _make_exception(
                            run_id=run_id,
                            category=ExceptionCategory.BILLING_OVERCHARGE,
                            subcategory="RATE_OVERCHARGE",
                            severity=Severity.HIGH if overcharge_usd >= Decimal("150.00") else Severity.MEDIUM,
                            order_id=inv_oid,
                            invoice_id=inv_id,
                            source_record_ids=[order["source_record_id"], inv["source_record_id"]],
                            financial_impact_usd=overcharge_usd,
                            rule_id="RULE_BILL_001",
                            explanation=(
                                f"Invoice {inv_num} ({inv['source_record_id']}) billed ${billed_usd:.2f} "
                                f"({inv['billed_amount_raw']} -> USD @ {inv['fx_rate_to_usd']}) for "
                                f"order {inv_oid} ({carrier}, {tier}), exceeding contracted "
                                f"${contracted_usd:.2f} by ${overcharge_usd:.2f} "
                                f"(above {config.overcharge_tolerance_pct * 100:.0f}% tolerance of "
                                f"${threshold_usd:.2f})."
                            ),
                            detected_at=detected_at,
                            metadata={
                                "carrier_code": carrier,
                                "customer_tier": tier,
                                "billed_amount_usd": f"{billed_usd:.2f}",
                                "contracted_charge_usd": f"{contracted_usd:.2f}",
                                "overcharge_usd": f"{overcharge_usd:.2f}",
                            },
                        )
                    )

        # Persist idempotently; tag origin so simulation resets only remove simulated exceptions.
        sim_order_ids = {
            r["order_id"] for r in orders_rows if "data_origin" in r.keys() and r["data_origin"] == "SIMULATED"
        }
        sim_invoice_ids = {
            r["invoice_id"] for r in invoices_rows if "data_origin" in r.keys() and r["data_origin"] == "SIMULATED"
        }
        for exc in exceptions:
            is_sim = (
                (exc.order_id is not None and exc.order_id in sim_order_ids)
                or (exc.order_id is not None and exc.order_id.startswith("ORD-SIM-"))
                or (exc.invoice_id is not None and exc.invoice_id in sim_invoice_ids)
                or any(src.startswith(("SIM-", "ERP-SIM-", "TRK-SIM-", "BIL-SIM-")) for src in exc.source_record_ids)
            )
            exc_origin = "SIMULATED" if is_sim else "SEED"
            conn.execute(
                """
                INSERT OR IGNORE INTO exceptions (
                    exception_id, run_id, category, subcategory, severity,
                    order_id, invoice_id, source_record_ids, financial_impact_usd,
                    rule_id, explanation, metadata_json, detected_at, data_origin
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    exc.exception_id,
                    exc.run_id,
                    exc.category.value,
                    exc.subcategory,
                    exc.severity.value,
                    exc.order_id,
                    exc.invoice_id,
                    json.dumps(list(exc.source_record_ids)),
                    f"{exc.financial_impact_usd:.2f}",
                    exc.rule_id,
                    exc.explanation,
                    canonical_json(exc.metadata),
                    exc.detected_at,
                    exc_origin,
                ),
            )

    return exceptions
