# SwiftShip Recon — Security Posture & Audit Notes

## 1. Controls Implemented

### A. Secrets & Configuration
- Zero hardcoded API keys, passwords, tokens, or credentials.
- Runtime configuration loaded from environment variables (`SWIFTSHIP_ENV`, `SWIFTSHIP_ADMIN_TOKEN`, `SWIFTSHIP_MAX_UPLOAD_BYTES`) or Streamlit Secrets.
- `.env.example` contains placeholders only.
- `.gitignore` excludes `.env`, `.env.*` (except `!.env.example`), `.streamlit/secrets.toml`, `*.db*`, `*.log`, `*.pem`, `*.key`, `tmp_uploads/`, and `reports/`.
- `redact_sensitive_dict()` redacts secret-like keys before logging.

### B. Input & File Upload Validation (`src/security.py`)
- `validate_uploaded_file()` enforces `.json`/`.csv` allowlist, max byte limit (`2 MiB` default), max record count (`5,000`), valid UTF-8, strict JSON/CSV parsing, NUL-byte rejection, and required schema fields.
- `sanitize_filename()` strips POSIX/Windows directory separators and unsafe characters.
- `safe_resolve_under_dir()` blocks `..` traversal and verifies resolved paths stay inside the allowed directory.
- `validate_quarantine_correction_payload()` forbids editing internal metadata columns (`quarantine_id`, `run_id`, `raw_id`, `idempotency_key`, `data_origin`, `simulation_id`, `duplicate_count`) and caps JSON payload size at `16 KiB`.

### C. SQL & Database Security (`src/db.py`, `src/ingestion.py`, `src/diagnosis.py`, `src/quarantine_manager.py`)
- Parameterized SQL queries everywhere user input is accepted.
- Dynamic table/column identifiers guarded by explicit allowlists (`ALLOWED_RAW_TABLES`, `_ALLOWED_MIGRATION_TABLES`, explicit query branches in `src/diagnosis.py`).
- `PRAGMA foreign_keys = ON;`, `PRAGMA busy_timeout = 5000;`, `timeout=30.0`, and `WAL` mode enabled.
- Explicit transaction commit/rollback in `get_connection()`.
- `PIPELINE_LOCK` (`threading.RLock`) serializes mutating simulation, reset, and quarantine reprocessing calls.
- Simulation reset deletes strictly `WHERE data_origin = 'SIMULATED'`.

### D. Streamlit Security (`app.py`, `ui/views.py`, `.streamlit/config.toml`)
- Zero `unsafe_allow_html` calls anywhere in the codebase.
- `escape_user_text()` neutralizes HTML/control characters.
- `.streamlit/config.toml` sets `enableXsrfProtection = true`, `enableCORS = true`, `showErrorDetails = "none"`, `maxUploadSize = 2`, `gatherUsageStats = false`.
- Centralized safe error formatting (`format_safe_error()`) hides stack traces and strips local filesystem paths.
- Privileged mutations (`Simulate Dirty Data Feed`, `Reset Simulation`, `Reprocess Quarantine`, `Reject Quarantine`) are gated behind constant-time `hmac.compare_digest` verification of `SWIFTSHIP_ADMIN_TOKEN`.
- **Fail-closed default:** When `SWIFTSHIP_ADMIN_TOKEN` is unset, mutating actions are disabled and rejected server-side (`AuthorizationError`).

## 2. Static Scan & Automated Security Tests
- Baseline static grep scan verified no hardcoded secrets, no `unsafe_allow_html`, no `eval(` / `exec(`.
- Automated security test suite (`tests/test_security.py`, `tests/test_simulator.py`, `tests/test_quarantine_management.py`) covers:
  - Malicious/unsupported file types, oversized uploads, malformed JSON/CSV, missing schema fields
  - Path traversal and filename sanitization
  - SQL injection payloads in quarantine search
  - Fail-closed admin auth and constant-time comparison
  - Secret redaction, filesystem path masking, and XSS HTML escaping
  - Concurrent simulation safety and reset isolation
  - Internal field tampering and double-reprocessing prevention

## 3. Dependency Vulnerability Audit Status
- `requirements.txt` pins exact compatible versions verified in Python `3.12.13`:
  - `pandas==3.1.2`, `streamlit==1.69.0`, `plotly==7.3.0`, `pytest==9.2.0`
- **`pip-audit` was NOT executed in this environment** because `pip-audit` is not installed locally and the sandbox does not permit online package scanning.
- Run locally before production deployment:
  ```bash
  uvx pip-audit -r requirements.txt
  ```
- Note: A clean dependency scan alone does **not** certify full production security.

## 4. Known Limitations (Honest Assessment)
- **Public Streamlit Community Cloud auth**: A shared `SWIFTSHIP_ADMIN_TOKEN` is suitable for a single-admin demo, **not** multi-user enterprise RBAC/SSO. For production multi-user access, place the app behind an identity provider (OIDC/SAML, Cloudflare Access, or reverse-proxy SSO).
- **Single-process locking**: `PIPELINE_LOCK` serializes threads inside one Python process, not across multiple scaled-out containers.
- **Ephemeral SQLite storage**: Local SQLite files on Streamlit Community Cloud do not persist across container restarts or redeploys.
- **Synthetic financial assumptions**: FX rates, 2% tolerance, and SLA penalty schedules are synthetic and configurable in `src/config.py`.
