"""Configuration and explicitly documented synthetic assumptions.

All exchange rates, billing tolerance thresholds, and SLA penalty schedules
defined here are SYNTHETIC ASSUMPTIONS created for the SwiftShip Logistics
assignment scenario. They are NOT contractual rates and NOT AntBox-provided
figures. Every assumption is configurable via ``ReconciliationConfig``.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from typing import Mapping


PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DATA_DIR = PROJECT_ROOT / "data"
DEFAULT_SYNTHETIC_DIR = DEFAULT_DATA_DIR / "synthetic"
DEFAULT_DB_PATH = DEFAULT_DATA_DIR / "swiftship_recon.db"

DEFAULT_SEED = 42
DEFAULT_AS_OF = datetime(2026, 12, 30, 12, 0, 0, tzinfo=timezone.utc)


@dataclass(frozen=True)
class SlaPenaltyRule:
    """Synthetic SLA penalty parameters for a single customer tier.

    Formula (synthetic assumption):
        penalty_pct = min(base_pct + ceil(hours_late / 24) * per_24h_pct, cap_pct)
        penalty_usd = round_half_up(contracted_charge_usd * penalty_pct, 2)
    """

    base_pct: Decimal
    per_24h_pct: Decimal
    cap_pct: Decimal


DEFAULT_FX_RATES_TO_USD: Mapping[str, Decimal] = {
    "USD": Decimal("1.0000"),
    "EUR": Decimal("1.0850"),
    "GBP": Decimal("1.2650"),
    "INR": Decimal("0.0120"),
    "CAD": Decimal("0.7350"),
}

DEFAULT_SLA_PENALTY_SCHEDULE: Mapping[str, SlaPenaltyRule] = {
    "Enterprise": SlaPenaltyRule(
        base_pct=Decimal("0.05"),
        per_24h_pct=Decimal("0.05"),
        cap_pct=Decimal("0.30"),
    ),
    "Standard": SlaPenaltyRule(
        base_pct=Decimal("0.02"),
        per_24h_pct=Decimal("0.02"),
        cap_pct=Decimal("0.15"),
    ),
}

DEFAULT_CARRIERS: tuple[str, ...] = (
    "APEX_FREIGHT",
    "NORTHSTAR_LOG",
    "BLUEWAY_EXPRESS",
    "CARGOLINK_GLOBAL",
)


@dataclass(frozen=True)
class ReconciliationConfig:
    """Immutable configuration controlling ingestion and reconciliation."""

    db_path: Path = DEFAULT_DB_PATH
    synthetic_dir: Path = DEFAULT_SYNTHETIC_DIR
    seed: int = DEFAULT_SEED
    as_of: datetime = DEFAULT_AS_OF
    overcharge_tolerance_pct: Decimal = Decimal("0.02")
    stalled_threshold_hours: int = 48
    fx_rates_to_usd: Mapping[str, Decimal] = field(
        default_factory=lambda: dict(DEFAULT_FX_RATES_TO_USD)
    )
    sla_penalty_schedule: Mapping[str, SlaPenaltyRule] = field(
        default_factory=lambda: dict(DEFAULT_SLA_PENALTY_SCHEDULE)
    )
    allowed_carriers: tuple[str, ...] = DEFAULT_CARRIERS

    def __post_init__(self) -> None:
        if self.overcharge_tolerance_pct < Decimal("0"):
            raise ValueError("overcharge_tolerance_pct must be non-negative.")
        if self.stalled_threshold_hours <= 0:
            raise ValueError("stalled_threshold_hours must be positive.")
        if self.as_of.tzinfo is None:
            raise ValueError("as_of must be timezone-aware (UTC).")
