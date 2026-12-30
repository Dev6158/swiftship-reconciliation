"""Normalization utilities for dates, currencies, statuses, and IDs.

Every monetary calculation uses ``decimal.Decimal`` with explicit
``ROUND_HALF_UP`` quantization to 2 decimal places for USD amounts.
"""

from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from typing import Any, Mapping

from src.models import BillingRecordType, CustomerTier, ShipmentStatus


TWO_PLACES = Decimal("0.01")

CURRENCY_SYMBOL_MAP: dict[str, str] = {
    "$": "USD",
    "US$": "USD",
    "USD": "USD",
    "€": "EUR",
    "EUR": "EUR",
    "£": "GBP",
    "GBP": "GBP",
    "₹": "INR",
    "RS": "INR",
    "INR": "INR",
    "CA$": "CAD",
    "CAD": "CAD",
}

DATE_FORMATS: tuple[str, ...] = (
    "%Y-%m-%dT%H:%M:%SZ",
    "%Y-%m-%dT%H:%M:%S%z",
    "%Y-%m-%d %H:%M:%S",
    "%Y-%m-%d %H:%M",
    "%Y-%m-%d",
    "%d/%m/%Y %H:%M:%S",
    "%d/%m/%Y %H:%M",
    "%d/%m/%Y",
    "%m-%d-%Y %H:%M",
    "%m-%d-%Y",
    "%d-%b-%Y %H:%M",
)

STATUS_MAP: dict[str, ShipmentStatus] = {
    "created": ShipmentStatus.CREATED,
    "order_created": ShipmentStatus.CREATED,
    "pickedup": ShipmentStatus.PICKED_UP,
    "picked_up": ShipmentStatus.PICKED_UP,
    "picked up": ShipmentStatus.PICKED_UP,
    "intransit": ShipmentStatus.IN_TRANSIT,
    "in_transit": ShipmentStatus.IN_TRANSIT,
    "in transit": ShipmentStatus.IN_TRANSIT,
    "delayed": ShipmentStatus.DELAYED,
    "outfordelivery": ShipmentStatus.OUT_FOR_DELIVERY,
    "out_for_delivery": ShipmentStatus.OUT_FOR_DELIVERY,
    "out for delivery": ShipmentStatus.OUT_FOR_DELIVERY,
    "delivered": ShipmentStatus.DELIVERED,
    "cancelled": ShipmentStatus.CANCELLED,
    "canceled": ShipmentStatus.CANCELLED,
}

TIER_MAP: dict[str, CustomerTier] = {
    "enterprise": CustomerTier.ENTERPRISE,
    "ent": CustomerTier.ENTERPRISE,
    "standard": CustomerTier.STANDARD,
    "std": CustomerTier.STANDARD,
}

BILLING_TYPE_MAP: dict[str, BillingRecordType] = {
    "carrier_charge": BillingRecordType.CARRIER_CHARGE,
    "charge": BillingRecordType.CARRIER_CHARGE,
    "invoice": BillingRecordType.CARRIER_CHARGE,
    "customer_refund_claim": BillingRecordType.CUSTOMER_REFUND_CLAIM,
    "refund_claim": BillingRecordType.CUSTOMER_REFUND_CLAIM,
    "refund": BillingRecordType.CUSTOMER_REFUND_CLAIM,
}

AMOUNT_PATTERN = re.compile(
    r"^\s*(?P<prefix>US\$|CA\$|RS\.?|[A-Z]{3}|[$€£₹])?\s*"
    r"(?P<number>-?\d{1,3}(?:,\d{3})*(?:\.\d+)?|-?\d+(?:\.\d+)?)\s*"
    r"(?P<suffix>[A-Z]{3})?\s*$",
    re.IGNORECASE,
)


def round_usd(value: Decimal) -> Decimal:
    """Quantize a Decimal amount to exact USD cents using ROUND_HALF_UP."""
    return value.quantize(TWO_PLACES, rounding=ROUND_HALF_UP)


def canonical_json(payload: Mapping[str, Any]) -> str:
    """Serialize a dict deterministically for hashing and audit logs."""
    return json.dumps(payload, sort_keys=True, separators=(",", ":"), default=str)


def compute_idempotency_key(source_table: str, payload: Mapping[str, Any]) -> str:
    """Compute a deterministic SHA-256 idempotency key for a raw record."""
    digest = hashlib.sha256(
        f"{source_table}|{canonical_json(payload)}".encode("utf-8")
    ).hexdigest()
    return digest


def compute_deterministic_id(prefix: str, *parts: str | None) -> str:
    """Compute a stable short hash ID from logical identity fields."""
    joined = "|".join("" if p is None else str(p) for p in parts)
    digest = hashlib.sha256(joined.encode("utf-8")).hexdigest()[:16]
    return f"{prefix}_{digest}"


