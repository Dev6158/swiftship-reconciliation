"""Tests for Dirty Data Feed Simulator, idempotency, reset isolation, and concurrency."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor

import pytest

from src.config import ReconciliationConfig
from src.finance import compute_financial_summary
from src.pipeline import run_full_pipeline
from src.simulator import (
    INDIVIDUAL_SCENARIOS,
    has_active_simulation,
    reset_simulation,
    run_simulation,
)


@pytest.mark.parametrize("scenario", INDIVIDUAL_SCENARIOS)
def test_individual_simulation_scenarios_execute_cleanly(
    test_config: ReconciliationConfig,
    scenario: str,
) -> None:
    run_full_pipeline(test_config, regenerate_data=True)
    res = run_simulation(test_config, scenario, actor="pytest")
    assert res["records_submitted"] > 0
    assert has_active_simulation(test_config.db_path)

    # Re-running the same scenario must be strictly idempotent.
    replay = run_simulation(test_config, scenario, actor="pytest")
    assert replay["idempotent_replay"] is True


def test_combined_simulation_and_reset_isolation(test_config: ReconciliationConfig) -> None:
    run_full_pipeline(test_config, regenerate_data=True)
    baseline = compute_financial_summary(test_config.db_path)

    sim_res = run_simulation(test_config, "combined_dirty_feed", actor="pytest")
    assert sim_res["quarantined_new"] > 0
    assert sim_res["exceptions_new"] > 0
    assert has_active_simulation(test_config.db_path)

    reset_simulation(test_config, actor="pytest")
    assert not has_active_simulation(test_config.db_path)

    after_reset = compute_financial_summary(test_config.db_path)
    assert after_reset == baseline


def test_concurrent_simulation_submissions_are_safe(test_config: ReconciliationConfig) -> None:
    run_full_pipeline(test_config, regenerate_data=True)

    with ThreadPoolExecutor(max_workers=4) as pool:
        futures = [
            pool.submit(run_simulation, test_config, "duplicate_invoices", actor="thread")
            for _ in range(4)
        ]
        results = [f.result() for f in futures]

    new_counts = [r["invoices_normalized_new"] for r in results]
    assert sum(new_counts) == 2
    assert sum(1 for r in results if r["idempotent_replay"]) == 3
