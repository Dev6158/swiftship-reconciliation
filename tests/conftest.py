"""Shared Pytest fixtures using isolated temporary SQLite databases."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

import pytest

from src.config import ReconciliationConfig
from src.db import init_db


FIXED_AS_OF = datetime(2026, 12, 30, 12, 0, 0, tzinfo=timezone.utc)


@pytest.fixture
def test_config(tmp_path: Path) -> ReconciliationConfig:
    """Return an isolated ReconciliationConfig backed by a temp directory."""
    cfg = ReconciliationConfig(
        db_path=tmp_path / "test_recon.db",
        synthetic_dir=tmp_path / "synthetic",
        seed=42,
        as_of=FIXED_AS_OF,
    )
    init_db(cfg.db_path)
    return cfg
