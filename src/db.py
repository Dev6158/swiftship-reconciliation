"""SQLite schema management, WAL concurrency settings, and safe migrations.

All monetary values are persisted as ``TEXT`` decimal strings rather than
SQLite ``REAL`` (IEEE-754 floating point) to preserve exact Decimal arithmetic.
``orders.carrier_code`` is the single authoritative carrier column; tracking
events and billing records do not duplicate carrier data.
"""

from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator


SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS ingestion_runs (
    run_id TEXT PRIMARY KEY,
    started_at TEXT NOT NULL,
    completed_at TEXT,
    seed INTEGER NOT NULL,
    status TEXT NOT NULL,
    data_origin TEXT NOT NULL DEFAULT 'SEED',
    simulation_id TEXT,
    orders_raw INTEGER NOT NULL DEFAULT 0,
    orders_normalized INTEGER NOT NULL DEFAULT 0,
    events_raw INTEGER NOT NULL DEFAULT 0,
    events_normalized INTEGER NOT NULL DEFAULT 0,
    invoices_raw INTEGER NOT NULL DEFAULT 0,
    invoices_normalized INTEGER NOT NULL DEFAULT 0,
    quarantined_count INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS raw_orders (
    raw_id TEXT PRIMARY KEY,
    run_id TEXT NOT NULL,
    source_record_id TEXT,
    idempotency_key TEXT NOT NULL UNIQUE,
    raw_payload TEXT NOT NULL,
    source_timestamp TEXT,
    ingested_at TEXT NOT NULL,
    duplicate_count INTEGER NOT NULL DEFAULT 0,
    data_origin TEXT NOT NULL DEFAULT 'SEED',
    simulation_id TEXT,
    FOREIGN KEY (run_id) REFERENCES ingestion_runs (run_id)
);

CREATE TABLE IF NOT EXISTS raw_tracking_events (
    raw_id TEXT PRIMARY KEY,
    run_id TEXT NOT NULL,
    source_record_id TEXT,
    idempotency_key TEXT NOT NULL UNIQUE,
    raw_payload TEXT NOT NULL,
    source_timestamp TEXT,
    ingested_at TEXT NOT NULL,
    duplicate_count INTEGER NOT NULL DEFAULT 0,
    data_origin TEXT NOT NULL DEFAULT 'SEED',
    simulation_id TEXT,
    FOREIGN KEY (run_id) REFERENCES ingestion_runs (run_id)
);

CREATE TABLE IF NOT EXISTS raw_invoices (
    raw_id TEXT PRIMARY KEY,
    run_id TEXT NOT NULL,
    source_record_id TEXT,
    idempotency_key TEXT NOT NULL UNIQUE,
    raw_payload TEXT NOT NULL,
    source_timestamp TEXT,
    ingested_at TEXT NOT NULL,
    duplicate_count INTEGER NOT NULL DEFAULT 0,
    data_origin TEXT NOT NULL DEFAULT 'SEED',
    simulation_id TEXT,
    FOREIGN KEY (run_id) REFERENCES ingestion_runs (run_id)
);

CREATE TABLE IF NOT EXISTS quarantine (
    quarantine_id TEXT PRIMARY KEY,
    run_id TEXT NOT NULL,
    source_table TEXT NOT NULL,
    source_record_id TEXT,
    raw_payload TEXT NOT NULL,
    failure_reason TEXT NOT NULL,
    quarantined_at TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'Pending',
    corrected_payload TEXT,
    resolution_note TEXT,
    updated_at TEXT,
    data_origin TEXT NOT NULL DEFAULT 'SEED',
    simulation_id TEXT,
    FOREIGN KEY (run_id) REFERENCES ingestion_runs (run_id)
);

CREATE TABLE IF NOT EXISTS orders (
    order_id TEXT PRIMARY KEY,
    source_record_id TEXT NOT NULL,
    customer_id TEXT NOT NULL,
    customer_tier TEXT NOT NULL,
    carrier_code TEXT NOT NULL,
    origin TEXT NOT NULL,
    destination TEXT NOT NULL,
    order_status TEXT NOT NULL,
    promised_delivery_at TEXT NOT NULL,
    contracted_charge_usd TEXT NOT NULL,
    created_at TEXT NOT NULL,
    data_origin TEXT NOT NULL DEFAULT 'SEED',
    simulation_id TEXT
);

CREATE TABLE IF NOT EXISTS tracking_events (
    event_id TEXT PRIMARY KEY,
    source_record_id TEXT NOT NULL,
    order_id TEXT,
    event_status TEXT NOT NULL,
    event_timestamp TEXT NOT NULL,
    location TEXT NOT NULL,
    ingested_at TEXT NOT NULL,
    is_out_of_order INTEGER NOT NULL DEFAULT 0,
    data_origin TEXT NOT NULL DEFAULT 'SEED',
    simulation_id TEXT
);

CREATE TABLE IF NOT EXISTS invoices (
    invoice_id TEXT PRIMARY KEY,
    source_record_id TEXT NOT NULL,
    order_id TEXT,
    invoice_number TEXT NOT NULL,
    record_type TEXT NOT NULL,
    billed_amount_raw TEXT NOT NULL,
    currency TEXT NOT NULL,
    fx_rate_to_usd TEXT NOT NULL,
    billed_amount_usd TEXT NOT NULL,
    issued_at TEXT NOT NULL,
    invoice_status TEXT NOT NULL,
    data_origin TEXT NOT NULL DEFAULT 'SEED',
    simulation_id TEXT
);

CREATE TABLE IF NOT EXISTS exceptions (
    exception_id TEXT PRIMARY KEY,
    run_id TEXT NOT NULL,
    category TEXT NOT NULL,
    subcategory TEXT NOT NULL,
    severity TEXT NOT NULL,
    order_id TEXT,
    invoice_id TEXT,
    source_record_ids TEXT NOT NULL,
    financial_impact_usd TEXT NOT NULL,
    rule_id TEXT NOT NULL,
    explanation TEXT NOT NULL,
    metadata_json TEXT NOT NULL,
    detected_at TEXT NOT NULL,
    data_origin TEXT NOT NULL DEFAULT 'SEED',
    simulation_id TEXT,
    UNIQUE (category, subcategory, order_id, invoice_id, source_record_ids),
    FOREIGN KEY (run_id) REFERENCES ingestion_runs (run_id)
);

CREATE TABLE IF NOT EXISTS simulation_runs (
    simulation_id TEXT PRIMARY KEY,
    scenario_name TEXT NOT NULL,
    seed INTEGER NOT NULL,
    started_at TEXT NOT NULL,
    completed_at TEXT,
    records_processed INTEGER NOT NULL DEFAULT 0,
    records_quarantined INTEGER NOT NULL DEFAULT 0,
    exceptions_generated INTEGER NOT NULL DEFAULT 0,
    status TEXT NOT NULL,
    actor TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS audit_log (
    audit_id INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp TEXT NOT NULL,
    actor TEXT NOT NULL,
    action TEXT NOT NULL,
    target_type TEXT NOT NULL,
    target_id TEXT NOT NULL,
    details_json TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_tracking_order_id ON tracking_events (order_id);
CREATE INDEX IF NOT EXISTS idx_invoices_order_id ON invoices (order_id);
CREATE INDEX IF NOT EXISTS idx_exceptions_category ON exceptions (category);
CREATE INDEX IF NOT EXISTS idx_exceptions_order_id ON exceptions (order_id);
CREATE INDEX IF NOT EXISTS idx_quarantine_source ON quarantine (source_table);
"""

# Backward-compatible column migrations for pre-existing SQLite databases.
_MIGRATION_COLUMNS: tuple[tuple[str, str, str], ...] = (
    ("ingestion_runs", "data_origin", "TEXT NOT NULL DEFAULT 'SEED'"),
    ("ingestion_runs", "simulation_id", "TEXT"),
    ("raw_orders", "data_origin", "TEXT NOT NULL DEFAULT 'SEED'"),
    ("raw_orders", "simulation_id", "TEXT"),
    ("raw_tracking_events", "data_origin", "TEXT NOT NULL DEFAULT 'SEED'"),
    ("raw_tracking_events", "simulation_id", "TEXT"),
    ("raw_invoices", "data_origin", "TEXT NOT NULL DEFAULT 'SEED'"),
    ("raw_invoices", "simulation_id", "TEXT"),
    ("quarantine", "status", "TEXT NOT NULL DEFAULT 'Pending'"),
    ("quarantine", "corrected_payload", "TEXT"),
    ("quarantine", "resolution_note", "TEXT"),
    ("quarantine", "updated_at", "TEXT"),
    ("quarantine", "data_origin", "TEXT NOT NULL DEFAULT 'SEED'"),
    ("quarantine", "simulation_id", "TEXT"),
    ("orders", "data_origin", "TEXT NOT NULL DEFAULT 'SEED'"),
    ("orders", "simulation_id", "TEXT"),
    ("tracking_events", "data_origin", "TEXT NOT NULL DEFAULT 'SEED'"),
    ("tracking_events", "simulation_id", "TEXT"),
    ("invoices", "data_origin", "TEXT NOT NULL DEFAULT 'SEED'"),
    ("invoices", "simulation_id", "TEXT"),
    ("exceptions", "data_origin", "TEXT NOT NULL DEFAULT 'SEED'"),
    ("exceptions", "simulation_id", "TEXT"),
)

_ALLOWED_MIGRATION_TABLES: frozenset[str] = frozenset(
    {
        "ingestion_runs",
        "raw_orders",
        "raw_tracking_events",
        "raw_invoices",
        "quarantine",
        "orders",
        "tracking_events",
        "invoices",
        "exceptions",
    }
)

_POST_MIGRATION_INDEXES: tuple[str, ...] = (
    "CREATE INDEX IF NOT EXISTS idx_quarantine_status ON quarantine (status);",
    "CREATE INDEX IF NOT EXISTS idx_orders_origin ON orders (data_origin);",
    "CREATE INDEX IF NOT EXISTS idx_exceptions_origin ON exceptions (data_origin);",
)


@contextmanager
def get_connection(db_path: Path) -> Iterator[sqlite3.Connection]:
    """Yield a SQLite connection with WAL, busy timeout, Row factory, and FK enforcement."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path), timeout=30.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.execute("PRAGMA busy_timeout = 5000;")
    try:
        conn.execute("PRAGMA journal_mode = WAL;")
    except sqlite3.OperationalError:
        pass
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def _table_columns(conn: sqlite3.Connection, table_name: str) -> set[str]:
    if table_name not in _ALLOWED_MIGRATION_TABLES:
        raise ValueError(f"Disallowed table identifier: {table_name}")
    rows = conn.execute(f"PRAGMA table_info({table_name})").fetchall()
    return {str(r["name"]) for r in rows}


def init_db(db_path: Path) -> None:
    """Create all tables, apply additive migrations, and create indexes."""
    with get_connection(db_path) as conn:
        conn.executescript(SCHEMA_SQL)
        for table_name, col_name, col_def in _MIGRATION_COLUMNS:
            existing = _table_columns(conn, table_name)
            if col_name not in existing:
                conn.execute(f"ALTER TABLE {table_name} ADD COLUMN {col_name} {col_def};")
        for idx_sql in _POST_MIGRATION_INDEXES:
            conn.execute(idx_sql)


def record_audit_event(
    conn: sqlite3.Connection,
    *,
    timestamp: str,
    actor: str,
    action: str,
    target_type: str,
    target_id: str,
    details_json: str,
) -> None:
    """Append an immutable entry to ``audit_log`` within an active transaction."""
    conn.execute(
        """
        INSERT INTO audit_log (timestamp, actor, action, target_type, target_id, details_json)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (timestamp, actor, action, target_type, target_id, details_json),
    )
