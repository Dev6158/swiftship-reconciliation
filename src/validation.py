"""Validation rules converting raw payloads to normalized domain models.

Invalid records NEVER crash the pipeline and are NEVER silently discarded:
each validator returns either a normalized object or a descriptive failure
reason used to write a quarantine record with the original JSON payload.
"""

from __future__ import annotations

from decimal import Decimal
from typing import Any, Mapping

from src.config import ReconciliationConfig
from src.models import (
    NormalizedInvoice,
    NormalizedOrder,
    NormalizedTrackingEvent,
)
from src.normalization import (
    compute_deterministic_id,
    normalize_billing_record_type,
    normalize_carrier_code,
    normalize_optional_id,
    normalize_status,
    normalize_tier,
    parse_currency_amount,
    parse_timestamp_utc,
)


def validate_erp_order(
    raw: Mapping[str, Any],
    config: ReconciliationConfig,
) -> tuple[NormalizedOrder | None, str | None]:
    """Validate and normalize a single raw ERP order row."""
    source_record_id = normalize_optional_id(raw.get("source_record_id"))
    order_id = normalize_optional_id(raw.get("order_id"))
    if not order_id:
        return None, "missing_order_id"
    if not source_record_id:
        return None, "missing_source_record_id"

    try:
        carrier_code = normalize_carrier_code(raw.get("carrier_code"))
    except ValueError:
        return None, "missing_carrier_code"

    customer_id = normalize_optional_id(raw.get("customer_id"))
    if not customer_id:
        return None, "missing_customer_id"

    try:
        customer_tier = normalize_tier(raw.get("customer_tier"))
    except ValueError as exc:
        return None, f"invalid_customer_tier: {exc}"

    try:
        order_status = normalize_status(raw.get("order_status"))
    except ValueError as exc:
        return None, f"invalid_order_status: {exc}"

    try:
        promised_delivery_at = parse_timestamp_utc(raw.get("promised_delivery_at"))
    except ValueError as exc:
        return None, f"invalid_promised_delivery_at: {exc}"

    try:
        created_at = parse_timestamp_utc(raw.get("created_at"))
    except ValueError as exc:
        return None, f"invalid_created_at: {exc}"

    try:
        _, _, _, contracted_charge_usd = parse_currency_amount(
            raw.get("contracted_charge"),
            raw.get("currency", "USD"),
            config.fx_rates_to_usd,
        )
    except ValueError as exc:
        return None, f"invalid_contracted_charge: {exc}"

    if contracted_charge_usd < Decimal("0"):
        return None, f"negative_contracted_charge: {contracted_charge_usd}"

    origin = str(raw.get("origin") or "").strip()
    destination = str(raw.get("destination") or "").strip()
    if not origin or not destination:
        return None, "missing_origin_or_destination"

    return (
        NormalizedOrder(
            order_id=order_id,
            source_record_id=source_record_id,
            customer_id=customer_id,
            customer_tier=customer_tier,
            carrier_code=carrier_code,
            origin=origin,
            destination=destination,
            order_status=order_status,
            promised_delivery_at=promised_delivery_at,
            contracted_charge_usd=contracted_charge_usd,
            created_at=created_at,
        ),
        None,
    )


def validate_tracking_event(
    raw: Mapping[str, Any],
) -> tuple[NormalizedTrackingEvent | None, str | None]:
    """Validate and normalize a single raw carrier tracking webhook.

    Carrier code is NOT validated or stored here; ERP is the single source of
    truth for carrier attribution.
    """
    event_id = normalize_optional_id(raw.get("event_id"))
    if not event_id:
        return None, "missing_event_id"

    source_record_id = normalize_optional_id(raw.get("source_record_id")) or event_id
    order_id = normalize_optional_id(raw.get("order_id"))

    try:
        event_status = normalize_status(raw.get("event_status"))
    except ValueError as exc:
        return None, f"invalid_event_status: {exc}"

    try:
        event_timestamp = parse_timestamp_utc(raw.get("event_timestamp"))
    except ValueError as exc:
        return None, f"invalid_event_timestamp: {exc}"

    try:
        ingested_at = parse_timestamp_utc(raw.get("ingested_at"))
    except ValueError as exc:
        return None, f"invalid_ingested_at: {exc}"

    location = str(raw.get("location") or "").strip() or "UNKNOWN"

    return (
        NormalizedTrackingEvent(
            event_id=event_id,
            source_record_id=source_record_id,
            order_id=order_id,
            event_status=event_status,
            event_timestamp=event_timestamp,
            location=location,
            ingested_at=ingested_at,
            is_out_of_order=False,
        ),
        None,
    )


def validate_invoice(
    raw: Mapping[str, Any],
    config: ReconciliationConfig,
) -> tuple[NormalizedInvoice | None, str | None]:
    """Validate and normalize a single raw billing ledger record.

    Supports both ``CARRIER_CHARGE`` and ``CUSTOMER_REFUND_CLAIM``.
    """
    source_record_id = normalize_optional_id(raw.get("source_record_id"))
    if not source_record_id:
        return None, "missing_source_record_id"

    invoice_number = normalize_optional_id(raw.get("invoice_number"))
    if not invoice_number:
        return None, "missing_invoice_number"

    order_id = normalize_optional_id(raw.get("order_id"))

    try:
        record_type = normalize_billing_record_type(raw.get("record_type"))
    except ValueError as exc:
        return None, f"invalid_record_type: {exc}"

    try:
        raw_text, currency, fx_rate, amount_usd = parse_currency_amount(
            raw.get("billed_amount"),
            raw.get("currency"),
            config.fx_rates_to_usd,
        )
    except ValueError as exc:
        return None, f"invalid_billed_amount: {exc}"

    if amount_usd <= Decimal("0"):
        return None, f"non_positive_billed_amount: {amount_usd}"

    try:
        issued_at = parse_timestamp_utc(raw.get("issued_at"))
    except ValueError as exc:
        return None, f"invalid_issued_at: {exc}"

    invoice_status = str(raw.get("invoice_status") or "OPEN").strip().upper()
    invoice_id = normalize_optional_id(raw.get("invoice_id")) or compute_deterministic_id(
        "INV", source_record_id, invoice_number, record_type.value
    )

    return (
        NormalizedInvoice(
            invoice_id=invoice_id,
            source_record_id=source_record_id,
            order_id=order_id,
            invoice_number=invoice_number,
            record_type=record_type,
            billed_amount_raw=raw_text,
            currency=currency,
            fx_rate_to_usd=fx_rate,
            billed_amount_usd=amount_usd,
            issued_at=issued_at,
            invoice_status=invoice_status,
        ),
        None,
    )
