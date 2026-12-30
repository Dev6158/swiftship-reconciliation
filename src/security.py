"""Security controls, input validation, auth gating, and safe error handling.

This module implements defense-in-depth controls without adding external
dependencies:
  - Environment / Streamlit-secrets configuration (never hardcoded secrets).
  - Constant-time admin token verification (fail-closed when unset).
  - Safe file upload validation (extension allowlist, size limit, filename
    sanitization, path-traversal guard, JSON/CSV schema checks).
  - User-controlled text escaping for safe rendering.
  - Process-wide lock for serializing concurrent ingestion/simulation writes.
"""

from __future__ import annotations

import csv
import hmac
import html
import io
import json
import logging
import os
import re
import threading
from pathlib import Path
from typing import Any


logger = logging.getLogger("swiftship_recon")

# Serialize mutating pipeline actions (simulation, reset, quarantine replay)
# inside a single process so concurrent clicks cannot interleave transactions.
PIPELINE_LOCK = threading.RLock()

ALLOWED_UPLOAD_EXTENSIONS: frozenset[str] = frozenset({".json", ".csv"})
DEFAULT_MAX_UPLOAD_BYTES = 2 * 1024 * 1024  # 2 MiB
MAX_RECORDS_PER_UPLOAD = 5_000
FILENAME_SAFE_RE = re.compile(r"[^A-Za-z0-9._-]")
CONTROL_CHAR_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f]")

REQUIRED_SCHEMA_FIELDS: dict[str, frozenset[str]] = {
    "erp_orders": frozenset({"order_id", "source_record_id"}),
    "tracking_events": frozenset({"event_id", "event_status", "event_timestamp"}),
    "invoices": frozenset({"invoice_number", "source_record_id", "billed_amount"}),
}

SENSITIVE_KEY_MARKERS: frozenset[str] = frozenset(
    {"password", "secret", "token", "api_key", "credential", "private_key"}
)


class SecurityValidationError(ValueError):
    """Raised when an upload, path, or user input fails security validation."""


class AuthorizationError(PermissionError):
    """Raised when a privileged action is attempted without authorization."""


def get_app_env() -> str:
    """Return normalized application environment ('development' or 'production')."""
    return os.getenv("SWIFTSHIP_ENV", "development").strip().lower() or "development"


def get_max_upload_bytes() -> int:
    """Return configured maximum upload size in bytes."""
    raw = os.getenv("SWIFTSHIP_MAX_UPLOAD_BYTES", "").strip()
    if not raw:
        return DEFAULT_MAX_UPLOAD_BYTES
    try:
        value = int(raw)
        return max(1024, min(value, 10 * 1024 * 1024))
    except ValueError:
        return DEFAULT_MAX_UPLOAD_BYTES


def get_configured_admin_token() -> str | None:
    """Read admin token from environment or Streamlit secrets (never hardcoded)."""
    env_token = os.getenv("SWIFTSHIP_ADMIN_TOKEN", "").strip()
    if env_token:
        return env_token
    try:
        import streamlit as st  # local import keeps src/ usable without Streamlit

        secrets = getattr(st, "secrets", None)
        if secrets is not None and "SWIFTSHIP_ADMIN_TOKEN" in secrets:
            val = str(secrets["SWIFTSHIP_ADMIN_TOKEN"]).strip()
            if val:
                return val
    except Exception:
        # Missing secrets file is expected in local dev and tests.
        return None
    return None


def verify_admin_token(provided_token: str | None) -> bool:
    """Verify admin token in constant time; fails closed if unconfigured."""
    expected = get_configured_admin_token()
    if not expected or not provided_token:
        return False
    return hmac.compare_digest(expected.encode("utf-8"), provided_token.strip().encode("utf-8"))


def require_admin(provided_token: str | None, action_name: str) -> None:
    """Raise ``AuthorizationError`` if caller is not authorized for action."""
    if not get_configured_admin_token():
        raise AuthorizationError(
            f"Admin action '{action_name}' is disabled because SWIFTSHIP_ADMIN_TOKEN "
            "is not configured in environment variables or Streamlit secrets."
        )
    if not verify_admin_token(provided_token):
        raise AuthorizationError(f"Unauthorized attempt to perform '{action_name}'.")


def sanitize_filename(filename: str) -> str:
    """Strip directory components and replace unsafe filename characters."""
    if not filename or "\x00" in filename:
        raise SecurityValidationError("Invalid filename.")
    # Defend against both POSIX and Windows separators.
    base = filename.replace("\\", "/").split("/")[-1].strip()
    if not base or base in {".", ".."}:
        raise SecurityValidationError("Invalid filename.")
    cleaned = FILENAME_SAFE_RE.sub("_", base)
    if len(cleaned) > 120:
        raise SecurityValidationError("Filename exceeds maximum allowed length (120 chars).")
    return cleaned


def safe_resolve_under_dir(base_dir: Path, relative_name: str) -> Path:
    """Resolve ``relative_name`` safely within ``base_dir`` (no path traversal)."""
    if not relative_name or "\x00" in relative_name:
        raise SecurityValidationError("Invalid path.")
    if ".." in relative_name.replace("\\", "/").split("/"):
        raise SecurityValidationError("Path traversal sequence detected.")
    resolved_base = base_dir.resolve()
    candidate = (resolved_base / relative_name).resolve()
    try:
        candidate.relative_to(resolved_base)
    except ValueError as exc:
        raise SecurityValidationError("Path escapes allowed base directory.") from exc
    return candidate


