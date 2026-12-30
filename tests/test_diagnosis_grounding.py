"""Tests for Part C root causes, 2 emails, and SQLite grounding verification."""

from __future__ import annotations

from src.config import ReconciliationConfig
from src.diagnosis import (
    generate_customer_and_carrier_emails,
    generate_top_3_root_causes,
    verify_text_against_db,
)
from src.pipeline import run_full_pipeline


def test_diagnosis_and_emails_are_grounded(test_config: ReconciliationConfig) -> None:
    run_full_pipeline(test_config, regenerate_data=True)

    causes = generate_top_3_root_causes(test_config.db_path)
    assert len(causes) == 3
    for cause in causes:
        res = verify_text_against_db(test_config.db_path, cause["narrative"])
        assert res.is_grounded, f"Ungrounded narrative: {res}"

    emails = generate_customer_and_carrier_emails(test_config.db_path)
    for name, body in emails.items():
        res = verify_text_against_db(test_config.db_path, body)
        assert res.is_grounded, f"Ungrounded {name}: {res}"


def test_grounding_checker_catches_tampered_values(test_config: ReconciliationConfig) -> None:
    run_full_pipeline(test_config, regenerate_data=True)

    tampered = (
        "Order ORD-FAKE-999 with invoice INV-FAKE-123 owes $99,888.77 in disputes."
    )
    res = verify_text_against_db(test_config.db_path, tampered)
    assert not res.is_grounded
    assert "ORD-FAKE-999" in res.unmatched_order_ids
    assert "INV-FAKE-123" in res.unmatched_invoice_numbers
    assert "99,888.77" in res.unmatched_amounts
