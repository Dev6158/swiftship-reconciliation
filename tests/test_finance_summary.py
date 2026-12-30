"""Tests for financial aggregation accuracy, anti-double-counting, and Top 3 fixes."""

from __future__ import annotations

from decimal import Decimal

from src.config import ReconciliationConfig
from src.finance import breakdown_by_carrier, compute_financial_summary, rank_top_fixes
from src.pipeline import run_full_pipeline


def test_disjoint_buckets_and_carrier_rollup(test_config: ReconciliationConfig) -> None:
    run_full_pipeline(test_config, regenerate_data=True)
    summary = compute_financial_summary(test_config.db_path)

    # Gross exposure must equal the EXACT sum of the 4 disjoint buckets
    expected_gross = (
        summary.recoverable_overcharges_usd
        + summary.potential_sla_penalties_usd
        + summary.customer_refund_claims_usd
        + summary.orphan_invoice_exposure_usd
    )
    assert summary.gross_exposure_usd == expected_gross
    assert summary.total_orders >= 60
    assert summary.total_tracking_events >= 180
    assert summary.total_invoices >= 60
    assert summary.total_quarantined > 0
    assert summary.recoverable_overcharges_usd > Decimal("0.00")
    assert summary.potential_sla_penalties_usd > Decimal("0.00")
    assert summary.customer_refund_claims_usd > Decimal("0.00")
    assert summary.orphan_invoice_exposure_usd > Decimal("0.00")

    by_carrier = breakdown_by_carrier(test_config.db_path)
    assert not by_carrier.empty
    assert "UNKNOWN" in set(by_carrier["carrier_code"])

    top_fixes = rank_top_fixes(test_config.db_path, top_n=3)
    assert len(top_fixes) == 3
    assert top_fixes[0]["estimated_value_usd"] >= top_fixes[1]["estimated_value_usd"]
    assert top_fixes[1]["estimated_value_usd"] >= top_fixes[2]["estimated_value_usd"]
