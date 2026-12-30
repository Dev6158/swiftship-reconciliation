"""Tests for date, currency, status, and Decimal normalization."""

from __future__ import annotations

from decimal import Decimal

import pytest

from src.config import DEFAULT_FX_RATES_TO_USD
from src.models import BillingRecordType, ShipmentStatus
from src.normalization import (
    normalize_billing_record_type,
    normalize_status,
    parse_currency_amount,
    parse_timestamp_utc,
)


@pytest.mark.parametrize(
    "raw_value,expected",
    [
        ("2026-12-20T10:30:00Z", "2026-12-20T10:30:00Z"),
        ("20/12/2026 10:30", "2026-12-20T10:30:00Z"),
        ("12-20-2026 10:30", "2026-12-20T10:30:00Z"),
        (1797762600, "2026-12-20T10:30:00Z"),
    ],
)
def test_parse_mixed_timestamps_to_utc(raw_value: object, expected: str) -> None:
    assert parse_timestamp_utc(raw_value) == expected


def test_parse_invalid_timestamp_raises() -> None:
    with pytest.raises(ValueError, match="Unparseable timestamp"):
        parse_timestamp_utc("NOT-A-DATE")


def test_currency_normalization_uses_exact_decimal() -> None:
    raw, curr, rate, usd = parse_currency_amount("EUR 100.00", "EUR", DEFAULT_FX_RATES_TO_USD)
    assert raw == "EUR 100.00"
    assert curr == "EUR"
    assert rate == Decimal("1.0850")
    assert usd == Decimal("108.50")

    _, curr_gbp, _, usd_gbp = parse_currency_amount("£200.00", None, DEFAULT_FX_RATES_TO_USD)
    assert curr_gbp == "GBP"
    assert usd_gbp == Decimal("253.00")

    _, curr_inr, _, usd_inr = parse_currency_amount("₹10,000.00", "INR", DEFAULT_FX_RATES_TO_USD)
    assert curr_inr == "INR"
    assert usd_inr == Decimal("120.00")


def test_unsupported_currency_raises() -> None:
    with pytest.raises(ValueError, match="Unsupported currency"):
        parse_currency_amount("JPY 50000", "JPY", DEFAULT_FX_RATES_TO_USD)


def test_status_and_billing_type_normalization() -> None:
    assert normalize_status("OutForDelivery") == ShipmentStatus.OUT_FOR_DELIVERY
    assert normalize_status("delayed") == ShipmentStatus.DELAYED
    assert normalize_billing_record_type("CUSTOMER_REFUND_CLAIM") == BillingRecordType.CUSTOMER_REFUND_CLAIM
    assert normalize_billing_record_type("") == BillingRecordType.CARRIER_CHARGE