def escape_user_text(value: Any) -> str:
    """HTML-escape text and strip dangerous control characters."""
    cleaned = CONTROL_CHAR_RE.sub("", str(value if value is not None else ""))
    return html.escape(cleaned, quote=True)


def redact_sensitive_dict(data: dict[str, Any]) -> dict[str, Any]:
    """Redact values whose keys look like secrets before writing logs."""
    redacted: dict[str, Any] = {}
    for key, value in data.items():
        if any(marker in key.lower() for marker in SENSITIVE_KEY_MARKERS):
            redacted[key] = "[REDACTED]"
        else:
            redacted[key] = value
    return redacted


def format_safe_error(exc: Exception, context: str = "operation") -> str:
    """Log full error internally and return a safe message without stack traces or paths."""
    logger.warning("Handled error during %s: %s", context, type(exc).__name__)
    if isinstance(exc, (SecurityValidationError, AuthorizationError, ValueError)):
        msg = str(exc)
        # Never accidentally leak absolute local filesystem paths.
        msg = re.sub(r"/(?:home|Users|tmp|var|etc)/[^\s'\"]+", "[path]", msg)
        return msg
    return f"An unexpected error occurred during {context}. Check server logs for details."


def validate_uploaded_file(
    filename: str,
    content_bytes: bytes,
    source_table: str,
    *,
    max_bytes: int | None = None,
) -> list[dict[str, Any]]:
    """Validate uploaded CSV/JSON file bytes and return parsed dict records."""
    if source_table not in REQUIRED_SCHEMA_FIELDS:
        raise SecurityValidationError(f"Unsupported target source table: '{source_table}'.")

    safe_name = sanitize_filename(filename)
    ext = Path(safe_name).suffix.lower()
    if ext not in ALLOWED_UPLOAD_EXTENSIONS:
        raise SecurityValidationError(
            f"Unsupported file type '{ext}'. Only .json and .csv files are permitted."
        )

    limit = max_bytes if max_bytes is not None else get_max_upload_bytes()
    if len(content_bytes) == 0:
        raise SecurityValidationError("Uploaded file is empty.")
    if len(content_bytes) > limit:
        raise SecurityValidationError(
            f"Uploaded file exceeds maximum allowed size of {limit} bytes."
        )

    try:
        text = content_bytes.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise SecurityValidationError("Uploaded file must be valid UTF-8 text.") from exc

    if ext == ".json":
        records = _parse_and_validate_json(text)
    else:
        records = _parse_and_validate_csv(text)

    if len(records) > MAX_RECORDS_PER_UPLOAD:
        raise SecurityValidationError(
            f"Uploaded file has {len(records)} records; maximum allowed is {MAX_RECORDS_PER_UPLOAD}."
        )

    required = REQUIRED_SCHEMA_FIELDS[source_table]
    for idx, rec in enumerate(records):
        if not isinstance(rec, dict):
            raise SecurityValidationError(f"Record at index {idx} must be a JSON object.")
        missing = [field for field in required if field not in rec]
        if missing:
            raise SecurityValidationError(
                f"Record at index {idx} missing required schema field(s): {sorted(missing)}."
            )
    return records


def _parse_and_validate_json(text: str) -> list[dict[str, Any]]:
    try:
        parsed = json.loads(text)
    except json.JSONDecodeError as exc:
        raise SecurityValidationError(f"Malformed JSON payload: {exc.msg}.") from exc
    if not isinstance(parsed, list):
        raise SecurityValidationError("JSON upload must be a top-level array of objects.")
    if not all(isinstance(item, dict) for item in parsed):
        raise SecurityValidationError("Every element in the JSON array must be an object.")
    return parsed


def _parse_and_validate_csv(text: str) -> list[dict[str, Any]]:
    if "\x00" in text:
        raise SecurityValidationError("CSV payload contains disallowed NUL bytes.")
    reader = csv.DictReader(io.StringIO(text))
    if not reader.fieldnames:
        raise SecurityValidationError("CSV upload is missing a header row.")
    rows: list[dict[str, Any]] = []
    for row in reader:
        if None in row:
            raise SecurityValidationError("CSV row contains more columns than header.")
        rows.append({str(k).strip(): v for k, v in row.items() if k is not None})
    if not rows:
        raise SecurityValidationError("CSV upload contains no data rows.")
    return rows


def validate_quarantine_correction_payload(
    source_table: str,
    payload: Any,
) -> dict[str, Any]:
    """Ensure corrected quarantine payload is a bounded flat dict with no internal fields."""
    if source_table not in REQUIRED_SCHEMA_FIELDS:
        raise SecurityValidationError(f"Unsupported quarantine source_table: '{source_table}'.")
    if not isinstance(payload, dict):
        raise SecurityValidationError("Corrected payload must be a JSON object.")
    forbidden_internal_keys = {
        "quarantine_id",
        "run_id",
        "raw_id",
        "idempotency_key",
        "data_origin",
        "simulation_id",
        "duplicate_count",
    }
    present_forbidden = sorted(forbidden_internal_keys.intersection(payload.keys()))
    if present_forbidden:
        raise SecurityValidationError(
            f"Editing internal field(s) is not allowed: {present_forbidden}."
        )
    if len(json.dumps(payload, default=str)) > 16_384:
        raise SecurityValidationError("Corrected payload exceeds maximum allowed size (16 KiB).")
    return payload
