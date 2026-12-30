"""End-to-end CLI pipeline orchestrator for SwiftShip Recon."""

from __future__ import annotations

from src.config import ReconciliationConfig
from src.data_generator import generate_synthetic_dataset
from src.finance import compute_financial_summary, rank_top_fixes
from src.ingestion import ingest_from_directory
from src.reconciliation import run_reconciliation


def run_full_pipeline(
    config: ReconciliationConfig | None = None,
    *,
    regenerate_data: bool = True,
) -> dict[str, object]:
    """Generate deterministic data, ingest idempotently, reconcile, and summarize."""
    cfg = config or ReconciliationConfig()
    if regenerate_data or not (cfg.synthetic_dir / "erp_orders.json").exists():
        generate_synthetic_dataset(cfg)

    ingest_stats = ingest_from_directory(cfg)
    exceptions = run_reconciliation(cfg, run_id=str(ingest_stats["run_id"]))
    summary = compute_financial_summary(cfg.db_path)
    top_fixes = rank_top_fixes(cfg.db_path, top_n=3)

    return {
        "ingest_stats": ingest_stats,
        "exception_count": len(exceptions),
        "summary": summary,
        "top_fixes": top_fixes,
    }


if __name__ == "__main__":
    result = run_full_pipeline(regenerate_data=True)
    summary = result["summary"]
    print("SwiftShip Recon pipeline completed.")
    print(f"  Orders normalized : {summary.total_orders}")
    print(f"  Tracking events   : {summary.total_tracking_events}")
    print(f"  Billing records   : {summary.total_invoices}")
    print(f"  Quarantined rows  : {summary.total_quarantined}")
    print(f"  Exceptions raised : {result['exception_count']}")
    print(f"  Recoverable overcharges : ${summary.recoverable_overcharges_usd:,.2f}")
    print(f"  Potential SLA penalties : ${summary.potential_sla_penalties_usd:,.2f}")
    print(f"  Customer refund claims  : ${summary.customer_refund_claims_usd:,.2f}")
    print(f"  Orphan invoice exposure : ${summary.orphan_invoice_exposure_usd:,.2f}")
    print(f"  Gross exposure (disjoint): ${summary.gross_exposure_usd:,.2f}")
