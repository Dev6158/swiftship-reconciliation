"""Tests for Quarantine Management lifecycle, safe correction, and audit logging."""

from __future__ import annotations

import json

import pytest

from src.config import ReconciliationConfig
from src.db import get_connection
from src.pipeline import run_full_pipeline
from src.quarantine_manager import (
    get_audit_log,
    list_quarantine_records,
    reject_quarantine_record,
    reprocess_quarantine_record,
)
from src.security import SecurityValidationError


def test_reprocess_missing_carrier_code_preserves_original_and_updates_audit(
    test_config: ReconciliationConfig,
) -> None:
    run_full_pipeline(test_config, regenerate_data=True)

    qdf = list_quarantine_records(test_config.db_path, source_table="erp_orders")
    missing_carrier_row = qdf[qdf["failure_reason"] == "missing_carrier_code"].iloc[0]
    qid = str(missing_carrier_row["quarantine_id"])
    orig_payload = json.loads(str(missing_carrier_row["raw_payload"]))
    assert orig_payload["carrier_code"] == ""

    corrected = dict(orig_payload)
    corrected["carrier_code"] = "APEX_FREIGHT"
    res = reprocess_quarantine_record(
        test_config, qid, corrected, actor="ops_admin", note="Confirmed carrier via ERP ticket"
    )
    assert res["status"] == "Reprocessed"

    with get_connection(test_config.db_path) as conn:
        q_after = conn.execute("SELECT * FROM quarantine WHERE quarantine_id = ?", (qid,)).fetchone()
        assert q_after["status"] == "Reprocessed"
        # Original raw_payload MUST remain untouched.
        assert json.loads(q_after["raw_payload"])["carrier_code"] == ""
        assert json.loads(q_after["corrected_payload"])["carrier_code"] == "APEX_FREIGHT"

        order = conn.execute(
            "SELECT carrier_code FROM orders WHERE order_id = ?", (orig_payload["order_id"],)
        ).fetchone()
        assert order is not None and order["carrier_code"] == "APEX_FREIGHT"

    # Double-reprocessing MUST be blocked.
    with pytest.raises(ValueError, match="not eligible"):
        reprocess_quarantine_record(test_config, qid, corrected, actor="ops_admin")

    audit = get_audit_log(test_config.db_path)
    assert not audit.empty
    assert audit.iloc[0]["action"] == "QUARANTINE_REPROCESSED"


def test_reprocess_rejects_internal_field_tampering_and_exact_duplicates(
    test_config: ReconciliationConfig,
) -> None:
    run_full_pipeline(test_config, regenerate_data=True)
    qdf = list_quarantine_records(test_config.db_path)

    bad_date = qdf[qdf["failure_reason"].str.contains("Unparseable timestamp", case=False)].iloc[0]
    tampered = json.loads(str(bad_date["raw_payload"]))
    tampered["data_origin"] = "SEED"
    with pytest.raises(SecurityValidationError, match="internal field"):
        reprocess_quarantine_record(test_config, str(bad_date["quarantine_id"]), tampered)

    exact_dup = qdf[qdf["failure_reason"] == "duplicate_erp_exact"].iloc[0]
    with pytest.raises(ValueError, match="not eligible"):
        reprocess_quarantine_record(
            test_config,
            str(exact_dup["quarantine_id"]),
            json.loads(str(exact_dup["raw_payload"])),
        )


def test_reject_quarantine_record_records_audit_entry(test_config: ReconciliationConfig) -> None:
    run_full_pipeline(test_config, regenerate_data=True)
    qdf = list_quarantine_records(test_config.db_path, status="Pending")
    qid = str(qdf.iloc[0]["quarantine_id"])

    res = reject_quarantine_record(test_config, qid, "Duplicate test record", actor="ops_lead")
    assert res["status"] == "Rejected"

    audit = get_audit_log(test_config.db_path)
    assert audit.iloc[0]["action"] == "QUARANTINE_REJECTED"
    assert audit.iloc[0]["target_id"] == qid
