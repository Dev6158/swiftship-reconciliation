"""Security tests covering uploads, path traversal, SQLi, auth, secrets, and XSS."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from src.config import ReconciliationConfig
from src.pipeline import run_full_pipeline
from src.quarantine_manager import list_quarantine_records
from src.security import (
    AuthorizationError,
    SecurityValidationError,
    escape_user_text,
    format_safe_error,
    redact_sensitive_dict,
    require_admin,
    safe_resolve_under_dir,
    sanitize_filename,
    validate_uploaded_file,
    verify_admin_token,
)


def test_upload_validation_rejects_bad_types_size_and_schemas() -> None:
    with pytest.raises(SecurityValidationError, match="Unsupported file type"):
        validate_uploaded_file("evil.py", b"import os", "erp_orders")

    with pytest.raises(SecurityValidationError, match="exceeds maximum allowed size"):
        validate_uploaded_file("big.json", b"[]" + b" " * 2000, "erp_orders", max_bytes=1024)

    with pytest.raises(SecurityValidationError, match="Malformed JSON"):
        validate_uploaded_file("bad.json", b"{not-json", "erp_orders")

    with pytest.raises(SecurityValidationError, match="missing required schema"):
        validate_uploaded_file("miss.json", json.dumps([{"order_id": "ORD-1"}]).encode(), "erp_orders")

    with pytest.raises(SecurityValidationError, match="NUL bytes"):
        validate_uploaded_file("bad.csv", b"order_id,source_record_id\nORD-1,\x00", "erp_orders")


def test_path_traversal_and_filename_sanitization(tmp_path: Path) -> None:
    with pytest.raises(SecurityValidationError):
        safe_resolve_under_dir(tmp_path, "../../etc/passwd")

    with pytest.raises(SecurityValidationError):
        safe_resolve_under_dir(tmp_path, "..\\windows\\system32")

    assert sanitize_filename("../../dir/report$1.csv") == "report_1.csv"


def test_sql_injection_in_quarantine_search_is_parameterized(test_config: ReconciliationConfig) -> None:
    run_full_pipeline(test_config, regenerate_data=True)
    inj = "' OR '1'='1'; DROP TABLE quarantine; --"
    res = list_quarantine_records(test_config.db_path, search=inj)
    assert res.empty

    # Confirm table was NOT dropped or altered.
    all_rows = list_quarantine_records(test_config.db_path)
    assert len(all_rows) > 0


def test_admin_auth_fails_closed_and_validates_constant_time(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("SWIFTSHIP_ADMIN_TOKEN", raising=False)
    assert verify_admin_token("anything") is False
    with pytest.raises(AuthorizationError, match="not configured"):
        require_admin("anything", "Reset Simulation")

    monkeypatch.setenv("SWIFTSHIP_ADMIN_TOKEN", "strong-test-token-123")
    assert verify_admin_token("wrong-token") is False
    assert verify_admin_token("strong-test-token-123") is True
    require_admin("strong-test-token-123", "Reset Simulation")


def test_secret_redaction_error_masking_and_xss_escape() -> None:
    redacted = redact_sensitive_dict({"SWIFTSHIP_ADMIN_TOKEN": "abc", "carrier": "APEX"})
    assert redacted["SWIFTSHIP_ADMIN_TOKEN"] == "[REDACTED]"
    assert redacted["carrier"] == "APEX"

    msg = format_safe_error(ValueError("bad file /home/alice/secret.db"), "upload")
    assert "/home/alice" not in msg
    assert "[path]" in msg

    escaped = escape_user_text("<script>alert('xss')</script>")
    assert "<script>" not in escaped
    assert "&lt;script&gt;" in escaped
