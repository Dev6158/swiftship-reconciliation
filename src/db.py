"""SQLite schema management and connection helpers.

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
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS tracking_events (
    event_id TEXT PRIMARY KEY,
    source_record_id TEXT NOT NULL,
    order_id TEXT,
    event_status TEXT NOT NULL,
    event_timestamp TEXT NOT NULL,
    location TEXT NOT NULL,
    ingested_at TEXT NOT NULL,
    is_out_of_order INTEGER NOT NULL DEFAULT 0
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
    invoice_status TEXT NOT NULL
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
    UNIQUE (category, subcategory, order_id, invoice_id, source_record_ids),
    FOREIGN KEY (run_id) REFERENCES ingestion_runs (run_id)
);

CREATE INDEX IF NOT EXISTS idx_tracking_order_id ON tracking_events (order_id);
CREATE INDEX IF NOT EXISTS idx_invoices_order_id ON invoices (order_id);
CREATE INDEX IF NOT EXISTS idx_exceptions_category ON exceptions (category);
CREATE INDEX IF NOT EXISTS idx_exceptions_order_id ON exceptions (order_id);
CREATE INDEX IF NOT EXISTS idx_quarantine_source ON quarantine (source_table);
"""


@contextmanager
def get_connection(db_path: Path) -> Iterator[sqlite3.Connection]:
    """Yield a SQLite connection configured with Row factory and foreign keys."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db(db_path: Path) -> None:
    """Create all tables and indexes if they do not already exist."""
    with get_connection(db_path) as conn:
        conn.executescript(SCHEMA_SQL)