def parse_timestamp_utc(value: Any) -> str:
    """Parse mixed date/timestamp formats into canonical UTC ISO-8601 string."""
    if value is None:
        raise ValueError("Missing timestamp value.")

    if isinstance(value, (int, float)) and not isinstance(value, bool):
        dt = datetime.fromtimestamp(float(value), tz=timezone.utc)
        return dt.strftime("%Y-%m-%dT%H:%M:%SZ")

    raw = str(value).strip()
    if not raw:
        raise ValueError("Blank timestamp value.")

    # Handle stringified Unix epoch timestamps
    if re.fullmatch(r"\d{10}(?:\.\d+)?", raw):
        dt = datetime.fromtimestamp(float(raw), tz=timezone.utc)
        return dt.strftime("%Y-%m-%dT%H:%M:%SZ")

    # Try Python ISO parser first (supports fractional seconds & offsets)
    iso_candidate = raw[:-1] + "+00:00" if raw.endswith("Z") else raw
    try:
        dt = datetime.fromisoformat(iso_candidate)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        else:
            dt = dt.astimezone(timezone.utc)
        return dt.strftime("%Y-%m-%dT%H:%M:%SZ")
    except ValueError:
        pass

    for fmt in DATE_FORMATS:
        try:
            dt = datetime.strptime(raw, fmt)
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
            else:
                dt = dt.astimezone(timezone.utc)
            return dt.strftime("%Y-%m-%dT%H:%M:%SZ")
        except ValueError:
            continue

    raise ValueError(f"Unparseable timestamp format: '{raw}'")


def iso_to_datetime(iso_str: str) -> datetime:
    """Convert canonical UTC ISO-8601 string to timezone-aware datetime."""
    candidate = iso_str[:-1] + "+00:00" if iso_str.endswith("Z") else iso_str
    dt = datetime.fromisoformat(candidate)
    return dt.replace(tzinfo=timezone.utc) if dt.tzinfo is None else dt.astimezone(timezone.utc)


def parse_currency_amount(
    raw_amount: Any,
    explicit_currency: Any | None,
    fx_rates_to_usd: Mapping[str, Decimal],
) -> tuple[str, str, Decimal, Decimal]:
    """Parse mixed currency amount strings and convert to USD via Decimal.

    Returns ``(billed_amount_raw, currency_code, fx_rate_to_usd, amount_usd)``.
    """
    if raw_amount is None or str(raw_amount).strip() == "":
        raise ValueError("Missing monetary amount.")

    raw_text = str(raw_amount).strip()
    match = AMOUNT_PATTERN.match(raw_text)
    if not match:
        raise ValueError(f"Unparseable monetary amount: '{raw_text}'")

    number_str = match.group("number").replace(",", "")
    try:
        amount_decimal = Decimal(number_str)
    except InvalidOperation as exc:
        raise ValueError(f"Invalid decimal number: '{number_str}'") from exc

    token_prefix = match.group("prefix")
    token_suffix = match.group("suffix")

    currency_token: str | None = None
    if explicit_currency is not None and str(explicit_currency).strip():
        currency_token = str(explicit_currency).strip().upper().rstrip(".")
    elif token_prefix:
        currency_token = token_prefix.strip().upper().rstrip(".")
    elif token_suffix:
        currency_token = token_suffix.strip().upper().rstrip(".")
    else:
        raise ValueError(f"Missing currency for amount: '{raw_text}'")

    normalized_currency = CURRENCY_SYMBOL_MAP.get(currency_token, currency_token)
    if normalized_currency not in fx_rates_to_usd:
        raise ValueError(f"Unsupported currency code: '{normalized_currency}'")

    fx_rate = fx_rates_to_usd[normalized_currency]
    amount_usd = round_usd(amount_decimal * fx_rate)
    return raw_text, normalized_currency, fx_rate, amount_usd


def normalize_status(raw_status: Any) -> ShipmentStatus:
    """Normalize raw shipment status string to ``ShipmentStatus``."""
    if raw_status is None or str(raw_status).strip() == "":
        raise ValueError("Missing shipment status.")
    key = str(raw_status).strip().lower()
    if key not in STATUS_MAP:
        raise ValueError(f"Unknown shipment status: '{raw_status}'")
    return STATUS_MAP[key]


def normalize_tier(raw_tier: Any) -> CustomerTier:
    """Normalize raw customer tier string to ``CustomerTier``."""
    if raw_tier is None or str(raw_tier).strip() == "":
        raise ValueError("Missing customer tier.")
    key = str(raw_tier).strip().lower()
    if key not in TIER_MAP:
        raise ValueError(f"Unknown customer tier: '{raw_tier}'")
    return TIER_MAP[key]


def normalize_billing_record_type(raw_type: Any) -> BillingRecordType:
    """Normalize billing record type (carrier charge vs customer refund claim)."""
    if raw_type is None or str(raw_type).strip() == "":
        return BillingRecordType.CARRIER_CHARGE
    key = str(raw_type).strip().lower()
    if key not in BILLING_TYPE_MAP:
        raise ValueError(f"Unknown billing record_type: '{raw_type}'")
    return BILLING_TYPE_MAP[key]


def normalize_optional_id(value: Any) -> str | None:
    """Normalize an ID string, returning None if blank."""
    if value is None:
        return None
    cleaned = str(value).strip().upper()
    return cleaned if cleaned else None


def normalize_carrier_code(value: Any) -> str:
    """Normalize ERP carrier code; raises ValueError if missing or blank."""
    if value is None or str(value).strip() == "":
        raise ValueError("missing_carrier_code")
    return str(value).strip().upper()
