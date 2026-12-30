"""Domain models and enums for SwiftShip Recon.

Carrier attribution is intentionally stored ONLY on ``NormalizedOrder``
(ERP is the authoritative source of truth). Tracking events and billing
records link via ``order_id`` and derive carrier info through joins.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from enum import Enum


class CustomerTier(str, Enum):
    ENTERPRISE = "Enterprise"
    STANDARD = "Standard"


class ShipmentStatus(str, Enum):
    CREATED = "Created"
    PICKED_UP = "PickedUp"
    IN_TRANSIT = "InTransit"
    DELAYED = "Delayed"
    OUT_FOR_DELIVERY = "OutForDelivery"
    DELIVERED = "Delivered"
    CANCELLED = "Cancelled"


class BillingRecordType(str, Enum):
    CARRIER_CHARGE = "CARRIER_CHARGE"
    CUSTOMER_REFUND_CLAIM = "CUSTOMER_REFUND_CLAIM"


class ExceptionCategory(str, Enum):
    SLA_BREACH = "SLA_BREACH"
    BILLING_OVERCHARGE = "BILLING_OVERCHARGE"
    STALLED_SHIPMENT = "STALLED_SHIPMENT"
    ORPHAN_OR_CONFLICT = "ORPHAN_OR_CONFLICT"


class Severity(str, Enum):
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"


ACTIVE_TRANSIT_STATUSES: frozenset[str] = frozenset(
    {
        ShipmentStatus.PICKED_UP.value,
        ShipmentStatus.IN_TRANSIT.value,
        ShipmentStatus.DELAYED.value,
        ShipmentStatus.OUT_FOR_DELIVERY.value,
    }
)


@dataclass(frozen=True)
class NormalizedOrder:
    order_id: str
    source_record_id: str
    customer_id: str
    customer_tier: CustomerTier
    carrier_code: str
    origin: str
    destination: str
    order_status: ShipmentStatus
    promised_delivery_at: str  # UTC ISO-8601
    contracted_charge_usd: Decimal
    created_at: str  # UTC ISO-8601


@dataclass(frozen=True)
class NormalizedTrackingEvent:
    event_id: str
    source_record_id: str
    order_id: str | None
    event_status: ShipmentStatus
    event_timestamp: str  # UTC ISO-8601
    location: str
    ingested_at: str  # UTC ISO-8601
    is_out_of_order: bool = False


@dataclass(frozen=True)
class NormalizedInvoice:
    invoice_id: str
    source_record_id: str
    order_id: str | None
    invoice_number: str
    record_type: BillingRecordType
    billed_amount_raw: str
    currency: str
    fx_rate_to_usd: Decimal
    billed_amount_usd: Decimal
    issued_at: str  # UTC ISO-8601
    invoice_status: str


@dataclass(frozen=True)
class QuarantineRecord:
    quarantine_id: str
    run_id: str
    source_table: str
    source_record_id: str | None
    raw_payload: str  # exact JSON payload
    failure_reason: str
    quarantined_at: str  # UTC ISO-8601


@dataclass(frozen=True)
class ReconciliationException:
    exception_id: str
    run_id: str
    category: ExceptionCategory
    subcategory: str
    severity: Severity
    order_id: str | None
    invoice_id: str | None
    source_record_ids: tuple[str, ...]
    financial_impact_usd: Decimal
    rule_id: str
    explanation: str
    detected_at: str  # UTC ISO-8601
    metadata: dict[str, str] = field(default_factory=dict)
